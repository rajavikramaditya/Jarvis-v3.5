import importlib
import inspect
import sys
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
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}

EXPECTED_PORTS = {
    "ArtifactStore",
    "ChatModel",
    "Embedder",
    "ExecutionEnvironment",
    "Repository",
    "Sandbox",
    "SpeechToText",
    "TextToSpeech",
    "Tool",
    "ToolRegistry",
    "ToolSpecProvider",
    "UnitOfWork",
}


class PortBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_importing_ai_ports_does_not_import_runtime_modules(self):
        self._fresh_ai_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_ports_package_does_not_import_runtime_modules(self):
        self._fresh_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_all_expected_port_protocols_are_importable(self):
        ports = self._fresh_ports_import()

        for name in EXPECTED_PORTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(ports, name))

        self.assertEqual(set(ports.__all__), EXPECTED_PORTS)

    def test_importing_ports_creates_no_runtime_state_files(self):
        before = self._runtime_state_snapshot()

        self._fresh_ports_import()
        self._fresh_ai_ports_import()
        self._fresh_execution_ports_import()
        self._fresh_repository_ports_import()
        self._fresh_tool_ports_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_no_implementation_classes_are_added(self):
        ai_ports = self._fresh_ai_ports_import()
        execution_ports = self._fresh_execution_ports_import()
        repository_ports = self._fresh_repository_ports_import()
        tool_ports = self._fresh_tool_ports_import()
        public_classes = [
            name
            for name, value in vars(ai_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == ai_ports.__name__
        ]
        public_classes.extend(
            name
            for name, value in vars(execution_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == execution_ports.__name__
        )
        public_classes.extend(
            name
            for name, value in vars(repository_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == repository_ports.__name__
        )
        public_classes.extend(
            name
            for name, value in vars(tool_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == tool_ports.__name__
        )

        self.assertEqual(set(public_classes), EXPECTED_PORTS)

    def _fresh_ports_import(self):
        self._clear_port_and_protected_modules()
        return importlib.import_module("core.ports")

    def _fresh_ai_ports_import(self):
        self._clear_port_and_protected_modules()
        return importlib.import_module("core.ports.ai")

    def _fresh_execution_ports_import(self):
        self._clear_port_and_protected_modules()
        return importlib.import_module("core.ports.execution")

    def _fresh_repository_ports_import(self):
        self._clear_port_and_protected_modules()
        return importlib.import_module("core.ports.repositories")

    def _fresh_tool_ports_import(self):
        self._clear_port_and_protected_modules()
        return importlib.import_module("core.ports.tools")

    def _clear_port_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.ports" or module_name.startswith("core.ports."):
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
