# =========================================================
# FILE: tests/test_legacy_runtime_retirement.py
# JARVIS v3.5 - LEGACY RUNTIME RETIREMENT (audit gap closure)
# =========================================================

import importlib
import os
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from core.services.goal_artifact_harness import GoalArtifactHarness
from core.services.legacy_runtime_retirement import (
    ENV_ALLOW_DEPRECATED,
    LegacyRuntimeRetiredError,
    block_deprecated_runtime,
)
from core.services.runtime_goal_artifact_harness import RuntimeGoalArtifactHarness
from core.services.runtime_lifecycle_orchestrator import run_goal_to_artifact
from core.services.runtime_link import RuntimeLinkConfig


class LegacyRuntimeRetirementTests(unittest.TestCase):
    def setUp(self):
        self._saved = os.environ.get(ENV_ALLOW_DEPRECATED)
        os.environ.pop(ENV_ALLOW_DEPRECATED, None)

    def tearDown(self):
        if self._saved is None:
            os.environ.pop(ENV_ALLOW_DEPRECATED, None)
        else:
            os.environ[ENV_ALLOW_DEPRECATED] = self._saved

    def test_block_deprecated_runtime_raises(self):
        with self.assertRaises(LegacyRuntimeRetiredError) as error:
            block_deprecated_runtime("example_entrypoint()")

        self.assertIn("example_entrypoint()", str(error.exception))
        self.assertIn("run_goal_outcome", str(error.exception))

    def test_run_goal_to_artifact_blocked_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            store_path = Path(tmp) / "store.json"

            with self.assertRaises(LegacyRuntimeRetiredError):
                run_goal_to_artifact(
                    {"goal": "read_file", "path": "sample.txt"},
                    str(base),
                    store_path=str(store_path),
                )

    def test_run_goal_to_artifact_allow_deprecated_kwarg(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            (base / "sample.txt").write_text("body", encoding="utf-8")
            store_path = Path(tmp) / "store.json"

            result = run_goal_to_artifact(
                {"goal": "read_file", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
                allow_deprecated=True,
            )

            self.assertTrue(result["verified"])

    def test_goal_artifact_harness_blocked_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            harness = GoalArtifactHarness()

            with self.assertRaises(LegacyRuntimeRetiredError):
                harness.run({"goal": "read_file", "path": "sample.txt"}, str(base))

    def test_runtime_goal_artifact_harness_blocked_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            harness = RuntimeGoalArtifactHarness()
            config = RuntimeLinkConfig(store_path=Path(tmp) / "store.json")

            with self.assertRaises(LegacyRuntimeRetiredError):
                harness.run(
                    config,
                    {
                        "goal_id": "goal-1",
                        "title": "t",
                        "objective": "read_file",
                        "constraints": [],
                        "acceptance_criteria": ["ok"],
                        "metadata": {"path": "sample.txt"},
                    },
                    str(base),
                )

    def test_main_legacy_flag_is_retired(self):
        for module_name in list(sys.modules):
            if module_name == "main" or module_name.startswith("core.services.runtime_cli"):
                sys.modules.pop(module_name, None)

        main = importlib.import_module("main")

        stderr = StringIO()
        with patch("sys.stderr", stderr):
            exit_code = main.main(["--legacy"])

        self.assertEqual(exit_code, 1)
        self.assertIn("retired", stderr.getvalue().lower())
        self.assertIn("runtime_cli", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
