# =========================================================
# FILE: core/services/policy.py
# JARVIS v3.5 - DETERMINISTIC POLICY/RISK CLASSIFIER
# =========================================================
#
# CONTRACT:
# - Deterministic risk classification only
# - No approval requests, decisions, gate calls, tool execution, or runtime updates
# - No user I/O and no import-time filesystem writes
# =========================================================

from core.contracts.runtime import ActionRecord


READ_OPERATIONS = {
    "exists",
    "read_file",
    "list_folder",
    "describe",
    "search",
}

LOCAL_WRITE_OPERATIONS = {
    "write_file",
    "create_folder",
    "update_file",
    "append_file",
}

EXTERNAL_WRITE_OPERATIONS = {
    "send_email",
    "post_message",
    "api_write",
    "upload",
}

DESTRUCTIVE_OPERATIONS = {
    "delete_file",
    "remove_folder",
    "shell",
    "run_command",
    "format_disk",
}

VALID_RISK_LEVELS = {
    "read",
    "local_write",
    "external_write",
    "destructive",
}


class PolicyService:
    def classify_action(self, action: ActionRecord) -> dict:
        risk_level = getattr(action, "risk_level", None)

        if risk_level in VALID_RISK_LEVELS:
            return self._result(risk_level, "action_risk_level")

        return self._result("destructive", "invalid_or_missing_risk_level")

    def classify_call(self, call: dict) -> dict:
        operation = self._operation_from_call(call)

        if operation in READ_OPERATIONS:
            return self._result("read", "read_operation")

        if operation in LOCAL_WRITE_OPERATIONS:
            return self._result("local_write", "local_write_operation")

        if operation in EXTERNAL_WRITE_OPERATIONS:
            return self._result("external_write", "external_write_operation")

        if operation in DESTRUCTIVE_OPERATIONS:
            return self._result("destructive", "destructive_operation")

        return self._result("destructive", "unknown_operation")

    def _operation_from_call(self, call):
        if not isinstance(call, dict):
            return None

        operation = call.get("operation")
        if not isinstance(operation, str):
            return None

        return operation.strip()

    def _result(self, risk_level, reason):
        return {
            "risk_level": risk_level,
            "reason": reason,
            "requires_approval": risk_level != "read",
        }
