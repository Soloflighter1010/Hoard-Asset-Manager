"""Run reproducibly shuffled unittest modules in balanced CI shards, recording timings.

Each repeat is loaded anew in the same interpreter, so leaked globals are visible.
Class groups stay together to preserve unittest's class fixture lifecycle. Timings
are plain JSON, usable to rebalance later runs without a test-runner dependency.

Timings are kept by class (tests.test_pages.Library), with the time its class fixtures take (a browser started in
setUpClass), and tests/timings.json is made from a CI run's (scripts/test_summary.py). A module heavier than half a
shard is split into its classes, so one module no longer makes one shard twice as long as the others; a module or
class with no timing yet is weighed by its number of tests.
"""
from __future__ import annotations

import argparse
import ast
import collections
import json
import random
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def modules() -> list[str]:
    """Discover test modules by filename without importing or starting any browsers."""
    return ["tests." + p.stem for p in sorted((ROOT / "tests").glob("test_*.py"))]


def classes(module: str) -> dict[str, int] | None:
    """A module's test classes and how many tests each has of its own, read from its source (nothing imported), or
    None when it can't be split into them: a class that only inherits its tests, or tests outside a class."""
    try:
        tree = ast.parse((ROOT / (module.replace(".", "/") + ".py")).read_text("utf-8"))
    except (OSError, SyntaxError):
        return None
    out, local = {}, {n.name for n in tree.body if isinstance(n, ast.ClassDef)}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            return None
        if not isinstance(node, ast.ClassDef):
            continue
        own = sum(1 for f in node.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test"))
        if own:
            out[f"{module}.{node.name}"] = own
        elif any(isinstance(b, ast.Name) and b.id in local for b in node.bases):
            return None   # (its tests are another class's, run again: kept with it)
    return out or None


def weigh(names: list[str], timings: dict) -> dict[str, float]:
    """Each module's or class's seconds: as timed (a module's are its classes' together), else its number of tests
    times the time a test takes in the modules timed."""
    def timed(name):
        """Its seconds as timed (by itself, its classes', or its module's share), or None."""
        if name in timings:
            return float(timings[name])
        parts = [float(v) for k, v in timings.items() if k.startswith(name + ".")]
        if parts:
            return sum(parts)
        module = name.rsplit(".", 1)[0]
        if name.count(".") == 2 and module in timings:   # (a class of a module timed whole: its share by its tests)
            found = classes(module) or {}
            return float(timings[module]) * found.get(name, 0) / (sum(found.values()) or 1)
        return None
    counts = {}
    for name in names:
        module = name if name.count(".") == 1 else name.rsplit(".", 1)[0]
        found = classes(module) or {}
        counts[name] = found.get(name) if name != module else (sum(found.values()) or 1)
    per_test = sorted(t / (counts[n] or 1) for n in names if (t := timed(n)) is not None and counts[n])
    usual = per_test[len(per_test) // 2] if per_test else 1.0
    return {n: max(0.01, t if (t := timed(n)) is not None else usual * (counts[n] or 1)) for n in names}


def units(names: list[str], count: int, timings: dict) -> list[str]:
    """The modules, with each one heavier than half a shard split into its classes (when it can be)."""
    weights = weigh(names, timings)
    share = sum(weights.values()) / max(1, count)
    out = []
    for name in names:
        split = classes(name) if weights[name] > share / 2 else None
        out.extend(split if split and len(split) > 1 else [name])
    return out


def partition(names: list[str], count: int, timings: dict) -> list[list[str]]:
    """Put the slowest modules (or classes of a heavy one) first in the least loaded shard; ties are deterministic."""
    names = units(names, count, timings)
    weights = weigh(names, timings)
    shards, totals = [[] for _ in range(count)], [0.0] * count
    for name in sorted(names, key=lambda n: (-weights[n], n)):
        shard = min(range(count), key=lambda i: (totals[i], i))
        shards[shard].append(name)
        totals[shard] += weights[name]
    return shards


def flatten(suite):
    """Yield test cases recursively, leaving the loader's error cases visible."""
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def shuffled(names: list[str], seed: int) -> unittest.TestSuite:
    """Shuffle classes and their methods, keeping each class in one contiguous group."""
    rng, groups = random.Random(seed), collections.defaultdict(list)
    for name in names:
        for test in flatten(unittest.defaultTestLoader.loadTestsFromName(name)):
            groups[type(test)].append(test)
    classes = list(groups)
    rng.shuffle(classes)
    out = unittest.TestSuite()
    for cls in classes:
        rng.shuffle(groups[cls])
        out.addTests(groups[cls])
    return out


class TimedResult(unittest.TextTestResult):
    """Record test time and failures in a machine-readable summary as well as unittest output."""

    last = None   # (when the test before ended: the time since, a class's fixtures, counts for this one's class)

    def startTest(self, test):
        """Start the timer immediately before this test's setup."""
        self.started = time.perf_counter()
        if self.last is not None:
            self.timings[self.unit(test)] += self.started - self.last
        super().startTest(test)

    def stopTest(self, test):
        """Accumulate by class, so a later CI run can balance the same units (or their modules)."""
        self.last = time.perf_counter()
        self.timings[self.unit(test)] += self.last - self.started
        super().stopTest(test)

    @staticmethod
    def unit(test) -> str:
        """The class a test is in, as its module's name and its own (an error loading one: its module's)."""
        cls = type(test)
        return cls.__module__ if cls.__module__.startswith("unittest") else f"{cls.__module__}.{cls.__qualname__}"


def main(argv=None) -> int:
    """Run a shard, print the seed and selected modules, and always write its summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--shard", default="1/1", help="One-based shard/count")
    parser.add_argument("--seed", type=int, default=315)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timings", type=Path, default=ROOT / "tests" / "timings.json")
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args(argv)
    try:
        index, count = map(int, args.shard.split("/"))
        if not 1 <= index <= count or args.repeat < 1:
            raise ValueError()
    except ValueError:
        parser.error("--shard must be index/count with 1 <= index <= count; --repeat must be positive")
    history = json.loads(args.timings.read_text()) if args.timings.exists() else {}
    selected = partition(args.names or modules(), count, history)[index - 1]
    print(f"Shard {index}/{count}; seed {args.seed}; repeats {args.repeat}", flush=True)
    print("Modules: " + ", ".join(selected), flush=True)
    timings, failures, totals = collections.defaultdict(float), [], 0
    for repeat in range(args.repeat):
        print(f"Pass {repeat + 1}; seed {args.seed + repeat}", flush=True)
        TimedResult.timings, TimedResult.last = timings, time.perf_counter()
        result = unittest.TextTestRunner(verbosity=2, resultclass=TimedResult).run(shuffled(selected, args.seed + repeat))
        totals += result.testsRun
        failures.extend({"test": str(test), "traceback": trace} for test, trace in result.errors + result.failures)
    summary = {"seed": args.seed, "shard": args.shard, "repeats": args.repeat, "tests": totals,
               "failures": failures, "timings": {k: round(v / args.repeat, 3) for k, v in timings.items()}}
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
