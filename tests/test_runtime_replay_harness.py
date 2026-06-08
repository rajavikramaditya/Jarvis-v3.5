# =========================================================
# FILE: tests/test_runtime_replay_harness.py
# JARVIS v3.5 - REPLAY AND REGRESSION EVALS (Phase 13)
# =========================================================

import tempfile
import unittest
from pathlib import Path

from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_golden_tasks import GOLDEN_TASKS, list_golden_tasks
from core.services.runtime_outcome_harness import RuntimeOutcomeHarness
from core.services.runtime_replay_case_service import RuntimeReplayCaseService
from core.services.runtime_replay_harness import RuntimeReplayHarness
from core.services.runtime_store import RuntimeStore


class _Ctx:
    def __init__(self, tmp):
        self.base = Path(tmp) / "base"
        self.base.mkdir()
        self.store_path = Path(tmp) / "store.json"
        self.memory_path = Path(tmp) / "memory.json"

    def memory_service(self):
        return MemoryService(str(self.memory_path))

    def runtime(self):
        return AgentRuntime(RuntimeStore(str(self.store_path)))

    def outcome_harness(self):
        return RuntimeOutcomeHarness(self.runtime(), self.memory_service())

    def replay_harness(self):
        return RuntimeReplayHarness(self.outcome_harness())


GOAL = {"goal": "read_file", "path": "sample.txt"}


class RuntimeGoldenTasksTests(unittest.TestCase):
    def test_golden_task_set_exists_and_is_protected(self):
        tasks = list_golden_tasks(protected_only=True)
        self.assertGreaterEqual(len(tasks), 2)
        self.assertEqual(len(tasks), len(GOLDEN_TASKS))
        for task in tasks:
            self.assertTrue(task["protected"])
            self.assertIn("expected", task)
            self.assertIn("goal_input", task)


class RuntimeReplayCaseServiceExtensionTests(unittest.TestCase):
    def test_list_all_and_get_include_goal_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.base.joinpath("sample.txt").write_text("body", encoding="utf-8")
            out = ctx.outcome_harness().run(GOAL, str(ctx.base))
            service = RuntimeReplayCaseService(ctx.memory_service())

            cases = service.list_all()
            self.assertEqual(len(cases), 1)
            self.assertEqual(cases[0]["goal_input"], GOAL)

            loaded = service.get(out["replay_case"]["replay_case_id"])
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["outcome"], "success")
            self.assertEqual(loaded["goal_input"], GOAL)


class RuntimeReplayHarnessTests(unittest.TestCase):
    def test_golden_suite_passes_with_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            report = ctx.replay_harness().run_golden_suite(str(ctx.base))

            self.assertEqual(report["suite"], "golden_suite")
            self.assertTrue(report["passed"])
            self.assertEqual(report["summary"]["total"], len(GOLDEN_TASKS))
            self.assertEqual(report["summary"]["regression"], 0)
            self.assertEqual(len(report["failures"]), 0)
            for case in report["cases"]:
                self.assertEqual(case["comparison"]["status"], "pass")

    def test_replay_stored_case_passes_against_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.base.joinpath("sample.txt").write_text("body", encoding="utf-8")
            out = ctx.outcome_harness().run(GOAL, str(ctx.base))
            replay_case = RuntimeReplayCaseService(ctx.memory_service()).get(
                out["replay_case"]["replay_case_id"],
            )

            report = ctx.replay_harness().replay_stored_cases(
                str(ctx.base),
                replay_cases=[replay_case],
            )

            self.assertTrue(report["passed"])
            self.assertEqual(report["summary"]["pass"], 1)
            self.assertEqual(report["cases"][0]["comparison"]["status"], "pass")

    def test_regression_detected_when_success_baseline_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.base.joinpath("sample.txt").write_text("body", encoding="utf-8")
            out = ctx.outcome_harness().run(GOAL, str(ctx.base))
            replay_case = RuntimeReplayCaseService(ctx.memory_service()).get(
                out["replay_case"]["replay_case_id"],
            )
            ctx.base.joinpath("sample.txt").unlink()

            report = ctx.replay_harness().replay_stored_cases(
                str(ctx.base),
                replay_cases=[replay_case],
            )

            self.assertFalse(report["passed"])
            self.assertEqual(report["summary"]["regression"], 1)
            self.assertEqual(report["cases"][0]["comparison"]["status"], "regression")
            self.assertIn("completed", report["cases"][0]["comparison"]["deltas"])

    def test_failure_baseline_improvement_is_pass_not_regression(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            failed = ctx.outcome_harness().run(
                {"goal": "read_file", "path": "missing.txt"},
                str(ctx.base),
            )
            replay_case = RuntimeReplayCaseService(ctx.memory_service()).get(
                failed["replay_case"]["replay_case_id"],
            )
            ctx.base.joinpath("missing.txt").write_text("now exists", encoding="utf-8")

            comparison = ctx.replay_harness().compare_result(
                ctx.outcome_harness().run(
                    {"goal": "read_file", "path": "missing.txt"},
                    str(ctx.base),
                ),
                ctx.replay_harness()._baseline_from_replay_case(replay_case),
            )

            self.assertEqual(comparison["status"], "pass")
            self.assertTrue(comparison["measurable_change"])

    def test_run_regression_eval_combines_golden_and_stored_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.base.joinpath("sample.txt").write_text("body", encoding="utf-8")
            ctx.outcome_harness().run(GOAL, str(ctx.base))

            report = ctx.replay_harness().run_regression_eval(str(ctx.base))

            self.assertEqual(report["suite"], "regression_eval")
            self.assertGreater(report["summary"]["total"], len(GOLDEN_TASKS))
            self.assertIn("golden", report["suites"])
            self.assertIn("stored_replay", report["suites"])
            self.assertTrue(report["passed"])

    def test_compare_result_reports_structured_deltas(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            harness = ctx.replay_harness()
            actual = {
                "completed": False,
                "verified": False,
                "learning_processed": True,
                "run": {"status": "failed"},
            }
            expected = {
                "completed": True,
                "verified": True,
                "outcome": "success",
                "learning_processed": True,
            }

            comparison = harness.compare_result(actual, expected)

            self.assertEqual(comparison["status"], "regression")
            self.assertTrue(comparison["measurable_change"])
            self.assertIn("completed", comparison["deltas"])
            self.assertIn("verified", comparison["deltas"])

    def test_replay_harness_rejects_invalid_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            with self.assertRaises(ValueError):
                RuntimeReplayHarness(object())


if __name__ == "__main__":
    unittest.main()
