# =========================================================
# FILE: core/services/v4/memory_observation_store.py
# JARVIS v4 - MEMORY OBSERVATION STORE (Stage 2A S2-M2)
# =========================================================
#
# CONTRACT:
# - Record raw interaction observations and owner teaching candidates
# - Observations and candidates are not truth; no promotion to active memory
# - Uses S2-M1 memory organization contracts and validators only
# - In-memory default; optional JSONL persistence via injected path
# - No NL inference, phrase tables, pattern-table meaning, or runtime shell imports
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
    ConfidenceLabel,
    InterpretationAuthority,
    InterpretationSource,
    MemoryProvenance,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    ObservationRecord,
    TeachingCandidate,
    TEACHING_CANDIDATE_STATUSES,
    classify_blank_brain_source,
    new_memory_id,
    observation_can_answer,
    teaching_candidate_is_active_memory,
    validate_observation_record,
    validate_teaching_candidate,
)

SERVICE_NAME = "v4_memory_observation_store"
RECORD_VERSION = "1"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _default_provenance(
    *,
    source_type: MemorySourceType,
    source_event_id: str | None = None,
    notes: str = "",
) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=_utc_now_iso(),
        created_by=SERVICE_NAME,
        source_event_id=source_event_id,
        notes=notes,
    )


def _default_interpretation_source(
    source_type: MemorySourceType = MemorySourceType.system_observation,
) -> InterpretationSource:
    return InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        authority=classify_blank_brain_source(source_type),
        confidence=ConfidenceLabel.unknown,
        learned=False,
        verified=False,
        limitations=("observation_not_truth",),
        provenance=_default_provenance(source_type=source_type),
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


def _observation_from_dict(payload: dict) -> ObservationRecord:
    return ObservationRecord(
        schema_version=payload["schema_version"],
        record_version=payload["record_version"],
        observation_id=payload["observation_id"],
        raw_input=payload["raw_input"],
        context=payload["context"],
        observed_at=payload["observed_at"],
        input_channel=payload["input_channel"],
        interpretation_sources=tuple(
            _interpretation_source_from_dict(item)
            for item in payload["interpretation_sources"]
        ),
        candidate_memory_ids=tuple(payload.get("candidate_memory_ids") or ()),
        provenance=_provenance_from_dict(payload["provenance"]),
        normalized_input=payload.get("normalized_input"),
        system_response_summary=payload.get("system_response_summary"),
    )


def _candidate_from_dict(payload: dict) -> TeachingCandidate:
    return TeachingCandidate(
        schema_version=payload["schema_version"],
        record_version=payload["record_version"],
        candidate_id=payload["candidate_id"],
        proposed_memory_type=MemoryType(payload["proposed_memory_type"]),
        proposed_content_summary=payload["proposed_content_summary"],
        proposed_use_policy=MemoryUsePolicy(payload["proposed_use_policy"]),
        owner_statement=payload["owner_statement"],
        status=payload["status"],
        confidence=ConfidenceLabel(payload["confidence"]),
        limitations=tuple(payload.get("limitations") or ()),
        provenance=_provenance_from_dict(payload["provenance"]),
        source_observation_id=payload.get("source_observation_id"),
    )


class MemoryObservationStore:
    SERVICE_NAME = SERVICE_NAME

    def __init__(self, *, jsonl_path: str | Path | None = None) -> None:
        self.jsonl_path = Path(jsonl_path) if jsonl_path is not None else None
        self._observations: dict[str, ObservationRecord] = {}
        self._candidates: dict[str, TeachingCandidate] = {}

    def record_observation(
        self,
        raw_input: str,
        context: str,
        input_channel: str,
        *,
        interpretation_sources: tuple[InterpretationSource, ...] | None = None,
        system_response_summary: str | None = None,
        observed_at: str | None = None,
        normalized_input: str | None = None,
        source_event_id: str | None = None,
    ) -> ObservationRecord:
        timestamp = observed_at or _utc_now_iso()
        sources = interpretation_sources or (_default_interpretation_source(),)
        observation_id = new_memory_id(
            "obs",
            f"{raw_input}|{context}|{input_channel}|{timestamp}",
        )
        record = ObservationRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version=RECORD_VERSION,
            observation_id=observation_id,
            raw_input=raw_input,
            normalized_input=normalized_input,
            context=context,
            observed_at=timestamp,
            input_channel=input_channel,
            interpretation_sources=sources,
            system_response_summary=system_response_summary,
            candidate_memory_ids=(),
            provenance=_default_provenance(
                source_type=MemorySourceType.system_observation,
                source_event_id=source_event_id,
            ),
        )
        self._observations[observation_id] = record
        return record

    def create_teaching_candidate(
        self,
        owner_statement: str,
        proposed_memory_type: MemoryType,
        proposed_content_summary: str,
        proposed_use_policy: MemoryUsePolicy,
        *,
        source_observation_id: str | None = None,
        confidence: ConfidenceLabel = ConfidenceLabel.unknown,
        limitations: tuple[str, ...] | None = None,
        source_event_id: str | None = None,
    ) -> TeachingCandidate:
        candidate_id = new_memory_id(
            "cand",
            f"{owner_statement}|{proposed_memory_type.value}|{proposed_content_summary}",
        )
        candidate = TeachingCandidate(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version=RECORD_VERSION,
            candidate_id=candidate_id,
            proposed_memory_type=proposed_memory_type,
            proposed_content_summary=proposed_content_summary,
            proposed_use_policy=proposed_use_policy,
            owner_statement=owner_statement,
            status="pending",
            confidence=confidence,
            limitations=limitations or ("teaching_candidate_not_truth",),
            provenance=_default_provenance(
                source_type=MemorySourceType.owner_input,
                source_event_id=source_event_id,
            ),
            source_observation_id=source_observation_id,
        )
        self._candidates[candidate_id] = candidate
        if source_observation_id is not None:
            self._link_candidate_to_observation(source_observation_id, candidate_id)
        return candidate

    def get_observation(self, observation_id: str) -> ObservationRecord | None:
        return self._observations.get(observation_id)

    def get_candidate(self, candidate_id: str) -> TeachingCandidate | None:
        return self._candidates.get(candidate_id)

    def list_observations(self) -> list[ObservationRecord]:
        return list(self._observations.values())

    def list_candidates(
        self,
        *,
        status: str | None = None,
        proposed_memory_type: MemoryType | None = None,
        source_observation_id: str | None = None,
    ) -> list[TeachingCandidate]:
        results = list(self._candidates.values())
        if status is not None:
            results = [item for item in results if item.status == status]
        if proposed_memory_type is not None:
            results = [
                item
                for item in results
                if item.proposed_memory_type is proposed_memory_type
            ]
        if source_observation_id is not None:
            results = [
                item
                for item in results
                if item.source_observation_id == source_observation_id
            ]
        return results

    def mark_candidate_status(
        self,
        candidate_id: str,
        status: str,
        *,
        note: str | None = None,
    ) -> TeachingCandidate:
        if status not in TEACHING_CANDIDATE_STATUSES:
            raise ValueError("invalid_teaching_candidate_status")
        candidate = self._candidates.get(candidate_id)
        if candidate is None:
            raise ValueError("candidate_not_found")
        provenance = candidate.provenance
        if note:
            merged_notes = f"{provenance.notes}\n{note}".strip()
            provenance = MemoryProvenance(
                schema_version=provenance.schema_version,
                source_type=provenance.source_type,
                created_at=provenance.created_at,
                created_by=provenance.created_by,
                source_id=provenance.source_id,
                source_event_id=provenance.source_event_id,
                repo_commit=provenance.repo_commit,
                evidence_refs=provenance.evidence_refs,
                notes=merged_notes,
            )
        updated = TeachingCandidate(
            schema_version=candidate.schema_version,
            record_version=candidate.record_version,
            candidate_id=candidate.candidate_id,
            proposed_memory_type=candidate.proposed_memory_type,
            proposed_content_summary=candidate.proposed_content_summary,
            proposed_use_policy=candidate.proposed_use_policy,
            owner_statement=candidate.owner_statement,
            status=status,
            confidence=candidate.confidence,
            limitations=candidate.limitations,
            provenance=provenance,
            source_observation_id=candidate.source_observation_id,
        )
        self._candidates[candidate_id] = updated
        return updated

    def validate_all(self) -> dict[str, Any]:
        observation_errors: dict[str, list[str]] = {}
        candidate_errors: dict[str, list[str]] = {}

        for record in self._observations.values():
            errors = validate_observation_record(record)
            if errors:
                observation_errors[record.observation_id] = errors

        for candidate in self._candidates.values():
            errors = validate_teaching_candidate(candidate)
            if errors:
                candidate_errors[candidate.candidate_id] = errors

        total_errors = sum(len(items) for items in observation_errors.values()) + sum(
            len(items) for items in candidate_errors.values()
        )
        return {
            "valid": total_errors == 0,
            "total_errors": total_errors,
            "observations": observation_errors,
            "candidates": candidate_errors,
        }

    def flush(self) -> None:
        if self.jsonl_path is None:
            return
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        lines: list[str] = []
        for record in self._observations.values():
            lines.append(self._serialize_record("observation", record))
        for candidate in self._candidates.values():
            lines.append(self._serialize_record("teaching_candidate", candidate))
        self.jsonl_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    def load(self) -> None:
        if self.jsonl_path is None:
            return
        if not self.jsonl_path.is_file():
            return
        self._observations.clear()
        self._candidates.clear()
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
            try:
                if record_type == "observation":
                    record = _observation_from_dict(payload)
                    record_errors = validate_observation_record(record)
                    if record_errors:
                        errors.append(
                            f"line_{line_number}:observation:{record.observation_id}:"
                            + ",".join(record_errors)
                        )
                        continue
                    self._observations[record.observation_id] = record
                elif record_type == "teaching_candidate":
                    candidate = _candidate_from_dict(payload)
                    candidate_errors = validate_teaching_candidate(candidate)
                    if candidate_errors:
                        errors.append(
                            f"line_{line_number}:teaching_candidate:{candidate.candidate_id}:"
                            + ",".join(candidate_errors)
                        )
                        continue
                    self._candidates[candidate.candidate_id] = candidate
                elif record_type == "memory_record":
                    # Unified Memory OS JSONL may include confirmed memories for reload
                    # by MemoryConfirmationService; skip here without error.
                    continue
                else:
                    errors.append(f"line_{line_number}:unknown_record_type:{record_type!r}")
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
        self._observations.clear()
        self._candidates.clear()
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
            try:
                if record_type == "observation":
                    record = _observation_from_dict(payload)
                    record_errors = validate_observation_record(record)
                    if record_errors:
                        warnings.append(
                            f"line_{line_number}:observation:{record.observation_id}:"
                            + ",".join(record_errors)
                        )
                        continue
                    self._observations[record.observation_id] = record
                elif record_type == "teaching_candidate":
                    candidate = _candidate_from_dict(payload)
                    candidate_errors = validate_teaching_candidate(candidate)
                    if candidate_errors:
                        warnings.append(
                            f"line_{line_number}:teaching_candidate:{candidate.candidate_id}:"
                            + ",".join(candidate_errors)
                        )
                        continue
                    self._candidates[candidate.candidate_id] = candidate
                elif record_type == "memory_record":
                    continue
                else:
                    warnings.append(f"line_{line_number}:unknown_record_type:{record_type!r}")
            except (KeyError, TypeError, ValueError) as exc:
                warnings.append(f"line_{line_number}:validation_error:{exc}")
        return warnings

    def observation_can_answer(self, observation_id: str) -> bool:
        record = self.get_observation(observation_id)
        if record is None:
            return False
        return observation_can_answer(record)

    def candidate_is_active_memory(self, candidate_id: str) -> bool:
        candidate = self.get_candidate(candidate_id)
        if candidate is None:
            return False
        return teaching_candidate_is_active_memory(candidate)

    def _link_candidate_to_observation(
        self,
        observation_id: str,
        candidate_id: str,
    ) -> None:
        observation = self._observations.get(observation_id)
        if observation is None:
            return
        linked_ids = observation.candidate_memory_ids
        if candidate_id in linked_ids:
            return
        updated = ObservationRecord(
            schema_version=observation.schema_version,
            record_version=observation.record_version,
            observation_id=observation.observation_id,
            raw_input=observation.raw_input,
            normalized_input=observation.normalized_input,
            context=observation.context,
            observed_at=observation.observed_at,
            input_channel=observation.input_channel,
            interpretation_sources=observation.interpretation_sources,
            system_response_summary=observation.system_response_summary,
            candidate_memory_ids=linked_ids + (candidate_id,),
            provenance=observation.provenance,
        )
        self._observations[observation_id] = updated

    def _serialize_record(self, record_type: str, record: ObservationRecord | TeachingCandidate) -> str:
        payload = {"type": record_type}
        payload.update(_enum_to_value(asdict(record)))
        return json.dumps(payload, sort_keys=True)
