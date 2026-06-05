# =========================================================
# FILE: core/services/sandbox.py
# JARVIS v3.5 - SANDBOX REQUEST VALIDATION SKELETON
# =========================================================
#
# CONTRACT:
# - Validate controlled execution requests only
# - No subprocess, provider invocation, runtime updates, or filesystem writes
# =========================================================


REQUIRED_FIELDS = {
    "call_id",
    "action_id",
    "tool",
    "operation",
    "risk_level",
}

VALID_RISK_LEVELS = {
    "read",
    "local_write",
    "external_write",
    "destructive",
}

UNSAFE_FLAGS = {
    "shell",
    "subprocess",
    "unsafe",
    "bypass_approval",
}


class SandboxService:
    def validate_request(self, request: dict) -> dict:
        if not isinstance(request, dict):
            return self._result(False, "invalid_request", None)

        payload = dict(request)

        if UNSAFE_FLAGS & set(payload):
            return self._result(False, "unsafe_flag_present", None)

        for field_name in REQUIRED_FIELDS:
            value = payload.get(field_name)
            if not isinstance(value, str) or not value.strip():
                return self._result(False, "missing_required_field", None)

        if payload["risk_level"] not in VALID_RISK_LEVELS:
            return self._result(False, "invalid_risk_level", None)

        return self._result(True, "valid", payload)

    def _result(self, valid, reason, request):
        return {
            "valid": valid,
            "reason": reason,
            "request": request,
        }
