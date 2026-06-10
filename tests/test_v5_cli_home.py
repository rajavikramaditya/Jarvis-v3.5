# JARVIS v5 - INTERACTIVE OWNER HOME TESTS

from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from core.services.v5.cli_home import run_interactive_home
from core.services.v5.cli_paths import V5CliPaths
from core.services.v5.cli_render import render_dashboard
from core.services.v5.cli_surface import v5_cli_main, _build_dashboard


class V5CliHomeTests(unittest.TestCase):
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

    def _common_args(self) -> list[str]:
        return [
            "--store-path",
            str(self.paths.store_path),
            "--memory-path",
            str(self.paths.memory_path),
            "--autonomy-store-path",
            str(self.paths.autonomy_store_path),
            "--approval-store-path",
            str(self.paths.approval_store_path),
        ]

    def test_interactive_home_exits_on_zero(self):
        stdout = io.StringIO()
        code = run_interactive_home(
            store_path=str(self.paths.store_path),
            memory_path=str(self.paths.memory_path),
            autonomy_store_path=str(self.paths.autonomy_store_path),
            approval_store_path=str(self.paths.approval_store_path),
            input_fn=lambda _prompt="": "0",
            output_fn=stdout.write,
        )
        self.assertEqual(code, 0)
        output = stdout.getvalue()
        self.assertIn("Interactive Daily Assistant Home", output)
        self.assertIn("Exiting JARVIS home", output)
        self.assertNotIn("Traceback", output)

    def test_interactive_home_exits_on_q(self):
        stdout = io.StringIO()
        code = run_interactive_home(
            store_path=str(self.paths.store_path),
            memory_path=str(self.paths.memory_path),
            autonomy_store_path=str(self.paths.autonomy_store_path),
            approval_store_path=str(self.paths.approval_store_path),
            input_fn=lambda _prompt="": "q",
            output_fn=stdout.write,
        )
        self.assertEqual(code, 0)
        self.assertIn("Exiting JARVIS home", stdout.getvalue())

    def test_v5_home_command_routes_to_interactive_home(self):
        from unittest.mock import patch

        with patch("core.services.v5.cli_home.run_interactive_home", return_value=0) as home:
            code = v5_cli_main(["home", *self._common_args()])
        home.assert_called_once()
        self.assertEqual(code, 0)

    def test_empty_dashboard_gives_first_run_guidance(self):
        summary = _build_dashboard(self.paths, limit=5)
        rendered = render_dashboard(summary, limit=5)
        self.assertIn("No run history found yet", rendered)
        self.assertIn("run-goal read_file README.md", rendered)
        self.assertNotIn("DashboardSummary(", rendered)

    def test_home_subprocess_exits_cleanly(self):
        repo_root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, str(repo_root / "main.py"), "v5", "home", *self._common_args()],
            cwd=str(repo_root),
            input="0\n",
            capture_output=True,
            text=True,
            check=False,
        )
        combined = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, msg=combined[-2000:])
        self.assertIn("Menu:", combined)
        self.assertNotIn("Traceback", combined)


if __name__ == "__main__":
    unittest.main()
