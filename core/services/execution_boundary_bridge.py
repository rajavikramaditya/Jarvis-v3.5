# =========================================================
# FILE: core/services/execution_boundary_bridge.py
# JARVIS v3.5 - EXECUTION BOUNDARY BRIDGE DRY-RUN FOUNDATION
# =========================================================
#
# CONTRACT:
# - Review-only bridge from PolicyExecutionBridge output into the existing
#   ExecutionBoundary dry-run path via ToolInvoker
# - No real tool execution, approval mutation, persistence, or runtime integration
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.execution_boundary import ExecutionBoundary
from core.services.policy import PolicyService
from core.services.tool_invoker import ToolInvoker
from core.services.tool_registry import ToolRegistryService


KIND_DRY_RUN_CALLS = {
    "ask_user": {
        "tool": "legacy.file.exists",
        "operation": "exists",
    },
    "verify": {
        "tool": "legacy.file.exists",
        "operation": "exists",
    },
}


class _DryRunReviewToolProvider:
    def __init__(self, specs):
        self.specs = specs
        self.invoked = 0

    def describe_tools(self, scope=None):
        return [dict(spec) for spec in self.specs]

    def invoke(self, call):
        self.invoked += 1
        return {"success": True}


class ExecutionBoundaryBridge:
    SERVICE_NAME = "execution_boundary_bridge"
    POLICY_EXECUTION_BRIDGE_SERVICE_NAME = "policy_execution_bridge"

    def __init__(
        self,
        execution_boundary: ExecutionBoundary | None = None,
        approval_service: ApprovalService | None = None,
    ):
        if execution_boundary is not None and not isinstance(
            execution_boundary,
            ExecutionBoundary,
        ):
            raise ValueError("execution_boundary_must_be_execution_boundary")

        approval_service = approval_service or ApprovalService(
            "execution-boundary-bridge-dry-run.json",
        )
        self.approval_service = approval_service
        self.execution_boundary = execution_boundary or self._default_execution_boundary(
            approval_service,
        )

    def review(self, subject) -> dict:
        policy_review = self._resolve_policy_execution_review(subject)
        action = self._action_from_policy_review(policy_review)
        call = self._dry_run_call(action)
        boundary_result = self.execution_boundary.execute(action, call)

        if boundary_result.get("status") != "dry_run":
            raise ValueError("execution_boundary_must_remain_dry_run")

        return {
            "service": self.SERVICE_NAME,
            "action_id": action.action_id,
            "task_id": action.task_id,
            "kind": action.kind,
            "status": action.status,
            "call": call,
            "boundary": boundary_result,
            "review_only": True,
            "dry_run": True,
            "executed": False,
            "persisted": False,
            "approval_mutated": False,
            "action_execution_complete": False,
        }

    def _default_execution_boundary(
        self,
        approval_service: ApprovalService,
    ) -> ExecutionBoundary:
        registry = ToolRegistryService()
        provider = _DryRunReviewToolProvider(
            [
                {
                    "name": "legacy.file.exists",
                    "operation": "exists",
                    "risk_level": "read",
                },
            ],
        )
        registry.register_provider("legacy", provider)
        tool_invoker = ToolInvoker(
            registry=registry,
            policy=PolicyService(),
            approval_gate=ApprovalGate(approval_service),
            action_approval_linker=ActionApprovalLinker(approval_service),
        )
        return ExecutionBoundary(tool_invoker)

    def _resolve_policy_execution_review(self, subject) -> dict:
        if not isinstance(subject, dict):
            raise ValueError("subject_must_be_policy_execution_bridge_review")

        if subject.get("service") != self.POLICY_EXECUTION_BRIDGE_SERVICE_NAME:
            raise ValueError("subject_must_be_policy_execution_bridge_review")

        if subject.get("review_only") is not True:
            raise ValueError("policy_execution_review_must_be_review_only")

        if subject.get("executed") is not False:
            raise ValueError("policy_execution_review_must_not_claim_executed")

        if subject.get("action_execution_complete") is not False:
            raise ValueError(
                "policy_execution_review_must_not_claim_execution_complete",
            )

        if subject.get("approval_mutated") is not False:
            raise ValueError("policy_execution_review_must_not_claim_approval_mutation")

        if subject.get("persisted") is not False:
            raise ValueError("policy_execution_review_must_not_claim_persisted")

        if subject.get("executable") is not False:
            raise ValueError("policy_execution_review_must_not_be_executable")

        if "dry_run" in subject:
            raise ValueError("policy_execution_review_must_not_claim_dry_run")

        if subject.get("ready") is not True:
            raise ValueError("policy_execution_review_must_be_ready")

        if subject.get("blocked") is not False:
            raise ValueError("policy_execution_review_must_not_be_blocked")

        required_fields = (
            "action_id",
            "task_id",
            "kind",
            "status",
            "policy",
            "gate",
            "readiness",
        )
        for field_name in required_fields:
            if field_name not in subject:
                raise ValueError(f"policy_execution_review_missing_{field_name}")

        readiness = subject["readiness"]
        if not isinstance(readiness, dict):
            raise ValueError("policy_execution_review_readiness_must_be_dict")

        if readiness.get("safe") is not True:
            raise ValueError("policy_execution_review_must_be_safe")

        if not isinstance(subject["policy"], dict):
            raise ValueError("policy_execution_review_policy_must_be_dict")

        if not isinstance(subject["gate"], dict):
            raise ValueError("policy_execution_review_gate_must_be_dict")

        return subject

    def _action_from_policy_review(self, policy_review: dict) -> ActionRecord:
        policy = policy_review["policy"]
        risk_level = policy.get("risk_level")
        if not isinstance(risk_level, str) or not risk_level.strip():
            raise ValueError("policy_execution_review_policy_must_include_risk_level")

        return ActionRecord(
            action_id=policy_review["action_id"],
            task_id=policy_review["task_id"],
            kind=policy_review["kind"],
            status=policy_review["status"],
            risk_level=risk_level.strip(),
            created_at=f"policy-reviewed-{policy_review['action_id']}",
        )

    def _dry_run_call(self, action: ActionRecord) -> dict:
        call = KIND_DRY_RUN_CALLS.get(action.kind)
        if call is None:
            raise ValueError("unsupported_action_kind_for_dry_run_review")

        return dict(call)
