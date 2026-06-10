#!/usr/bin/env python3
# =========================================================
# FILE: scripts/v4_eval_suite.py
# JARVIS v4 - LOCAL EVAL SUITE RUNNER (Phase 14)
# =========================================================

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def run_v4_eval_suite(*, verbosity: int = 2) -> int:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromName("tests.test_v4_user_readiness"))
    suite.addTests(loader.loadTestsFromName("tests.test_v4_eval_suite"))
    suite.addTests(loader.loadTestsFromName("tests.test_v4_semantic_intake"))

    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(suite)

    print("")
    print("v4_eval_suite:")
    print(f"  scenarios_run={result.testsRun}")
    print(f"  pass={result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  fail={len(result.failures)}")
    print(f"  error={len(result.errors)}")

    if result.failures:
        print("")
        print("Failures:")
        for test, trace in result.failures:
            print(f"  - {test}: {trace.splitlines()[-1]}")

    if result.errors:
        print("")
        print("Errors:")
        for test, trace in result.errors:
            print(f"  - {test}: {trace.splitlines()[-1]}")

    return 0 if result.wasSuccessful() else 1


def main(argv=None) -> int:
    _ = argv
    return run_v4_eval_suite()


if __name__ == "__main__":
    raise SystemExit(main())
