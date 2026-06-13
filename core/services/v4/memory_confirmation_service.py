# =========================================================
# FILE: core/services/v4/memory_confirmation_service.py
# JARVIS v4 - MEMORY CONFIRMATION SERVICE (Stage 2A S2-M3)
# =========================================================
#
# CONTRACT:
# - Promote owner-confirmed teaching candidates into MemoryRecord objects
# - Consumes S2-M2 MemoryObservationStore; validates with S2-M1 contracts
# - Explicit confirmation/rejection/supersession only; no NL inference
# - In-memory default; optional JSONL persistence via injected path
# - Does not wire confirmed memory into runtime shell behavior
# =========================================================

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    REFLEX_SOURCE_TYPES,
    ConfidenceLabel,
    InterpretationAuthority,
    InterpretationSource,
    MemoryLifecycleState,
    MemoryProvenance,
    MemoryRecord,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    TeachingCandidate,
    can_memory_answer,
    classify_blank_brain_source,
    new_memory_id,
    teaching_candidate_is_active_memory,
    validate_memory_record,
)
from core.services.v4.memory_observation_store import MemoryObservationStore

SERVICE_NAME = "v4_memory_confirmation_service"
RECORD_VERSION = "1"
CONFIRMABLE_CANDIDATE_STATUSES = frozenset({"pending", "accepted"})


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _confirmation_provenance(
    *,
    candidate_id: str,
    confirmed_by: str,
    confirmation_note: str | None = None,
    source_event_id: str | None = None,
) -> MemoryProvenance:
    notes = confirmation_note or ""
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=MemorySourceType.owner_confirmation,
        created_at=_utc_now_iso(),
        created_by=confirmed_by,
        source_id=candidate_id,
        source_event_id=source_event_id,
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


def _interpretation_source_from_dict(payload: dict) -> InterpretationSource:
    return InterpretationSource(
        schema_version=payload["schema_version"],
        source_type=MemorySourceType(payload["source_type"]),
        authority=InterpretationAuthority(payload["authority"]),
        confidence=ConfidenceLabel(payload["confidence"]),
        learned=bool(payload["learned"]),
        verified=bool(payload["verified"]),
        limitations=tuple(payload.get("limitations") or ()),
        provenance=_provenance_from_dict(payload["provenance"]),
    )


def _memory_record_from_dict(payload: dict) -> MemoryRecord:
    return MemoryRecord(
        schema_version=payload["schema_version"],
        record_version=payload["record_version"],
        memory_id=payload["memory_id"],
        memory_type=MemoryType(payload["memory_type"]),
        lifecycle_state=MemoryLifecycleState(payload["lifecycle_state"]),
        content_summary=payload["content_summary"],
        owner_confirmation_status=payload["owner_confirmation_status"],
        confidence=ConfidenceLabel(payload["confidence"]),
        use_policy=MemoryUsePolicy(payload["use_policy"]),
        interpretation_sources=tuple(
            _interpretation_source_from_dict(item)
            for item in payload["interpretation_sources"]
        ),
        linked_memory_ids=tuple(payload.get("linked_memory_ids") or ()),
        provenance=_provenance_from_dict(payload["provenance"]),
        raw_content=payload.get("raw_content"),
        normalized_content=payload.get("normalized_content"),
        source_event_id=payload.get("source_event_id"),
        supersedes_memory_id=payload.get("supersedes_memory_id"),
        superseded_by_memory_id=payload.get("superseded_by_memory_id"),
        risk_hint=payload.get("risk_hint"),
        sensitivity_hint=payload.get("sensitivity_hint"),
        valid_from=payload.get("valid_from"),
        valid_until=payload.get("valid_until"),
    )


def _resolve_confidence(
    candidate: TeachingCandidate,
    explicit: ConfidenceLabel | None,
) -> ConfidenceLabel:
    if explicit is not None:
        return explicit
    if candidate.confidence in {
        ConfidenceLabel.medium,
        ConfidenceLabel.strong,
        ConfidenceLabel.verified,
    }:
        return candidate.confidence
    return ConfidenceLabel.medium


def _resolve_use_policy(
    candidate: TeachingCandidate,
    explicit: MemoryUsePolicy | None,
) -> MemoryUsePolicy:
    return explicit or candidate.proposed_use_policy


def _observation_lineage_is_baseline_reflex_only(
    observation_store: MemoryObservationStore,
    candidate: TeachingCandidate,
) -> bool:
    if candidate.source_observation_id is None:
        return False
    observation = observation_store.get_observation(candidate.source_observation_id)
    if observation is None:
        return False
    if not observation.interpretation_sources:
        return False
    return all(
        item.source_type in REFLEX_SOURCE_TYPES
        for item in observation.interpretation_sources
    )


def _build_interpretation_sources(
    candidate: TeachingCandidate,
    *,
    confidence: ConfidenceLabel,
    confirmed_by: str,
    confirmation_note: str | None,
    limitations: tuple[str, ...] | None = None,
) -> tuple[InterpretationSource, ...]:
    resolved_limitations = limitations if limitations is not None else candidate.limitations
    confirmation_prov = _confirmation_provenance(
        candidate_id=candidate.candidate_id,
        confirmed_by=confirmed_by,
        confirmation_note=confirmation_note,
        source_event_id=candidate.provenance.source_event_id,
    )
    owner_confirmation = InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=MemorySourceType.owner_confirmation,
        authority=InterpretationAuthority.authoritative,
        confidence=confidence,
        learned=True,
        verified=True,
        limitations=resolved_limitations + ("owner_confirmed",),
        provenance=confirmation_prov,
    )
    owner_input = InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=MemorySourceType.owner_input,
        authority=classify_blank_brain_source(MemorySourceType.owner_input),
        confidence=candidate.confidence,
        learned=True,
        verified=False,
        limitations=resolved_limitations,
        provenance=candidate.provenance,
    )
    return (owner_confirmation, owner_input)


def _build_memory_record(
    candidate: TeachingCandidate,
    *,
    confirmed_by: str,
    confirmation_note: str | None,
    confidence: ConfidenceLabel | None,
    use_policy: MemoryUsePolicy | None,
    supersedes_memory_id: str | None = None,
) -> MemoryRecord:
    resolved_confidence = _resolve_confidence(candidate, confidence)
    resolved_use_policy = _resolve_use_policy(candidate, use_policy)

    limitations = candidate.limitations
    sensitivity_hint = None
    if candidate.proposed_memory_type is MemoryType.social_norm:
        sensitivity_hint = "context_bound:owner_taught_norm"
        if not any("context_bound" in item.lower() for item in limitations):
            limitations = limitations + ("context_bound:owner_taught_only",)

    interpretation_sources = _build_interpretation_sources(
        candidate,
        confidence=resolved_confidence,
        confirmed_by=confirmed_by,
        confirmation_note=confirmation_note,
        limitations=limitations,
    )
    linked_ids: list[str] = [candidate.candidate_id]
    if candidate.source_observation_id:
        linked_ids.append(candidate.source_observation_id)

    memory_id = new_memory_id(
        "mem",
        f"{candidate.candidate_id}|{confirmed_by}|{candidate.proposed_content_summary}",
    )
    provenance = _confirmation_provenance(
        candidate_id=candidate.candidate_id,
        confirmed_by=confirmed_by,
        confirmation_note=confirmation_note,
        source_event_id=candidate.provenance.source_event_id,
    )
    return MemoryRecord(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        record_version=RECORD_VERSION,
        memory_id=memory_id,
        memory_type=candidate.proposed_memory_type,
        lifecycle_state=MemoryLifecycleState.confirmed,
        content_summary=candidate.proposed_content_summary,
        owner_confirmation_status="confirmed",
        confidence=resolved_confidence,
        use_policy=resolved_use_policy,
        interpretation_sources=interpretation_sources,
        linked_memory_ids=tuple(linked_ids),
        provenance=provenance,
        raw_content=candidate.owner_statement,
        source_event_id=candidate.provenance.source_event_id,
        supersedes_memory_id=supersedes_memory_id,
        sensitivity_hint=sensitivity_hint,
    )


class MemoryConfirmationService:
    SERVICE_NAME = SERVICE_NAME

    def __init__(
        self,
        observation_store: MemoryObservationStore | None = None,
        *,
        jsonl_path: str | Path | None = None,
    ) -> None:
        self.observation_store = observation_store or MemoryObservationStore()
        self.jsonl_path = Path(jsonl_path) if jsonl_path is not None else None
        self._memories: dict[str, MemoryRecord] = {}

    def confirm_candidate(
        self,
        candidate_id: str,
        *,
        confirmed_by: str = "owner",
        confirmation_note: str | None = None,
        confidence: ConfidenceLabel | None = None,
        use_policy: MemoryUsePolicy | None = None,
    ) -> MemoryRecord:
        candidate = self._require_candidate(candidate_id)
        if candidate.status not in CONFIRMABLE_CANDIDATE_STATUSES:
            if candidate.status == "needs_clarification":
                raise ValueError("needs_clarification_candidate_cannot_confirm")
            if candidate.status == "rejected":
                raise ValueError("rejected_candidate_cannot_confirm")
            raise ValueError("candidate_not_confirmable")

        if _observation_lineage_is_baseline_reflex_only(self.observation_store, candidate):
            raise ValueError("baseline_reflex_only_lineage_cannot_confirm")

        memory = _build_memory_record(
            candidate,
            confirmed_by=confirmed_by,
            confirmation_note=confirmation_note,
            confidence=confidence,
            use_policy=use_policy,
        )
        errors = validate_memory_record(memory)
        if errors:
            raise ValueError("; ".join(errors))

        self._memories[memory.memory_id] = memory
        self.observation_store.mark_candidate_status(
            candidate_id,
            "accepted",
            note=confirmation_note,
        )
        return memory

    def reject_candidate(
        self,
        candidate_id: str,
        *,
        rejected_by: str = "owner",
        reason: str | None = None,
    ) -> TeachingCandidate:
        self._require_candidate(candidate_id)
        note = reason
        if note:
            note = f"rejected_by={rejected_by}: {note}"
        elif rejected_by:
            note = f"rejected_by={rejected_by}"
        return self.observation_store.mark_candidate_status(
            candidate_id,
            "rejected",
            note=note,
        )

    def supersede_memory(
        self,
        old_memory_id: str,
        candidate_id: str,
        *,
        confirmed_by: str = "owner",
        confirmation_note: str | None = None,
    ) -> MemoryRecord:
        old_memory = self._require_memory(old_memory_id)
        if old_memory.lifecycle_state is MemoryLifecycleState.superseded:
            raise ValueError("memory_already_superseded")

        new_memory = _build_memory_record(
            self._require_candidate(candidate_id),
            confirmed_by=confirmed_by,
            confirmation_note=confirmation_note,
            confidence=None,
            use_policy=None,
            supersedes_memory_id=old_memory_id,
        )
        errors = validate_memory_record(new_memory)
        if errors:
            raise ValueError("; ".join(errors))

        candidate = self._require_candidate(candidate_id)
        if candidate.status not in CONFIRMABLE_CANDIDATE_STATUSES:
            raise ValueError("candidate_not_confirmable")
        if _observation_lineage_is_baseline_reflex_only(self.observation_store, candidate):
            raise ValueError("baseline_reflex_only_lineage_cannot_confirm")

        superseded_old = MemoryRecord(
            schema_version=old_memory.schema_version,
            record_version=old_memory.record_version,
            memory_id=old_memory.memory_id,
            memory_type=old_memory.memory_type,
            lifecycle_state=MemoryLifecycleState.superseded,
            content_summary=old_memory.content_summary,
            owner_confirmation_status=old_memory.owner_confirmation_status,
            confidence=old_memory.confidence,
            use_policy=MemoryUsePolicy.blocked,
            interpretation_sources=old_memory.interpretation_sources,
            linked_memory_ids=old_memory.linked_memory_ids,
            provenance=old_memory.provenance,
            raw_content=old_memory.raw_content,
            normalized_content=old_memory.normalized_content,
            source_event_id=old_memory.source_event_id,
            supersedes_memory_id=old_memory.supersedes_memory_id,
            superseded_by_memory_id=new_memory.memory_id,
            risk_hint=old_memory.risk_hint,
            sensitivity_hint=old_memory.sensitivity_hint,
            valid_from=old_memory.valid_from,
            valid_until=old_memory.valid_until,
        )
        self._memories[old_memory_id] = superseded_old
        self._memories[new_memory.memory_id] = new_memory
        self.observation_store.mark_candidate_status(
            candidate_id,
            "accepted",
            note=confirmation_note,
        )
        return new_memory

    def get_memory(self, memory_id: str) -> MemoryRecord | None:
        return self._memories.get(memory_id)

    def list_memories(
        self,
        *,
        memory_type: MemoryType | None = None,
        lifecycle_state: MemoryLifecycleState | None = None,
        use_policy: MemoryUsePolicy | None = None,
    ) -> list[MemoryRecord]:
        results = list(self._memories.values())
        if memory_type is not None:
            results = [item for item in results if item.memory_type is memory_type]
        if lifecycle_state is not None:
            results = [item for item in results if item.lifecycle_state is lifecycle_state]
        if use_policy is not None:
            results = [item for item in results if item.use_policy is use_policy]
        return results

    def can_answer(self, memory_id: str) -> bool:
        memory = self.get_memory(memory_id)
        if memory is None:
            return False
        return can_memory_answer(memory)

    def validate_all(self) -> dict[str, Any]:
        memory_errors: dict[str, list[str]] = {}
        for memory in self._memories.values():
            errors = validate_memory_record(memory)
            if errors:
                memory_errors[memory.memory_id] = errors

        store_summary = self.observation_store.validate_all()
        total_errors = sum(len(items) for items in memory_errors.values()) + store_summary[
            "total_errors"
        ]
        return {
            "valid": total_errors == 0,
            "total_errors": total_errors,
            "memories": memory_errors,
            "observation_store": store_summary,
        }

    def flush(self) -> None:
        if self.jsonl_path is None:
            return
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            self._serialize_record("memory_record", memory)
            for memory in self._memories.values()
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
        self._memories.clear()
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
            record_type = payload.get("type")
            if record_type in {"observation", "teaching_candidate"}:
                # Unified Memory OS JSONL includes observation/candidate rows owned by
                # MemoryObservationStore; skip here without error.
                continue
            if record_type != "memory_record":
                errors.append(f"line_{line_number}:unknown_record_type:{record_type!r}")
                continue
            try:
                memory = _memory_record_from_dict(payload)
                record_errors = validate_memory_record(memory)
                if record_errors:
                    errors.append(
                        f"line_{line_number}:memory_record:{memory.memory_id}:"
                        + ",".join(record_errors)
                    )
                    continue
                self._memories[memory.memory_id] = memory
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"line_{line_number}:validation_error:{exc}")
        if errors:
            raise ValueError("; ".join(errors))

    def load_lenient(self) -> list[str]:
        """Load JSONL rows; skip invalid or foreign rows without raising."""
        if self.jsonl_path is None:
            return []
        if not self.jsonl_path.is_file():
            return []
        self._memories.clear()
        warnings: list[str] = []
        for line_number, line in enumerate(
            self.jsonl_path.read_text(encoding="utf-8").splitlines(),
            start=1,
        ):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                warnings.append(f"line_{line_number}:invalid_json:{exc.msg}")
                continue
            record_type = payload.get("type")
            if record_type in {"observation", "teaching_candidate"}:
                continue
            if record_type != "memory_record":
                warnings.append(f"line_{line_number}:unknown_record_type:{record_type!r}")
                continue
            try:
                memory = _memory_record_from_dict(payload)
                record_errors = validate_memory_record(memory)
                if record_errors:
                    warnings.append(
                        f"line_{line_number}:memory_record:{memory.memory_id}:"
                        + ",".join(record_errors)
                    )
                    continue
                self._memories[memory.memory_id] = memory
            except (KeyError, TypeError, ValueError) as exc:
                warnings.append(f"line_{line_number}:validation_error:{exc}")
        return warnings

    def _require_candidate(self, candidate_id: str) -> TeachingCandidate:
        candidate = self.observation_store.get_candidate(candidate_id)
        if candidate is None:
            raise ValueError("candidate_not_found")
        return candidate

    def _require_memory(self, memory_id: str) -> MemoryRecord:
        memory = self._memories.get(memory_id)
        if memory is None:
            raise ValueError("memory_not_found")
        return memory

    def _serialize_record(self, record_type: str, record: MemoryRecord) -> str:
        payload = {"type": record_type}
        payload.update(_enum_to_value(asdict(record)))
        return json.dumps(payload, sort_keys=True)
