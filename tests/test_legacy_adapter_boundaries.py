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
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}

EXPECTED_ADAPTERS = {
    "LegacyExecutionAdapter",
    "LegacyMemoryAdapter",
    "LegacyReasoningAdapter",
    "LegacyToolAdapter",
}


class LegacyAdapterBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_adapters_package_is_importable(self):
        adapters = self._fresh_adapters_import()

        for name in EXPECTED_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(adapters, name))

        self.assertEqual(set(adapters.__all__), EXPECTED_ADAPTERS)

    def test_legacy_adapter_module_is_importable(self):
        legacy = self._fresh_legacy_import()

        for name in EXPECTED_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(legacy, name))

    def test_importing_adapters_does_not_import_runtime_modules(self):
        self._fresh_adapters_import()
        self._fresh_legacy_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_adapters_creates_no_runtime_state_files(self):
        before = self._runtime_state_snapshot()

        self._fresh_adapters_import()
        self._fresh_legacy_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_adapter_methods_are_not_implemented(self):
        legacy = self._fresh_legacy_import()
        checks = [
            (legacy.LegacyReasoningAdapter(), "complete", {"request": {}}),
            (legacy.LegacyMemoryAdapter(), "recall", {"query": {}}),
            (legacy.LegacyMemoryAdapter(), "store", {"item": {}}),
            (legacy.LegacyToolAdapter(), "invoke", {"call": {}}),
            (legacy.LegacyToolAdapter(), "describe_tools", {}),
            (legacy.LegacyExecutionAdapter(), "run", {"spec": {}}),
        ]

        for instance, method_name, kwargs in checks:
            with self.subTest(method=method_name):
                method = getattr(instance, method_name)
                with self.assertRaises(NotImplementedError):
                    method(**kwargs)

    def test_no_runtime_objects_are_created_by_constructors(self):
        legacy = self._fresh_legacy_import()
        before = set(sys.modules)

        for name in EXPECTED_ADAPTERS:
            with self.subTest(name=name):
                adapter_class = getattr(legacy, name)
                adapter_class()

        imported = PROTECTED_MODULES & (set(sys.modules) - before)

        self.assertEqual(imported, set())

    def test_only_expected_adapter_classes_are_public(self):
        legacy = self._fresh_legacy_import()
        public_classes = {
            name
            for name, value in vars(legacy).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == legacy.__name__
        }

        self.assertEqual(public_classes, EXPECTED_ADAPTERS)

    def _fresh_adapters_import(self):
        self._clear_adapter_and_protected_modules()
        return importlib.import_module("core.adapters")

    def _fresh_legacy_import(self):
        self._clear_adapter_and_protected_modules()
        return importlib.import_module("core.adapters.legacy")

    def _clear_adapter_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.adapters" or module_name.startswith(
                "core.adapters."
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
