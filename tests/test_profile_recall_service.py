import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_context import MemoryContextService
from core.services.memory_pipeline import MemoryRetrievalPipeline
from core.services.memory_query import MemoryQueryService
from core.services.profile_recall import ProfileRecallService


class ProfileRecallServiceTests(unittest.TestCase):
    def test_recalls_all_preferences(self):
        with self._workspace() as context:
            context["memory"].save(
                self._preference(
                    "memory-a",
                    "response_style",
                    "concise",
                    "communication",
                )
            )
            context["memory"].save(
                self._preference(
                    "memory-b",
                    "theme",
                    "dark",
                    "interface",
                )
            )

            result = context["recall"].recall_preferences()

            self.assertEqual(
                result["preferences"],
                {
                    "response_style": "concise",
                    "theme": "dark",
                },
            )
            self.assertEqual(result["count"], 2)
            self.assertIsNone(result["category"])
            self.assertCountEqual(result["memory_ids"], ["memory-a", "memory-b"])

    def test_category_filter_works(self):
        with self._workspace() as context:
            context["memory"].save(
                self._preference(
                    "memory-a",
                    "response_style",
                    "concise",
                    "communication",
                )
            )
            context["memory"].save(
                self._preference(
                    "memory-b",
                    "theme",
                    "dark",
                    "interface",
                )
            )

            result = context["recall"].recall_preferences("communication")

            self.assertEqual(result["preferences"], {"response_style": "concise"})
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["category"], "communication")
            self.assertEqual(result["memory_ids"], ["memory-a"])

    def test_ignores_non_preference_memories(self):
        with self._workspace() as context:
            context["memory"].save(self._profile_note("memory-a"))
            context["memory"].save(
                self._preference(
                    "memory-b",
                    "response_style",
                    "concise",
                    "communication",
                )
            )

            result = context["recall"].recall_preferences()

            self.assertEqual(result["preferences"], {"response_style": "concise"})
            self.assertEqual(result["memory_ids"], ["memory-b"])

    def test_empty_result_safe(self):
        with self._workspace() as context:
            result = context["recall"].recall_preferences()

            self.assertEqual(
                result,
                {
                    "preferences": {},
                    "count": 0,
                    "category": None,
                    "memory_ids": [],
                },
            )

    def test_no_memory_writes(self):
        with self._workspace() as context:
            item = context["memory"].save(
                self._preference(
                    "memory-a",
                    "response_style",
                    "concise",
                    "communication",
                )
            )
            before = context["path"].read_text(encoding="utf-8")

            context["recall"].recall_preferences()

            after = context["path"].read_text(encoding="utf-8")
            self.assertEqual(after, before)
            self.assertEqual(
                context["memory"].get(item.memory_id).to_dict(),
                item.to_dict(),
            )

    def test_invalid_inputs_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                ProfileRecallService(object())
            self.assertEqual(
                str(error.exception),
                "context_service_must_be_memory_context_service",
            )

            with self.assertRaises(ValueError) as error:
                context["recall"].recall_preferences("")
            self.assertEqual(str(error.exception), "invalid_preference_category")

    def _workspace(self):
        return _ProfileRecallWorkspace()

    def _preference(self, memory_id, key, value, category):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="profile",
            scope="user",
            title=f"Preference {key}",
            content_text=f"User preference {key} is {value}.",
            summary_text=f"{key}: {value}",
            confidence=0.8,
            preference_key=key,
            preference_value=value,
            preference_category=category,
        )

    def _profile_note(self, memory_id):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="profile",
            scope="user",
            title="Preference note",
            content_text="User preference note without structured key.",
            summary_text="Preference note without structured key.",
            confidence=0.8,
        )


class _ProfileRecallWorkspace:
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
        self.recall = ProfileRecallService(self.context)
        return {
            "path": self.path,
            "memory": self.memory,
            "recall": self.recall,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
