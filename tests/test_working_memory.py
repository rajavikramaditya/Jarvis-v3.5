# =========================================================
# FILE: tests/test_working_memory.py
# JARVIS v3.5 - WORKING MEMORY LAYER (audit gap closure)
# =========================================================

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.contracts.memory import MemoryItem
from core.services.memory import (
    DEFAULT_WORKING_TTL_SECONDS,
    MAX_WORKING_CONTENT_LENGTH,
    MAX_WORKING_ITEMS_PER_BUCKET,
    MemoryService,
)
from core.services.recall_planning_context import RecallPlanningContext
from core.services.runtime import AgentRuntime
from core.services.runtime_outcome_harness import RuntimeOutcomeHarness
from core.services.runtime_store import RuntimeStore


class WorkingMemoryTests(unittest.TestCase):
    def _service(self):
        temp_dir = tempfile.TemporaryDirectory()
        path = Path(temp_dir.name) / "memory.json"
        return temp_dir, MemoryService(path)

    def _working_item(
        self,
        *,
        memory_id="working-1",
        scope="session",
        title="Session focus",
        summary="read_file sample.txt",
        run_id=None,
    ):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="working",
            scope=scope,
            title=title,
            content_text=summary,
            summary_text=summary,
            confidence=0.8,
            run_id=run_id,
            source="test",
        )

    def test_save_and_recall_working_memory(self):
        temp_dir, service = self._service()
        with temp_dir:
            saved = service.save_working(
                self._working_item(summary="read_file sample.txt"),
            )
            bundle = service.recall_working(query_text="read_file", limit=5)

            self.assertEqual(saved.memory_kind, "working")
            self.assertEqual(len(bundle.items), 1)
            self.assertEqual(bundle.items[0].memory_id, saved.memory_id)

    def test_working_memory_is_separate_from_episodic(self):
        temp_dir, service = self._service()
        with temp_dir:
            service.save_working(self._working_item(summary="read_file sample.txt"))
            service.save(
                MemoryItem(
                    memory_id="episodic-run-1",
                    memory_kind="episodic",
                    scope="run",
                    title="read_file sample.txt",
                    content_text="read_file sample.txt",
                    summary_text="success: read_file sample.txt",
                    confidence=1.0,
                    run_id="run-1",
                    source="runtime_lifecycle_orchestrator",
                ),
            )

            working = service.list_by_kind("working")
            episodic = service.list_by_kind("episodic")

            self.assertEqual(len(working), 1)
            self.assertEqual(len(episodic), 1)
            self.assertNotEqual(working[0].memory_id, episodic[0].memory_id)

    def test_update_working_preserves_provenance(self):
        temp_dir, service = self._service()
        with temp_dir:
            saved = service.save_working(
                self._working_item(
                    memory_id="working-update-1",
                    summary="initial focus",
                    run_id="run-1",
                    scope="run",
                ),
            )
            updated = service.update_working(
                saved.memory_id,
                summary_text="updated focus",
            )

            self.assertEqual(updated.summary_text, "updated focus")
            self.assertEqual(updated.run_id, "run-1")
            self.assertEqual(updated.source, "test")

    def test_clear_working_archives_matching_items(self):
        temp_dir, service = self._service()
        with temp_dir:
            service.save_working(
                self._working_item(
                    memory_id="working-run-1",
                    scope="run",
                    run_id="run-1",
                ),
            )
            service.save_working(
                self._working_item(
                    memory_id="working-session-1",
                    scope="session",
                ),
            )

            cleared = service.clear_working(run_id="run-1", scope="run")

            self.assertEqual(cleared["cleared_count"], 1)
            self.assertEqual(len(service.recall_working(scope="run", run_id="run-1").items), 0)
            self.assertEqual(len(service.recall_working(scope="session").items), 1)

    def test_expire_working_archives_old_items(self):
        temp_dir, service = self._service()
        with temp_dir:
            stale_time = (
                datetime.now(timezone.utc) - timedelta(seconds=DEFAULT_WORKING_TTL_SECONDS + 60)
            ).isoformat()
            service.save(
                MemoryItem(
                    memory_id="working-stale",
                    memory_kind="working",
                    scope="session",
                    title="Stale focus",
                    content_text="stale",
                    summary_text="stale",
                    confidence=0.5,
                    updated_at=stale_time,
                    created_at=stale_time,
                    source="test",
                ),
            )
            service.save_working(self._working_item(memory_id="working-fresh"))

            expired = service.expire_working(max_age_seconds=DEFAULT_WORKING_TTL_SECONDS)

            self.assertEqual(expired["expired_count"], 1)
            self.assertEqual(len(service.recall_working(query_text="stale").items), 0)
            self.assertEqual(len(service.recall_working(query_text="read_file").items), 1)

    def test_working_bucket_enforces_max_items(self):
        temp_dir, service = self._service()
        with temp_dir:
            for index in range(MAX_WORKING_ITEMS_PER_BUCKET + 2):
                service.save_working(
                    self._working_item(
                        memory_id=f"working-session-{index}",
                        summary=f"focus {index}",
                    ),
                )

            active = service.list_by_kind("working")
            self.assertLessEqual(len(active), MAX_WORKING_ITEMS_PER_BUCKET)

    def test_working_content_length_rejected(self):
        temp_dir, service = self._service()
        with temp_dir:
            long_content = "x" * (MAX_WORKING_CONTENT_LENGTH + 1)
            with self.assertRaises(ValueError) as error:
                service.save_working(
                    self._working_item(summary=long_content),
                )
            self.assertEqual(str(error.exception), "working_content_too_long")

    def test_recall_planning_context_includes_bounded_working_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            (base / "sample.txt").write_text("body", encoding="utf-8")
            memory = MemoryService(str(Path(tmp) / "memory.json"))
            runtime = AgentRuntime(RuntimeStore(str(Path(tmp) / "store.json")))
            harness = RuntimeOutcomeHarness(runtime, memory)

            harness.run({"goal": "read_file", "path": "sample.txt"}, str(base))

            context = RecallPlanningContext(memory, runtime).build(
                {"goal": "read_file", "path": "sample.txt"},
            )

            working = context["recall_bundle"]["working"]
            self.assertGreaterEqual(working["count"], 1)
            self.assertLessEqual(working["count"], RecallPlanningContext.MAX_WORKING_ITEMS)
            self.assertNotIn("content_text", working["items"][0])
            influence_types = {
                entry["influence_type"] for entry in context["memory_influence"]["influences"]
            }
            self.assertIn("prior_working", influence_types)


if __name__ == "__main__":
    unittest.main()
