# =========================================================
# FILE: core/services/v4/memory_pattern_builder.py
# JARVIS v4 - MEMORY PATTERN BUILDER (Stage 2A S2-M4)
# =========================================================
#
# CONTRACT:
# - Build PatternRecord objects only from S2-M3 confirmed MemoryRecord sources
# - Uses S2-M1 contracts and validators; no NL inference or phrase tables
# - In-memory default; optional JSONL persistence via injected path
# - Does not create MemoryRecord or modify observations/candidates
# - Does not wire patterns into runtime shell behavior
# =========================================================

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from core.contracts.v4.memory_organization import (
    ADVISORY_SOURCE_TYPES,
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    REFLEX_SOURCE_TYPES,
    ConfidenceLabel,
    MemoryLifecycleState,
    MemoryProvenance,
    MemoryRecord,
    MemorySourceType,
    MemoryUsePolicy,
    PatternRecord,
    _has_auto_confirm_forbidden_source,
    _is_reflex_only_record,
    can_memory_answer,
    new_memory_id,
    validate_memory_record,
    validate_pattern_record,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService

SERVICE_NAME = "v4_memory_pattern_builder"
RECORD_VERSION = "1"
DEFAULT_MINIMUM_CONFIRMED_EXAMPLES = 2

INACTIVE_MEMORY_LIFECYCLE_STATES = frozenset(
    {
        MemoryLifecycleState.rejected,
        MemoryLifecycleState.superseded,
        MemoryLifecycleState.expired,
        MemoryLifecycleState.archived,
        MemoryLifecycleState.observed,
        MemoryLifecycleState.candidate,
        MemoryLifecycleState.pending_confirmation,
    }
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _pattern_provenance(*, pattern_id: str, owner_confirmed: bool) -> MemoryProvenance:
    source_type = (
        MemorySourceType.owner_confirmation
        if owner_confirmed
        else MemorySourceType.system_observation
    )
    notes = "owner_confirmed_pattern" if owner_confirmed else "pattern_mechanism_only"
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=_utc_now_iso(),
        created_by=SERVICE_NAME,
        source_id=pattern_id,
        notes=notes,
    )


def _enum_to_value(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {key: _enum_to_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_enum_to_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_enum_to_value(item) for item in value)
    return value


def _provenance_from_dict(payload: dict) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=payload["schema_version"],
        source_type=MemorySourceType(payload["source_type"]),
        created_at=payload["created_at"],
        created_by=payload["created_by"],
        source_id=payload.get("source_id"),
        source_event_id=payload.get("source_event_id"),
        repo_commit=payload.get("repo_commit"),
        evidence_refs=tuple(payload.get("evidence_refs") or ()),
        notes=payload.get("notes") or "",
    )


def _pattern_from_dict(payload: dict) -> PatternRecord:
    return PatternRecord(
        schema_version=payload["schema_version"],
        record_version=payload["record_version"],
        pattern_id=payload["pattern_id"],
        pattern_type=payload["pattern_type"],
        source_memory_ids=tuple(payload["source_memory_ids"]),
        generalized_summary=payload["generalized_summary"],
        confidence=ConfidenceLabel(payload["confidence"]),
        minimum_confirmed_examples=int(payload["minimum_confirmed_examples"]),
        owner_confirmation_required=bool(payload["owner_confirmation_required"]),
        use_policy=MemoryUsePolicy(payload["use_policy"]),
        limitations=tuple(payload.get("limitations") or ()),
        provenance=_provenance_from_dict(payload["provenance"]),
    )


def _memory_has_owner_confirmation_source(record: MemoryRecord) -> bool:
    return any(
        item.source_type is MemorySourceType.owner_confirmation
        for item in record.interpretation_sources
    )


def _memory_is_advisory_or_reflex_only_without_owner_confirmation(
    record: MemoryRecord,
) -> bool:
    if _memory_has_owner_confirmation_source(record):
        return False
    return all(
        item.source_type in ADVISORY_SOURCE_TYPES
        or item.source_type in REFLEX_SOURCE_TYPES
        for item in record.interpretation_sources
    )


def _resolve_confidence(
    *,
    explicit: ConfidenceLabel | None,
    owner_confirmed: bool,
    source_memories: tuple[MemoryRecord, ...],
) -> ConfidenceLabel:
    if explicit is not None:
        resolved = explicit
    else:
        labels = [item.confidence for item in source_memories]
        if ConfidenceLabel.weak in labels:
            resolved = ConfidenceLabel.weak
        elif ConfidenceLabel.medium in labels:
            resolved = ConfidenceLabel.medium
        else:
            resolved = ConfidenceLabel.medium
    if not owner_confirmed and resolved in {ConfidenceLabel.strong, ConfidenceLabel.verified}:
        return ConfidenceLabel.medium
    return resolved


def _resolve_use_policy(
    *,
    explicit: MemoryUsePolicy | None,
    owner_confirmed: bool,
) -> MemoryUsePolicy:
    if explicit is not None:
        policy = explicit
    else:
        policy = MemoryUsePolicy.needs_confirmation
    if policy is MemoryUsePolicy.may_answer and not owner_confirmed:
        raise ValueError("pattern_may_answer_requires_owner_confirmed_build")
    return policy


class MemoryPatternBuilder:
    SERVICE_NAME = SERVICE_NAME

    def __init__(
        self,
        confirmation_service: MemoryConfirmationService | None = None,
        *,
        jsonl_path: str | Path | None = None,
    ) -> None:
        self.confirmation_service = confirmation_service or MemoryConfirmationService()
        self.jsonl_path = Path(jsonl_path) if jsonl_path is not None else None
        self._patterns: dict[str, PatternRecord] = {}

    def build_pattern(
        self,
        source_memory_ids: tuple[str, ...] | list[str],
        pattern_type: str,
        generalized_summary: str,
        *,
        minimum_confirmed_examples: int = DEFAULT_MINIMUM_CONFIRMED_EXAMPLES,
        owner_confirmed: bool = False,
        confidence: ConfidenceLabel | None = None,
        use_policy: MemoryUsePolicy | None = None,
        limitations: tuple[str, ...] | None = None,
    ) -> PatternRecord:
        if not isinstance(generalized_summary, str) or not generalized_summary.strip():
            raise ValueError("generalized_summary_required")
        if not isinstance(pattern_type, str) or not pattern_type.strip():
            raise ValueError("pattern_type_required")
        if minimum_confirmed_examples < 1:
            raise ValueError("invalid_minimum_confirmed_examples")

        normalized_ids = tuple(str(item).strip() for item in source_memory_ids if str(item).strip())
        if len(normalized_ids) < minimum_confirmed_examples:
            raise ValueError("insufficient_confirmed_examples")

        source_memories = self._require_confirmed_source_memories(normalized_ids)
        resolved_use_policy = _resolve_use_policy(
            explicit=use_policy,
            owner_confirmed=owner_confirmed,
        )
        resolved_confidence = _resolve_confidence(
            explicit=confidence,
            owner_confirmed=owner_confirmed,
            source_memories=source_memories,
        )
        owner_confirmation_required = not owner_confirmed
        if resolved_use_policy is MemoryUsePolicy.may_answer:
            if not owner_confirmed:
                raise ValueError("pattern_may_answer_requires_owner_confirmed_build")
            if not all(can_memory_answer(item) for item in source_memories):
                raise ValueError("pattern_may_answer_requires_answerable_source_memories")
            owner_confirmation_required = False

        pattern_id = new_memory_id(
            "pattern",
            f"{pattern_type}|{generalized_summary}|{'|'.join(sorted(normalized_ids))}",
        )
        pattern = PatternRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version=RECORD_VERSION,
            pattern_id=pattern_id,
            pattern_type=pattern_type.strip(),
            source_memory_ids=normalized_ids,
            generalized_summary=generalized_summary.strip(),
            confidence=resolved_confidence,
            minimum_confirmed_examples=minimum_confirmed_examples,
            owner_confirmation_required=owner_confirmation_required,
            use_policy=resolved_use_policy,
            limitations=limitations or ("pattern_not_active_truth_by_default",),
            provenance=_pattern_provenance(pattern_id=pattern_id, owner_confirmed=owner_confirmed),
        )
        errors = validate_pattern_record(pattern)
        if errors:
            raise ValueError("; ".join(errors))

        self._patterns[pattern_id] = pattern
        return pattern

    def get_pattern(self, pattern_id: str) -> PatternRecord | None:
        return self._patterns.get(pattern_id)

    def list_patterns(
        self,
        *,
        pattern_type: str | None = None,
        use_policy: MemoryUsePolicy | None = None,
        owner_confirmation_required: bool | None = None,
    ) -> list[PatternRecord]:
        results = list(self._patterns.values())
        if pattern_type is not None:
            results = [item for item in results if item.pattern_type == pattern_type]
        if use_policy is not None:
            results = [item for item in results if item.use_policy is use_policy]
        if owner_confirmation_required is not None:
            results = [
                item
                for item in results
                if item.owner_confirmation_required is owner_confirmation_required
            ]
        return results

    def pattern_can_answer(self, pattern_id: str) -> bool:
        pattern = self.get_pattern(pattern_id)
        if pattern is None:
            return False
        if pattern.use_policy is not MemoryUsePolicy.may_answer:
            return False
        if pattern.owner_confirmation_required:
            return False
        if validate_pattern_record(pattern):
            return False
        for memory_id in pattern.source_memory_ids:
            memory = self.confirmation_service.get_memory(memory_id)
            if memory is None or not can_memory_answer(memory):
                return False
        return True

    def validate_all(self) -> dict[str, Any]:
        pattern_errors: dict[str, list[str]] = {}
        for pattern in self._patterns.values():
            errors = validate_pattern_record(pattern)
            if errors:
                pattern_errors[pattern.pattern_id] = errors

        confirmation_summary = self.confirmation_service.validate_all()
        memory_errors = confirmation_summary.get("memories", {})
        total_errors = sum(len(items) for items in pattern_errors.values()) + sum(
            len(items) for items in memory_errors.values()
        )
        return {
            "valid": total_errors == 0,
            "total_errors": total_errors,
            "patterns": pattern_errors,
            "confirmation_memories": memory_errors,
            "confirmation_service": confirmation_summary,
        }

    def flush(self) -> None:
        if self.jsonl_path is None:
            return
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            self._serialize_record("pattern_record", pattern)
            for pattern in self._patterns.values()
        ]
        self.jsonl_path.write_text(
            "\n".join(lines) + ("\n" if lines else ""),
            encoding="utf-8",
        )

    def load(self) -> None:
        if self.jsonl_path is None:
            return
        if not self.jsonl_path.is_file():
            return
        self._patterns.clear()
        errors: list[str] = []
        for line_number, line in enumerate(
            self.jsonl_path.read_text(encoding="utf-8").splitlines(),
            start=1,
        ):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"line_{line_number}:invalid_json:{exc.msg}")
                continue
            if payload.get("type") != "pattern_record":
                errors.append(f"line_{line_number}:unknown_record_type:{payload.get('type')!r}")
                continue
            try:
                pattern = _pattern_from_dict(payload)
                record_errors = validate_pattern_record(pattern)
                if record_errors:
                    errors.append(
                        f"line_{line_number}:pattern_record:{pattern.pattern_id}:"
                        + ",".join(record_errors)
                    )
                    continue
                self._patterns[pattern.pattern_id] = pattern
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"line_{line_number}:validation_error:{exc}")
        if errors:
            raise ValueError("; ".join(errors))

    def _require_confirmed_source_memories(
        self,
        source_memory_ids: tuple[str, ...],
    ) -> tuple[MemoryRecord, ...]:
        memories: list[MemoryRecord] = []
        for memory_id in source_memory_ids:
            memory = self.confirmation_service.get_memory(memory_id)
            if memory is None:
                raise ValueError("source_memory_not_found")
            if memory.lifecycle_state is not MemoryLifecycleState.confirmed:
                raise ValueError("source_memory_not_confirmed")
            if memory.lifecycle_state in INACTIVE_MEMORY_LIFECYCLE_STATES:
                raise ValueError("source_memory_not_active")
            if memory.owner_confirmation_status != "confirmed":
                raise ValueError("source_memory_not_owner_confirmed")
            if _is_reflex_only_record(memory):
                raise ValueError("baseline_reflex_only_memory_cannot_form_pattern")
            if _memory_is_advisory_or_reflex_only_without_owner_confirmation(memory):
                raise ValueError("advisory_only_memory_cannot_form_authoritative_pattern")
            if _has_auto_confirm_forbidden_source(memory) and not _memory_has_owner_confirmation_source(
                memory
            ):
                raise ValueError("forbidden_source_memory_cannot_form_pattern")
            memory_errors = validate_memory_record(memory)
            if memory_errors:
                raise ValueError("; ".join(memory_errors))
            memories.append(memory)
        return tuple(memories)

    def _serialize_record(self, record_type: str, record: PatternRecord) -> str:
        payload = {"type": record_type}
        payload.update(_enum_to_value(asdict(record)))
        return json.dumps(payload, sort_keys=True)
