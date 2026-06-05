# =========================================================
# FILE: core/services/execution_plan.py
# JARVIS v3.5 - SANDBOX EXECUTION PLAN BUILDER
# =========================================================
#
# CONTRACT:
# - Build canonical execution plans from validated requests only
# - No tool execution, approvals, runtime updates, sandbox calls, or filesystem writes
# =========================================================


EXECUTION_MODES = {
    "read": "read_only",
    "local_write": "local_write",
    "external_write": "external_write",
    "destructive": "destructive",
}

REQUIRED_FIELDS = {
    "call_id",
    "action_id",
    "tool",
    "operation",
    "risk_level",
}


class ExecutionPlanBuilder:
    def build(self, request: dict) -> dict:
        if not isinstance(request, dict):
            raise ValueError("invalid_request")

        payload = dict(request)
        for field_name in REQUIRED_FIELDS:
            self._require_text(payload.get(field_name), field_name)

        risk_level = payload["risk_level"]
        if risk_level not in EXECUTION_MODES:
            raise ValueError("invalid_request")

        return {
            "call_id": payload["call_id"].strip(),
            "action_id": payload["action_id"].strip(),
            "tool": payload["tool"].strip(),
            "operation": payload["operation"].strip(),
            "risk_level": risk_level,
            "execution_mode": EXECUTION_MODES[risk_level],
            "payload": self._payload(payload),
        }

    def _payload(self, request):
        payload = request.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError("invalid_request")
        return dict(payload)

    def _require_text(self, value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("invalid_request")
