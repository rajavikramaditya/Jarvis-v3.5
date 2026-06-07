import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.services.runtime_cli import run_runtime_dev_cli, submit_runtime_goal
from core.services.runtime_store import RuntimeStore

LEGACY_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}


class RuntimeCliTests(unittest.TestCase):
    CLI_GOAL_ID = "runtime-dev-cli-goal"

    EXPECTED_RESULT_KEYS = {
        "interface",
        "ok",
        "run_id",
        "run_status",
        "run_title",
        "run_objective",
        "inspect_run_id",
        "persisted_run_id",
        "persisted_matches_submitted",
        "error_message",
        "summary",
    }

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "runtime_cli_state.json"

    def test_submit_runtime_goal_valid_path(self):
        result = submit_runtime_goal(
            title="Dev CLI goal",
            objective="Verify runtime dev CLI submission",
            store_path=self.store_path,
            actor_id="dev",
            goal_id=self.CLI_GOAL_ID,
        )

        self.assertEqual(set(result.keys()), self.EXPECTED_RESULT_KEYS)
        self.assertEqual(result["interface"], "runtime_dev_cli")
        self.assertTrue(result["ok"])
        self.assertIsNone(result["error_message"])
        self.assertEqual(result["run_id"], self.CLI_GOAL_ID)
        self.assertEqual(result["run_status"], "pending")
        self.assertEqual(result["summary"]["goal_title"], "Dev CLI goal")
        self.assertTrue(result["summary"]["persisted_matches_submitted"])
        self.assertTrue(self.store_path.exists())

        store = RuntimeStore(self.store_path)
        persisted = store.get_run(result["run_id"])
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.run_id, result["run_id"])

    def test_submit_runtime_goal_invalid_title_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="   ",
                objective="Verify fail closed",
                store_path=self.store_path,
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_objective_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="",
                store_path=self.store_path,
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_store_path_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="Valid objective",
                store_path="   ",
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_actor_id_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="Valid objective",
                store_path=self.store_path,
                actor_id="   ",
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_constraints_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="Valid objective",
                store_path=self.store_path,
                constraints=["", "valid"],
            )

        self.assertFalse(self.store_path.exists())

    def test_runtime_cli_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "runtime-cli-import"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        self._fresh_runtime_cli_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def test_runtime_cli_has_no_legacy_imports(self):
        source = (self.root / "core/services/runtime_cli.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertNotIn("main", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("core.conversation_state", joined)
        self.assertNotIn("ai.reasoning_engine", joined)
        self.assertNotIn("ai.ai_understanding", joined)
        self.assertNotIn("voice", joined)

    def test_runtime_cli_import_does_not_load_legacy_modules(self):
        before = set(sys.modules)
        self._fresh_runtime_cli_import()
        newly_loaded = set(sys.modules) - before

        forbidden = {
            name
            for name in newly_loaded
            if name in LEGACY_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_submit_runtime_goal_result_is_deterministic(self):
        goal_kwargs = {
            "title": "Deterministic CLI goal",
            "objective": "Verify deterministic runtime CLI output",
            "actor_id": "dev",
            "goal_id": self.CLI_GOAL_ID,
            "constraints": ["local-only"],
            "acceptance_criteria": ["deterministic"],
        }
        store_a = Path(self._tmpdir.name) / "cli_a.json"
        store_b = Path(self._tmpdir.name) / "cli_b.json"

        first = submit_runtime_goal(store_path=store_a, **goal_kwargs)
        second = submit_runtime_goal(store_path=store_b, **goal_kwargs)

        self.assertEqual(first, second)
        self.assertTrue(first["ok"])

    def test_run_runtime_dev_cli_returns_structured_result(self):
        result = run_runtime_dev_cli(
            title="Printed CLI goal",
            objective="Verify guarded print helper",
            store_path=self.store_path,
            goal_id=self.CLI_GOAL_ID,
        )

        self.assertTrue(result["ok"])
        self.assertIn("summary", result)
        self.assertEqual(result["run_id"], self.CLI_GOAL_ID)

    def test_runtime_cli_does_not_claim_execution_scope_complete(self):
        result = submit_runtime_goal(
            title="Scope boundary goal",
            objective="Verify CLI does not claim later phases complete",
            store_path=self.store_path,
            goal_id=self.CLI_GOAL_ID,
        )

        forbidden_keys = {
            "planning_complete",
            "task_execution_complete",
            "tool_execution_complete",
            "action_execution_complete",
            "verification_complete",
            "orchestrator_integration_complete",
        }

        self.assertEqual(forbidden_keys & set(result.keys()), set())
        self.assertEqual(forbidden_keys & set(result["summary"].keys()), set())
        self.assertEqual(result["run_status"], "pending")

    def test_runtime_cli_does_not_create_plan_task_or_action_records(self):
        submit_runtime_goal(
            title="CLI readiness goal",
            objective="Verify CLI stops at run submission",
            store_path=self.store_path,
            goal_id=self.CLI_GOAL_ID,
        )

        payload = json.loads(self.store_path.read_text(encoding="utf-8"))

        self.assertEqual(len(payload["runs"]), 1)
        self.assertEqual(payload["plans"], [])
        self.assertEqual(payload["tasks"], [])
        self.assertEqual(payload["actions"], [])

    def _fresh_runtime_cli_import(self):
        for module_name in list(sys.modules):
            if module_name.startswith("core.services.runtime_cli"):
                del sys.modules[module_name]

        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.runtime_cli")


if __name__ == "__main__":
    unittest.main()
