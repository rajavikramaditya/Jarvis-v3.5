# =========================================================
# FILE: core/services/autonomy_proposal_store.py
# JARVIS v3.5 - AUTONOMY PROPOSAL STORE (Phase 17)
# =========================================================
#
# CONTRACT:
# - Durable autonomy proposal records and global enable/disable setting.
# - No execution, scheduling, or background behavior.
# =========================================================

import json
from pathlib import Path


class AutonomyProposalStore:
    def __init__(self, path):
        self.path = Path(path)

    def is_enabled(self) -> bool:
        return bool(self._read_state()["settings"].get("enabled", False))

    def set_enabled(self, enabled: bool) -> dict:
        if not isinstance(enabled, bool):
            raise ValueError("enabled_must_be_bool")
        state = self._read_state()
        state["settings"]["enabled"] = enabled
        self._write_state(state)
        return dict(state["settings"])

    def get_settings(self) -> dict:
        return dict(self._read_state()["settings"])

    def save_proposal(self, proposal: dict) -> dict:
        if not isinstance(proposal, dict):
            raise ValueError("proposal_must_be_dict")
        proposal_id = proposal.get("proposal_id")
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            raise ValueError("missing_proposal_id")

        state = self._read_state()
        records = [
            record
            for record in state["proposals"]
            if record.get("proposal_id") != proposal_id
        ]
        records.append(dict(proposal))
        state["proposals"] = records
        self._write_state(state)
        return dict(proposal)

    def get_proposal(self, proposal_id: str) -> dict | None:
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            raise ValueError("missing_proposal_id")
        for record in self._read_state()["proposals"]:
            if record.get("proposal_id") == proposal_id.strip():
                return dict(record)
        return None

    def list_proposals(self, *, status: str | None = None) -> list[dict]:
        proposals = [dict(record) for record in self._read_state()["proposals"]]
        if status is None:
            return proposals
        if not isinstance(status, str) or not status.strip():
            raise ValueError("invalid_status")
        return [proposal for proposal in proposals if proposal.get("status") == status.strip()]

    def _read_state(self):
        if not self.path.exists():
            return self._empty_state()

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, dict):
            raise ValueError("autonomy_store_state_must_be_dict")

        state = self._empty_state()
        settings = payload.get("settings", {})
        if not isinstance(settings, dict):
            raise ValueError("settings_must_be_dict")
        state["settings"] = dict(settings)

        proposals = payload.get("proposals", [])
        if not isinstance(proposals, list):
            raise ValueError("proposals_must_be_list")
        state["proposals"] = [dict(record) for record in proposals]
        return state

    def _write_state(self, state):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")

    def _empty_state(self):
        return {
            "settings": {"enabled": False},
            "proposals": [],
        }
