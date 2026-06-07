import importlib
import inspect
import sys
import unittest
from pathlib import Path
from typing import Protocol, runtime_checkable

from core.contracts.execution import ProviderInvokeContract
from core.ports.execution_invoke import ProviderInvokePort


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.tool_registry",
    "core.services.policy",
    "core.services.approval_gate",
    "core.services.approvals",
    "modules.memory_system",
    "plugins.file_plugin",
}


class _FakeProviderInvoke:
    def invoke(self, contract: ProviderInvokeContract) -> dict:
        return {
            "service": "fake_provider_invoke",
            "invoke_id": contract.invoke_id,
            "review_only": True,
            "executable": False,
            "executed": False,
            "execution_complete": False,
        }

    def describe(self) -> dict:
        return {"port": "ProviderInvokePort", "review_only": True}


class _IncompleteProviderInvoke:
    def invoke(self, contract: ProviderInvokeContract) -> dict:
        return {}


class ProviderInvokePortContractsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_port_imports_safely(self):
        self.assertTrue(ProviderInvokePort)

    def test_port_is_protocol(self):
        self.assertTrue(issubclass(ProviderInvokePort, Protocol))

    def test_protocol_exposes_expected_methods(self):
        self.assertTrue(hasattr(ProviderInvokePort, "invoke"))
        self.assertTrue(hasattr(ProviderInvokePort, "describe"))

    def test_method_signatures(self):
        invoke = inspect.signature(ProviderInvokePort.invoke)
        describe = inspect.signature(ProviderInvokePort.describe)

        self.assertEqual(list(invoke.parameters), ["self", "contract"])
        self.assertEqual(
            invoke.parameters["contract"].annotation,
            ProviderInvokeContract,
        )
        self.assertEqual(invoke.return_annotation, dict)

        self.assertEqual(list(describe.parameters), ["self"])
        self.assertEqual(describe.return_annotation, dict)

    def test_fake_implementation_satisfies_protocol(self):
        fake = _FakeProviderInvoke()
        self.assertIsInstance(fake, ProviderInvokePort)

    def test_incomplete_implementation_does_not_satisfy_protocol(self):
        incomplete = _IncompleteProviderInvoke()
        self.assertNotIsInstance(incomplete, ProviderInvokePort)

    def test_fake_implementation_preserves_review_only_discipline(self):
        contract = ProviderInvokeContract(
            invoke_id="invoke-1",
            action_id="action-1",
            derived_operation="ask_user",
            derived_tool_name="jarvis.action.ask_user",
            authorization_status="authorized",
        )
        result = _FakeProviderInvoke().invoke(contract)

        self.assertTrue(result["review_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["execution_complete"])

    def test_port_has_no_concrete_implementation_classes(self):
        port_module = self._fresh_port_import()
        public_classes = {
            name
            for name, value in vars(port_module).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == port_module.__name__
        }
        implementations = [
            name
            for name in public_classes
            if name.endswith("Adapter")
            or name.endswith("Impl")
            or name.endswith("Service")
        ]

        self.assertEqual(public_classes, {"ProviderInvokePort"})
        self.assertEqual(implementations, [])

    def test_port_has_no_forbidden_imports(self):
        source = (self.root / "core/ports/execution_invoke.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.contracts.execution", joined)
        self.assertNotIn("core.services.tool_invoker", joined)
        self.assertNotIn("core.services.execution_boundary", joined)
        self.assertNotIn("core.services.tool_registry", joined)
        self.assertNotIn("core.services.policy", joined)
        self.assertNotIn("core.services.approval_gate", joined)
        self.assertNotIn("core.services.runtime", joined)
        self.assertNotIn("core.orchestrator", joined)

    def test_port_has_no_provider_invocation_or_tool_invoker_references(self):
        code_lines = [
            line
            for line in (self.root / "core/ports/execution_invoke.py")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        joined_code = "\n".join(code_lines)

        self.assertNotIn(".invoke(", joined_code)
        self.assertNotIn("ToolInvoker", joined_code)
        self.assertNotIn("ToolRegistry", joined_code)
        self.assertNotIn("ExecutionBoundary", joined_code)
        self.assertNotIn("provider.invoke", joined_code)

    def test_importing_port_does_not_import_protected_modules(self):
        self._fresh_port_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def _fresh_port_import(self):
        sys.modules.pop("core.ports.execution_invoke", None)

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.ports.execution_invoke")


if __name__ == "__main__":
    unittest.main()
