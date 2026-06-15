# =========================================================
# FILE: core/services/v4/evidence_citation_runtime.py
# JARVIS v4 - EVIDENCE CITATION CANDIDATE RUNTIME (Stage 2F S2F-M3)
# =========================================================
#
# CONTRACT:
# - In-memory citation-backed evidence candidates; never auto-promote to truth
# - Citation mandatory for durable candidate validation
# - Uses S2F-M1 temporal + S2F-M2 project memory store bridge
# - No persistence, network, provider calls, or import-time side effects
# =========================================================

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from core.contracts.v4.project_memory import PROJECT_MEMORY_RECORD_TYPES
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryEvidence,
    ProjectMemoryLifecycle,
    ProjectMemoryLoadResult,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
    checksum_text,
    stable_project_memory_id,
)
from core.services.v4.temporal_awareness import (
    SystemTemporalClock,
    TemporalClock,
    build_memory_temporal_status,
    build_source_temporal_status,
    parse_temporal_value,
)

_RAW_BOUND_MAX = 240

_EXTERNAL_SOURCE_TYPES = frozenset(
    {
        "tool_output",
        "provider_output",
        "internet_source",
        "api_response",
        "webpage_snapshot",
        "inferred_summary",
    }
)

_BLOCKED_MARKERS = frozenset({"blocked", "denied", "forbidden"})


class CitationSourceType(str, Enum):
    PROJECT_STATUS = "project_status"
    REPO = "repo"
    TEST = "test"
    ROADMAP = "roadmap"
    BLUEPRINT = "blueprint"
    AUDIT_DOC = "audit_doc"
    OWNER_PROVIDED_DOCUMENT = "owner_provided_document"
    TOOL_OUTPUT = "tool_output"
    PROVIDER_OUTPUT = "provider_output"
    INTERNET_SOURCE = "internet_source"
    API_RESPONSE = "api_response"
    WEBPAGE_SNAPSHOT = "webpage_snapshot"
    INFERRED_SUMMARY = "inferred_summary"
    UNKNOWN = "unknown"


class CitationBoundaryKind(str, Enum):
    QUOTE = "quote"
    SUMMARY = "summary"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class CandidateValidationState(str, Enum):
    VALID = "valid"
    NEEDS_REVIEW = "needs_review"
    INVALID = "invalid"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class CitationEnvelope:
    citation_id: str
    source_type: str
    source_ref: str | None
    source_path: str | None
    source_url: str | None
    boundary_kind: str
    quote_text: str | None
    summary_text: str | None
    line_start: int | None
    line_end: int | None
    captured_at: datetime | None
    observed_at: datetime | None
    source_timestamp: datetime | None
    checksum: str
    temporal_status: dict
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["captured_at"] = _datetime_to_iso(self.captured_at)
        payload["observed_at"] = _datetime_to_iso(self.observed_at)
        payload["source_timestamp"] = _datetime_to_iso(self.source_timestamp)
        return payload

    def has_usable_boundary(self) -> bool:
        if self.boundary_kind == CitationBoundaryKind.UNKNOWN.value:
            return False
        if self.boundary_kind == CitationBoundaryKind.QUOTE.value:
            return bool(normalize_citation_text(self.quote_text))
        if self.boundary_kind == CitationBoundaryKind.SUMMARY.value:
            return bool(normalize_citation_text(self.summary_text))
        if self.boundary_kind == CitationBoundaryKind.MIXED.value:
            return bool(normalize_citation_text(self.quote_text)) or bool(
                normalize_citation_text(self.summary_text)
            )
        return False

    def has_source_reference(self) -> bool:
        return bool(
            (self.source_ref and self.source_ref.strip())
            or (self.source_path and self.source_path.strip())
            or (self.source_url and self.source_url.strip())
        )


@dataclass(frozen=True)
class EvidenceCandidate:
    candidate_id: str
    candidate_type: str
    key: str
    value: str
    citations: list[CitationEnvelope]
    authority: str
    confidence: float
    scope: str
    lifecycle: str
    permission_marker: str
    safety_marker: str
    created_at: datetime | None
    updated_at: datetime | None
    temporal_status: dict
    warnings: list[str]
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["created_at"] = _datetime_to_iso(self.created_at)
        payload["updated_at"] = _datetime_to_iso(self.updated_at)
        payload["citations"] = [citation.as_dict() for citation in self.citations]
        return payload

    def has_citation(self) -> bool:
        return bool(self.citations)

    def can_be_truth_now(self) -> bool:
        return False


@dataclass(frozen=True)
class CandidateValidationResult:
    state: str
    candidate_id: str | None
    errors: list[str]
    warnings: list[str]
    citation_count: int
    usable_citation_count: int
    external_source_present: bool
    candidate_only: bool

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def stable_citation_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def stable_candidate_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def normalize_citation_text(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(text.replace("\r\n", "\n").strip().split())


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    from core.services.v4.temporal_awareness import _datetime_to_iso as temporal_iso

    return temporal_iso(value)


def _resolve_timestamp(
    value: datetime | str | None,
    clock: TemporalClock | None,
) -> datetime | None:
    parsed = parse_temporal_value(value)
    if parsed is not None:
        return parsed
    if clock is not None:
        return clock.now()
    return None


def _bounded_text(text: str | None) -> str | None:
    if not text:
        return None
    normalized = normalize_citation_text(text)
    if len(normalized) <= _RAW_BOUND_MAX:
        return normalized
    return normalized[: _RAW_BOUND_MAX - 3] + "..."


def _citation_checksum(
    *,
    source_type: str,
    source_ref: str | None,
    source_path: str | None,
    source_url: str | None,
    quote_text: str | None,
    summary_text: str | None,
) -> str:
    payload = "|".join(
        [
            source_type,
            normalize_citation_text(source_ref),
            normalize_citation_text(source_path),
            normalize_citation_text(source_url),
            normalize_citation_text(quote_text),
            normalize_citation_text(summary_text),
        ]
    )
    return checksum_text(payload)


def create_citation(
    *,
    source_type: str,
    source_ref: str | None = None,
    source_path: str | None = None,
    source_url: str | None = None,
    boundary_kind: str,
    quote_text: str | None = None,
    summary_text: str | None = None,
    line_start: int | None = None,
    line_end: int | None = None,
    captured_at: datetime | str | None = None,
    observed_at: datetime | str | None = None,
    source_timestamp: datetime | str | None = None,
    metadata: dict | None = None,
    clock: TemporalClock | None = None,
) -> CitationEnvelope:
    captured = _resolve_timestamp(captured_at, clock)
    observed = parse_temporal_value(observed_at) or captured
    source_ts = parse_temporal_value(source_timestamp) or captured
    bounded_quote = _bounded_text(quote_text)
    bounded_summary = _bounded_text(summary_text)
    digest = _citation_checksum(
        source_type=source_type,
        source_ref=source_ref,
        source_path=source_path,
        source_url=source_url,
        quote_text=bounded_quote,
        summary_text=bounded_summary,
    )
    citation_id = stable_citation_id(
        source_type,
        source_ref or "",
        source_path or "",
        source_url or "",
        boundary_kind,
        bounded_quote or "",
        bounded_summary or "",
        digest,
    )
    temporal = build_source_temporal_status(
        source_id=citation_id,
        source_timestamp=source_ts,
        observed_at=observed,
        captured_at=captured,
        clock=clock,
    )
    return CitationEnvelope(
        citation_id=citation_id,
        source_type=source_type,
        source_ref=source_ref,
        source_path=source_path,
        source_url=source_url,
        boundary_kind=boundary_kind,
        quote_text=bounded_quote,
        summary_text=bounded_summary,
        line_start=line_start,
        line_end=line_end,
        captured_at=captured,
        observed_at=observed,
        source_timestamp=source_ts,
        checksum=digest,
        temporal_status=temporal["temporal_status"],
        metadata=dict(metadata or {}),
    )


def _authority_from_source(source_type: str, fallback: str) -> str:
    mapping = {
        CitationSourceType.PROJECT_STATUS.value: ProjectMemoryAuthority.PROJECT_STATUS.value,
        CitationSourceType.REPO.value: ProjectMemoryAuthority.REPO.value,
        CitationSourceType.TEST.value: ProjectMemoryAuthority.TEST.value,
        CitationSourceType.ROADMAP.value: ProjectMemoryAuthority.ROADMAP.value,
        CitationSourceType.BLUEPRINT.value: ProjectMemoryAuthority.BLUEPRINT.value,
        CitationSourceType.AUDIT_DOC.value: ProjectMemoryAuthority.AUDIT_DOC.value,
        CitationSourceType.OWNER_PROVIDED_DOCUMENT.value: ProjectMemoryAuthority.OWNER.value,
        CitationSourceType.TOOL_OUTPUT.value: ProjectMemoryAuthority.TOOL_OUTPUT.value,
        CitationSourceType.PROVIDER_OUTPUT.value: ProjectMemoryAuthority.PROVIDER_OUTPUT.value,
        CitationSourceType.INTERNET_SOURCE.value: ProjectMemoryAuthority.INTERNET.value,
        CitationSourceType.API_RESPONSE.value: ProjectMemoryAuthority.TOOL_OUTPUT.value,
        CitationSourceType.WEBPAGE_SNAPSHOT.value: ProjectMemoryAuthority.INTERNET.value,
        CitationSourceType.INFERRED_SUMMARY.value: ProjectMemoryAuthority.INFERRED.value,
        CitationSourceType.UNKNOWN.value: ProjectMemoryAuthority.UNKNOWN.value,
    }
    return mapping.get(source_type, fallback)


def create_evidence_candidate(
    *,
    candidate_type: str,
    key: str,
    value: str,
    citations: list[CitationEnvelope],
    authority: str,
    confidence: float = 0.5,
    scope: str = "project",
    lifecycle: str = ProjectMemoryLifecycle.CANDIDATE.value,
    permission_marker: str = "owner_only",
    safety_marker: str = "candidate_only",
    created_at: datetime | str | None = None,
    updated_at: datetime | str | None = None,
    metadata: dict | None = None,
    clock: TemporalClock | None = None,
) -> EvidenceCandidate:
    created = _resolve_timestamp(created_at, clock)
    updated = _resolve_timestamp(updated_at, clock) or created
    citation_ids = [citation.citation_id for citation in citations]
    candidate_id = stable_candidate_id(candidate_type, key, value, *citation_ids)
    temporal = build_memory_temporal_status(
        memory_id=candidate_id,
        created_at=created,
        updated_at=updated,
        clock=clock,
    )
    warnings: list[str] = ["candidate_only_not_truth"]
    for citation in citations:
        if citation.source_type in _EXTERNAL_SOURCE_TYPES:
            warnings.append(f"external_source_candidate_only:{citation.source_type}")
    return EvidenceCandidate(
        candidate_id=candidate_id,
        candidate_type=candidate_type,
        key=key,
        value=value,
        citations=list(citations),
        authority=authority,
        confidence=confidence,
        scope=scope,
        lifecycle=lifecycle,
        permission_marker=permission_marker,
        safety_marker=safety_marker,
        created_at=created,
        updated_at=updated,
        temporal_status=temporal["temporal_status"],
        warnings=warnings,
        metadata=dict(metadata or {}),
    )


def validate_citation(citation: CitationEnvelope) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if citation.source_type == CitationSourceType.UNKNOWN.value:
        errors.append("unknown_source_type")
    if not citation.has_source_reference():
        errors.append("missing_source_reference")
    if citation.boundary_kind == CitationBoundaryKind.UNKNOWN.value:
        errors.append("unknown_boundary_kind")
    if not normalize_citation_text(citation.quote_text) and not normalize_citation_text(
        citation.summary_text
    ):
        errors.append("missing_quote_and_summary")
    if not citation.has_usable_boundary():
        errors.append("missing_usable_boundary")
    if (
        citation.line_start is not None
        and citation.line_end is not None
        and citation.line_start > citation.line_end
    ):
        errors.append("invalid_line_range")
    if citation.captured_at is None:
        warnings.append("missing_captured_at")
    if citation.observed_at is None:
        warnings.append("missing_observed_at")
    if citation.source_timestamp is None:
        warnings.append("missing_source_timestamp")

    return errors, warnings


def validate_evidence_candidate(candidate: EvidenceCandidate) -> CandidateValidationResult:
    errors: list[str] = []
    warnings: list[str] = list(candidate.warnings)
    citation_count = len(candidate.citations)
    usable_citation_count = 0
    external_source_present = False

    if permission_marker_blocked(candidate.permission_marker, candidate.safety_marker):
        return CandidateValidationResult(
            state=CandidateValidationState.BLOCKED.value,
            candidate_id=candidate.candidate_id,
            errors=["blocked_permission_or_safety_marker"],
            warnings=warnings,
            citation_count=citation_count,
            usable_citation_count=0,
            external_source_present=any(
                citation.source_type in _EXTERNAL_SOURCE_TYPES for citation in candidate.citations
            ),
            candidate_only=True,
        )

    if not normalize_citation_text(candidate.key):
        errors.append("empty_key")
    if not normalize_citation_text(candidate.value):
        errors.append("empty_value")
    if candidate.confidence < 0.0 or candidate.confidence > 1.0:
        errors.append("invalid_confidence")

    if citation_count == 0:
        errors.append("missing_citation")
    else:
        for citation in candidate.citations:
            if citation.source_type in _EXTERNAL_SOURCE_TYPES:
                external_source_present = True
            cite_errors, cite_warnings = validate_citation(citation)
            errors.extend(cite_errors)
            warnings.extend(cite_warnings)
            if citation.has_usable_boundary() and citation.has_source_reference():
                usable_citation_count += 1

    if citation_count == 0 or usable_citation_count == 0:
        if "missing_citation" not in errors:
            errors.append("no_usable_citation")

    if errors:
        return CandidateValidationResult(
            state=CandidateValidationState.INVALID.value,
            candidate_id=candidate.candidate_id,
            errors=sorted(set(errors)),
            warnings=sorted(set(warnings)),
            citation_count=citation_count,
            usable_citation_count=usable_citation_count,
            external_source_present=external_source_present,
            candidate_only=True,
        )

    if external_source_present:
        return CandidateValidationResult(
            state=CandidateValidationState.NEEDS_REVIEW.value,
            candidate_id=candidate.candidate_id,
            errors=[],
            warnings=sorted(set(warnings)),
            citation_count=citation_count,
            usable_citation_count=usable_citation_count,
            external_source_present=True,
            candidate_only=True,
        )

    return CandidateValidationResult(
        state=CandidateValidationState.VALID.value,
        candidate_id=candidate.candidate_id,
        errors=[],
        warnings=sorted(set(warnings)),
        citation_count=citation_count,
        usable_citation_count=usable_citation_count,
        external_source_present=False,
        candidate_only=True,
    )


def permission_marker_blocked(permission_marker: str, safety_marker: str) -> bool:
    permission = permission_marker.strip().lower()
    safety = safety_marker.strip().lower()
    return permission in _BLOCKED_MARKERS or safety in _BLOCKED_MARKERS


def _citation_to_evidence(citation: CitationEnvelope) -> ProjectMemoryEvidence:
    summary = citation.summary_text or citation.quote_text or "citation evidence"
    authority = _authority_from_source(citation.source_type, ProjectMemoryAuthority.UNKNOWN.value)
    evidence_id = stable_project_memory_id("citation", citation.citation_id)
    return ProjectMemoryEvidence(
        evidence_id=evidence_id,
        source_type=citation.source_type,
        source_path=citation.source_path,
        source_ref=citation.source_ref or citation.source_url,
        authority=authority,
        captured_at=citation.captured_at,
        observed_at=citation.observed_at,
        content_summary=summary,
        raw_excerpt=citation.quote_text or citation.summary_text,
        checksum=citation.checksum,
        temporal_status=citation.temporal_status,
        metadata={
            "citation_id": citation.citation_id,
            "boundary_kind": citation.boundary_kind,
            "source_url": citation.source_url,
        },
    )


def candidate_to_project_memory_load_result(
    candidate: EvidenceCandidate,
    source_name: str = "evidence_candidate_runtime",
) -> ProjectMemoryLoadResult:
    validation = validate_evidence_candidate(candidate)
    warnings = list(candidate.warnings) + list(validation.warnings)
    if validation.errors:
        warnings.extend(validation.errors)

    evidence = [_citation_to_evidence(citation) for citation in candidate.citations]
    evidence_ids = [item.evidence_id for item in evidence]

    lifecycle = (
        ProjectMemoryLifecycle.NEEDS_REVIEW.value
        if validation.external_source_present or validation.state == CandidateValidationState.NEEDS_REVIEW.value
        else ProjectMemoryLifecycle.CANDIDATE.value
    )
    record_type = (
        candidate.candidate_type
        if candidate.candidate_type in PROJECT_MEMORY_RECORD_TYPES
        else "project_fact"
    )
    mapped_authority = _authority_from_source(
        candidate.citations[0].source_type if candidate.citations else CitationSourceType.UNKNOWN.value,
        candidate.authority,
    )

    record = ProjectMemoryRecordEnvelope(
        record_id=stable_project_memory_id("candidate", candidate.candidate_id),
        record_type=record_type,
        key=candidate.key,
        value=candidate.value,
        authority=mapped_authority if candidate.authority == mapped_authority else candidate.authority,
        lifecycle=lifecycle,
        confidence=candidate.confidence,
        scope=candidate.scope,
        evidence_ids=evidence_ids,
        created_at=candidate.created_at,
        updated_at=candidate.updated_at,
        temporal_status=candidate.temporal_status,
        metadata={
            "candidate_id": candidate.candidate_id,
            "permission_marker": candidate.permission_marker,
            "safety_marker": candidate.safety_marker,
            "validation_state": validation.state,
        },
    )

    return ProjectMemoryLoadResult(
        source_name=source_name,
        evidence=evidence,
        records=[record],
        warnings=warnings,
    )


def load_candidates_into_store(
    store: ProjectMemoryStore,
    candidates: list[EvidenceCandidate],
) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "candidate_count": len(candidates),
        "evidence_added": 0,
        "records_added": 0,
        "valid_count": 0,
        "needs_review_count": 0,
        "invalid_count": 0,
        "blocked_count": 0,
        "warnings": [],
    }

    for candidate in candidates:
        validation = validate_evidence_candidate(candidate)
        state = validation.state
        if state == CandidateValidationState.VALID.value:
            summary["valid_count"] += 1
        elif state == CandidateValidationState.NEEDS_REVIEW.value:
            summary["needs_review_count"] += 1
        elif state == CandidateValidationState.BLOCKED.value:
            summary["blocked_count"] += 1
            summary["warnings"].append(f"blocked_candidate:{candidate.candidate_id}")
            continue
        else:
            summary["invalid_count"] += 1
            summary["warnings"].append(f"invalid_candidate:{candidate.candidate_id}")
            continue

        result = candidate_to_project_memory_load_result(candidate)
        for evidence in result.evidence:
            if store.add_evidence(evidence):
                summary["evidence_added"] += 1
        for record in result.records:
            if store.add_record(record):
                summary["records_added"] += 1
        summary["warnings"].extend(result.warnings)

    return summary


def owner_visible_candidate_summary(candidate: EvidenceCandidate) -> dict[str, Any]:
    validation = validate_evidence_candidate(candidate)
    return {
        "candidate_id": candidate.candidate_id,
        "candidate_type": candidate.candidate_type,
        "key": candidate.key,
        "citation_count": len(candidate.citations),
        "validation_state": validation.state,
        "authority": candidate.authority,
        "confidence": candidate.confidence,
        "scope": candidate.scope,
        "lifecycle": candidate.lifecycle,
        "candidate_only": validation.candidate_only,
        "warnings": sorted(set(candidate.warnings + validation.warnings)),
    }


def owner_visible_batch_summary(candidates: list[EvidenceCandidate]) -> dict[str, Any]:
    valid_count = 0
    needs_review_count = 0
    invalid_count = 0
    blocked_count = 0
    external_source_count = 0
    citation_count = 0
    candidate_ids: list[str] = []

    for candidate in candidates:
        validation = validate_evidence_candidate(candidate)
        candidate_ids.append(candidate.candidate_id)
        citation_count += len(candidate.citations)
        if validation.external_source_present:
            external_source_count += 1
        if validation.state == CandidateValidationState.VALID.value:
            valid_count += 1
        elif validation.state == CandidateValidationState.NEEDS_REVIEW.value:
            needs_review_count += 1
        elif validation.state == CandidateValidationState.BLOCKED.value:
            blocked_count += 1
        else:
            invalid_count += 1

    return {
        "candidate_count": len(candidates),
        "valid_count": valid_count,
        "needs_review_count": needs_review_count,
        "invalid_count": invalid_count,
        "blocked_count": blocked_count,
        "external_source_count": external_source_count,
        "citation_count": citation_count,
        "candidate_ids": candidate_ids,
    }
