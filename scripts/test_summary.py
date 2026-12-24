"""Collect all CI shard failures and timings into one GitHub Actions summary.

With --timings, each module's and class's time (the slower system's, Windows' as a rule) is also written as JSON in
tests/timings.json's form, and printed as one annotation (zlib, then base64) that the API can read after the run:
copy it into tests/timings.json to balance later runs' shards (scripts/test_suite.py).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import zlib
from pathlib import Path


def merge(reports) -> dict[str, float]:
    """Each module's or class's seconds a pass, the most any shard took for it (each system runs every one)."""
    out: dict[str, float] = {}
    for report in reports:
        for name, seconds in report.get("timings", {}).items():
            if name.startswith("tests.") and isinstance(seconds, (int, float)):
                out[name] = round(max(out.get(name, 0.0), float(seconds)), 3)
    return out


def unpack(text: str) -> dict[str, float]:
    """The timings an annotation carries (as merge made them), for tests/timings.json."""
    return json.loads(zlib.decompress(base64.b64decode(text.strip())))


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
        packed = base64.b64encode(zlib.compress(json.dumps(merged, sort_keys=True, separators=(",", ":")).encode(), 9))
        print(f"::notice title=Shard timings ({len(merged)})::{packed.decode()}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(text)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
