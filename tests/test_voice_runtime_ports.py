import importlib
import inspect
import sys
import unittest
from pathlib import Path
from typing import Protocol

from core.ports.voice_runtime import VoiceRuntimeBridgePort
from core.services.voice_runtime_bridge import VoiceRuntimeBridge


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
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

RUNTIME_MODULES = {
    "core.services.runtime",
    "core.services.runtime_store",
}


class VoiceRuntimePortsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_voice_runtime_bridge_port_imports_safely(self):
        self._fresh_voice_runtime_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_runtime_bridge_port_imports_without_runtime_modules(self):
        self._fresh_voice_runtime_ports_import()

        imported = RUNTIME_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_runtime_bridge_satisfies_port_protocol(self):
        bridge = VoiceRuntimeBridge()

        self.assertIsInstance(bridge, VoiceRuntimeBridgePort)

    def test_voice_runtime_bridge_port_is_runtime_checkable_protocol(self):
        voice_runtime_ports = self._fresh_voice_runtime_ports_import()

        self.assertTrue(issubclass(voice_runtime_ports.VoiceRuntimeBridgePort, Protocol))

    def test_voice_runtime_bridge_port_exposes_expected_methods(self):
        voice_runtime_ports = self._fresh_voice_runtime_ports_import()

        self.assertTrue(hasattr(voice_runtime_ports.VoiceRuntimeBridgePort, "submit"))
        self.assertTrue(hasattr(voice_runtime_ports.VoiceRuntimeBridgePort, "submit_context"))
        self.assertTrue(hasattr(voice_runtime_ports.VoiceRuntimeBridgePort, "inspect"))
        self.assertTrue(
            hasattr(voice_runtime_ports.VoiceRuntimeBridgePort, "inspect_request"),
        )
        self.assertTrue(hasattr(voice_runtime_ports.VoiceRuntimeBridgePort, "describe"))

    def test_voice_runtime_bridge_port_signatures_use_voice_contracts(self):
        voice_runtime_ports = self._fresh_voice_runtime_ports_import()

        submit = inspect.signature(voice_runtime_ports.VoiceRuntimeBridgePort.submit)
        submit_context = inspect.signature(
            voice_runtime_ports.VoiceRuntimeBridgePort.submit_context,
        )
        inspect_run = inspect.signature(voice_runtime_ports.VoiceRuntimeBridgePort.inspect)
        inspect_request = inspect.signature(
            voice_runtime_ports.VoiceRuntimeBridgePort.inspect_request,
        )
        describe = inspect.signature(voice_runtime_ports.VoiceRuntimeBridgePort.describe)

        self.assertEqual(submit.return_annotation.__name__, "VoiceRuntimeResponse")
        self.assertEqual(submit_context.return_annotation.__name__, "VoiceRuntimeResponse")
        self.assertEqual(inspect_run.return_annotation.__name__, "VoiceRuntimeResponse")
        self.assertEqual(
            inspect_request.return_annotation.__name__,
            "VoiceRuntimeInspectionResponse",
        )
        self.assertEqual(describe.return_annotation, dict)

    def test_voice_runtime_bridge_port_has_no_forbidden_imports(self):
        path = self.root / "core/ports/voice_runtime.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("ai.reasoning_engine", source)
        self.assertNotIn("import main", source)

    def test_voice_runtime_bridge_port_defines_no_implementation_classes(self):
        voice_runtime_ports = self._fresh_voice_runtime_ports_import()

        public_classes = {
            name
            for name, value in vars(voice_runtime_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == voice_runtime_ports.__name__
        }

        self.assertEqual(public_classes, {"VoiceRuntimeBridgePort"})

    def _fresh_voice_runtime_ports_import(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.ports.voice_runtime",
                "core.services.voice_runtime_bridge",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES | RUNTIME_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.ports.voice_runtime")


if __name__ == "__main__":
    unittest.main()
