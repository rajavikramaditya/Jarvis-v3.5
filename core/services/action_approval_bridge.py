# =========================================================
# FILE: core/services/action_approval_bridge.py
# JARVIS v3.5 - ACTION APPROVAL BRIDGE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Review-only bridge from materialized ActionRecord into the existing
#   policy and approval gate subsystem
# - Uses PolicyService, ApprovalGate, and ActionApprovalLinker read paths only
# - No approval mutation, persistence, tool execution, or runtime integration
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.policy import PolicyService


class ActionApprovalBridge:
    SERVICE_NAME = "action_approval_bridge"
    ACTION_MATERIALIZER_SERVICE_NAME = "action_materializer"

    def __init__(
        self,
        policy_service: PolicyService | None = None,
        approval_service: ApprovalService | None = None,
        approval_gate: ApprovalGate | None = None,
        action_approval_linker: ActionApprovalLinker | None = None,
    ):
        self.policy_service = policy_service or PolicyService()
        approval_service = approval_service or ApprovalService(
            "action-approval-bridge-review-only.json",
        )

        if approval_gate is not None and not isinstance(approval_gate, ApprovalGate):
            raise ValueError("approval_gate_must_be_approval_gate")
        if action_approval_linker is not None and not isinstance(
            action_approval_linker,
            ActionApprovalLinker,
        ):
            raise ValueError("action_approval_linker_must_be_action_approval_linker")

        self.approval_service = approval_service
        self.approval_gate = approval_gate or ApprovalGate(approval_service)
        self.action_approval_linker = action_approval_linker or ActionApprovalLinker(
            approval_service,
        )

    def review(self, subject) -> dict:
        action = self._resolve_action(subject)
        policy = self.policy_service.classify_action(action)
        gate = self.approval_gate.can_proceed(action)
        approval_request = self.action_approval_linker.get_request_for_action(action)

        return {
            "service": self.SERVICE_NAME,
            "action_id": action.action_id,
            "task_id": action.task_id,
            "kind": action.kind,
            "status": action.status,
            "policy": policy,
            "gate": gate,
            "approval_request": (
                approval_request.to_dict() if approval_request is not None else None
            ),
            "review_only": True,
            "approval_mutated": False,
            "persisted": False,
            "executed": False,
            "action_execution_complete": False,
        }

    def _resolve_action(self, subject) -> ActionRecord:
        if isinstance(subject, ActionRecord):
            return subject

        if isinstance(subject, dict):
            if subject.get("service") == self.ACTION_MATERIALIZER_SERVICE_NAME:
                return self._action_from_materializer_output(subject)

            if "action_id" in subject and "task_id" in subject and "kind" in subject:
                return ActionRecord.from_dict(subject)

        raise ValueError("subject_must_be_materialized_action_record")

    def _action_from_materializer_output(self, materialization_output: dict) -> ActionRecord:
        if materialization_output.get("executed") is not False:
            raise ValueError("materialization_must_not_claim_executed")

        if materialization_output.get("action_execution_complete") is not False:
            raise ValueError("materialization_must_not_claim_execution_complete")

        action_payload = materialization_output.get("action")
        if not isinstance(action_payload, dict):
            raise ValueError("materialization_output_must_contain_action_dict")

        return ActionRecord.from_dict(action_payload)
