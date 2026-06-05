import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import CondenseReport, MemoryBundle, MemoryItem, MemoryQuery
from core.services.memory_audit import MemoryAuditLog
from core.services.memory_cache import MemoryCache
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_pipeline import MemoryRetrievalPipeline
from core.services.memory_query import MemoryQueryService


class MemoryRetrievalPipelineTests(unittest.TestCase):
    def test_retrieve_returns_bundle(self):
        with self._workspace() as context:
            item = context["memory"].save(self._item("memory-a", "Engine notes"))

            result = context["pipeline"].retrieve(self._query("engine"))

            self.assertIsInstance(result, MemoryBundle)
            self.assertEqual([memory.memory_id for memory in result.items], [item.memory_id])

    def test_retrieve_with_report_returns_bundle_and_report(self):
        with self._workspace() as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))

            result = context["pipeline"].retrieve_with_report(self._query("engine"))

            self.assertIsInstance(result["bundle"], MemoryBundle)
            self.assertIsInstance(result["report"], CondenseReport)
            self.assertEqual(result["report"].source_count, 1)
            self.assertEqual(result["report"].recommended_keep_ids, ["memory-a"])

    def test_services_called_in_order(self):
        calls = []
        query = self._query("engine")
        bundle = self._bundle(query, [self._item("memory-a", "Engine notes")])
        pipeline = MemoryRetrievalPipeline(
            _RecordingMemoryService(),
            _RecordingQueryService(calls, bundle),
            _RecordingCondenseService(calls),
        )

        result = pipeline.retrieve_with_report(query)

        self.assertEqual(calls, ["query_service", "condense_service"])
        self.assertIs(result["bundle"], bundle)

    def test_retrieve_only_calls_query_service(self):
        calls = []
        query = self._query("engine")
        bundle = self._bundle(query, [])
        pipeline = MemoryRetrievalPipeline(
            _RecordingMemoryService(),
            _RecordingQueryService(calls, bundle),
            _RecordingCondenseService(calls),
        )

        result = pipeline.retrieve(query)

        self.assertEqual(calls, ["query_service"])
        self.assertIs(result, bundle)

    def test_no_memory_writes(self):
        with self._workspace() as context:
            item = context["memory"].save(self._item("memory-a", "Engine notes"))
            before = context["path"].read_text(encoding="utf-8")

            context["pipeline"].retrieve_with_report(self._query("engine"))

            after = context["path"].read_text(encoding="utf-8")
            self.assertEqual(after, before)
            self.assertEqual(context["memory"].get(item.memory_id).to_dict(), item.to_dict())

    def test_retrieve_creates_audit_entry_when_enabled(self):
        with self._workspace(audit=True) as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))

            context["pipeline"].retrieve(self._query("engine"))

            entries = context["audit"].list_entries()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["query"]["query_text"], "engine")
            self.assertEqual(entries[0]["result_count"], 1)
            self.assertTrue(entries[0]["timestamp"])

    def test_retrieve_with_report_creates_one_audit_entry_when_enabled(self):
        with self._workspace(audit=True) as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))

            context["pipeline"].retrieve_with_report(self._query("engine"))

            entries = context["audit"].list_entries()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["query"]["query_text"], "engine")
            self.assertEqual(entries[0]["result_count"], 1)

    def test_audit_survives_new_instance(self):
        with self._workspace(audit=True) as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))
            context["pipeline"].retrieve(self._query("engine"))

            restored = MemoryAuditLog(context["audit_path"])

            self.assertEqual(len(restored.list_entries()), 1)

    def test_no_audit_side_effects_when_audit_disabled(self):
        with self._workspace() as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))
            audit_path = Path(context["path"].parent) / "memory_audit.jsonl"

            context["pipeline"].retrieve(self._query("engine"))
            context["pipeline"].retrieve_with_report(self._query("engine"))

            self.assertFalse(audit_path.exists())

    def test_cache_miss_stores_result(self):
        with self._workspace(cache=True) as context:
            context["memory"].save(self._item("memory-a", "Engine notes"))
            query = self._query("engine")

            result = context["pipeline"].retrieve(query)

            self.assertIs(context["cache"].get(context["pipeline"]._cache_key(query)), result)

    def test_cache_hit_reuses_result(self):
        calls = []
        query = self._query("engine")
        bundle = self._bundle(query, [self._item("memory-a", "Engine notes")])
        pipeline = MemoryRetrievalPipeline(
            _RecordingMemoryService(),
            _RecordingQueryService(calls, bundle),
            _RecordingCondenseService(calls),
            cache=MemoryCache(),
        )

        first = pipeline.retrieve(query)
        second = pipeline.retrieve(query)

        self.assertIs(second, first)
        self.assertEqual(calls, ["query_service"])

    def test_retrieve_with_report_reuses_cached_bundle_before_condense(self):
        calls = []
        query = self._query("engine")
        bundle = self._bundle(query, [self._item("memory-a", "Engine notes")])
        pipeline = MemoryRetrievalPipeline(
            _RecordingMemoryService(),
            _RecordingQueryService(calls, bundle),
            _RecordingCondenseService(calls),
            cache=MemoryCache(),
        )

        pipeline.retrieve(query)
        result = pipeline.retrieve_with_report(query)

        self.assertIs(result["bundle"], bundle)
        self.assertEqual(calls, ["query_service", "condense_service"])

    def test_behavior_unchanged_without_cache(self):
        calls = []
        query = self._query("engine")
        bundle = self._bundle(query, [])
        pipeline = MemoryRetrievalPipeline(
            _RecordingMemoryService(),
            _RecordingQueryService(calls, bundle),
            _RecordingCondenseService(calls),
        )

        pipeline.retrieve(query)
        pipeline.retrieve(query)

        self.assertEqual(calls, ["query_service", "query_service"])

    def test_invalid_components_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                MemoryRetrievalPipeline(
                    object(),
                    context["query"],
                    context["condense"],
                )

            self.assertEqual(str(error.exception), "memory_service_must_be_memory_service")

    def test_invalid_audit_log_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                MemoryRetrievalPipeline(
                    context["memory"],
                    context["query"],
                    context["condense"],
                    audit_log=object(),
                )

            self.assertEqual(str(error.exception), "audit_log_must_be_memory_audit_log")

    def test_invalid_cache_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                MemoryRetrievalPipeline(
                    context["memory"],
                    context["query"],
                    context["condense"],
                    cache=object(),
                )

            self.assertEqual(str(error.exception), "cache_must_be_memory_cache")

    def test_invalid_query_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["pipeline"].retrieve(object())

            self.assertEqual(str(error.exception), "query_must_be_memory_query")

    def _workspace(self, audit=False, cache=False):
        return _MemoryPipelineWorkspace(audit=audit, cache=cache)

    def _item(self, memory_id, title):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="semantic",
            scope="project",
            title=title,
            content_text=f"{title} content",
            summary_text=f"{title} summary",
            confidence=0.8,
        )

    def _query(self, text):
        return MemoryQuery(
            query_text=text,
            memory_kinds=[],
            scopes=[],
            limit=10,
        )

    def _bundle(self, query, items):
        return MemoryBundle(
            query=query,
            items=items,
            total_found=len(items),
        )


class _MemoryPipelineWorkspace:
    def __init__(self, audit=False, cache=False):
        self.audit_enabled = audit
        self.cache_enabled = cache

    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory.json"
        self.audit_path = Path(self.temp_dir.name) / "memory_audit.jsonl"
        self.memory = MemoryService(self.path)
        self.query = MemoryQueryService(self.memory)
        self.condense = MemoryCondenseService()
        self.audit = MemoryAuditLog(self.audit_path) if self.audit_enabled else None
        self.cache = MemoryCache() if self.cache_enabled else None
        self.pipeline = MemoryRetrievalPipeline(
            self.memory,
            self.query,
            self.condense,
            audit_log=self.audit,
            cache=self.cache,
        )
        return {
            "path": self.path,
            "audit_path": self.audit_path,
            "audit": self.audit,
            "cache": self.cache,
            "memory": self.memory,
            "query": self.query,
            "condense": self.condense,
            "pipeline": self.pipeline,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class _RecordingMemoryService(MemoryService):
    def __init__(self):
        pass


class _RecordingQueryService(MemoryQueryService):
    def __init__(self, calls, bundle):
        self.calls = calls
        self.bundle = bundle

    def retrieve(self, query):
        self.calls.append("query_service")
        return self.bundle


class _RecordingCondenseService(MemoryCondenseService):
    def __init__(self, calls):
        self.calls = calls

    def condense(self, bundle):
        self.calls.append("condense_service")
        return CondenseReport(
            source_count=len(bundle.items),
            memories_created=0,
            memories_updated=0,
            duration_ms=0,
        )


if __name__ == "__main__":
    unittest.main()
