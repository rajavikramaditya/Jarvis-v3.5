# JARVIS v5 - OWNER PREFERENCE VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_PREFERENCE_KEYS,
    V5_PREFERENCE_RISK_LEVELS,
    V5_PREFERENCE_SENSITIVITY_LEVELS,
    V5_PREFERENCE_UPDATE_STATUSES,
    new_id,
    now_iso,
    require_bool,
    require_int,
    require_list,
    require_payload,
    require_text,
    validate_bounded_preferences,
    validate_choice,
    validate_optional_text,
)


@dataclass
class OwnerPreferenceSummary:
    preferences: dict[str, str]
    summary: str
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    read_only: bool = True
    update_requires_approval: bool = True
    source_reference: str | None = None

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        self.preferences = validate_bounded_preferences(self.preferences)
        self.summary = require_text(self.summary, "summary")
        require_bool(self.read_only, "read_only")
        require_bool(self.update_requires_approval, "update_requires_approval")
        self.source_reference = validate_optional_text(self.source_reference, "source_reference")

    @classmethod
    def empty(cls):
        return cls(
            preferences={},
            summary="No owner preferences configured.",
        )

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "preferences": dict(self.preferences),
            "summary": self.summary,
            "read_only": self.read_only,
            "update_requires_approval": self.update_requires_approval,
            "source_reference": self.source_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            preferences=payload.get("preferences", {}),
            summary=payload.get("summary", ""),
            read_only=payload.get("read_only", True),
            update_requires_approval=payload.get("update_requires_approval", True),
            source_reference=payload.get("source_reference"),
        )


@dataclass
class OwnerPreferenceItem:
    preference_key: str
    category: str
    value: str
    summary: str
    sensitivity: str
    approval_needed: bool
    item_id: str = field(default_factory=new_id)
    provenance_source: str | None = None
    provenance_reference: str | None = None

    def __post_init__(self):
        self.item_id = require_text(self.item_id, "item_id")
        if self.preference_key not in V5_PREFERENCE_KEYS:
            raise ValueError(f"invalid_preference_key_{self.preference_key}")
        self.category = require_text(self.category, "category")
        self.value = require_text(self.value, "value")
        self.summary = require_text(self.summary, "summary")
        self.sensitivity = validate_choice(
            self.sensitivity,
            V5_PREFERENCE_SENSITIVITY_LEVELS,
            "sensitivity",
        )
        require_bool(self.approval_needed, "approval_needed")
        self.provenance_source = validate_optional_text(self.provenance_source, "provenance_source")
        self.provenance_reference = validate_optional_text(
            self.provenance_reference,
            "provenance_reference",
        )

    def to_dict(self):
        return {
            "item_id": self.item_id,
            "preference_key": self.preference_key,
            "category": self.category,
            "value": self.value,
            "summary": self.summary,
            "sensitivity": self.sensitivity,
            "approval_needed": self.approval_needed,
            "provenance_source": self.provenance_source,
            "provenance_reference": self.provenance_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            item_id=payload.get("item_id", new_id()),
            preference_key=payload.get("preference_key", ""),
            category=payload.get("category", ""),
            value=payload.get("value", ""),
            summary=payload.get("summary", ""),
            sensitivity=payload.get("sensitivity", "low"),
            approval_needed=payload.get("approval_needed", True),
            provenance_source=payload.get("provenance_source"),
            provenance_reference=payload.get("provenance_reference"),
        )


@dataclass
class OwnerPreferencePage:
    summary: OwnerPreferenceSummary
    items: list[OwnerPreferenceItem] = field(default_factory=list)
    skipped_malformed: int = 0

    def __post_init__(self):
        if not isinstance(self.summary, OwnerPreferenceSummary):
            self.summary = OwnerPreferenceSummary.from_dict(self.summary)
        require_int(self.skipped_malformed, "skipped_malformed")
        items = require_list(self.items, "items")
        self.items = [
            item if isinstance(item, OwnerPreferenceItem) else OwnerPreferenceItem.from_dict(item)
            for item in items
        ]

    def to_dict(self):
        return {
            "summary": self.summary.to_dict(),
            "items": [item.to_dict() for item in self.items],
            "skipped_malformed": self.skipped_malformed,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary=payload.get("summary", OwnerPreferenceSummary.empty().to_dict()),
            items=payload.get("items", []),
            skipped_malformed=payload.get("skipped_malformed", 0),
        )


@dataclass
class OwnerPreferenceUpdateProposal:
    preference_key: str
    proposed_value: str
    status: str
    summary: str
    proposal_id: str = field(default_factory=new_id)
    current_value: str | None = None
    risk_level: str = "low"
    approval_required: bool = True
    rejection_reason: str | None = None
    audit_reference: str | None = None

    def __post_init__(self):
        self.proposal_id = require_text(self.proposal_id, "proposal_id")
        self.preference_key = require_text(self.preference_key, "preference_key")
        if self.preference_key not in V5_PREFERENCE_KEYS and self.status != "rejected":
            raise ValueError(f"invalid_preference_key_{self.preference_key}")
        self.proposed_value = require_text(self.proposed_value, "proposed_value")
        self.status = validate_choice(
            self.status,
            V5_PREFERENCE_UPDATE_STATUSES,
            "status",
        )
        self.summary = require_text(self.summary, "summary")
        self.current_value = validate_optional_text(self.current_value, "current_value")
        self.risk_level = validate_choice(self.risk_level, V5_PREFERENCE_RISK_LEVELS, "risk_level")
        require_bool(self.approval_required, "approval_required")
        self.rejection_reason = validate_optional_text(self.rejection_reason, "rejection_reason")
        self.audit_reference = validate_optional_text(self.audit_reference, "audit_reference")

    def to_dict(self):
        return {
            "proposal_id": self.proposal_id,
            "preference_key": self.preference_key,
            "proposed_value": self.proposed_value,
            "current_value": self.current_value,
            "status": self.status,
            "risk_level": self.risk_level,
            "approval_required": self.approval_required,
            "summary": self.summary,
            "rejection_reason": self.rejection_reason,
            "audit_reference": self.audit_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            proposal_id=payload.get("proposal_id", new_id()),
            preference_key=payload.get("preference_key", ""),
            proposed_value=payload.get("proposed_value", ""),
            current_value=payload.get("current_value"),
            status=payload.get("status", "pending_approval"),
            risk_level=payload.get("risk_level", "low"),
            approval_required=payload.get("approval_required", True),
            summary=payload.get("summary", ""),
            rejection_reason=payload.get("rejection_reason"),
            audit_reference=payload.get("audit_reference"),
        )


@dataclass
class OwnerPreferenceApplyResult:
    proposal_id: str
    status: str
    summary: str
    approval_id: str | None = None
    memory_id: str | None = None
    audit_reference: str | None = None

    def __post_init__(self):
        self.proposal_id = require_text(self.proposal_id, "proposal_id")
        self.status = validate_choice(
            self.status,
            V5_PREFERENCE_UPDATE_STATUSES,
            "status",
        )
        self.summary = require_text(self.summary, "summary")
        self.approval_id = validate_optional_text(self.approval_id, "approval_id")
        self.memory_id = validate_optional_text(self.memory_id, "memory_id")
        self.audit_reference = validate_optional_text(self.audit_reference, "audit_reference")

    def to_dict(self):
        return {
            "proposal_id": self.proposal_id,
            "status": self.status,
            "summary": self.summary,
            "approval_id": self.approval_id,
            "memory_id": self.memory_id,
            "audit_reference": self.audit_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            proposal_id=payload.get("proposal_id", ""),
            status=payload.get("status", "rejected"),
            summary=payload.get("summary", ""),
            approval_id=payload.get("approval_id"),
            memory_id=payload.get("memory_id"),
            audit_reference=payload.get("audit_reference"),
        )
