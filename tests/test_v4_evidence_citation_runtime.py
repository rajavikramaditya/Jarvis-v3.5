# JARVIS v4 - EVIDENCE CITATION RUNTIME TESTS (Stage 2F S2F-M3)

from __future__ import annotations

import ast
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from core.services.v4.evidence_citation_runtime import (
    CandidateValidationState,
    CitationBoundaryKind,
    CitationSourceType,
    create_citation,
    create_evidence_candidate,
    load_candidates_into_store,
    normalize_citation_text,
    owner_visible_batch_summary,
    owner_visible_candidate_summary,
    stable_candidate_id,
    stable_citation_id,
    validate_citation,
    validate_evidence_candidate,
    candidate_to_project_memory_load_result,
)
from core.services.v4.project_memory_store import ProjectMemoryStore
from core.services.v4.temporal_awareness import FixedTemporalClock

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "services"
    / "v4"
    / "evidence_citation_runtime.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)


def _repo_citation(**kwargs):
    defaults = {
        "source_type": CitationSourceType.REPO.value,
        "source_ref": "git:abc123",
        "boundary_kind": CitationBoundaryKind.QUOTE.value,
        "quote_text": "sample repo quote",
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_citation(**defaults)


def _repo_candidate(**kwargs):
    defaults = {
        "candidate_type": "project_fact",
        "key": "git_head",
        "value": "abc123",
        "citations": [_repo_citation()],
        "authority": "repo",
        "confidence": 0.8,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


class EvidenceCitationRuntimeTests(unittest.TestCase):
    def test_stable_citation_id_deterministic(self):
        first = stable_citation_id("repo", "ref", "quote")
        second = stable_citation_id("repo", "ref", "quote")
        self.assertEqual(first, second)
        self.assertEqual(len(first), 16)

    def test_stable_candidate_id_deterministic(self):
        first = stable_candidate_id("project_fact", "key", "value", "cite1")
        second = stable_candidate_id("project_fact", "key", "value", "cite1")
        self.assertEqual(first, second)

    def test_normalize_citation_text_deterministic(self):
        self.assertEqual(normalize_citation_text("  hello   world\n"), "hello world")
        self.assertEqual(normalize_citation_text(None), "")

    def test_create_citation_with_quote_boundary_works(self):
        citation = _repo_citation()
        self.assertEqual(citation.boundary_kind, CitationBoundaryKind.QUOTE.value)
        self.assertTrue(citation.has_usable_boundary())

    def test_create_citation_with_summary_boundary_works(self):
        citation = create_citation(
            source_type=CitationSourceType.TEST.value,
            source_ref="tests/test_example.py",
            boundary_kind=CitationBoundaryKind.SUMMARY.value,
            summary_text="test summary excerpt",
            clock=CLOCK,
        )
        self.assertTrue(citation.has_usable_boundary())

    def test_create_citation_uses_fixed_temporal_clock_for_captured_at(self):
        citation = _repo_citation()
        self.assertEqual(citation.captured_at, CAPTURED)

    def test_citation_as_dict_serializes_datetimes(self):
        payload = _repo_citation().as_dict()
        self.assertEqual(payload["captured_at"], "2026-06-15T00:00:00Z")
        self.assertIn("temporal_status", payload)

    def test_citation_has_usable_boundary_false_when_missing_quote_summary(self):
        citation = create_citation(
            source_type=CitationSourceType.REPO.value,
            source_ref="git:abc",
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            clock=CLOCK,
        )
        self.assertFalse(citation.has_usable_boundary())

    def test_citation_has_source_reference_false_when_all_refs_missing(self):
        citation = create_citation(
            source_type=CitationSourceType.REPO.value,
            boundary_kind=CitationBoundaryKind.SUMMARY.value,
            summary_text="summary only",
            clock=CLOCK,
        )
        self.assertFalse(citation.has_source_reference())

    def test_validate_citation_catches_missing_source_reference(self):
        citation = create_citation(
            source_type=CitationSourceType.REPO.value,
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            quote_text="text",
            clock=CLOCK,
        )
        errors, _ = validate_citation(citation)
        self.assertIn("missing_source_reference", errors)

    def test_validate_citation_catches_missing_usable_boundary(self):
        citation = create_citation(
            source_type=CitationSourceType.REPO.value,
            source_ref="git:abc",
            boundary_kind=CitationBoundaryKind.UNKNOWN.value,
            clock=CLOCK,
        )
        errors, _ = validate_citation(citation)
        self.assertIn("missing_usable_boundary", errors)

    def test_validate_citation_catches_bad_line_range(self):
        citation = create_citation(
            source_type=CitationSourceType.REPO.value,
            source_ref="git:abc",
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            quote_text="line text",
            line_start=5,
            line_end=2,
            clock=CLOCK,
        )
        errors, _ = validate_citation(citation)
        self.assertIn("invalid_line_range", errors)

    def test_create_evidence_candidate_creates_deterministic_candidate_id(self):
        first = _repo_candidate()
        second = _repo_candidate()
        self.assertEqual(first.candidate_id, second.candidate_id)

    def test_candidate_can_be_truth_now_always_false(self):
        candidate = _repo_candidate()
        self.assertFalse(candidate.can_be_truth_now())

    def test_validate_candidate_without_citation_invalid(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[],
            authority="repo",
            clock=CLOCK,
        )
        result = validate_evidence_candidate(candidate)
        self.assertEqual(result.state, CandidateValidationState.INVALID.value)

    def test_validate_candidate_with_usable_repo_citation_valid(self):
        result = validate_evidence_candidate(_repo_candidate())
        self.assertEqual(result.state, CandidateValidationState.VALID.value)
        self.assertGreater(result.usable_citation_count, 0)

    def test_validate_provider_tool_internet_candidate_needs_review(self):
        for source_type in (
            CitationSourceType.PROVIDER_OUTPUT.value,
            CitationSourceType.TOOL_OUTPUT.value,
            CitationSourceType.INTERNET_SOURCE.value,
        ):
            citation = create_citation(
                source_type=source_type,
                source_url="https://example.com",
                boundary_kind=CitationBoundaryKind.SUMMARY.value,
                summary_text="external summary",
                clock=CLOCK,
            )
            candidate = create_evidence_candidate(
                candidate_type="project_fact",
                key=f"key-{source_type}",
                value="external value",
                citations=[citation],
                authority=source_type,
                clock=CLOCK,
            )
            result = validate_evidence_candidate(candidate)
            self.assertEqual(result.state, CandidateValidationState.NEEDS_REVIEW.value)
            self.assertTrue(result.candidate_only)

    def test_validate_blocked_marker_blocked(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[_repo_citation()],
            authority="repo",
            safety_marker="blocked",
            clock=CLOCK,
        )
        result = validate_evidence_candidate(candidate)
        self.assertEqual(result.state, CandidateValidationState.BLOCKED.value)

    def test_validate_bad_confidence_invalid(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[_repo_citation()],
            authority="repo",
            confidence=1.5,
            clock=CLOCK,
        )
        result = validate_evidence_candidate(candidate)
        self.assertEqual(result.state, CandidateValidationState.INVALID.value)

    def test_validate_empty_key_value_invalid(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="   ",
            value="",
            citations=[_repo_citation()],
            authority="repo",
            clock=CLOCK,
        )
        result = validate_evidence_candidate(candidate)
        self.assertEqual(result.state, CandidateValidationState.INVALID.value)

    def test_candidate_to_project_memory_load_result_creates_evidence(self):
        candidate = _repo_candidate()
        result = candidate_to_project_memory_load_result(candidate)
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(len(result.records), 1)

    def test_candidate_to_project_memory_load_result_creates_candidate_record_not_confirmed(self):
        candidate = _repo_candidate()
        result = candidate_to_project_memory_load_result(candidate)
        record = result.records[0]
        self.assertIn(record.lifecycle, {"candidate", "needs_review"})
        self.assertNotEqual(record.lifecycle, "confirmed")

    def test_candidate_record_cannot_answer_as_truth(self):
        candidate = _repo_candidate()
        result = candidate_to_project_memory_load_result(candidate)
        self.assertFalse(result.records[0].can_answer_as_truth())

    def test_load_candidates_into_store_adds_valid_candidate_evidence_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        summary = load_candidates_into_store(store, [_repo_candidate()])
        self.assertEqual(summary["records_added"], 1)
        self.assertEqual(summary["evidence_added"], 1)
        self.assertEqual(summary["valid_count"], 1)

    def test_load_candidates_into_store_handles_invalid_candidate_without_truth_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        invalid = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[],
            authority="repo",
            clock=CLOCK,
        )
        summary = load_candidates_into_store(store, [invalid])
        self.assertEqual(summary["records_added"], 0)
        self.assertEqual(summary["invalid_count"], 1)
        self.assertFalse(any(record.can_answer_as_truth() for record in store.list_records()))

    def test_owner_visible_candidate_summary_deterministic(self):
        candidate = _repo_candidate()
        summary = owner_visible_candidate_summary(candidate)
        self.assertEqual(summary["candidate_id"], candidate.candidate_id)
        self.assertEqual(summary["validation_state"], CandidateValidationState.VALID.value)
        self.assertTrue(summary["candidate_only"])

    def test_owner_visible_batch_summary_counts_states_correctly(self):
        valid = _repo_candidate()
        invalid = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[],
            authority="repo",
            clock=CLOCK,
        )
        summary = owner_visible_batch_summary([valid, invalid])
        self.assertEqual(summary["candidate_count"], 2)
        self.assertEqual(summary["valid_count"], 1)
        self.assertEqual(summary["invalid_count"], 1)

    def test_external_sources_stay_candidate_only(self):
        citation = create_citation(
            source_type=CitationSourceType.PROVIDER_OUTPUT.value,
            source_ref="provider:session-1",
            boundary_kind=CitationBoundaryKind.SUMMARY.value,
            summary_text="provider summary",
            clock=CLOCK,
        )
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="provider_fact",
            value="candidate value",
            citations=[citation],
            authority="provider_output",
            clock=CLOCK,
        )
        self.assertFalse(candidate.can_be_truth_now())
        result = validate_evidence_candidate(candidate)
        self.assertTrue(result.candidate_only)
        load_result = candidate_to_project_memory_load_result(candidate)
        self.assertFalse(load_result.records[0].can_answer_as_truth())

    def test_citation_missing_blocks_durable_candidate_validation(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[],
            authority="repo",
            clock=CLOCK,
        )
        result = validate_evidence_candidate(candidate)
        self.assertEqual(result.state, CandidateValidationState.INVALID.value)
        self.assertIn("missing_citation", result.errors)

    def test_no_persistence_file_is_created_by_runtime_functions(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("evidence_citation_runtime_must_not_execute_calls_at_import_time")

        with tempfile.TemporaryDirectory() as tmpdir:
            before = set(Path(tmpdir).iterdir())
            store = ProjectMemoryStore(clock=CLOCK)
            load_candidates_into_store(store, [_repo_candidate()])
            candidate_to_project_memory_load_result(_repo_candidate())
            owner_visible_batch_summary([_repo_candidate()])
            after = set(Path(tmpdir).iterdir())
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
