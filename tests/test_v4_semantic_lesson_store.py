import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.learning import (
    LESSON_MATCH_SCHEMA_VERSION,
    SEMANTIC_LESSON_SCHEMA_VERSION,
    LessonMatch,
    SemanticLesson,
)
from core.services.v4.semantic_lesson_store import LessonLookupResult
from core.services.embedding_adapter import DeterministicFallbackEmbeddingAdapter
from core.services.v4.semantic_intake import (
    apply_lesson_lookup,
    configure_semantic_lesson_store,
    get_configured_semantic_lesson_store,
)
from core.services.v4.semantic_lesson_store import SemanticLessonStore
from core.contracts.v4.reasoning import GoalIntakeResult
from core.services.v4.learning_integration_service import LearningIntegrationService
class SemanticLessonStoreTests(unittest.TestCase):
    def setUp(self):
        self.store = SemanticLessonStore(
            embedding_adapter=DeterministicFallbackEmbeddingAdapter(),
        )

    def test_lesson_can_be_stored(self):
        lesson = self.store.create_lesson(
            input_examples=["next checkpoint is L5 semantic lesson store"],
            meaning_summary="Owner clarified next checkpoint is L5.",
            source_type="owner_correction",
            source_id="corr-1",
            owner_confirmed=True,
            provenance={"test": "store"},
        )
        self.assertTrue(lesson.lesson_id)
        self.assertEqual(lesson.status, "active")
        self.assertEqual(lesson.schema_version, SEMANTIC_LESSON_SCHEMA_VERSION)

    def test_similar_input_retrieves_lesson_without_exact_phrase(self):
        self.store.create_lesson(
            input_examples=["next checkpoint is L5 semantic lesson store"],
            meaning_summary="Next checkpoint is L5.",
            source_type="owner_correction",
            source_id="corr-1",
            owner_confirmed=True,
            provenance={"test": "similar"},
        )
        lookup = self.store.lookup("what is the next checkpoint L5 semantic lesson store")
        self.assertTrue(lookup.has_match)
        assert lookup.match is not None
        self.assertFalse(lookup.match.exact_match_used)

    def test_superseded_lessons_are_excluded(self):
        first = self.store.create_lesson(
            input_examples=["old checkpoint guidance"],
            meaning_summary="Old meaning",
            source_type="owner_correction",
            source_id="old",
            owner_confirmed=True,
            provenance={"test": "old"},
        )
        self.store.create_lesson(
            input_examples=["old checkpoint guidance"],
            meaning_summary="New meaning",
            source_type="owner_correction",
            source_id="new",
            owner_confirmed=True,
            provenance={"test": "new"},
            supersedes_lesson_id=first.lesson_id,
        )
        updated = self.store.get_lesson(first.lesson_id)
        assert updated is not None
        self.assertEqual(updated.status, "superseded")
        lookup = self.store.lookup("old checkpoint guidance")
        self.assertTrue(lookup.has_match)
        assert lookup.match is not None
        self.assertNotEqual(lookup.match.lesson_id, first.lesson_id)

    def test_rejected_lessons_are_excluded(self):
        lesson = self.store.create_lesson(
            input_examples=["reject this lesson"],
            meaning_summary="Rejected meaning",
            source_type="owner_correction",
            source_id="rej",
            owner_confirmed=True,
            provenance={"test": "reject"},
        )
        self.store.reject_lesson(lesson.lesson_id, reason="test_reject")
        lookup = self.store.lookup("reject this lesson")
        self.assertFalse(lookup.has_match)

    def test_weak_match_marked_weak_and_does_not_force_certainty(self):
        lesson = self.store.create_lesson(
            input_examples=["portfolio website planning checkpoint guidance"],
            meaning_summary="Weak candidate meaning",
            source_type="owner_correction",
            source_id="weak",
            owner_confirmed=True,
            provenance={"test": "weak"},
        )
        weak_match = LessonMatch(
            schema_version=LESSON_MATCH_SCHEMA_VERSION,
            lesson_id=lesson.lesson_id,
            score=0.6,
            confidence=0.6,
            match_reason="lexical_weak_match",
            exact_match_used=False,
            semantic_match_used=False,
            lesson_summary=lesson.meaning_summary,
            provenance={"owner_confirmed": True},
        )
        self.assertEqual(weak_match.match_strength, "weak")
        lookup = LessonLookupResult(weak_match, True, False, False)
        intake = GoalIntakeResult(
            raw_input="portfolio website planning",
            interpreted_goal="uncertain goal",
            goal_type="uncertain",
            domain="unknown",
            expected_output="clarification_request",
            clarification_required=False,
        )
        with patch.object(self.store, "lookup", return_value=lookup):
            updated = apply_lesson_lookup(
                "portfolio website planning",
                intake,
                lesson_store=self.store,
            )
        self.assertTrue(updated.clarification_required)
        self.assertIn("weak_semantic_lesson_match_requires_verification", updated.missing_information)
        self.assertEqual(updated.goal_type, "uncertain")

    def test_owner_correction_can_create_or_supersede_lesson(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory_path = str(Path(tmp) / "memory.json")
            service = LearningIntegrationService(memory_path=memory_path)
            first = service.run(
                "Correction: next checkpoint is L5, not L4.",
                approve=True,
                repo_root=_repo_root(),
            )
            self.assertEqual(first.status, "learned")
            self.assertTrue(first.semantic_lesson_id)

            second = service.run(
                "Correction: next checkpoint is L6, not L5.",
                approve=True,
                repo_root=_repo_root(),
            )
            self.assertEqual(second.status, "learned")
            self.assertTrue(second.semantic_lesson_id)
            self.assertNotEqual(second.semantic_lesson_id, first.semantic_lesson_id)

    def test_provenance_is_preserved(self):
        lesson = self.store.create_lesson(
            input_examples=["preserve provenance"],
            meaning_summary="Provenance test",
            source_type="owner_correction",
            source_id="prov-1",
            owner_confirmed=True,
            provenance={"owner": "test", "event": "correction"},
        )
        self.assertEqual(lesson.provenance["owner"], "test")
        lookup = self.store.lookup("preserve provenance")
        self.assertTrue(lookup.has_match)
        assert lookup.match is not None
        self.assertEqual(lookup.match.provenance.get("owner_confirmed"), True)

    def test_deterministic_fallback_embeddings_do_not_require_network(self):
        with patch("urllib.request.urlopen") as urlopen:
            lesson = self.store.create_lesson(
                input_examples=["offline embedding lesson"],
                meaning_summary="Offline embedding",
                source_type="owner_correction",
                source_id="offline",
                owner_confirmed=True,
                provenance={"test": "offline"},
            )
            lookup = self.store.lookup("offline embedding lesson text")
            urlopen.assert_not_called()
        self.assertIsNotNone(lesson.embedding_vector)

    def test_durable_records_include_schema_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            jsonl_path = Path(tmp) / "lessons.jsonl"
            store = SemanticLessonStore(
                jsonl_path=jsonl_path,
                embedding_adapter=DeterministicFallbackEmbeddingAdapter(),
            )
            store.create_lesson(
                input_examples=["durable lesson"],
                meaning_summary="Durable",
                source_type="owner_correction",
                source_id="dur-1",
                owner_confirmed=True,
                provenance={"test": "durable"},
            )
            line = jsonl_path.read_text(encoding="utf-8").strip()
            payload = json.loads(line)
            self.assertEqual(payload["schema_version"], SEMANTIC_LESSON_SCHEMA_VERSION)

            reloaded = SemanticLessonStore(
                jsonl_path=jsonl_path,
                embedding_adapter=DeterministicFallbackEmbeddingAdapter(),
            )
            lessons = reloaded.list_active_lessons()
            self.assertEqual(len(lessons), 1)

    def test_optional_embedding_seam_without_vector_db(self):
        lookup = self.store.lookup("no lessons yet")
        self.assertFalse(lookup.vector_match_used)
        self.assertFalse(lookup.has_match)
        configure_semantic_lesson_store(self.store)
        self.assertIs(get_configured_semantic_lesson_store(), self.store)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    unittest.main()
