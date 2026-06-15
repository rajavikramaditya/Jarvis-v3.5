# =========================================================
# FILE: core/services/v4/knowledge_ingestion_dry_run.py
# JARVIS v4 - KNOWLEDGE INGESTION DRY-RUN PIPELINE (Stage 2F S2F-M6)
# =========================================================
#
# CONTRACT:
# - Dry-run ingestion from explicit single source text/path only
# - Registers source, chunks, creates citation-backed candidates, quality gates,
#   health/conflict/dedupe previews — never persists or auto-confirms truth
# - Uses S2F-M1..M5 foundations; prepares output for future S2F-M7 owner review
# - No bulk import, directory scan, repo scan, network, or import-time side effects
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
    CitationBoundaryKind,
    CitationSourceType,
    EvidenceCandidate,
    candidate_to_project_memory_load_result,
    create_citation,
    create_evidence_candidate,
    load_candidates_into_store,
    validate_evidence_candidate,
)
from core.services.v4.memory_conflict_dedupe_preview import (
    build_conflict_dedupe_preview_report,
    owner_visible_conflict_dedupe_summary,
)
from core.services.v4.memory_health_audit import (
    build_memory_health_report,
    owner_visible_health_summary,
)
from core.services.v4.project_memory_store import ProjectMemoryStore
from core.services.v4.temporal_awareness import (
    SystemTemporalClock,
    TemporalClock,
    TemporalState,
    build_source_temporal_status,
    parse_temporal_value,
)

_DEFAULT_MAX_SOURCE_CHARS = 200_000
_DEFAULT_CHUNK_CHARS = 4_000
_DEFAULT_CHUNK_LINES = 200

_EXTERNAL_SOURCE_TYPES = frozenset(
    {
        "tool_output",
        "provider_output",
        "internet_source",
    }
)

_TEMP_JSONL_MARKERS = ("tmp", "temp", "memory_os_confirmation")


class IngestionSourceType(str, Enum):
    OWNER_PROVIDED_DOCUMENT = "owner_provided_document"
    OWNER_PROVIDED_LIST = "owner_provided_list"
    PROJECT_STATUS = "project_status"
    ROADMAP = "roadmap"
    BLUEPRINT = "blueprint"
    AUDIT_DOC = "audit_doc"
    LOCAL_REPO_FILE = "local_repo_file"
    TEST_OUTPUT = "test_output"
    GIT_OUTPUT = "git_output"
    TOOL_OUTPUT = "tool_output"
    PROVIDER_OUTPUT = "provider_output"
    INTERNET_SOURCE = "internet_source"
    UNKNOWN = "unknown"


class IngestionStage(str, Enum):
    SOURCE_REGISTERED = "source_registered"
    SOURCE_VALIDATED = "source_validated"
    CHUNKED = "chunked"
    CANDIDATES_CREATED = "candidates_created"
    QUALITY_CHECKED = "quality_checked"
    DEDUPE_SCANNED = "dedupe_scanned"
    CONFLICT_SCANNED = "conflict_scanned"
    HEALTH_CHECKED = "health_checked"
    DRY_RUN_READY = "dry_run_ready"
    BLOCKED = "blocked"


class IngestionQualityState(str, Enum):
    PASS = "pass"
    PASS_WITH_WARNINGS = "pass_with_warnings"
    NEEDS_REVIEW = "needs_review"
    BLOCKED = "blocked"


class QualitySeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


_INGESTION_TO_CITATION: dict[str, str] = {
    IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value: CitationSourceType.OWNER_PROVIDED_DOCUMENT.value,
    IngestionSourceType.OWNER_PROVIDED_LIST.value: CitationSourceType.OWNER_PROVIDED_DOCUMENT.value,
    IngestionSourceType.PROJECT_STATUS.value: CitationSourceType.PROJECT_STATUS.value,
    IngestionSourceType.ROADMAP.value: CitationSourceType.ROADMAP.value,
    IngestionSourceType.BLUEPRINT.value: CitationSourceType.BLUEPRINT.value,
    IngestionSourceType.AUDIT_DOC.value: CitationSourceType.AUDIT_DOC.value,
    IngestionSourceType.LOCAL_REPO_FILE.value: CitationSourceType.REPO.value,
    IngestionSourceType.TEST_OUTPUT.value: CitationSourceType.TEST.value,
    IngestionSourceType.GIT_OUTPUT.value: CitationSourceType.REPO.value,
    IngestionSourceType.TOOL_OUTPUT.value: CitationSourceType.TOOL_OUTPUT.value,
    IngestionSourceType.PROVIDER_OUTPUT.value: CitationSourceType.PROVIDER_OUTPUT.value,
    IngestionSourceType.INTERNET_SOURCE.value: CitationSourceType.INTERNET_SOURCE.value,
    IngestionSourceType.UNKNOWN.value: CitationSourceType.UNKNOWN.value,
}


@dataclass(frozen=True)
class RegisteredIngestionSource:
    source_id: str
    source_type: str
    source_name: str
    source_path: str | None
    source_url: str | None
    source_ref: str | None
    text_checksum: str
    line_count: int
    char_count: int
    captured_at: datetime | None
    observed_at: datetime | None
    source_timestamp: datetime | None
    temporal_status: dict
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["captured_at"] = _datetime_to_iso(self.captured_at)
        payload["observed_at"] = _datetime_to_iso(self.observed_at)
        payload["source_timestamp"] = _datetime_to_iso(self.source_timestamp)
        return payload


@dataclass(frozen=True)
class SourceChunk:
    chunk_id: str
    source_id: str
    chunk_index: int
    text: str
    line_start: int | None
    line_end: int | None
    char_start: int | None
    char_end: int | None
    checksum: str
    boundary_kind: str
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class QualityGateFinding:
    gate_id: str
    state: str
    severity: str
    subject_id: str | None
    title: str
    detail: str
    recommended_action: str
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IngestionDryRunReport:
    batch_id: str
    generated_at: datetime | None
    source: RegisteredIngestionSource
    chunks: list[SourceChunk] = field(default_factory=list)
    candidates: list[EvidenceCandidate] = field(default_factory=list)
    quality_findings: list[QualityGateFinding] = field(default_factory=list)
    health_summary: dict = field(default_factory=dict)
    conflict_dedupe_summary: dict = field(default_factory=dict)
    store_summary: dict = field(default_factory=dict)
    stage: str = IngestionStage.SOURCE_REGISTERED.value
    quality_state: str = IngestionQualityState.PASS.value
    auto_persist: bool = False
    auto_confirm: bool = False
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "batch_id": self.batch_id,
            "generated_at": _datetime_to_iso(self.generated_at),
            "source": self.source.as_dict(),
            "chunks": [chunk.as_dict() for chunk in self.chunks],
            "candidates": [candidate.as_dict() for candidate in self.candidates],
            "quality_findings": [finding.as_dict() for finding in self.quality_findings],
            "health_summary": dict(self.health_summary),
            "conflict_dedupe_summary": dict(self.conflict_dedupe_summary),
            "store_summary": dict(self.store_summary),
            "stage": self.stage,
            "quality_state": self.quality_state,
            "auto_persist": self.auto_persist,
            "auto_confirm": self.auto_confirm,
            "warnings": list(self.warnings),
            "metadata": dict(self.metadata),
        }

    def is_blocked(self) -> bool:
        return (
            self.quality_state == IngestionQualityState.BLOCKED.value
            or self.stage == IngestionStage.BLOCKED.value
        )


def stable_ingestion_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def normalize_source_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in normalized.split("\n")]
    return "\n".join(lines).strip()


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    from core.services.v4.temporal_awareness import _datetime_to_iso as temporal_iso

    return temporal_iso(value)


def _checksum_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def _temporal_state(payload: dict | None) -> str:
    if not payload:
        return TemporalState.UNKNOWN.value
    if "state" in payload:
        return str(payload.get("state") or TemporalState.UNKNOWN.value)
    nested = payload.get("temporal_status")
    if isinstance(nested, dict) and nested.get("state") is not None:
        return str(nested.get("state"))
    return TemporalState.UNKNOWN.value


def _is_rejected_path(path: Path) -> bool:
    lowered = str(path).lower()
    name = path.name.lower()
    if path.is_dir():
        return True
    if name.endswith(".jsonl") and any(marker in lowered for marker in _TEMP_JSONL_MARKERS):
        return True
    return False


def register_source_text(
    *,
    text: str,
    source_type: str,
    source_name: str,
    source_path: str | None = None,
    source_url: str | None = None,
    source_ref: str | None = None,
    captured_at: datetime | str | None = None,
    observed_at: datetime | str | None = None,
    source_timestamp: datetime | str | None = None,
    metadata: dict | None = None,
    clock: TemporalClock | None = None,
) -> RegisteredIngestionSource:
    normalized = normalize_source_text(text)
    if not normalized:
        raise ValueError("source_text_empty")

    captured = _resolve_timestamp(captured_at, clock)
    observed = _resolve_timestamp(observed_at, clock) or captured
    source_ts = _resolve_timestamp(source_timestamp, clock) or captured
    checksum = _checksum_text(normalized)
    lines = normalized.split("\n")
    source_id = stable_ingestion_id("source", source_type, source_name, checksum)
    temporal = build_source_temporal_status(
        source_id=source_id,
        source_timestamp=source_ts,
        observed_at=observed,
        captured_at=captured,
        clock=clock,
    )

    return RegisteredIngestionSource(
        source_id=source_id,
        source_type=source_type,
        source_name=source_name,
        source_path=source_path,
        source_url=source_url,
        source_ref=source_ref,
        text_checksum=checksum,
        line_count=len(lines),
        char_count=len(normalized),
        captured_at=captured,
        observed_at=observed,
        source_timestamp=source_ts,
        temporal_status=temporal["temporal_status"],
        metadata=dict(metadata or {}),
    )


def register_source_path(
    path: Path | str,
    source_type: str,
    source_name: str | None = None,
    max_chars: int = _DEFAULT_MAX_SOURCE_CHARS,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> tuple[RegisteredIngestionSource, str]:
    resolved = Path(path)
    if _is_rejected_path(resolved):
        raise ValueError(f"rejected_source_path:{resolved}")
    if not resolved.is_file():
        raise ValueError(f"missing_explicit_path:{resolved}")

    raw = resolved.read_text(encoding="utf-8", errors="replace")
    if len(raw) > max_chars:
        raise ValueError(f"source_too_large:{len(raw)}>{max_chars}")

    source = register_source_text(
        text=raw,
        source_type=source_type,
        source_name=source_name or resolved.name,
        source_path=str(resolved),
        source_ref=str(resolved),
        metadata=metadata,
        clock=clock,
    )
    return source, normalize_source_text(raw)


def _split_long_line(line: str, max_chars: int) -> list[str]:
    if len(line) <= max_chars:
        return [line]
    parts: list[str] = []
    start = 0
    while start < len(line):
        parts.append(line[start : start + max_chars])
        start += max_chars
    return parts


def chunk_source_text(
    source: RegisteredIngestionSource,
    text: str,
    max_chars: int = _DEFAULT_CHUNK_CHARS,
    max_lines: int = _DEFAULT_CHUNK_LINES,
) -> list[SourceChunk]:
    normalized = normalize_source_text(text)
    if not normalized:
        return []

    lines = normalized.split("\n")
    chunks: list[SourceChunk] = []
    chunk_index = 0
    current_lines: list[str] = []
    current_char_count = 0
    line_start = 1

    def flush(end_line: int) -> None:
        nonlocal chunk_index, current_lines, current_char_count, line_start
        if not current_lines:
            return
        chunk_text = "\n".join(current_lines)
        char_start = None
        char_end = None
        chunk = SourceChunk(
            chunk_id=stable_ingestion_id("chunk", source.source_id, str(chunk_index), chunk_text),
            source_id=source.source_id,
            chunk_index=chunk_index,
            text=chunk_text,
            line_start=line_start,
            line_end=end_line,
            char_start=char_start,
            char_end=char_end,
            checksum=_checksum_text(chunk_text),
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            metadata={"line_count": len(current_lines)},
        )
        chunks.append(chunk)
        chunk_index += 1
        current_lines = []
        current_char_count = 0
        line_start = end_line + 1

    for line_number, raw_line in enumerate(lines, start=1):
        for line_part in _split_long_line(raw_line, max_chars):
            part_len = len(line_part) + (1 if current_lines else 0)
            if current_lines and (
                current_char_count + part_len > max_chars
                or len(current_lines) >= max_lines
            ):
                flush(line_number - 1)
            current_lines.append(line_part)
            current_char_count += part_len
            if len(current_lines) >= max_lines or current_char_count >= max_chars:
                flush(line_number)

    if current_lines:
        flush(len(lines))

    return chunks


def _citation_source_type(source_type: str) -> str:
    return _INGESTION_TO_CITATION.get(source_type, CitationSourceType.UNKNOWN.value)


def _default_authority(source_type: str) -> str:
    mapping = {
        IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value: "owner",
        IngestionSourceType.OWNER_PROVIDED_LIST.value: "owner",
        IngestionSourceType.PROJECT_STATUS.value: "project_status",
        IngestionSourceType.LOCAL_REPO_FILE.value: "repo",
        IngestionSourceType.TEST_OUTPUT.value: "test",
        IngestionSourceType.GIT_OUTPUT.value: "repo",
        IngestionSourceType.TOOL_OUTPUT.value: "tool_output",
        IngestionSourceType.PROVIDER_OUTPUT.value: "provider_output",
        IngestionSourceType.INTERNET_SOURCE.value: "internet",
    }
    return mapping.get(source_type, "unknown")


def create_candidate_from_chunk(
    source: RegisteredIngestionSource,
    chunk: SourceChunk,
    candidate_type: str = "source_chunk_evidence",
    authority: str | None = None,
    confidence: float = 0.5,
    scope: str = "project",
    clock: TemporalClock | None = None,
) -> EvidenceCandidate:
    citation_type = _citation_source_type(source.source_type)
    citation = create_citation(
        source_type=citation_type,
        source_ref=source.source_ref or source.source_id,
        source_path=source.source_path,
        source_url=source.source_url,
        boundary_kind=CitationBoundaryKind.QUOTE.value,
        quote_text=chunk.text,
        line_start=chunk.line_start,
        line_end=chunk.line_end,
        captured_at=source.captured_at,
        observed_at=source.observed_at,
        source_timestamp=source.source_timestamp,
        metadata={"chunk_id": chunk.chunk_id, "chunk_index": chunk.chunk_index},
        clock=clock,
    )
    resolved_authority = authority or _default_authority(source.source_type)
    key = stable_ingestion_id("candidate_key", source.source_id, str(chunk.chunk_index))
    value = f"candidate evidence from {source.source_name} chunk {chunk.chunk_index}"
    return create_evidence_candidate(
        candidate_type=candidate_type,
        key=key,
        value=value,
        citations=[citation],
        authority=resolved_authority,
        confidence=confidence,
        scope=scope,
        clock=clock,
        metadata={"chunk_id": chunk.chunk_id, "source_id": source.source_id},
    )


def create_candidates_from_chunks(
    source: RegisteredIngestionSource,
    chunks: list[SourceChunk],
    candidate_type: str = "source_chunk_evidence",
    authority: str | None = None,
    confidence: float = 0.5,
    scope: str = "project",
    clock: TemporalClock | None = None,
) -> list[EvidenceCandidate]:
    return [
        create_candidate_from_chunk(
            source,
            chunk,
            candidate_type=candidate_type,
            authority=authority,
            confidence=confidence,
            scope=scope,
            clock=clock,
        )
        for chunk in chunks
    ]


def _quality_finding(
    *,
    title: str,
    detail: str,
    state: str,
    severity: str,
    subject_id: str | None = None,
    recommended_action: str = "review",
    metadata: dict | None = None,
) -> QualityGateFinding:
    return QualityGateFinding(
        gate_id=stable_ingestion_id("gate", title, detail, subject_id or ""),
        state=state,
        severity=severity,
        subject_id=subject_id,
        title=title,
        detail=detail,
        recommended_action=recommended_action,
        metadata=dict(metadata or {}),
    )


def run_quality_gate(
    source: RegisteredIngestionSource | None,
    chunks: list[SourceChunk],
    candidates: list[EvidenceCandidate],
) -> list[QualityGateFinding]:
    findings: list[QualityGateFinding] = []

    if source is None:
        findings.append(
            _quality_finding(
                title="missing_source",
                detail="No ingestion source registered.",
                state=IngestionQualityState.BLOCKED.value,
                severity=QualitySeverity.CRITICAL.value,
                recommended_action="register_source",
            )
        )
        return findings

    if source.char_count <= 0:
        findings.append(
            _quality_finding(
                title="empty_source",
                detail="Source has no content.",
                state=IngestionQualityState.BLOCKED.value,
                severity=QualitySeverity.CRITICAL.value,
                subject_id=source.source_id,
            )
        )

    if not chunks:
        findings.append(
            _quality_finding(
                title="no_chunks",
                detail="Source produced no chunks.",
                state=IngestionQualityState.BLOCKED.value,
                severity=QualitySeverity.ERROR.value,
                subject_id=source.source_id,
            )
        )

    if not candidates:
        findings.append(
            _quality_finding(
                title="no_candidates",
                detail="No evidence candidates created.",
                state=IngestionQualityState.BLOCKED.value,
                severity=QualitySeverity.ERROR.value,
                subject_id=source.source_id,
            )
        )

    if source.source_type == IngestionSourceType.UNKNOWN.value:
        findings.append(
            _quality_finding(
                title="unknown_source_type",
                detail="Source type is unknown.",
                state=IngestionQualityState.NEEDS_REVIEW.value,
                severity=QualitySeverity.WARNING.value,
                subject_id=source.source_id,
                recommended_action="confirm_source_type",
            )
        )

    if source.source_type in _EXTERNAL_SOURCE_TYPES:
        findings.append(
            _quality_finding(
                title="external_source_candidate_only",
                detail=f"External source type {source.source_type} remains candidate-only.",
                state=IngestionQualityState.NEEDS_REVIEW.value,
                severity=QualitySeverity.WARNING.value,
                subject_id=source.source_id,
                recommended_action="owner_review_required",
            )
        )

    temporal_state = _temporal_state(source.temporal_status)
    if temporal_state in {
        TemporalState.EXPIRED.value,
        TemporalState.FUTURE.value,
        TemporalState.UNKNOWN.value,
        TemporalState.STALE.value,
    }:
        findings.append(
            _quality_finding(
                title=f"source_temporal_{temporal_state}",
                detail=f"Source temporal state is {temporal_state}.",
                state=IngestionQualityState.NEEDS_REVIEW.value,
                severity=QualitySeverity.WARNING.value,
                subject_id=source.source_id,
                recommended_action="refresh_source_timestamps",
            )
        )

    if len(chunks) > 100:
        findings.append(
            _quality_finding(
                title="large_chunk_count",
                detail=f"Source produced {len(chunks)} chunks.",
                state=IngestionQualityState.PASS_WITH_WARNINGS.value,
                severity=QualitySeverity.WARNING.value,
                subject_id=source.source_id,
                recommended_action="review_chunk_volume",
            )
        )

    candidate_ids = [candidate.candidate_id for candidate in candidates]
    if len(candidate_ids) != len(set(candidate_ids)):
        findings.append(
            _quality_finding(
                title="duplicate_candidate_ids",
                detail="Duplicate candidate IDs detected.",
                state=IngestionQualityState.BLOCKED.value,
                severity=QualitySeverity.ERROR.value,
                subject_id=source.source_id,
            )
        )

    for candidate in candidates:
        if not candidate.has_citation():
            findings.append(
                _quality_finding(
                    title="candidate_missing_citation",
                    detail="Candidate lacks citation.",
                    state=IngestionQualityState.BLOCKED.value,
                    severity=QualitySeverity.CRITICAL.value,
                    subject_id=candidate.candidate_id,
                )
            )
            continue
        validation = validate_evidence_candidate(candidate)
        if validation.state == "invalid":
            findings.append(
                _quality_finding(
                    title="candidate_invalid",
                    detail="Candidate failed validation.",
                    state=IngestionQualityState.BLOCKED.value,
                    severity=QualitySeverity.ERROR.value,
                    subject_id=candidate.candidate_id,
                    metadata={"errors": validation.errors},
                )
            )
        for citation in candidate.citations:
            if not citation.has_source_reference():
                findings.append(
                    _quality_finding(
                        title="citation_missing_source_reference",
                        detail="Citation missing source reference/path/url.",
                        state=IngestionQualityState.NEEDS_REVIEW.value,
                        severity=QualitySeverity.ERROR.value,
                        subject_id=citation.citation_id,
                        recommended_action="attach_source_reference",
                    )
                )

    findings.append(
        _quality_finding(
            title="auto_persist_disabled",
            detail="Dry-run pipeline never auto-persists.",
            state=IngestionQualityState.PASS.value,
            severity=QualitySeverity.INFO.value,
            recommended_action="none",
        )
    )
    findings.append(
        _quality_finding(
            title="auto_confirm_disabled",
            detail="Dry-run pipeline never auto-confirms.",
            state=IngestionQualityState.PASS.value,
            severity=QualitySeverity.INFO.value,
            recommended_action="none",
        )
    )

    return findings


def classify_quality_state(findings: list[QualityGateFinding]) -> str:
    if any(finding.state == IngestionQualityState.BLOCKED.value for finding in findings):
        return IngestionQualityState.BLOCKED.value
    if any(
        finding.state == IngestionQualityState.NEEDS_REVIEW.value
        or finding.severity in {QualitySeverity.ERROR.value, QualitySeverity.CRITICAL.value}
        for finding in findings
        if finding.state != IngestionQualityState.PASS.value
    ):
        return IngestionQualityState.NEEDS_REVIEW.value
    if any(
        finding.state == IngestionQualityState.PASS_WITH_WARNINGS.value
        or finding.severity == QualitySeverity.WARNING.value
        for finding in findings
    ):
        return IngestionQualityState.PASS_WITH_WARNINGS.value
    return IngestionQualityState.PASS.value


def build_dry_run_store(
    candidates: list[EvidenceCandidate],
    clock: TemporalClock | None = None,
) -> ProjectMemoryStore:
    store = ProjectMemoryStore(clock=clock)
    if candidates:
        load_candidates_into_store(store, candidates)
    return store


def _clone_store_for_preview(
    existing_store: ProjectMemoryStore | None,
    dry_run_store: ProjectMemoryStore,
) -> ProjectMemoryStore:
    preview = ProjectMemoryStore()
    if existing_store is not None:
        for evidence in existing_store.list_evidence():
            preview.add_evidence(evidence)
        for record in existing_store.list_records():
            preview.add_record(record)
    for evidence in dry_run_store.list_evidence():
        preview.add_evidence(evidence)
    for record in dry_run_store.list_records():
        preview.add_record(record)
    return preview


def _store_summary(store: ProjectMemoryStore) -> dict[str, Any]:
    return {
        "evidence_count": len(store.list_evidence()),
        "record_count": len(store.list_records()),
        "truth_record_count": len(store.list_truth_records()),
    }


def run_ingestion_dry_run_from_text(
    *,
    text: str,
    source_type: str,
    source_name: str,
    source_path: str | None = None,
    source_url: str | None = None,
    source_ref: str | None = None,
    existing_store: ProjectMemoryStore | None = None,
    max_chars: int = _DEFAULT_CHUNK_CHARS,
    max_lines: int = _DEFAULT_CHUNK_LINES,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> IngestionDryRunReport:
    generated = _resolve_timestamp(None, clock) or SystemTemporalClock().now()
    warnings: list[str] = []

    source = register_source_text(
        text=text,
        source_type=source_type,
        source_name=source_name,
        source_path=source_path,
        source_url=source_url,
        source_ref=source_ref,
        metadata=metadata,
        clock=clock,
    )
    normalized = normalize_source_text(text)
    chunks = chunk_source_text(source, normalized, max_chars=max_chars, max_lines=max_lines)
    candidates = create_candidates_from_chunks(source, chunks, clock=clock)
    quality_findings = run_quality_gate(source, chunks, candidates)
    quality_state = classify_quality_state(quality_findings)

    dry_run_store = build_dry_run_store(candidates, clock=clock) if candidates else ProjectMemoryStore(clock=clock)
    preview_store = _clone_store_for_preview(existing_store, dry_run_store)

    health_report = build_memory_health_report(
        store=preview_store,
        candidates=candidates,
        clock=clock,
    )
    conflict_report = build_conflict_dedupe_preview_report(
        store=preview_store,
        candidates=candidates,
        clock=clock,
    )

    health_summary = owner_visible_health_summary(health_report)
    conflict_dedupe_summary = owner_visible_conflict_dedupe_summary(conflict_report)

    if source.source_type == IngestionSourceType.UNKNOWN.value:
        warnings.append("unknown_source_type")

    stage = (
        IngestionStage.BLOCKED.value
        if quality_state == IngestionQualityState.BLOCKED.value
        else IngestionStage.DRY_RUN_READY.value
    )

    batch_id = stable_ingestion_id(
        "batch",
        source.source_id,
        _datetime_to_iso(generated) or "",
        str(len(chunks)),
        str(len(candidates)),
    )

    return IngestionDryRunReport(
        batch_id=batch_id,
        generated_at=generated,
        source=source,
        chunks=chunks,
        candidates=candidates,
        quality_findings=quality_findings,
        health_summary=health_summary,
        conflict_dedupe_summary=conflict_dedupe_summary,
        store_summary=_store_summary(dry_run_store),
        stage=stage,
        quality_state=quality_state,
        auto_persist=False,
        auto_confirm=False,
        warnings=warnings,
        metadata={"preview_store_summary": _store_summary(preview_store)},
    )


def run_ingestion_dry_run_from_path(
    path: Path | str,
    source_type: str,
    source_name: str | None = None,
    existing_store: ProjectMemoryStore | None = None,
    max_chars: int = _DEFAULT_CHUNK_CHARS,
    max_lines: int = _DEFAULT_CHUNK_LINES,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> IngestionDryRunReport:
    source, text = register_source_path(
        path,
        source_type,
        source_name=source_name,
        clock=clock,
        metadata=metadata,
    )
    return run_ingestion_dry_run_from_text(
        text=text,
        source_type=source.source_type,
        source_name=source.source_name,
        source_path=source.source_path,
        source_url=source.source_url,
        source_ref=source.source_ref,
        existing_store=existing_store,
        max_chars=max_chars,
        max_lines=max_lines,
        clock=clock,
        metadata=metadata,
    )


def owner_visible_ingestion_summary(report: IngestionDryRunReport) -> dict[str, Any]:
    blocker_count = sum(
        1
        for finding in report.quality_findings
        if finding.state == IngestionQualityState.BLOCKED.value
    )
    warning_count = sum(
        1
        for finding in report.quality_findings
        if finding.severity == QualitySeverity.WARNING.value
    )

    if report.is_blocked():
        recommended_next_action = "fix_blockers"
    elif not report.candidates:
        recommended_next_action = "no_candidates"
    elif report.candidates:
        recommended_next_action = "owner_review_required"
    else:
        recommended_next_action = "ready_for_owner_review"

    top_quality_findings = [
        {
            "gate_id": finding.gate_id,
            "title": finding.title,
            "state": finding.state,
            "severity": finding.severity,
            "recommended_action": finding.recommended_action,
        }
        for finding in report.quality_findings[:5]
    ]

    return {
        "batch_id": report.batch_id,
        "stage": report.stage,
        "quality_state": report.quality_state,
        "source_id": report.source.source_id,
        "source_type": report.source.source_type,
        "source_name": report.source.source_name,
        "chunk_count": len(report.chunks),
        "candidate_count": len(report.candidates),
        "quality_finding_count": len(report.quality_findings),
        "blocker_count": blocker_count,
        "warning_count": warning_count,
        "health_status": report.health_summary.get("status"),
        "conflict_status": report.conflict_dedupe_summary.get("status"),
        "auto_persist": report.auto_persist,
        "auto_confirm": report.auto_confirm,
        "candidate_ids": [candidate.candidate_id for candidate in report.candidates[:10]],
        "top_quality_findings": top_quality_findings,
        "recommended_next_action": recommended_next_action,
    }


def assert_dry_run_read_only(
    existing_store: ProjectMemoryStore | None,
    report_callable: Callable[[], Any],
) -> bool:
    before = existing_store.as_dict() if existing_store is not None else {}
    report_callable()
    after = existing_store.as_dict() if existing_store is not None else {}
    return before == after
