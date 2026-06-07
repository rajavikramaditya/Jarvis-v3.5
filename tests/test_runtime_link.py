import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.runtime import RuntimeBridgeAdapter
from core.contracts.runtime import GoalRequest
from core.ports.runtime import RuntimeBridgePort
from core.services.runtime_link import (
    RuntimeLinkConfig,
    RuntimeLinkSmokeHarness,
    create_runtime_bridge,
    describe_runtime_link,
    validate_runtime_link_config,
)

FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
    "core.ports.voice_runtime",
    "core.services.voice_loop",
    "core.services.voice_smoke",
}


def _config(store_path, actor_id="user"):
    return RuntimeLinkConfig(store_path=store_path, actor_id=actor_id)


class RuntimeLinkTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "runtime_state.json"

    def test_composition_creates_valid_runtime_bridge_adapter(self):
        adapter = create_runtime_bridge(_config(self.store_path))

        self.assertIsInstance(adapter, RuntimeBridgeAdapter)
        self.assertIsInstance(adapter, RuntimeBridgePort)

    def test_create_runtime_bridge_does_not_write_store_file(self):
        create_runtime_bridge(_config(self.store_path))

        self.assertFalse(self.store_path.exists())

    def test_bridge_can_submit_after_composition(self):
        adapter = create_runtime_bridge(_config(self.store_path))
        goal = GoalRequest(
            title="Link smoke",
            objective="Verify composition wiring",
            constraints=[],
            acceptance_criteria=["wired"],
        )

        run = adapter.submit_run(goal)

        self.assertEqual(run.status, "pending")
        self.assertTrue(self.store_path.exists())

    def test_invalid_config_type_rejected(self):
        with self.assertRaises(ValueError):
            validate_runtime_link_config(object())

    def test_missing_store_path_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config("   "))

    def test_directory_store_path_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config(self._tmpdir.name))

    def test_invalid_store_path_type_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config(None))

    def test_invalid_actor_id_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config(self.store_path, actor_id="   "))

    def test_describe_runtime_link_is_deterministic(self):
        config = _config(self.store_path, actor_id="auditor")

        first = describe_runtime_link(config)
        second = describe_runtime_link(config)

        self.assertEqual(first, second)
        self.assertEqual(
            first,
            {
                "composition": "runtime_link",
                "direction": "store->runtime->adapter->port",
                "store_path": str(self.store_path),
                "actor_id": "auditor",
                "fail_closed": True,
                "automatic_execution": False,
                "components": [
                    "RuntimeStore",
                    "AgentRuntime",
                    "RuntimeBridgeAdapter",
                ],
            },
        )

    def test_importing_runtime_link_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "import-side-effects"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        self._fresh_runtime_link_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)

    def test_runtime_link_has_no_orchestrator_imports(self):
        import_lines = self._runtime_link_import_lines()

        self.assertNotIn("core.orchestrator", "\n".join(import_lines))
        self.assertNotIn("core.conversation_state", "\n".join(import_lines))

    def test_runtime_link_has_no_voice_imports(self):
        import_lines = self._runtime_link_import_lines()
        joined = "\n".join(import_lines)

        self.assertNotIn("voice", joined)

    def test_importing_runtime_link_does_not_import_forbidden_modules(self):
        self._fresh_runtime_link_import()

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_smoke_valid_path(self):
        harness = RuntimeLinkSmokeHarness()
        result = harness.run_smoke(_config(self.store_path))

        self.assertTrue(result["ok"])
        self.assertIsNone(result["error_message"])
        self.assertEqual(result["composition"], "runtime_link")
        self.assertEqual(result["adapter"], "RuntimeBridgeAdapter")
        self.assertEqual(result["adapter_port"], "RuntimeBridgePort")
        self.assertEqual(result["run_id"], RuntimeLinkSmokeHarness.SMOKE_GOAL_ID)
        self.assertEqual(result["run_status"], "pending")
        self.assertEqual(result["inspect_run_id"], result["run_id"])
        self.assertTrue(self.store_path.exists())

    def test_smoke_invalid_config_fail_closed(self):
        harness = RuntimeLinkSmokeHarness()

        with self.assertRaises(ValueError):
            harness.run_smoke(_config("   "))

        self.assertFalse(self.store_path.exists())

    def test_smoke_result_is_deterministic(self):
        harness = RuntimeLinkSmokeHarness()
        config = _config(self.store_path)

        first = harness.run_smoke(config)
        second = harness.run_smoke(config)

        self.assertEqual(first, second)

    def test_smoke_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "smoke-import-side-effects"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        module = self._fresh_runtime_link_import()
        harness = module.RuntimeLinkSmokeHarness()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def _runtime_link_import_lines(self):
        source = (self.root / "core/services/runtime_link.py").read_text(
            encoding="utf-8",
        )
        return [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]

    def _fresh_runtime_link_import(self):
        for module_name in list(sys.modules):
            if module_name.startswith("core.services.runtime_link"):
                del sys.modules[module_name]

        for module_name in FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.runtime_link")


if __name__ == "__main__":
    unittest.main()
