# =========================================================
# FILE: core/services/v4/memory_retrieval_index.py
# JARVIS v4 - CONFIRMED MEMORY RETRIEVAL INDEX (Stage 2C S2C-M3)
# =========================================================
#
# CONTRACT:
# - Deterministic in-memory index over confirmed MemoryRecord objects only
# - Caller supplies records explicitly; no hidden store load or persistence
# - Ranks retrieval candidates using safe metadata and lexical token overlap
# - Does not answer, generate text, or decide truth authority
# - No embeddings, vector DB, RAG, graph retrieval, phrase tables, or regex NL
# =========================================================

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from core.contracts.v4.memory_organization import (
    ADVISORY_SOURCE_TYPES,
    REFLEX_SOURCE_TYPES,
    ConfidenceLabel,
    MemoryLifecycleState,
    MemoryRecord,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    _has_auto_confirm_forbidden_source,
    _is_reflex_only_record,
    validate_memory_record,
)

SERVICE_NAME = "v4_memory_retrieval_index"
RETRIEVAL_CANDIDATE_LABEL = "retrieval_candidate_not_answer"

INACTIVE_MEMORY_LIFECYCLE_STATES = frozenset(
    {
        MemoryLifecycleState.observed,
        MemoryLifecycleState.candidate,
        MemoryLifecycleState.pending_confirmation,
        MemoryLifecycleState.rejected,
        MemoryLifecycleState.superseded,
        MemoryLifecycleState.expired,
        MemoryLifecycleState.archived,
    }
)

EXCLUDED_USE_POLICIES = frozenset(
    {
        MemoryUsePolicy.blocked,
        MemoryUsePolicy.approval_required,
    }
)

CONFIDENCE_RANK = {
    ConfidenceLabel.unknown: 0,
    ConfidenceLabel.weak: 1,
    ConfidenceLabel.medium: 2,
    ConfidenceLabel.strong: 3,
    ConfidenceLabel.verified: 4,
}

TYPE_MATCH_BOOST = 0.25
OVERLAP_MAX = 0.40
CONFIDENCE_MAX = 0.20
RECENCY_MAX = 0.10
OWNER_CONFIRMATION_BOOST = 0.05

DEFAULT_MAX_RESULTS = 5


@dataclass(frozen=True)
class MemoryRetrievalQuery:
    query_text: str = ""
    memory_type: MemoryType | None = None
    requested_use: MemoryUsePolicy | None = None
    minimum_confidence: ConfidenceLabel | None = None
    max_results: int = DEFAULT_MAX_RESULTS


@dataclass(frozen=True)
class MemoryRetrievalResult:
    memory_id: str
    score: float
    rank: int
    memory_type: MemoryType
    use_policy: MemoryUsePolicy
    confidence: ConfidenceLabel
    lifecycle_state: MemoryLifecycleState
    content_summary: str
    provenance_source_type: MemorySourceType
    reasons: tuple[str, ...]


def _tokenize(text: str) -> frozenset[str]:
    tokens: set[str] = set()
    for raw in str(text or "").lower().split():
        cleaned = raw.strip(".,!?;:'\"()[]{}")
        if cleaned:
            tokens.add(cleaned)
    return frozenset(tokens)


def _overlap_score(query_tokens: frozenset[str], summary_tokens: frozenset[str]) -> float:
    if not query_tokens or not summary_tokens:
        return 0.0
    overlap = len(query_tokens & summary_tokens)
    return overlap / len(query_tokens)


def _confidence_score(confidence: ConfidenceLabel) -> float:
    rank = CONFIDENCE_RANK.get(confidence, 0)
    if rank <= 0:
        return 0.0
    return (rank / max(CONFIDENCE_RANK.values())) * CONFIDENCE_MAX


def _recency_score(created_at: str) -> float:
    text = str(created_at or "").strip()
    if not text:
        return 0.0
    try:
        normalized = text.replace("Z", "+00:00")
        timestamp = datetime.fromisoformat(normalized)
    except ValueError:
        return 0.0
    return min(max(timestamp.timestamp() / 1_000_000_000.0, 0.0), 1.0) * RECENCY_MAX


def _memory_has_owner_confirmation_source(record: MemoryRecord) -> bool:
    return any(
        item.source_type is MemorySourceType.owner_confirmation
        for item in record.interpretation_sources
    )


def _is_provider_teacher_only_record(record: MemoryRecord) -> bool:
    sources = record.interpretation_sources
    if not sources:
        return False
    return all(item.source_type is MemorySourceType.provider_teacher for item in sources)


def _is_local_model_suggestion_only_record(record: MemoryRecord) -> bool:
    sources = record.interpretation_sources
    if not sources:
        return False
    return all(item.source_type is MemorySourceType.local_model_suggestion for item in sources)


def _is_advisory_only_without_owner_confirmation(record: MemoryRecord) -> bool:
    if _memory_has_owner_confirmation_source(record):
        return False
    return all(
        item.source_type in ADVISORY_SOURCE_TYPES
        or item.source_type in REFLEX_SOURCE_TYPES
        for item in record.interpretation_sources
    )


def memory_is_indexable(record: MemoryRecord) -> tuple[bool, str | None]:
    if not isinstance(record, MemoryRecord):
        return False, "not_a_memory_record"
    if record.lifecycle_state is not MemoryLifecycleState.confirmed:
        return False, "lifecycle_not_confirmed"
    if record.lifecycle_state in INACTIVE_MEMORY_LIFECYCLE_STATES:
        return False, f"inactive_lifecycle:{record.lifecycle_state.value}"
    if record.owner_confirmation_status != "confirmed":
        return False, "owner_not_confirmed"
    if record.use_policy in EXCLUDED_USE_POLICIES:
        return False, f"excluded_use_policy:{record.use_policy.value}"
    if _is_reflex_only_record(record):
        return False, "baseline_reflex_only_excluded"
    if _is_provider_teacher_only_record(record):
        return False, "provider_teacher_only_excluded"
    if _is_local_model_suggestion_only_record(record):
        return False, "local_model_suggestion_only_excluded"
    if _is_advisory_only_without_owner_confirmation(record):
        return False, "advisory_only_without_owner_confirmation"
    if _has_auto_confirm_forbidden_source(record):
        return False, "forbidden_auto_confirm_source"
    if validate_memory_record(record):
        return False, "invalid_memory_record"
    return True, None


def _meets_minimum_confidence(
    record: MemoryRecord,
    minimum_confidence: ConfidenceLabel | None,
) -> bool:
    if minimum_confidence is None:
        return True
    return CONFIDENCE_RANK.get(record.confidence, 0) >= CONFIDENCE_RANK.get(minimum_confidence, 0)


def _build_reasons(
    *,
    type_match: bool,
    overlap: float,
    confidence: ConfidenceLabel,
    recency: float,
    owner_confirmed: bool,
) -> tuple[str, ...]:
    reasons = [RETRIEVAL_CANDIDATE_LABEL]
    if type_match:
        reasons.append("memory_type_match")
    if overlap > 0.0:
        reasons.append(f"content_summary_overlap:{overlap:.4f}")
    reasons.append(f"confidence:{confidence.value}")
    if recency > 0.0:
        reasons.append(f"provenance_recency:{recency:.4f}")
    if owner_confirmed:
        reasons.append("owner_confirmation_source")
    return tuple(reasons)


class ConfirmedMemoryRetrievalIndex:
    SERVICE_NAME = SERVICE_NAME

    def __init__(self, records: Iterable[MemoryRecord] = ()) -> None:
        self._records: dict[str, MemoryRecord] = {}
        for record in records:
            self.add_memory(record)

    def add_memory(self, record: MemoryRecord) -> bool:
        if not isinstance(record, MemoryRecord):
            raise TypeError("memory_record_required")
        indexable, _reason = memory_is_indexable(record)
        if not indexable:
            return False
        self._records[record.memory_id] = record
        return True

    def all_indexed_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._records))

    def search(
        self,
        query: MemoryRetrievalQuery | str,
        *,
        memory_type: MemoryType | None = None,
        requested_use: MemoryUsePolicy | None = None,
        minimum_confidence: ConfidenceLabel | None = None,
        max_results: int | None = None,
    ) -> tuple[MemoryRetrievalResult, ...]:
        if isinstance(query, str):
            resolved = MemoryRetrievalQuery(
                query_text=query,
                memory_type=memory_type,
                requested_use=requested_use,
                minimum_confidence=minimum_confidence,
                max_results=max_results if max_results is not None else DEFAULT_MAX_RESULTS,
            )
        else:
            resolved = MemoryRetrievalQuery(
                query_text=query.query_text,
                memory_type=query.memory_type if memory_type is None else memory_type,
                requested_use=query.requested_use if requested_use is None else requested_use,
                minimum_confidence=(
                    query.minimum_confidence
                    if minimum_confidence is None
                    else minimum_confidence
                ),
                max_results=query.max_results if max_results is None else max_results,
            )

        query_tokens = _tokenize(resolved.query_text)
        scored: list[tuple[float, str, MemoryRecord, tuple[str, ...]]] = []

        for memory_id in sorted(self._records):
            record = self._records[memory_id]
            if resolved.memory_type is not None and record.memory_type is not resolved.memory_type:
                continue
            if resolved.requested_use is not None and record.use_policy is not resolved.requested_use:
                continue
            if not _meets_minimum_confidence(record, resolved.minimum_confidence):
                continue

            type_match = (
                resolved.memory_type is not None and record.memory_type is resolved.memory_type
            )
            summary_tokens = _tokenize(record.content_summary)
            overlap = _overlap_score(query_tokens, summary_tokens)
            confidence_component = _confidence_score(record.confidence)
            recency_component = _recency_score(record.provenance.created_at)
            owner_confirmed = _memory_has_owner_confirmation_source(record)

            score = confidence_component + recency_component
            if type_match:
                score += TYPE_MATCH_BOOST
            if query_tokens:
                score += overlap * OVERLAP_MAX
            if owner_confirmed:
                score += OWNER_CONFIRMATION_BOOST

            score = round(score, 6)
            reasons = _build_reasons(
                type_match=type_match,
                overlap=overlap,
                confidence=record.confidence,
                recency=recency_component,
                owner_confirmed=owner_confirmed,
            )
            scored.append((score, memory_id, record, reasons))

        scored.sort(key=lambda item: (-item[0], item[1]))
        limit = max(0, int(resolved.max_results))
        results: list[MemoryRetrievalResult] = []
        for rank, (score, _memory_id, record, reasons) in enumerate(scored[:limit], start=1):
            results.append(
                MemoryRetrievalResult(
                    memory_id=record.memory_id,
                    score=score,
                    rank=rank,
                    memory_type=record.memory_type,
                    use_policy=record.use_policy,
                    confidence=record.confidence,
                    lifecycle_state=record.lifecycle_state,
                    content_summary=record.content_summary,
                    provenance_source_type=record.provenance.source_type,
                    reasons=reasons,
                )
            )
        return tuple(results)


__all__ = [
    "ConfirmedMemoryRetrievalIndex",
    "MemoryRetrievalQuery",
    "MemoryRetrievalResult",
    "memory_is_indexable",
]
