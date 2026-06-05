# =========================================================
# FILE: core/services/execution_request.py
# JARVIS v3.5 - SANDBOX EXECUTION REQUEST BUILDER
# =========================================================
#
# CONTRACT:
# - Build canonical sandbox execution requests only
# - No tool execution, approvals, runtime updates, sandbox calls, or filesystem writes
# =========================================================

from core.contracts.runtime import ActionRecord


class ExecutionRequestBuilder:
    def build(self, action, call) -> dict:
        if not isinstance(action, ActionRecord):
            raise ValueError("action_must_be_action_record")
        if not isinstance(call, dict):
            raise ValueError("call_must_be_dict")

        return {
            "call_id": self._require_call_text(call, "call_id"),
            "action_id": self._require_text(action.action_id, "action_id"),
            "tool": self._require_call_text(call, "tool"),
            "operation": self._require_call_text(call, "operation"),
            "risk_level": self._require_text(action.risk_level, "risk_level"),
            "payload": self._payload(call),
        }

    def _payload(self, call):
        payload = call.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("payload_must_be_dict")
        return dict(payload)

    def _require_call_text(self, call, field_name):
        return self._require_text(call.get(field_name), field_name)

    def _require_text(self, value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"missing_{field_name}")
        return value.strip()
