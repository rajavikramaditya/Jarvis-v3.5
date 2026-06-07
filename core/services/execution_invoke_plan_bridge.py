# =========================================================
# FILE: core/services/execution_invoke_plan_bridge.py
# JARVIS v3.5 - EXECUTION INVOKE PLAN BRIDGE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Review-only invoke-plan skeleton from ExecutionAuthorizeBridge output
# - Defines the future invoke package; no provider calls, mutation, or execution
# - No ToolInvoker, ExecutionBoundary, policy, or approval subsystem changes
# =========================================================

BLOCKED_OPERATIONS = {
    "shell_exec",
    "code_run",
}

INVOKE_PLANNED_REASON = "invoke_plan_ready_review"


class ExecutionInvokePlanBridge:
    SERVICE_NAME = "execution_invoke_plan_bridge"
    EXECUTION_AUTHORIZE_BRIDGE_SERVICE_NAME = "execution_authorize_bridge"

    def review_invoke_plan(self, subject) -> dict:
        authorization = self._resolve_authorization_review(subject)
        decision = self._assess_invoke_plan(authorization)

        return {
            "service": self.SERVICE_NAME,
            "action_id": authorization["action_id"],
            "invoke_planned": decision["invoke_planned"],
            "blocked": decision["blocked"],
            "reason": decision["reason"],
            "derived_tool_name": authorization["derived_tool_name"],
            "derived_operation": authorization["derived_operation"],
            "authorization_status": decision["authorization_status"],
            "requires_approval": authorization["requires_approval"],
            "review_only": True,
            "executable": False,
            "executed": False,
            "execution_complete": False,
        }

    def _resolve_authorization_review(self, subject) -> dict:
        if not isinstance(subject, dict):
            raise ValueError("subject_must_be_execution_authorize_review")

        if subject.get("service") != self.EXECUTION_AUTHORIZE_BRIDGE_SERVICE_NAME:
            raise ValueError("subject_must_be_execution_authorize_review")

        if subject.get("review_only") is not True:
            raise ValueError("authorization_review_must_be_review_only")

        if subject.get("executed") is not False:
            raise ValueError("authorization_review_must_not_claim_executed")

        if subject.get("execution_complete") is not False:
            raise ValueError("authorization_review_must_not_claim_execution_complete")

        if subject.get("executable") is not False:
            raise ValueError("authorization_review_must_not_be_executable")

        required_fields = (
            "action_id",
            "authorized",
            "blocked",
            "reason",
            "derived_tool_name",
            "derived_operation",
            "requires_approval",
        )
        for field_name in required_fields:
            if field_name not in subject:
                raise ValueError(f"authorization_review_missing_{field_name}")

        authorized = subject["authorized"]
        if not isinstance(authorized, bool):
            raise ValueError("authorization_review_authorized_must_be_bool")

        blocked = subject["blocked"]
        if not isinstance(blocked, bool):
            raise ValueError("authorization_review_blocked_must_be_bool")

        if authorized is blocked:
            raise ValueError("authorization_review_authorized_blocked_inconsistent")

        derived_operation = subject["derived_operation"]
        if not isinstance(derived_operation, str) or not derived_operation.strip():
            raise ValueError("authorization_review_derived_operation_must_be_text")

        if derived_operation.strip() in BLOCKED_OPERATIONS:
            raise ValueError("unsafe_operation_for_invoke_plan")

        return subject

    def _assess_invoke_plan(self, authorization: dict) -> dict:
        if authorization["authorized"] is True and authorization["blocked"] is False:
            return {
                "invoke_planned": True,
                "blocked": False,
                "reason": INVOKE_PLANNED_REASON,
                "authorization_status": "authorized",
            }

        return {
            "invoke_planned": False,
            "blocked": True,
            "reason": authorization.get("reason", "not_authorized"),
            "authorization_status": "blocked",
        }
