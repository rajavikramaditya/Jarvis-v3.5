import importlib
import sys
import tempfile
import unittest
from pathlib import Path


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}


class RuntimeLifecycleBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_importing_runtime_store_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_runtime_store_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_runtime_store_does_not_import_protected_modules(self):
        self._fresh_runtime_store_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_agent_runtime_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_agent_runtime_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_agent_runtime_does_not_import_protected_modules(self):
        self._fresh_agent_runtime_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_runtime_store_creates_no_files(self):
        runtime_store = self._fresh_runtime_store_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime_store.RuntimeStore(path)

            self.assertFalse(path.exists())

    def _fresh_runtime_store_import(self):
        self._clear_runtime_store_and_protected_modules()
        return importlib.import_module("core.services.runtime_store")

    def _fresh_agent_runtime_import(self):
        self._clear_runtime_store_and_protected_modules()
        return importlib.import_module("core.services.runtime")

    def _clear_runtime_store_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.services" or module_name.startswith(
                "core.services."
            ):
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

    def _runtime_state_snapshot(self):
        patterns = [
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
            "data/packets/*",
            "*.log",
        ]
        found = set()

        for pattern in patterns:
            for path in self.root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(self.root).as_posix())

        return found


if __name__ == "__main__":
    unittest.main()
