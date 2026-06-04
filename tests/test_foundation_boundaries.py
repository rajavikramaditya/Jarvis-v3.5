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


class FoundationBoundaryTests(unittest.TestCase):
    def test_foundation_package_is_importable(self):
        foundation = self._fresh_import("core.foundation")

        self.assertTrue(hasattr(foundation, "PacketStore"))
        self.assertTrue(hasattr(foundation, "TraceRecorder"))
        self.assertEqual(set(foundation.__all__), {"PacketStore", "TraceRecorder"})

    def test_importing_foundation_modules_does_not_import_runtime_modules(self):
        self._fresh_import("core.foundation")
        self._fresh_import("core.foundation.packet_store")
        self._fresh_import("core.foundation.trace_recorder")

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_foundation_modules_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "nested" / "foundation.jsonl"

            self._fresh_import("core.foundation")
            self._fresh_import("core.foundation.packet_store")
            self._fresh_import("core.foundation.trace_recorder")

            self.assertFalse(target.exists())
            self.assertFalse(target.parent.exists())

    def _fresh_import(self, module_name):
        self._clear_foundation_and_protected_modules()
        return importlib.import_module(module_name)

    def _clear_foundation_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.foundation" or module_name.startswith(
                "core.foundation."
            ):
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)


if __name__ == "__main__":
    unittest.main()
