# =========================================================
# FILE: tests/test_main_launcher.py
# JARVIS - MAIN LAUNCHER BOUNDARY (audit gap closure + v5 owner home)
# =========================================================

import importlib
import io
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]


LEGACY_MODULES = {
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "modules.memory_system",
}


class MainLauncherTests(unittest.TestCase):
    def _fresh_main_import(self):
        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)
        return importlib.import_module("main")

    def test_default_main_import_does_not_load_legacy_stack(self):
        main = self._fresh_main_import()

        self.assertEqual(LEGACY_MODULES & set(sys.modules), set())
        self.assertTrue(callable(main.main))

    def test_default_main_delegates_to_runtime_cli(self):
        main = self._fresh_main_import()

        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            result = main.main(["run-goal", "read_file", "sample.txt", "--base-dir", "."])

        cli_main.assert_called_once_with(
            ["run-goal", "read_file", "sample.txt", "--base-dir", "."],
        )
        self.assertEqual(result, 0)

    def test_legacy_flag_is_retired(self):
        main = self._fresh_main_import()

        stderr_capture = __import__("io").StringIO()
        with patch("sys.stderr", stderr_capture):
            exit_code = main.main(["--legacy"])

        self.assertEqual(exit_code, 1)
        self.assertIn("retired", stderr_capture.getvalue().lower())
        self.assertFalse(hasattr(main, "_build_legacy_system"))

    def test_main_forwards_run_goal_help_to_runtime_cli(self):
        main = self._fresh_main_import()

        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            exit_code = main.main(["run-goal", "--help"])

        cli_main.assert_called_once_with(["run-goal", "--help"])
        self.assertEqual(exit_code, 0)

    def test_main_no_args_shows_owner_home(self):
        main = self._fresh_main_import()

        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch("core.services.runtime_cli.cli_main") as cli_main:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main.main([])

        cli_main.assert_not_called()
        self.assertEqual(exit_code, 0)
        output = stdout.getvalue() + stderr.getvalue()
        self.assertIn("python main.py v5 dashboard", output)
        self.assertIn("JARVIS v5 Dashboard", output)
        self.assertNotIn("usage: runtime_cli", output)
        self.assertNotIn("Traceback", output)
        self.assertNotIn("DashboardSummary(", output)

    def test_main_no_args_includes_v5_command_guidance(self):
        main = self._fresh_main_import()

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            main.main([])

        output = stdout.getvalue()
        for command in (
            "python main.py v5 dashboard",
            "python main.py v5 tasks",
            "python main.py v5 approvals",
            "python main.py v5 memory",
            "python main.py v5 status",
        ):
            self.assertIn(command, output)

    def test_main_no_args_mentions_v4_and_v35_paths(self):
        main = self._fresh_main_import()

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            main.main([])

        output = stdout.getvalue()
        self.assertIn("python main.py v4", output)
        self.assertIn("python main.py run-goal", output)
        self.assertIn("python main.py health", output)
        self.assertIn("python main.py --help", output)

    def test_main_no_args_survives_missing_stores(self):
        main = self._fresh_main_import()

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exit_code = main.main([])

        self.assertEqual(exit_code, 0)
        self.assertIn("Runs:", stdout.getvalue())

    def test_main_no_args_treats_blank_argv_as_home(self):
        main = self._fresh_main_import()

        stdout = io.StringIO()
        with patch("core.services.runtime_cli.cli_main") as cli_main:
            with redirect_stdout(stdout):
                exit_code = main.main(["", "   "])

        cli_main.assert_not_called()
        self.assertEqual(exit_code, 0)
        self.assertIn("JARVIS", stdout.getvalue())
        self.assertNotIn("usage: runtime_cli", stdout.getvalue())

    def test_main_no_args_subprocess_shows_owner_home(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "main.py")],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, msg=combined[-2000:])
        self.assertIn("JARVIS", combined)
        self.assertIn("python main.py v5 dashboard", combined)
        self.assertNotIn("usage: runtime_cli", combined)
        self.assertNotIn("Traceback", combined)

    def test_main_top_level_help_delegates_to_runtime_cli(self):
        main = self._fresh_main_import()

        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            exit_code = main.main(["--help"])

        cli_main.assert_called_once_with(["--help"])
        self.assertEqual(exit_code, 0)

    def test_main_routes_v4_before_runtime_cli(self):
        main = self._fresh_main_import()

        with patch("core.services.v4.text_cli.v4_cli_main", return_value=0) as v4_main:
            exit_code = main.main(["v4", "Jarvis, plan batao."])

        v4_main.assert_called_once_with(["Jarvis, plan batao."])
        self.assertEqual(exit_code, 0)

    def test_main_routes_v5_before_runtime_cli(self):
        main = self._fresh_main_import()

        with patch("core.services.v5.cli_surface.v5_cli_main", return_value=0) as v5_main:
            exit_code = main.main(["v5", "dashboard"])

        v5_main.assert_called_once_with(["dashboard"])
        self.assertEqual(exit_code, 0)

    def test_main_routes_health_to_runtime_cli(self):
        main = self._fresh_main_import()

        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            exit_code = main.main(["health"])

        cli_main.assert_called_once_with(["health"])
        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
