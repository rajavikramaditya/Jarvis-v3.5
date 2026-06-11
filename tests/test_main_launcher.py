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

    def test_main_no_args_opens_chat_shell(self):
        main = self._fresh_main_import()

        with patch("core.services.v5.chat_shell.run_chat_shell", return_value=0) as shell:
            exit_code = main.main([])

        shell.assert_called_once()
        self.assertEqual(exit_code, 0)

    def test_main_chat_routes_to_chat_shell(self):
        main = self._fresh_main_import()

        with patch("core.services.v5.chat_shell.run_chat_shell", return_value=0) as shell:
            exit_code = main.main(["chat"])

        shell.assert_called_once()
        self.assertEqual(exit_code, 0)

    def test_main_jarvis_routes_to_chat_shell(self):
        main = self._fresh_main_import()

        with patch("core.services.v5.chat_shell.run_chat_shell", return_value=0) as shell:
            exit_code = main.main(["jarvis"])

        shell.assert_called_once()
        self.assertEqual(exit_code, 0)

    def test_main_no_args_survives_missing_stores(self):
        main = self._fresh_main_import()

        stdout = io.StringIO()

        def fake_shell(**kwargs):
            output_fn = kwargs.get("output_fn", print)
            output_fn("JARVIS Natural Command Shell\n")
            return 0

        with patch("core.services.v5.chat_shell.run_chat_shell", side_effect=fake_shell):
            with redirect_stdout(stdout):
                exit_code = main.main([])

        self.assertEqual(exit_code, 0)
        self.assertIn("JARVIS Natural Command Shell", stdout.getvalue())

    def test_main_no_args_treats_blank_argv_as_chat_shell(self):
        main = self._fresh_main_import()

        with patch("core.services.v5.chat_shell.run_chat_shell", return_value=0) as shell:
            exit_code = main.main(["", "   "])

        shell.assert_called_once()
        self.assertEqual(exit_code, 0)

    def test_main_no_args_subprocess_shows_chat_shell(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "main.py")],
            cwd=str(REPO_ROOT),
            input="exit\n",
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, msg=combined[-2000:])
        self.assertIn("JARVIS Natural Command Shell", combined)
        self.assertIn("JARVIS>", combined)
        self.assertNotIn("Menu:", combined)
        self.assertNotIn("usage: runtime_cli", combined)
        self.assertNotIn("Traceback", combined)

    def test_main_top_level_help_delegates_to_runtime_cli(self):
        main = self._fresh_main_import()

        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            exit_code = main.main(["--help"])

        cli_main.assert_called_once_with(["--help"])
        self.assertEqual(exit_code, 0)

    def test_main_top_level_help_includes_v5_hint_after_runtime_help(self):
        main = self._fresh_main_import()

        with patch("core.services.runtime_cli.cli_main", side_effect=SystemExit(0)):
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main.main(["--help"])

        combined = stdout.getvalue() + stderr.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("v5 daily assistant views", combined)
        self.assertIn("v5 owner chat shell", combined)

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
