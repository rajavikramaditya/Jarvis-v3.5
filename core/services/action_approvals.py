# =========================================================
# FILE: core/services/action_approvals.py
# JARVIS v3.5 - ACTION APPROVAL LINKAGE
# =========================================================
#
# CONTRACT:
# - Canonical request-only linkage from ActionRecord to ApprovalRequest
# - No tool execution, gate calls, runtime updates, or action mutation
# - No user I/O and no import-time filesystem writes
# =========================================================

from core.contracts.approvals import ApprovalRequest
from core.contracts.runtime import ActionRecord
from core.services.approvals import ApprovalService


APPROVAL_REQUIRED_RISKS = {
    "local_write",
    "external_write",
    "destructive",
}


class ActionApprovalLinker:
    def __init__(self, approval_service: ApprovalService):
        if not isinstance(approval_service, ApprovalService):
            raise ValueError("approval_service_must_be_approval_service")
        self.approval_service = approval_service

    def ensure_request_for_action(
        self,
        action: ActionRecord,
        requested_by: str = "runtime",
    ) -> ApprovalRequest | None:
        self._validate_action(action)

        if action.risk_level == "read":
            return None

        if action.risk_level not in APPROVAL_REQUIRED_RISKS:
            raise ValueError("invalid_risk_level")

        existing = self.get_request_for_action(action)
        if existing is not None:
            return existing

        request = ApprovalRequest(
            approval_id=action.action_id,
            action_id=action.action_id,
            requested_by=requested_by,
            risk_level=action.risk_level,
            reason=f"Approval required for action {action.action_id}",
        )
        return self.approval_service.create_request(request)

    def get_request_for_action(self, action: ActionRecord) -> ApprovalRequest | None:
        self._validate_action(action)
        return self.approval_service.get_request(action.action_id)

    def _validate_action(self, action):
        if not isinstance(action, ActionRecord):
            raise ValueError("action_must_be_action_record")
