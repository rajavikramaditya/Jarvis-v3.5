# =========================================================
# FILE: tests/test_main_launcher.py
# JARVIS v3.5 - MAIN LAUNCHER BOUNDARY (audit gap closure)
# =========================================================

import importlib
import sys
import unittest
from unittest.mock import patch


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

    def test_main_no_args_shows_runtime_cli_help(self):
        main = self._fresh_main_import()

        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            exit_code = main.main([])

        cli_main.assert_called_once_with(["--help"])
        self.assertEqual(exit_code, 0)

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


if __name__ == "__main__":
    unittest.main()
