# JARVIS v5 - NATURAL OWNER COMMAND SHELL TESTS

from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.services.v5.chat_shell import (
    render_shell_help,
    run_chat_shell,
)
from core.services.v5.cli_paths import V5CliPaths


REPO_ROOT = Path(__file__).resolve().parents[1]


class V5ChatShellTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.paths = V5CliPaths(
            store_path=self.root / "runtime.json",
            memory_path=self.root / "memory.json",
            autonomy_store_path=self.root / "autonomy.json",
            approval_store_path=self.root / "approvals.json",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _run_shell(self, inputs: list[str]) -> tuple[int, str]:
        stdout = io.StringIO()
        responses = list(inputs)

        def fake_input(_prompt: str = "") -> str:
            if not responses:
                raise EOFError
            return responses.pop(0)

        code = run_chat_shell(
            store_path=str(self.paths.store_path),
            memory_path=str(self.paths.memory_path),
            autonomy_store_path=str(self.paths.autonomy_store_path),
            approval_store_path=str(self.paths.approval_store_path),
            input_fn=fake_input,
            output_fn=stdout.write,
        )
        return code, stdout.getvalue()

    def test_chat_shell_starts_and_exits_on_exit(self):
        code, output = self._run_shell(["exit"])
        self.assertEqual(code, 0)
        self.assertIn("JARVIS Natural Command Shell", output)
        self.assertIn("Goodbye.", output)
        self.assertNotIn("Menu:", output)
        self.assertNotIn("Select option", output)
        self.assertNotIn("Traceback", output)

    def test_help_shows_commands(self):
        code, output = self._run_shell(["help", "exit"])
        self.assertEqual(code, 0)
        self.assertIn("show dashboard", output)
        self.assertIn("show status", output)
        self.assertIn("Natural goals", output)

    def test_question_mark_shows_help(self):
        _, output = self._run_shell(["?", "exit"])
        self.assertIn(render_shell_help(), output)

    def test_show_dashboard_renders_v5_dashboard(self):
        _, output = self._run_shell(["show dashboard", "exit"])
        self.assertIn("JARVIS v5 Dashboard", output)
        self.assertNotIn("DashboardSummary(", output)

    def test_show_status_renders_v5_status(self):
        _, output = self._run_shell(["show status", "exit"])
        self.assertIn("JARVIS v5 System Status", output)

    def test_show_tasks_renders_v5_tasks(self):
        _, output = self._run_shell(["show tasks", "exit"])
        self.assertIn("JARVIS v5 Tasks and Decisions", output)

    def test_show_memory_renders_v5_memory(self):
        _, output = self._run_shell(["show memory", "exit"])
        self.assertIn("JARVIS v5 Memory Inspection", output)
        self.assertIn("Memory view: v3.5 runtime memory store.", output)

    def test_natural_goal_routes_to_v4(self):
        _, output = self._run_shell(
            ["Jarvis, mere project ka next best step batao.", "exit"],
        )
        self.assertIn("Understood goal:", output)
        self.assertIn("Goal type:", output)
        self.assertIn("Runtime called: no", output)
        self.assertNotIn("JARVIS v5 Dashboard", output)

    def test_v4_output_does_not_claim_runtime_execution_by_default(self):
        _, output = self._run_shell(
            ["Jarvis, mere project ka next best step batao.", "exit"],
        )
        self.assertIn("Runtime called: no", output)
        self.assertIn("plan prepared only", output)

    def test_casual_answer_in_shell_is_not_plan_only(self):
        _, output = self._run_shell(["python kya hai", "exit"])
        self.assertIn("Unlearned reflex-only input", output)
        self.assertNotIn("Plan: Provide a direct explanation", output)
        self.assertIn("Runtime called: no", output)

    def test_natural_shell_v4_route_has_clean_verification_line(self):
        _, output = self._run_shell(
            ["Jarvis, mere project ka next best step batao.", "exit"],
        )
        self.assertIn(
            "Verification needed: PROJECT_STATUS.md + master roadmap + memory provenance",
            output,
        )
        self.assertNotIn("memormd", output.lower())

    def test_memory_view_avoids_raw_json_fragments(self):
        _, output = self._run_shell(["show memory", "exit"])
        self.assertIn("JARVIS v5 Memory Inspection", output)
        self.assertNotIn('{"goal_key"', output)
        self.assertNotIn("promotion_status", output)

    def test_memory_view_formats_run_ids_cleanly(self):
        _, output = self._run_shell(["show memory", "exit"])
        self.assertNotIn("run_id=", output)
        if "(run " in output:
            self.assertRegex(output, r"\(run [0-9a-f]{8}\)")

    def test_runtime_execution_not_auto_triggered(self):
        with patch(
            "core.services.v5.chat_shell.process_v4_goal_text",
        ) as process_goal:
            _, output = self._run_shell(["please execute this plan", "exit"])
        process_goal.assert_not_called()
        self.assertIn("Runtime execution is not automatic", output)
        self.assertIn("python main.py v4", output)

    def test_no_numeric_ivr_menu_in_chat_shell(self):
        _, output = self._run_shell(["help", "exit"])
        self.assertNotIn("Menu:", output)
        self.assertNotIn("Select option", output)
        self.assertNotIn("  1 Dashboard", output)

    def test_quit_and_bye_exit_cleanly(self):
        for command in ("quit", "bye", "q"):
            with self.subTest(command=command):
                code, output = self._run_shell([command])
                self.assertEqual(code, 0)
                self.assertIn("Goodbye.", output)

    def test_main_chat_command_routes_to_shell(self):
        import importlib

        sys.modules.pop("main", None)
        main = importlib.import_module("main")

        with patch("core.services.v5.chat_shell.run_chat_shell", return_value=0) as shell:
            code = main.main(["chat"])
        shell.assert_called_once()
        self.assertEqual(code, 0)

    def test_main_jarvis_alias_routes_to_shell(self):
        import importlib

        sys.modules.pop("main", None)
        main = importlib.import_module("main")

        with patch("core.services.v5.chat_shell.run_chat_shell", return_value=0) as shell:
            code = main.main(["jarvis"])
        shell.assert_called_once()
        self.assertEqual(code, 0)

    def test_main_no_args_opens_chat_shell(self):
        import importlib

        sys.modules.pop("main", None)
        main = importlib.import_module("main")

        with patch("core.services.v5.chat_shell.run_chat_shell", return_value=0) as shell:
            code = main.main([])
        shell.assert_called_once()
        self.assertEqual(code, 0)

    def test_chat_subprocess_exits_cleanly(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "main.py"), "chat"],
            cwd=str(REPO_ROOT),
            input="exit\n",
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, msg=combined[-2000:])
        self.assertIn("JARVIS Natural Command Shell", combined)
        self.assertIn("Goodbye.", combined)
        self.assertNotIn("Menu:", combined)
        self.assertNotIn("Traceback", combined)

    def test_existing_v5_dashboard_still_works(self):
        result = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "main.py"),
                "v5",
                "dashboard",
                "--store-path",
                str(self.paths.store_path),
                "--memory-path",
                str(self.paths.memory_path),
                "--autonomy-store-path",
                str(self.paths.autonomy_store_path),
                "--approval-store-path",
                str(self.paths.approval_store_path),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, msg=combined[-2000:])
        self.assertIn("JARVIS v5 Dashboard", combined)
        self.assertNotIn("Traceback", combined)

    def test_existing_v4_command_still_works(self):
        result = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "main.py"),
                "v4",
                "Jarvis, mere project ka next best step batao.",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, msg=combined[-2000:])
        self.assertIn("Understood goal:", combined)
        self.assertIn("Runtime called: no", combined)
        self.assertNotIn("Traceback", combined)

    def test_existing_runtime_cli_routing_still_works(self):
        result = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "main.py"),
                "run-goal",
                "--help",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, msg=combined[-2000:])
        self.assertNotIn("Traceback", combined)


class V5OwnerDemoTranscriptTests(unittest.TestCase):
    def test_owner_demo_transcript_exists(self):
        path = REPO_ROOT / "docs" / "v5" / "certification" / "V5_OWNER_CHAT_DEMO_TRANSCRIPT.md"
        self.assertTrue(path.exists(), msg="owner demo transcript doc is required")
        text = path.read_text(encoding="utf-8")
        self.assertIn("python main.py chat", text)
        self.assertIn("JARVIS>", text)
        self.assertIn("show dashboard", text)
        self.assertIn("show status", text)
        self.assertIn("show memory", text)
        self.assertIn("exit", text)


if __name__ == "__main__":
    unittest.main()
