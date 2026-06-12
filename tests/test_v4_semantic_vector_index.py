import unittest
from unittest.mock import patch

from core.contracts.v4.learning import SEMANTIC_LESSON_SCHEMA_VERSION, SemanticLesson
from core.services.embedding_adapter import (
    BACKEND_DETERMINISTIC,
    DeterministicFallbackEmbeddingAdapter,
    EmbeddingAdapter,
)
from core.services.v4.semantic_intake import apply_lesson_lookup
from core.services.v4.semantic_lesson_store import SemanticLessonStore
from core.services.v4.semantic_vector_index import (
    VECTOR_MEMORY_SCHEMA_VERSION,
    SemanticVectorIndex,
    WEAK_MATCH_THRESHOLD,
)
from core.contracts.v4.reasoning import GoalIntakeResult


class _MappedEmbeddingAdapter(EmbeddingAdapter):
    """Test adapter mapping phrases to fixed vectors for deterministic ranking."""

    backend = "mapped_test"

    def __init__(self, mapping: dict[str, list[float]]):
        self.mapping = mapping
        self.default = [0.0, 0.0, 1.0]

    def embed(self, text: str) -> list[float]:
        normalized = " ".join(text.strip().lower().split())
        for key, vector in self.mapping.items():
            if key in normalized:
                return list(vector)
        return list(self.default)

    def backend_name(self) -> str:
        return self.backend


class SemanticVectorIndexTests(unittest.TestCase):
    def setUp(self):
        self.adapter = DeterministicFallbackEmbeddingAdapter()
        self.index = SemanticVectorIndex(self.adapter)

    def _lesson(
        self,
        *,
        lesson_id: str,
        examples: list[str],
        meaning: str,
        status: str = "active",
        owner_confirmed: bool = True,
    ):
        from core.contracts.v4.learning import SemanticLesson, _now

        return SemanticLesson(
            schema_version=SEMANTIC_LESSON_SCHEMA_VERSION,
            record_version=1,
            lesson_id=lesson_id,
            created_at=_now(),
            updated_at=_now(),
            source_type="owner_correction",
            source_id="test",
            owner_confirmed=owner_confirmed,
            input_examples=examples,
            meaning_summary=meaning,
            intent_label="owner_correction",
            goal_type="project_planning",
            response_policy_hint="render_from_evidence_not_fixed_answer",
            risk_hint="read",
            confidence=0.8,
            status=status,
            provenance={"test": lesson_id},
            embedding_vector=self.adapter.embed(examples[0]),
        )

    def _lesson_with_vector(self, lesson: SemanticLesson, vector: list[float]) -> SemanticLesson:
        payload = lesson.to_dict()
        payload["embedding_vector"] = list(vector)
        return SemanticLesson.from_dict(payload)

    def test_vector_index_stores_lesson_vectors_locally(self):
        lesson = self._lesson(
            lesson_id="lesson-1",
            examples=["checkpoint guidance for semantic memory"],
            meaning="Semantic memory checkpoint guidance",
        )
        self.index.upsert_lesson(lesson)
        self.assertEqual(len(self.index._entries), 1)
        self.assertEqual(self.index._entries["lesson-1"].lesson_id, "lesson-1")

    def test_vector_retrieval_finds_similar_meaning_without_exact_phrase(self):
        mapping = {
            "portfolio website planning checkpoint": [1.0, 0.0, 0.0],
            "website planning portfolio checkpoint guidance": [0.95, 0.05, 0.0],
            "unrelated topic": [0.0, 0.0, 1.0],
        }
        adapter = _MappedEmbeddingAdapter(mapping)
        index = SemanticVectorIndex(adapter)
        lesson = self._lesson(
            lesson_id="meaning-1",
            examples=["portfolio website planning checkpoint"],
            meaning="Portfolio website planning guidance",
        )
        lesson = self._lesson_with_vector(
            lesson,
            adapter.embed("portfolio website planning checkpoint"),
        )
        index.upsert_lesson(lesson)

        result = index.search("website planning portfolio checkpoint guidance")
        self.assertTrue(result.vector_match_used)
        self.assertGreaterEqual(result.score, WEAK_MATCH_THRESHOLD)
        self.assertEqual(result.best_lesson_id, "meaning-1")
        self.assertFalse(result.exact_match_used)

    def test_cosine_similarity_ranking_is_deterministic(self):
        mapping = {
            "alpha semantic lesson": [1.0, 0.0, 0.0],
            "beta semantic lesson": [0.0, 1.0, 0.0],
            "alpha semantic lesson query": [0.98, 0.02, 0.0],
        }
        adapter = _MappedEmbeddingAdapter(mapping)
        index = SemanticVectorIndex(adapter)
        lesson_a = self._lesson_with_vector(
            self._lesson(
                lesson_id="a",
                examples=["alpha semantic lesson"],
                meaning="Alpha",
            ),
            adapter.embed("alpha semantic lesson"),
        )
        lesson_b = self._lesson_with_vector(
            self._lesson(
                lesson_id="b",
                examples=["beta semantic lesson"],
                meaning="Beta",
            ),
            adapter.embed("beta semantic lesson"),
        )
        index.upsert_lesson(lesson_a)
        index.upsert_lesson(lesson_b)

        first = index.search("alpha semantic lesson query")
        second = index.search("alpha semantic lesson query")
        self.assertEqual(first.matches, second.matches)
        self.assertEqual(first.score, second.score)
        self.assertEqual(first.matches[0]["lesson_id"], "a")

    def test_superseded_lessons_are_excluded(self):
        lesson = self._lesson(
            lesson_id="old",
            examples=["superseded lesson text"],
            meaning="Old",
            status="superseded",
        )
        self.index.upsert_lesson(lesson)
        self.assertEqual(len(self.index._entries), 0)

    def test_rejected_lessons_are_excluded(self):
        lesson = self._lesson(
            lesson_id="rej",
            examples=["rejected lesson text"],
            meaning="Rejected",
            status="rejected",
        )
        self.index.upsert_lesson(lesson)
        self.assertEqual(len(self.index._entries), 0)

    def test_provenance_is_preserved(self):
        lesson = self._lesson(
            lesson_id="prov",
            examples=["preserve vector provenance"],
            meaning="Provenance lesson",
        )
        self.index.upsert_lesson(lesson)
        result = self.index.search("preserve vector provenance")
        self.assertEqual(result.schema_version, VECTOR_MEMORY_SCHEMA_VERSION)
        self.assertIn("provenance", result.to_dict())
        self.assertEqual(result.matches[0]["provenance"]["lesson_status"], "active")

    def test_embedding_backend_and_fallback_metadata_returned(self):
        result = self.index.search("any query text")
        self.assertEqual(result.embedding_backend, BACKEND_DETERMINISTIC)
        self.assertTrue(result.fallback_used)

    def test_weak_vector_match_does_not_force_certainty(self):
        mapping = {
            "strong lesson anchor": [1.0, 0.0, 0.0],
            "weakly related query": [0.6, 0.8, 0.0],
        }
        adapter = _MappedEmbeddingAdapter(mapping)
        index = SemanticVectorIndex(adapter)
        lesson = self._lesson(
            lesson_id="weak-target",
            examples=["strong lesson anchor"],
            meaning="Anchor lesson",
        )
        lesson = self._lesson_with_vector(
            lesson,
            adapter.embed("strong lesson anchor"),
        )
        index.upsert_lesson(lesson)
        result = index.search("weakly related query")
        self.assertTrue(result.has_weak_match)
        self.assertFalse(result.has_confident_match)

    def test_semantic_lesson_store_integrates_vector_index_without_breaking_lexical(self):
        store = SemanticLessonStore(embedding_adapter=DeterministicFallbackEmbeddingAdapter())
        store.create_lesson(
            input_examples=["next checkpoint is L7 vector memory"],
            meaning_summary="Next checkpoint is L7.",
            source_type="owner_correction",
            source_id="lex-1",
            owner_confirmed=True,
            provenance={"test": "lexical"},
        )
        lookup = store.lookup("next checkpoint is L7 vector memory")
        self.assertTrue(lookup.has_match)
        self.assertIsNotNone(lookup.vector_memory)
        self.assertTrue(lookup.match.exact_match_used or lookup.vector_match_used)

        similar = store.lookup("what is the next checkpoint L7 vector memory")
        self.assertTrue(similar.has_match)
        self.assertFalse(similar.match.exact_match_used)

    def test_semantic_intake_consumes_vector_metadata_without_treating_as_truth(self):
        store = SemanticLessonStore(embedding_adapter=DeterministicFallbackEmbeddingAdapter())
        store.create_lesson(
            input_examples=["vector intake lesson anchor"],
            meaning_summary="Vector intake lesson",
            source_type="owner_correction",
            source_id="intake-1",
            owner_confirmed=True,
            provenance={"test": "intake"},
        )
        lookup = store.lookup("vector intake lesson anchor")
        intake = GoalIntakeResult(
            raw_input="vector intake lesson anchor",
            interpreted_goal="uncertain",
            goal_type="uncertain",
            domain="unknown",
            expected_output="clarification_request",
            clarification_required=False,
        )
        updated = apply_lesson_lookup(
            "vector intake lesson anchor",
            intake,
            lesson_store=store,
        )
        self.assertTrue(any("vector=" in entry for entry in updated.known_context))
        self.assertTrue(any(entry.startswith("vector_memory:") for entry in updated.known_context))
        self.assertIn("Lesson-informed meaning pending evidence check", updated.interpreted_goal)

    def test_no_network_provider_or_api_key_required(self):
        with patch("urllib.request.urlopen") as urlopen:
            store = SemanticLessonStore(embedding_adapter=DeterministicFallbackEmbeddingAdapter())
            store.create_lesson(
                input_examples=["offline vector lesson"],
                meaning_summary="Offline vector",
                source_type="owner_correction",
                source_id="offline",
                owner_confirmed=True,
                provenance={"test": "offline"},
            )
            lookup = store.lookup("offline vector lesson")
            urlopen.assert_not_called()
        self.assertIsNotNone(lookup.vector_memory)

    def test_no_vector_db_dependency(self):
        import core.services.v4.semantic_vector_index as module

        source = open(module.__file__, encoding="utf-8").read().lower()
        for forbidden in ("faiss", "chroma", "pinecone", "pgvector"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
