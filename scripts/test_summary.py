"""Collect all CI shard failures and timings into one GitHub Actions summary.

With --timings, each module's and class's time (the slower system's, Windows' as a rule) is also written as JSON in
tests/timings.json's form (kept as the run's test-timings artifact), and printed at the end of the job's log between
two marker lines, where it can be read after the run (an annotation keeps only 4 KB): copy it into tests/timings.json
to balance later runs' shards (scripts/test_suite.py).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def merge(reports) -> dict[str, float]:
    """Each module's or class's seconds a pass, the most any shard took for it (each system runs every one)."""
    out: dict[str, float] = {}
    for report in reports:
        for name, seconds in report.get("timings", {}).items():
            if name.startswith("tests.") and isinstance(seconds, (int, float)):
                out[name] = round(max(out.get(name, 0.0), float(seconds)), 3)
    return out


TIMINGS_START, TIMINGS_END = "----- timings for tests/timings.json", "----- end of timings"


def unpack(log: str) -> dict[str, float]:
    """The timings printed in a job's log (as merge made them, between the marker lines), for tests/timings.json."""
    start = log.index(TIMINGS_START)
    body = log[log.index("\n", start) + 1:log.index(TIMINGS_END, start)]
    # (a log from GitHub has each line's time in front of it)
    lines = [line.split(" ", 1)[1] if line[:4].isdigit() and "Z " in line[:32] else line for line in body.splitlines()]
    return json.loads("\n".join(lines))


def main() -> int:
    """Include missing or failed shards, so a broken setup never looks like a passing test run."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--expected", type=int, required=True)
    parser.add_argument("--timings", type=Path, help="write every module's and class's time here")
    args = parser.parse_args()
    reports = [(p.name, json.loads(p.read_text("utf-8"))) for p in sorted(args.folder.glob("*.json"))]
    failed = len(reports) != args.expected or os.environ.get("SHARDS_RESULT", "success") != "success"
    lines = ["## Hoard tests", "", "| Shard | Seed | Tests | Failures | Test time per pass |",
             "| --- | --- | --- | --- | --- |"]
    for name, report in reports:
        failures = report["failures"]
        failed = failed or bool(failures)
        duration = sum(report["timings"].values())
        lines.append(f"| {name} | {report['seed']} | {report['tests']} | {len(failures)} | {duration:.1f}s |")
    if len(reports) != args.expected:
        lines += ["", f"Only {len(reports)} of {args.expected} shards returned results. Check the setup logs."]
    for name, report in reports:
        for failure in report["failures"]:
            lines += ["", f"### {name}: {failure['test']}", "", "```text", failure["traceback"], "```"]
    text = "\n".join(lines) + "\n"
    print(text)
    if args.timings:
        merged = merge(r for _, r in reports)
        args.timings.write_text(json.dumps(merged, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"{TIMINGS_START} ({len(merged)} modules and classes)")
        print(json.dumps(merged, indent=2, sort_keys=True))
        print(TIMINGS_END)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(text)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
