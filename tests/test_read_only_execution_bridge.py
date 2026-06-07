import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.read_only_fs_provider import ReadOnlyFsProvider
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
from core.services.tool_audit_log import ToolAuditLog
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


def _fs_contract(**overrides):
    payload = {
        "invoke_id": "invoke-fs-read-1",
        "action_id": "action-fs-read-1",
        "derived_operation": "read_file",
        "derived_tool_name": "jarvis.fs.read_file",
        "authorization_status": "authorized",
        "metadata": {
            "task_id": "task-fs-read-1",
            "action_kind": "read_file",
            "path": "sample.txt",
        },
    }
    payload.update(overrides)
    return ProviderInvokeContract(**payload)


class _TrackingFsProvider(ReadOnlyFsProvider):
    def __init__(self, base_dir):
        super().__init__(base_dir)
        self.invoked = 0
        self.last_call = None

    def invoke(self, call):
        self.invoked += 1
        self.last_call = dict(call) if isinstance(call, dict) else call
        return super().invoke(call)


def _workspace():
    return _ReadOnlyExecutionWorkspace()


def _fs_workspace():
    return _RealFsExecutionWorkspace()


class _RealFsExecutionWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.outside = self.root / "outside"
        self.base.mkdir()
        self.outside.mkdir()
        self.approval_service = ApprovalService(self.root / "approvals.json")
        self.provider = _TrackingFsProvider(self.base)
        self.bridge = ReadOnlyExecutionBridge(
            approval_service=self.approval_service,
            fs_provider=self.provider,
        )
        return {
            "root": self.root,
            "base": self.base,
            "outside": self.outside,
            "provider": self.provider,
            "bridge": self.bridge,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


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

    def test_real_fs_exists_returns_real_result(self):
        with _fs_workspace() as context:
            (context["base"] / "sample.txt").write_text("hello", encoding="utf-8")

            result = context["bridge"].execute(
                _fs_contract(
                    derived_operation="exists",
                    derived_tool_name="jarvis.fs.exists",
                    metadata={
                        "task_id": "task-fs-exists-1",
                        "action_kind": "verify",
                        "path": "sample.txt",
                    },
                ),
            )

            self.assertEqual(result["status"], "executed")
            self.assertEqual(result["provider_result"]["provider"], "read_only_fs")
            self.assertTrue(result["provider_result"]["data"]["exists"])

    def test_real_fs_read_file_returns_file_contents(self):
        with _fs_workspace() as context:
            (context["base"] / "sample.txt").write_text("real contents", encoding="utf-8")

            result = context["bridge"].execute(_fs_contract())

            self.assertEqual(result["status"], "executed")
            self.assertEqual(
                result["provider_result"]["data"]["content"],
                "real contents",
            )

    def test_real_fs_list_folder_returns_deterministic_listing(self):
        with _fs_workspace() as context:
            (context["base"] / "b.txt").write_text("b", encoding="utf-8")
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            (context["base"] / "nested").mkdir()

            result = context["bridge"].execute(
                _fs_contract(
                    derived_operation="list_folder",
                    derived_tool_name="jarvis.fs.list_folder",
                    metadata={
                        "task_id": "task-fs-list-1",
                        "action_kind": "read_file",
                        "path": "",
                    },
                ),
            )

            self.assertEqual(result["status"], "executed")
            self.assertEqual(
                result["provider_result"]["data"]["items"],
                [
                    {"name": "a.txt", "kind": "file"},
                    {"name": "b.txt", "kind": "file"},
                    {"name": "nested", "kind": "directory"},
                ],
            )

    def test_real_fs_write_delete_shell_code_network_fail_closed(self):
        with _fs_workspace() as context:
            blocked = (
                ("write_file", "jarvis.fs.write_file"),
                ("delete_file", "jarvis.fs.delete_file"),
                ("shell_exec", "jarvis.fs.shell_exec"),
                ("code_run", "jarvis.fs.code_run"),
                ("network", "jarvis.fs.network"),
            )

            for operation, tool_name in blocked:
                with self.subTest(operation=operation):
                    with self.assertRaises(ValueError):
                        context["bridge"].execute(
                            _fs_contract(
                                derived_operation=operation,
                                derived_tool_name=tool_name,
                            ),
                        )
                    self.assertEqual(context["provider"].invoked, 0)

    def test_real_fs_boundary_gate_runs_before_provider_invoke(self):
        with _fs_workspace() as context:
            result = context["bridge"].execute(_fs_contract())

            self.assertEqual(result["boundary"]["status"], "dry_run")
            self.assertTrue(result["boundary"]["allowed"])
            self.assertEqual(result["boundary"]["risk_level"], "read")
            self.assertEqual(result["status"], "executed")
            self.assertEqual(context["provider"].invoked, 1)

    def test_real_fs_provider_invoked_once_after_gate_passes(self):
        with _fs_workspace() as context:
            contract = _fs_contract(authorization_status="blocked")

            with self.assertRaises(ValueError):
                context["bridge"].execute(contract)

            self.assertEqual(context["provider"].invoked, 0)

            context["bridge"].execute(_fs_contract())
            self.assertEqual(context["provider"].invoked, 1)

    def test_real_fs_registry_injection_supported(self):
        with _fs_workspace() as context:
            registry = ToolRegistryService()
            registry.register_provider("read_only_fs", context["provider"])
            bridge = ReadOnlyExecutionBridge(
                approval_service=ApprovalService(context["root"] / "approvals2.json"),
                registry=registry,
            )

            (context["base"] / "sample.txt").write_text("registry path", encoding="utf-8")
            result = bridge.execute(_fs_contract())

            self.assertEqual(result["status"], "executed")
            self.assertEqual(
                result["provider_result"]["data"]["content"],
                "registry path",
            )

    def test_read_only_execution_bridge_rejects_invalid_fs_provider(self):
        with self.assertRaises(ValueError) as error:
            ReadOnlyExecutionBridge(fs_provider=object())

        self.assertEqual(str(error.exception), "fs_provider_must_be_read_only_fs_provider")

    def test_read_only_execution_bridge_rejects_invalid_audit_log(self):
        with self.assertRaises(ValueError) as error:
            ReadOnlyExecutionBridge(audit_log=object())

        self.assertEqual(str(error.exception), "audit_log_must_be_tool_audit_log")

    def test_real_read_file_records_one_audit_entry(self):
        with _fs_workspace() as context:
            (context["base"] / "sample.txt").write_text("audited", encoding="utf-8")
            audit_log = ToolAuditLog(context["root"] / "read_audit.jsonl")
            bridge = ReadOnlyExecutionBridge(
                approval_service=ApprovalService(context["root"] / "approvals3.json"),
                fs_provider=context["provider"],
                audit_log=audit_log,
            )

            bridge.execute(_fs_contract())

            entries = audit_log.read_all()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["action_id"], "action-fs-read-1")
            self.assertEqual(entries[0]["invoke_id"], "invoke-fs-read-1")
            self.assertEqual(entries[0]["tool"], "jarvis.fs.read_file")
            self.assertEqual(entries[0]["operation"], "read_file")
            self.assertEqual(entries[0]["bridge_status"], "executed")
            self.assertEqual(entries[0]["provider_status"], "executed")
            self.assertTrue(entries[0]["executed"])
            self.assertEqual(entries[0]["risk_level"], "read")
            self.assertTrue(entries[0]["timestamp"])

    def test_successful_read_logs_executed_true(self):
        with _fs_workspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            audit_log = ToolAuditLog(context["root"] / "read_audit.jsonl")
            bridge = ReadOnlyExecutionBridge(
                approval_service=ApprovalService(context["root"] / "approvals3.json"),
                fs_provider=context["provider"],
                audit_log=audit_log,
            )

            bridge.execute(_fs_contract())

            entry = audit_log.read_all()[0]
            self.assertEqual(entry["provider_status"], "executed")
            self.assertTrue(entry["executed"])

    def test_provider_blocked_traversal_logs_executed_false(self):
        with _fs_workspace() as context:
            (context["outside"] / "secret.txt").write_text("secret", encoding="utf-8")
            audit_log = ToolAuditLog(context["root"] / "read_audit.jsonl")
            bridge = ReadOnlyExecutionBridge(
                approval_service=ApprovalService(context["root"] / "approvals3.json"),
                fs_provider=context["provider"],
                audit_log=audit_log,
            )

            result = bridge.execute(
                _fs_contract(
                    metadata={
                        "task_id": "task-traversal-1",
                        "action_kind": "read_file",
                        "path": "../outside/secret.txt",
                    },
                ),
            )

            self.assertEqual(result["provider_result"]["status"], "blocked")
            entry = audit_log.read_all()[0]
            self.assertEqual(entry["bridge_status"], "executed")
            self.assertEqual(entry["provider_status"], "blocked")
            self.assertFalse(entry["executed"])

    def test_exists_and_list_folder_executions_record_audit_entries(self):
        with _fs_workspace() as context:
            (context["base"] / "sample.txt").write_text("x", encoding="utf-8")
            audit_log = ToolAuditLog(context["root"] / "read_audit.jsonl")
            bridge = ReadOnlyExecutionBridge(
                approval_service=ApprovalService(context["root"] / "approvals3.json"),
                fs_provider=context["provider"],
                audit_log=audit_log,
            )

            bridge.execute(
                _fs_contract(
                    derived_operation="exists",
                    derived_tool_name="jarvis.fs.exists",
                    metadata={
                        "task_id": "task-e",
                        "action_kind": "verify",
                        "path": "sample.txt",
                    },
                ),
            )
            bridge.execute(
                _fs_contract(
                    invoke_id="invoke-fs-list-1",
                    action_id="action-fs-list-1",
                    derived_operation="list_folder",
                    derived_tool_name="jarvis.fs.list_folder",
                    metadata={
                        "task_id": "task-l",
                        "action_kind": "read_file",
                        "path": "",
                    },
                ),
            )

            entries = audit_log.read_all()
            self.assertEqual(
                [entry["operation"] for entry in entries],
                ["exists", "list_folder"],
            )

    def test_blocked_missing_tool_records_no_audit_entry(self):
        with _fs_workspace() as context:
            audit_log = ToolAuditLog(context["root"] / "read_audit.jsonl")
            bridge = ReadOnlyExecutionBridge(
                approval_service=ApprovalService(context["root"] / "approvals3.json"),
                fs_provider=context["provider"],
                audit_log=audit_log,
            )

            result = bridge.execute(
                _fs_contract(derived_tool_name="jarvis.fs.missing_tool"),
            )

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(audit_log.read_all(), [])

    def test_unsafe_op_records_no_audit_entry(self):
        with _fs_workspace() as context:
            audit_log = ToolAuditLog(context["root"] / "read_audit.jsonl")
            bridge = ReadOnlyExecutionBridge(
                approval_service=ApprovalService(context["root"] / "approvals3.json"),
                fs_provider=context["provider"],
                audit_log=audit_log,
            )

            with self.assertRaises(ValueError):
                bridge.execute(
                    _fs_contract(
                        derived_operation="write_file",
                        derived_tool_name="jarvis.fs.write_file",
                    ),
                )

            self.assertEqual(audit_log.read_all(), [])

    def test_default_bridge_without_audit_log_creates_no_files(self):
        with _fs_workspace() as context:
            (context["base"] / "sample.txt").write_text("x", encoding="utf-8")
            before = sorted(path.name for path in context["root"].iterdir())

            context["bridge"].execute(_fs_contract())

            after = sorted(path.name for path in context["root"].iterdir())
            self.assertEqual(before, after)
            self.assertIsNone(context["bridge"].audit_log)


if __name__ == "__main__":
    unittest.main()
