import importlib
import inspect
import sys
import unittest
from pathlib import Path
from typing import Protocol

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


class RuntimePortsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_runtime_bridge_port_imports_safely(self):
        self._fresh_runtime_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_runtime_bridge_port_imports_without_runtime_service_modules(self):
        self._fresh_runtime_ports_import()

        imported = RUNTIME_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_runtime_bridge_port_is_runtime_checkable_protocol(self):
        runtime_ports = self._fresh_runtime_ports_import()

        self.assertTrue(issubclass(runtime_ports.RuntimeBridgePort, Protocol))

    def test_runtime_bridge_port_exposes_expected_methods(self):
        runtime_ports = self._fresh_runtime_ports_import()

        self.assertTrue(hasattr(runtime_ports.RuntimeBridgePort, "submit_run"))
        self.assertTrue(hasattr(runtime_ports.RuntimeBridgePort, "inspect_run"))
        self.assertTrue(hasattr(runtime_ports.RuntimeBridgePort, "describe"))

    def test_runtime_bridge_port_signatures_use_runtime_contracts(self):
        runtime_ports = self._fresh_runtime_ports_import()

        submit_run = inspect.signature(runtime_ports.RuntimeBridgePort.submit_run)
        inspect_run = inspect.signature(runtime_ports.RuntimeBridgePort.inspect_run)
        describe = inspect.signature(runtime_ports.RuntimeBridgePort.describe)

        self.assertEqual(list(submit_run.parameters), ["self", "goal"])
        self.assertEqual(submit_run.return_annotation.__name__, "RunRecord")

        self.assertEqual(list(inspect_run.parameters), ["self", "run_id"])
        self.assertEqual(inspect_run.return_annotation.__name__, "RunRecord")

        self.assertEqual(describe.return_annotation, dict)

    def test_runtime_bridge_port_has_no_forbidden_imports(self):
        path = self.root / "core/ports/runtime.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("ai.reasoning_engine", source)
        self.assertNotIn("import main", source)

    def test_runtime_bridge_port_defines_no_implementation_classes(self):
        runtime_ports = self._fresh_runtime_ports_import()

        public_classes = {
            name
            for name, value in vars(runtime_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == runtime_ports.__name__
        }

        self.assertEqual(public_classes, {"RuntimeBridgePort"})

    def test_runtime_bridge_port_is_importable_from_package(self):
        runtime_ports = self._fresh_runtime_ports_import()

        self.assertEqual(runtime_ports.RuntimeBridgePort.__name__, "RuntimeBridgePort")

    def _fresh_runtime_ports_import(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.ports.runtime",
                "core.contracts.runtime",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES | RUNTIME_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.ports.runtime")


if __name__ == "__main__":
    unittest.main()
