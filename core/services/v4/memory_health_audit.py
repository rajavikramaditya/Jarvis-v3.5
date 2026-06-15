# =========================================================
# FILE: core/services/v4/memory_health_audit.py
# JARVIS v4 - MEMORY HEALTH SELF-AUDIT RUNTIME (Stage 2F S2F-M4)
# =========================================================
#
# CONTRACT:
# - Read-only health audit over in-memory store and evidence candidates
# - Reports findings; never mutates, confirms, merges, or auto-fixes
# - Uses S2F-M1 temporal + S2F-M2 store + S2F-M3 citation candidates
# - No persistence, network, or import-time side effects
# =========================================================

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable

from core.services.v4.evidence_citation_runtime import (
    CandidateValidationState,
    EvidenceCandidate,
    validate_citation,
    validate_evidence_candidate,
)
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

_EXTERNAL_CITATION_SOURCES = frozenset(
    {
        "tool_output",
        "provider_output",
        "internet_source",
        "api_response",
        "webpage_snapshot",
        "inferred_summary",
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

_NON_TRUTH_LIFECYCLES = frozenset(
    {
        ProjectMemoryLifecycle.REJECTED.value,
        ProjectMemoryLifecycle.SUPERSEDED.value,
        ProjectMemoryLifecycle.ARCHIVED.value,
    }
)

_BAD_TEMPORAL_STATES = frozenset(
    {
        TemporalState.UNKNOWN.value,
        TemporalState.FUTURE.value,
        TemporalState.EXPIRED.value,
    }
)

_BLOCKED_MARKERS = frozenset({"blocked", "denied", "forbidden"})


class HealthSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class HealthCategory(str, Enum):
    TEMPORAL = "temporal"
    PROVENANCE = "provenance"
    CITATION = "citation"
    LIFECYCLE = "lifecycle"
    AUTHORITY = "authority"
    DUPLICATE = "duplicate"
    CONFLICT = "conflict"
    PERMISSION = "permission"
    SAFETY = "safety"
    BOUNDARY = "boundary"
    STORE = "store"
    CANDIDATE = "candidate"


class ReportStatus(str, Enum):
    PASS = "pass"
    PASS_WITH_WARNINGS = "pass_with_warnings"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class HealthFinding:
    finding_id: str
    severity: str
    category: str
    subject_type: str
    subject_id: str | None
    title: str
    detail: str
    recommended_action: str
    evidence_refs: list[str]
    blocked: bool
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MemoryHealthReport:
    report_id: str
    generated_at: datetime | None
    findings: list[HealthFinding] = field(default_factory=list)
    store_evidence_count: int = 0
    store_record_count: int = 0
    candidate_count: int = 0
    summary: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "generated_at": _datetime_to_iso(self.generated_at),
            "findings": [item.as_dict() for item in self.findings],
            "store_evidence_count": self.store_evidence_count,
            "store_record_count": self.store_record_count,
            "candidate_count": self.candidate_count,
            "summary": dict(self.summary),
            "metadata": dict(self.metadata),
        }

    def has_blockers(self) -> bool:
        return any(
            finding.blocked
            and finding.severity in {HealthSeverity.CRITICAL.value, HealthSeverity.ERROR.value}
            for finding in self.findings
        )

    def findings_by_severity(self, severity: str) -> list[HealthFinding]:
        return [finding for finding in self.findings if finding.severity == severity]

    def findings_by_category(self, category: str) -> list[HealthFinding]:
        return [finding for finding in self.findings if finding.category == category]


def stable_health_finding_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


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


def _temporal_state(payload: dict | None) -> str | None:
    if not payload:
        return None
    if "state" in payload:
        return str(payload.get("state"))
    nested = payload.get("temporal_status")
    if isinstance(nested, dict):
        return str(nested.get("state")) if nested.get("state") is not None else None
    return None


def _make_finding(
    *,
    severity: str,
    category: str,
    subject_type: str,
    subject_id: str | None,
    title: str,
    detail: str,
    recommended_action: str,
    evidence_refs: list[str] | None = None,
    blocked: bool = False,
    metadata: dict | None = None,
) -> HealthFinding:
    finding_id = stable_health_finding_id(
        severity,
        category,
        subject_type,
        subject_id or "",
        title,
        detail,
    )
    return HealthFinding(
        finding_id=finding_id,
        severity=severity,
        category=category,
        subject_type=subject_type,
        subject_id=subject_id,
        title=title,
        detail=detail,
        recommended_action=recommended_action,
        evidence_refs=list(evidence_refs or []),
        blocked=blocked,
        metadata=dict(metadata or {}),
    )


def classify_report_status(report: MemoryHealthReport) -> str:
    if report.has_blockers():
        return ReportStatus.BLOCKED.value
    if any(finding.severity == HealthSeverity.WARNING.value for finding in report.findings):
        return ReportStatus.PASS_WITH_WARNINGS.value
    if any(
        finding.severity in {HealthSeverity.ERROR.value, HealthSeverity.CRITICAL.value}
        for finding in report.findings
    ):
        return ReportStatus.BLOCKED.value
    return ReportStatus.PASS.value


def audit_project_memory_store(
    store: ProjectMemoryStore,
    clock: TemporalClock | None = None,
) -> list[HealthFinding]:
    del clock
    findings: list[HealthFinding] = []
    evidence_by_id = {item.evidence_id: item for item in store.list_evidence()}

    for evidence in store.list_evidence():
        if not evidence.source_path and not evidence.source_ref:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.WARNING.value,
                    category=HealthCategory.PROVENANCE.value,
                    subject_type="evidence",
                    subject_id=evidence.evidence_id,
                    title="evidence_missing_source_reference",
                    detail="Evidence item lacks source_path and source_ref.",
                    recommended_action="attach_explicit_source_reference",
                    evidence_refs=[evidence.evidence_id],
                )
            )
        if not evidence.checksum:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.WARNING.value,
                    category=HealthCategory.PROVENANCE.value,
                    subject_type="evidence",
                    subject_id=evidence.evidence_id,
                    title="evidence_missing_checksum",
                    detail="Evidence item lacks checksum.",
                    recommended_action="compute_checksum_from_source_content",
                    evidence_refs=[evidence.evidence_id],
                )
            )
        state = _temporal_state(evidence.temporal_status)
        if state in _BAD_TEMPORAL_STATES:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.WARNING.value
                    if state == TemporalState.UNKNOWN.value
                    else HealthSeverity.ERROR.value,
                    category=HealthCategory.TEMPORAL.value,
                    subject_type="evidence",
                    subject_id=evidence.evidence_id,
                    title=f"evidence_temporal_{state}",
                    detail=f"Evidence temporal state is {state}.",
                    recommended_action="refresh_or_revalidate_evidence",
                    evidence_refs=[evidence.evidence_id],
                    metadata={"temporal_state": state},
                )
            )

    duplicate_groups = detect_duplicate_record_groups(store)
    for group in duplicate_groups:
        findings.append(
            _make_finding(
                severity=HealthSeverity.INFO.value
                if len(group["record_ids"]) == 2
                else HealthSeverity.WARNING.value,
                category=HealthCategory.DUPLICATE.value,
                subject_type="record_group",
                subject_id=f"{group['record_type']}:{group['key']}",
                title="duplicate_record_key_type",
                detail=f"Multiple records share type/key: {group['record_type']}/{group['key']}.",
                recommended_action="review_duplicate_group_no_auto_merge",
                evidence_refs=list(group["record_ids"]),
                metadata={"duplicate_group": group},
            )
        )

    for record in store.list_records():
        if not record.key.strip() or not record.value.strip():
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.STORE.value,
                    subject_type="record",
                    subject_id=record.record_id,
                    title="record_empty_key_or_value",
                    detail="Record has empty key or value.",
                    recommended_action="fix_or_remove_invalid_record",
                    evidence_refs=list(record.evidence_ids),
                    blocked=True,
                )
            )
        if record.confidence < 0.0 or record.confidence > 1.0:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.STORE.value,
                    subject_type="record",
                    subject_id=record.record_id,
                    title="record_invalid_confidence",
                    detail=f"Record confidence {record.confidence} outside 0..1.",
                    recommended_action="correct_confidence_score",
                    evidence_refs=list(record.evidence_ids),
                    blocked=True,
                )
            )
        if not record.evidence_ids:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.PROVENANCE.value,
                    subject_type="record",
                    subject_id=record.record_id,
                    title="record_missing_evidence_refs",
                    detail="Record has no linked evidence_ids.",
                    recommended_action="attach_supporting_evidence",
                    evidence_refs=[],
                    blocked=True,
                )
            )
        else:
            missing = [item_id for item_id in record.evidence_ids if item_id not in evidence_by_id]
            if missing:
                findings.append(
                    _make_finding(
                        severity=HealthSeverity.WARNING.value,
                        category=HealthCategory.PROVENANCE.value,
                        subject_type="record",
                        subject_id=record.record_id,
                        title="record_missing_linked_evidence",
                        detail=f"Record references missing evidence: {', '.join(missing)}.",
                        recommended_action="restore_or_remove_broken_evidence_refs",
                        evidence_refs=list(record.evidence_ids),
                    )
                )

        if record.lifecycle in _NON_TRUTH_LIFECYCLES and record.can_answer_as_truth():
            findings.append(
                _make_finding(
                    severity=HealthSeverity.CRITICAL.value,
                    category=HealthCategory.LIFECYCLE.value,
                    subject_type="record",
                    subject_id=record.record_id,
                    title="non_truth_lifecycle_marked_truth",
                    detail=f"Record lifecycle {record.lifecycle} must not answer as truth.",
                    recommended_action="demote_or_supersede_record",
                    evidence_refs=list(record.evidence_ids),
                    blocked=True,
                )
            )

        if record.authority in _TRUTH_BLOCKED_AUTHORITIES:
            if record.lifecycle == ProjectMemoryLifecycle.CONFIRMED.value or record.can_answer_as_truth():
                findings.append(
                    _make_finding(
                        severity=HealthSeverity.CRITICAL.value,
                        category=HealthCategory.AUTHORITY.value,
                        subject_type="record",
                        subject_id=record.record_id,
                        title="blocked_authority_truth_attempt",
                        detail=f"Record authority {record.authority} must not be confirmed truth.",
                        recommended_action="demote_to_candidate_or_needs_review",
                        evidence_refs=list(record.evidence_ids),
                        blocked=True,
                    )
                )

        state = _temporal_state(record.temporal_status)
        if state in _BAD_TEMPORAL_STATES:
            severity = (
                HealthSeverity.CRITICAL.value
                if record.can_answer_as_truth()
                else HealthSeverity.WARNING.value
            )
            findings.append(
                _make_finding(
                    severity=severity,
                    category=HealthCategory.TEMPORAL.value,
                    subject_type="record",
                    subject_id=record.record_id,
                    title=f"record_temporal_{state}",
                    detail=f"Record temporal state is {state}.",
                    recommended_action="refresh_temporal_reference",
                    evidence_refs=list(record.evidence_ids),
                    blocked=record.can_answer_as_truth(),
                    metadata={"temporal_state": state},
                )
            )

        if record.created_at is None or record.updated_at is None:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.INFO.value,
                    category=HealthCategory.TEMPORAL.value,
                    subject_type="record",
                    subject_id=record.record_id,
                    title="record_missing_timestamp",
                    detail="Record missing created_at or updated_at.",
                    recommended_action="attach_explicit_timestamps",
                    evidence_refs=list(record.evidence_ids),
                )
            )

        permission_marker = str(record.metadata.get("permission_marker", "")).lower()
        safety_marker = str(record.metadata.get("safety_marker", "")).lower()
        if permission_marker in _BLOCKED_MARKERS or safety_marker in _BLOCKED_MARKERS:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.SAFETY.value,
                    subject_type="record",
                    subject_id=record.record_id,
                    title="record_blocked_marker_present",
                    detail="Record metadata indicates blocked permission/safety marker.",
                    recommended_action="owner_review_required",
                    evidence_refs=list(record.evidence_ids),
                    blocked=True,
                )
            )

    return findings


def audit_evidence_candidates(
    candidates: list[EvidenceCandidate],
    clock: TemporalClock | None = None,
) -> list[HealthFinding]:
    del clock
    findings: list[HealthFinding] = []

    duplicate_groups = detect_basic_candidate_duplicate_groups(candidates)
    for group in duplicate_groups:
        findings.append(
            _make_finding(
                severity=HealthSeverity.INFO.value,
                category=HealthCategory.DUPLICATE.value,
                subject_type="candidate_group",
                subject_id=f"{group['candidate_type']}:{group['key']}",
                title="duplicate_candidate_preview",
                detail="Multiple candidates share type/key/value.",
                recommended_action="review_duplicate_group_no_auto_merge",
                evidence_refs=list(group["candidate_ids"]),
                metadata={"duplicate_group": group},
            )
        )

    for candidate in candidates:
        validation = validate_evidence_candidate(candidate)

        if not candidate.has_citation():
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.CITATION.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="candidate_missing_citation",
                    detail="Candidate has no citations.",
                    recommended_action="attach_citation_before_review",
                    blocked=True,
                )
            )

        if validation.state == CandidateValidationState.INVALID.value:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.CANDIDATE.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="candidate_invalid",
                    detail="Candidate failed validation.",
                    recommended_action="fix_candidate_or_reject",
                    blocked=True,
                    metadata={"errors": validation.errors},
                )
            )
        elif validation.state == CandidateValidationState.BLOCKED.value:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.CRITICAL.value,
                    category=HealthCategory.SAFETY.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="candidate_blocked",
                    detail="Candidate validation state is blocked.",
                    recommended_action="owner_review_required",
                    blocked=True,
                    metadata={"errors": validation.errors},
                )
            )
        elif validation.state == CandidateValidationState.NEEDS_REVIEW.value:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.WARNING.value,
                    category=HealthCategory.SAFETY.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="candidate_needs_review",
                    detail="External or low-trust candidate requires owner review.",
                    recommended_action="keep_candidate_only_until_review",
                    metadata={"candidate_only": validation.candidate_only},
                )
            )

        if validation.external_source_present:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.WARNING.value,
                    category=HealthCategory.SAFETY.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="external_source_candidate_only",
                    detail="Candidate includes external provider/tool/internet source.",
                    recommended_action="do_not_promote_without_owner_gate",
                    metadata={"candidate_only": True},
                )
            )

        if candidate.confidence < 0.0 or candidate.confidence > 1.0:
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.AUTHORITY.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="candidate_invalid_confidence",
                    detail=f"Candidate confidence {candidate.confidence} outside 0..1.",
                    recommended_action="correct_confidence_score",
                    blocked=True,
                )
            )

        if not candidate.key.strip() or not candidate.value.strip():
            findings.append(
                _make_finding(
                    severity=HealthSeverity.ERROR.value,
                    category=HealthCategory.CANDIDATE.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="candidate_empty_key_or_value",
                    detail="Candidate has empty key or value.",
                    recommended_action="fix_or_reject_candidate",
                    blocked=True,
                )
            )

        if candidate.can_be_truth_now():
            findings.append(
                _make_finding(
                    severity=HealthSeverity.CRITICAL.value,
                    category=HealthCategory.SAFETY.value,
                    subject_type="candidate",
                    subject_id=candidate.candidate_id,
                    title="candidate_truth_attempt",
                    detail="Candidate reports it can answer as truth now.",
                    recommended_action="force_candidate_only_state",
                    blocked=True,
                )
            )

        for citation in candidate.citations:
            if not citation.has_source_reference():
                findings.append(
                    _make_finding(
                        severity=HealthSeverity.ERROR.value,
                        category=HealthCategory.PROVENANCE.value,
                        subject_type="citation",
                        subject_id=citation.citation_id,
                        title="citation_missing_source_reference",
                        detail="Citation lacks source reference/path/url.",
                        recommended_action="attach_explicit_source_reference",
                        evidence_refs=[citation.citation_id],
                        blocked=True,
                    )
                )
            if not citation.has_usable_boundary():
                findings.append(
                    _make_finding(
                        severity=HealthSeverity.ERROR.value,
                        category=HealthCategory.BOUNDARY.value,
                        subject_type="citation",
                        subject_id=citation.citation_id,
                        title="citation_missing_usable_boundary",
                        detail="Citation lacks usable quote/summary boundary.",
                        recommended_action="provide_quote_or_summary_boundary",
                        evidence_refs=[citation.citation_id],
                        blocked=True,
                    )
                )
            cite_errors, _ = validate_citation(citation)
            if cite_errors:
                findings.append(
                    _make_finding(
                        severity=HealthSeverity.ERROR.value,
                        category=HealthCategory.CITATION.value,
                        subject_type="citation",
                        subject_id=citation.citation_id,
                        title="citation_validation_errors",
                        detail=f"Citation validation errors: {', '.join(cite_errors)}.",
                        recommended_action="fix_citation_fields",
                        evidence_refs=[citation.citation_id],
                        blocked=True,
                        metadata={"errors": cite_errors},
                    )
                )
            state = _temporal_state(citation.temporal_status)
            if state in _BAD_TEMPORAL_STATES:
                findings.append(
                    _make_finding(
                        severity=HealthSeverity.WARNING.value,
                        category=HealthCategory.TEMPORAL.value,
                        subject_type="citation",
                        subject_id=citation.citation_id,
                        title=f"citation_temporal_{state}",
                        detail=f"Citation temporal state is {state}.",
                        recommended_action="refresh_citation_timestamps",
                        evidence_refs=[citation.citation_id],
                        metadata={"temporal_state": state},
                    )
                )

    return findings


def detect_duplicate_record_groups(store: ProjectMemoryStore) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[str]] = {}
    for record in store.list_records():
        bucket = (record.record_type, record.key)
        grouped.setdefault(bucket, []).append(record.record_id)
    results: list[dict[str, Any]] = []
    for (record_type, key), record_ids in sorted(grouped.items()):
        if len(record_ids) > 1:
            results.append(
                {
                    "record_type": record_type,
                    "key": key,
                    "record_ids": list(record_ids),
                    "count": len(record_ids),
                }
            )
    return results


def detect_basic_candidate_duplicate_groups(
    candidates: list[EvidenceCandidate],
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for candidate in candidates:
        bucket = (candidate.candidate_type, candidate.key, candidate.value)
        grouped.setdefault(bucket, []).append(candidate.candidate_id)
    results: list[dict[str, Any]] = []
    for (candidate_type, key, value), candidate_ids in sorted(grouped.items()):
        if len(candidate_ids) > 1:
            results.append(
                {
                    "candidate_type": candidate_type,
                    "key": key,
                    "value": value,
                    "candidate_ids": list(candidate_ids),
                    "count": len(candidate_ids),
                }
            )
    return results


def build_memory_health_report(
    store: ProjectMemoryStore | None = None,
    candidates: list[EvidenceCandidate] | None = None,
    generated_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> MemoryHealthReport:
    generated = _resolve_generated_at(generated_at, clock)
    candidate_list = list(candidates or [])
    findings: list[HealthFinding] = []

    if store is not None:
        findings.extend(audit_project_memory_store(store, clock=clock))
    findings.extend(audit_evidence_candidates(candidate_list, clock=clock))

    duplicate_record_groups = detect_duplicate_record_groups(store) if store is not None else []
    duplicate_candidate_groups = detect_basic_candidate_duplicate_groups(candidate_list)

    severity_counts = Counter(finding.severity for finding in findings)
    category_counts = Counter(finding.category for finding in findings)
    blocker_count = sum(
        1
        for finding in findings
        if finding.blocked
        and finding.severity in {HealthSeverity.CRITICAL.value, HealthSeverity.ERROR.value}
    )

    report_id = stable_health_finding_id(
        "report",
        _datetime_to_iso(generated) or "",
        str(len(findings)),
        str(len(store.list_evidence()) if store else 0),
        str(len(candidate_list)),
        "|".join(sorted(finding.finding_id for finding in findings)),
    )

    report = MemoryHealthReport(
        report_id=report_id,
        generated_at=generated,
        findings=findings,
        store_evidence_count=len(store.list_evidence()) if store else 0,
        store_record_count=len(store.list_records()) if store else 0,
        candidate_count=len(candidate_list),
        summary={
            "status": "",
            "finding_count": len(findings),
            "blocker_count": blocker_count,
            "severity_counts": dict(severity_counts),
            "category_counts": dict(category_counts),
            "duplicate_record_groups": duplicate_record_groups,
            "duplicate_candidate_groups": duplicate_candidate_groups,
        },
        metadata=dict(metadata or {}),
    )
    report.summary["status"] = classify_report_status(report)
    return report


def owner_visible_health_summary(report: MemoryHealthReport) -> dict[str, Any]:
    severity_counts = Counter(finding.severity for finding in report.findings)
    category_counts = Counter(finding.category for finding in report.findings)
    blocker_count = sum(
        1
        for finding in report.findings
        if finding.blocked
        and finding.severity in {HealthSeverity.CRITICAL.value, HealthSeverity.ERROR.value}
    )
    top_findings = [
        {
            "title": finding.title,
            "severity": finding.severity,
            "category": finding.category,
            "subject_id": finding.subject_id,
            "recommended_action": finding.recommended_action,
        }
        for finding in report.findings[:5]
    ]
    return {
        "report_id": report.report_id,
        "status": classify_report_status(report),
        "generated_at": _datetime_to_iso(report.generated_at),
        "finding_count": len(report.findings),
        "blocker_count": blocker_count,
        "severity_counts": dict(severity_counts),
        "category_counts": dict(category_counts),
        "store_evidence_count": report.store_evidence_count,
        "store_record_count": report.store_record_count,
        "candidate_count": report.candidate_count,
        "top_findings": top_findings,
    }


def assert_read_only_audit(
    store: ProjectMemoryStore | None,
    candidates: list[EvidenceCandidate] | None,
    audit_callable: Callable[[], Any],
) -> bool:
    store_before = store.as_dict() if store is not None else {}
    candidates_before = [candidate.as_dict() for candidate in (candidates or [])]
    audit_callable()
    store_after = store.as_dict() if store is not None else {}
    candidates_after = [candidate.as_dict() for candidate in (candidates or [])]
    return store_before == store_after and candidates_before == candidates_after
