# JARVIS v5 - DAILY-USE UAT SCENARIOS (Phase 10)

from __future__ import annotations

import importlib
import json
import sys
import unittest
from unittest.mock import patch

from core.contracts.runtime import GoalRequest
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from tests.v5_eval_helpers import (
    COMMON_FORBIDDEN,
    V5EvalPaths,
    assert_contains_all,
    assert_forbidden_all,
    run_v5_cli,
)


class V5DailyUseReadinessTests(unittest.TestCase):
    def setUp(self):
        self.paths = V5EvalPaths.temporary()

    def tearDown(self):
        self.paths.cleanup()

    def test_scenario_1_empty_dashboard_works(self):
        code, out, err = run_v5_cli("dashboard", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            [
                "JARVIS v5 Dashboard",
                "Status:",
                "Runs:",
                "Approvals pending:",
                "Memory items:",
                "Artifacts:",
                "Active tasks:",
                "Pending decisions:",
                "Next action:",
            ],
            label="empty dashboard",
        )
        self.assertIn("Runs: 0", out)
        assert_forbidden_all(self, out + err, COMMON_FORBIDDEN, label="empty dashboard")

    def test_scenario_2_history_command_works(self):
        code, out, _ = run_v5_cli("history", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            ["JARVIS v5 Run History", "Total runs:", "Runs:"],
            label="history",
        )
        self.assertIn("Total runs: 0", out)

    def test_scenario_3_approval_queue_works(self):
        code, out, _ = run_v5_cli("approvals", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            ["JARVIS v5 Approval Queue", "Total items:", "Pending:", "Items:"],
            label="approvals",
        )
        self.assertNotIn("approved through cli", out.lower())

    def test_scenario_4_memory_browser_works(self):
        before_exists = self.paths.memory_path.exists()
        code, out, _ = run_v5_cli("memory", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            ["JARVIS v5 Memory Inspection", "Total items:", "Items:"],
            label="memory",
        )
        self.assertEqual(self.paths.memory_path.exists(), before_exists)

    def test_scenario_5_artifact_browser_works(self):
        code, out, _ = run_v5_cli("artifacts", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            ["JARVIS v5 Artifact Browser", "Total artifacts:", "Artifacts:"],
            label="artifacts",
        )

    def test_scenario_6_preferences_works(self):
        before_exists = self.paths.memory_path.exists()
        code, out, _ = run_v5_cli("preferences", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            ["JARVIS v5 Owner Preferences", "Preferences:"],
            label="preferences",
        )
        self.assertEqual(self.paths.memory_path.exists(), before_exists)

    def test_scenario_7_tasks_and_decisions_work(self):
        code, out, _ = run_v5_cli("tasks", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            [
                "JARVIS v5 Tasks and Decisions",
                "Tasks:",
                "Pending decisions:",
                "Current tasks:",
            ],
            label="tasks",
        )

    def test_scenario_8_status_works(self):
        code, out, _ = run_v5_cli("status", paths=self.paths)
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            ["JARVIS v5 System Status", "Health:", "Status:", "Summary:"],
            label="status",
        )
        self.assertIn("unknown", out.lower())

    def test_scenario_9_lifecycle_cancel_remains_safe(self):
        code, out, _ = run_v5_cli(
            "task",
            "cancel",
            "fake-task",
            "--reason",
            "test",
            paths=self.paths,
        )
        self.assertEqual(code, 0)
        assert_contains_all(
            self,
            out,
            [
                "JARVIS v5 Task Control Proposal",
                "Action: cancel",
                "No execution performed",
            ],
            label="lifecycle cancel",
        )
        self.assertNotIn("Executed: yes", out)
        self.assertIn("not_found", out.lower())

    def test_scenario_10_json_output_works(self):
        code, out, err = run_v5_cli("dashboard", "--json", paths=self.paths)
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertIn("run_count", payload)
        self.assertIn("status_label", payload)
        assert_forbidden_all(self, out + err, COMMON_FORBIDDEN, label="json dashboard")


class V5DailyUseReadinessChecklistTests(unittest.TestCase):
    def test_v35_cli_still_works(self):
        for module_name in ("main",):
            sys.modules.pop(module_name, None)
        main = importlib.import_module("main")
        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            code = main.main(["run-goal", "--help"])
        cli_main.assert_called_once_with(["run-goal", "--help"])
        self.assertEqual(code, 0)

    def test_v4_cli_still_works(self):
        for module_name in ("main",):
            sys.modules.pop(module_name, None)
        main = importlib.import_module("main")
        with patch("core.services.v4.text_cli.v4_cli_main", return_value=0) as v4_main:
            code = main.main(["v4", "Jarvis, plan batao."])
        v4_main.assert_called_once_with(["Jarvis, plan batao."])
        self.assertEqual(code, 0)

    def test_no_network_dependency(self):
        paths = V5EvalPaths.temporary()
        try:
            with patch("urllib.request.urlopen", side_effect=AssertionError("external call")):
                for command in ("dashboard", "history", "status"):
                    code, _, _ = run_v5_cli(command, paths=paths)
                    self.assertEqual(code, 0)
        finally:
            paths.cleanup()

    def test_populated_dashboard_reflects_seeded_run(self):
        paths = V5EvalPaths.temporary()
        try:
            store = RuntimeStore(paths.store_path)
            runtime = AgentRuntime(store)
            runtime.submit_goal(
                GoalRequest(
                    title="Daily run",
                    objective="inspect project",
                    constraints=[],
                    acceptance_criteria=[],
                    goal_id="daily-run-1",
                ),
            )
            code, out, _ = run_v5_cli("dashboard", paths=paths)
            self.assertEqual(code, 0)
            self.assertIn("Runs: 1", out)
        finally:
            paths.cleanup()


if __name__ == "__main__":
    unittest.main()
