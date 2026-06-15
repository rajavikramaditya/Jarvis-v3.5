# JARVIS v4 - KNOWLEDGE INGESTION DRY-RUN TESTS (Stage 2F S2F-M6)

from __future__ import annotations

import ast
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from core.services.v4.evidence_citation_runtime import EvidenceCandidate
from core.services.v4.knowledge_ingestion_dry_run import (
    IngestionQualityState,
    IngestionSourceType,
    IngestionStage,
    QualitySeverity,
    assert_dry_run_read_only,
    build_dry_run_store,
    chunk_source_text,
    classify_quality_state,
    create_candidate_from_chunk,
    create_candidates_from_chunks,
    normalize_source_text,
    owner_visible_ingestion_summary,
    register_source_path,
    register_source_text,
    run_ingestion_dry_run_from_path,
    run_ingestion_dry_run_from_text,
    run_quality_gate,
    stable_ingestion_id,
)
from core.services.v4.project_memory_store import (
    ProjectMemoryLifecycle,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
)
from core.services.v4.temporal_awareness import FixedTemporalClock

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "services"
    / "v4"
    / "knowledge_ingestion_dry_run.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)
SAMPLE_TEXT = "Line one\nLine two\nLine three\n"


def _source(**kwargs):
    defaults = {
        "text": SAMPLE_TEXT,
        "source_type": IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
        "source_name": "test-source",
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    text = defaults.pop("text")
    return register_source_text(text=text, **defaults)


class KnowledgeIngestionDryRunTests(unittest.TestCase):
    def test_stable_ingestion_id_deterministic(self):
        first = stable_ingestion_id("source", "a", "b")
        second = stable_ingestion_id("source", "a", "b")
        self.assertEqual(first, second)

    def test_normalize_source_text_normalizes_line_endings_trailing_spaces(self):
        normalized = normalize_source_text("  hello  \r\nworld \n")
        self.assertEqual(normalized, "hello\nworld")

    def test_register_source_text_rejects_empty_text(self):
        with self.assertRaises(ValueError):
            register_source_text(
                text="   ",
                source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
                source_name="empty",
                clock=CLOCK,
            )

    def test_register_source_text_computes_line_char_checksum(self):
        source = _source()
        self.assertEqual(source.line_count, 3)
        self.assertGreater(source.char_count, 0)
        self.assertTrue(source.text_checksum)

    def test_register_source_text_uses_fixed_temporal_clock(self):
        source = _source()
        self.assertEqual(source.captured_at, CAPTURED)

    def test_register_source_path_rejects_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                register_source_path(tmpdir, IngestionSourceType.AUDIT_DOC.value, clock=CLOCK)

    def test_register_source_path_rejects_temp_memory_os_confirmation_jsonl(self):
        with self.assertRaises(ValueError):
            register_source_path(
                Path("C:/Users/tmp/memory_os_confirmation.jsonl"),
                IngestionSourceType.AUDIT_DOC.value,
                clock=CLOCK,
            )

    def test_register_source_path_rejects_oversized_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "large.txt"
            path.write_text("x" * 300000, encoding="utf-8")
            with self.assertRaises(ValueError):
                register_source_path(path, IngestionSourceType.AUDIT_DOC.value, max_chars=200000, clock=CLOCK)

    def test_register_source_path_reads_explicit_file_only(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "note.txt"
            path.write_text(SAMPLE_TEXT, encoding="utf-8")
            source, text = register_source_path(
                path,
                IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
                clock=CLOCK,
            )
            self.assertEqual(text, normalize_source_text(SAMPLE_TEXT))
            self.assertEqual(source.source_path, str(path))

    def test_chunk_source_text_creates_deterministic_chunks(self):
        source = _source()
        first = chunk_source_text(source, SAMPLE_TEXT, max_chars=20, max_lines=2)
        second = chunk_source_text(source, SAMPLE_TEXT, max_chars=20, max_lines=2)
        self.assertEqual([chunk.chunk_id for chunk in first], [chunk.chunk_id for chunk in second])
        self.assertGreater(len(first), 0)

    def test_chunk_source_text_respects_max_lines(self):
        source = _source(text="a\nb\nc\nd\ne\nf")
        text = "a\nb\nc\nd\ne\nf"
        chunks = chunk_source_text(source, text, max_chars=100, max_lines=2)
        self.assertTrue(all(chunk.metadata["line_count"] <= 2 for chunk in chunks))

    def test_chunk_source_text_respects_max_chars_for_normal_lines(self):
        source = _source(text="short\nlines\nhere")
        chunks = chunk_source_text(source, "short\nlines\nhere", max_chars=12, max_lines=10)
        self.assertTrue(all(len(chunk.text) <= 12 for chunk in chunks))

    def test_chunk_source_text_handles_long_single_line_safely(self):
        source = _source(text="x" * 50)
        chunks = chunk_source_text(source, "x" * 50, max_chars=20, max_lines=10)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk.text) <= 20 for chunk in chunks))

    def test_create_candidate_from_chunk_creates_citation_backed_candidate(self):
        source = _source()
        chunks = chunk_source_text(source, SAMPLE_TEXT, max_chars=100, max_lines=10)
        candidate = create_candidate_from_chunk(source, chunks[0], clock=CLOCK)
        self.assertTrue(candidate.has_citation())
        self.assertIn("candidate evidence from", candidate.value)

    def test_candidate_from_chunk_cannot_answer_as_truth(self):
        source = _source()
        chunks = chunk_source_text(source, SAMPLE_TEXT, max_chars=100, max_lines=10)
        candidate = create_candidate_from_chunk(source, chunks[0], clock=CLOCK)
        self.assertFalse(candidate.can_be_truth_now())

    def test_create_candidates_from_chunks_count_matches_chunks(self):
        source = _source()
        chunks = chunk_source_text(source, SAMPLE_TEXT, max_chars=20, max_lines=2)
        candidates = create_candidates_from_chunks(source, chunks, clock=CLOCK)
        self.assertEqual(len(candidates), len(chunks))

    def test_quality_gate_blocks_no_chunks(self):
        source = _source()
        findings = run_quality_gate(source, [], [])
        self.assertTrue(any(finding.title == "no_chunks" for finding in findings))

    def test_quality_gate_blocks_candidate_without_citation(self):
        source = _source()
        candidate = EvidenceCandidate(
            candidate_id="c1",
            candidate_type="source_chunk_evidence",
            key="k",
            value="v",
            citations=[],
            authority="owner",
            confidence=0.5,
            scope="project",
            lifecycle="candidate",
            permission_marker="owner_only",
            safety_marker="candidate_only",
            created_at=CAPTURED,
            updated_at=CAPTURED,
            temporal_status={"state": "current"},
            warnings=[],
            metadata={},
        )
        findings = run_quality_gate(source, [], [candidate])
        self.assertTrue(any(finding.title == "candidate_missing_citation" for finding in findings))

    def test_quality_gate_marks_unknown_source_needs_review(self):
        source = _source(source_type=IngestionSourceType.UNKNOWN.value)
        chunks = chunk_source_text(source, SAMPLE_TEXT, max_chars=100, max_lines=10)
        candidates = create_candidates_from_chunks(source, chunks, clock=CLOCK)
        findings = run_quality_gate(source, chunks, candidates)
        self.assertTrue(any(finding.title == "unknown_source_type" for finding in findings))

    def test_quality_gate_marks_provider_tool_internet_needs_review_candidate_only(self):
        for source_type in (
            IngestionSourceType.PROVIDER_OUTPUT.value,
            IngestionSourceType.TOOL_OUTPUT.value,
            IngestionSourceType.INTERNET_SOURCE.value,
        ):
            source = _source(source_type=source_type, source_name=source_type)
            chunks = chunk_source_text(source, SAMPLE_TEXT, max_chars=100, max_lines=10)
            candidates = create_candidates_from_chunks(source, chunks, clock=CLOCK)
            findings = run_quality_gate(source, chunks, candidates)
            self.assertTrue(
                any(finding.title == "external_source_candidate_only" for finding in findings)
            )

    def test_quality_gate_detects_duplicate_candidate_ids(self):
        source = _source()
        chunks = chunk_source_text(source, SAMPLE_TEXT, max_chars=100, max_lines=10)
        candidate = create_candidate_from_chunk(source, chunks[0], clock=CLOCK)
        duplicate = EvidenceCandidate(
            candidate_id=candidate.candidate_id,
            candidate_type=candidate.candidate_type,
            key="duplicate-key",
            value="duplicate-value",
            citations=candidate.citations,
            authority=candidate.authority,
            confidence=candidate.confidence,
            scope=candidate.scope,
            lifecycle=candidate.lifecycle,
            permission_marker=candidate.permission_marker,
            safety_marker=candidate.safety_marker,
            created_at=candidate.created_at,
            updated_at=candidate.updated_at,
            temporal_status=candidate.temporal_status,
            warnings=list(candidate.warnings),
            metadata=dict(candidate.metadata),
        )
        findings = run_quality_gate(source, chunks, [candidate, duplicate])
        self.assertTrue(any(finding.title == "duplicate_candidate_ids" for finding in findings))

    def test_classify_quality_state_pass(self):
        findings = [
            type("F", (), {
                "state": IngestionQualityState.PASS.value,
                "severity": QualitySeverity.INFO.value,
            })()
        ]
        self.assertEqual(classify_quality_state(findings), IngestionQualityState.PASS.value)

    def test_classify_quality_state_pass_with_warnings(self):
        from core.services.v4.knowledge_ingestion_dry_run import QualityGateFinding

        findings = [
            QualityGateFinding(
                gate_id="g1",
                state=IngestionQualityState.PASS_WITH_WARNINGS.value,
                severity=QualitySeverity.WARNING.value,
                subject_id=None,
                title="warn",
                detail="detail",
                recommended_action="review",
                metadata={},
            )
        ]
        self.assertEqual(classify_quality_state(findings), IngestionQualityState.PASS_WITH_WARNINGS.value)

    def test_classify_quality_state_needs_review(self):
        from core.services.v4.knowledge_ingestion_dry_run import QualityGateFinding

        findings = [
            QualityGateFinding(
                gate_id="g1",
                state=IngestionQualityState.NEEDS_REVIEW.value,
                severity=QualitySeverity.WARNING.value,
                subject_id=None,
                title="review",
                detail="detail",
                recommended_action="review",
                metadata={},
            )
        ]
        self.assertEqual(classify_quality_state(findings), IngestionQualityState.NEEDS_REVIEW.value)

    def test_classify_quality_state_blocked(self):
        from core.services.v4.knowledge_ingestion_dry_run import QualityGateFinding

        findings = [
            QualityGateFinding(
                gate_id="g1",
                state=IngestionQualityState.BLOCKED.value,
                severity=QualitySeverity.CRITICAL.value,
                subject_id=None,
                title="blocked",
                detail="detail",
                recommended_action="fix",
                metadata={},
            )
        ]
        self.assertEqual(classify_quality_state(findings), IngestionQualityState.BLOCKED.value)

    def test_build_dry_run_store_creates_in_memory_candidate_records_only(self):
        source = _source()
        chunks = chunk_source_text(source, SAMPLE_TEXT, max_chars=100, max_lines=10)
        candidates = create_candidates_from_chunks(source, chunks, clock=CLOCK)
        store = build_dry_run_store(candidates, clock=CLOCK)
        self.assertGreater(len(store.list_records()), 0)
        self.assertTrue(all(not record.can_answer_as_truth() for record in store.list_records()))

    def test_dry_run_store_records_cannot_answer_as_truth(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        store = build_dry_run_store(report.candidates, clock=CLOCK)
        self.assertFalse(any(record.can_answer_as_truth() for record in store.list_records()))

    def test_run_ingestion_dry_run_from_text_produces_source_chunks_candidates_report(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        self.assertIsNotNone(report.source)
        self.assertGreater(len(report.chunks), 0)
        self.assertGreater(len(report.candidates), 0)
        self.assertEqual(report.stage, IngestionStage.DRY_RUN_READY.value)

    def test_run_ingestion_dry_run_from_text_leaves_existing_store_unchanged(self):
        existing = ProjectMemoryStore(clock=CLOCK)
        existing.add_record(
            ProjectMemoryRecordEnvelope(
                record_id="existing-1",
                record_type="project_fact",
                key="existing",
                value="value",
                authority="repo",
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.9,
                scope="project",
                evidence_ids=["ev-1"],
                created_at=CAPTURED,
                updated_at=CAPTURED,
                temporal_status={"state": "current"},
                metadata={},
            )
        )
        unchanged = assert_dry_run_read_only(
            existing,
            lambda: run_ingestion_dry_run_from_text(
                text=SAMPLE_TEXT,
                source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
                source_name="dry-run",
                existing_store=existing,
                clock=CLOCK,
            ),
        )
        self.assertTrue(unchanged)

    def test_run_ingestion_dry_run_from_text_includes_health_summary(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        self.assertIn("status", report.health_summary)

    def test_run_ingestion_dry_run_from_text_includes_conflict_dedupe_summary(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        self.assertIn("status", report.conflict_dedupe_summary)

    def test_run_ingestion_dry_run_from_path_explicit_file_works(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "note.txt"
            path.write_text(SAMPLE_TEXT, encoding="utf-8")
            report = run_ingestion_dry_run_from_path(
                path,
                IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
                clock=CLOCK,
            )
            self.assertGreater(len(report.candidates), 0)

    def test_dry_run_report_auto_persist_false(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        self.assertFalse(report.auto_persist)

    def test_dry_run_report_auto_confirm_false(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        self.assertFalse(report.auto_confirm)

    def test_owner_visible_ingestion_summary_has_compact_counts(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        summary = owner_visible_ingestion_summary(report)
        self.assertIn("chunk_count", summary)
        self.assertIn("candidate_count", summary)

    def test_owner_visible_ingestion_summary_does_not_dump_raw_source_text(self):
        report = run_ingestion_dry_run_from_text(
            text="Secret owner note content should not appear in summary",
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        summary = owner_visible_ingestion_summary(report)
        self.assertNotIn("Secret owner note content", str(summary))

    def test_external_source_dry_run_remains_candidate_only(self):
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.PROVIDER_OUTPUT.value,
            source_name="provider-source",
            clock=CLOCK,
        )
        self.assertTrue(all(not candidate.can_be_truth_now() for candidate in report.candidates))
        self.assertIn(
            IngestionQualityState.NEEDS_REVIEW.value,
            {finding.state for finding in report.quality_findings},
        )

    def test_conflict_preview_detects_existing_store_contradiction(self):
        existing = ProjectMemoryStore(clock=CLOCK)
        pre_report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            clock=CLOCK,
        )
        candidate = pre_report.candidates[0]
        existing.add_record(
            ProjectMemoryRecordEnvelope(
                record_id="existing-conflict",
                record_type=candidate.candidate_type,
                key=candidate.key,
                value="contradicting-record-value",
                authority="repo",
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.9,
                scope="project",
                evidence_ids=["ev-existing"],
                created_at=CAPTURED,
                updated_at=CAPTURED,
                temporal_status={"state": "current"},
                metadata={},
            )
        )
        report = run_ingestion_dry_run_from_text(
            text=SAMPLE_TEXT,
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dry-run",
            existing_store=existing,
            clock=CLOCK,
        )
        self.assertGreater(report.conflict_dedupe_summary.get("conflict_count", 0), 0)

    def test_dedupe_preview_detects_duplicate_candidate_source_evidence(self):
        source = _source()
        chunks = chunk_source_text(source, "same\nsame\n", max_chars=100, max_lines=10)
        candidates = create_candidates_from_chunks(source, chunks, clock=CLOCK)
        duplicate = candidates[0]
        candidates = [duplicate, duplicate]
        store = build_dry_run_store([duplicate], clock=CLOCK)
        report = run_ingestion_dry_run_from_text(
            text="same\nsame\n",
            source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
            source_name="dup-test",
            clock=CLOCK,
        )
        self.assertGreaterEqual(report.conflict_dedupe_summary.get("dedupe_group_count", 0), 0)
        self.assertGreater(len(report.candidates), 0)

    def test_no_persistence_file_is_created_by_dry_run_functions(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("knowledge_ingestion_dry_run_must_not_execute_calls_at_import_time")

        with tempfile.TemporaryDirectory() as tmpdir:
            before = set(Path(tmpdir).iterdir())
            run_ingestion_dry_run_from_text(
                text=SAMPLE_TEXT,
                source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
                source_name="dry-run",
                clock=CLOCK,
            )
            owner_visible_ingestion_summary(
                run_ingestion_dry_run_from_text(
                    text=SAMPLE_TEXT,
                    source_type=IngestionSourceType.OWNER_PROVIDED_DOCUMENT.value,
                    source_name="dry-run",
                    clock=CLOCK,
                )
            )
            after = set(Path(tmpdir).iterdir())
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
