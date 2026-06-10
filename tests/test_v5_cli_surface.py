import importlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from core.contracts.approvals import ApprovalDecision, ApprovalRequest
from core.contracts.runtime import ActionRecord, GoalRequest, TaskRecord
from core.services.approvals import ApprovalService
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.v5.cli_surface import v5_cli_main
from core.services.v5.task_lifecycle_controls import TaskLifecycleControlService


class V5CliSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.store_path = self.root / "runtime.json"
        self.memory_path = self.root / "memory.json"
        self.autonomy_path = self.root / "autonomy.json"
        self.approval_path = self.root / "approvals.json"
        self.common_args = [
            "--store-path",
            str(self.store_path),
            "--memory-path",
            str(self.memory_path),
            "--autonomy-store-path",
            str(self.autonomy_path),
            "--approval-store-path",
            str(self.approval_path),
        ]

    def tearDown(self):
        self.temp_dir.cleanup()

    def _fresh_main(self):
        for module_name in ("main",):
            sys.modules.pop(module_name, None)
        return importlib.import_module("main")

    def _run_v5(self, *parts: str) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        try:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = v5_cli_main([*parts, *self.common_args])
        except SystemExit as error:
            code = int(error.code) if isinstance(error.code, int) else 1
        return code, stdout.getvalue(), stderr.getvalue()

    def test_main_help_still_works(self):
        main = self._fresh_main()
        stderr = io.StringIO()
        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            with redirect_stderr(stderr):
                code = main.main(["--help"])
        self.assertEqual(code, 0)
        cli_main.assert_called_once_with(["--help"])

    def test_v5_help_works(self):
        code, out, err = self._run_v5("--help")
        self.assertIn(code, (0, 2))
        combined = out + err
        self.assertIn("dashboard", combined)

    def test_v5_dashboard_command_works_with_empty_data(self):
        code, out, _ = self._run_v5("dashboard")
        self.assertEqual(code, 0)
        self.assertIn("JARVIS v5 Dashboard", out)
        self.assertIn("Runs: 0", out)
        self.assertIn("No run history found yet", out)

    def test_history_command_works(self):
        code, out, _ = self._run_v5("history")
        self.assertEqual(code, 0)
        self.assertIn("Run History", out)

    def test_approvals_command_works(self):
        code, out, _ = self._run_v5("approvals")
        self.assertEqual(code, 0)
        self.assertIn("Approval Queue", out)

    def test_memory_command_works(self):
        code, out, _ = self._run_v5("memory")
        self.assertEqual(code, 0)
        self.assertIn("Memory Inspection", out)

    def test_memory_text_output_avoids_raw_json(self):
        _, out, _ = self._run_v5("memory")
        self.assertNotIn('{"goal_key"', out)

    def test_memory_json_output_remains_structured(self):
        code, out, _ = self._run_v5("memory", "--json")
        self.assertEqual(code, 0)
        payload = __import__("json").loads(out)
        self.assertIn("total_items", payload)
        self.assertIn("items", payload)
        if payload["items"]:
            self.assertIn("summary", payload["items"][0])
            self.assertIn("memory_kind", payload["items"][0])

    def test_artifacts_command_works(self):
        code, out, _ = self._run_v5("artifacts")
        self.assertEqual(code, 0)
        self.assertIn("Artifact Browser", out)

    def test_preferences_command_works(self):
        code, out, _ = self._run_v5("preferences")
        self.assertEqual(code, 0)
        self.assertIn("Owner Preferences", out)

    def test_tasks_command_works(self):
        code, out, _ = self._run_v5("tasks")
        self.assertEqual(code, 0)
        self.assertIn("Tasks and Decisions", out)

    def test_status_command_works(self):
        code, out, _ = self._run_v5("status")
        self.assertEqual(code, 0)
        self.assertIn("System Status", out)

    def test_output_hides_internal_object_dumps(self):
        _, out, _ = self._run_v5("dashboard")
        self.assertNotIn("DashboardSummary(", out)
        self.assertNotIn("RunHistoryItem(", out)
        self.assertNotIn("object at 0x", out)

    def test_missing_store_fails_safely(self):
        missing = str(self.root / "missing_runtime.json")
        stdout = io.StringIO()
        stderr = io.StringIO()
        try:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = v5_cli_main(
                    [
                        "dashboard",
                        "--store-path",
                        missing,
                        "--memory-path",
                        str(self.memory_path),
                        "--autonomy-store-path",
                        str(self.autonomy_path),
                        "--approval-store-path",
                        str(self.approval_path),
                    ],
                )
        except SystemExit as error:
            code = int(error.code) if isinstance(error.code, int) else 1
        self.assertEqual(code, 0)
        self.assertIn("Runs: 0", stdout.getvalue())

    def test_json_output_works(self):
        _, out, _ = self._run_v5("history", "--json")
        payload = json.loads(out)
        self.assertIn("total_runs", payload)

    def test_limit_option_works(self):
        store = RuntimeStore(self.store_path)
        runtime = AgentRuntime(store)
        for index in range(3):
            runtime.submit_goal(
                GoalRequest(
                    title=f"Run {index}",
                    objective=f"goal {index}",
                    constraints=[],
                    acceptance_criteria=[],
                    goal_id=f"run-{index}",
                ),
            )
        _, out, _ = self._run_v5("history", "--limit", "2", "--json")
        payload = json.loads(out)
        self.assertEqual(len(payload["items"]), 2)
        self.assertEqual(payload["total_runs"], 2)

    def test_risky_task_cancel_does_not_bypass_approval(self):
        runtime, task = self._seed_active_task()
        _, out, _ = self._run_v5(
            "task",
            "cancel",
            task.task_id,
            "--reason",
            "Stop task",
            "--execute",
        )
        self.assertIn("approval", out.lower())
        self.assertEqual(runtime.store.list_tasks(task.run_id)[0].status, "in_progress")

    def test_unsupported_lifecycle_action_reports_honestly(self):
        runtime, task = self._seed_active_task()
        service = TaskLifecycleControlService(
            runtime_store_path=self.store_path,
            approvals_path=self.approval_path,
            runtime_controls_enabled=False,
        )
        proposal = service.propose_pause(
            task.task_id,
            reason="Pause",
            requested_by="owner",
        )
        result = service.execute_proposal(proposal)
        self.assertEqual(result.status, "unsupported")
        self.assertFalse(result.executed)

        from core.services.v5.cli_render import render_lifecycle_result

        rendered = render_lifecycle_result(result)
        self.assertIn("unsupported", rendered.lower())
        self.assertIn("Executed: no", rendered)

        code, out, _ = self._run_v5(
            "task",
            "pause",
            task.task_id,
            "--reason",
            "Pause",
        )
        self.assertEqual(code, 0)
        self.assertIn("No execution performed", out)
        self.assertEqual(
            runtime.store.list_tasks(task.run_id)[0].status,
            "in_progress",
        )

    def test_v4_cli_still_works(self):
        main = self._fresh_main()
        with patch("core.services.v4.text_cli.v4_cli_main", return_value=0) as v4_main:
            code = main.main(["v4", "Jarvis, plan batao."])
        v4_main.assert_called_once_with(["Jarvis, plan batao."])
        self.assertEqual(code, 0)

    def test_v35_cli_still_works(self):
        main = self._fresh_main()
        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            code = main.main(["run-goal", "--help"])
        cli_main.assert_called_once_with(["run-goal", "--help"])
        self.assertEqual(code, 0)

    def test_no_external_calls(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("external call")):
            code, _, _ = self._run_v5("dashboard")
        self.assertEqual(code, 0)

    def test_no_memory_writes_on_view_commands(self):
        before_exists = self.memory_path.exists()
        for command in ("dashboard", "history", "memory"):
            code, _, _ = self._run_v5(command)
            self.assertEqual(code, 0)
        self.assertFalse(self.memory_path.exists() or before_exists)

    def test_main_routes_v5_before_runtime_cli(self):
        main = self._fresh_main()
        with patch("core.services.v5.cli_surface.v5_cli_main", return_value=0) as v5_main:
            code = main.main(["v5", "dashboard"])
        v5_main.assert_called_once_with(["dashboard"])
        self.assertEqual(code, 0)

    def _seed_active_task(self):
        store = RuntimeStore(self.store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Active",
                objective="work",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-active-cli",
            ),
        )
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Active task",
                description="Active",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        runtime.transition_task(task.task_id, "ready")
        runtime.transition_task(task.task_id, "in_progress")
        runtime.store.create_action(
            task.task_id,
            ActionRecord(
                task_id=task.task_id,
                kind="read_file",
                status="running",
                risk_level="read",
            ),
        )
        return runtime, task


if __name__ == "__main__":
    unittest.main()
