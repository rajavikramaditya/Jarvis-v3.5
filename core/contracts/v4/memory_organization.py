# =========================================================
# FILE: core/contracts/v4/memory_organization.py
# JARVIS v4 - MEMORY ORGANIZATION CONTRACTS (Stage 2A S2-M1)
# =========================================================
#
# CONTRACT:
# - Pure stdlib dataclasses/enums for Memory OS / Blank-Brain substrate
# - No runtime routing, phrase tables, regex NL understanding, or side effects
# - Memory provides meaning; mechanisms only validate structure and policy
# =========================================================

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Sequence


MEMORY_ORGANIZATION_SCHEMA_VERSION = "1.0"

OWNER_CONFIRMATION_STATUSES = frozenset(
    {
        "pending",
        "confirmed",
        "rejected",
        "not_applicable",
    }
)

TEACHING_CANDIDATE_STATUSES = frozenset(
    {
        "pending",
        "accepted",
        "rejected",
        "needs_clarification",
    }
)


class MemoryType(str, Enum):
    observation = "observation"
    teaching_candidate = "teaching_candidate"
    semantic = "semantic"
    episodic = "episodic"
    procedural = "procedural"
    social_norm = "social_norm"
    risk_policy = "risk_policy"
    identity = "identity"
    preference = "preference"
    capability_note = "capability_note"
    correction = "correction"
    pattern = "pattern"
    skill_candidate = "skill_candidate"


class MemoryLifecycleState(str, Enum):
    observed = "observed"
    candidate = "candidate"
    pending_confirmation = "pending_confirmation"
    confirmed = "confirmed"
    rejected = "rejected"
    superseded = "superseded"
    expired = "expired"
    archived = "archived"


class MemorySourceType(str, Enum):
    owner_input = "owner_input"
    owner_correction = "owner_correction"
    owner_confirmation = "owner_confirmation"
    system_observation = "system_observation"
    approved_state = "approved_state"
    capability_registry = "capability_registry"
    project_status = "project_status"
    evidence_source = "evidence_source"
    semantic_lesson = "semantic_lesson"
    feedback_record = "feedback_record"
    provider_teacher = "provider_teacher"
    local_model_suggestion = "local_model_suggestion"
    baseline_reflex = "baseline_reflex"


class InterpretationAuthority(str, Enum):
    authoritative = "authoritative"
    advisory = "advisory"
    reflex_only = "reflex_only"
    unknown = "unknown"


class MemoryUsePolicy(str, Enum):
    may_answer = "may_answer"
    may_route = "may_route"
    may_suggest = "may_suggest"
    needs_confirmation = "needs_confirmation"
    needs_clarification = "needs_clarification"
    blocked = "blocked"
    approval_required = "approval_required"


class ConfidenceLabel(str, Enum):
    unknown = "unknown"
    weak = "weak"
    medium = "medium"
    strong = "strong"
    verified = "verified"


NON_ANSWERABLE_LIFECYCLE_STATES = frozenset(
    {
        MemoryLifecycleState.observed.value,
        MemoryLifecycleState.candidate.value,
        MemoryLifecycleState.pending_confirmation.value,
        MemoryLifecycleState.rejected.value,
        MemoryLifecycleState.superseded.value,
        MemoryLifecycleState.expired.value,
        MemoryLifecycleState.archived.value,
    }
)

AUTHORITATIVE_SOURCE_TYPES = frozenset(
    {
        MemorySourceType.approved_state,
        MemorySourceType.capability_registry,
        MemorySourceType.project_status,
        MemorySourceType.evidence_source,
        MemorySourceType.owner_confirmation,
        MemorySourceType.semantic_lesson,
    }
)

ADVISORY_SOURCE_TYPES = frozenset(
    {
        MemorySourceType.provider_teacher,
        MemorySourceType.local_model_suggestion,
        MemorySourceType.feedback_record,
    }
)

REFLEX_SOURCE_TYPES = frozenset({MemorySourceType.baseline_reflex})

AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES = frozenset(
    {
        MemorySourceType.provider_teacher,
        MemorySourceType.local_model_suggestion,
        MemorySourceType.baseline_reflex,
    }
)


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _require_schema_version(value: object) -> str:
    text = _require_text(value, "schema_version")
    if text != MEMORY_ORGANIZATION_SCHEMA_VERSION:
        raise ValueError("unsupported_schema_version")
    return text


@dataclass(frozen=True)
class MemoryProvenance:
    schema_version: str
    source_type: MemorySourceType
    created_at: str
    created_by: str
    source_id: str | None = None
    source_event_id: str | None = None
    repo_commit: str | None = None
    evidence_refs: tuple[str, ...] = field(default_factory=tuple)
    notes: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        if not isinstance(self.source_type, MemorySourceType):
            raise ValueError("invalid_source_type")
        object.__setattr__(self, "created_at", _require_text(self.created_at, "created_at"))
        object.__setattr__(self, "created_by", _require_text(self.created_by, "created_by"))
        if self.source_id is not None:
            object.__setattr__(self, "source_id", _require_text(self.source_id, "source_id"))
        if self.source_event_id is not None:
            object.__setattr__(
                self,
                "source_event_id",
                _require_text(self.source_event_id, "source_event_id"),
            )
        if self.repo_commit is not None:
            object.__setattr__(self, "repo_commit", _require_text(self.repo_commit, "repo_commit"))
        if not isinstance(self.evidence_refs, tuple):
            raise ValueError("evidence_refs_must_be_tuple")
        object.__setattr__(
            self,
            "evidence_refs",
            tuple(str(item).strip() for item in self.evidence_refs if str(item).strip()),
        )


@dataclass(frozen=True)
class InterpretationSource:
    schema_version: str
    source_type: MemorySourceType
    authority: InterpretationAuthority
    confidence: ConfidenceLabel
    learned: bool
    verified: bool
    limitations: tuple[str, ...]
    provenance: MemoryProvenance

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        if not isinstance(self.source_type, MemorySourceType):
            raise ValueError("invalid_source_type")
        if not isinstance(self.authority, InterpretationAuthority):
            raise ValueError("invalid_authority")
        if not isinstance(self.confidence, ConfidenceLabel):
            raise ValueError("invalid_confidence")
        if not isinstance(self.learned, bool):
            raise ValueError("learned_must_be_bool")
        if not isinstance(self.verified, bool):
            raise ValueError("verified_must_be_bool")
        if not isinstance(self.limitations, tuple):
            raise ValueError("limitations_must_be_tuple")
        if not isinstance(self.provenance, MemoryProvenance):
            raise ValueError("missing_provenance")
        if self.source_type in REFLEX_SOURCE_TYPES:
            if self.authority is not InterpretationAuthority.reflex_only:
                raise ValueError("baseline_reflex_must_be_reflex_only")
        if self.source_type in ADVISORY_SOURCE_TYPES:
            if self.authority is InterpretationAuthority.authoritative:
                raise ValueError("advisory_source_cannot_be_authoritative")


@dataclass(frozen=True)
class MemoryRecord:
    schema_version: str
    record_version: str
    memory_id: str
    memory_type: MemoryType
    lifecycle_state: MemoryLifecycleState
    content_summary: str
    owner_confirmation_status: str
    confidence: ConfidenceLabel
    use_policy: MemoryUsePolicy
    interpretation_sources: tuple[InterpretationSource, ...]
    linked_memory_ids: tuple[str, ...]
    provenance: MemoryProvenance
    raw_content: str | None = None
    normalized_content: str | None = None
    source_event_id: str | None = None
    supersedes_memory_id: str | None = None
    superseded_by_memory_id: str | None = None
    risk_hint: str | None = None
    sensitivity_hint: str | None = None
    valid_from: str | None = None
    valid_until: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(self, "record_version", _require_text(self.record_version, "record_version"))
        object.__setattr__(self, "memory_id", _require_text(self.memory_id, "memory_id"))
        if not isinstance(self.memory_type, MemoryType):
            raise ValueError("invalid_memory_type")
        if not isinstance(self.lifecycle_state, MemoryLifecycleState):
            raise ValueError("invalid_lifecycle_state")
        object.__setattr__(
            self,
            "content_summary",
            _require_text(self.content_summary, "content_summary"),
        )
        status = _require_text(self.owner_confirmation_status, "owner_confirmation_status")
        if status not in OWNER_CONFIRMATION_STATUSES:
            raise ValueError("invalid_owner_confirmation_status")
        object.__setattr__(self, "owner_confirmation_status", status)
        if not isinstance(self.confidence, ConfidenceLabel):
            raise ValueError("invalid_confidence")
        if not isinstance(self.use_policy, MemoryUsePolicy):
            raise ValueError("invalid_use_policy")
        if not isinstance(self.interpretation_sources, tuple) or not self.interpretation_sources:
            raise ValueError("interpretation_sources_required")
        if not isinstance(self.provenance, MemoryProvenance):
            raise ValueError("missing_provenance")
        if not isinstance(self.linked_memory_ids, tuple):
            raise ValueError("linked_memory_ids_must_be_tuple")


@dataclass(frozen=True)
class ObservationRecord:
    schema_version: str
    record_version: str
    observation_id: str
    raw_input: str
    context: str
    observed_at: str
    input_channel: str
    interpretation_sources: tuple[InterpretationSource, ...]
    candidate_memory_ids: tuple[str, ...]
    provenance: MemoryProvenance
    normalized_input: str | None = None
    system_response_summary: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(self, "record_version", _require_text(self.record_version, "record_version"))
        object.__setattr__(self, "observation_id", _require_text(self.observation_id, "observation_id"))
        object.__setattr__(self, "raw_input", _require_text(self.raw_input, "raw_input"))
        object.__setattr__(self, "context", _require_text(self.context, "context"))
        object.__setattr__(self, "observed_at", _require_text(self.observed_at, "observed_at"))
        object.__setattr__(self, "input_channel", _require_text(self.input_channel, "input_channel"))
        if not isinstance(self.interpretation_sources, tuple) or not self.interpretation_sources:
            raise ValueError("interpretation_sources_required")
        if not isinstance(self.candidate_memory_ids, tuple):
            raise ValueError("candidate_memory_ids_must_be_tuple")
        if not isinstance(self.provenance, MemoryProvenance):
            raise ValueError("missing_provenance")


@dataclass(frozen=True)
class TeachingCandidate:
    schema_version: str
    record_version: str
    candidate_id: str
    proposed_memory_type: MemoryType
    proposed_content_summary: str
    proposed_use_policy: MemoryUsePolicy
    owner_statement: str
    status: str
    confidence: ConfidenceLabel
    limitations: tuple[str, ...]
    provenance: MemoryProvenance
    source_observation_id: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(self, "record_version", _require_text(self.record_version, "record_version"))
        object.__setattr__(self, "candidate_id", _require_text(self.candidate_id, "candidate_id"))
        if not isinstance(self.proposed_memory_type, MemoryType):
            raise ValueError("invalid_proposed_memory_type")
        object.__setattr__(
            self,
            "proposed_content_summary",
            _require_text(self.proposed_content_summary, "proposed_content_summary"),
        )
        if not isinstance(self.proposed_use_policy, MemoryUsePolicy):
            raise ValueError("invalid_proposed_use_policy")
        object.__setattr__(
            self,
            "owner_statement",
            _require_text(self.owner_statement, "owner_statement"),
        )
        status = _require_text(self.status, "status")
        if status not in TEACHING_CANDIDATE_STATUSES:
            raise ValueError("invalid_teaching_candidate_status")
        object.__setattr__(self, "status", status)
        if not isinstance(self.confidence, ConfidenceLabel):
            raise ValueError("invalid_confidence")
        if not isinstance(self.limitations, tuple):
            raise ValueError("limitations_must_be_tuple")
        if not isinstance(self.provenance, MemoryProvenance):
            raise ValueError("missing_provenance")


@dataclass(frozen=True)
class PatternRecord:
    schema_version: str
    record_version: str
    pattern_id: str
    pattern_type: str
    source_memory_ids: tuple[str, ...]
    generalized_summary: str
    confidence: ConfidenceLabel
    minimum_confirmed_examples: int
    owner_confirmation_required: bool
    use_policy: MemoryUsePolicy
    limitations: tuple[str, ...]
    provenance: MemoryProvenance

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(self, "record_version", _require_text(self.record_version, "record_version"))
        object.__setattr__(self, "pattern_id", _require_text(self.pattern_id, "pattern_id"))
        object.__setattr__(self, "pattern_type", _require_text(self.pattern_type, "pattern_type"))
        if not isinstance(self.source_memory_ids, tuple) or not self.source_memory_ids:
            raise ValueError("source_memory_ids_required")
        object.__setattr__(
            self,
            "generalized_summary",
            _require_text(self.generalized_summary, "generalized_summary"),
        )
        if not isinstance(self.confidence, ConfidenceLabel):
            raise ValueError("invalid_confidence")
        if not isinstance(self.minimum_confirmed_examples, int) or self.minimum_confirmed_examples < 1:
            raise ValueError("invalid_minimum_confirmed_examples")
        if not isinstance(self.owner_confirmation_required, bool):
            raise ValueError("owner_confirmation_required_must_be_bool")
        if not isinstance(self.use_policy, MemoryUsePolicy):
            raise ValueError("invalid_use_policy")
        if not isinstance(self.limitations, tuple):
            raise ValueError("limitations_must_be_tuple")
        if not isinstance(self.provenance, MemoryProvenance):
            raise ValueError("missing_provenance")


def new_memory_id(prefix: str, content: str) -> str:
    safe_prefix = _require_text(prefix, "prefix")
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
    return f"{safe_prefix}-{digest}"


def classify_blank_brain_source(source_type: MemorySourceType) -> InterpretationAuthority:
    if source_type in REFLEX_SOURCE_TYPES:
        return InterpretationAuthority.reflex_only
    if source_type in ADVISORY_SOURCE_TYPES:
        return InterpretationAuthority.advisory
    if source_type in AUTHORITATIVE_SOURCE_TYPES:
        return InterpretationAuthority.authoritative
    return InterpretationAuthority.unknown


def is_authoritative_source(source: InterpretationSource) -> bool:
    if source.source_type in REFLEX_SOURCE_TYPES:
        return False
    if source.source_type in ADVISORY_SOURCE_TYPES:
        return False
    return source.authority is InterpretationAuthority.authoritative


def _is_reflex_only_record(record: MemoryRecord) -> bool:
    return all(
        item.source_type in REFLEX_SOURCE_TYPES
        and item.authority is InterpretationAuthority.reflex_only
        for item in record.interpretation_sources
    )


def _has_auto_confirm_forbidden_source(record: MemoryRecord) -> bool:
    return any(
        item.source_type in AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES
        for item in record.interpretation_sources
    )


def can_memory_answer(record: MemoryRecord) -> bool:
    if record.use_policy is not MemoryUsePolicy.may_answer:
        return False
    if record.lifecycle_state is not MemoryLifecycleState.confirmed:
        return False
    if record.owner_confirmation_status != "confirmed":
        return False
    if _is_reflex_only_record(record):
        return False
    return len(validate_memory_record(record)) == 0


def validate_memory_record(record: MemoryRecord) -> list[str]:
    errors: list[str] = []

    if record.owner_confirmation_status != "confirmed":
        if record.use_policy is MemoryUsePolicy.may_answer:
            errors.append("unconfirmed_memory_cannot_may_answer")
        if record.lifecycle_state is MemoryLifecycleState.confirmed:
            errors.append("unconfirmed_status_with_confirmed_lifecycle")

    if record.lifecycle_state in {
        MemoryLifecycleState.rejected,
        MemoryLifecycleState.superseded,
    }:
        if record.use_policy is MemoryUsePolicy.may_answer:
            errors.append("non_active_memory_cannot_may_answer")

    if _is_reflex_only_record(record):
        if record.lifecycle_state is MemoryLifecycleState.confirmed:
            errors.append("baseline_reflex_only_memory_cannot_be_confirmed")
        if record.owner_confirmation_status == "confirmed":
            errors.append("baseline_reflex_only_memory_cannot_be_owner_confirmed")

    if record.owner_confirmation_status == "confirmed":
        if _has_auto_confirm_forbidden_source(record):
            errors.append("forbidden_auto_owner_confirmation_source")

    if record.memory_type is MemoryType.social_norm:
        if record.owner_confirmation_status != "confirmed":
            errors.append("social_norm_requires_owner_confirmation")
        if not record.sensitivity_hint or not record.sensitivity_hint.strip():
            errors.append("social_norm_requires_context_bound_sensitivity_hint")
        limits = [
            limit
            for src in record.interpretation_sources
            for limit in src.limitations
        ]
        if record.use_policy is MemoryUsePolicy.may_answer and not any(
            "context_bound" in limit.lower() for limit in limits
        ):
            errors.append("social_norm_requires_context_bound_limitation")

    if record.memory_type is MemoryType.risk_policy:
        learned_risk = record.use_policy in {
            MemoryUsePolicy.may_answer,
            MemoryUsePolicy.may_route,
            MemoryUsePolicy.may_suggest,
        }
        if learned_risk:
            if record.owner_confirmation_status != "confirmed":
                errors.append("risk_policy_requires_confirmation_for_learned_content")
            if not any(
                src.source_type is MemorySourceType.evidence_source
                or src.verified
                for src in record.interpretation_sources
            ):
                errors.append("risk_policy_requires_evidence_or_verification")

    if record.provenance.schema_version != MEMORY_ORGANIZATION_SCHEMA_VERSION:
        errors.append("missing_or_invalid_provenance_schema_version")

    return errors


def validate_observation_record(record: ObservationRecord) -> list[str]:
    errors: list[str] = []
    if record.provenance.schema_version != MEMORY_ORGANIZATION_SCHEMA_VERSION:
        errors.append("missing_or_invalid_provenance_schema_version")
    if any(is_authoritative_source(src) for src in record.interpretation_sources):
        errors.append("observation_cannot_be_authoritative_truth")
    return errors


def validate_teaching_candidate(candidate: TeachingCandidate) -> list[str]:
    errors: list[str] = []
    if candidate.provenance.schema_version != MEMORY_ORGANIZATION_SCHEMA_VERSION:
        errors.append("missing_or_invalid_provenance_schema_version")
    if candidate.status == "accepted" and candidate.proposed_use_policy is MemoryUsePolicy.may_answer:
        errors.append("accepted_candidate_is_not_active_memory_until_confirmation_service")
    if candidate.status in {"pending", "needs_clarification"}:
        if candidate.proposed_use_policy is MemoryUsePolicy.may_answer:
            errors.append("pending_candidate_cannot_may_answer")
    return errors


def validate_pattern_record(pattern: PatternRecord) -> list[str]:
    errors: list[str] = []
    if pattern.provenance.schema_version != MEMORY_ORGANIZATION_SCHEMA_VERSION:
        errors.append("missing_or_invalid_provenance_schema_version")
    if not pattern.source_memory_ids:
        errors.append("pattern_requires_source_memory_ids")
    if pattern.minimum_confirmed_examples < 1:
        errors.append("pattern_requires_minimum_confirmed_examples")
    if pattern.provenance.source_type is MemorySourceType.baseline_reflex:
        errors.append("pattern_cannot_use_baseline_reflex_as_confirmed_evidence")
    if pattern.owner_confirmation_required is False and pattern.use_policy is MemoryUsePolicy.may_answer:
        if pattern.provenance.source_type is not MemorySourceType.owner_confirmation:
            errors.append("pattern_may_answer_requires_owner_confirmation")
    return errors


def observation_can_answer(_record: ObservationRecord) -> bool:
    return False


def teaching_candidate_is_active_memory(_candidate: TeachingCandidate) -> bool:
    return False
