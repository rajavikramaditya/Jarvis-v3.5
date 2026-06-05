import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryItem, MemoryQuery
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_context import MemoryContextService
from core.services.memory_pipeline import MemoryRetrievalPipeline
from core.services.memory_query import MemoryQueryService


class MemoryContextServiceTests(unittest.TestCase):
    def test_empty_bundle_context_works(self):
        with self._workspace() as context:
            result = context["context"].build_context(self._query("missing"))

            self.assertEqual(
                result,
                {
                    "memory_ids": [],
                    "memory_count": 0,
                    "provenance_summary": {
                        "packet_ids": 0,
                        "run_ids": 0,
                        "task_ids": 0,
                        "action_ids": 0,
                        "artifact_ids": 0,
                        "verification_ids": 0,
                    },
                    "has_memories": False,
                },
            )

    def test_populated_bundle_context_works(self):
        with self._workspace() as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))
            context["memory"].save(self._item("memory-b", "Engine checklist"))

            result = context["context"].build_context(self._query("engine"))

            self.assertCountEqual(result["memory_ids"], ["memory-a", "memory-b"])
            self.assertEqual(result["memory_count"], 2)
            self.assertTrue(result["has_memories"])

    def test_provenance_summary_preserved(self):
        with self._workspace() as context:
            context["memory"].save(
                self._item(
                    "memory-a",
                    "Engine notes",
                    packet_id="packet-1",
                    run_id="run-1",
                )
            )
            context["memory"].save(
                self._item(
                    "memory-b",
                    "Engine checklist",
                    packet_id="packet-2",
                    run_id="run-1",
                    artifact_id="artifact-1",
                )
            )

            result = context["context"].build_context(self._query("engine"))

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

    def test_memory_count_matches_returned_ids(self):
        with self._workspace() as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))

            result = context["context"].build_context(self._query("engine"))

            self.assertEqual(result["memory_count"], len(result["memory_ids"]))

    def test_no_memory_writes(self):
        with self._workspace() as context:
            item = context["memory"].save(self._item("memory-a", "Engine notes"))
            before = context["path"].read_text(encoding="utf-8")

            context["context"].build_context(self._query("engine"))

            after = context["path"].read_text(encoding="utf-8")
            self.assertEqual(after, before)
            self.assertEqual(
                context["memory"].get(item.memory_id).to_dict(),
                item.to_dict(),
            )

    def test_invalid_inputs_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                MemoryContextService(object())
            self.assertEqual(
                str(error.exception),
                "pipeline_must_be_memory_retrieval_pipeline",
            )

            with self.assertRaises(ValueError) as error:
                context["context"].build_context(object())
            self.assertEqual(str(error.exception), "query_must_be_memory_query")

    def _workspace(self):
        return _MemoryContextWorkspace()

    def _item(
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

    def _query(self, text):
        return MemoryQuery(
            query_text=text,
            memory_kinds=[],
            scopes=[],
            limit=10,
        )


class _MemoryContextWorkspace:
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
        return {
            "path": self.path,
            "memory": self.memory,
            "context": self.context,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
