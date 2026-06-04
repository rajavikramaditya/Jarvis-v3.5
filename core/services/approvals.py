# =========================================================
# FILE: core/services/approvals.py
# JARVIS v3.5 - APPROVAL STATE SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Durable approval request/decision state only
# - No approval gate, policy engine, tool execution, or runtime integration
# - No user I/O and no import-time filesystem writes
# =========================================================

import json
from pathlib import Path

from core.contracts.approvals import ApprovalDecision, ApprovalRequest


FINAL_DECISIONS = {
    "approved",
    "rejected",
    "expired",
}


class ApprovalService:
    def __init__(self, path):
        self.path = Path(path)

    def create_request(self, request: ApprovalRequest) -> ApprovalRequest:
        if not isinstance(request, ApprovalRequest):
            raise ValueError("request_must_be_approval_request")

        state = self._read_state()
        state["requests"].append(request.to_dict())
        self._write_state(state)
        return request

    def get_request(self, approval_id: str) -> ApprovalRequest | None:
        for record in self._read_state()["requests"]:
            if record["approval_id"] == approval_id:
                return ApprovalRequest.from_dict(record)
        return None

    def record_decision(self, decision: ApprovalDecision) -> ApprovalDecision:
        if not isinstance(decision, ApprovalDecision):
            raise ValueError("decision_must_be_approval_decision")

        state = self._read_state()
        state["decisions"].append(decision.to_dict())
        self._write_state(state)
        return decision

    def get_decision(self, approval_id: str) -> ApprovalDecision | None:
        for record in reversed(self._read_state()["decisions"]):
            if record["approval_id"] == approval_id:
                return ApprovalDecision.from_dict(record)
        return None

    def list_pending(self) -> list[ApprovalRequest]:
        state = self._read_state()
        decisions_by_id = self._latest_decisions_by_id(state["decisions"])
        pending = []

        for record in state["requests"]:
            decision = decisions_by_id.get(record["approval_id"])
            if decision is None or decision["decision"] not in FINAL_DECISIONS:
                pending.append(ApprovalRequest.from_dict(record))

        return pending

    def _latest_decisions_by_id(self, decisions):
        latest = {}
        for decision in decisions:
            latest[decision["approval_id"]] = decision
        return latest

    def _read_state(self):
        if not self.path.exists():
            return self._empty_state()

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, dict):
            raise ValueError("approval_service_state_must_be_dict")

        state = self._empty_state()
        for key in state:
            records = payload.get(key, [])
            if not isinstance(records, list):
                raise ValueError(f"{key}_must_be_list")
            state[key] = [dict(record) for record in records]

        return state

    def _write_state(self, state):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")

    def _empty_state(self):
        return {
            "requests": [],
            "decisions": [],
        }
