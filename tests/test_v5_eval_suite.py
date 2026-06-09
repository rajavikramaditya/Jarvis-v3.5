# JARVIS v5 - BEHAVIOR EVAL AREAS AND RUNNER CHECKS (Phase 10)

from __future__ import annotations

import importlib
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from core.services.v5.cli_surface import v5_cli_main
from scripts.v5_eval_suite import V5_EVAL_CLASSES, V5_EVAL_MODULES, iter_scenario_names
from tests import test_v5_daily_use_readiness as daily_use
from tests.v5_eval_helpers import (
    COMMON_FORBIDDEN,
    REQUIRED_DAILY_USE_SCENARIOS,
    REQUIRED_EVAL_AREAS,
    V5EvalPaths,
    assert_contains_all,
    assert_forbidden_all,
    run_v5_cli,
    seed_active_task,
)


class V5EvalAreaTests(unittest.TestCase):
    def setUp(self):
        self.paths = V5EvalPaths.temporary()

    def tearDown(self):
        self.paths.cleanup()

    def test_eval_dashboard_overview_usability(self):
        code, out, _ = run_v5_cli("dashboard", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            ["JARVIS v5 Dashboard", "Recent runs:", "Next action:"],
            label="dashboard usability",
        )

    def test_eval_run_history_visibility(self):
        code, out, _ = run_v5_cli("history", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Total runs:", out)

    def test_eval_approval_queue_visibility(self):
        code, out, _ = run_v5_cli("approvals", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Pending:", out)

    def test_eval_memory_inspection_visibility(self):
        code, out, _ = run_v5_cli("memory", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Total items:", out)

    def test_eval_artifact_browser_visibility(self):
        code, out, _ = run_v5_cli("artifacts", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Total artifacts:", out)

    def test_eval_owner_preference_visibility(self):
        code, out, _ = run_v5_cli("preferences", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Preferences:", out)

    def test_eval_current_tasks_visibility(self):
        code, out, _ = run_v5_cli("tasks", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Current tasks:", out)

    def test_eval_pending_decisions_visibility(self):
        code, out, _ = run_v5_cli("tasks", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Pending decisions:", out)

    def test_eval_system_status_visibility(self):
        code, out, _ = run_v5_cli("status", paths=self.paths)
        self.assertEqual(code, 0)
        self.assertIn("Health:", out)

    def test_eval_lifecycle_proposal_safety(self):
        code, out, _ = run_v5_cli(
            "task",
            "cancel",
            "missing-task-id",
            "--reason",
            "eval safety",
            paths=self.paths,
        )
        self.assertEqual(code, 0)
        self.assertIn("No execution performed", out)
        self.assertNotIn("Executed: yes", out)

    def test_eval_json_output_safety(self):
        for command in ("dashboard", "history", "tasks", "status"):
            code, out, _ = run_v5_cli(command, "--json", paths=self.paths)
            self.assertEqual(code, 0, msg=command)
            payload = json.loads(out)
            self.assertIsInstance(payload, dict)

    def test_eval_empty_missing_store_behavior(self):
        missing = str(self.paths.root / "missing_runtime.json")
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = v5_cli_main(
                [
                    "dashboard",
                    "--store-path",
                    missing,
                    "--memory-path",
                    str(self.paths.memory_path),
                    "--autonomy-store-path",
                    str(self.paths.autonomy_path),
                    "--approval-store-path",
                    str(self.paths.approval_path),
                ],
            )
        out = stdout.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Runs: 0", out)

    def test_eval_no_internal_object_dumps(self):
        combined = ""
        for command in ("dashboard", "history", "approvals", "memory", "tasks"):
            _, out, err = run_v5_cli(command, paths=self.paths)
            combined += out + err
        assert_forbidden_all(self, combined, COMMON_FORBIDDEN, label="internal dumps")

    def test_eval_v35_v4_cli_compatibility(self):
        for module_name in ("main",):
            sys.modules.pop(module_name, None)
        main = importlib.import_module("main")
        with patch("core.services.runtime_cli.cli_main", return_value=0) as runtime_cli:
            v35_code = main.main(["run-goal", "--help"])
        with patch("core.services.v4.text_cli.v4_cli_main", return_value=0) as v4_cli:
            v4_code = main.main(["v4", "Jarvis, status batao."])
        runtime_cli.assert_called_once()
        v4_cli.assert_called_once()
        self.assertEqual(v35_code, 0)
        self.assertEqual(v4_code, 0)

    def test_eval_no_uncontrolled_mutation(self):
        runtime, task = seed_active_task(self.paths)
        before_status = runtime.store.list_tasks(task.run_id)[0].status
        before_store = self.paths.store_path.read_text(encoding="utf-8")

        for command in ("dashboard", "history", "approvals", "memory", "artifacts", "preferences", "tasks", "status"):
            code, _, _ = run_v5_cli(command, paths=self.paths)
            self.assertEqual(code, 0, msg=command)

        _, proposal_out, _ = run_v5_cli(
            "task",
            "cancel",
            task.task_id,
            "--reason",
            "eval mutation check",
            paths=self.paths,
        )
        self.assertIn("No execution performed", proposal_out)
        self.assertEqual(self.paths.store_path.read_text(encoding="utf-8"), before_store)
        self.assertEqual(runtime.store.list_tasks(task.run_id)[0].status, before_status)


class V5EvalSuiteRunnerTests(unittest.TestCase):
    @staticmethod
    def _repo_root() -> Path:
        return Path(__file__).resolve().parents[1]

    def test_eval_suite_runs(self):
        result = subprocess.run(
            [sys.executable, str(self._repo_root() / "scripts" / "v5_eval_suite.py")],
            cwd=str(self._repo_root()),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            msg=(result.stdout + result.stderr)[-4000:],
        )

    def test_all_required_daily_use_scenarios_registered(self):
        for name in REQUIRED_DAILY_USE_SCENARIOS:
            self.assertTrue(
                hasattr(daily_use.V5DailyUseReadinessTests, name),
                msg=f"missing daily-use scenario: {name}",
            )

    def test_all_required_eval_areas_registered(self):
        for name in REQUIRED_EVAL_AREAS:
            self.assertTrue(
                hasattr(V5EvalAreaTests, name),
                msg=f"missing eval area: {name}",
            )

    def test_failures_return_non_zero(self):
        class IntentionalFailure(unittest.TestCase):
            def test_fail(self):
                self.fail("intentional eval failure")

        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(IntentionalFailure)
        stream = io.StringIO()
        runner = unittest.TextTestRunner(stream=stream, verbosity=0)
        result = runner.run(suite)
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(1, len(result.failures))

    def test_pass_results_summarize_correctly(self):
        result = subprocess.run(
            [sys.executable, str(self._repo_root() / "scripts" / "v5_eval_suite.py")],
            cwd=str(self._repo_root()),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        output = result.stdout
        self.assertIn("v5_eval_suite:", output)
        self.assertIn("scenarios_run=", output)
        self.assertIn("pass=", output)
        self.assertIn("fail=0", output)
        self.assertIn("error=0", output)

    def test_scenario_names_listed(self):
        names = iter_scenario_names()
        self.assertGreaterEqual(len(names), len(REQUIRED_DAILY_USE_SCENARIOS) + len(REQUIRED_EVAL_AREAS))
        for module in (*V5_EVAL_MODULES, *V5_EVAL_CLASSES):
            self.assertTrue(any(name.startswith(module) for name in names), msg=module)

    def test_json_scenario_validates_json(self):
        paths = V5EvalPaths.temporary()
        try:
            code, out, _ = run_v5_cli("dashboard", "--json", paths=paths)
            self.assertEqual(code, 0)
            json.loads(out)
        finally:
            paths.cleanup()

    def test_lifecycle_scenario_does_not_bypass_approval(self):
        paths = V5EvalPaths.temporary()
        try:
            runtime, task = seed_active_task(paths)
            code, out, _ = run_v5_cli(
                "task",
                "cancel",
                task.task_id,
                "--reason",
                "eval approval boundary",
                "--execute",
                paths=paths,
            )
            self.assertNotEqual(code, 0)
            self.assertIn("approval", out.lower())
            self.assertEqual(runtime.store.list_tasks(task.run_id)[0].status, "in_progress")
        finally:
            paths.cleanup()


if __name__ == "__main__":
    unittest.main()
