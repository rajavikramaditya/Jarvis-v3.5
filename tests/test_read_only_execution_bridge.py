import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.execution import ProviderInvokeContract
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.execution_boundary import ExecutionBoundary
from core.services.policy import PolicyService
from core.services.read_only_execution_bridge import (
    INVOKE_CONTRACT_BRIDGE_SERVICE_NAME,
    ReadOnlyExecutionBridge,
    _ReadOnlyTestProvider,
)
from core.services.tool_invoker import ToolInvoker
from core.services.tool_registry import ToolRegistryService
from tests.test_voice_boundaries import (
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
)


FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.runtime_link",
    "core.services.runtime_cli",
    "core.adapters.runtime",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
}

FORBIDDEN_COMPLETION_CLAIMS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
    "action_execution_complete",
}

READ_ONLY_EXECUTION_MODULE_PATHS = [
    "core/services/read_only_execution_bridge.py",
]


def _authorized_contract(**overrides):
    payload = {
        "invoke_id": "invoke-action-read-1",
        "action_id": "action-read-1",
        "derived_operation": "read_file",
        "derived_tool_name": "jarvis.action.read_file",
        "authorization_status": "authorized",
        "metadata": {
            "task_id": "task-read-1",
            "action_kind": "read_file",
            "path": "/tmp/example.txt",
        },
    }
    payload.update(overrides)
    return ProviderInvokeContract(**payload)


def _invoke_ready_package(contract: ProviderInvokeContract) -> dict:
    return {
        "service": INVOKE_CONTRACT_BRIDGE_SERVICE_NAME,
        "invoke_ready": True,
        "contract": contract.to_dict(),
        "review_only": True,
        "executable": False,
        "executed": False,
        "execution_complete": False,
    }


def _workspace():
    return _ReadOnlyExecutionWorkspace()


class _ReadOnlyExecutionWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.approval_service = ApprovalService(self.root / "approvals.json")
        self.provider = _ReadOnlyTestProvider(
            [
                {
                    "name": "jarvis.action.read_file",
                    "operation": "read_file",
                    "risk_level": "read",
                },
                {
                    "name": "jarvis.action.exists",
                    "operation": "exists",
                    "risk_level": "read",
                },
            ],
        )
        self.registry = ToolRegistryService()
        self.registry.register_provider("read_only_test", self.provider)
        self.tool_invoker = ToolInvoker(
            registry=self.registry,
            policy=PolicyService(),
            approval_gate=ApprovalGate(self.approval_service),
            action_approval_linker=ActionApprovalLinker(self.approval_service),
        )
        self.boundary = ExecutionBoundary(self.tool_invoker)
        self.bridge = ReadOnlyExecutionBridge(
            execution_boundary=self.boundary,
            approval_service=self.approval_service,
            test_provider=self.provider,
        )
        return {
            "root": self.root,
            "provider": self.provider,
            "bridge": self.bridge,
            "approval_service": self.approval_service,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class ReadOnlyExecutionBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_read_only_provider_invoked_exactly_once(self):
        with _workspace() as context:
            contract = _authorized_contract()
            result = context["bridge"].execute(contract)

            self.assertEqual(context["provider"].invoked, 1)
            self.assertEqual(result["status"], "executed")
            self.assertTrue(result["executed"])
            self.assertIsInstance(result["provider_result"], dict)
            self.assertEqual(result["provider_result"]["provider"], "read_only_test")
            self.assertEqual(result["provider_result"]["operation"], "read_file")
            self.assertTrue(result["provider_result"]["deterministic"])

    def test_invoke_ready_package_executes_read_only(self):
        with _workspace() as context:
            contract = _authorized_contract(
                derived_operation="exists",
                derived_tool_name="jarvis.action.exists",
                metadata={
                    "task_id": "task-exists-1",
                    "action_kind": "verify",
                    "path": "/tmp/check.txt",
                },
            )
            package = _invoke_ready_package(contract)

            result = context["bridge"].execute(package)

            self.assertEqual(context["provider"].invoked, 1)
            self.assertEqual(result["status"], "executed")
            self.assertEqual(result["provider_result"]["operation"], "exists")

    def test_write_file_fails_closed(self):
        with _workspace() as context:
            contract = _authorized_contract(
                derived_operation="write_file",
                derived_tool_name="jarvis.action.write_file",
            )

            with self.assertRaises(ValueError) as error:
                context["bridge"].execute(contract)

            self.assertEqual(
                str(error.exception),
                "unsafe_operation_for_read_only_execution",
            )
            self.assertEqual(context["provider"].invoked, 0)

    def test_shell_exec_fails_closed(self):
        with _workspace() as context:
            contract = _authorized_contract(
                derived_operation="shell_exec",
                derived_tool_name="jarvis.action.shell_exec",
            )

            with self.assertRaises(ValueError) as error:
                context["bridge"].execute(contract)

            self.assertEqual(
                str(error.exception),
                "unsafe_operation_for_read_only_execution",
            )
            self.assertEqual(context["provider"].invoked, 0)

    def test_code_run_fails_closed(self):
        with _workspace() as context:
            contract = _authorized_contract(
                derived_operation="code_run",
                derived_tool_name="jarvis.action.code_run",
            )

            with self.assertRaises(ValueError) as error:
                context["bridge"].execute(contract)

            self.assertEqual(
                str(error.exception),
                "unsafe_operation_for_read_only_execution",
            )
            self.assertEqual(context["provider"].invoked, 0)

    def test_destructive_operation_fails_closed(self):
        with _workspace() as context:
            contract = _authorized_contract(
                derived_operation="delete_file",
                derived_tool_name="jarvis.action.delete_file",
            )

            with self.assertRaises(ValueError) as error:
                context["bridge"].execute(contract)

            self.assertEqual(
                str(error.exception),
                "unsafe_operation_for_read_only_execution",
            )
            self.assertEqual(context["provider"].invoked, 0)

    def test_blocked_authorization_fails_closed(self):
        with _workspace() as context:
            contract = _authorized_contract(authorization_status="blocked")

            with self.assertRaises(ValueError) as error:
                context["bridge"].execute(contract)

            self.assertEqual(
                str(error.exception),
                "contract_must_be_authorized_for_read_execution",
            )
            self.assertEqual(context["provider"].invoked, 0)

    def test_non_read_operation_fails_closed(self):
        with _workspace() as context:
            contract = _authorized_contract(
                derived_operation="unknown_op",
                derived_tool_name="jarvis.action.unknown_op",
            )

            with self.assertRaises(ValueError) as error:
                context["bridge"].execute(contract)

            self.assertEqual(
                str(error.exception),
                "operation_not_permitted_for_read_only_execution",
            )
            self.assertEqual(context["provider"].invoked, 0)

    def test_policy_boundary_blocks_missing_tool(self):
        with _workspace() as context:
            contract = _authorized_contract(
                derived_tool_name="jarvis.action.missing_tool",
            )

            result = context["bridge"].execute(contract)

            self.assertEqual(result["status"], "blocked")
            self.assertFalse(result["allowed"])
            self.assertFalse(result["executed"])
            self.assertEqual(result["reason"], "missing_tool")
            self.assertIsNone(result["provider_result"])
            self.assertEqual(context["provider"].invoked, 0)

    def test_boundary_enforces_read_policy_gate(self):
        with _workspace() as context:
            contract = _authorized_contract()
            package = json.loads(json.dumps(contract.to_dict()))
            package["derived_operation"] = "write_file"
            package["derived_tool_name"] = "jarvis.action.write_file"

            with self.assertRaises(ValueError):
                context["bridge"].execute(ProviderInvokeContract.from_dict(package))

            self.assertEqual(context["provider"].invoked, 0)

    def test_executed_does_not_imply_execution_complete(self):
        with _workspace() as context:
            result = context["bridge"].execute(_authorized_contract())

            self.assertTrue(result["executed"])
            self.assertFalse(result["execution_complete"])

    def test_no_fake_success_claims(self):
        with _workspace() as context:
            result = context["bridge"].execute(_authorized_contract())

            for claim in FORBIDDEN_COMPLETION_CLAIMS:
                self.assertNotIn(claim, result)
            self.assertNotEqual(result.get("status"), "dry_run")

    def test_provider_result_is_real_not_dry_run_skeleton(self):
        with _workspace() as context:
            contract = _authorized_contract()
            result = context["bridge"].execute(contract)

            self.assertEqual(result["boundary"]["status"], "dry_run")
            self.assertEqual(result["status"], "executed")
            self.assertEqual(
                context["provider"].last_call,
                {
                    "call_id": contract.invoke_id,
                    "tool": contract.derived_tool_name,
                    "operation": contract.derived_operation,
                    "path": "/tmp/example.txt",
                },
            )

    def test_invalid_subject_fails_closed(self):
        with _workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["bridge"].execute("invalid")

            self.assertEqual(
                str(error.exception),
                "subject_must_be_provider_invoke_contract_or_invoke_ready_package",
            )

    def test_invoke_ready_false_fails_closed(self):
        with _workspace() as context:
            package = _invoke_ready_package(_authorized_contract())
            package["invoke_ready"] = False

            with self.assertRaises(ValueError) as error:
                context["bridge"].execute(package)

            self.assertEqual(
                str(error.exception),
                "invoke_ready_package_must_be_invoke_ready",
            )

    def test_no_orchestrator_main_reasoning_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            READ_ONLY_EXECUTION_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_read_only_execution_bridge_does_not_import_forbidden_modules(
        self,
    ):
        for module_name in (
            {"core.services.read_only_execution_bridge"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.read_only_execution_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_read_only_execution_bridge_rejects_invalid_execution_boundary(self):
        with self.assertRaises(ValueError) as error:
            ReadOnlyExecutionBridge(execution_boundary=object())

        self.assertEqual(
            str(error.exception),
            "execution_boundary_must_be_execution_boundary",
        )


if __name__ == "__main__":
    unittest.main()
