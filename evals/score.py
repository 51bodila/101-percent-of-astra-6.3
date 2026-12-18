#!/usr/bin/env python3
"""Run a task's hidden tests in WORK/_hidden and print one JSON line.

Usage: python score.py WORK

Prints, as the last line:  ASTRA_EVAL_SCORE {"total": N, "passed": N, "failed": [...], ...}
Import errors count as failed checks. Skipped tests are left out of the total.
"""
import io
import json
import os
import sys
import unittest

MARK = "ASTRA_EVAL_SCORE "


def short_reason(text: str) -> str:
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return lines[-1][:300] if lines else ""


def main() -> int:
    work = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
    out = sys.__stdout__
    hidden = os.path.join(work, "_hidden")
    if not os.path.isdir(hidden):
        out.write(MARK + json.dumps({"total": 0, "passed": 0, "failed": [], "error": "no _hidden folder"}) + "\n")
        return 1
    os.chdir(work)
    sys.path.insert(0, work)
    sys.dont_write_bytecode = True

    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=hidden, pattern="test*.py", top_level_dir=hidden)
    runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0, buffer=True)
    result = runner.run(suite)

    failed = {}
    for test, trace in list(result.failures) + list(result.errors):
        failed[test.id()] = short_reason(trace)
    for test in result.unexpectedSuccesses:
        failed[test.id()] = "unexpected success"
    skipped = len(result.skipped)
    total = max(result.testsRun - skipped, 0)
    passed = max(total - len(failed), 0)

    # Extra checks (extra*.py): behaviors our own rules ask for that the request did not.
    # Reported apart, never part of the score.
    os.chdir(work)
    extra_suite = loader.discover(start_dir=hidden, pattern="extra*.py", top_level_dir=hidden)
    extra_result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0, buffer=True).run(extra_suite)
    extra_failed = sorted({t.id() for t, _ in list(extra_result.failures) + list(extra_result.errors)})
    extra_total = max(extra_result.testsRun - len(extra_result.skipped), 0)

    os.chdir(work)
    out.write(MARK + json.dumps({
        "total": total,
        "passed": passed,
        "failed": sorted(failed),
        "reasons": {k: failed[k] for k in sorted(failed)[:20]},
        "skipped": skipped,
        "extra_total": extra_total,
        "extra_passed": max(extra_total - len(extra_failed), 0),
        "extra_failed": extra_failed,
    }) + "\n")
    out.flush()
    return 0 if total and passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
