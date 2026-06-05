import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryBundle, MemoryItem, MemoryQuery
from core.services.memory import MemoryService
from core.services.memory_query import MemoryQueryService


class MemoryQueryServiceTests(unittest.TestCase):
    def test_retrieve_returns_memory_bundle(self):
        with self._workspace() as context:
            context["memory"].save(self._item("alpha", confidence=0.7))

            result = context["query"].retrieve(self._query("alpha"))

            self.assertIsInstance(result, MemoryBundle)
            self.assertEqual(len(result.items), 1)

    def test_retrieve_delegates_to_memory_service_search(self):
        query = self._query("alpha")
        service = _RecordingMemoryService(self._bundle(query, []))

        result = MemoryQueryService(service).retrieve(query)

        self.assertEqual(service.search_calls, [query])
        self.assertIsInstance(result, MemoryBundle)

    def test_deterministic_ordering_works(self):
        with self._workspace() as context:
            older = context["memory"].save(
                self._item(
                    "alpha older",
                    memory_id="memory-c",
                    confidence=0.8,
                    created_at="2026-01-01T00:00:00+00:00",
                ),
            )
            newer = context["memory"].save(
                self._item(
                    "alpha newer",
                    memory_id="memory-b",
                    confidence=0.8,
                    created_at="2026-02-01T00:00:00+00:00",
                ),
            )
            confident = context["memory"].save(
                self._item(
                    "alpha confident",
                    memory_id="memory-a",
                    confidence=0.95,
                    created_at="2026-01-15T00:00:00+00:00",
                ),
            )

            result = context["query"].retrieve(self._query("alpha"))

            self.assertEqual(
                [item.memory_id for item in result.items],
                [confident.memory_id, newer.memory_id, older.memory_id],
            )

    def test_verified_memories_sort_first_when_field_exists(self):
        query = self._query("alpha")
        verified = self._item("alpha verified", memory_id="memory-b", confidence=0.4)
        unverified = self._item("alpha unverified", memory_id="memory-a", confidence=0.9)
        verified.verified = True
        unverified.verified = False
        service = _RecordingMemoryService(self._bundle(query, [unverified, verified]))

        result = MemoryQueryService(service).retrieve(query)

        self.assertEqual(
            [item.memory_id for item in result.items],
            ["memory-b", "memory-a"],
        )

    def test_memory_id_ascending_breaks_final_ties(self):
        query = self._query("alpha")
        second = self._item("alpha second", memory_id="memory-b")
        first = self._item("alpha first", memory_id="memory-a")
        service = _RecordingMemoryService(self._bundle(query, [second, first]))

        result = MemoryQueryService(service).retrieve(query)

        self.assertEqual(
            [item.memory_id for item in result.items],
            ["memory-a", "memory-b"],
        )

    def test_limit_works(self):
        with self._workspace() as context:
            context["memory"].save(self._item("alpha one", memory_id="memory-a"))
            context["memory"].save(self._item("alpha two", memory_id="memory-b"))

            result = context["query"].retrieve(self._query("alpha", limit=1))

            self.assertEqual(len(result.items), 1)
            self.assertEqual(result.total_found, 2)

    def test_active_memories_returned_by_default(self):
        with self._workspace() as context:
            context["memory"].save(
                self._item("alpha active", memory_id="memory-a", status="active")
            )

            result = context["query"].retrieve(self._query("alpha"))

            self.assertEqual([item.memory_id for item in result.items], ["memory-a"])

    def test_superseded_memories_excluded_by_default(self):
        with self._workspace() as context:
            context["memory"].save(
                self._item("alpha active", memory_id="memory-a", status="active")
            )
            context["memory"].save(
                self._item(
                    "alpha superseded",
                    memory_id="memory-b",
                    status="superseded",
                )
            )

            result = context["query"].retrieve(self._query("alpha"))

            self.assertEqual([item.memory_id for item in result.items], ["memory-a"])

    def test_rejected_memories_excluded_by_default(self):
        with self._workspace() as context:
            context["memory"].save(
                self._item("alpha active", memory_id="memory-a", status="active")
            )
            context["memory"].save(
                self._item("alpha rejected", memory_id="memory-b", status="rejected")
            )

            result = context["query"].retrieve(self._query("alpha"))

            self.assertEqual([item.memory_id for item in result.items], ["memory-a"])

    def test_archived_memories_excluded_by_default(self):
        with self._workspace() as context:
            context["memory"].save(
                self._item("alpha active", memory_id="memory-a", status="active")
            )
            context["memory"].save(
                self._item("alpha archived", memory_id="memory-b", status="archived")
            )

            result = context["query"].retrieve(self._query("alpha"))

            self.assertEqual([item.memory_id for item in result.items], ["memory-a"])

    def test_include_non_active_returns_all_statuses(self):
        with self._workspace() as context:
            context["memory"].save(
                self._item("alpha active", memory_id="memory-a", status="active")
            )
            context["memory"].save(
                self._item(
                    "alpha superseded",
                    memory_id="memory-b",
                    status="superseded",
                )
            )
            context["memory"].save(
                self._item("alpha rejected", memory_id="memory-c", status="rejected")
            )
            context["memory"].save(
                self._item("alpha archived", memory_id="memory-d", status="archived")
            )
            query = self._query("alpha")
            query.include_non_active = True

            result = context["query"].retrieve(query)

            self.assertEqual(
                [item.memory_id for item in result.items],
                ["memory-a", "memory-b", "memory-c", "memory-d"],
            )
            self.assertEqual(result.total_found, 4)

    def test_status_filtering_preserves_ordering_and_limits(self):
        query = self._query("alpha", limit=1)
        service = _RecordingMemoryService(
            self._bundle(
                query,
                [
                    self._item(
                        "alpha superseded confident",
                        memory_id="memory-a",
                        confidence=1.0,
                        status="superseded",
                    ),
                    self._item(
                        "alpha active older",
                        memory_id="memory-c",
                        confidence=0.8,
                        created_at="2026-01-01T00:00:00+00:00",
                    ),
                    self._item(
                        "alpha active newer",
                        memory_id="memory-b",
                        confidence=0.8,
                        created_at="2026-02-01T00:00:00+00:00",
                    ),
                ],
            )
        )

        result = MemoryQueryService(service).retrieve(query)

        self.assertEqual([item.memory_id for item in result.items], ["memory-b"])
        self.assertEqual(result.total_found, 3)

    def test_retrieve_returns_provenance_summary_for_returned_items(self):
        with self._workspace() as context:
            context["memory"].save(
                self._item(
                    "alpha one",
                    memory_id="memory-a",
                    packet_id="packet-1",
                    run_id="run-1",
                ),
            )
            context["memory"].save(
                self._item(
                    "alpha two",
                    memory_id="memory-b",
                    packet_id="packet-2",
                    run_id="run-1",
                    artifact_id="artifact-1",
                ),
            )

            result = context["query"].retrieve(self._query("alpha"))

            self.assertEqual(
                result.provenance_summary,
                {
                    "packet_ids": 2,
                    "run_ids": 1,
                    "task_ids": 0,
                    "action_ids": 0,
                    "artifact_ids": 1,
                    "verification_ids": 0,
                },
            )

    def test_retrieve_empty_result_provenance_summary(self):
        with self._workspace() as context:
            result = context["query"].retrieve(self._query("missing"))

            self.assertEqual(
                result.provenance_summary,
                {
                    "packet_ids": 0,
                    "run_ids": 0,
                    "task_ids": 0,
                    "action_ids": 0,
                    "artifact_ids": 0,
                    "verification_ids": 0,
                },
            )

    def test_no_memory_writes(self):
        with self._workspace() as context:
            item = context["memory"].save(self._item("alpha"))
            before = context["path"].read_text(encoding="utf-8")

            context["query"].retrieve(self._query("alpha"))

            after = context["path"].read_text(encoding="utf-8")
            self.assertEqual(after, before)
            self.assertEqual(context["memory"].get(item.memory_id).to_dict(), item.to_dict())

    def test_invalid_inputs_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                MemoryQueryService(object())
            self.assertEqual(str(error.exception), "memory_service_must_be_memory_service")

            with self.assertRaises(ValueError) as error:
                context["query"].retrieve(object())
            self.assertEqual(str(error.exception), "query_must_be_memory_query")

    def _workspace(self):
        return _MemoryQueryWorkspace()

    def _item(
        self,
        title,
        memory_id=None,
        confidence=0.8,
        created_at="2026-01-01T00:00:00+00:00",
        packet_id=None,
        run_id=None,
        task_id=None,
        action_id=None,
        artifact_id=None,
        verification_id=None,
        status="active",
    ):
        kwargs = {}
        if memory_id is not None:
            kwargs["memory_id"] = memory_id
        return MemoryItem(
            memory_kind="semantic",
            scope="project",
            title=title,
            content_text=f"{title} content",
            summary_text=f"{title} summary",
            confidence=confidence,
            created_at=created_at,
            updated_at=created_at,
            packet_id=packet_id,
            run_id=run_id,
            task_id=task_id,
            action_id=action_id,
            artifact_id=artifact_id,
            verification_id=verification_id,
            status=status,
            **kwargs,
        )

    def _query(self, text, limit=10):
        return MemoryQuery(
            query_text=text,
            memory_kinds=[],
            scopes=[],
            limit=limit,
        )

    def _bundle(self, query, items):
        return MemoryBundle(
            query=query,
            items=items,
            total_found=len(items),
        )


class _MemoryQueryWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory.json"
        self.memory = MemoryService(self.path)
        self.query = MemoryQueryService(self.memory)
        return {
            "path": self.path,
            "memory": self.memory,
            "query": self.query,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class _RecordingMemoryService(MemoryService):
    def __init__(self, bundle):
        self.bundle = bundle
        self.search_calls = []

    def search(self, query):
        self.search_calls.append(query)
        return self.bundle


if __name__ == "__main__":
    unittest.main()
