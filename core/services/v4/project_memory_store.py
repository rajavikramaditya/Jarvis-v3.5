# =========================================================
# FILE: core/services/v4/project_memory_store.py
# JARVIS v4 - PROJECT MEMORY STORE + EVIDENCE LOADER (Stage 2F S2F-M2)
# =========================================================
#
# CONTRACT:
# - In-memory project memory store; explicit caller-provided sources only
# - No persistence, repo scanning, subprocess, network, or import-time side effects
# - Uses S2F-M1 temporal helpers; aligns with S2E-M2 project_memory contracts
# =========================================================

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from core.contracts.v4.project_memory import PROJECT_MEMORY_RECORD_TYPES
from core.services.v4.temporal_awareness import (
    SystemTemporalClock,
    TemporalClock,
    TemporalState,
    build_source_temporal_status,
    parse_temporal_value,
)

_RAW_EXCERPT_MAX = 240

_TRUTH_BLOCKED_AUTHORITIES = frozenset(
    {
        "provider_output",
        "internet",
        "inferred",
        "unknown",
    }
)

_TEMP_PATH_MARKERS = ("tmp", "temp")


class ProjectMemoryAuthority(str, Enum):
    OWNER = "owner"
    REPO = "repo"
    TEST = "test"
    PROJECT_STATUS = "project_status"
    ROADMAP = "roadmap"
    BLUEPRINT = "blueprint"
    AUDIT_DOC = "audit_doc"
    TOOL_OUTPUT = "tool_output"
    PROVIDER_OUTPUT = "provider_output"
    INTERNET = "internet"
    INFERRED = "inferred"
    UNKNOWN = "unknown"


class ProjectMemoryLifecycle(str, Enum):
    CANDIDATE = "candidate"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"
    NEEDS_REVIEW = "needs_review"


@dataclass(frozen=True)
class ProjectMemoryEvidence:
    evidence_id: str
    source_type: str
    source_path: str | None
    source_ref: str | None
    authority: str
    captured_at: datetime | None
    observed_at: datetime | None
    content_summary: str
    raw_excerpt: str | None
    checksum: str
    temporal_status: dict
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["captured_at"] = _datetime_to_iso(self.captured_at)
        payload["observed_at"] = _datetime_to_iso(self.observed_at)
        return payload


@dataclass(frozen=True)
class ProjectMemoryRecordEnvelope:
    record_id: str
    record_type: str
    key: str
    value: str
    authority: str
    lifecycle: str
    confidence: float
    scope: str
    evidence_ids: list[str]
    created_at: datetime | None
    updated_at: datetime | None
    temporal_status: dict
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["created_at"] = _datetime_to_iso(self.created_at)
        payload["updated_at"] = _datetime_to_iso(self.updated_at)
        return payload

    def can_answer_as_truth(self) -> bool:
        if self.lifecycle != ProjectMemoryLifecycle.CONFIRMED.value:
            return False
        if self.authority in _TRUTH_BLOCKED_AUTHORITIES:
            return False
        if self.confidence < 0.5:
            return False
        if self.temporal_status:
            state = self.temporal_status.get("state")
            if state in {
                TemporalState.EXPIRED.value,
                TemporalState.FUTURE.value,
                TemporalState.UNKNOWN.value,
            }:
                return False
        return True


@dataclass
class ProjectMemoryLoadResult:
    source_name: str
    evidence: list[ProjectMemoryEvidence] = field(default_factory=list)
    records: list[ProjectMemoryRecordEnvelope] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    ignored_files: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "evidence": [item.as_dict() for item in self.evidence],
            "records": [item.as_dict() for item in self.records],
            "warnings": list(self.warnings),
            "ignored_files": list(self.ignored_files),
        }


class ProjectMemoryStore:
    def __init__(self, clock: TemporalClock | None = None) -> None:
        self._clock = clock or SystemTemporalClock()
        self._evidence: dict[str, ProjectMemoryEvidence] = {}
        self._records: dict[str, ProjectMemoryRecordEnvelope] = {}
        self._evidence_order: list[str] = []
        self._record_order: list[str] = []

    def add_evidence(self, evidence: ProjectMemoryEvidence) -> bool:
        if evidence.evidence_id in self._evidence:
            return False
        self._evidence[evidence.evidence_id] = evidence
        self._evidence_order.append(evidence.evidence_id)
        return True

    def add_record(self, record: ProjectMemoryRecordEnvelope) -> bool:
        if record.record_id in self._records:
            return False
        self._records[record.record_id] = record
        self._record_order.append(record.record_id)
        return True

    def get_evidence(self, evidence_id: str) -> ProjectMemoryEvidence | None:
        return self._evidence.get(evidence_id)

    def get_record(self, record_id: str) -> ProjectMemoryRecordEnvelope | None:
        return self._records.get(record_id)

    def list_evidence(self) -> list[ProjectMemoryEvidence]:
        return [self._evidence[item_id] for item_id in self._evidence_order]

    def list_records(self) -> list[ProjectMemoryRecordEnvelope]:
        return [self._records[item_id] for item_id in self._record_order]

    def list_truth_records(self) -> list[ProjectMemoryRecordEnvelope]:
        return [record for record in self.list_records() if record.can_answer_as_truth()]

    def find_records_by_type(self, record_type: str) -> list[ProjectMemoryRecordEnvelope]:
        return [record for record in self.list_records() if record.record_type == record_type]

    def find_records_by_key(self, key: str) -> list[ProjectMemoryRecordEnvelope]:
        return [record for record in self.list_records() if record.key == key]

    def load_result(self, result: ProjectMemoryLoadResult) -> None:
        for evidence in result.evidence:
            self.add_evidence(evidence)
        for record in result.records:
            self.add_record(record)

    def as_dict(self) -> dict[str, Any]:
        return {
            "evidence": [item.as_dict() for item in self.list_evidence()],
            "records": [item.as_dict() for item in self.list_records()],
        }


def stable_project_memory_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def checksum_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    from core.services.v4.temporal_awareness import _datetime_to_iso as temporal_iso

    return temporal_iso(value)


def _resolve_captured_at(
    captured_at: datetime | str | None,
    clock: TemporalClock | None,
) -> datetime:
    parsed = parse_temporal_value(captured_at)
    if parsed is not None:
        return parsed
    if clock is not None:
        return clock.now()
    return SystemTemporalClock().now()


def _bounded_excerpt(text: str) -> str:
    compact = text.replace("\r\n", "\n").strip()
    if len(compact) <= _RAW_EXCERPT_MAX:
        return compact
    return compact[: _RAW_EXCERPT_MAX - 3] + "..."


def _extract_table_value(text: str, label: str) -> str | None:
    patterns = (
        rf"\|\s*\*\*{re.escape(label)}\*\*\s*\|\s*(.+?)\s*\|",
        rf"\|\s*{re.escape(label)}\s*\|\s*(.+?)\s*\|",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            value = match.group(1).strip()
            value = re.sub(r"\*\*([^*]+)\*\*", r"\1", value)
            value = re.sub(r"`([^`]+)`", r"\1", value)
            return value.strip()
    return None


def _build_evidence(
    *,
    source_type: str,
    source_path: str | None,
    source_ref: str | None,
    authority: str,
    content_summary: str,
    raw_excerpt: str | None,
    captured_at: datetime,
    clock: TemporalClock | None,
    metadata: dict | None = None,
) -> ProjectMemoryEvidence:
    evidence_id = stable_project_memory_id("evidence", source_type, source_ref or source_path or content_summary)
    checksum = checksum_text(content_summary)
    temporal = build_source_temporal_status(
        source_id=evidence_id,
        source_timestamp=captured_at,
        observed_at=captured_at,
        captured_at=captured_at,
        clock=clock,
    )
    return ProjectMemoryEvidence(
        evidence_id=evidence_id,
        source_type=source_type,
        source_path=source_path,
        source_ref=source_ref,
        authority=authority,
        captured_at=captured_at,
        observed_at=captured_at,
        content_summary=content_summary,
        raw_excerpt=raw_excerpt,
        checksum=checksum,
        temporal_status=temporal["temporal_status"],
        metadata=dict(metadata or {}),
    )


def _build_record(
    *,
    record_type: str,
    key: str,
    value: str,
    authority: str,
    lifecycle: str,
    confidence: float,
    evidence_ids: list[str],
    captured_at: datetime,
    clock: TemporalClock | None,
    scope: str = "project",
    metadata: dict | None = None,
) -> ProjectMemoryRecordEnvelope:
    record_id = stable_project_memory_id("record", record_type, key, value)
    temporal = build_source_temporal_status(
        source_id=record_id,
        source_timestamp=captured_at,
        observed_at=captured_at,
        captured_at=captured_at,
        clock=clock,
    )
    return ProjectMemoryRecordEnvelope(
        record_id=record_id,
        record_type=record_type,
        key=key,
        value=value,
        authority=authority,
        lifecycle=lifecycle,
        confidence=confidence,
        scope=scope,
        evidence_ids=list(evidence_ids),
        created_at=captured_at,
        updated_at=captured_at,
        temporal_status=temporal["temporal_status"],
        metadata=dict(metadata or {}),
    )


def _is_rejected_temp_path(path: Path) -> bool:
    lowered = str(path).lower()
    name = path.name.lower()
    if name.endswith(".json") or name.endswith(".jsonl"):
        if any(marker in lowered for marker in _TEMP_PATH_MARKERS):
            return True
        if "memory_os_confirmation" in name:
            return True
    return False


def load_project_status_text(
    text: str,
    source_path: str = "PROJECT_STATUS.md",
    captured_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryLoadResult:
    captured = _resolve_captured_at(captured_at, clock)
    normalized = text.replace("\r\n", "\n")
    line_count = len(normalized.splitlines()) if normalized else 0
    digest = checksum_text(normalized)
    warnings: list[str] = []
    records: list[ProjectMemoryRecordEnvelope] = []

    evidence = _build_evidence(
        source_type="project_status_snapshot",
        source_path=source_path,
        source_ref=source_path,
        authority=ProjectMemoryAuthority.PROJECT_STATUS.value,
        content_summary=f"PROJECT_STATUS snapshot ({line_count} lines)",
        raw_excerpt=_bounded_excerpt(normalized),
        captured_at=captured,
        clock=clock,
        metadata={"line_count": line_count, "checksum": digest},
    )

    field_specs = (
        ("active_stage", "Active stage", "project_fact"),
        ("latest_checkpoint", "Latest checkpoint", "checkpoint"),
        ("next_allowed_checkpoint", "Next allowed checkpoint", "project_fact"),
        ("next_allowed_action", "Next allowed action", "project_fact"),
        ("owner_decision", "Owner decision", "owner_decision"),
        ("v5_tag_status", "v5.0.0 tag", "project_fact"),
        ("owner_release_acceptance", "Owner release acceptance", "project_fact"),
    )

    for key, label, record_type in field_specs:
        value = _extract_table_value(normalized, label)
        if value:
            records.append(
                _build_record(
                    record_type=record_type if record_type in PROJECT_MEMORY_RECORD_TYPES else "project_fact",
                    key=key,
                    value=value,
                    authority=ProjectMemoryAuthority.PROJECT_STATUS.value,
                    lifecycle=ProjectMemoryLifecycle.NEEDS_REVIEW.value,
                    confidence=0.6,
                    evidence_ids=[evidence.evidence_id],
                    captured_at=captured,
                    clock=clock,
                    metadata={"source_label": label},
                )
            )
        else:
            warnings.append(f"missing_explicit_field:{label}")

    blocked_section = re.search(r"##\s*5\.\s*Blocked Work\s*(.*?)(?:\n##|\Z)", normalized, re.DOTALL | re.IGNORECASE)
    if blocked_section:
        blocked_text = blocked_section.group(1).strip()
        if blocked_text:
            records.append(
                _build_record(
                    record_type="project_fact",
                    key="blocked_work",
                    value=_bounded_excerpt(blocked_text),
                    authority=ProjectMemoryAuthority.PROJECT_STATUS.value,
                    lifecycle=ProjectMemoryLifecycle.NEEDS_REVIEW.value,
                    confidence=0.55,
                    evidence_ids=[evidence.evidence_id],
                    captured_at=captured,
                    clock=clock,
                    metadata={"source_section": "blocked_work"},
                )
            )
    else:
        warnings.append("missing_explicit_field:blocked_work_section")

    return ProjectMemoryLoadResult(
        source_name="project_status",
        evidence=[evidence],
        records=records,
        warnings=warnings,
    )


def load_project_status_path(
    path: Path | str,
    captured_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryLoadResult:
    resolved = Path(path)
    if _is_rejected_temp_path(resolved):
        return ProjectMemoryLoadResult(
            source_name="project_status",
            warnings=[f"rejected_temp_path:{resolved}"],
            ignored_files=[str(resolved)],
        )
    if not resolved.is_file():
        return ProjectMemoryLoadResult(
            source_name="project_status",
            warnings=[f"missing_explicit_path:{resolved}"],
        )
    text = resolved.read_text(encoding="utf-8")
    return load_project_status_text(
        text,
        source_path=str(resolved),
        captured_at=captured_at,
        clock=clock,
    )


def load_git_metadata(
    branch: str,
    head: str,
    status_short: str = "",
    tags_text: str = "",
    captured_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryLoadResult:
    captured = _resolve_captured_at(captured_at, clock)
    warnings: list[str] = []
    records: list[ProjectMemoryRecordEnvelope] = []
    evidence_items: list[ProjectMemoryEvidence] = []

    if not branch.strip():
        warnings.append("missing_explicit_field:git_branch")
    if not head.strip():
        warnings.append("missing_explicit_field:git_head")

    summary_parts = []
    if branch.strip():
        summary_parts.append(f"branch={branch.strip()}")
    if head.strip():
        summary_parts.append(f"head={head.strip()}")
    dirty = bool(status_short.strip())
    summary_parts.append(f"working_tree={'dirty' if dirty else 'clean'}")
    if tags_text.strip():
        summary_parts.append(f"tags={tags_text.strip()}")

    git_evidence = _build_evidence(
        source_type="git_metadata",
        source_path=None,
        source_ref=f"{branch.strip()}@{head.strip()}",
        authority=ProjectMemoryAuthority.REPO.value,
        content_summary="; ".join(summary_parts) if summary_parts else "git metadata supplied",
        raw_excerpt=_bounded_excerpt(status_short or tags_text or f"{branch} {head}"),
        captured_at=captured,
        clock=clock,
        metadata={"branch": branch.strip(), "head": head.strip(), "dirty": dirty},
    )
    evidence_items.append(git_evidence)

    if branch.strip():
        records.append(
            _build_record(
                record_type="repo_evidence",
                key="git_branch",
                value=branch.strip(),
                authority=ProjectMemoryAuthority.REPO.value,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.95,
                evidence_ids=[git_evidence.evidence_id],
                captured_at=captured,
                clock=clock,
            )
        )
    if head.strip():
        records.append(
            _build_record(
                record_type="repo_evidence",
                key="git_head",
                value=head.strip(),
                authority=ProjectMemoryAuthority.REPO.value,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.95,
                evidence_ids=[git_evidence.evidence_id],
                captured_at=captured,
                clock=clock,
            )
        )

    tree_state = "dirty" if dirty else "clean"
    records.append(
        _build_record(
            record_type="repo_evidence",
            key="git_working_tree",
            value=tree_state if not dirty else f"dirty: {status_short.strip()}",
            authority=ProjectMemoryAuthority.REPO.value,
            lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
            confidence=0.9,
            evidence_ids=[git_evidence.evidence_id],
            captured_at=captured,
            clock=clock,
        )
    )

    if tags_text.strip():
        tag_present = "v5.0.0" in tags_text
        records.append(
            _build_record(
                record_type="repo_evidence",
                key="v5_tag_present",
                value="true" if tag_present else "false",
                authority=ProjectMemoryAuthority.REPO.value,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.95,
                evidence_ids=[git_evidence.evidence_id],
                captured_at=captured,
                clock=clock,
                metadata={"tags_text": tags_text.strip()},
            )
        )
    else:
        warnings.append("missing_explicit_field:tags_text")

    return ProjectMemoryLoadResult(
        source_name="git_metadata",
        evidence=evidence_items,
        records=records,
        warnings=warnings,
    )


def load_test_evidence(
    command: str,
    output_summary: str,
    passed: bool,
    total: int | None = None,
    failures: int | None = None,
    skipped: int | None = None,
    captured_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryLoadResult:
    captured = _resolve_captured_at(captured_at, clock)
    warnings: list[str] = []

    if not command.strip():
        warnings.append("missing_explicit_field:test_command")

    result_label = "pass" if passed else "fail"
    count_bits: list[str] = []
    if total is not None:
        count_bits.append(f"total={total}")
    if failures is not None:
        count_bits.append(f"failures={failures}")
    if skipped is not None:
        count_bits.append(f"skipped={skipped}")
    summary = f"{command.strip()} => {result_label}"
    if count_bits:
        summary = f"{summary}; " + ", ".join(count_bits)
    if output_summary.strip():
        summary = f"{summary}; {output_summary.strip()}"

    evidence = _build_evidence(
        source_type="test_evidence",
        source_path=None,
        source_ref=command.strip(),
        authority=ProjectMemoryAuthority.TEST.value,
        content_summary=summary,
        raw_excerpt=_bounded_excerpt(output_summary),
        captured_at=captured,
        clock=clock,
        metadata={
            "command": command.strip(),
            "passed": passed,
            "total": total,
            "failures": failures,
            "skipped": skipped,
        },
    )

    record_value = summary
    if not passed and failures is not None:
        record_value = f"{summary}; failure_count={failures}"

    record = _build_record(
        record_type="test_evidence",
        key="test_command",
        value=record_value,
        authority=ProjectMemoryAuthority.TEST.value,
        lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
        confidence=0.85 if passed else 0.75,
        evidence_ids=[evidence.evidence_id],
        captured_at=captured,
        clock=clock,
        metadata={"passed": passed},
    )

    if not passed:
        warnings.append("test_run_not_passing")

    return ProjectMemoryLoadResult(
        source_name="test_evidence",
        evidence=[evidence],
        records=[record],
        warnings=warnings,
    )


def merge_load_results(*results: ProjectMemoryLoadResult) -> ProjectMemoryLoadResult:
    evidence: list[ProjectMemoryEvidence] = []
    records: list[ProjectMemoryRecordEnvelope] = []
    warnings: list[str] = []
    ignored_files: list[str] = []
    seen_evidence: set[str] = set()
    seen_records: set[str] = set()
    source_names: list[str] = []

    for result in results:
        if result.source_name:
            source_names.append(result.source_name)
        for item in result.evidence:
            if item.evidence_id not in seen_evidence:
                seen_evidence.add(item.evidence_id)
                evidence.append(item)
        for item in result.records:
            if item.record_id not in seen_records:
                seen_records.add(item.record_id)
                records.append(item)
        warnings.extend(result.warnings)
        ignored_files.extend(result.ignored_files)

    return ProjectMemoryLoadResult(
        source_name="+".join(source_names) if source_names else "merged",
        evidence=evidence,
        records=records,
        warnings=warnings,
        ignored_files=ignored_files,
    )


def build_store_from_results(
    *results: ProjectMemoryLoadResult,
    clock: TemporalClock | None = None,
) -> ProjectMemoryStore:
    store = ProjectMemoryStore(clock=clock)
    merged = merge_load_results(*results) if len(results) > 1 else (results[0] if results else ProjectMemoryLoadResult(source_name="empty"))
    store.load_result(merged)
    return store


def owner_visible_project_memory_summary(store: ProjectMemoryStore) -> dict[str, Any]:
    records = store.list_records()
    return {
        "evidence_count": len(store.list_evidence()),
        "record_count": len(records),
        "truth_record_count": len(store.list_truth_records()),
        "authorities_present": sorted({record.authority for record in records}),
        "record_types_present": sorted({record.record_type for record in records}),
    }
