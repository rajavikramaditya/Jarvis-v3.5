# =========================================================
# FILE: core/services/v4/tool_internet_candidate_safety_gate.py
# JARVIS v4 - TOOL/INTERNET CANDIDATE SAFETY GATE (Stage 2F S2F-M9)
# =========================================================
#
# CONTRACT:
# - Evaluates already-supplied external/tool/internet/provider candidates only
# - No browsing, tool execution, provider calls, persistence, or auto-confirmation
# - External evidence remains candidate-only until explicit owner confirmation
# - Uses S2F-M1..M8 foundations; no network or import-time side effects
# =========================================================

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from core.services.v4.evidence_citation_runtime import (
    CandidateValidationState,
    CitationEnvelope,
    EvidenceCandidate,
    validate_citation,
    validate_evidence_candidate,
)
from core.services.v4.memory_conflict_dedupe_preview import (
    build_conflict_dedupe_preview_report,
    detect_candidate_record_conflicts,
)
from core.services.v4.memory_health_audit import (
    HealthSeverity,
    audit_evidence_candidates,
)
from core.services.v4.project_memory_store import ProjectMemoryStore
from core.services.v4.temporal_awareness import (
    SystemTemporalClock,
    TemporalClock,
    TemporalState,
    parse_temporal_value,
)

_BLOCKED_MARKERS = frozenset({"blocked", "denied", "forbidden"})

_LOCAL_EXPLICIT_SOURCE_TYPES = frozenset(
    {
        "owner_provided_document",
        "repo",
        "test",
        "project_status",
        "roadmap",
        "blueprint",
        "audit_doc",
        "local_repo_file",
    }
)


class ExternalSourceKind(str, Enum):
    TOOL_OUTPUT = "tool_output"
    INTERNET_SOURCE = "internet_source"
    PROVIDER_OUTPUT = "provider_output"
    LLM_SUMMARY = "llm_summary"
    API_RESPONSE = "api_response"
    WEBPAGE_SNAPSHOT = "webpage_snapshot"
    DOWNLOADED_DOCUMENT = "downloaded_document"
    USER_PROVIDED_EXTERNAL_SOURCE = "user_provided_external_source"
    LOCAL_EXPLICIT_SOURCE = "local_explicit_source"
    NON_EXTERNAL = "non_external"
    UNKNOWN = "unknown"


class SafetyGateState(str, Enum):
    ALLOWED_FOR_OWNER_REVIEW = "allowed_for_owner_review"
    ALLOWED_FOR_OWNER_CONFIRMATION = "allowed_for_owner_confirmation"
    NEEDS_REVIEW = "needs_review"
    BLOCKED = "blocked"
    CANDIDATE_ONLY = "candidate_only"


class SafetyRiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SafetyBlockReason(str, Enum):
    MISSING_CITATION = "missing_citation"
    MISSING_SOURCE_REFERENCE = "missing_source_reference"
    MISSING_TIMESTAMP = "missing_timestamp"
    STALE_OR_EXPIRED_SOURCE = "stale_or_expired_source"
    FUTURE_SOURCE_TIMESTAMP = "future_source_timestamp"
    PERMISSION_BLOCKED = "permission_blocked"
    SAFETY_BLOCKED = "safety_blocked"
    PROVIDER_CANNOT_OWN_TRUTH = "provider_cannot_own_truth"
    LLM_SUMMARY_CANNOT_OWN_TRUTH = "llm_summary_cannot_own_truth"
    CONFLICT_BLOCKER = "conflict_blocker"
    HEALTH_BLOCKER = "health_blocker"
    UNKNOWN_SOURCE_TYPE = "unknown_source_type"
    NO_OWNER_CONFIRMATION = "no_owner_confirmation"
    INVALID_CANDIDATE = "invalid_candidate"


@dataclass
class ExternalSourceSafetyFinding:
    finding_id: str
    state: str
    risk_level: str
    reason: str
    subject_id: str | None
    title: str
    detail: str
    recommended_action: str
    evidence_refs: list[str]
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CandidateSafetyGateResult:
    candidate_id: str
    state: str
    risk_level: str
    external_source_kinds: list[str]
    findings: list[ExternalSourceSafetyFinding]
    can_owner_review: bool
    can_owner_confirm: bool
    candidate_only: bool
    requires_revalidation: bool
    summary: str
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["findings"] = [finding.as_dict() for finding in self.findings]
        return payload

    def blocker_reasons(self) -> list[str]:
        blockers: list[str] = []
        for finding in self.findings:
            if finding.state in {
                SafetyGateState.BLOCKED.value,
                SafetyGateState.CANDIDATE_ONLY.value,
            }:
                blockers.append(finding.reason)
            elif finding.reason in {item.value for item in SafetyBlockReason}:
                if finding.state != SafetyGateState.ALLOWED_FOR_OWNER_CONFIRMATION.value:
                    blockers.append(finding.reason)
        if not self.can_owner_confirm:
            if SafetyBlockReason.NO_OWNER_CONFIRMATION.value not in blockers and any(
                kind
                for kind in self.external_source_kinds
                if is_external_source_kind(kind)
            ):
                if SafetyBlockReason.PROVIDER_CANNOT_OWN_TRUTH.value not in blockers:
                    if SafetyBlockReason.LLM_SUMMARY_CANNOT_OWN_TRUTH.value not in blockers:
                        pass
        return sorted(set(blockers))


@dataclass
class SafetyGateBatchReport:
    report_id: str
    generated_at: datetime | None
    results: list[CandidateSafetyGateResult] = field(default_factory=list)
    summary: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "generated_at": _datetime_to_iso(self.generated_at),
            "results": [result.as_dict() for result in self.results],
            "summary": dict(self.summary),
            "metadata": dict(self.metadata),
        }

    def blocked_candidate_ids(self) -> list[str]:
        return sorted(
            result.candidate_id
            for result in self.results
            if result.state == SafetyGateState.BLOCKED.value
        )

    def confirmable_candidate_ids(self) -> list[str]:
        return sorted(
            result.candidate_id for result in self.results if result.can_owner_confirm
        )

    def reviewable_candidate_ids(self) -> list[str]:
        return sorted(
            result.candidate_id for result in self.results if result.can_owner_review
        )


def stable_safety_id(*parts: str) -> str:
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


def _citation_temporal_state(citation: CitationEnvelope) -> str:
    if not citation.temporal_status:
        return TemporalState.UNKNOWN.value
    state = citation.temporal_status.get("state")
    if state:
        return str(state)
    nested = citation.temporal_status.get("temporal_status")
    if isinstance(nested, dict) and nested.get("state"):
        return str(nested.get("state"))
    return TemporalState.UNKNOWN.value


def _make_finding(
    *,
    title: str,
    detail: str,
    reason: str,
    state: str,
    risk_level: str,
    subject_id: str | None = None,
    recommended_action: str = "review",
    evidence_refs: list[str] | None = None,
    metadata: dict | None = None,
) -> ExternalSourceSafetyFinding:
    return ExternalSourceSafetyFinding(
        finding_id=stable_safety_id("finding", title, reason, subject_id or ""),
        state=state,
        risk_level=risk_level,
        reason=reason,
        subject_id=subject_id,
        title=title,
        detail=detail,
        recommended_action=recommended_action,
        evidence_refs=list(evidence_refs or []),
        metadata=dict(metadata or {}),
    )


def classify_external_source_kind(
    source_type: str,
    source_ref: str | None = None,
    source_path: str | None = None,
    source_url: str | None = None,
) -> str:
    del source_ref, source_path
    normalized = str(source_type or "").strip().lower()
    if normalized in {"provider_output"}:
        return ExternalSourceKind.PROVIDER_OUTPUT.value
    if normalized in {"inferred_summary", "llm_summary", "provider_summary"}:
        return ExternalSourceKind.LLM_SUMMARY.value
    if normalized in {"tool_output", "local_tool_result"}:
        return ExternalSourceKind.TOOL_OUTPUT.value
    if normalized in {"internet_source", "search_result"}:
        return ExternalSourceKind.INTERNET_SOURCE.value
    if normalized in {"webpage_snapshot", "webpage"}:
        return ExternalSourceKind.WEBPAGE_SNAPSHOT.value
    if normalized in {"api_response"}:
        return ExternalSourceKind.API_RESPONSE.value
    if normalized in {"downloaded_document"}:
        return ExternalSourceKind.DOWNLOADED_DOCUMENT.value
    if normalized in _LOCAL_EXPLICIT_SOURCE_TYPES:
        return ExternalSourceKind.LOCAL_EXPLICIT_SOURCE.value
    if source_url and re.match(r"^https?://", str(source_url).strip(), re.IGNORECASE):
        if normalized == "unknown":
            return ExternalSourceKind.USER_PROVIDED_EXTERNAL_SOURCE.value
        return ExternalSourceKind.INTERNET_SOURCE.value
    if normalized == "unknown":
        return ExternalSourceKind.UNKNOWN.value
    return ExternalSourceKind.NON_EXTERNAL.value


def is_external_source_kind(kind: str) -> bool:
    return kind in {
        ExternalSourceKind.TOOL_OUTPUT.value,
        ExternalSourceKind.INTERNET_SOURCE.value,
        ExternalSourceKind.PROVIDER_OUTPUT.value,
        ExternalSourceKind.LLM_SUMMARY.value,
        ExternalSourceKind.API_RESPONSE.value,
        ExternalSourceKind.WEBPAGE_SNAPSHOT.value,
        ExternalSourceKind.DOWNLOADED_DOCUMENT.value,
        ExternalSourceKind.USER_PROVIDED_EXTERNAL_SOURCE.value,
        ExternalSourceKind.UNKNOWN.value,
    }


def is_provider_like_source_kind(kind: str) -> bool:
    return kind in {
        ExternalSourceKind.PROVIDER_OUTPUT.value,
        ExternalSourceKind.LLM_SUMMARY.value,
    }


def _marker_blocked(value: str | None) -> bool:
    return str(value or "").strip().lower() in _BLOCKED_MARKERS


def evaluate_citation_safety(
    citation: CitationEnvelope,
    require_timestamp: bool = True,
    clock: TemporalClock | None = None,
) -> list[ExternalSourceSafetyFinding]:
    del clock  # clock reserved for future temporal evaluation hooks
    findings: list[ExternalSourceSafetyFinding] = []
    kind = classify_external_source_kind(
        citation.source_type,
        citation.source_ref,
        citation.source_path,
        citation.source_url,
    )
    external = is_external_source_kind(kind)
    cite_errors, _ = validate_citation(citation)

    if "missing_source_reference" in cite_errors:
        findings.append(
            _make_finding(
                title="citation_missing_source_reference",
                detail="Citation lacks source ref/path/url.",
                reason=SafetyBlockReason.MISSING_SOURCE_REFERENCE.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.HIGH.value,
                subject_id=citation.citation_id,
                recommended_action="attach_source_reference",
            )
        )

    if citation.source_type == "unknown" or kind == ExternalSourceKind.UNKNOWN.value:
        findings.append(
            _make_finding(
                title="unknown_source_type",
                detail="Citation source type is unknown.",
                reason=SafetyBlockReason.UNKNOWN_SOURCE_TYPE.value,
                state=SafetyGateState.NEEDS_REVIEW.value,
                risk_level=SafetyRiskLevel.MEDIUM.value,
                subject_id=citation.citation_id,
            )
        )

    if not citation.has_usable_boundary():
        findings.append(
            _make_finding(
                title="missing_usable_boundary",
                detail="Citation lacks usable quote/summary boundary.",
                reason=SafetyBlockReason.MISSING_CITATION.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.HIGH.value,
                subject_id=citation.citation_id,
            )
        )

    if require_timestamp and external:
        if not any([citation.captured_at, citation.observed_at, citation.source_timestamp]):
            findings.append(
                _make_finding(
                    title="missing_timestamp",
                    detail="External citation missing captured/observed/source timestamp.",
                    reason=SafetyBlockReason.MISSING_TIMESTAMP.value,
                    state=SafetyGateState.BLOCKED.value,
                    risk_level=SafetyRiskLevel.HIGH.value,
                    subject_id=citation.citation_id,
                )
            )

    temporal_state = _citation_temporal_state(citation)
    if temporal_state == TemporalState.EXPIRED.value or temporal_state == TemporalState.STALE.value:
        findings.append(
            _make_finding(
                title="stale_or_expired_source",
                detail=f"Citation temporal state is {temporal_state}.",
                reason=SafetyBlockReason.STALE_OR_EXPIRED_SOURCE.value,
                state=SafetyGateState.NEEDS_REVIEW.value,
                risk_level=SafetyRiskLevel.MEDIUM.value,
                subject_id=citation.citation_id,
            )
        )
    if temporal_state == TemporalState.FUTURE.value:
        findings.append(
            _make_finding(
                title="future_source_timestamp",
                detail="Citation temporal state is future.",
                reason=SafetyBlockReason.FUTURE_SOURCE_TIMESTAMP.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.HIGH.value,
                subject_id=citation.citation_id,
            )
        )
    if temporal_state == TemporalState.UNKNOWN.value and external:
        findings.append(
            _make_finding(
                title="unknown_temporal_state",
                detail="External citation temporal state is unknown.",
                reason=SafetyBlockReason.STALE_OR_EXPIRED_SOURCE.value,
                state=SafetyGateState.NEEDS_REVIEW.value,
                risk_level=SafetyRiskLevel.MEDIUM.value,
                subject_id=citation.citation_id,
            )
        )

    permission = citation.metadata.get("permission_marker")
    safety = citation.metadata.get("safety_marker")
    if _marker_blocked(permission):
        findings.append(
            _make_finding(
                title="permission_blocked",
                detail="Citation permission marker blocks use.",
                reason=SafetyBlockReason.PERMISSION_BLOCKED.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.CRITICAL.value,
                subject_id=citation.citation_id,
            )
        )
    if _marker_blocked(safety):
        findings.append(
            _make_finding(
                title="safety_blocked",
                detail="Citation safety marker blocks use.",
                reason=SafetyBlockReason.SAFETY_BLOCKED.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.CRITICAL.value,
                subject_id=citation.citation_id,
            )
        )

    if is_provider_like_source_kind(kind):
        findings.append(
            _make_finding(
                title="provider_candidate_only",
                detail="Provider/LLM citation remains candidate-only.",
                reason=(
                    SafetyBlockReason.LLM_SUMMARY_CANNOT_OWN_TRUTH.value
                    if kind == ExternalSourceKind.LLM_SUMMARY.value
                    else SafetyBlockReason.PROVIDER_CANNOT_OWN_TRUTH.value
                ),
                state=SafetyGateState.CANDIDATE_ONLY.value,
                risk_level=SafetyRiskLevel.CRITICAL.value,
                subject_id=citation.citation_id,
                recommended_action="do_not_confirm_as_truth",
            )
        )
    elif external:
        findings.append(
            _make_finding(
                title="external_candidate_only",
                detail="External citation requires owner confirmation before truth.",
                reason=SafetyBlockReason.NO_OWNER_CONFIRMATION.value,
                state=SafetyGateState.CANDIDATE_ONLY.value,
                risk_level=SafetyRiskLevel.MEDIUM.value,
                subject_id=citation.citation_id,
                recommended_action="owner_review_required",
            )
        )

    return findings


def _collect_external_kinds(candidate: EvidenceCandidate) -> list[str]:
    kinds: list[str] = []
    for citation in candidate.citations:
        kind = classify_external_source_kind(
            citation.source_type,
            citation.source_ref,
            citation.source_path,
            citation.source_url,
        )
        if kind not in kinds:
            kinds.append(kind)
    if not kinds:
        kinds.append(ExternalSourceKind.NON_EXTERNAL.value)
    return kinds


def _has_health_blockers(candidate: EvidenceCandidate) -> list[ExternalSourceSafetyFinding]:
    findings: list[ExternalSourceSafetyFinding] = []
    for health in audit_evidence_candidates([candidate]):
        if health.blocked and health.severity in {
            HealthSeverity.ERROR.value,
            HealthSeverity.CRITICAL.value,
        }:
            findings.append(
                _make_finding(
                    title=health.title,
                    detail=health.detail,
                    reason=SafetyBlockReason.HEALTH_BLOCKER.value,
                    state=SafetyGateState.BLOCKED.value,
                    risk_level=SafetyRiskLevel.HIGH.value,
                    subject_id=candidate.candidate_id,
                    recommended_action=health.recommended_action,
                    metadata={"finding_id": health.finding_id},
                )
            )
    return findings


def _has_conflict_blockers(
    candidate: EvidenceCandidate,
    store: ProjectMemoryStore | None,
) -> list[ExternalSourceSafetyFinding]:
    findings: list[ExternalSourceSafetyFinding] = []
    if store is None:
        report = build_conflict_dedupe_preview_report(store=None, candidates=[candidate])
        conflicts = report.conflicts
    else:
        conflicts = detect_candidate_record_conflicts(store, [candidate])
    for conflict in conflicts:
        if conflict.blocked and candidate.candidate_id in conflict.candidate_ids:
            findings.append(
                _make_finding(
                    title="conflict_blocker",
                    detail=conflict.summary,
                    reason=SafetyBlockReason.CONFLICT_BLOCKER.value,
                    state=SafetyGateState.BLOCKED.value,
                    risk_level=SafetyRiskLevel.HIGH.value,
                    subject_id=candidate.candidate_id,
                    recommended_action="resolve_conflict_before_confirm",
                    metadata={"conflict_id": conflict.conflict_id},
                )
            )
    return findings


def _risk_from_findings(findings: list[ExternalSourceSafetyFinding]) -> str:
    order = [
        SafetyRiskLevel.CRITICAL.value,
        SafetyRiskLevel.HIGH.value,
        SafetyRiskLevel.MEDIUM.value,
        SafetyRiskLevel.LOW.value,
    ]
    present = {finding.risk_level for finding in findings}
    for level in order:
        if level in present:
            return level
    return SafetyRiskLevel.LOW.value


def evaluate_candidate_safety(
    candidate: EvidenceCandidate,
    store: ProjectMemoryStore | None = None,
    clock: TemporalClock | None = None,
    owner_confirmation_present: bool = False,
) -> CandidateSafetyGateResult:
    findings: list[ExternalSourceSafetyFinding] = []
    validation = validate_evidence_candidate(candidate)
    external_kinds = _collect_external_kinds(candidate)
    has_external = any(is_external_source_kind(kind) for kind in external_kinds)
    has_provider_like = any(is_provider_like_source_kind(kind) for kind in external_kinds)

    if not candidate.has_citation():
        findings.append(
            _make_finding(
                title="candidate_missing_citation",
                detail="Candidate has no citations.",
                reason=SafetyBlockReason.MISSING_CITATION.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.CRITICAL.value,
                subject_id=candidate.candidate_id,
            )
        )

    if validation.state == CandidateValidationState.INVALID.value:
        findings.append(
            _make_finding(
                title="invalid_candidate",
                detail="Candidate failed validation.",
                reason=SafetyBlockReason.INVALID_CANDIDATE.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.HIGH.value,
                subject_id=candidate.candidate_id,
                metadata={"errors": validation.errors},
            )
        )
    elif validation.state == CandidateValidationState.BLOCKED.value:
        findings.append(
            _make_finding(
                title="blocked_candidate",
                detail="Candidate validation state is blocked.",
                reason=SafetyBlockReason.SAFETY_BLOCKED.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.CRITICAL.value,
                subject_id=candidate.candidate_id,
                metadata={"errors": validation.errors},
            )
        )

    if _marker_blocked(candidate.permission_marker):
        findings.append(
            _make_finding(
                title="permission_blocked",
                detail="Candidate permission marker blocks use.",
                reason=SafetyBlockReason.PERMISSION_BLOCKED.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.CRITICAL.value,
                subject_id=candidate.candidate_id,
            )
        )
    if _marker_blocked(candidate.safety_marker):
        findings.append(
            _make_finding(
                title="safety_blocked",
                detail="Candidate safety marker blocks use.",
                reason=SafetyBlockReason.SAFETY_BLOCKED.value,
                state=SafetyGateState.BLOCKED.value,
                risk_level=SafetyRiskLevel.CRITICAL.value,
                subject_id=candidate.candidate_id,
            )
        )

    for citation in candidate.citations:
        findings.extend(evaluate_citation_safety(citation, require_timestamp=True, clock=clock))

    findings.extend(_has_health_blockers(candidate))
    findings.extend(_has_conflict_blockers(candidate, store))

    blocked_reasons = {
        SafetyBlockReason.MISSING_CITATION.value,
        SafetyBlockReason.INVALID_CANDIDATE.value,
        SafetyBlockReason.PERMISSION_BLOCKED.value,
        SafetyBlockReason.SAFETY_BLOCKED.value,
        SafetyBlockReason.CONFLICT_BLOCKER.value,
        SafetyBlockReason.HEALTH_BLOCKER.value,
        SafetyBlockReason.FUTURE_SOURCE_TIMESTAMP.value,
        SafetyBlockReason.MISSING_TIMESTAMP.value,
        SafetyBlockReason.MISSING_SOURCE_REFERENCE.value,
    }
    review_reasons = {
        SafetyBlockReason.STALE_OR_EXPIRED_SOURCE.value,
        SafetyBlockReason.UNKNOWN_SOURCE_TYPE.value,
        SafetyBlockReason.MISSING_TIMESTAMP.value,
        SafetyBlockReason.MISSING_SOURCE_REFERENCE.value,
    }

    has_hard_block = any(finding.reason in blocked_reasons for finding in findings)
    has_review_item = any(finding.reason in review_reasons for finding in findings)

    can_owner_review = not has_hard_block or has_review_item
    can_owner_confirm = False
    candidate_only = has_external or validation.candidate_only

    if has_provider_like:
        can_owner_confirm = False
        candidate_only = True
    elif has_external:
        if owner_confirmation_present and not has_hard_block:
            if not has_review_item or all(
                finding.reason
                not in {
                    SafetyBlockReason.MISSING_TIMESTAMP.value,
                    SafetyBlockReason.MISSING_SOURCE_REFERENCE.value,
                    SafetyBlockReason.STALE_OR_EXPIRED_SOURCE.value,
                }
                for finding in findings
                if finding.state == SafetyGateState.BLOCKED.value
            ):
                can_owner_confirm = validation.state in {
                    CandidateValidationState.VALID.value,
                    CandidateValidationState.NEEDS_REVIEW.value,
                }
        if not owner_confirmation_present:
            findings.append(
                _make_finding(
                    title="owner_confirmation_required",
                    detail="External candidate requires explicit owner confirmation.",
                    reason=SafetyBlockReason.NO_OWNER_CONFIRMATION.value,
                    state=SafetyGateState.ALLOWED_FOR_OWNER_REVIEW.value,
                    risk_level=SafetyRiskLevel.MEDIUM.value,
                    subject_id=candidate.candidate_id,
                    recommended_action="apply_explicit_owner_decision",
                )
            )
    else:
        can_owner_confirm = (
            not has_hard_block
            and validation.state in {
                CandidateValidationState.VALID.value,
                CandidateValidationState.NEEDS_REVIEW.value,
            }
        )
        candidate_only = validation.candidate_only

    if has_hard_block:
        state = SafetyGateState.BLOCKED.value
    elif has_provider_like:
        state = SafetyGateState.CANDIDATE_ONLY.value
    elif can_owner_confirm:
        state = SafetyGateState.ALLOWED_FOR_OWNER_CONFIRMATION.value
    elif has_external and can_owner_review:
        state = SafetyGateState.ALLOWED_FOR_OWNER_REVIEW.value
    elif has_review_item:
        state = SafetyGateState.NEEDS_REVIEW.value
    elif can_owner_review:
        state = SafetyGateState.ALLOWED_FOR_OWNER_REVIEW.value
    else:
        state = SafetyGateState.BLOCKED.value

    risk_level = _risk_from_findings(findings)
    summary = (
        f"candidate={candidate.candidate_id};state={state};"
        f"external={has_external};confirmable={can_owner_confirm}"
    )

    return CandidateSafetyGateResult(
        candidate_id=candidate.candidate_id,
        state=state,
        risk_level=risk_level,
        external_source_kinds=external_kinds,
        findings=findings,
        can_owner_review=can_owner_review and not has_hard_block,
        can_owner_confirm=can_owner_confirm and not has_provider_like and not has_hard_block,
        candidate_only=candidate_only,
        requires_revalidation=has_review_item or has_external,
        summary=summary,
        metadata={
            "validation_state": validation.state,
            "owner_confirmation_present": owner_confirmation_present,
        },
    )


def evaluate_candidate_batch_safety(
    candidates: list[EvidenceCandidate],
    store: ProjectMemoryStore | None = None,
    generated_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
    owner_confirmation_present: bool = False,
) -> SafetyGateBatchReport:
    generated = _resolve_generated_at(generated_at, clock)
    results = [
        evaluate_candidate_safety(
            candidate,
            store=store,
            clock=clock,
            owner_confirmation_present=owner_confirmation_present,
        )
        for candidate in sorted(candidates, key=lambda item: item.candidate_id)
    ]
    report_id = stable_safety_id(
        "batch",
        _datetime_to_iso(generated) or "",
        str(len(results)),
        "|".join(result.candidate_id for result in results),
    )
    summary = {
        "candidate_count": len(results),
        "blocked_count": sum(1 for result in results if result.state == SafetyGateState.BLOCKED.value),
        "needs_review_count": sum(
            1 for result in results if result.state == SafetyGateState.NEEDS_REVIEW.value
        ),
        "confirmable_count": sum(1 for result in results if result.can_owner_confirm),
        "reviewable_count": sum(1 for result in results if result.can_owner_review),
        "candidate_only_count": sum(1 for result in results if result.candidate_only),
    }
    return SafetyGateBatchReport(
        report_id=report_id,
        generated_at=generated,
        results=results,
        summary=summary,
        metadata={"owner_confirmation_present": owner_confirmation_present},
    )


def owner_visible_safety_summary(
    report_or_result: SafetyGateBatchReport | CandidateSafetyGateResult,
) -> dict[str, Any]:
    if isinstance(report_or_result, CandidateSafetyGateResult):
        results = [report_or_result]
        candidate_id = report_or_result.candidate_id
    else:
        results = report_or_result.results
        candidate_id = None

    risk_counts: dict[str, int] = {}
    top_findings: list[dict[str, Any]] = []
    for result in results:
        risk_counts[result.risk_level] = risk_counts.get(result.risk_level, 0) + 1
        for finding in result.findings[:5]:
            top_findings.append(
                {
                    "finding_id": finding.finding_id,
                    "title": finding.title,
                    "reason": finding.reason,
                    "risk_level": finding.risk_level,
                    "state": finding.state,
                }
            )

    blocked_count = sum(1 for result in results if result.state == SafetyGateState.BLOCKED.value)
    needs_review_count = sum(
        1 for result in results if result.state == SafetyGateState.NEEDS_REVIEW.value
    )
    confirmable_count = sum(1 for result in results if result.can_owner_confirm)
    reviewable_count = sum(1 for result in results if result.can_owner_review)
    candidate_only_count = sum(1 for result in results if result.candidate_only)

    if blocked_count:
        recommended_next_action = "resolve_safety_blockers"
    elif confirmable_count:
        recommended_next_action = "apply_explicit_owner_confirmation"
    elif reviewable_count:
        recommended_next_action = "owner_review_required"
    else:
        recommended_next_action = "no_action"

    payload = {
        "blocked_count": blocked_count,
        "needs_review_count": needs_review_count,
        "confirmable_count": confirmable_count,
        "reviewable_count": reviewable_count,
        "candidate_only_count": candidate_only_count,
        "risk_counts": risk_counts,
        "top_findings": top_findings[:5],
        "recommended_next_action": recommended_next_action,
    }
    if candidate_id is not None:
        payload["candidate_id"] = candidate_id
        payload["candidate_count"] = 1
    else:
        payload["candidate_count"] = len(results)
    return payload


def assert_safety_gate_read_only(
    store: ProjectMemoryStore,
    candidates: list[EvidenceCandidate] | None,
    callable_fn: Callable[[], Any],
) -> bool:
    store_before = store.as_dict()
    candidates_before = [candidate.as_dict() for candidate in (candidates or [])]
    callable_fn()
    candidates_after = [candidate.as_dict() for candidate in (candidates or [])]
    return store_before == store.as_dict() and candidates_before == candidates_after


def assert_no_file_persistence_created(
    callable_fn: Callable[[], Any],
    watch_dir: Path | str | None = None,
) -> bool:
    base = Path(watch_dir) if watch_dir is not None else Path(".")
    before = {path.resolve() for path in base.rglob("*") if path.is_file()}
    callable_fn()
    after = {path.resolve() for path in base.rglob("*") if path.is_file()}
    return before == after


def external_candidate_confirmation_allowed(
    candidate: EvidenceCandidate,
    store: ProjectMemoryStore | None = None,
    clock: TemporalClock | None = None,
    owner_confirmation_present: bool = False,
) -> tuple[bool, list[str]]:
    result = evaluate_candidate_safety(
        candidate,
        store=store,
        clock=clock,
        owner_confirmation_present=owner_confirmation_present,
    )
    if result.can_owner_confirm:
        return True, []
    blockers = result.blocker_reasons()
    if not blockers:
        blockers = [
            finding.reason
            for finding in result.findings
            if finding.state
            in {
                SafetyGateState.BLOCKED.value,
                SafetyGateState.CANDIDATE_ONLY.value,
                SafetyGateState.NEEDS_REVIEW.value,
            }
        ]
    if not result.can_owner_confirm and owner_confirmation_present is False:
        if SafetyBlockReason.NO_OWNER_CONFIRMATION.value not in blockers:
            external_kinds = _collect_external_kinds(candidate)
            if any(is_external_source_kind(kind) for kind in external_kinds):
                blockers.append(SafetyBlockReason.NO_OWNER_CONFIRMATION.value)
    if any(is_provider_like_source_kind(kind) for kind in result.external_source_kinds):
        for reason in (
            SafetyBlockReason.PROVIDER_CANNOT_OWN_TRUTH.value,
            SafetyBlockReason.LLM_SUMMARY_CANNOT_OWN_TRUTH.value,
        ):
            if reason not in blockers:
                blockers.append(reason)
    return False, sorted(set(blockers))
