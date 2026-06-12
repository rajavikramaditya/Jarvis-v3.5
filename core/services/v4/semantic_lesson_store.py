# =========================================================
# FILE: core/services/v4/semantic_lesson_store.py
# JARVIS v4 - SEMANTIC LESSON STORE (Learning Brain L5)
# =========================================================
#
# CONTRACT:
# - Store owner corrections and verified examples as semantic lessons
# - Lexical + local vector index + deterministic embedding scoring; no vector DB
# - In-memory default; optional JSONL persistence via injected path
# =========================================================

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from core.contracts.v4.learning import (
    LESSON_MATCH_SCHEMA_VERSION,
    SEMANTIC_LESSON_SCHEMA_VERSION,
    LessonMatch,
    SemanticLesson,
    _new_id,
    _now,
)
from core.services.embedding_adapter import (
    DeterministicFallbackEmbeddingAdapter,
    EmbeddingAdapter,
)
from core.services.v4.goal_intake_analyzer import normalize_text
from core.services.v4.semantic_vector_index import (
    STRONG_MATCH_THRESHOLD as VECTOR_STRONG_THRESHOLD,
    WEAK_MATCH_THRESHOLD as VECTOR_WEAK_THRESHOLD,
    SemanticVectorIndex,
    VectorMemoryResult,
)

STRONG_MATCH_THRESHOLD = 0.78
WEAK_MATCH_THRESHOLD = 0.55

SOURCE_OWNER_CORRECTION = "owner_correction"
SOURCE_V35_ADAPTER = "v35_learning_adapter"


@dataclass(frozen=True)
class LessonLookupResult:
    match: LessonMatch | None
    lexical_match_used: bool
    embedding_match_used: bool
    vector_match_used: bool
    vector_memory: VectorMemoryResult | None = None

    @property
    def has_match(self) -> bool:
        return self.match is not None


class SemanticLessonStore:
    SERVICE_NAME = "v4_semantic_lesson_store"

    def __init__(
        self,
        *,
        jsonl_path: str | Path | None = None,
        embedding_adapter: EmbeddingAdapter | None = None,
    ):
        self.jsonl_path = Path(jsonl_path) if jsonl_path is not None else None
        self.embedding_adapter = embedding_adapter
        self.vector_index = (
            SemanticVectorIndex(embedding_adapter)
            if embedding_adapter is not None
            else None
        )
        self._lessons: dict[str, SemanticLesson] = {}
        if self.jsonl_path is not None and self.jsonl_path.is_file():
            self._load_jsonl(self.jsonl_path)
        self._rebuild_vector_index()

    def create_lesson(
        self,
        *,
        input_examples: list[str],
        meaning_summary: str,
        source_type: str,
        source_id: str,
        owner_confirmed: bool = False,
        intent_label: str = "owner_correction",
        goal_type: str = "project_planning",
        response_policy_hint: str = "render_from_evidence_not_fixed_answer",
        risk_hint: str = "read",
        confidence: float = 0.7,
        status: str = "active",
        provenance: dict | None = None,
        supersedes_lesson_id: str | None = None,
        compute_embedding: bool = True,
    ) -> SemanticLesson:
        lesson_id = _new_id()
        timestamp = _now()
        embedding_vector = None
        if compute_embedding and self.embedding_adapter is not None:
            primary = input_examples[0] if input_examples else meaning_summary
            embedding_vector = self.embedding_adapter.embed(primary)

        lesson = SemanticLesson(
            schema_version=SEMANTIC_LESSON_SCHEMA_VERSION,
            record_version=1,
            lesson_id=lesson_id,
            created_at=timestamp,
            updated_at=timestamp,
            source_type=source_type,
            source_id=source_id,
            owner_confirmed=owner_confirmed,
            input_examples=list(input_examples),
            meaning_summary=meaning_summary,
            intent_label=intent_label,
            goal_type=goal_type,
            response_policy_hint=response_policy_hint,
            risk_hint=risk_hint,
            confidence=confidence,
            status=status,
            provenance=provenance or {},
            embedding_vector=embedding_vector,
            supersedes_lesson_id=supersedes_lesson_id,
        )
        self._lessons[lesson.lesson_id] = lesson
        if supersedes_lesson_id:
            self._mark_superseded(supersedes_lesson_id, lesson.lesson_id)
        self._sync_vector_index(lesson)
        self._persist(lesson)
        return lesson

    def create_from_owner_correction(
        self,
        *,
        text: str,
        correction_type: str,
        source_id: str,
        repo_note: str | None = None,
        owner_confirmed: bool = True,
    ) -> SemanticLesson:
        meaning = (
            f"Owner correction ({correction_type}): verify against repository evidence "
            f"before acting. {text.strip()}"
        )
        if repo_note:
            meaning = f"{meaning} {repo_note}"

        supersedes_id = self._detect_supersession_target(text)
        provenance = {
            "source": SOURCE_OWNER_CORRECTION,
            "correction_type": correction_type,
            "raw_text": text.strip(),
            "repo_note": repo_note,
        }
        return self.create_lesson(
            input_examples=[text.strip()],
            meaning_summary=meaning,
            source_type=SOURCE_OWNER_CORRECTION,
            source_id=source_id,
            owner_confirmed=owner_confirmed,
            intent_label=correction_type,
            goal_type="project_planning",
            provenance=provenance,
            supersedes_lesson_id=supersedes_id,
            confidence=0.85 if owner_confirmed else 0.6,
            status="active" if owner_confirmed else "pending",
        )

    def create_from_feedback_record(
        self,
        *,
        feedback,
        meaning_summary: str,
        supersedes_lesson_id: str | None = None,
    ) -> SemanticLesson:
        from core.contracts.v4.learning import FeedbackRecord

        if hasattr(feedback, "to_dict"):
            record = FeedbackRecord.from_dict(feedback.to_dict())
        elif isinstance(feedback, dict):
            record = FeedbackRecord.from_dict(feedback)
        else:
            raise ValueError("feedback_must_be_record_or_dict")
        provenance = {
            "source": "v4_feedback_learner",
            "feedback_id": record.feedback_id,
            "feedback_type": record.feedback_type,
            **record.provenance,
        }
        goal_type = "status_request" if record.feedback_type in {
            "wrong_intent",
            "missing_clarification",
            "wrong_status_claim",
        } else "project_planning"
        return self.create_lesson(
            input_examples=[record.original_input],
            meaning_summary=meaning_summary,
            source_type="feedback_learner",
            source_id=record.feedback_id,
            owner_confirmed=record.owner_confirmed,
            intent_label=record.feedback_type,
            goal_type=goal_type,
            response_policy_hint="render_from_evidence_not_fixed_answer",
            risk_hint=record.risk_hint,
            provenance=provenance,
            supersedes_lesson_id=supersedes_lesson_id or record.supersedes_lesson_id,
            confidence=0.9 if record.owner_confirmed else 0.55,
            status="active" if record.status == "accepted" else "pending",
        )

    def supersede_lesson(self, old_lesson_id: str, new_lesson: SemanticLesson) -> SemanticLesson:
        self._mark_superseded(old_lesson_id, new_lesson.lesson_id)
        updated = SemanticLesson.from_dict(
            {
                **new_lesson.to_dict(),
                "supersedes_lesson_id": old_lesson_id,
                "updated_at": _now(),
            }
        )
        self._lessons[updated.lesson_id] = updated
        self._sync_vector_index(updated)
        self._persist(updated)
        return updated

    def reject_lesson(self, lesson_id: str, *, reason: str) -> SemanticLesson:
        lesson = self._require_lesson(lesson_id)
        updated = SemanticLesson.from_dict(
            {
                **lesson.to_dict(),
                "status": "rejected",
                "updated_at": _now(),
                "provenance": {
                    **lesson.provenance,
                    "rejected_reason": reason,
                },
            }
        )
        self._lessons[lesson_id] = updated
        self._sync_vector_index(updated)
        self._persist(updated)
        return updated

    def get_lesson(self, lesson_id: str) -> SemanticLesson | None:
        return self._lessons.get(lesson_id)

    def list_active_lessons(self) -> list[SemanticLesson]:
        return [
            lesson
            for lesson in self._lessons.values()
            if lesson.status == "active"
        ]

    def list_exportable_owner_confirmed_lessons(self) -> list[SemanticLesson]:
        return [
            lesson
            for lesson in self._lessons.values()
            if lesson.status == "active" and lesson.owner_confirmed is True
        ]

    def list_non_exportable_lessons(self) -> list[SemanticLesson]:
        exportable_ids = {
            lesson.lesson_id for lesson in self.list_exportable_owner_confirmed_lessons()
        }
        return [
            lesson
            for lesson in self._lessons.values()
            if lesson.lesson_id not in exportable_ids
        ]

    def link_lessons_to_graph(self, graph) -> list[str]:
        from core.contracts.v4.knowledge_graph import (
            KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            KnowledgeGraphEdge,
            KnowledgeGraphNode,
        )

        created: list[str] = []
        for lesson in self.list_active_lessons():
            node_id = f"lesson:{lesson.lesson_id}"
            freshness = "current" if lesson.status == "active" else "historical"
            node = KnowledgeGraphNode(
                schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                record_version=lesson.record_version,
                node_id=node_id,
                node_type="lesson",
                label=lesson.meaning_summary[:120],
                attributes={
                    "lesson_id": lesson.lesson_id,
                    "goal_type": lesson.goal_type,
                    "source_type": lesson.source_type,
                },
                source_ids=(lesson.source_id,),
                confidence=lesson.confidence,
                current_or_historical=freshness,
                provenance={
                    "linked_by": self.SERVICE_NAME,
                    **lesson.provenance,
                },
                created_at_or_observed_at=lesson.created_at,
            )
            graph.add_node(node)
            created.append(node_id)

            source_node_id = f"evidence_source:{lesson.source_id}"
            if graph.get_node(source_node_id) is not None:
                edge = KnowledgeGraphEdge(
                    schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                    record_version=1,
                    edge_id=f"edge:historical_reference_to:{node_id}:{source_node_id}",
                    source_node_id=node_id,
                    target_node_id=source_node_id,
                    edge_type="historical_reference_to",
                    attributes={"lesson_link": True},
                    confidence=min(lesson.confidence, 0.8),
                    current_or_historical=freshness,
                    provenance={"linked_by": self.SERVICE_NAME},
                )
                graph.add_edge(edge)
                created.append(edge.edge_id)

            checkpoint_label = lesson.provenance.get("checkpoint_label")
            if isinstance(checkpoint_label, str) and checkpoint_label.strip():
                checkpoint_id = f"checkpoint:{checkpoint_label.strip().upper()}"
                if graph.get_node(checkpoint_id) is not None:
                    depends_edge = KnowledgeGraphEdge(
                        schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                        record_version=1,
                        edge_id=f"edge:depends_on:{node_id}:{checkpoint_id}",
                        source_node_id=node_id,
                        target_node_id=checkpoint_id,
                        edge_type="depends_on",
                        attributes={"lesson_context": True},
                        confidence=0.6,
                        current_or_historical=freshness,
                        provenance={"linked_by": self.SERVICE_NAME},
                    )
                    graph.add_edge(depends_edge)
                    created.append(depends_edge.edge_id)

        return created

    def lookup(self, query: str) -> LessonLookupResult:
        normalized_query = _normalize_text(query)
        if not normalized_query:
            return LessonLookupResult(None, False, False, False, None)

        best_score = 0.0
        best_lesson: SemanticLesson | None = None
        best_exact = False
        best_lexical = 0.0
        best_embedding = 0.0
        best_reason = "no_match"
        vector_match_used = False
        vector_memory: VectorMemoryResult | None = None

        query_embedding = None
        if self.embedding_adapter is not None:
            query_embedding = self.embedding_adapter.embed(normalized_query)

        for lesson in self._lessons.values():
            if lesson.status in {"superseded", "rejected"}:
                continue
            score, exact, lexical, embedding, reason = _score_lesson(
                normalized_query,
                query_embedding,
                lesson,
                embedding_adapter=self.embedding_adapter,
            )
            if lesson.owner_confirmed and lesson.status == "active":
                score = min(1.0, score * 1.05)
            if score > best_score:
                best_score = score
                best_lesson = lesson
                best_exact = exact
                best_lexical = lexical
                best_embedding = embedding
                best_reason = reason
                vector_match_used = False

        if self.vector_index is not None:
            vector_memory = self.vector_index.search(
                normalized_query,
                threshold=VECTOR_WEAK_THRESHOLD,
            )
            if vector_memory.best_lesson_id and vector_memory.score >= VECTOR_WEAK_THRESHOLD:
                vector_lesson = self._lessons.get(vector_memory.best_lesson_id)
                if (
                    vector_lesson is not None
                    and vector_lesson.status not in {"superseded", "rejected"}
                ):
                    vector_score = vector_memory.score
                    if vector_lesson.owner_confirmed and vector_lesson.status == "active":
                        vector_score = min(1.0, vector_score * 1.05)
                    if vector_score > best_score:
                        best_score = vector_score
                        best_lesson = vector_lesson
                        best_exact = vector_memory.exact_match_used
                        best_lexical = 0.0
                        best_embedding = vector_score
                        best_reason = (
                            "vector_strong_match"
                            if vector_score >= VECTOR_STRONG_THRESHOLD
                            else "vector_weak_match"
                        )
                        vector_match_used = True

        if best_lesson is None or best_score < WEAK_MATCH_THRESHOLD:
            return LessonLookupResult(
                None,
                False,
                False,
                False,
                vector_memory,
            )

        match = LessonMatch(
            schema_version=LESSON_MATCH_SCHEMA_VERSION,
            lesson_id=best_lesson.lesson_id,
            score=best_score,
            confidence=best_score,
            match_reason=best_reason,
            exact_match_used=best_exact,
            semantic_match_used=(
                best_embedding > best_lexical or vector_match_used
            ),
            lesson_summary=best_lesson.meaning_summary,
            provenance={
                "lesson_status": best_lesson.status,
                "owner_confirmed": best_lesson.owner_confirmed,
                "lexical_score": best_lexical,
                "embedding_score": best_embedding,
                "lookup_query": query.strip(),
                "vector_match_used": vector_match_used,
                "vector_memory": (
                    vector_memory.to_dict() if vector_memory is not None else None
                ),
            },
        )
        return LessonLookupResult(
            match,
            lexical_match_used=best_lexical >= WEAK_MATCH_THRESHOLD,
            embedding_match_used=best_embedding >= WEAK_MATCH_THRESHOLD,
            vector_match_used=vector_match_used,
            vector_memory=vector_memory,
        )

    def _detect_supersession_target(self, text: str) -> str | None:
        lowered = text.lower()
        if not any(marker in lowered for marker in ("not ", "nahi", "instead", "replace")):
            return None
        best_id = None
        best_score = 0.0
        for lesson in self.list_active_lessons():
            for example in lesson.input_examples:
                score = _lexical_similarity(_normalize_text(text), _normalize_text(example))
                if score > best_score:
                    best_score = score
                    best_id = lesson.lesson_id
        if best_score >= WEAK_MATCH_THRESHOLD:
            return best_id
        return None

    def _mark_superseded(self, old_lesson_id: str, new_lesson_id: str) -> None:
        old = self._lessons.get(old_lesson_id)
        if old is None:
            return
        updated = SemanticLesson.from_dict(
            {
                **old.to_dict(),
                "status": "superseded",
                "superseded_by_lesson_id": new_lesson_id,
                "updated_at": _now(),
            }
        )
        self._lessons[old_lesson_id] = updated
        self._sync_vector_index(updated)
        self._persist(updated)

    def _sync_vector_index(self, lesson: SemanticLesson) -> None:
        if self.vector_index is None:
            return
        self.vector_index.upsert_lesson(lesson)

    def _rebuild_vector_index(self) -> None:
        if self.vector_index is None:
            return
        self.vector_index.rebuild_from_lessons(list(self._lessons.values()))

    def _require_lesson(self, lesson_id: str) -> SemanticLesson:
        lesson = self._lessons.get(lesson_id)
        if lesson is None:
            raise ValueError("lesson_not_found")
        return lesson

    def _persist(self, lesson: SemanticLesson) -> None:
        if self.jsonl_path is None:
            return
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with self.jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(lesson.to_dict(), sort_keys=True) + "\n")

    def _load_jsonl(self, path: Path) -> None:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            lesson = SemanticLesson.from_dict(payload)
            self._lessons[lesson.lesson_id] = lesson


def _normalize_text(text: str) -> str:
    return " ".join(normalize_text(text).split())


def _token_set(text: str) -> set[str]:
    return set(_normalize_text(text).split())


def _lexical_similarity(left: str, right: str) -> float:
    if left == right:
        return 1.0
    if left in right or right in left:
        return 0.85
    left_tokens = _token_set(left)
    right_tokens = _token_set(right)
    if not left_tokens or not right_tokens:
        return 0.0
    intersection = len(left_tokens & right_tokens)
    union = len(left_tokens | right_tokens)
    return intersection / union if union else 0.0


def _score_lesson(
    query: str,
    query_embedding: list[float] | None,
    lesson: SemanticLesson,
    *,
    embedding_adapter: EmbeddingAdapter | None,
) -> tuple[float, bool, float, float, str]:
    exact = False
    lexical = 0.0
    embedding = 0.0

    for example in lesson.input_examples:
        normalized_example = _normalize_text(example)
        if query == normalized_example:
            exact = True
            lexical = 1.0
            break
        lexical = max(lexical, _lexical_similarity(query, normalized_example))

    if embedding_adapter is not None and query_embedding is not None:
        if lesson.embedding_vector:
            embedding = EmbeddingAdapter.cosine_similarity(
                query_embedding,
                lesson.embedding_vector,
            )
        else:
            for example in lesson.input_examples:
                example_embedding = embedding_adapter.embed(example)
                embedding = max(
                    embedding,
                    EmbeddingAdapter.cosine_similarity(query_embedding, example_embedding),
                )

    combined = max(lexical, embedding)
    if exact:
        reason = "exact_example_match"
    elif combined >= STRONG_MATCH_THRESHOLD and embedding > lexical:
        reason = "embedding_strong_match"
    elif combined >= STRONG_MATCH_THRESHOLD:
        reason = "lexical_strong_match"
    elif combined >= WEAK_MATCH_THRESHOLD and embedding > lexical:
        reason = "embedding_weak_match"
    elif combined >= WEAK_MATCH_THRESHOLD:
        reason = "lexical_weak_match"
    else:
        reason = "below_threshold"

    return combined, exact, lexical, embedding, reason


def default_semantic_lesson_store() -> SemanticLessonStore:
    return SemanticLessonStore(
        embedding_adapter=DeterministicFallbackEmbeddingAdapter(),
    )
