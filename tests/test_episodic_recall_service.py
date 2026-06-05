import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryItem
from core.services.episodic_recall import EpisodicRecallService
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_context import MemoryContextService
from core.services.memory_pipeline import MemoryRetrievalPipeline
from core.services.memory_query import MemoryQueryService


class EpisodicRecallServiceTests(unittest.TestCase):
    def test_recalls_episodic_memories(self):
        with self._workspace() as context:
            context["memory"].save(
                self._episode(
                    "memory-a",
                    "episode-a",
                    "Sandbox dry run",
                    "Validated dry-run execution.",
                    "passed",
                )
            )
            context["memory"].save(
                self._episode(
                    "memory-b",
                    "episode-b",
                    "Memory recall",
                    "Built profile recall service.",
                    "passed",
                )
            )

            result = context["recall"].recall_episodes()

            self.assertEqual(result["count"], 2)
            self.assertCountEqual(result["memory_ids"], ["memory-a", "memory-b"])
            self.assertEqual(
                {episode["episode_id"] for episode in result["episodes"]},
                {"episode-a", "episode-b"},
            )

    def test_single_episode_lookup_works(self):
        with self._workspace() as context:
            context["memory"].save(
                self._episode(
                    "memory-a",
                    "episode-a",
                    "Sandbox dry run",
                    "Validated dry-run execution.",
                    "passed",
                )
            )

            result = context["recall"].recall_episode("episode-a")

            self.assertEqual(
                result,
                {
                    "memory_id": "memory-a",
                    "episode_id": "episode-a",
                    "episode_title": "Sandbox dry run",
                    "episode_summary": "Validated dry-run execution.",
                    "episode_outcome": "passed",
                },
            )

    def test_single_episode_lookup_missing_returns_none(self):
        with self._workspace() as context:
            self.assertIsNone(context["recall"].recall_episode("missing"))

    def test_ignores_non_episodic_memories(self):
        with self._workspace() as context:
            context["memory"].save(self._semantic_note("memory-a"))
            context["memory"].save(
                self._episode(
                    "memory-b",
                    "episode-b",
                    "Memory recall",
                    "Built profile recall service.",
                    "passed",
                )
            )

            result = context["recall"].recall_episodes()

            self.assertEqual(result["memory_ids"], ["memory-b"])

    def test_empty_result_safe(self):
        with self._workspace() as context:
            result = context["recall"].recall_episodes()

            self.assertEqual(
                result,
                {
                    "episodes": [],
                    "count": 0,
                    "memory_ids": [],
                },
            )

    def test_no_memory_writes(self):
        with self._workspace() as context:
            item = context["memory"].save(
                self._episode(
                    "memory-a",
                    "episode-a",
                    "Sandbox dry run",
                    "Validated dry-run execution.",
                    "passed",
                )
            )
            before = context["path"].read_text(encoding="utf-8")

            context["recall"].recall_episodes()
            context["recall"].recall_episode("episode-a")

            after = context["path"].read_text(encoding="utf-8")
            self.assertEqual(after, before)
            self.assertEqual(
                context["memory"].get(item.memory_id).to_dict(),
                item.to_dict(),
            )

    def test_invalid_inputs_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                EpisodicRecallService(object())
            self.assertEqual(
                str(error.exception),
                "context_service_must_be_memory_context_service",
            )

            with self.assertRaises(ValueError) as error:
                context["recall"].recall_episode("")
            self.assertEqual(str(error.exception), "missing_episode_id")

    def _workspace(self):
        return _EpisodicRecallWorkspace()

    def _episode(self, memory_id, episode_id, title, summary, outcome):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="episodic",
            scope="project",
            title=title,
            content_text=summary,
            summary_text=summary,
            confidence=0.8,
            episode_id=episode_id,
            episode_title=title,
            episode_summary=summary,
            episode_outcome=outcome,
        )

    def _semantic_note(self, memory_id):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="semantic",
            scope="project",
            title="Semantic note",
            content_text="This is not an episodic memory.",
            summary_text="Not episodic.",
            confidence=0.8,
        )


class _EpisodicRecallWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory.json"
        self.memory = MemoryService(self.path)
        self.query = MemoryQueryService(self.memory)
        self.condense = MemoryCondenseService()
        self.pipeline = MemoryRetrievalPipeline(
            self.memory,
            self.query,
            self.condense,
        )
        self.context = MemoryContextService(self.pipeline)
        self.recall = EpisodicRecallService(self.context)
        return {
            "path": self.path,
            "memory": self.memory,
            "recall": self.recall,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
