# =========================================================
# FILE: core/services/read_action_execution_adapter.py
# JARVIS v3.5 - READ ACTION EXECUTION ADAPTER
# =========================================================
#
# CONTRACT:
# - Connect materialized read ActionRecord to read-only execution harness
# - Produces verified execution evidence; no persistence or runtime integration
# - No direct provider invocation; delegates to ReadOnlyExecutionHarness only
# =========================================================

from core.contracts.execution import ProviderInvokeContract
from core.contracts.runtime import ActionRecord
from core.services.read_execution_verifier import ReadExecutionVerifier
from core.services.read_only_execution_harness import ReadOnlyExecutionHarness

ALLOWED_STATUSES = {
    "proposed",
    "approved",
}

READ_OPERATIONS = {
    "exists",
    "read_file",
    "list_folder",
}

BLOCKED_KINDS = {
    "shell_exec",
    "code_run",
    "write_file",
    "delete_file",
    "create_folder",
    "update_file",
    "append_file",
    "remove_folder",
    "shell",
    "run_command",
    "format_disk",
    "network",
    "fetch",
    "http_get",
    "http_post",
    "upload",
    "send_email",
    "post_message",
    "api_write",
}

TOOL_NAME_PREFIX = "jarvis.fs."


class ReadActionExecutionAdapter:
    SERVICE_NAME = "read_action_execution_adapter"

    def __init__(self, verifier: ReadExecutionVerifier | None = None):
        if verifier is not None and not isinstance(verifier, ReadExecutionVerifier):
            raise ValueError("verifier_must_be_read_execution_verifier")
        self.verifier = verifier or ReadExecutionVerifier()

    def execute(self, action, base_dir) -> dict:
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        resolved_action, path = self._resolve_action(action)
        self._validate_read_action(resolved_action)

        contract = self._contract_from_action(resolved_action, path)
        harness = ReadOnlyExecutionHarness(base_dir)
        execution_result = harness.run(contract)
        verification_result = self.verifier.verify(execution_result)

        executed = self._provider_executed(execution_result)
        verified = verification_result.get("verified") is True

        return {
            "service": self.SERVICE_NAME,
            "review_only": False,
            "executed": executed,
            "verified": verified,
            "execution_result": execution_result,
            "verification_result": verification_result,
            "evidence": self._build_evidence(
                resolved_action,
                execution_result,
                verification_result,
            ),
        }

    def _resolve_action(self, subject) -> tuple[ActionRecord, str]:
        if isinstance(subject, ActionRecord):
            return subject, ""

        if isinstance(subject, dict):
            payload = dict(subject)
            path = payload.pop("path", "")
            if path is None:
                path = ""
            if not isinstance(path, str):
                raise ValueError("path_must_be_text")
            return ActionRecord.from_dict(payload), path.strip()

        raise ValueError("action_must_be_action_record_or_dict")

    def _validate_read_action(self, action: ActionRecord) -> None:
        if action.risk_level != "read":
            raise ValueError("action_must_be_read_risk_level")

        if action.status not in ALLOWED_STATUSES:
            raise ValueError("action_status_not_executable")

        kind = action.kind.strip() if isinstance(action.kind, str) else ""
        if not kind:
            raise ValueError("action_kind_must_be_text")

        if kind in BLOCKED_KINDS:
            raise ValueError("unsafe_action_kind_for_read_execution")

        if kind not in READ_OPERATIONS:
            raise ValueError("action_kind_not_supported_for_read_execution")

    def _contract_from_action(
        self,
        action: ActionRecord,
        path: str,
    ) -> ProviderInvokeContract:
        operation = action.kind.strip()
        if operation != "list_folder" and not path:
            raise ValueError("read_action_requires_path")

        return ProviderInvokeContract(
            invoke_id=f"invoke-{action.action_id}",
            action_id=action.action_id,
            derived_operation=operation,
            derived_tool_name=f"{TOOL_NAME_PREFIX}{operation}",
            authorization_status="authorized",
            metadata={
                "task_id": action.task_id,
                "action_kind": operation,
                "path": path,
            },
        )

    def _provider_executed(self, execution_result: dict) -> bool:
        provider_result = execution_result.get("provider_result")
        if not isinstance(provider_result, dict):
            return False
        return provider_result.get("status") == "executed"

    def _build_evidence(
        self,
        action: ActionRecord,
        execution_result: dict,
        verification_result: dict,
    ) -> dict:
        provider_result = execution_result.get("provider_result")
        provider_data = {}
        if isinstance(provider_result, dict):
            data = provider_result.get("data")
            if isinstance(data, dict):
                provider_data = dict(data)

        return {
            "action_id": action.action_id,
            "task_id": action.task_id,
            "action_kind": action.kind,
            "operation": action.kind,
            "provider_status": (
                provider_result.get("status")
                if isinstance(provider_result, dict)
                else None
            ),
            "verification_status": verification_result.get("status"),
            "verification_reason": verification_result.get("reason"),
            "provider_data": provider_data,
        }
