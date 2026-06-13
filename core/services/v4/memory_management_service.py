# =========================================================
# FILE: core/services/v4/memory_management_service.py
# JARVIS v4 - MEMORY MANAGEMENT SERVICE (Stage 2C S2C-M8)
# =========================================================
#
# CONTRACT:
# - Owner-visible inspect/audit/export/archive over loaded Memory OS state
# - Caller supplies observation store and confirmation service; no hidden load
# - Read commands do not create truth; archive is explicit lifecycle change only
# - No deletion, NL inference, phrase tables, or retrieval backends
# - raw_content and private owner statements withheld from default output/export
# =========================================================

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    MemoryLifecycleState,
    MemoryProvenance,
    MemoryRecord,
    MemorySourceType,
    MemoryUsePolicy,
    ObservationRecord,
    TeachingCandidate,
    can_memory_answer,
    teaching_candidate_is_active_memory,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_retrieval_index import memory_is_indexable

SERVICE_NAME = "v4_memory_management_service"
EXPORT_SCHEMA_VERSION = "1.0"
EXPORT_TYPE = "memory_os_audit_snapshot"
CORRECTION_TARGET_MEMORY_ID_PREFIX = "correction_target_memory_id:"
RAW_CONTENT_WITHHELD = "withheld"
OWNER_STATEMENT_WITHHELD = "withheld"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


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


def _lineage_fields(memory: MemoryRecord) -> tuple[str | None, str | None]:
    source_candidate_id: str | None = None
    source_observation_id: str | None = None
    for linked_id in memory.linked_memory_ids:
        if linked_id.startswith("cand-"):
            source_candidate_id = linked_id
        elif linked_id.startswith("obs-"):
            source_observation_id = linked_id
    return source_candidate_id, source_observation_id


def _correction_target_memory_id(candidate: TeachingCandidate) -> str | None:
    for item in candidate.limitations:
        if item.startswith(CORRECTION_TARGET_MEMORY_ID_PREFIX):
            return item[len(CORRECTION_TARGET_MEMORY_ID_PREFIX) :]
    return None


def _archive_provenance(memory: MemoryRecord, reason: str) -> MemoryProvenance:
    prior = memory.provenance
    merged_notes = f"{prior.notes}\narchived_by=owner: {reason}".strip()
    return MemoryProvenance(
        schema_version=prior.schema_version,
        source_type=MemorySourceType.owner_confirmation,
        created_at=_utc_now_iso(),
        created_by="owner",
        source_id=memory.memory_id,
        source_event_id=prior.source_event_id,
        repo_commit=prior.repo_commit,
        evidence_refs=prior.evidence_refs,
        notes=merged_notes,
    )


@dataclass(frozen=True)
class MemoryAuditSummary:
    total_observations: int
    total_candidates: int
    pending_candidates: int
    rejected_candidates: int
    total_memories: int
    confirmed_memories: int
    superseded_memories: int
    archived_memories: int
    rejected_memories: int
    active_recallable_memories: int
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class MemoryInspectResult:
    record_kind: str
    record_id: str
    lifecycle_state: str
    memory_type: str | None
    use_policy: str | None
    confidence: str | None
    content_summary: str
    provenance_source_type: str
    provenance_created_by: str
    source_observation_id: str | None
    source_candidate_id: str | None
    supersedes_memory_id: str | None
    superseded_by_memory_id: str | None
    raw_content_exposed: bool = False


@dataclass(frozen=True)
class CandidateInspectResult:
    record_kind: str
    record_id: str
    status: str
    proposed_memory_type: str
    proposed_use_policy: str
    proposed_content_summary: str
    confidence: str
    provenance_source_type: str
    source_observation_id: str | None
    correction_target_memory_id: str | None
    is_confirmed_truth: bool
    owner_statement_exposed: bool = False


@dataclass(frozen=True)
class CandidateListItem:
    candidate_id: str
    status: str
    proposed_memory_type: str
    proposed_use_policy: str
    proposed_content_summary: str
    confidence: str
    correction_target_memory_id: str | None
    is_confirmed_truth: bool


class MemoryManagementService:
    SERVICE_NAME = SERVICE_NAME

    def __init__(
        self,
        observation_store: MemoryObservationStore,
        confirmation_service: MemoryConfirmationService,
    ) -> None:
        self.observation_store = observation_store
        self.confirmation_service = confirmation_service

    def inspect_memory(self, memory_id: str) -> MemoryInspectResult:
        memory = self.confirmation_service.get_memory(memory_id)
        if memory is None:
            raise ValueError("memory_not_found")
        source_candidate_id, source_observation_id = _lineage_fields(memory)
        return MemoryInspectResult(
            record_kind="memory_record",
            record_id=memory.memory_id,
            lifecycle_state=memory.lifecycle_state.value,
            memory_type=memory.memory_type.value,
            use_policy=memory.use_policy.value,
            confidence=memory.confidence.value,
            content_summary=memory.content_summary,
            provenance_source_type=memory.provenance.source_type.value,
            provenance_created_by=memory.provenance.created_by,
            source_observation_id=source_observation_id,
            source_candidate_id=source_candidate_id,
            supersedes_memory_id=memory.supersedes_memory_id,
            superseded_by_memory_id=memory.superseded_by_memory_id,
            raw_content_exposed=False,
        )

    def list_candidates(self) -> list[CandidateListItem]:
        items: list[CandidateListItem] = []
        for candidate in sorted(
            self.observation_store.list_candidates(),
            key=lambda item: item.candidate_id,
        ):
            items.append(
                CandidateListItem(
                    candidate_id=candidate.candidate_id,
                    status=candidate.status,
                    proposed_memory_type=candidate.proposed_memory_type.value,
                    proposed_use_policy=candidate.proposed_use_policy.value,
                    proposed_content_summary=candidate.proposed_content_summary,
                    confidence=candidate.confidence.value,
                    correction_target_memory_id=_correction_target_memory_id(candidate),
                    is_confirmed_truth=teaching_candidate_is_active_memory(candidate),
                )
            )
        return items

    def inspect_candidate(self, candidate_id: str) -> CandidateInspectResult:
        candidate = self.observation_store.get_candidate(candidate_id)
        if candidate is None:
            raise ValueError("candidate_not_found")
        return CandidateInspectResult(
            record_kind="teaching_candidate",
            record_id=candidate.candidate_id,
            status=candidate.status,
            proposed_memory_type=candidate.proposed_memory_type.value,
            proposed_use_policy=candidate.proposed_use_policy.value,
            proposed_content_summary=candidate.proposed_content_summary,
            confidence=candidate.confidence.value,
            provenance_source_type=candidate.provenance.source_type.value,
            source_observation_id=candidate.source_observation_id,
            correction_target_memory_id=_correction_target_memory_id(candidate),
            is_confirmed_truth=teaching_candidate_is_active_memory(candidate),
            owner_statement_exposed=False,
        )

    def audit(self) -> MemoryAuditSummary:
        observations = self.observation_store.list_observations()
        candidates = self.observation_store.list_candidates()
        memories = self.confirmation_service.list_memories()

        pending_candidates = sum(1 for item in candidates if item.status == "pending")
        rejected_candidates = sum(1 for item in candidates if item.status == "rejected")

        confirmed_memories = sum(
            1 for item in memories if item.lifecycle_state is MemoryLifecycleState.confirmed
        )
        superseded_memories = sum(
            1 for item in memories if item.lifecycle_state is MemoryLifecycleState.superseded
        )
        archived_memories = sum(
            1 for item in memories if item.lifecycle_state is MemoryLifecycleState.archived
        )
        rejected_memories = sum(
            1 for item in memories if item.lifecycle_state is MemoryLifecycleState.rejected
        )

        active_recallable = 0
        for memory in memories:
            indexable, _reason = memory_is_indexable(memory)
            if indexable and can_memory_answer(memory):
                active_recallable += 1

        warnings: list[str] = []
        if pending_candidates and not confirmed_memories:
            warnings.append("pending_candidates_without_confirmed_memories")

        return MemoryAuditSummary(
            total_observations=len(observations),
            total_candidates=len(candidates),
            pending_candidates=pending_candidates,
            rejected_candidates=rejected_candidates,
            total_memories=len(memories),
            confirmed_memories=confirmed_memories,
            superseded_memories=superseded_memories,
            archived_memories=archived_memories,
            rejected_memories=rejected_memories,
            active_recallable_memories=active_recallable,
            warnings=tuple(warnings),
        )

    def export_snapshot(self, output_path: str | Path) -> Path:
        path = Path(output_path)
        audit = self.audit()
        payload: dict[str, Any] = {
            "schema_version": EXPORT_SCHEMA_VERSION,
            "export_type": EXPORT_TYPE,
            "exported_at": _utc_now_iso(),
            "audit": _enum_to_value(asdict(audit)),
            "observations": [
                self._export_observation(record)
                for record in sorted(
                    self.observation_store.list_observations(),
                    key=lambda item: item.observation_id,
                )
            ],
            "candidates": [
                self._export_candidate(record)
                for record in sorted(
                    self.observation_store.list_candidates(),
                    key=lambda item: item.candidate_id,
                )
            ],
            "memories": [
                self._export_memory(record)
                for record in sorted(
                    self.confirmation_service.list_memories(),
                    key=lambda item: item.memory_id,
                )
            ],
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return path

    def archive_memory(self, memory_id: str, reason: str) -> MemoryRecord:
        normalized_reason = str(reason).strip()
        if not normalized_reason:
            raise ValueError("missing_archive_reason")

        memory = self.confirmation_service.get_memory(memory_id)
        if memory is None:
            raise ValueError("memory_not_found")
        if memory.lifecycle_state is MemoryLifecycleState.archived:
            raise ValueError("memory_already_archived")
        if memory.lifecycle_state is MemoryLifecycleState.superseded:
            raise ValueError("superseded_memory_cannot_archive")

        archived = MemoryRecord(
            schema_version=memory.schema_version,
            record_version=memory.record_version,
            memory_id=memory.memory_id,
            memory_type=memory.memory_type,
            lifecycle_state=MemoryLifecycleState.archived,
            content_summary=memory.content_summary,
            owner_confirmation_status=memory.owner_confirmation_status,
            confidence=memory.confidence,
            use_policy=MemoryUsePolicy.blocked,
            interpretation_sources=memory.interpretation_sources,
            linked_memory_ids=memory.linked_memory_ids,
            provenance=_archive_provenance(memory, normalized_reason),
            raw_content=memory.raw_content,
            normalized_content=memory.normalized_content,
            source_event_id=memory.source_event_id,
            supersedes_memory_id=memory.supersedes_memory_id,
            superseded_by_memory_id=memory.superseded_by_memory_id,
            risk_hint=memory.risk_hint,
            sensitivity_hint=memory.sensitivity_hint,
            valid_from=memory.valid_from,
            valid_until=memory.valid_until,
        )
        self.confirmation_service._memories[memory_id] = archived
        return archived

    def _export_observation(self, record: ObservationRecord) -> dict[str, Any]:
        return {
            "observation_id": record.observation_id,
            "context": record.context,
            "observed_at": record.observed_at,
            "input_channel": record.input_channel,
            "candidate_memory_ids": list(record.candidate_memory_ids),
            "provenance_source_type": record.provenance.source_type.value,
            "raw_input": RAW_CONTENT_WITHHELD,
        }

    def _export_candidate(self, candidate: TeachingCandidate) -> dict[str, Any]:
        return {
            "candidate_id": candidate.candidate_id,
            "status": candidate.status,
            "proposed_memory_type": candidate.proposed_memory_type.value,
            "proposed_use_policy": candidate.proposed_use_policy.value,
            "proposed_content_summary": candidate.proposed_content_summary,
            "confidence": candidate.confidence.value,
            "source_observation_id": candidate.source_observation_id,
            "correction_target_memory_id": _correction_target_memory_id(candidate),
            "is_confirmed_truth": teaching_candidate_is_active_memory(candidate),
            "owner_statement": OWNER_STATEMENT_WITHHELD,
        }

    def _export_memory(self, memory: MemoryRecord) -> dict[str, Any]:
        source_candidate_id, source_observation_id = _lineage_fields(memory)
        return {
            "memory_id": memory.memory_id,
            "memory_type": memory.memory_type.value,
            "lifecycle_state": memory.lifecycle_state.value,
            "use_policy": memory.use_policy.value,
            "confidence": memory.confidence.value,
            "content_summary": memory.content_summary,
            "owner_confirmation_status": memory.owner_confirmation_status,
            "provenance_source_type": memory.provenance.source_type.value,
            "source_candidate_id": source_candidate_id,
            "source_observation_id": source_observation_id,
            "supersedes_memory_id": memory.supersedes_memory_id,
            "superseded_by_memory_id": memory.superseded_by_memory_id,
            "raw_content": RAW_CONTENT_WITHHELD,
        }


__all__ = [
    "CandidateInspectResult",
    "CandidateListItem",
    "EXPORT_SCHEMA_VERSION",
    "EXPORT_TYPE",
    "MemoryAuditSummary",
    "MemoryInspectResult",
    "MemoryManagementService",
    "OWNER_STATEMENT_WITHHELD",
    "RAW_CONTENT_WITHHELD",
    "SERVICE_NAME",
]
