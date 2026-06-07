# =========================================================
# FILE: core/services/execution_dry_run_harness.py
# JARVIS v3.5 - EXECUTION DRY-RUN HARNESS FOUNDATION
# =========================================================
#
# CONTRACT:
# - Compose ActionSelection output through materialize → approval → policy →
#   execution-boundary dry-run review chain
# - Reuses existing bridge services; no parallel execution path
# - No real tool execution, approval mutation, persistence, or runtime integration
# =========================================================

from core.services.action_approval_bridge import ActionApprovalBridge
from core.services.action_materializer import ActionMaterializer
from core.services.approvals import ApprovalService
from core.services.execution_boundary_bridge import ExecutionBoundaryBridge
from core.services.policy_execution_bridge import PolicyExecutionBridge


class ExecutionDryRunHarness:
    SERVICE_NAME = "execution_dry_run_harness"
    ACTION_SELECTION_SERVICE_NAME = "action_selection"

    def __init__(
        self,
        materializer: ActionMaterializer | None = None,
        approval_bridge: ActionApprovalBridge | None = None,
        policy_bridge: PolicyExecutionBridge | None = None,
        boundary_bridge: ExecutionBoundaryBridge | None = None,
        approval_service: ApprovalService | None = None,
    ):
        if materializer is not None and not isinstance(materializer, ActionMaterializer):
            raise ValueError("materializer_must_be_action_materializer")
        if approval_bridge is not None and not isinstance(
            approval_bridge,
            ActionApprovalBridge,
        ):
            raise ValueError("approval_bridge_must_be_action_approval_bridge")
        if policy_bridge is not None and not isinstance(
            policy_bridge,
            PolicyExecutionBridge,
        ):
            raise ValueError("policy_bridge_must_be_policy_execution_bridge")
        if boundary_bridge is not None and not isinstance(
            boundary_bridge,
            ExecutionBoundaryBridge,
        ):
            raise ValueError("boundary_bridge_must_be_execution_boundary_bridge")
        if approval_service is not None and not isinstance(
            approval_service,
            ApprovalService,
        ):
            raise ValueError("approval_service_must_be_approval_service")

        approval_service = approval_service or ApprovalService(
            "execution-dry-run-harness-review-only.json",
        )

        self.materializer = materializer or ActionMaterializer()
        self.approval_bridge = approval_bridge or ActionApprovalBridge(
            approval_service=approval_service,
        )
        self.policy_bridge = policy_bridge or PolicyExecutionBridge(
            approval_service=approval_service,
        )
        self.boundary_bridge = boundary_bridge or ExecutionBoundaryBridge(
            approval_service=approval_service,
        )

    def review(self, action_selection_output: dict) -> dict:
        self._validate_action_selection_output(action_selection_output)

        materialized_action = self.materializer.materialize(action_selection_output)
        approval_review = self.approval_bridge.review(materialized_action)
        policy_review = self.policy_bridge.review_readiness(approval_review)
        boundary_review = self.boundary_bridge.review(policy_review)

        return {
            "service": self.SERVICE_NAME,
            "plan_id": action_selection_output.get("plan_id"),
            "run_id": action_selection_output.get("run_id"),
            "materialized_action": materialized_action,
            "approval_review": approval_review,
            "policy_review": policy_review,
            "boundary_review": boundary_review,
            "review_only": True,
            "dry_run": True,
            "executed": False,
            "persisted": False,
            "execution_complete": False,
        }

    def _validate_action_selection_output(self, action_selection_output) -> None:
        if not isinstance(action_selection_output, dict):
            raise ValueError("action_selection_output_must_be_dict")

        if action_selection_output.get("service") != self.ACTION_SELECTION_SERVICE_NAME:
            raise ValueError(
                "action_selection_output_must_be_from_action_selection_service",
            )

        if action_selection_output.get("action_execution_complete") is not False:
            raise ValueError("action_selection_must_not_claim_execution_complete")

        if action_selection_output.get("executed") is not False:
            raise ValueError("action_selection_must_not_claim_executed")

        if action_selection_output.get("persisted") is True:
            raise ValueError("action_selection_must_not_claim_persisted")

        selected_action = action_selection_output.get("selected_action")
        if not isinstance(selected_action, dict):
            raise ValueError("action_selection_output_must_contain_selected_action")
