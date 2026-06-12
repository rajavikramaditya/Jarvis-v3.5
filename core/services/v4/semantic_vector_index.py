# =========================================================
# FILE: core/services/v4/semantic_vector_index.py
# JARVIS v4 - SEMANTIC VECTOR INDEX (Learning Brain L7)
# =========================================================
#
# CONTRACT:
# - Local in-memory vector index over semantic lessons
# - Deterministic embedding adapter + cosine similarity only
# - No vector DB, cloud embeddings, network, or provider calls
# - Vector score is retrieval signal, not truth
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field

from core.contracts.v4.learning import SemanticLesson
from core.services.embedding_adapter import (
    BACKEND_DETERMINISTIC,
    EmbeddingAdapter,
)

VECTOR_MEMORY_SCHEMA_VERSION = "1.0"
STRONG_MATCH_THRESHOLD = 0.78
WEAK_MATCH_THRESHOLD = 0.55


@dataclass(frozen=True)
class VectorIndexEntry:
    lesson_id: str
    vector: list[float]
    lesson_status: str
    owner_confirmed: bool
    meaning_summary: str
    provenance: dict


@dataclass(frozen=True)
class VectorMemoryResult:
    schema_version: str
    query: str
    matches: list[dict]
    score: float
    threshold_used: float
    embedding_backend: str
    fallback_used: bool
    provenance: dict
    exact_match_used: bool
    semantic_match_used: bool
    vector_match_used: bool

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "query": self.query,
            "matches": list(self.matches),
            "score": self.score,
            "threshold_used": self.threshold_used,
            "embedding_backend": self.embedding_backend,
            "fallback_used": self.fallback_used,
            "provenance": dict(self.provenance),
            "exact_match_used": self.exact_match_used,
            "semantic_match_used": self.semantic_match_used,
            "vector_match_used": self.vector_match_used,
        }

    @property
    def has_confident_match(self) -> bool:
        return self.score >= STRONG_MATCH_THRESHOLD

    @property
    def has_weak_match(self) -> bool:
        return WEAK_MATCH_THRESHOLD <= self.score < STRONG_MATCH_THRESHOLD

    @property
    def best_lesson_id(self) -> str | None:
        if not self.matches:
            return None
        return self.matches[0].get("lesson_id")


def _empty_vector_result(
    query: str,
    *,
    embedding_adapter: EmbeddingAdapter,
    threshold: float,
    provenance: dict | None = None,
) -> VectorMemoryResult:
    backend = embedding_adapter.backend_name()
    return VectorMemoryResult(
        schema_version=VECTOR_MEMORY_SCHEMA_VERSION,
        query=query,
        matches=[],
        score=0.0,
        threshold_used=threshold,
        embedding_backend=backend,
        fallback_used=backend == BACKEND_DETERMINISTIC,
        provenance=provenance or {"source": "semantic_vector_index"},
        exact_match_used=False,
        semantic_match_used=False,
        vector_match_used=False,
    )


class SemanticVectorIndex:
    SERVICE_NAME = "v4_semantic_vector_index"

    def __init__(self, embedding_adapter: EmbeddingAdapter):
        if embedding_adapter is None:
            raise ValueError("embedding_adapter_required")
        self.embedding_adapter = embedding_adapter
        self._entries: dict[str, VectorIndexEntry] = {}

    def clear(self) -> None:
        self._entries.clear()

    def upsert_lesson(self, lesson: SemanticLesson) -> None:
        if lesson.status in {"superseded", "rejected"}:
            self.remove_lesson(lesson.lesson_id)
            return
        if lesson.status not in {"active", "pending"}:
            return

        vector = lesson.embedding_vector
        if not vector:
            primary = (
                lesson.input_examples[0]
                if lesson.input_examples
                else lesson.meaning_summary
            )
            vector = self.embedding_adapter.embed(primary)

        self._entries[lesson.lesson_id] = VectorIndexEntry(
            lesson_id=lesson.lesson_id,
            vector=list(vector),
            lesson_status=lesson.status,
            owner_confirmed=lesson.owner_confirmed,
            meaning_summary=lesson.meaning_summary,
            provenance={
                "lesson_status": lesson.status,
                "owner_confirmed": lesson.owner_confirmed,
                "source_type": lesson.source_type,
                "lesson_provenance": dict(lesson.provenance),
            },
        )

    def remove_lesson(self, lesson_id: str) -> None:
        self._entries.pop(lesson_id, None)

    def rebuild_from_lessons(self, lessons: list[SemanticLesson]) -> None:
        self.clear()
        for lesson in lessons:
            self.upsert_lesson(lesson)

    def search(
        self,
        query: str,
        *,
        threshold: float = WEAK_MATCH_THRESHOLD,
        exact_examples: list[str] | None = None,
    ) -> VectorMemoryResult:
        normalized_query = " ".join(query.strip().split())
        if not normalized_query:
            return _empty_vector_result(
                query,
                embedding_adapter=self.embedding_adapter,
                threshold=threshold,
            )

        exact_match_used = False
        if exact_examples:
            for example in exact_examples:
                if normalized_query == " ".join(example.strip().split()):
                    exact_match_used = True
                    break

        if not self._entries:
            return _empty_vector_result(
                normalized_query,
                embedding_adapter=self.embedding_adapter,
                threshold=threshold,
                provenance={"source": "semantic_vector_index", "reason": "empty_index"},
            )

        query_vector = self.embedding_adapter.embed(normalized_query)
        ranked: list[dict] = []

        for entry in self._entries.values():
            score = EmbeddingAdapter.cosine_similarity(query_vector, entry.vector)
            ranked.append(
                {
                    "lesson_id": entry.lesson_id,
                    "score": score,
                    "lesson_status": entry.lesson_status,
                    "owner_confirmed": entry.owner_confirmed,
                    "meaning_summary": entry.meaning_summary,
                    "provenance": dict(entry.provenance),
                }
            )

        ranked.sort(key=lambda item: item["score"], reverse=True)
        best_score = ranked[0]["score"] if ranked else 0.0
        above_threshold = [item for item in ranked if item["score"] >= threshold]
        matches = above_threshold if above_threshold else ranked[:1]

        semantic_match_used = (
            best_score >= threshold and not exact_match_used and bool(matches)
        )
        vector_match_used = semantic_match_used or exact_match_used

        return VectorMemoryResult(
            schema_version=VECTOR_MEMORY_SCHEMA_VERSION,
            query=normalized_query,
            matches=matches,
            score=best_score,
            threshold_used=threshold,
            embedding_backend=self.embedding_adapter.backend_name(),
            fallback_used=self.embedding_adapter.backend_name() == BACKEND_DETERMINISTIC,
            provenance={
                "source": "semantic_vector_index",
                "indexed_lessons": len(self._entries),
                "matches_above_threshold": len(above_threshold),
            },
            exact_match_used=exact_match_used,
            semantic_match_used=semantic_match_used,
            vector_match_used=vector_match_used and best_score >= threshold,
        )
