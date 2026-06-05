import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_pipeline import MemoryRetrievalPipeline
from core.services.memory_query import MemoryQueryService
from core.services.semantic_recall import SemanticRecallService


class SemanticRecallServiceTests(unittest.TestCase):
    def test_recalls_semantic_memories(self):
        with self._workspace() as context:
            context["memory"].save(self._semantic("memory-a", "Engine fact"))
            context["memory"].save(self._semantic("memory-b", "Memory fact"))

            result = context["recall"].recall_facts()

            self.assertEqual(result["count"], 2)
            self.assertCountEqual(result["memory_ids"], ["memory-a", "memory-b"])
            self.assertEqual(
                {fact["title"] for fact in result["facts"]},
                {"Engine fact", "Memory fact"},
            )

    def test_domain_filter_works(self):
        first = self._semantic("memory-a", "Engine fact")
        first.metadata = {"domain": "engineering"}
        second = self._semantic("memory-b", "Memory fact")
        second.domain = "memory"
        recall = SemanticRecallService(self._pipeline_for_items([first, second]))

        result = recall.recall_facts("engineering")

        self.assertEqual(result["count"], 1)
        self.assertEqual(result["domain"], "engineering")
        self.assertEqual(result["memory_ids"], ["memory-a"])
        self.assertEqual(result["facts"][0]["domain"], "engineering")

    def test_ignores_non_semantic_memories(self):
        with self._workspace() as context:
            context["memory"].save(self._profile("memory-a"))
            context["memory"].save(self._semantic("memory-b", "Memory fact"))

            result = context["recall"].recall_facts()

            self.assertEqual(result["memory_ids"], ["memory-b"])

    def test_empty_result_safe(self):
        with self._workspace() as context:
            result = context["recall"].recall_facts()

            self.assertEqual(
                result,
                {
                    "facts": [],
                    "count": 0,
                    "domain": None,
                    "memory_ids": [],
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
                self._semantic(
                    "memory-b",
                    "Memory fact",
                    packet_id="packet-2",
                    run_id="run-1",
                    artifact_id="artifact-1",
                )
            )

            result = context["recall"].recall_facts()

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

            context["recall"].recall_facts()

            after = context["path"].read_text(encoding="utf-8")
            self.assertEqual(after, before)
            self.assertEqual(
                context["memory"].get(item.memory_id).to_dict(),
                item.to_dict(),
            )

    def test_invalid_inputs_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                SemanticRecallService(object())
            self.assertEqual(
                str(error.exception),
                "pipeline_must_be_memory_retrieval_pipeline",
            )

            with self.assertRaises(ValueError) as error:
                context["recall"].recall_facts("")
            self.assertEqual(str(error.exception), "invalid_domain")

    def _workspace(self):
        return _SemanticRecallWorkspace()

    def _semantic(
        self,
        memory_id,
        title,
        packet_id=None,
        run_id=None,
        task_id=None,
        action_id=None,
        artifact_id=None,
        verification_id=None,
    ):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="semantic",
            scope="project",
            title=title,
            content_text=f"{title} content",
            summary_text=f"{title} summary",
            confidence=0.8,
            packet_id=packet_id,
            run_id=run_id,
            task_id=task_id,
            action_id=action_id,
            artifact_id=artifact_id,
            verification_id=verification_id,
        )

    def _profile(self, memory_id):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="profile",
            scope="user",
            title="Profile note",
            content_text="This is not semantic memory.",
            summary_text="Not semantic.",
            confidence=0.8,
        )

    def _pipeline_for_items(self, items):
        memory = _InMemoryMemoryService(items)
        query = MemoryQueryService(memory)
        condense = MemoryCondenseService()
        return MemoryRetrievalPipeline(memory, query, condense)


class _SemanticRecallWorkspace:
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
        self.recall = SemanticRecallService(self.pipeline)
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
