import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_pipeline import MemoryRetrievalPipeline
from core.services.memory_query import MemoryQueryService
from core.services.project_state_recall import ProjectStateRecallService


class ProjectStateRecallServiceTests(unittest.TestCase):
    def test_recalls_project_semantic_facts(self):
        with self._workspace() as context:
            context["memory"].save(self._semantic("memory-a", "Engine fact"))

            result = context["recall"].recall_project_state()

            self.assertEqual(result["memory_ids"], ["memory-a"])
            self.assertEqual(result["memory_count"], 1)
            self.assertEqual(result["facts"][0]["title"], "Engine fact")

    def test_recalls_project_episodes(self):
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

            result = context["recall"].recall_project_state()

            self.assertEqual(result["memory_ids"], ["memory-a"])
            self.assertEqual(
                result["episodes"],
                [
                    {
                        "memory_id": "memory-a",
                        "episode_id": "episode-a",
                        "episode_title": "Sandbox dry run",
                        "episode_summary": "Validated dry-run execution.",
                        "episode_outcome": "passed",
                    }
                ],
            )

    def test_recalls_project_preferences(self):
        with self._workspace() as context:
            context["memory"].save(
                self._preference(
                    "memory-a",
                    "response_style",
                    "concise",
                )
            )

            result = context["recall"].recall_project_state()

            self.assertEqual(result["preferences"], {"response_style": "concise"})
            self.assertEqual(result["memory_ids"], ["memory-a"])

    def test_project_id_filter_works(self):
        first = self._semantic("memory-a", "Engine fact")
        first.metadata = {"project_id": "project-a"}
        second = self._episode(
            "memory-b",
            "episode-b",
            "Memory recall",
            "Built project recall service.",
            "passed",
        )
        second.project_id = "project-b"
        recall = ProjectStateRecallService(self._pipeline_for_items([first, second]))

        result = recall.recall_project_state("project-a")

        self.assertEqual(result["project_id"], "project-a")
        self.assertEqual(result["memory_ids"], ["memory-a"])
        self.assertEqual(result["facts"][0]["memory_id"], "memory-a")

    def test_ignores_non_project_memories(self):
        with self._workspace() as context:
            context["memory"].save(self._semantic("memory-a", "Project fact"))
            context["memory"].save(
                self._semantic("memory-b", "User fact", scope="user")
            )

            result = context["recall"].recall_project_state()

            self.assertEqual(result["memory_ids"], ["memory-a"])

    def test_empty_result_safe(self):
        with self._workspace() as context:
            result = context["recall"].recall_project_state()

            self.assertEqual(
                result,
                {
                    "project_id": None,
                    "memory_ids": [],
                    "memory_count": 0,
                    "facts": [],
                    "episodes": [],
                    "preferences": {},
                    "provenance_summary": {
                        "packet_ids": 0,
                        "run_ids": 0,
                        "task_ids": 0,
                        "action_ids": 0,
                        "artifact_ids": 0,
                        "verification_ids": 0,
                    },
                },
            )

    def test_provenance_summary_preserved(self):
        with self._workspace() as context:
            context["memory"].save(
                self._semantic(
                    "memory-a",
                    "Engine fact",
                    packet_id="packet-1",
                    run_id="run-1",
                )
            )
            context["memory"].save(
                self._episode(
                    "memory-b",
                    "episode-b",
                    "Memory recall",
                    "Built project recall service.",
                    "passed",
                    packet_id="packet-2",
                    run_id="run-1",
                    artifact_id="artifact-1",
                )
            )

            result = context["recall"].recall_project_state()

            self.assertEqual(
                result["provenance_summary"],
                {
                    "packet_ids": 2,
                    "run_ids": 1,
                    "task_ids": 0,
                    "action_ids": 0,
                    "artifact_ids": 1,
                    "verification_ids": 0,
                },
            )

    def test_no_memory_writes(self):
        with self._workspace() as context:
            item = context["memory"].save(self._semantic("memory-a", "Engine fact"))
            before = context["path"].read_text(encoding="utf-8")

            context["recall"].recall_project_state()

            after = context["path"].read_text(encoding="utf-8")
            self.assertEqual(after, before)
            self.assertEqual(
                context["memory"].get(item.memory_id).to_dict(),
                item.to_dict(),
            )

    def test_invalid_inputs_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                ProjectStateRecallService(object())
            self.assertEqual(
                str(error.exception),
                "pipeline_must_be_memory_retrieval_pipeline",
            )

            with self.assertRaises(ValueError) as error:
                context["recall"].recall_project_state("")
            self.assertEqual(str(error.exception), "invalid_project_id")

    def _workspace(self):
        return _ProjectStateRecallWorkspace()

    def _semantic(
        self,
        memory_id,
        title,
        scope="project",
        packet_id=None,
        run_id=None,
        artifact_id=None,
    ):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="semantic",
            scope=scope,
            title=title,
            content_text=f"{title} content",
            summary_text=f"{title} summary",
            confidence=0.8,
            packet_id=packet_id,
            run_id=run_id,
            artifact_id=artifact_id,
        )

    def _episode(
        self,
        memory_id,
        episode_id,
        title,
        summary,
        outcome,
        packet_id=None,
        run_id=None,
        artifact_id=None,
    ):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="episodic",
            scope="project",
            title=title,
            content_text=summary,
            summary_text=summary,
            confidence=0.8,
            packet_id=packet_id,
            run_id=run_id,
            artifact_id=artifact_id,
            episode_id=episode_id,
            episode_title=title,
            episode_summary=summary,
            episode_outcome=outcome,
        )

    def _preference(self, memory_id, key, value):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="profile",
            scope="project",
            title=f"Project preference {key}",
            content_text=f"Project preference {key} is {value}.",
            summary_text=f"{key}: {value}",
            confidence=0.8,
            preference_key=key,
            preference_value=value,
            preference_category="project",
        )

    def _pipeline_for_items(self, items):
        memory = _InMemoryMemoryService(items)
        query = MemoryQueryService(memory)
        condense = MemoryCondenseService()
        return MemoryRetrievalPipeline(memory, query, condense)


class _ProjectStateRecallWorkspace:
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
        self.recall = ProjectStateRecallService(self.pipeline)
        return {
            "path": self.path,
            "memory": self.memory,
            "recall": self.recall,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class _InMemoryMemoryService(MemoryService):
    def __init__(self, items):
        self.items = list(items)

    def list_by_kind(self, memory_kind):
        return [
            item
            for item in self.items
            if item.memory_kind == memory_kind
        ]


if __name__ == "__main__":
    unittest.main()
