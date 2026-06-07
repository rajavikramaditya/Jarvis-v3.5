# =========================================================
# FILE: core/services/execution_provider_invoke_contract_bridge.py
# JARVIS v3.5 - EXECUTION PROVIDER INVOKE CONTRACT BRIDGE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Review-only bridge from ExecutionInvokePlanBridge output into
#   ProviderInvokeContract; no provider calls, mutation, or execution
# - No ToolInvoker, ExecutionBoundary, policy, or approval subsystem changes
# =========================================================

from core.contracts.execution import ProviderInvokeContract

BLOCKED_OPERATIONS = {
    "shell_exec",
    "code_run",
}


class ExecutionProviderInvokeContractBridge:
    SERVICE_NAME = "execution_provider_invoke_contract_bridge"
    EXECUTION_INVOKE_PLAN_BRIDGE_SERVICE_NAME = "execution_invoke_plan_bridge"

    def review_invoke_contract(self, subject) -> dict:
        invoke_plan = self._resolve_invoke_plan_review(subject)
        contract = self._build_contract(invoke_plan)
        invoke_ready = self._invoke_ready(invoke_plan)

        return {
            "service": self.SERVICE_NAME,
            "invoke_ready": invoke_ready,
            "contract": contract.to_dict(),
            "review_only": True,
            "executable": False,
            "executed": False,
            "execution_complete": False,
        }

    def _resolve_invoke_plan_review(self, subject) -> dict:
        if not isinstance(subject, dict):
            raise ValueError("subject_must_be_execution_invoke_plan_review")

        if subject.get("service") != self.EXECUTION_INVOKE_PLAN_BRIDGE_SERVICE_NAME:
            raise ValueError("subject_must_be_execution_invoke_plan_review")

        if subject.get("review_only") is not True:
            raise ValueError("invoke_plan_review_must_be_review_only")

        if subject.get("executed") is not False:
            raise ValueError("invoke_plan_review_must_not_claim_executed")

        if subject.get("execution_complete") is not False:
            raise ValueError("invoke_plan_review_must_not_claim_execution_complete")

        if subject.get("executable") is not False:
            raise ValueError("invoke_plan_review_must_not_be_executable")

        required_fields = (
            "action_id",
            "invoke_planned",
            "blocked",
            "reason",
            "derived_tool_name",
            "derived_operation",
            "authorization_status",
            "requires_approval",
        )
        for field_name in required_fields:
            if field_name not in subject:
                raise ValueError(f"invoke_plan_review_missing_{field_name}")

        invoke_planned = subject["invoke_planned"]
        if not isinstance(invoke_planned, bool):
            raise ValueError("invoke_plan_review_invoke_planned_must_be_bool")

        blocked = subject["blocked"]
        if not isinstance(blocked, bool):
            raise ValueError("invoke_plan_review_blocked_must_be_bool")

        if invoke_planned is blocked:
            raise ValueError("invoke_plan_review_invoke_planned_blocked_inconsistent")

        derived_operation = subject["derived_operation"]
        if not isinstance(derived_operation, str) or not derived_operation.strip():
            raise ValueError("invoke_plan_review_derived_operation_must_be_text")

        if derived_operation.strip() in BLOCKED_OPERATIONS:
            raise ValueError("unsafe_operation_for_invoke_contract")

        authorization_status = subject["authorization_status"]
        if authorization_status not in {"authorized", "blocked"}:
            raise ValueError("invoke_plan_review_authorization_status_invalid")

        return subject

    def _build_contract(self, invoke_plan: dict) -> ProviderInvokeContract:
        action_id = invoke_plan["action_id"]
        return ProviderInvokeContract(
            invoke_id=f"invoke-{action_id}",
            action_id=action_id,
            derived_operation=invoke_plan["derived_operation"],
            derived_tool_name=invoke_plan["derived_tool_name"],
            authorization_status=invoke_plan["authorization_status"],
            metadata={
                "invoke_plan_reason": invoke_plan["reason"],
                "requires_approval": invoke_plan["requires_approval"],
                "source_service": self.EXECUTION_INVOKE_PLAN_BRIDGE_SERVICE_NAME,
            },
        )

    def _invoke_ready(self, invoke_plan: dict) -> bool:
        return (
            invoke_plan["invoke_planned"] is True
            and invoke_plan["blocked"] is False
            and invoke_plan["authorization_status"] == "authorized"
        )
