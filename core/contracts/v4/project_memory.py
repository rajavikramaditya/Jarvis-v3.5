# =========================================================
# FILE: core/contracts/v4/project_memory.py
# JARVIS v4 - PROJECT MEMORY OS CONTRACTS (Stage 2E S2E-M2)
# =========================================================
#
# CONTRACT:
# - Pure stdlib dataclasses/enums for Project Memory OS substrate
# - Extends memory_organization provenance/lifecycle discipline
# - No runtime services, persistence paths, CLI, or import-time side effects
# - Provider/tool/internet output is candidate/evidence only, not confirmed truth
# - Repo/test evidence ranks above docs when authority is modeled
# =========================================================

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


PROJECT_MEMORY_SCHEMA_VERSION = "1.0"

PROJECT_MEMORY_RECORD_TYPES = frozenset(
    {
        "project_fact",
        "checkpoint",
        "owner_decision",
        "repo_evidence",
        "test_evidence",
        "conflict_marker",
        "stale_marker",
    }
)

CONFLICT_MARKER_STATUSES = frozenset({"open", "acknowledged"})
TEST_EVIDENCE_RESULTS = frozenset({"pass", "fail", "error", "skip", "mixed", "unknown"})


class ProjectMemoryScope(str, Enum):
    global_ = "global"
    project = "project"
    session = "session"
    owner_preference = "owner_preference"
    temporary_task = "temporary_task"
    historical_only = "historical_only"
    future_deferred = "future_deferred"


class ProjectMemoryAuthoritySource(str, Enum):
    owner_statement = "owner_statement"
    repo_evidence = "repo_evidence"
    test_output = "test_output"
    project_status = "project_status"
    roadmap = "roadmap"
    blueprint = "blueprint"
    agents = "agents"
    audit_doc = "audit_doc"
    tool_output = "tool_output"
    provider_output = "provider_output"
    internet_source = "internet_source"
    inferred_memory = "inferred_memory"


class ProjectMemoryUncertainty(str, Enum):
    confirmed = "confirmed"
    likely = "likely"
    inferred = "inferred"
    needs_review = "needs_review"
    conflicting = "conflicting"
    stale = "stale"
    blocked = "blocked"
    unknown = "unknown"


class ProjectMemoryLifecycle(str, Enum):
    created = "created"
    confirmed = "confirmed"
    superseded = "superseded"
    archived = "archived"
    expired = "expired"
    rejected = "rejected"


class ProjectMemorySalience(str, Enum):
    critical = "critical"
    normal = "normal"
    low_value = "low_value"


LOW_AUTHORITY_SOURCES = frozenset(
    {
        ProjectMemoryAuthoritySource.tool_output,
        ProjectMemoryAuthoritySource.provider_output,
        ProjectMemoryAuthoritySource.internet_source,
        ProjectMemoryAuthoritySource.inferred_memory,
    }
)

CONFIRMED_TRUTH_AUTHORITY_SOURCES = frozenset(
    {
        ProjectMemoryAuthoritySource.owner_statement,
        ProjectMemoryAuthoritySource.repo_evidence,
        ProjectMemoryAuthoritySource.test_output,
    }
)

DOC_DERIVED_AUTHORITY_SOURCES = frozenset(
    {
        ProjectMemoryAuthoritySource.project_status,
        ProjectMemoryAuthoritySource.roadmap,
        ProjectMemoryAuthoritySource.blueprint,
        ProjectMemoryAuthoritySource.agents,
        ProjectMemoryAuthoritySource.audit_doc,
    }
)


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _require_schema_version(value: object) -> str:
    text = _require_text(value, "schema_version")
    if text != PROJECT_MEMORY_SCHEMA_VERSION:
        raise ValueError("unsupported_schema_version")
    return text


def _require_confidence_score(value: object) -> float:
    if not isinstance(value, (int, float)):
        raise ValueError("confidence_score_must_be_number")
    score = float(value)
    if score < 0.0 or score > 1.0:
        raise ValueError("invalid_confidence_score")
    return score


def _require_tuple_of_text(value: object, field_name: str) -> tuple[str, ...]:
    if not isinstance(value, tuple):
        raise ValueError(f"{field_name}_must_be_tuple")
    return tuple(_require_text(item, field_name) for item in value)


def _enum_value(enum_cls: type[Enum], value: object, field_name: str) -> Enum:
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value)
        except ValueError as error:
            raise ValueError(f"invalid_{field_name}") from error
    raise ValueError(f"invalid_{field_name}")


@dataclass(frozen=True)
class ProjectMemoryProvenance:
    """Extends memory_organization.MemoryProvenance discipline for project facts."""

    schema_version: str
    authority_source: ProjectMemoryAuthoritySource
    created_at: str
    created_by: str
    observed_at: str
    source_timestamp: str | None = None
    source_id: str | None = None
    repo_commit: str | None = None
    evidence_refs: tuple[str, ...] = field(default_factory=tuple)
    notes: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(
            self,
            "authority_source",
            _enum_value(ProjectMemoryAuthoritySource, self.authority_source, "authority_source"),
        )
        object.__setattr__(self, "created_at", _require_text(self.created_at, "created_at"))
        object.__setattr__(self, "created_by", _require_text(self.created_by, "created_by"))
        object.__setattr__(self, "observed_at", _require_text(self.observed_at, "observed_at"))
        if self.source_timestamp is not None:
            object.__setattr__(
                self,
                "source_timestamp",
                _require_text(self.source_timestamp, "source_timestamp"),
            )
        if self.source_id is not None:
            object.__setattr__(self, "source_id", _require_text(self.source_id, "source_id"))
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
class NegativeMemoryMarkers:
    """Negative-memory / forbidden-action markers from S2E-M1 audit and AGENTS rules."""

    no_tag: bool = False
    no_release: bool = False
    no_bulk_import: bool = False
    no_phrase_table: bool = False
    no_checkpoint_skip: bool = False
    no_hidden_persistence: bool = False
    no_provider_truth: bool = False
    no_fake_test_claim: bool = False

    def __post_init__(self) -> None:
        for name in (
            "no_tag",
            "no_release",
            "no_bulk_import",
            "no_phrase_table",
            "no_checkpoint_skip",
            "no_hidden_persistence",
            "no_provider_truth",
            "no_fake_test_claim",
        ):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name}_must_be_bool")

    def active_flags(self) -> tuple[str, ...]:
        return tuple(
            name
            for name in (
                "no_tag",
                "no_release",
                "no_bulk_import",
                "no_phrase_table",
                "no_checkpoint_skip",
                "no_hidden_persistence",
                "no_provider_truth",
                "no_fake_test_claim",
            )
            if getattr(self, name)
        )


@dataclass(frozen=True)
class RelationshipLinks:
    """Relationship memory links; extends MemoryRecord.linked_memory_ids concept."""

    supersedes: str | None = None
    related_checkpoint: str | None = None
    related_commit: str | None = None
    related_test: str | None = None
    related_decision: str | None = None
    blocks_action: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "supersedes",
            "related_checkpoint",
            "related_commit",
            "related_test",
            "related_decision",
            "blocks_action",
        ):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _require_text(value, name))


@dataclass(frozen=True)
class ProjectMemoryRecord:
    """Base project-fact envelope; not owner-confirmed MemoryRecord semantic truth."""

    schema_version: str
    record_version: str
    record_id: str
    record_type: str
    created_at: str
    updated_at: str
    provenance: ProjectMemoryProvenance
    scope: ProjectMemoryScope
    authority_source: ProjectMemoryAuthoritySource
    confidence_score: float
    uncertainty: ProjectMemoryUncertainty
    lifecycle: ProjectMemoryLifecycle
    current_truth: bool
    is_stale: bool
    salience: ProjectMemorySalience
    relationships: RelationshipLinks
    negative_markers: NegativeMemoryMarkers
    content_summary: str
    source_timestamp: str | None = None
    checkpoint_completed_at: str | None = None
    checkpoint_accepted_at: str | None = None
    owner_accepted_at: str | None = None
    superseded_at: str | None = None
    archived_at: str | None = None
    stale_after: str | None = None
    expires_at: str | None = None
    owner_decision_id: str | None = None
    authorizes_checkpoint: str | None = None
    rejects_checkpoint: str | None = None
    repo_path: str | None = None
    commit_hash: str | None = None
    file_evidence_ref: str | None = None
    test_run_id: str | None = None
    test_result: str | None = None
    test_command: str | None = None
    test_output_ref: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(self, "record_version", _require_text(self.record_version, "record_version"))
        object.__setattr__(self, "record_id", _require_text(self.record_id, "record_id"))
        if self.record_type not in PROJECT_MEMORY_RECORD_TYPES:
            raise ValueError("invalid_record_type")
        object.__setattr__(self, "created_at", _require_text(self.created_at, "created_at"))
        object.__setattr__(self, "updated_at", _require_text(self.updated_at, "updated_at"))
        if not isinstance(self.provenance, ProjectMemoryProvenance):
            raise ValueError("missing_provenance")
        object.__setattr__(self, "scope", _enum_value(ProjectMemoryScope, self.scope, "scope"))
        object.__setattr__(
            self,
            "authority_source",
            _enum_value(ProjectMemoryAuthoritySource, self.authority_source, "authority_source"),
        )
        object.__setattr__(self, "confidence_score", _require_confidence_score(self.confidence_score))
        object.__setattr__(
            self,
            "uncertainty",
            _enum_value(ProjectMemoryUncertainty, self.uncertainty, "uncertainty"),
        )
        object.__setattr__(
            self,
            "lifecycle",
            _enum_value(ProjectMemoryLifecycle, self.lifecycle, "lifecycle"),
        )
        if not isinstance(self.current_truth, bool):
            raise ValueError("current_truth_must_be_bool")
        if not isinstance(self.is_stale, bool):
            raise ValueError("is_stale_must_be_bool")
        object.__setattr__(self, "salience", _enum_value(ProjectMemorySalience, self.salience, "salience"))
        if not isinstance(self.relationships, RelationshipLinks):
            raise ValueError("missing_relationships")
        if not isinstance(self.negative_markers, NegativeMemoryMarkers):
            raise ValueError("missing_negative_markers")
        object.__setattr__(self, "content_summary", _require_text(self.content_summary, "content_summary"))
        _validate_optional_timestamp_fields(self)
        _validate_truth_authority_rules(
            authority_source=self.authority_source,
            uncertainty=self.uncertainty,
            lifecycle=self.lifecycle,
            current_truth=self.current_truth,
        )

    def to_dict(self) -> dict[str, Any]:
        return _record_to_dict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ProjectMemoryRecord:
        return _record_from_dict(cls, payload)


@dataclass(frozen=True)
class CheckpointMemoryRecord:
    schema_version: str
    record_version: str
    record_id: str
    created_at: str
    updated_at: str
    provenance: ProjectMemoryProvenance
    scope: ProjectMemoryScope
    authority_source: ProjectMemoryAuthoritySource
    confidence_score: float
    uncertainty: ProjectMemoryUncertainty
    lifecycle: ProjectMemoryLifecycle
    current_truth: bool
    is_stale: bool
    salience: ProjectMemorySalience
    relationships: RelationshipLinks
    negative_markers: NegativeMemoryMarkers
    checkpoint_id: str
    checkpoint_name: str
    stage_id: str
    checkpoint_status: str
    exit_criteria_refs: tuple[str, ...]
    checkpoint_completed_at: str | None = None
    checkpoint_accepted_at: str | None = None
    source_timestamp: str | None = None
    superseded_at: str | None = None
    archived_at: str | None = None
    stale_after: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        _init_common_record_fields(self)
        object.__setattr__(self, "checkpoint_id", _require_text(self.checkpoint_id, "checkpoint_id"))
        object.__setattr__(self, "checkpoint_name", _require_text(self.checkpoint_name, "checkpoint_name"))
        object.__setattr__(self, "stage_id", _require_text(self.stage_id, "stage_id"))
        object.__setattr__(self, "checkpoint_status", _require_text(self.checkpoint_status, "checkpoint_status"))
        object.__setattr__(
            self,
            "exit_criteria_refs",
            _require_tuple_of_text(self.exit_criteria_refs, "exit_criteria_refs"),
        )
        _validate_optional_timestamp_fields(self)
        _validate_truth_authority_rules(
            authority_source=self.authority_source,
            uncertainty=self.uncertainty,
            lifecycle=self.lifecycle,
            current_truth=self.current_truth,
        )

    def to_dict(self) -> dict[str, Any]:
        return _record_to_dict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> CheckpointMemoryRecord:
        return _record_from_dict(cls, payload)


@dataclass(frozen=True)
class OwnerDecisionRecord:
    schema_version: str
    record_version: str
    record_id: str
    created_at: str
    updated_at: str
    provenance: ProjectMemoryProvenance
    scope: ProjectMemoryScope
    authority_source: ProjectMemoryAuthoritySource
    confidence_score: float
    uncertainty: ProjectMemoryUncertainty
    lifecycle: ProjectMemoryLifecycle
    current_truth: bool
    is_stale: bool
    salience: ProjectMemorySalience
    relationships: RelationshipLinks
    negative_markers: NegativeMemoryMarkers
    owner_decision_id: str
    decision_summary: str
    authorizes_checkpoint: str | None = None
    rejects_checkpoint: str | None = None
    owner_accepted_at: str | None = None
    source_timestamp: str | None = None
    superseded_at: str | None = None
    archived_at: str | None = None
    stale_after: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        _init_common_record_fields(self)
        object.__setattr__(
            self,
            "owner_decision_id",
            _require_text(self.owner_decision_id, "owner_decision_id"),
        )
        object.__setattr__(
            self,
            "decision_summary",
            _require_text(self.decision_summary, "decision_summary"),
        )
        if self.authorizes_checkpoint is not None:
            object.__setattr__(
                self,
                "authorizes_checkpoint",
                _require_text(self.authorizes_checkpoint, "authorizes_checkpoint"),
            )
        if self.rejects_checkpoint is not None:
            object.__setattr__(
                self,
                "rejects_checkpoint",
                _require_text(self.rejects_checkpoint, "rejects_checkpoint"),
            )
        if self.authorizes_checkpoint is None and self.rejects_checkpoint is None:
            raise ValueError("owner_decision_requires_checkpoint_link")
        _validate_optional_timestamp_fields(self)
        if self.lifecycle is ProjectMemoryLifecycle.confirmed:
            if self.authority_source is not ProjectMemoryAuthoritySource.owner_statement:
                raise ValueError("confirmed_owner_decision_requires_owner_statement")
            if self.uncertainty is not ProjectMemoryUncertainty.confirmed:
                raise ValueError("confirmed_owner_decision_requires_confirmed_uncertainty")

    def to_dict(self) -> dict[str, Any]:
        return _record_to_dict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> OwnerDecisionRecord:
        return _record_from_dict(cls, payload)


@dataclass(frozen=True)
class RepoEvidenceRecord:
    schema_version: str
    record_version: str
    record_id: str
    created_at: str
    updated_at: str
    provenance: ProjectMemoryProvenance
    scope: ProjectMemoryScope
    authority_source: ProjectMemoryAuthoritySource
    confidence_score: float
    uncertainty: ProjectMemoryUncertainty
    lifecycle: ProjectMemoryLifecycle
    current_truth: bool
    is_stale: bool
    salience: ProjectMemorySalience
    relationships: RelationshipLinks
    negative_markers: NegativeMemoryMarkers
    repo_path: str
    commit_hash: str
    file_evidence_ref: str | None = None
    branch_name: str | None = None
    source_timestamp: str | None = None
    superseded_at: str | None = None
    archived_at: str | None = None
    stale_after: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        _init_common_record_fields(self)
        object.__setattr__(self, "repo_path", _require_text(self.repo_path, "repo_path"))
        object.__setattr__(self, "commit_hash", _require_text(self.commit_hash, "commit_hash"))
        if self.file_evidence_ref is not None:
            object.__setattr__(
                self,
                "file_evidence_ref",
                _require_text(self.file_evidence_ref, "file_evidence_ref"),
            )
        if self.branch_name is not None:
            object.__setattr__(self, "branch_name", _require_text(self.branch_name, "branch_name"))
        if self.authority_source is not ProjectMemoryAuthoritySource.repo_evidence:
            raise ValueError("repo_evidence_record_requires_repo_evidence_authority")
        _validate_optional_timestamp_fields(self)
        _validate_truth_authority_rules(
            authority_source=self.authority_source,
            uncertainty=self.uncertainty,
            lifecycle=self.lifecycle,
            current_truth=self.current_truth,
        )

    def to_dict(self) -> dict[str, Any]:
        return _record_to_dict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> RepoEvidenceRecord:
        return _record_from_dict(cls, payload)


@dataclass(frozen=True)
class TestEvidenceRecord:
    schema_version: str
    record_version: str
    record_id: str
    created_at: str
    updated_at: str
    provenance: ProjectMemoryProvenance
    scope: ProjectMemoryScope
    authority_source: ProjectMemoryAuthoritySource
    confidence_score: float
    uncertainty: ProjectMemoryUncertainty
    lifecycle: ProjectMemoryLifecycle
    current_truth: bool
    is_stale: bool
    salience: ProjectMemorySalience
    relationships: RelationshipLinks
    negative_markers: NegativeMemoryMarkers
    test_run_id: str
    test_result: str
    test_command: str
    test_output_ref: str | None = None
    pass_count: int | None = None
    fail_count: int | None = None
    error_count: int | None = None
    skip_count: int | None = None
    source_timestamp: str | None = None
    superseded_at: str | None = None
    archived_at: str | None = None
    stale_after: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        _init_common_record_fields(self)
        object.__setattr__(self, "test_run_id", _require_text(self.test_run_id, "test_run_id"))
        result = _require_text(self.test_result, "test_result")
        if result not in TEST_EVIDENCE_RESULTS:
            raise ValueError("invalid_test_result")
        object.__setattr__(self, "test_result", result)
        object.__setattr__(self, "test_command", _require_text(self.test_command, "test_command"))
        if self.test_output_ref is not None:
            object.__setattr__(
                self,
                "test_output_ref",
                _require_text(self.test_output_ref, "test_output_ref"),
            )
        if self.authority_source is not ProjectMemoryAuthoritySource.test_output:
            raise ValueError("test_evidence_record_requires_test_output_authority")
        for count_name in ("pass_count", "fail_count", "error_count", "skip_count"):
            value = getattr(self, count_name)
            if value is not None and not isinstance(value, int):
                raise ValueError(f"{count_name}_must_be_int")
        _validate_optional_timestamp_fields(self)
        _validate_truth_authority_rules(
            authority_source=self.authority_source,
            uncertainty=self.uncertainty,
            lifecycle=self.lifecycle,
            current_truth=self.current_truth,
        )

    def to_dict(self) -> dict[str, Any]:
        return _record_to_dict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> TestEvidenceRecord:
        return _record_from_dict(cls, payload)


@dataclass(frozen=True)
class ConflictMarker:
    """Represents conflict without auto-resolution; extends memory_conflict signal concept."""

    schema_version: str
    record_version: str
    record_id: str
    created_at: str
    provenance: ProjectMemoryProvenance
    conflict_type: str
    status: str
    side_primary: str
    side_secondary: str
    detected_at: str
    related_record_ids: tuple[str, ...] = field(default_factory=tuple)
    resolution_notes: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(self, "record_version", _require_text(self.record_version, "record_version"))
        object.__setattr__(self, "record_id", _require_text(self.record_id, "record_id"))
        object.__setattr__(self, "created_at", _require_text(self.created_at, "created_at"))
        if not isinstance(self.provenance, ProjectMemoryProvenance):
            raise ValueError("missing_provenance")
        object.__setattr__(self, "conflict_type", _require_text(self.conflict_type, "conflict_type"))
        status = _require_text(self.status, "status")
        if status not in CONFLICT_MARKER_STATUSES:
            raise ValueError("invalid_conflict_status")
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "side_primary", _require_text(self.side_primary, "side_primary"))
        object.__setattr__(self, "side_secondary", _require_text(self.side_secondary, "side_secondary"))
        object.__setattr__(self, "detected_at", _require_text(self.detected_at, "detected_at"))
        if not isinstance(self.related_record_ids, tuple):
            raise ValueError("related_record_ids_must_be_tuple")
        object.__setattr__(
            self,
            "related_record_ids",
            tuple(str(item).strip() for item in self.related_record_ids if str(item).strip()),
        )

    def to_dict(self) -> dict[str, Any]:
        return _record_to_dict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ConflictMarker:
        return _record_from_dict(cls, payload)


@dataclass(frozen=True)
class StaleMarker:
    """Explicit stale/current-truth marker; extends evidence_index stale awareness."""

    schema_version: str
    record_version: str
    record_id: str
    created_at: str
    provenance: ProjectMemoryProvenance
    stale_reason: str
    stale_after: str
    last_verified_at: str
    current_truth: bool
    related_record_id: str
    archived_at: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "schema_version", _require_schema_version(self.schema_version))
        object.__setattr__(self, "record_version", _require_text(self.record_version, "record_version"))
        object.__setattr__(self, "record_id", _require_text(self.record_id, "record_id"))
        object.__setattr__(self, "created_at", _require_text(self.created_at, "created_at"))
        if not isinstance(self.provenance, ProjectMemoryProvenance):
            raise ValueError("missing_provenance")
        object.__setattr__(self, "stale_reason", _require_text(self.stale_reason, "stale_reason"))
        object.__setattr__(self, "stale_after", _require_text(self.stale_after, "stale_after"))
        object.__setattr__(
            self,
            "last_verified_at",
            _require_text(self.last_verified_at, "last_verified_at"),
        )
        if not isinstance(self.current_truth, bool):
            raise ValueError("current_truth_must_be_bool")
        object.__setattr__(
            self,
            "related_record_id",
            _require_text(self.related_record_id, "related_record_id"),
        )
        if self.archived_at is not None:
            object.__setattr__(self, "archived_at", _require_text(self.archived_at, "archived_at"))

    def to_dict(self) -> dict[str, Any]:
        return _record_to_dict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> StaleMarker:
        return _record_from_dict(cls, payload)


def _init_common_record_fields(record: object) -> None:
    object.__setattr__(record, "schema_version", _require_schema_version(record.schema_version))
    object.__setattr__(record, "record_version", _require_text(record.record_version, "record_version"))
    object.__setattr__(record, "record_id", _require_text(record.record_id, "record_id"))
    object.__setattr__(record, "created_at", _require_text(record.created_at, "created_at"))
    object.__setattr__(record, "updated_at", _require_text(record.updated_at, "updated_at"))
    if not isinstance(record.provenance, ProjectMemoryProvenance):
        raise ValueError("missing_provenance")
    object.__setattr__(record, "scope", _enum_value(ProjectMemoryScope, record.scope, "scope"))
    object.__setattr__(
        record,
        "authority_source",
        _enum_value(ProjectMemoryAuthoritySource, record.authority_source, "authority_source"),
    )
    object.__setattr__(record, "confidence_score", _require_confidence_score(record.confidence_score))
    object.__setattr__(
        record,
        "uncertainty",
        _enum_value(ProjectMemoryUncertainty, record.uncertainty, "uncertainty"),
    )
    object.__setattr__(
        record,
        "lifecycle",
        _enum_value(ProjectMemoryLifecycle, record.lifecycle, "lifecycle"),
    )
    if not isinstance(record.current_truth, bool):
        raise ValueError("current_truth_must_be_bool")
    if not isinstance(record.is_stale, bool):
        raise ValueError("is_stale_must_be_bool")
    object.__setattr__(record, "salience", _enum_value(ProjectMemorySalience, record.salience, "salience"))
    if not isinstance(record.relationships, RelationshipLinks):
        raise ValueError("missing_relationships")
    if not isinstance(record.negative_markers, NegativeMemoryMarkers):
        raise ValueError("missing_negative_markers")


def _validate_optional_timestamp_fields(record: object) -> None:
    for name in (
        "source_timestamp",
        "checkpoint_completed_at",
        "checkpoint_accepted_at",
        "owner_accepted_at",
        "superseded_at",
        "archived_at",
        "stale_after",
        "expires_at",
    ):
        if not hasattr(record, name):
            continue
        value = getattr(record, name)
        if value is not None:
            object.__setattr__(record, name, _require_text(value, name))


def _validate_truth_authority_rules(
    *,
    authority_source: ProjectMemoryAuthoritySource,
    uncertainty: ProjectMemoryUncertainty,
    lifecycle: ProjectMemoryLifecycle,
    current_truth: bool,
) -> None:
    if authority_source in LOW_AUTHORITY_SOURCES:
        if uncertainty is ProjectMemoryUncertainty.confirmed:
            raise ValueError("low_authority_cannot_be_confirmed_uncertainty")
        if lifecycle is ProjectMemoryLifecycle.confirmed:
            raise ValueError("low_authority_cannot_be_confirmed_lifecycle")
        if current_truth:
            raise ValueError("low_authority_cannot_be_current_truth")

    if current_truth and uncertainty is ProjectMemoryUncertainty.confirmed:
        if authority_source not in CONFIRMED_TRUTH_AUTHORITY_SOURCES:
            if authority_source not in DOC_DERIVED_AUTHORITY_SOURCES:
                raise ValueError("confirmed_current_truth_requires_high_authority")
            if lifecycle is ProjectMemoryLifecycle.confirmed:
                raise ValueError("doc_derived_cannot_be_confirmed_lifecycle_truth")


def validate_project_memory_record(record: ProjectMemoryRecord) -> list[str]:
    errors: list[str] = []
    if record.provenance.schema_version != PROJECT_MEMORY_SCHEMA_VERSION:
        errors.append("missing_or_invalid_provenance_schema_version")
    if record.scope is ProjectMemoryScope.session:
        if record.current_truth:
            errors.append("session_scope_cannot_be_current_project_truth")
    if record.is_stale and record.current_truth:
        errors.append("stale_record_cannot_be_current_truth")
    return errors


def authority_rank(authority_source: ProjectMemoryAuthoritySource) -> int:
    """Higher rank wins in modeled conflicts; repo/test above docs."""
    order = {
        ProjectMemoryAuthoritySource.owner_statement: 100,
        ProjectMemoryAuthoritySource.test_output: 90,
        ProjectMemoryAuthoritySource.repo_evidence: 85,
        ProjectMemoryAuthoritySource.project_status: 70,
        ProjectMemoryAuthoritySource.roadmap: 60,
        ProjectMemoryAuthoritySource.agents: 55,
        ProjectMemoryAuthoritySource.blueprint: 50,
        ProjectMemoryAuthoritySource.audit_doc: 40,
        ProjectMemoryAuthoritySource.inferred_memory: 20,
        ProjectMemoryAuthoritySource.tool_output: 10,
        ProjectMemoryAuthoritySource.provider_output: 10,
        ProjectMemoryAuthoritySource.internet_source: 5,
    }
    return order.get(authority_source, 0)


def _record_to_dict(record: object) -> dict[str, Any]:
    return asdict(record)


def _record_from_dict(cls: type, payload: dict[str, Any]) -> Any:
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")
    data = dict(payload)
    if "provenance" in data and isinstance(data["provenance"], dict):
        provenance = dict(data["provenance"])
        if isinstance(provenance.get("evidence_refs"), list):
            provenance["evidence_refs"] = tuple(provenance["evidence_refs"])
        data["provenance"] = ProjectMemoryProvenance(**provenance)
    if "relationships" in data and isinstance(data["relationships"], dict):
        data["relationships"] = RelationshipLinks(**data["relationships"])
    if "negative_markers" in data and isinstance(data["negative_markers"], dict):
        data["negative_markers"] = NegativeMemoryMarkers(**data["negative_markers"])
    if isinstance(data.get("exit_criteria_refs"), list):
        data["exit_criteria_refs"] = tuple(data["exit_criteria_refs"])
    if isinstance(data.get("related_record_ids"), list):
        data["related_record_ids"] = tuple(data["related_record_ids"])
    return cls(**data)


def project_memory_json_dumps(record: object) -> str:
    if not hasattr(record, "to_dict"):
        raise ValueError("record_not_serializable")
    return json.dumps(record.to_dict(), sort_keys=True)
