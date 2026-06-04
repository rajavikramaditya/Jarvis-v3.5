# =========================================================
# FILE: core/services/approval_gate.py
# JARVIS v3.5 - APPROVAL GATE SKELETON
# =========================================================
#
# CONTRACT:
# - Read-only approval gate over ApprovalService state
# - No tool execution, policy engine, runtime updates, or action mutation
# - No user I/O and no import-time filesystem writes
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.approvals import ApprovalService


WRITE_RISK_LEVELS = {
    "local_write",
    "external_write",
    "destructive",
}


class ApprovalGate:
    def __init__(self, approval_service: ApprovalService):
        if not isinstance(approval_service, ApprovalService):
            raise ValueError("approval_service_must_be_approval_service")
        self.approval_service = approval_service

    def can_proceed(self, action: ActionRecord) -> dict:
        risk_level = getattr(action, "risk_level", None)
        action_id = getattr(action, "action_id", None)

        if risk_level == "read":
            return self._result(
                allowed=True,
                reason="read_allowed",
                risk_level=risk_level,
                approval_id=None,
            )

        if risk_level not in WRITE_RISK_LEVELS:
            return self._result(
                allowed=False,
                reason="invalid_risk_level",
                risk_level=risk_level if isinstance(risk_level, str) else None,
                approval_id=action_id if isinstance(action_id, str) else None,
            )

        if not isinstance(action_id, str) or not action_id.strip():
            return self._result(
                allowed=False,
                reason="approval_required",
                risk_level=risk_level,
                approval_id=None,
            )

        decision = self.approval_service.get_decision(action_id)
        if decision is None:
            return self._result(
                allowed=False,
                reason="approval_required",
                risk_level=risk_level,
                approval_id=action_id,
            )

        return self._decision_result(action_id, risk_level, decision.decision)

    def _decision_result(self, approval_id, risk_level, decision):
        if decision == "approved":
            return self._result(
                allowed=True,
                reason="approved",
                risk_level=risk_level,
                approval_id=approval_id,
            )

        if decision in {"rejected", "expired", "pending"}:
            return self._result(
                allowed=False,
                reason=decision,
                risk_level=risk_level,
                approval_id=approval_id,
            )

        return self._result(
            allowed=False,
            reason="invalid_risk_level",
            risk_level=risk_level,
            approval_id=approval_id,
        )

    def _result(self, allowed, reason, risk_level, approval_id):
        return {
            "allowed": allowed,
            "reason": reason,
            "risk_level": risk_level,
            "approval_id": approval_id,
        }
