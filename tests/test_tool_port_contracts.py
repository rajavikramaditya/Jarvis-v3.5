import importlib
import inspect
import sys
import unittest
from pathlib import Path
from typing import Protocol

from core.ports.tools import Tool, ToolRegistry, ToolSpecProvider


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "modules.memory_system",
    "plugins.file_plugin",
}


class ToolPortContractsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_ports_are_importable(self):
        self.assertTrue(Tool)
        self.assertTrue(ToolRegistry)
        self.assertTrue(ToolSpecProvider)

    def test_ports_are_protocols(self):
        for protocol in [Tool, ToolRegistry, ToolSpecProvider]:
            with self.subTest(protocol=protocol.__name__):
                self.assertTrue(issubclass(protocol, Protocol))

    def test_protocols_expose_expected_methods(self):
        self.assertTrue(hasattr(Tool, "invoke"))
        self.assertTrue(hasattr(ToolRegistry, "get_tools"))
        self.assertTrue(hasattr(ToolSpecProvider, "describe_tools"))

    def test_method_signatures(self):
        invoke = inspect.signature(Tool.invoke)
        get_tools = inspect.signature(ToolRegistry.get_tools)
        describe_tools = inspect.signature(ToolSpecProvider.describe_tools)

        self.assertEqual(list(invoke.parameters), ["self", "call"])
        self.assertEqual(invoke.return_annotation, dict)

        self.assertEqual(list(get_tools.parameters), ["self", "scope"])
        self.assertIsNone(get_tools.parameters["scope"].default)
        self.assertEqual(get_tools.return_annotation, list[dict])

        self.assertEqual(list(describe_tools.parameters), ["self", "scope"])
        self.assertIsNone(describe_tools.parameters["scope"].default)
        self.assertEqual(describe_tools.return_annotation, list[dict])

    def test_importing_tool_ports_does_not_import_runtime_modules(self):
        self._fresh_tool_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_tool_ports_creates_no_runtime_state_files(self):
        before = self._runtime_state_snapshot()

        self._fresh_tool_ports_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_no_implementation_classes_are_added(self):
        tool_ports = self._fresh_tool_ports_import()
        public_classes = {
            name
            for name, value in vars(tool_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == tool_ports.__name__
        }
        implementations = [
            name
            for name in public_classes
            if name.endswith("Adapter") or name.endswith("ProviderImpl")
        ]

        self.assertEqual(public_classes, {"Tool", "ToolRegistry", "ToolSpecProvider"})
        self.assertEqual(implementations, [])

    def _fresh_tool_ports_import(self):
        self._clear_tool_port_and_protected_modules()
        return importlib.import_module("core.ports.tools")

    def _clear_tool_port_and_protected_modules(self):
        sys.modules.pop("core.ports.tools", None)

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

    def _runtime_state_snapshot(self):
        patterns = [
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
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
