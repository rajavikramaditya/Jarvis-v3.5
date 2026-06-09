#!/usr/bin/env python3
# JARVIS v5 - LOCAL EVAL SUITE RUNNER (Phase 10)

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

V5_EVAL_MODULES = (
    "tests.test_v5_daily_use_readiness",
)

V5_EVAL_CLASSES = (
    "tests.test_v5_eval_suite.V5EvalAreaTests",
)


def load_v5_eval_suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for module_name in V5_EVAL_MODULES:
        suite.addTests(loader.loadTestsFromName(module_name))
    for class_name in V5_EVAL_CLASSES:
        suite.addTests(loader.loadTestsFromName(class_name))
    return suite


def iter_scenario_names(suite: unittest.TestSuite | None = None) -> list[str]:
    suite = load_v5_eval_suite() if suite is None else suite
    names: list[str] = []

    def _collect(current: unittest.TestSuite) -> None:
        for test in current:
            if isinstance(test, unittest.TestSuite):
                _collect(test)
            else:
                names.append(test.id())

    _collect(suite)
    return names


def run_v5_eval_suite(*, verbosity: int = 2) -> int:
    suite = load_v5_eval_suite()
    scenario_names = iter_scenario_names(suite)

    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(suite)

    passed = result.testsRun - len(result.failures) - len(result.errors)
    print("")
    print("v5_eval_suite:")
    print(f"  scenarios_run={result.testsRun}")
    print(f"  pass={passed}")
    print(f"  fail={len(result.failures)}")
    print(f"  error={len(result.errors)}")
    print("")
    print("Scenarios:")
    for name in scenario_names:
        print(f"  - {name}")

    if result.failures:
        print("")
        print("Failures:")
        for test, trace in result.failures:
            reason = trace.strip().splitlines()[-1] if trace.strip() else "failed"
            print(f"  - {test}: {reason}")

    if result.errors:
        print("")
        print("Errors:")
        for test, trace in result.errors:
            reason = trace.strip().splitlines()[-1] if trace.strip() else "error"
            print(f"  - {test}: {reason}")

    return 0 if result.wasSuccessful() else 1


def main(argv=None) -> int:
    _ = argv
    return run_v5_eval_suite()


if __name__ == "__main__":
    raise SystemExit(main())
