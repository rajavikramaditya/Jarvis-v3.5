# =========================================================
# FILE: core/services/read_only_execution_bridge.py
# JARVIS v3.5 - FIRST REAL READ-ONLY EXECUTION BRIDGE
# =========================================================
#
# CONTRACT:
# - First real read-only execution behind policy/approval boundaries
# - Gates through ExecutionBoundary and ToolInvoker; invokes registered
#   ReadOnlyFsProvider or deterministic test provider after approval passes
# - No writes, shell, code execution, runtime integration, or persistence
# =========================================================

from core.adapters.read_only_fs_provider import ReadOnlyFsProvider
from core.contracts.execution import ProviderInvokeContract
from core.contracts.runtime import ActionRecord
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.execution_boundary import ExecutionBoundary
from core.services.policy import (
    DESTRUCTIVE_OPERATIONS,
    EXTERNAL_WRITE_OPERATIONS,
    LOCAL_WRITE_OPERATIONS,
    READ_OPERATIONS,
    PolicyService,
)
from core.services.tool_audit_log import ToolAuditLog
from core.services.tool_invoker import ToolInvoker
from core.services.tool_registry import ToolRegistryService

from datetime import datetime, timezone

INVOKE_CONTRACT_BRIDGE_SERVICE_NAME = "execution_provider_invoke_contract_bridge"

BLOCKED_OPERATIONS = {
    "shell_exec",
    "code_run",
    "write_file",
    "create_folder",
    "update_file",
    "append_file",
    "delete_file",
    "remove_folder",
    "shell",
    "run_command",
    "format_disk",
    "send_email",
    "post_message",
    "api_write",
    "upload",
}

UNSAFE_OPERATIONS = (
    BLOCKED_OPERATIONS
    | LOCAL_WRITE_OPERATIONS
    | EXTERNAL_WRITE_OPERATIONS
    | DESTRUCTIVE_OPERATIONS
)


class _ReadOnlyTestProvider:
    def __init__(self, specs):
        self.specs = specs
        self.invoked = 0
        self.last_call = None

    def describe_tools(self, scope=None):
        return [dict(spec) for spec in self.specs]

    def invoke(self, call):
        self.invoked += 1
        self.last_call = dict(call) if isinstance(call, dict) else call
        operation = None
        if isinstance(call, dict):
            value = call.get("operation")
            if isinstance(value, str):
                operation = value.strip()
        return {
            "provider": "read_only_test",
            "operation": operation,
            "result": True,
            "deterministic": True,
        }


class ReadOnlyExecutionBridge:
    SERVICE_NAME = "read_only_execution_bridge"

    def __init__(
        self,
        execution_boundary: ExecutionBoundary | None = None,
        approval_service: ApprovalService | None = None,
        test_provider: _ReadOnlyTestProvider | None = None,
        fs_provider: ReadOnlyFsProvider | None = None,
        registry: ToolRegistryService | None = None,
        audit_log: ToolAuditLog | None = None,
    ):
        if execution_boundary is not None and not isinstance(
            execution_boundary,
            ExecutionBoundary,
        ):
            raise ValueError("execution_boundary_must_be_execution_boundary")
        if registry is not None and not isinstance(registry, ToolRegistryService):
            raise ValueError("registry_must_be_tool_registry_service")
        if fs_provider is not None and not isinstance(fs_provider, ReadOnlyFsProvider):
            raise ValueError("fs_provider_must_be_read_only_fs_provider")
        if audit_log is not None and not isinstance(audit_log, ToolAuditLog):
            raise ValueError("audit_log_must_be_tool_audit_log")

        approval_service = approval_service or ApprovalService(
            "read-only-execution-bridge.json",
        )
        self.approval_service = approval_service
        self.fs_provider = fs_provider
        self.test_provider = test_provider
        self.audit_log = audit_log
        self.execution_boundary = execution_boundary or self._default_execution_boundary(
            approval_service,
            test_provider=test_provider,
            fs_provider=fs_provider,
            registry=registry,
        )

    def execute(self, subject) -> dict:
        contract = self._resolve_contract(subject)
        self._validate_read_only_contract(contract)

        action = self._action_from_contract(contract)
        call = self._call_from_contract(contract)
        boundary_result = self.execution_boundary.execute(action, call)

        if not self._boundary_allows_read_execution(boundary_result):
            return self._blocked_result(contract, boundary_result)

        provider = self._resolve_provider(
            contract.derived_tool_name,
            contract.derived_operation,
        )
        if provider is None:
            return self._blocked_result(
                contract,
                {
                    "status": "blocked",
                    "allowed": False,
                    "reason": "missing_tool",
                    "tool": contract.derived_tool_name,
                    "operation": contract.derived_operation,
                    "risk_level": "read",
                },
            )

        provider_result = provider.invoke(call)
        result = {
            "service": self.SERVICE_NAME,
            "invoke_id": contract.invoke_id,
            "action_id": contract.action_id,
            "status": "executed",
            "allowed": True,
            "executed": True,
            "execution_complete": False,
            "boundary": boundary_result,
            "provider_result": provider_result,
            "reason": boundary_result.get("reason"),
            "risk_level": boundary_result.get("risk_level"),
        }
        self._record_audit(contract, result)
        return result

    def _record_audit(self, contract: ProviderInvokeContract, result: dict) -> None:
        if self.audit_log is None:
            return

        provider_status = self._provider_status(result.get("provider_result"))
        executed = provider_status == "executed"

        self.audit_log.append(
            {
                "service": self.SERVICE_NAME,
                "action_id": contract.action_id,
                "invoke_id": contract.invoke_id,
                "tool": contract.derived_tool_name,
                "operation": contract.derived_operation,
                "bridge_status": result["status"],
                "provider_status": provider_status,
                "executed": executed,
                "risk_level": result.get("risk_level"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    def _provider_status(self, provider_result):
        if not isinstance(provider_result, dict):
            return "unknown"

        status = provider_result.get("status")
        if isinstance(status, str) and status.strip():
            return status.strip()

        return "unknown"

    def _default_execution_boundary(
        self,
        approval_service: ApprovalService,
        test_provider: _ReadOnlyTestProvider | None = None,
        fs_provider: ReadOnlyFsProvider | None = None,
        registry: ToolRegistryService | None = None,
    ) -> ExecutionBoundary:
        registry = registry or ToolRegistryService()

        if fs_provider is not None and "read_only_fs" not in registry.list_providers():
            registry.register_provider("read_only_fs", fs_provider)

        if test_provider is None and fs_provider is None:
            test_provider = _ReadOnlyTestProvider([])

        if test_provider is not None:
            if not test_provider.specs:
                test_provider.specs = [
                    {
                        "name": "jarvis.action.read_file",
                        "operation": "read_file",
                        "risk_level": "read",
                    },
                ]
            registry.register_provider("read_only_test", test_provider)

        tool_invoker = ToolInvoker(
            registry=registry,
            policy=PolicyService(),
            approval_gate=ApprovalGate(approval_service),
            action_approval_linker=ActionApprovalLinker(approval_service),
        )
        return ExecutionBoundary(tool_invoker)

    def _resolve_contract(self, subject) -> ProviderInvokeContract:
        if isinstance(subject, ProviderInvokeContract):
            return subject

        if isinstance(subject, dict):
            if subject.get("service") == INVOKE_CONTRACT_BRIDGE_SERVICE_NAME:
                return self._contract_from_invoke_ready_package(subject)

            if "invoke_id" in subject and "action_id" in subject:
                return ProviderInvokeContract.from_dict(subject)

            nested = subject.get("contract")
            if isinstance(nested, dict):
                return ProviderInvokeContract.from_dict(nested)

        raise ValueError("subject_must_be_provider_invoke_contract_or_invoke_ready_package")

    def _contract_from_invoke_ready_package(self, package: dict) -> ProviderInvokeContract:
        if package.get("invoke_ready") is not True:
            raise ValueError("invoke_ready_package_must_be_invoke_ready")

        if package.get("review_only") is not True:
            raise ValueError("invoke_ready_package_must_remain_review_only_contract")

        if package.get("executed") is not False:
            raise ValueError("invoke_ready_package_must_not_claim_executed")

        if package.get("execution_complete") is not False:
            raise ValueError("invoke_ready_package_must_not_claim_execution_complete")

        if package.get("executable") is not False:
            raise ValueError("invoke_ready_package_must_not_be_executable")

        contract_payload = package.get("contract")
        if not isinstance(contract_payload, dict):
            raise ValueError("invoke_ready_package_missing_contract")

        return ProviderInvokeContract.from_dict(contract_payload)

    def _validate_read_only_contract(self, contract: ProviderInvokeContract) -> None:
        if contract.authorization_status != "authorized":
            raise ValueError("contract_must_be_authorized_for_read_execution")

        operation = contract.derived_operation
        if operation in UNSAFE_OPERATIONS:
            raise ValueError("unsafe_operation_for_read_only_execution")

        if operation not in READ_OPERATIONS:
            raise ValueError("operation_not_permitted_for_read_only_execution")

    def _action_from_contract(self, contract: ProviderInvokeContract) -> ActionRecord:
        metadata = contract.metadata
        task_id = metadata.get("task_id")
        if not isinstance(task_id, str) or not task_id.strip():
            task_id = f"task-{contract.action_id}"

        action_kind = metadata.get("action_kind")
        if not isinstance(action_kind, str) or not action_kind.strip():
            action_kind = "read_file"

        return ActionRecord(
            action_id=contract.action_id,
            task_id=task_id.strip(),
            kind=action_kind.strip(),
            status="approved",
            risk_level="read",
            created_at=f"read-only-{contract.action_id}",
        )

    def _call_from_contract(self, contract: ProviderInvokeContract) -> dict:
        call = {
            "call_id": contract.invoke_id,
            "tool": contract.derived_tool_name,
            "operation": contract.derived_operation,
        }
        path = contract.metadata.get("path")
        if isinstance(path, str) and path.strip():
            call["path"] = path.strip()
        return call

    def _boundary_allows_read_execution(self, boundary_result: dict) -> bool:
        if not isinstance(boundary_result, dict):
            return False

        return (
            boundary_result.get("status") == "dry_run"
            and boundary_result.get("allowed") is True
            and boundary_result.get("risk_level") == "read"
        )

    def _resolve_provider(self, tool_name, operation):
        registry = self.execution_boundary.tool_invoker.registry
        provider = registry.resolve_tool(name=tool_name)
        if provider is not None:
            return provider
        return registry.resolve_tool(operation=operation)

    def _blocked_result(self, contract: ProviderInvokeContract, boundary_result: dict):
        return {
            "service": self.SERVICE_NAME,
            "invoke_id": contract.invoke_id,
            "action_id": contract.action_id,
            "status": "blocked",
            "allowed": False,
            "executed": False,
            "execution_complete": False,
            "boundary": boundary_result,
            "provider_result": None,
            "reason": boundary_result.get("reason"),
            "risk_level": boundary_result.get("risk_level"),
        }
