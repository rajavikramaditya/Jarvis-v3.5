# =========================================================
# FILE: core/services/v4/memory_conflict_dedupe_preview.py
# JARVIS v4 - CONFLICT + DEDUPE PREVIEW RUNTIME (Stage 2F S2F-M5)
# =========================================================
#
# CONTRACT:
# - Read-only conflict and dedupe preview over in-memory store/candidates
# - Never mutates, merges, resolves, deletes, or auto-fixes memory
# - Uses S2F-M1 temporal + S2F-M2 store + S2F-M3 candidates + S2F-M4 health handoff
# - No persistence, network, or import-time side effects
# =========================================================

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable

from core.services.v4.evidence_citation_runtime import EvidenceCandidate
from core.services.v4.memory_health_audit import assert_read_only_audit
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryEvidence,
    ProjectMemoryLifecycle,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
)
from core.services.v4.temporal_awareness import (
    SystemTemporalClock,
    TemporalClock,
    TemporalState,
    parse_temporal_value,
)

_HIGH_AUTHORITY = frozenset(
    {
        ProjectMemoryAuthority.OWNER.value,
        ProjectMemoryAuthority.REPO.value,
        ProjectMemoryAuthority.TEST.value,
    }
)

_TRUTH_BLOCKED_AUTHORITIES = frozenset(
    {
        ProjectMemoryAuthority.PROVIDER_OUTPUT.value,
        ProjectMemoryAuthority.INTERNET.value,
        ProjectMemoryAuthority.INFERRED.value,
        ProjectMemoryAuthority.UNKNOWN.value,
        ProjectMemoryAuthority.TOOL_OUTPUT.value,
    }
)

_BAD_TEMPORAL_STATES = frozenset(
    {
        TemporalState.STALE.value,
        TemporalState.EXPIRED.value,
        TemporalState.FUTURE.value,
        TemporalState.UNKNOWN.value,
    }
)

_NON_TRUTH_LIFECYCLES = frozenset(
    {
        ProjectMemoryLifecycle.REJECTED.value,
        ProjectMemoryLifecycle.SUPERSEDED.value,
        ProjectMemoryLifecycle.ARCHIVED.value,
    }
)

_AUTHORITY_RANK = {
    ProjectMemoryAuthority.OWNER.value: 100,
    ProjectMemoryAuthority.REPO.value: 90,
    ProjectMemoryAuthority.TEST.value: 85,
    ProjectMemoryAuthority.PROJECT_STATUS.value: 70,
    ProjectMemoryAuthority.ROADMAP.value: 60,
    ProjectMemoryAuthority.BLUEPRINT.value: 55,
    ProjectMemoryAuthority.AUDIT_DOC.value: 50,
    ProjectMemoryAuthority.TOOL_OUTPUT.value: 20,
    ProjectMemoryAuthority.PROVIDER_OUTPUT.value: 10,
    ProjectMemoryAuthority.INTERNET.value: 8,
    ProjectMemoryAuthority.INFERRED.value: 5,
    ProjectMemoryAuthority.UNKNOWN.value: 0,
}


class ConflictKind(str, Enum):
    DIRECT_VALUE_CONFLICT = "direct_value_conflict"
    AUTHORITY_CONFLICT = "authority_conflict"
    TEMPORAL_CONFLICT = "temporal_conflict"
    LIFECYCLE_CONFLICT = "lifecycle_conflict"
    CANDIDATE_RECORD_CONFLICT = "candidate_record_conflict"
    SOURCE_CONFLICT = "source_conflict"
    OWNER_DECISION_CONFLICT = "owner_decision_conflict"
    UNKNOWN_CONFLICT = "unknown_conflict"


class DedupeKind(str, Enum):
    EXACT_DUPLICATE = "exact_duplicate"
    SAME_KEY_TYPE = "same_key_type"
    SAME_VALUE_DIFFERENT_SOURCE = "same_value_different_source"
    SAME_CANDIDATE = "same_candidate"
    NEAR_DUPLICATE = "near_duplicate"
    UNKNOWN_DUPLICATE = "unknown_duplicate"


class PreviewSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class PreviewStatus(str, Enum):
    CLEAN = "clean"
    REVIEW_REQUIRED = "review_required"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class ConflictPreview:
    conflict_id: str
    kind: str
    severity: str
    subject_key: str
    subject_type: str
    record_ids: list[str]
    candidate_ids: list[str]
    evidence_ids: list[str]
    values: list[str]
    authorities: list[str]
    temporal_states: list[str]
    summary: str
    recommended_owner_actions: list[str]
    blocked: bool
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DedupeGroupPreview:
    group_id: str
    kind: str
    severity: str
    subject_key: str
    subject_type: str
    record_ids: list[str]
    candidate_ids: list[str]
    evidence_ids: list[str]
    suggested_primary_id: str | None
    duplicate_ids: list[str]
    summary: str
    recommended_owner_actions: list[str]
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ConflictDedupePreviewReport:
    report_id: str
    generated_at: datetime | None
    conflicts: list[ConflictPreview] = field(default_factory=list)
    dedupe_groups: list[DedupeGroupPreview] = field(default_factory=list)
    store_record_count: int = 0
    store_evidence_count: int = 0
    candidate_count: int = 0
    summary: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "generated_at": _datetime_to_iso(self.generated_at),
            "conflicts": [item.as_dict() for item in self.conflicts],
            "dedupe_groups": [item.as_dict() for item in self.dedupe_groups],
            "store_record_count": self.store_record_count,
            "store_evidence_count": self.store_evidence_count,
            "candidate_count": self.candidate_count,
            "summary": dict(self.summary),
            "metadata": dict(self.metadata),
        }

    def has_blockers(self) -> bool:
        return any(
            conflict.blocked
            and conflict.severity in {PreviewSeverity.CRITICAL.value, PreviewSeverity.ERROR.value}
            for conflict in self.conflicts
        )

    def conflicts_by_kind(self, kind: str) -> list[ConflictPreview]:
        return [item for item in self.conflicts if item.kind == kind]

    def dedupe_by_kind(self, kind: str) -> list[DedupeGroupPreview]:
        return [item for item in self.dedupe_groups if item.kind == kind]


def stable_preview_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def normalize_preview_value(value: str) -> str:
    return " ".join(str(value).replace("\r\n", "\n").strip().split()).lower()


def record_identity(record: ProjectMemoryRecordEnvelope) -> tuple[str, str]:
    return (record.record_type, record.key)


def candidate_identity(candidate: EvidenceCandidate) -> tuple[str, str]:
    return (candidate.candidate_type, candidate.key)


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    from core.services.v4.temporal_awareness import _datetime_to_iso as temporal_iso

    return temporal_iso(value)


def _resolve_generated_at(
    generated_at: datetime | str | None,
    clock: TemporalClock | None,
) -> datetime:
    parsed = parse_temporal_value(generated_at)
    if parsed is not None:
        return parsed
    if clock is not None:
        return clock.now()
    return SystemTemporalClock().now()


def _temporal_state(payload: dict | None) -> str:
    if not payload:
        return TemporalState.UNKNOWN.value
    if "state" in payload:
        return str(payload.get("state") or TemporalState.UNKNOWN.value)
    nested = payload.get("temporal_status")
    if isinstance(nested, dict) and nested.get("state") is not None:
        return str(nested.get("state"))
    return TemporalState.UNKNOWN.value


def _authority_rank(authority: str) -> int:
    return _AUTHORITY_RANK.get(authority, 0)


def _record_reference_time(record: ProjectMemoryRecordEnvelope) -> datetime | None:
    return record.updated_at or record.created_at


def _choose_primary_record_id(records: list[ProjectMemoryRecordEnvelope]) -> str:
    def sort_key(record: ProjectMemoryRecordEnvelope) -> tuple:
        ref_time = _record_reference_time(record)
        timestamp_rank = ref_time.timestamp() if ref_time is not None else 0.0
        return (
            0 if record.can_answer_as_truth() else 1,
            -_authority_rank(record.authority),
            -timestamp_rank,
            record.record_id,
        )

    return sorted(records, key=sort_key)[0].record_id


def _choose_primary_candidate_id(candidates: list[EvidenceCandidate]) -> str:
    def sort_key(candidate: EvidenceCandidate) -> tuple:
        return (-candidate.confidence, -_authority_rank(candidate.authority), candidate.candidate_id)

    return sorted(candidates, key=sort_key)[0].candidate_id


def detect_record_value_conflicts(store: ProjectMemoryStore) -> list[ConflictPreview]:
    grouped: dict[tuple[str, str], list[ProjectMemoryRecordEnvelope]] = {}
    for record in store.list_records():
        grouped.setdefault(record_identity(record), []).append(record)

    conflicts: list[ConflictPreview] = []
    for (record_type, key), records in sorted(grouped.items()):
        normalized_values = {normalize_preview_value(record.value) for record in records}
        if len(records) < 2 or len(normalized_values) <= 1:
            continue

        truth_capable = [record for record in records if record.can_answer_as_truth()]
        severity = (
            PreviewSeverity.ERROR.value
            if len(truth_capable) >= 2
            else PreviewSeverity.WARNING.value
        )
        blocked = len(truth_capable) >= 2
        values = sorted({record.value for record in records})
        authorities = sorted({record.authority for record in records})
        temporal_states = sorted({_temporal_state(record.temporal_status) for record in records})
        evidence_ids = sorted({item_id for record in records for item_id in record.evidence_ids})

        conflicts.append(
            ConflictPreview(
                conflict_id=stable_preview_id("conflict", ConflictKind.DIRECT_VALUE_CONFLICT.value, record_type, key),
                kind=ConflictKind.DIRECT_VALUE_CONFLICT.value,
                severity=severity,
                subject_key=key,
                subject_type=record_type,
                record_ids=sorted(record.record_id for record in records),
                candidate_ids=[],
                evidence_ids=evidence_ids,
                values=values,
                authorities=authorities,
                temporal_states=temporal_states,
                summary=f"Records share type/key but differ in value: {record_type}/{key}.",
                recommended_owner_actions=[
                    "review_conflicting_records",
                    "request_more_evidence",
                    "mark_historical",
                ],
                blocked=blocked,
                metadata={"normalized_values": sorted(normalized_values)},
            )
        )
    return conflicts


def detect_candidate_record_conflicts(
    store: ProjectMemoryStore,
    candidates: list[EvidenceCandidate],
) -> list[ConflictPreview]:
    record_index: dict[tuple[str, str], list[ProjectMemoryRecordEnvelope]] = {}
    for record in store.list_records():
        record_index.setdefault(record_identity(record), []).append(record)

    conflicts: list[ConflictPreview] = []
    for candidate in candidates:
        identity = candidate_identity(candidate)
        matching_records = record_index.get(identity, [])
        candidate_norm = normalize_preview_value(candidate.value)
        for record in matching_records:
            if normalize_preview_value(record.value) == candidate_norm:
                continue

            blocked = record.can_answer_as_truth() and record.authority in _HIGH_AUTHORITY
            severity = PreviewSeverity.ERROR.value if blocked else PreviewSeverity.WARNING.value
            conflicts.append(
                ConflictPreview(
                    conflict_id=stable_preview_id(
                        "conflict",
                        ConflictKind.CANDIDATE_RECORD_CONFLICT.value,
                        candidate.candidate_id,
                        record.record_id,
                    ),
                    kind=ConflictKind.CANDIDATE_RECORD_CONFLICT.value,
                    severity=severity,
                    subject_key=candidate.key,
                    subject_type=candidate.candidate_type,
                    record_ids=[record.record_id],
                    candidate_ids=[candidate.candidate_id],
                    evidence_ids=sorted(set(record.evidence_ids)),
                    values=sorted({candidate.value, record.value}),
                    authorities=sorted({candidate.authority, record.authority}),
                    temporal_states=sorted(
                        {
                            _temporal_state(candidate.temporal_status),
                            _temporal_state(record.temporal_status),
                        }
                    ),
                    summary="Candidate contradicts existing record for same type/key.",
                    recommended_owner_actions=[
                        "review_candidate",
                        "reject_candidate",
                        "mark_historical",
                        "request_more_evidence",
                    ],
                    blocked=blocked,
                    metadata={"candidate_only": True},
                )
            )
    return conflicts


def detect_authority_conflicts(store: ProjectMemoryStore) -> list[ConflictPreview]:
    grouped: dict[tuple[str, str, str], list[ProjectMemoryRecordEnvelope]] = {}
    for record in store.list_records():
        bucket = (record.record_type, record.key, normalize_preview_value(record.value))
        grouped.setdefault(bucket, []).append(record)

    conflicts: list[ConflictPreview] = []
    for (record_type, key, norm_value), records in sorted(grouped.items()):
        authorities = sorted({record.authority for record in records})
        if len(authorities) <= 1:
            continue

        truth_capable = [record for record in records if record.can_answer_as_truth()]
        blocked_authority = [
            record for record in truth_capable if record.authority in _TRUTH_BLOCKED_AUTHORITIES
        ]
        if blocked_authority:
            severity = PreviewSeverity.CRITICAL.value
            blocked = True
        elif len(truth_capable) >= 2:
            severity = PreviewSeverity.ERROR.value
            blocked = True
        else:
            severity = PreviewSeverity.WARNING.value
            blocked = False

        conflicts.append(
            ConflictPreview(
                conflict_id=stable_preview_id(
                    "conflict",
                    ConflictKind.AUTHORITY_CONFLICT.value,
                    record_type,
                    key,
                    norm_value,
                ),
                kind=ConflictKind.AUTHORITY_CONFLICT.value,
                severity=severity,
                subject_key=key,
                subject_type=record_type,
                record_ids=sorted(record.record_id for record in records),
                candidate_ids=[],
                evidence_ids=sorted({item_id for record in records for item_id in record.evidence_ids}),
                values=sorted({record.value for record in records}),
                authorities=authorities,
                temporal_states=sorted({_temporal_state(record.temporal_status) for record in records}),
                summary=f"Same type/key/value with conflicting authorities: {record_type}/{key}.",
                recommended_owner_actions=[
                    "review_authority_precedence",
                    "demote_lower_authority_record",
                    "request_owner_decision",
                ],
                blocked=blocked,
                metadata={"normalized_value": norm_value},
            )
        )
    for record in store.list_records():
        if (
            record.lifecycle == ProjectMemoryLifecycle.CONFIRMED.value
            and record.authority in _TRUTH_BLOCKED_AUTHORITIES
        ):
            conflicts.append(
                ConflictPreview(
                    conflict_id=stable_preview_id(
                        "conflict",
                        ConflictKind.AUTHORITY_CONFLICT.value,
                        "blocked_authority",
                        record.record_id,
                    ),
                    kind=ConflictKind.AUTHORITY_CONFLICT.value,
                    severity=PreviewSeverity.CRITICAL.value,
                    subject_key=record.key,
                    subject_type=record.record_type,
                    record_ids=[record.record_id],
                    candidate_ids=[],
                    evidence_ids=list(record.evidence_ids),
                    values=[record.value],
                    authorities=[record.authority],
                    temporal_states=[_temporal_state(record.temporal_status)],
                    summary=f"Blocked authority {record.authority} must not be confirmed truth.",
                    recommended_owner_actions=[
                        "demote_to_candidate",
                        "reject_record",
                        "request_owner_decision",
                    ],
                    blocked=True,
                    metadata={"blocked_authority": record.authority},
                )
            )
    return conflicts


def detect_temporal_conflicts(store: ProjectMemoryStore) -> list[ConflictPreview]:
    grouped: dict[tuple[str, str], list[ProjectMemoryRecordEnvelope]] = {}
    for record in store.list_records():
        grouped.setdefault(record_identity(record), []).append(record)

    conflicts: list[ConflictPreview] = []
    for (record_type, key), records in sorted(grouped.items()):
        if len(records) < 2:
            continue
        states = {_temporal_state(record.temporal_status) for record in records}
        has_current = TemporalState.CURRENT.value in states
        has_bad = bool(states.intersection(_BAD_TEMPORAL_STATES))
        if not (has_current and has_bad):
            continue

        stale_truth = [
            record
            for record in records
            if record.can_answer_as_truth()
            and _temporal_state(record.temporal_status) in _BAD_TEMPORAL_STATES
        ]
        severity = (
            PreviewSeverity.ERROR.value if stale_truth else PreviewSeverity.WARNING.value
        )
        conflicts.append(
            ConflictPreview(
                conflict_id=stable_preview_id(
                    "conflict",
                    ConflictKind.TEMPORAL_CONFLICT.value,
                    record_type,
                    key,
                ),
                kind=ConflictKind.TEMPORAL_CONFLICT.value,
                severity=severity,
                subject_key=key,
                subject_type=record_type,
                record_ids=sorted(record.record_id for record in records),
                candidate_ids=[],
                evidence_ids=sorted({item_id for record in records for item_id in record.evidence_ids}),
                values=sorted({record.value for record in records}),
                authorities=sorted({record.authority for record in records}),
                temporal_states=sorted(states),
                summary=f"Current and non-current temporal states coexist for {record_type}/{key}.",
                recommended_owner_actions=[
                    "refresh_temporal_reference",
                    "mark_historical",
                    "review_stale_record",
                ],
                blocked=bool(stale_truth),
                metadata={},
            )
        )
    return conflicts


def detect_lifecycle_conflicts(store: ProjectMemoryStore) -> list[ConflictPreview]:
    conflicts: list[ConflictPreview] = []
    for record in store.list_records():
        if record.lifecycle in _NON_TRUTH_LIFECYCLES and record.can_answer_as_truth():
            conflicts.append(
                ConflictPreview(
                    conflict_id=stable_preview_id(
                        "conflict",
                        ConflictKind.LIFECYCLE_CONFLICT.value,
                        record.record_id,
                    ),
                    kind=ConflictKind.LIFECYCLE_CONFLICT.value,
                    severity=PreviewSeverity.CRITICAL.value,
                    subject_key=record.key,
                    subject_type=record.record_type,
                    record_ids=[record.record_id],
                    candidate_ids=[],
                    evidence_ids=list(record.evidence_ids),
                    values=[record.value],
                    authorities=[record.authority],
                    temporal_states=[_temporal_state(record.temporal_status)],
                    summary=f"Record lifecycle {record.lifecycle} must not answer as truth.",
                    recommended_owner_actions=[
                        "demote_record",
                        "supersede_record",
                        "archive_record",
                    ],
                    blocked=True,
                    metadata={"lifecycle": record.lifecycle},
                )
            )
    return conflicts


def detect_record_dedupe_groups(store: ProjectMemoryStore) -> list[DedupeGroupPreview]:
    by_identity: dict[tuple[str, str], list[ProjectMemoryRecordEnvelope]] = {}
    by_exact: dict[tuple[str, str, str], list[ProjectMemoryRecordEnvelope]] = {}
    for record in store.list_records():
        identity = record_identity(record)
        by_identity.setdefault(identity, []).append(record)
        exact_key = (record.record_type, record.key, normalize_preview_value(record.value))
        by_exact.setdefault(exact_key, []).append(record)

    groups: list[DedupeGroupPreview] = []
    seen_group_keys: set[str] = set()

    for exact_key, records in sorted(by_exact.items()):
        if len(records) < 2:
            continue
        record_type, key, norm_value = exact_key
        group_key = stable_preview_id("dedupe", DedupeKind.EXACT_DUPLICATE.value, *exact_key)
        if group_key in seen_group_keys:
            continue
        seen_group_keys.add(group_key)
        primary_id = _choose_primary_record_id(records)
        duplicate_ids = sorted(record.record_id for record in records if record.record_id != primary_id)
        groups.append(
            DedupeGroupPreview(
                group_id=group_key,
                kind=DedupeKind.EXACT_DUPLICATE.value,
                severity=PreviewSeverity.INFO.value,
                subject_key=key,
                subject_type=record_type,
                record_ids=sorted(record.record_id for record in records),
                candidate_ids=[],
                evidence_ids=sorted({item_id for record in records for item_id in record.evidence_ids}),
                suggested_primary_id=primary_id,
                duplicate_ids=duplicate_ids,
                summary=f"Exact duplicate records for {record_type}/{key}.",
                recommended_owner_actions=["review_duplicate_group", "select_primary_record"],
                metadata={"normalized_value": norm_value},
            )
        )

    for identity, records in sorted(by_identity.items()):
        if len(records) < 2:
            continue
        record_type, key = identity
        normalized_values = {normalize_preview_value(record.value) for record in records}
        if len(normalized_values) <= 1:
            continue
        group_key = stable_preview_id("dedupe", DedupeKind.SAME_KEY_TYPE.value, record_type, key)
        if group_key in seen_group_keys:
            continue
        seen_group_keys.add(group_key)
        primary_id = _choose_primary_record_id(records)
        duplicate_ids = sorted(record.record_id for record in records if record.record_id != primary_id)
        groups.append(
            DedupeGroupPreview(
                group_id=group_key,
                kind=DedupeKind.SAME_KEY_TYPE.value,
                severity=PreviewSeverity.WARNING.value,
                subject_key=key,
                subject_type=record_type,
                record_ids=sorted(record.record_id for record in records),
                candidate_ids=[],
                evidence_ids=sorted({item_id for record in records for item_id in record.evidence_ids}),
                suggested_primary_id=primary_id,
                duplicate_ids=duplicate_ids,
                summary=f"Multiple records share type/key: {record_type}/{key}.",
                recommended_owner_actions=["review_duplicate_group", "select_primary_record"],
                metadata={"normalized_values": sorted(normalized_values)},
            )
        )

    return groups


def detect_candidate_dedupe_groups(candidates: list[EvidenceCandidate]) -> list[DedupeGroupPreview]:
    grouped: dict[tuple[str, str, str], list[EvidenceCandidate]] = {}
    for candidate in candidates:
        bucket = (
            candidate.candidate_type,
            candidate.key,
            normalize_preview_value(candidate.value),
        )
        grouped.setdefault(bucket, []).append(candidate)

    groups: list[DedupeGroupPreview] = []
    for bucket, items in sorted(grouped.items()):
        if len(items) < 2:
            continue
        candidate_type, key, norm_value = bucket
        primary_id = _choose_primary_candidate_id(items)
        duplicate_ids = sorted(item.candidate_id for item in items if item.candidate_id != primary_id)
        groups.append(
            DedupeGroupPreview(
                group_id=stable_preview_id("dedupe", DedupeKind.SAME_CANDIDATE.value, *bucket),
                kind=DedupeKind.SAME_CANDIDATE.value,
                severity=PreviewSeverity.INFO.value,
                subject_key=key,
                subject_type=candidate_type,
                record_ids=[],
                candidate_ids=sorted(item.candidate_id for item in items),
                evidence_ids=[],
                suggested_primary_id=primary_id,
                duplicate_ids=duplicate_ids,
                summary=f"Duplicate candidates for {candidate_type}/{key}.",
                recommended_owner_actions=["review_candidate_group", "select_primary_candidate"],
                metadata={"normalized_value": norm_value, "candidate_only": True},
            )
        )
    return groups


def detect_evidence_dedupe_groups(store: ProjectMemoryStore) -> list[DedupeGroupPreview]:
    by_checksum: dict[str, list[ProjectMemoryEvidence]] = {}
    by_source: dict[tuple[str, str, str, str], list[ProjectMemoryEvidence]] = {}
    for evidence in store.list_evidence():
        if evidence.checksum:
            by_checksum.setdefault(evidence.checksum, []).append(evidence)
        source_key = (
            evidence.source_ref or "",
            evidence.source_path or "",
            str(evidence.metadata.get("source_url", "")),
            evidence.checksum or "",
        )
        if any(source_key):
            by_source.setdefault(source_key, []).append(evidence)

    groups: list[DedupeGroupPreview] = []
    seen: set[str] = set()

    for checksum, items in sorted(by_checksum.items()):
        if len(items) < 2:
            continue
        group_id = stable_preview_id("dedupe", DedupeKind.EXACT_DUPLICATE.value, "checksum", checksum)
        if group_id in seen:
            continue
        seen.add(group_id)
        primary_id = sorted(item.evidence_id for item in items)[0]
        duplicate_ids = sorted(item.evidence_id for item in items if item.evidence_id != primary_id)
        groups.append(
            DedupeGroupPreview(
                group_id=group_id,
                kind=DedupeKind.EXACT_DUPLICATE.value,
                severity=PreviewSeverity.INFO.value,
                subject_key=checksum[:16],
                subject_type="evidence",
                record_ids=[],
                candidate_ids=[],
                evidence_ids=sorted(item.evidence_id for item in items),
                suggested_primary_id=primary_id,
                duplicate_ids=duplicate_ids,
                summary="Evidence items share checksum.",
                recommended_owner_actions=["review_evidence_group", "select_primary_evidence"],
                metadata={"checksum": checksum},
            )
        )

    for source_key, items in sorted(by_source.items()):
        if len(items) < 2:
            continue
        group_id = stable_preview_id("dedupe", DedupeKind.SAME_VALUE_DIFFERENT_SOURCE.value, *source_key)
        if group_id in seen:
            continue
        seen.add(group_id)
        primary_id = sorted(item.evidence_id for item in items)[0]
        duplicate_ids = sorted(item.evidence_id for item in items if item.evidence_id != primary_id)
        groups.append(
            DedupeGroupPreview(
                group_id=group_id,
                kind=DedupeKind.SAME_VALUE_DIFFERENT_SOURCE.value,
                severity=PreviewSeverity.WARNING.value,
                subject_key=source_key[0] or source_key[1] or "evidence",
                subject_type="evidence",
                record_ids=[],
                candidate_ids=[],
                evidence_ids=sorted(item.evidence_id for item in items),
                suggested_primary_id=primary_id,
                duplicate_ids=duplicate_ids,
                summary="Evidence items share source identity.",
                recommended_owner_actions=["review_evidence_group", "select_primary_evidence"],
                metadata={
                    "source_ref": source_key[0],
                    "source_path": source_key[1],
                    "source_url": source_key[2],
                },
            )
        )

    return groups


def build_conflict_dedupe_preview_report(
    store: ProjectMemoryStore | None = None,
    candidates: list[EvidenceCandidate] | None = None,
    generated_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> ConflictDedupePreviewReport:
    generated = _resolve_generated_at(generated_at, clock)
    candidate_list = list(candidates or [])

    conflicts: list[ConflictPreview] = []
    dedupe_groups: list[DedupeGroupPreview] = []

    if store is not None:
        conflicts.extend(detect_record_value_conflicts(store))
        conflicts.extend(detect_authority_conflicts(store))
        conflicts.extend(detect_temporal_conflicts(store))
        conflicts.extend(detect_lifecycle_conflicts(store))
        dedupe_groups.extend(detect_record_dedupe_groups(store))
        dedupe_groups.extend(detect_evidence_dedupe_groups(store))

    if store is not None and candidate_list:
        conflicts.extend(detect_candidate_record_conflicts(store, candidate_list))

    if candidate_list:
        dedupe_groups.extend(detect_candidate_dedupe_groups(candidate_list))

    conflicts = sorted(conflicts, key=lambda item: item.conflict_id)
    dedupe_groups = sorted(dedupe_groups, key=lambda item: item.group_id)

    blocker_count = sum(
        1
        for conflict in conflicts
        if conflict.blocked
        and conflict.severity in {PreviewSeverity.CRITICAL.value, PreviewSeverity.ERROR.value}
    )
    conflict_kind_counts = Counter(conflict.kind for conflict in conflicts)
    dedupe_kind_counts = Counter(group.kind for group in dedupe_groups)

    report_id = stable_preview_id(
        "report",
        _datetime_to_iso(generated) or "",
        str(len(conflicts)),
        str(len(dedupe_groups)),
        "|".join(conflict.conflict_id for conflict in conflicts),
        "|".join(group.group_id for group in dedupe_groups),
    )

    report = ConflictDedupePreviewReport(
        report_id=report_id,
        generated_at=generated,
        conflicts=conflicts,
        dedupe_groups=dedupe_groups,
        store_record_count=len(store.list_records()) if store else 0,
        store_evidence_count=len(store.list_evidence()) if store else 0,
        candidate_count=len(candidate_list),
        summary={
            "conflict_count": len(conflicts),
            "blocker_count": blocker_count,
            "dedupe_group_count": len(dedupe_groups),
            "conflict_kind_counts": dict(conflict_kind_counts),
            "dedupe_kind_counts": dict(dedupe_kind_counts),
        },
        metadata=dict(metadata or {}),
    )
    return report


def owner_visible_conflict_dedupe_summary(report: ConflictDedupePreviewReport) -> dict[str, Any]:
    blocker_count = report.summary.get("blocker_count", 0)
    conflict_count = report.summary.get("conflict_count", len(report.conflicts))
    dedupe_group_count = report.summary.get("dedupe_group_count", len(report.dedupe_groups))

    if report.has_blockers() or blocker_count:
        status = PreviewStatus.BLOCKED.value
    elif conflict_count or dedupe_group_count:
        status = PreviewStatus.REVIEW_REQUIRED.value
    else:
        status = PreviewStatus.CLEAN.value

    top_conflicts = [
        {
            "conflict_id": item.conflict_id,
            "kind": item.kind,
            "severity": item.severity,
            "subject_type": item.subject_type,
            "subject_key": item.subject_key,
            "recommended_owner_actions": list(item.recommended_owner_actions),
            "record_ids": list(item.record_ids),
            "candidate_ids": list(item.candidate_ids),
        }
        for item in report.conflicts[:5]
    ]
    top_dedupe_groups = [
        {
            "group_id": item.group_id,
            "kind": item.kind,
            "severity": item.severity,
            "subject_type": item.subject_type,
            "subject_key": item.subject_key,
            "recommended_owner_actions": list(item.recommended_owner_actions),
            "suggested_primary_id": item.suggested_primary_id,
            "duplicate_ids": list(item.duplicate_ids),
        }
        for item in report.dedupe_groups[:5]
    ]

    if status == PreviewStatus.BLOCKED.value:
        recommended_next_action = "resolve_blockers_before_promotion"
    elif status == PreviewStatus.REVIEW_REQUIRED.value:
        recommended_next_action = "owner_review_conflicts_and_duplicates"
    else:
        recommended_next_action = "no_preview_action_required"

    return {
        "report_id": report.report_id,
        "generated_at": _datetime_to_iso(report.generated_at),
        "status": status,
        "conflict_count": conflict_count,
        "blocker_count": blocker_count,
        "dedupe_group_count": dedupe_group_count,
        "conflict_kind_counts": dict(report.summary.get("conflict_kind_counts", {})),
        "dedupe_kind_counts": dict(report.summary.get("dedupe_kind_counts", {})),
        "top_conflicts": top_conflicts,
        "top_dedupe_groups": top_dedupe_groups,
        "recommended_next_action": recommended_next_action,
    }


def assert_preview_read_only(
    store: ProjectMemoryStore | None,
    candidates: list[EvidenceCandidate] | None,
    preview_callable: Callable[[], Any],
) -> bool:
    return assert_read_only_audit(store, candidates, preview_callable)
