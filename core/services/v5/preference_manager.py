# JARVIS v5 - OWNER PREFERENCE MANAGER FOUNDATION (Phase 6)

from __future__ import annotations

import json
import re
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.memory import MemoryItem
from core.contracts.v5._validators import V5_PREFERENCE_KEYS
from core.contracts.v5.preferences import (
    OwnerPreferenceApplyResult,
    OwnerPreferenceItem,
    OwnerPreferencePage,
    OwnerPreferenceSummary,
    OwnerPreferenceUpdateProposal,
)
from core.services.approvals import ApprovalService
from core.services.memory import MemoryService

DEFAULT_PREFERENCES: dict[str, str] = {
    "display_mode": "cli",
    "status_verbosity": "normal",
    "notification_level": "standard",
}

PREFERENCE_CATEGORIES: dict[str, str] = {
    "display_mode": "interface",
    "status_verbosity": "interface",
    "default_base_dir_hint": "workspace",
    "notification_level": "notifications",
}

ALLOWED_VALUES: dict[str, set[str]] = {
    "display_mode": {"cli", "compact", "verbose"},
    "status_verbosity": {"quiet", "normal", "verbose"},
    "notification_level": {"minimal", "standard", "detailed"},
}

SENSITIVE_KEYS = {"default_base_dir_hint"}

HIGH_RISK_KEYS = {"default_base_dir_hint"}

BLOCKED_VALUE_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bautonomy\b",
        r"\boverride\b",
        r"\bbypass\b",
        r"\bdisable[_\s-]?safety\b",
        r"\bunrestricted\b",
        r"\ball[_\s-]?rules\b",
        r"\*",
        r"^\s*\.\.\s*$",
    )
)

MAX_VALUE_LENGTH = 260


class OwnerPreferenceManagerService:
    SERVICE_NAME = "v5_preference_manager"

    def __init__(
        self,
        *,
        memory_path: str | Path,
        approvals_path: str | Path | None = None,
    ):
        self.memory_path = Path(memory_path)
        self.approvals_path = Path(approvals_path) if approvals_path is not None else None

    def build_summary(self) -> OwnerPreferenceSummary:
        return self.build_preference_page().summary

    def build_preference_page(self) -> OwnerPreferencePage:
        preferences, provenance, skipped_malformed, notes = self._load_preference_snapshot()
        items = [
            self._build_preference_item(key, value, provenance.get(key, {}))
            for key, value in sorted(preferences.items())
        ]
        summary_text = _build_page_summary(preferences, notes)
        summary = OwnerPreferenceSummary(
            preferences=preferences,
            summary=summary_text,
            read_only=True,
            update_requires_approval=True,
            source_reference=_memory_source_reference(self.memory_path),
        )
        return OwnerPreferencePage(
            summary=summary,
            items=items,
            skipped_malformed=skipped_malformed,
        )

    def propose_update(
        self,
        *,
        preference_key: str,
        proposed_value: str,
    ) -> OwnerPreferenceUpdateProposal:
        current_preferences, _, _, _ = self._load_preference_snapshot()
        current_value = current_preferences.get(preference_key)
        rejection_reason = _validate_proposed_update(preference_key, proposed_value)
        if rejection_reason is not None:
            normalized_value = proposed_value.strip() if isinstance(proposed_value, str) else "invalid"
            return OwnerPreferenceUpdateProposal(
                preference_key=preference_key if isinstance(preference_key, str) and preference_key.strip() else "unknown",
                proposed_value=normalized_value or "invalid",
                current_value=current_value,
                status="rejected",
                risk_level=_risk_level_for_key(preference_key)
                if preference_key in V5_PREFERENCE_KEYS
                else "high",
                approval_required=True,
                summary=f"Preference update rejected for {preference_key}.",
                rejection_reason=rejection_reason,
            )

        risk_level = _risk_level_for_key(preference_key)
        approval_required = True
        return OwnerPreferenceUpdateProposal(
            preference_key=preference_key,
            proposed_value=proposed_value.strip(),
            current_value=current_value,
            status="pending_approval",
            risk_level=risk_level,
            approval_required=approval_required,
            summary=(
                f"Preference update candidate for {preference_key}; "
                f"approval required before persistence."
            ),
            audit_reference=f"preference_proposal://{preference_key}",
        )

    def apply_approved_update(
        self,
        proposal: OwnerPreferenceUpdateProposal,
        *,
        approval_id: str,
    ) -> OwnerPreferenceApplyResult:
        if not isinstance(proposal, OwnerPreferenceUpdateProposal):
            raise ValueError("proposal_must_be_owner_preference_update_proposal")

        if proposal.status == "rejected":
            return OwnerPreferenceApplyResult(
                proposal_id=proposal.proposal_id,
                status="rejected",
                summary="Rejected proposal cannot be applied.",
                approval_id=approval_id,
                audit_reference=proposal.audit_reference,
            )

        if proposal.status != "pending_approval":
            return OwnerPreferenceApplyResult(
                proposal_id=proposal.proposal_id,
                status="rejected",
                summary="Only pending approval proposals can be applied.",
                approval_id=approval_id,
                audit_reference=proposal.audit_reference,
            )

        if self.approvals_path is None:
            return OwnerPreferenceApplyResult(
                proposal_id=proposal.proposal_id,
                status="rejected",
                summary="Approval service not configured for preference persistence.",
                approval_id=approval_id,
                audit_reference=proposal.audit_reference,
            )

        decision = ApprovalService(self.approvals_path).get_decision(approval_id)
        if decision is None or decision.decision != "approved":
            return OwnerPreferenceApplyResult(
                proposal_id=proposal.proposal_id,
                status="rejected",
                summary="Approved decision required before preference persistence.",
                approval_id=approval_id,
                audit_reference=proposal.audit_reference,
            )

        rejection_reason = _validate_proposed_update(proposal.preference_key, proposal.proposed_value)
        if rejection_reason is not None:
            return OwnerPreferenceApplyResult(
                proposal_id=proposal.proposal_id,
                status="rejected",
                summary=f"Proposal failed re-validation: {rejection_reason}",
                approval_id=approval_id,
                audit_reference=proposal.audit_reference,
            )

        memory_item = MemoryItem(
            memory_kind="profile",
            scope="user",
            title=f"Owner preference: {proposal.preference_key}",
            content_text=proposal.proposed_value,
            summary_text=(
                f"v5 owner preference {proposal.preference_key}={proposal.proposed_value}; "
                f"approval_id={approval_id}; proposal_id={proposal.proposal_id}"
            ),
            confidence=1.0,
            preference_key=proposal.preference_key,
            preference_value=proposal.proposed_value,
            preference_category=PREFERENCE_CATEGORIES.get(proposal.preference_key, "owner"),
            source="v5_preference_manager",
        )
        saved = MemoryService(self.memory_path).save(memory_item)
        audit_reference = (
            f"preference_apply://approval/{approval_id}/memory/{saved.memory_id}"
        )
        return OwnerPreferenceApplyResult(
            proposal_id=proposal.proposal_id,
            status="applied",
            summary=f"Preference {proposal.preference_key} persisted after approval.",
            approval_id=approval_id,
            memory_id=saved.memory_id,
            audit_reference=audit_reference,
        )

    def _load_preference_snapshot(
        self,
    ) -> tuple[dict[str, str], dict[str, dict], int, dict]:
        preferences = dict(DEFAULT_PREFERENCES)
        provenance: dict[str, dict] = {
            key: {"source": "default", "reference": None}
            for key in preferences
        }
        notes: dict = {"warnings": []}
        skipped_malformed = 0

        records, load_notes, skipped = self._load_memory_records()
        skipped_malformed += skipped
        notes.update(load_notes)

        for record in records:
            item, malformed = _memory_record_to_preference(record)
            if malformed:
                skipped_malformed += 1
                continue
            if item is None:
                continue
            key, value, memory_id = item
            preferences[key] = value
            provenance[key] = {
                "source": "memory_profile",
                "reference": _memory_item_reference(self.memory_path, memory_id),
            }

        return preferences, provenance, skipped_malformed, notes

    def _load_memory_records(self) -> tuple[list[dict], dict, int]:
        notes: dict = {"warnings": []}
        if not self.memory_path.exists():
            notes["source_missing"] = True
            return [], notes, 0

        try:
            payload = json.loads(self.memory_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return [], notes, 0

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            notes["warnings"].append("memory_store_payload_not_dict")
            return [], notes, 0

        items = payload.get("items", [])
        if not isinstance(items, list):
            notes["warnings"].append("memory_store_items_not_list")
            return [], notes, 0

        skipped = 0
        records: list[dict] = []
        for record in items:
            if not isinstance(record, dict):
                skipped += 1
                continue
            records.append(dict(record))
        return records, notes, skipped

    def _build_preference_item(
        self,
        preference_key: str,
        value: str,
        provenance: dict,
    ) -> OwnerPreferenceItem:
        sensitivity = _sensitivity_for_key(preference_key)
        approval_needed = True
        category = PREFERENCE_CATEGORIES.get(preference_key, "owner")
        provenance_source = provenance.get("source")
        provenance_reference = provenance.get("reference")
        return OwnerPreferenceItem(
            preference_key=preference_key,
            category=category,
            value=value,
            summary=(
                f"{preference_key}={value}; category={category}; "
                f"sensitivity={sensitivity}; approval_needed={approval_needed}"
            ),
            sensitivity=sensitivity,
            approval_needed=approval_needed,
            provenance_source=provenance_source,
            provenance_reference=provenance_reference,
        )


def _memory_record_to_preference(record: dict) -> tuple[tuple[str, str, str] | None, bool]:
    try:
        memory = MemoryItem.from_dict(record)
    except ValueError:
        return None, True

    if memory.memory_kind != "profile":
        return None, False
    if memory.preference_key not in V5_PREFERENCE_KEYS:
        return None, False
    if memory.preference_value is None or not str(memory.preference_value).strip():
        return None, True

    return (memory.preference_key, memory.preference_value.strip(), memory.memory_id), False


def _validate_proposed_update(preference_key: str, proposed_value: str) -> str | None:
    if preference_key not in V5_PREFERENCE_KEYS:
        return "unsupported_preference_key"

    if not isinstance(proposed_value, str) or not proposed_value.strip():
        return "empty_preference_value"

    normalized = proposed_value.strip()
    if len(normalized) > MAX_VALUE_LENGTH:
        return "preference_value_too_long"

    allowed = ALLOWED_VALUES.get(preference_key)
    for pattern in BLOCKED_VALUE_PATTERNS:
        if pattern.search(normalized):
            return "unsafe_preference_value"

    if allowed is not None and normalized not in allowed:
        return "invalid_preference_value"

    if preference_key == "default_base_dir_hint" and ".." in normalized:
        return "unsafe_path_hint"

    return None


def _risk_level_for_key(preference_key: str) -> str:
    if preference_key in HIGH_RISK_KEYS:
        return "high"
    if preference_key in SENSITIVE_KEYS:
        return "medium"
    return "low"


def _sensitivity_for_key(preference_key: str) -> str:
    if preference_key in HIGH_RISK_KEYS:
        return "high"
    if preference_key in SENSITIVE_KEYS:
        return "medium"
    return "low"


def _build_page_summary(preferences: dict[str, str], notes: dict) -> str:
    parts = [f"{len(preferences)} owner preference(s) available."]
    if notes.get("source_missing"):
        parts.append("memory source missing; defaults used.")
    if notes.get("source_unreadable"):
        parts.append("memory source unreadable; defaults used.")
    warnings = notes.get("warnings", [])
    if warnings:
        parts.append(f"warnings={','.join(warnings)}")
    return " ".join(parts)


def _memory_source_reference(memory_path: Path) -> str:
    return f"memory_store://{memory_path.as_posix()}"


def _memory_item_reference(memory_path: Path, memory_id: str) -> str:
    return f"memory_store://{memory_path.as_posix()}#memory/{memory_id}"
