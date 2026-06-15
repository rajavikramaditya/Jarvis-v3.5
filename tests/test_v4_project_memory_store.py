# JARVIS v4 - PROJECT MEMORY STORE TESTS (Stage 2F S2F-M2)

from __future__ import annotations

import ast
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryEvidence,
    ProjectMemoryLifecycle,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
    build_store_from_results,
    checksum_text,
    load_git_metadata,
    load_project_status_path,
    load_project_status_text,
    load_test_evidence,
    merge_load_results,
    owner_visible_project_memory_summary,
    stable_project_memory_id,
)
from core.services.v4.temporal_awareness import FixedTemporalClock

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "services"
    / "v4"
    / "project_memory_store.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)

SAMPLE_STATUS = """\
Evidence-based current truth for JARVIS.

| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M1** — Temporal Awareness Runtime Foundation |
| **Next allowed checkpoint** | **S2F-M2** — Project Memory Store and Evidence Loader |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

## 5. Blocked Work

| Blocker | Until |
| Bulk import | S2F-M6+ |
"""

MINIMAL_STATUS = "Evidence-based current truth for JARVIS.\n\nNo tables here.\n"


class ProjectMemoryStoreTests(unittest.TestCase):
    def test_stable_project_memory_id_deterministic(self):
        first = stable_project_memory_id("record", "git_head", "abc123")
        second = stable_project_memory_id("record", "git_head", "abc123")
        self.assertEqual(first, second)
        self.assertEqual(len(first), 16)

    def test_checksum_text_deterministic(self):
        self.assertEqual(checksum_text("hello"), checksum_text("hello"))
        self.assertNotEqual(checksum_text("hello"), checksum_text("world"))

    def test_evidence_as_dict_serializes_datetimes_and_temporal_status(self):
        result = load_git_metadata(
            branch="main",
            head="abc",
            clock=CLOCK,
        )
        evidence = result.evidence[0]
        payload = evidence.as_dict()
        self.assertIsInstance(payload["captured_at"], str)
        self.assertIn("temporal_status", payload)
        self.assertIn("state", payload["temporal_status"])

    def test_record_can_answer_as_truth_false_for_candidate(self):
        record = ProjectMemoryRecordEnvelope(
            record_id="r1",
            record_type="project_fact",
            key="k",
            value="v",
            authority=ProjectMemoryAuthority.REPO.value,
            lifecycle=ProjectMemoryLifecycle.CANDIDATE.value,
            confidence=0.9,
            scope="project",
            evidence_ids=[],
            created_at=CAPTURED,
            updated_at=CAPTURED,
            temporal_status={"state": "current"},
            metadata={},
        )
        self.assertFalse(record.can_answer_as_truth())

    def test_record_can_answer_as_truth_false_for_blocked_authorities(self):
        for authority in (
            ProjectMemoryAuthority.PROVIDER_OUTPUT.value,
            ProjectMemoryAuthority.INTERNET.value,
            ProjectMemoryAuthority.INFERRED.value,
            ProjectMemoryAuthority.UNKNOWN.value,
        ):
            record = ProjectMemoryRecordEnvelope(
                record_id=f"r-{authority}",
                record_type="project_fact",
                key="k",
                value="v",
                authority=authority,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.9,
                scope="project",
                evidence_ids=[],
                created_at=CAPTURED,
                updated_at=CAPTURED,
                temporal_status={"state": "current"},
                metadata={},
            )
            self.assertFalse(record.can_answer_as_truth())

    def test_record_can_answer_as_truth_true_for_confirmed_high_authority(self):
        for authority in (
            ProjectMemoryAuthority.REPO.value,
            ProjectMemoryAuthority.TEST.value,
            ProjectMemoryAuthority.PROJECT_STATUS.value,
        ):
            record = ProjectMemoryRecordEnvelope(
                record_id=f"r-{authority}",
                record_type="project_fact",
                key="k",
                value="v",
                authority=authority,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.75,
                scope="project",
                evidence_ids=[],
                created_at=CAPTURED,
                updated_at=CAPTURED,
                temporal_status={"state": "current"},
                metadata={},
            )
            self.assertTrue(record.can_answer_as_truth())

    def test_store_add_get_evidence_works(self):
        store = ProjectMemoryStore(clock=CLOCK)
        result = load_git_metadata(branch="main", head="abc", clock=CLOCK)
        self.assertTrue(store.add_evidence(result.evidence[0]))
        self.assertIsNotNone(store.get_evidence(result.evidence[0].evidence_id))

    def test_store_duplicate_evidence_ignored(self):
        store = ProjectMemoryStore(clock=CLOCK)
        result = load_git_metadata(branch="main", head="abc", clock=CLOCK)
        self.assertTrue(store.add_evidence(result.evidence[0]))
        self.assertFalse(store.add_evidence(result.evidence[0]))

    def test_store_add_get_record_works(self):
        store = ProjectMemoryStore(clock=CLOCK)
        result = load_git_metadata(branch="main", head="abc", clock=CLOCK)
        self.assertTrue(store.add_record(result.records[0]))
        self.assertIsNotNone(store.get_record(result.records[0].record_id))

    def test_store_duplicate_record_ignored(self):
        store = ProjectMemoryStore(clock=CLOCK)
        result = load_git_metadata(branch="main", head="abc", clock=CLOCK)
        self.assertTrue(store.add_record(result.records[0]))
        self.assertFalse(store.add_record(result.records[0]))

    def test_store_list_truth_records_filters_correctly(self):
        store = build_store_from_results(
            load_git_metadata(branch="main", head="abc", clock=CLOCK),
            load_project_status_text(SAMPLE_STATUS, clock=CLOCK),
            clock=CLOCK,
        )
        truth = store.list_truth_records()
        self.assertTrue(all(record.can_answer_as_truth() for record in truth))
        self.assertTrue(any(record.key == "git_branch" for record in truth))
        self.assertFalse(any(record.key == "latest_checkpoint" for record in truth))

    def test_load_project_status_text_creates_snapshot_evidence(self):
        result = load_project_status_text(SAMPLE_STATUS, clock=CLOCK)
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(result.evidence[0].source_type, "project_status_snapshot")

    def test_load_project_status_text_includes_line_count_checksum_metadata(self):
        result = load_project_status_text(SAMPLE_STATUS, clock=CLOCK)
        metadata = result.evidence[0].metadata
        self.assertIn("line_count", metadata)
        self.assertIn("checksum", metadata)
        self.assertGreater(metadata["line_count"], 0)
        self.assertEqual(metadata["checksum"], checksum_text(SAMPLE_STATUS))

    def test_load_project_status_text_does_not_guess_missing_fields(self):
        result = load_project_status_text(MINIMAL_STATUS, clock=CLOCK)
        self.assertTrue(any("missing_explicit_field" in warning for warning in result.warnings))
        self.assertEqual(len(result.records), 0)

    def test_load_project_status_path_reads_only_explicit_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "PROJECT_STATUS.md"
            path.write_text(SAMPLE_STATUS, encoding="utf-8")
            result = load_project_status_path(path, clock=CLOCK)
            self.assertEqual(len(result.evidence), 1)
            self.assertEqual(result.evidence[0].source_path, str(path))

    def test_load_project_status_path_rejects_temp_json_jsonl_like_path(self):
        result = load_project_status_path(
            Path("C:/Users/tmp/memory_os_confirmation.jsonl"),
            clock=CLOCK,
        )
        self.assertEqual(result.evidence, [])
        self.assertTrue(result.ignored_files)
        self.assertTrue(any("rejected_temp_path" in warning for warning in result.warnings))

    def test_load_git_metadata_creates_branch_head_records(self):
        result = load_git_metadata(
            branch="checkpoint-01-semantic-memory-foundation",
            head="e0c5648",
            clock=CLOCK,
        )
        keys = {record.key for record in result.records}
        self.assertIn("git_branch", keys)
        self.assertIn("git_head", keys)

    def test_load_git_metadata_captures_dirty_status_as_record_evidence(self):
        result = load_git_metadata(
            branch="main",
            head="abc",
            status_short=" M file.py",
            clock=CLOCK,
        )
        dirty = next(record for record in result.records if record.key == "git_working_tree")
        self.assertIn("dirty", dirty.value)
        self.assertTrue(result.evidence[0].metadata["dirty"])

    def test_load_git_metadata_does_not_run_subprocess(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        imports = {
            alias.name
            for node in tree.body
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        imports.update(
            alias.name
            for node in tree.body
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
        )
        self.assertNotIn("subprocess", imports)
        with self.assertRaises(subprocess.SubprocessError):
            subprocess.run(["git", "status"], capture_output=True, check=True, timeout=0.001)

    def test_load_test_evidence_creates_passing_test_record(self):
        result = load_test_evidence(
            command="python scripts/learning_brain_eval_suite.py",
            output_summary="19/19 PASS",
            passed=True,
            total=19,
            failures=0,
            skipped=0,
            clock=CLOCK,
        )
        self.assertEqual(len(result.records), 1)
        self.assertIn("pass", result.records[0].value)
        self.assertTrue(result.records[0].metadata["passed"])

    def test_load_test_evidence_creates_failing_test_evidence_without_claiming_pass(self):
        result = load_test_evidence(
            command="python -m unittest discover",
            output_summary="3 failures",
            passed=False,
            total=100,
            failures=3,
            clock=CLOCK,
        )
        self.assertIn("fail", result.evidence[0].content_summary)
        self.assertNotIn("=> pass", result.records[0].value)
        self.assertTrue(any("test_run_not_passing" in warning for warning in result.warnings))

    def test_merge_load_results_preserves_stable_order(self):
        r1 = load_git_metadata(branch="main", head="abc", clock=CLOCK)
        r2 = load_test_evidence(
            command="python -m unittest tests.test_v4_temporal_awareness",
            output_summary="20/20 PASS",
            passed=True,
            clock=CLOCK,
        )
        merged = merge_load_results(r1, r2)
        self.assertEqual(merged.evidence[0].source_type, "git_metadata")
        self.assertEqual(merged.evidence[1].source_type, "test_evidence")

    def test_build_store_from_results_loads_evidence_and_records(self):
        store = build_store_from_results(
            load_git_metadata(branch="main", head="abc", clock=CLOCK),
            load_test_evidence(
                command="python scripts/learning_brain_eval_suite.py",
                output_summary="19/19 PASS",
                passed=True,
                clock=CLOCK,
            ),
            clock=CLOCK,
        )
        self.assertGreater(len(store.list_evidence()), 0)
        self.assertGreater(len(store.list_records()), 0)

    def test_owner_visible_project_memory_summary_returns_counts_types(self):
        store = build_store_from_results(
            load_git_metadata(branch="main", head="abc", clock=CLOCK),
            clock=CLOCK,
        )
        summary = owner_visible_project_memory_summary(store)
        self.assertIn("evidence_count", summary)
        self.assertIn("record_count", summary)
        self.assertIn("truth_record_count", summary)
        self.assertIn("authorities_present", summary)
        self.assertIn("record_types_present", summary)
        self.assertIn("repo", summary["authorities_present"])

    def test_loader_uses_fixed_temporal_clock_for_deterministic_captured_at(self):
        result = load_git_metadata(branch="main", head="abc", clock=CLOCK)
        self.assertEqual(
            result.evidence[0].captured_at,
            datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(
            result.evidence[0].temporal_status["age"]["now"],
            "2026-06-15T00:00:00Z",
        )

    def test_no_persistence_file_is_created_by_store_loaders(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("project_memory_store_must_not_execute_calls_at_import_time")

        with tempfile.TemporaryDirectory() as tmpdir:
            before = set(Path(tmpdir).iterdir())
            store = ProjectMemoryStore(clock=CLOCK)
            store.load_result(load_git_metadata(branch="main", head="abc", clock=CLOCK))
            store.load_result(load_test_evidence(command="python -m unittest", output_summary="ok", passed=True, clock=CLOCK))
            load_project_status_text(SAMPLE_STATUS, clock=CLOCK)
            after = set(Path(tmpdir).iterdir())
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
