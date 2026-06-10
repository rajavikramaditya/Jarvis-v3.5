import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.memory import MemoryItem
from core.contracts.v5.memory_view import MemoryInspectionItem, MemoryInspectionSummary
from core.services.memory import MemoryService
from core.services.v5.memory_browser_view import MemoryBrowserViewService


class V5MemoryBrowserViewTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.memory_path = Path(self.temp_dir.name) / "memory.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _service(self) -> MemoryBrowserViewService:
        return MemoryBrowserViewService(memory_path=self.memory_path)

    def _save(self, item: MemoryItem) -> MemoryItem:
        return MemoryService(self.memory_path).save(item)

    def test_empty_memory_source_returns_valid_empty_summary(self):
        summary = self._service().build_inspection_summary()
        self.assertIsInstance(summary, MemoryInspectionSummary)
        self.assertEqual(summary.total_items, 0)

    def test_memory_records_are_indexed_into_v5_contracts(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Run memory",
                content_text="Run succeeded",
                summary_text="Episodic run summary",
                confidence=0.9,
                run_id="run-1",
                source="runtime_reflection",
            ),
        )
        summary = self._service().build_inspection_summary()
        self.assertEqual(summary.total_items, 1)
        self.assertIsInstance(summary.items[0], MemoryInspectionItem)

    def test_provenance_source_reference_is_preserved(self):
        item = self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Run memory",
                content_text="content",
                summary_text="summary",
                confidence=0.7,
                source="runtime_reflection",
                packet_id="packet-1",
            ),
        )
        view = self._service().build_inspection_summary().items[0]
        self.assertEqual(view.provenance_source, "runtime_reflection")
        self.assertIn("memory_store://", view.provenance_reference)
        self.assertIn(item.memory_id, view.provenance_reference)
        self.assertEqual(view.recall_bundle_ref, "packet-1")

    def test_memory_type_category_is_preserved(self):
        self._save(
            MemoryItem(
                memory_kind="working",
                scope="session",
                title="Working note",
                content_text="content",
                summary_text="summary",
                confidence=0.6,
            ),
        )
        item = self._service().build_inspection_summary().items[0]
        self.assertEqual(item.memory_kind, "working")
        self.assertIn("category:working", item.tags)

    def test_confidence_and_relevance_are_preserved_or_unknown(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Confident memory",
                content_text="content",
                summary_text="summary",
                confidence=0.75,
            ),
        )
        tags = self._service().build_inspection_summary().items[0].tags
        self.assertIn("confidence:0.75", tags)
        self.assertIn("relevance:0.75", tags)

    def test_timestamps_are_preserved_if_available(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Timestamped memory",
                content_text="content",
                summary_text="summary",
                confidence=0.5,
                created_at="2026-06-01T00:00:00+00:00",
                updated_at="2026-06-02T00:00:00+00:00",
            ),
        )
        item = self._service().build_inspection_summary().items[0]
        self.assertEqual(item.created_at, "2026-06-01T00:00:00+00:00")
        self.assertIn("updated_at:2026-06-02T00:00:00+00:00", item.tags)

    def test_correction_and_lesson_references_are_preserved(self):
        self._save(
            MemoryItem(
                memory_kind="procedural",
                scope="project",
                title="v4_correction:checkpoint",
                content_text="checkpoint",
                summary_text='{"lesson":"Use PROJECT_STATUS evidence"}',
                confidence=0.8,
                source="v4_user_correction",
                episode_outcome="correction",
            ),
        )
        self._save(
            MemoryItem(
                memory_kind="procedural",
                scope="project",
                title="v4_failure_lesson",
                content_text="Provider failed",
                summary_text='{"lesson":"Verify provider output"}',
                confidence=0.7,
                source="v4_failure_lesson",
                episode_outcome="failure",
            ),
        )
        items = self._service().build_inspection_summary().items
        correction = next(item for item in items if "correction_ref:" in " ".join(item.tags))
        lesson = next(item for item in items if "lesson_ref:" in " ".join(item.tags))
        self.assertIn("lesson_link:correction", correction.tags)
        self.assertIn("lesson_link:stored", lesson.tags)

    def test_conflict_indicator_is_surfaced_if_available(self):
        self._save(
            MemoryItem(
                memory_kind="semantic",
                scope="project",
                title="Conflicting claim",
                content_text="Phase 13 active",
                summary_text="Conflicting checkpoint claim",
                confidence=0.4,
                contradiction_group="checkpoint-conflict-1",
            ),
        )
        item = self._service().build_inspection_summary().items[0]
        self.assertIn("conflict:checkpoint-conflict-1", item.tags)
        self.assertIn("conflict_indicator:present", item.tags)
        self.assertIn("[conflict]", item.summary)

    def test_sensitivity_and_approval_flags_are_surfaced(self):
        self._save(
            MemoryItem(
                memory_kind="procedural",
                scope="project",
                title="Skill candidate",
                content_text="Prompt bundle pattern",
                summary_text="Candidate only",
                confidence=0.6,
                source="v4_skill_candidate",
            ),
        )
        self._save(
            MemoryItem(
                memory_kind="profile",
                scope="user",
                title="Rejected preference",
                content_text="bad preference",
                summary_text="Rejected memory",
                confidence=0.2,
                status="rejected",
            ),
        )
        items = self._service().build_inspection_summary().items
        skill = next(item for item in items if item.memory_kind == "skill_candidate")
        rejected = next(item for item in items if "sensitivity:rejected" in item.tags)
        self.assertIn("approval_needed:true", skill.tags)
        self.assertIn("approval_needed:false", rejected.tags)

    def test_filtering_by_type_works(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Episodic",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
            ),
        )
        self._save(
            MemoryItem(
                memory_kind="working",
                scope="session",
                title="Working",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
            ),
        )
        episodic = self._service().build_inspection_summary(kind_filter="episodic")
        self.assertEqual(len(episodic.items), 1)
        self.assertEqual(episodic.items[0].memory_kind, "episodic")

    def test_stable_sorting_works(self):
        first = self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Older",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
                created_at="2026-01-01T00:00:00+00:00",
            ),
        )
        second = self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Newer",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
                created_at="2026-06-01T00:00:00+00:00",
            ),
        )
        items = self._service().build_inspection_summary(sort_newest_first=True).items
        self.assertEqual(items[0].memory_id, second.memory_id)
        self.assertEqual(items[1].memory_id, first.memory_id)

    def test_missing_source_fails_safely(self):
        missing = Path(self.temp_dir.name) / "missing_memory.json"
        summary = MemoryBrowserViewService(memory_path=missing).build_inspection_summary()
        self.assertEqual(summary.total_items, 0)

    def test_malformed_record_is_skipped_safely(self):
        self.memory_path.write_text(
            json.dumps(
                {
                    "items": [
                        {"memory_id": "bad"},
                        {
                            "memory_id": "good-memory",
                            "memory_kind": "episodic",
                            "scope": "run",
                            "title": "Good",
                            "content_text": "content",
                            "summary_text": "summary",
                            "confidence": 0.8,
                            "created_at": "2026-06-09T00:00:00+00:00",
                            "updated_at": "2026-06-09T00:00:00+00:00",
                        },
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        summary = self._service().build_inspection_summary()
        self.assertEqual(summary.total_items, 1)
        self.assertEqual(summary.items[0].memory_id, "good-memory")

    def test_service_is_read_only(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Read only",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
            ),
        )
        original = self.memory_path.read_text(encoding="utf-8")
        self._service().build_inspection_summary()
        self._service().list_by_kind("episodic")
        self.assertEqual(self.memory_path.read_text(encoding="utf-8"), original)

    def test_no_memory_writes(self):
        with patch.object(MemoryService, "save", side_effect=AssertionError("save must not be called")):
            summary = self._service().build_inspection_summary()
        self.assertEqual(summary.total_items, 0)

    def test_no_memory_edits_or_deletes(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Immutable",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
            ),
        )
        with patch.object(MemoryService, "update_working", side_effect=AssertionError("update forbidden")), patch.object(
            MemoryService,
            "clear_working",
            side_effect=AssertionError("delete forbidden"),
        ):
            self._service().build_inspection_summary()

    def test_no_tool_execution_or_external_calls(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Local only",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
            ),
        )
        with patch("subprocess.run", side_effect=AssertionError("subprocess must not run")), patch(
            "urllib.request.urlopen",
            side_effect=AssertionError("external call must not run"),
        ):
            summary = self._service().build_inspection_summary()
        self.assertEqual(summary.total_items, 1)

    def test_v5_contracts_are_used(self):
        self._save(
            MemoryItem(
                memory_kind="episodic",
                scope="run",
                title="Contract",
                content_text="content",
                summary_text="summary",
                confidence=0.8,
            ),
        )
        summary = self._service().build_inspection_summary()
        restored = MemoryInspectionSummary.from_dict(summary.to_dict())
        self.assertEqual(restored.total_items, 1)

    def test_json_skill_candidate_summary_is_owner_readable(self):
        self._save(
            MemoryItem(
                memory_kind="procedural",
                scope="run",
                title="skill:read_file README.md",
                content_text='{"goal_key": "read_file README.md", "path": "README.md"}',
                summary_text='{"goal_key": "read_file README.md", "path": "README.md", "promotion_status": "candidate"}',
                confidence=0.9,
                run_id="8d2e78a4-eca1-446e-9e15-85bb7b0f5da1",
                source="v4_skill_candidate",
            ),
        )
        item = self._service().build_inspection_summary().items[0]
        self.assertEqual(item.memory_kind, "skill_candidate")
        self.assertIn("Skill candidate", item.summary)
        self.assertIn("read_file README.md", item.summary)
        self.assertNotIn('{"goal_key"', item.summary)

    def test_owner_summary_shortens_run_id(self):
        self._save(
            MemoryItem(
                memory_kind="working",
                scope="session",
                title="Current session focus",
                content_text="read_file README.md",
                summary_text="read_file README.md",
                confidence=0.9,
                run_id="8d2e78a4-eca1-446e-9e15-85bb7b0f5da1",
            ),
        )
        item = self._service().build_inspection_summary().items[0]
        self.assertIn("(run 8d2e78a4)", item.summary)
        self.assertNotIn("8d2e78a4-eca1-446e-9e15-85bb7b0f5da1", item.summary)


if __name__ == "__main__":
    unittest.main()
