# =========================================================
# FILE: core/services/action_status_linker.py
# JARVIS v3.5 - ACTION APPROVAL STATUS LINKAGE
# =========================================================
#
# CONTRACT:
# - Link approval decisions to ActionRecord status transitions only
# - No tool invocation, approval request creation, or runtime orchestration
# - No orchestrator, executor, or reasoning integration
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.approvals import ApprovalService
from core.services.runtime_store import RuntimeStore


DECISION_STATUS_MAP = {
    "approved": "approved",
    "rejected": "rejected",
    "expired": "cancelled",
}


class ActionStatusLinker:
    def __init__(self, runtime_store: RuntimeStore, approval_service: ApprovalService):
        if not isinstance(runtime_store, RuntimeStore):
            raise ValueError("runtime_store_must_be_runtime_store")
        if not isinstance(approval_service, ApprovalService):
            raise ValueError("approval_service_must_be_approval_service")

        self.runtime_store = runtime_store
        self.approval_service = approval_service

    def sync_action_status(self, action_id: str) -> dict:
        action = self._get_action(action_id)
        decision = self.approval_service.get_decision(action_id)

        if decision is None:
            return self._no_change(action, "no_decision")

        if decision.decision == "pending":
            return self._no_change(action, "pending_decision")

        new_status = DECISION_STATUS_MAP.get(decision.decision)
        if new_status is None:
            return self._no_change(action, "no_decision")

        transitioned = self.runtime_store.transition_action(action_id, new_status)
        return {
            "changed": True,
            "action_id": action_id,
            "from_status": action.status,
            "to_status": transitioned.status,
            "reason": decision.decision,
        }

    def _get_action(self, action_id):
        for record in self.runtime_store._read_state()["actions"]:
            if record["action_id"] == action_id:
                return ActionRecord.from_dict(record)

        raise ValueError("unknown_action_id")

    def _no_change(self, action, reason):
        return {
            "changed": False,
            "action_id": action.action_id,
            "from_status": action.status,
            "to_status": action.status,
            "reason": reason,
        }
