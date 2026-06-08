# =========================================================
# FILE: core/services/controlled_autonomy_service.py
# JARVIS v3.5 - CONTROLLED AUTONOMY SERVICE (Phase 17)
# =========================================================
#
# CONTRACT:
# - Approval-first proactive autonomy proposals only.
# - No automatic execution, background loops, or unsupervised side effects.
# - Approved proposals may be converted to goals via explicit execute call.
# - All proposal lifecycle events are logged append-only.
# =========================================================

from uuid import uuid4

from core.services.autonomy_event_log import AutonomyEventLog
from core.services.autonomy_proposal_store import AutonomyProposalStore


class ControlledAutonomyService:
    SERVICE_NAME = "controlled_autonomy_service"
    STATUS_PROPOSED = "proposed"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_EXPIRED = "expired"
    PROPOSAL_STATUSES = {
        STATUS_PROPOSED,
        STATUS_APPROVED,
        STATUS_REJECTED,
        STATUS_EXPIRED,
    }
    ALLOWED_RISK_LEVELS = {"read"}

    def __init__(
        self,
        store: AutonomyProposalStore,
        event_log: AutonomyEventLog | None = None,
    ):
        if not isinstance(store, AutonomyProposalStore):
            raise ValueError("store_must_be_autonomy_proposal_store")
        if event_log is not None and not isinstance(event_log, AutonomyEventLog):
            raise ValueError("event_log_must_be_autonomy_event_log")
        self.store = store
        self.event_log = event_log or AutonomyEventLog()

    def get_settings(self) -> dict:
        settings = self.store.get_settings()
        settings["enabled"] = self.store.is_enabled()
        return settings

    def enable(self) -> dict:
        settings = self.store.set_enabled(True)
        self._log("autonomy_enabled", {"enabled": True})
        return settings

    def disable(self) -> dict:
        settings = self.store.set_enabled(False)
        self._log("autonomy_disabled", {"enabled": False})
        return settings

    def create_proposal(
        self,
        *,
        goal_input: dict,
        suggestion_text: str,
        risk_level: str = "read",
        metadata=None,
    ) -> dict:
        if not self.store.is_enabled():
            raise ValueError("autonomy_disabled")
        normalized_goal = self._validate_goal_input(goal_input)
        suggestion = self._require_text(suggestion_text, "suggestion_text")
        normalized_risk = self._validate_risk_level(risk_level)

        proposal = {
            "proposal_id": f"autonomy-proposal-{uuid4()}",
            "service": self.SERVICE_NAME,
            "status": self.STATUS_PROPOSED,
            "goal_input": normalized_goal,
            "suggestion_text": suggestion,
            "risk_level": normalized_risk,
            "metadata": dict(metadata or {}),
            "decided_by": None,
            "decision_rationale": None,
            "run_id": None,
        }
        saved = self.store.save_proposal(proposal)
        self._log(
            "proposal_created",
            {
                "proposal_id": saved["proposal_id"],
                "status": saved["status"],
                "risk_level": saved["risk_level"],
            },
        )
        return saved

    def approve(self, proposal_id: str, *, decided_by: str, rationale: str = "") -> dict:
        self._require_autonomy_enabled_for_decisions()
        proposal = self._require_proposal(proposal_id)
        self._require_status(proposal, self.STATUS_PROPOSED)
        updated = self._save_decision(
            proposal,
            status=self.STATUS_APPROVED,
            decided_by=decided_by,
            rationale=rationale,
        )
        self._log(
            "proposal_approved",
            {
                "proposal_id": updated["proposal_id"],
                "decided_by": updated["decided_by"],
            },
        )
        return updated

    def reject(self, proposal_id: str, *, decided_by: str, rationale: str = "") -> dict:
        self._require_autonomy_enabled_for_decisions()
        proposal = self._require_proposal(proposal_id)
        self._require_status(proposal, self.STATUS_PROPOSED)
        updated = self._save_decision(
            proposal,
            status=self.STATUS_REJECTED,
            decided_by=decided_by,
            rationale=rationale,
        )
        self._log(
            "proposal_rejected",
            {
                "proposal_id": updated["proposal_id"],
                "decided_by": updated["decided_by"],
            },
        )
        return updated

    def expire(self, proposal_id: str, *, rationale: str = "expired") -> dict:
        proposal = self._require_proposal(proposal_id)
        if proposal["status"] not in {self.STATUS_PROPOSED, self.STATUS_APPROVED}:
            raise ValueError("proposal_not_expirable")
        updated = self._save_decision(
            proposal,
            status=self.STATUS_EXPIRED,
            decided_by="system",
            rationale=rationale,
        )
        self._log(
            "proposal_expired",
            {"proposal_id": updated["proposal_id"], "rationale": rationale},
        )
        return updated

    def list_proposals(self, *, status: str | None = None) -> list[dict]:
        return self.store.list_proposals(status=status)

    def list_events(self) -> list[dict]:
        return self.event_log.list_events()

    def to_goal(self, proposal_id: str) -> dict:
        proposal = self._require_proposal(proposal_id)
        self._require_status(proposal, self.STATUS_APPROVED)
        return dict(proposal["goal_input"])

    def get_proposal(self, proposal_id: str) -> dict:
        return self._require_proposal(proposal_id)

    def mark_executed(self, proposal_id: str, *, run_id: str | None) -> dict:
        proposal = self._require_proposal(proposal_id)
        self._require_status(proposal, self.STATUS_APPROVED)
        updated = dict(proposal)
        updated["run_id"] = run_id
        updated["executed"] = True
        saved = self.store.save_proposal(updated)
        self._log(
            "proposal_executed",
            {
                "proposal_id": saved["proposal_id"],
                "run_id": run_id,
            },
        )
        return saved

    def _save_decision(self, proposal, *, status, decided_by, rationale) -> dict:
        updated = dict(proposal)
        updated["status"] = status
        updated["decided_by"] = self._require_text(decided_by, "decided_by")
        updated["decision_rationale"] = rationale or ""
        return self.store.save_proposal(updated)

    def _require_proposal(self, proposal_id: str) -> dict:
        proposal = self.store.get_proposal(proposal_id)
        if proposal is None:
            raise ValueError("proposal_not_found")
        return proposal

    def _require_status(self, proposal: dict, expected: str) -> None:
        if proposal.get("status") != expected:
            raise ValueError("invalid_proposal_status")

    def _require_autonomy_enabled_for_decisions(self) -> None:
        if not self.store.is_enabled():
            raise ValueError("autonomy_disabled")

    def _validate_goal_input(self, goal_input) -> dict:
        if not isinstance(goal_input, dict):
            raise ValueError("goal_input_must_be_dict")
        goal = goal_input.get("goal")
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("goal_required")
        path = goal_input.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("path_must_be_text")
        return {"goal": goal.strip(), "path": path.strip()}

    def _validate_risk_level(self, risk_level: str) -> str:
        normalized = self._require_text(risk_level, "risk_level")
        if normalized not in self.ALLOWED_RISK_LEVELS:
            raise ValueError("unsupported_autonomy_risk_level")
        return normalized

    def _log(self, event_type: str, payload: dict) -> None:
        self.event_log.append(
            {
                "event_type": event_type,
                "service": self.SERVICE_NAME,
                **payload,
            },
        )

    def _require_text(self, value, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"missing_{field_name}")
        return value.strip()
