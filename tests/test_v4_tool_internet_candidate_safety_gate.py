# JARVIS v4 - TOOL/INTERNET CANDIDATE SAFETY GATE TESTS (Stage 2F S2F-M9)

from __future__ import annotations

import ast
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from core.services.v4.evidence_citation_runtime import (
    CitationBoundaryKind,
    CitationSourceType,
    create_citation,
    create_evidence_candidate,
)
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryLifecycle,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
)
from core.services.v4.temporal_awareness import FixedTemporalClock, TemporalState
from core.services.v4.tool_internet_candidate_safety_gate import (
    ExternalSourceKind,
    SafetyBlockReason,
    SafetyGateState,
    assert_no_file_persistence_created,
    assert_safety_gate_read_only,
    classify_external_source_kind,
    evaluate_candidate_batch_safety,
    evaluate_candidate_safety,
    evaluate_citation_safety,
    external_candidate_confirmation_allowed,
    is_external_source_kind,
    is_provider_like_source_kind,
    owner_visible_safety_summary,
    stable_safety_id,
)

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "services"
    / "v4"
    / "tool_internet_candidate_safety_gate.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)


def _citation(**kwargs):
    defaults = {
        "source_type": CitationSourceType.INTERNET_SOURCE.value,
        "source_url": "https://example.com/evidence",
        "source_ref": "web:example",
        "boundary_kind": CitationBoundaryKind.QUOTE.value,
        "quote_text": "External evidence quote",
        "captured_at": "2026-06-15T00:00:00Z",
        "observed_at": "2026-06-15T00:00:00Z",
        "source_timestamp": "2026-06-15T00:00:00Z",
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_citation(**defaults)


def _internet_candidate(**kwargs):
    defaults = {
        "candidate_type": "external_evidence",
        "key": "external_key",
        "value": "external evidence value",
        "citations": [_citation()],
        "authority": "internet",
        "confidence": 0.8,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


def _owner_candidate(**kwargs):
    defaults = {
        "candidate_type": "project_fact",
        "key": "owner_key",
        "value": "owner value",
        "citations": [
            create_citation(
                source_type=CitationSourceType.OWNER_PROVIDED_DOCUMENT.value,
                source_ref="owner-note",
                boundary_kind=CitationBoundaryKind.QUOTE.value,
                quote_text="owner quote",
                clock=CLOCK,
            )
        ],
        "authority": "owner",
        "confidence": 0.9,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


class ToolInternetCandidateSafetyGateTests(unittest.TestCase):
    def test_stable_safety_id_deterministic(self):
        first = stable_safety_id("finding", "a", "b")
        second = stable_safety_id("finding", "a", "b")
        self.assertEqual(first, second)

    def test_classify_provider_output(self):
        kind = classify_external_source_kind("provider_output")
        self.assertEqual(kind, ExternalSourceKind.PROVIDER_OUTPUT.value)

    def test_classify_llm_summary(self):
        kind = classify_external_source_kind("inferred_summary")
        self.assertEqual(kind, ExternalSourceKind.LLM_SUMMARY.value)

    def test_classify_tool_output(self):
        kind = classify_external_source_kind("tool_output")
        self.assertEqual(kind, ExternalSourceKind.TOOL_OUTPUT.value)

    def test_classify_internet_webpage_api(self):
        self.assertEqual(
            classify_external_source_kind("internet_source"),
            ExternalSourceKind.INTERNET_SOURCE.value,
        )
        self.assertEqual(
            classify_external_source_kind("webpage_snapshot"),
            ExternalSourceKind.WEBPAGE_SNAPSHOT.value,
        )
        self.assertEqual(
            classify_external_source_kind("api_response"),
            ExternalSourceKind.API_RESPONSE.value,
        )

    def test_classify_local_explicit_source(self):
        kind = classify_external_source_kind("owner_provided_document")
        self.assertEqual(kind, ExternalSourceKind.LOCAL_EXPLICIT_SOURCE.value)

    def test_is_external_source_kind_true_for_tool_internet_api_webpage_provider(self):
        for kind in (
            ExternalSourceKind.TOOL_OUTPUT.value,
            ExternalSourceKind.INTERNET_SOURCE.value,
            ExternalSourceKind.API_RESPONSE.value,
            ExternalSourceKind.WEBPAGE_SNAPSHOT.value,
            ExternalSourceKind.PROVIDER_OUTPUT.value,
        ):
            self.assertTrue(is_external_source_kind(kind), kind)

    def test_is_provider_like_source_kind_true_for_provider_llm(self):
        self.assertTrue(is_provider_like_source_kind(ExternalSourceKind.PROVIDER_OUTPUT.value))
        self.assertTrue(is_provider_like_source_kind(ExternalSourceKind.LLM_SUMMARY.value))

    def test_evaluate_citation_missing_source_ref_creates_finding(self):
        citation = create_citation(
            source_type=CitationSourceType.TOOL_OUTPUT.value,
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            quote_text="tool output",
            clock=CLOCK,
        )
        findings = evaluate_citation_safety(citation, clock=CLOCK)
        reasons = {finding.reason for finding in findings}
        self.assertIn(SafetyBlockReason.MISSING_SOURCE_REFERENCE.value, reasons)

    def test_evaluate_citation_missing_timestamp_creates_finding_for_external_source(self):
        citation = create_citation(
            source_type=CitationSourceType.INTERNET_SOURCE.value,
            source_url="https://example.com",
            source_ref="web:example",
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            quote_text="quote",
            clock=CLOCK,
        )
        citation = create_citation(
            source_type=CitationSourceType.INTERNET_SOURCE.value,
            source_url="https://example.com",
            source_ref="web:example",
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            quote_text="quote",
            captured_at=None,
            observed_at=None,
            source_timestamp=None,
            clock=None,
        )
        findings = evaluate_citation_safety(citation, require_timestamp=True, clock=CLOCK)
        reasons = {finding.reason for finding in findings}
        self.assertIn(SafetyBlockReason.MISSING_TIMESTAMP.value, reasons)

    def test_evaluate_citation_expired_future_unknown_creates_finding(self):
        for state, reason in (
            (TemporalState.EXPIRED.value, SafetyBlockReason.STALE_OR_EXPIRED_SOURCE.value),
            (TemporalState.FUTURE.value, SafetyBlockReason.FUTURE_SOURCE_TIMESTAMP.value),
            (TemporalState.UNKNOWN.value, SafetyBlockReason.STALE_OR_EXPIRED_SOURCE.value),
        ):
            citation = _citation()
            citation = create_citation(
                source_type=CitationSourceType.INTERNET_SOURCE.value,
                source_url="https://example.com",
                source_ref="web:example",
                boundary_kind=CitationBoundaryKind.QUOTE.value,
                quote_text="quote",
                captured_at=CAPTURED,
                observed_at=CAPTURED,
                source_timestamp=CAPTURED,
                clock=CLOCK,
            )
            # rebuild with temporal override via metadata path - use direct citation object patch
            from core.services.v4.evidence_citation_runtime import CitationEnvelope

            patched = CitationEnvelope(
                citation_id=citation.citation_id,
                source_type=citation.source_type,
                source_ref=citation.source_ref,
                source_path=citation.source_path,
                source_url=citation.source_url,
                boundary_kind=citation.boundary_kind,
                quote_text=citation.quote_text,
                summary_text=citation.summary_text,
                line_start=citation.line_start,
                line_end=citation.line_end,
                captured_at=citation.captured_at,
                observed_at=citation.observed_at,
                source_timestamp=citation.source_timestamp,
                checksum=citation.checksum,
                temporal_status={"state": state},
                metadata=citation.metadata,
            )
            findings = evaluate_citation_safety(patched, clock=CLOCK)
            self.assertIn(reason, {finding.reason for finding in findings}, state)

    def test_evaluate_citation_missing_boundary_creates_finding(self):
        citation = create_citation(
            source_type=CitationSourceType.INTERNET_SOURCE.value,
            source_url="https://example.com",
            source_ref="web:example",
            boundary_kind=CitationBoundaryKind.UNKNOWN.value,
            clock=CLOCK,
        )
        findings = evaluate_citation_safety(citation, clock=CLOCK)
        reasons = {finding.reason for finding in findings}
        self.assertIn(SafetyBlockReason.MISSING_CITATION.value, reasons)

    def test_provider_citation_creates_candidate_only_warning(self):
        citation = create_citation(
            source_type=CitationSourceType.PROVIDER_OUTPUT.value,
            source_ref="provider:1",
            boundary_kind=CitationBoundaryKind.SUMMARY.value,
            summary_text="provider summary",
            captured_at=CAPTURED,
            observed_at=CAPTURED,
            source_timestamp=CAPTURED,
            clock=CLOCK,
        )
        findings = evaluate_citation_safety(citation, clock=CLOCK)
        self.assertTrue(
            any(finding.state == SafetyGateState.CANDIDATE_ONLY.value for finding in findings)
        )

    def test_candidate_without_citation_blocked(self):
        candidate = create_evidence_candidate(
            candidate_type="external_evidence",
            key="k",
            value="v",
            citations=[],
            authority="internet",
            clock=CLOCK,
        )
        result = evaluate_candidate_safety(candidate, clock=CLOCK)
        self.assertEqual(result.state, SafetyGateState.BLOCKED.value)
        self.assertFalse(result.can_owner_confirm)

    def test_invalid_candidate_blocked(self):
        candidate = create_evidence_candidate(
            candidate_type="external_evidence",
            key="",
            value="",
            citations=[_citation()],
            authority="internet",
            clock=CLOCK,
        )
        result = evaluate_candidate_safety(candidate, clock=CLOCK)
        self.assertFalse(result.can_owner_confirm)

    def test_provider_candidate_cannot_be_confirmable_even_with_owner_confirmation(self):
        candidate = create_evidence_candidate(
            candidate_type="external_evidence",
            key="provider_key",
            value="provider value",
            citations=[
                create_citation(
                    source_type=CitationSourceType.PROVIDER_OUTPUT.value,
                    source_ref="provider:1",
                    boundary_kind=CitationBoundaryKind.SUMMARY.value,
                    summary_text="provider summary",
                    captured_at=CAPTURED,
                    observed_at=CAPTURED,
                    source_timestamp=CAPTURED,
                    clock=CLOCK,
                )
            ],
            authority="provider_output",
            clock=CLOCK,
        )
        result = evaluate_candidate_safety(
            candidate, clock=CLOCK, owner_confirmation_present=True
        )
        self.assertFalse(result.can_owner_confirm)

    def test_llm_summary_candidate_cannot_be_confirmable_even_with_owner_confirmation(self):
        candidate = create_evidence_candidate(
            candidate_type="external_evidence",
            key="llm_key",
            value="llm value",
            citations=[
                create_citation(
                    source_type=CitationSourceType.INFERRED_SUMMARY.value,
                    source_ref="llm:summary",
                    boundary_kind=CitationBoundaryKind.SUMMARY.value,
                    summary_text="llm summary",
                    captured_at=CAPTURED,
                    observed_at=CAPTURED,
                    source_timestamp=CAPTURED,
                    clock=CLOCK,
                )
            ],
            authority="inferred",
            clock=CLOCK,
        )
        result = evaluate_candidate_safety(
            candidate, clock=CLOCK, owner_confirmation_present=True
        )
        self.assertFalse(result.can_owner_confirm)

    def test_internet_candidate_without_owner_confirmation_reviewable_not_confirmable(self):
        candidate = _internet_candidate()
        result = evaluate_candidate_safety(candidate, clock=CLOCK, owner_confirmation_present=False)
        self.assertTrue(result.can_owner_review)
        self.assertFalse(result.can_owner_confirm)

    def test_internet_candidate_with_owner_confirmation_and_good_citation_confirmable(self):
        candidate = _internet_candidate()
        result = evaluate_candidate_safety(candidate, clock=CLOCK, owner_confirmation_present=True)
        self.assertTrue(result.can_owner_confirm)

    def test_tool_output_candidate_with_good_citation_and_owner_confirmation_confirmable(self):
        candidate = create_evidence_candidate(
            candidate_type="external_evidence",
            key="tool_key",
            value="tool value",
            citations=[
                create_citation(
                    source_type=CitationSourceType.TOOL_OUTPUT.value,
                    source_ref="tool:run-1",
                    boundary_kind=CitationBoundaryKind.QUOTE.value,
                    quote_text="tool output quote",
                    captured_at=CAPTURED,
                    observed_at=CAPTURED,
                    source_timestamp=CAPTURED,
                    clock=CLOCK,
                )
            ],
            authority="tool_output",
            confidence=0.75,
            clock=CLOCK,
        )
        result = evaluate_candidate_safety(
            candidate, clock=CLOCK, owner_confirmation_present=True
        )
        self.assertTrue(result.can_owner_confirm)

    def test_api_response_candidate_with_missing_freshness_needs_review_or_blocked(self):
        candidate = create_evidence_candidate(
            candidate_type="external_evidence",
            key="api_key",
            value="api value",
            citations=[
                create_citation(
                    source_type=CitationSourceType.API_RESPONSE.value,
                    source_ref="api:response",
                    boundary_kind=CitationBoundaryKind.QUOTE.value,
                    quote_text="api response",
                    captured_at=None,
                    observed_at=None,
                    source_timestamp=None,
                    clock=None,
                )
            ],
            authority="tool_output",
            clock=CLOCK,
        )
        result = evaluate_candidate_safety(candidate, clock=CLOCK)
        self.assertFalse(result.can_owner_confirm)
        self.assertIn(
            result.state,
            {SafetyGateState.NEEDS_REVIEW.value, SafetyGateState.BLOCKED.value},
        )

    def test_blocked_permission_marker_blocks_candidate(self):
        candidate = _internet_candidate(permission_marker="blocked")
        result = evaluate_candidate_safety(candidate, clock=CLOCK)
        self.assertFalse(result.can_owner_confirm)
        self.assertEqual(result.state, SafetyGateState.BLOCKED.value)

    def test_blocked_safety_marker_blocks_candidate(self):
        candidate = _internet_candidate(safety_marker="denied")
        result = evaluate_candidate_safety(candidate, clock=CLOCK)
        self.assertFalse(result.can_owner_confirm)
        self.assertEqual(result.state, SafetyGateState.BLOCKED.value)

    def test_conflict_blocker_blocks_confirmation(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            ProjectMemoryRecordEnvelope(
                record_id="existing",
                record_type="external_evidence",
                key="external_key",
                value="different value",
                authority=ProjectMemoryAuthority.OWNER.value,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                confidence=0.95,
                scope="project",
                evidence_ids=["ev1"],
                created_at=CAPTURED,
                updated_at=CAPTURED,
                temporal_status={"state": "current"},
                metadata={},
            )
        )
        candidate = _internet_candidate()
        result = evaluate_candidate_safety(
            candidate, store=store, clock=CLOCK, owner_confirmation_present=True
        )
        self.assertFalse(result.can_owner_confirm)
        self.assertTrue(
            any(finding.reason == SafetyBlockReason.CONFLICT_BLOCKER.value for finding in result.findings)
        )

    def test_health_blocker_blocks_confirmation(self):
        candidate = create_evidence_candidate(
            candidate_type="external_evidence",
            key="",
            value="bad",
            citations=[_citation()],
            authority="internet",
            clock=CLOCK,
        )
        result = evaluate_candidate_safety(
            candidate, clock=CLOCK, owner_confirmation_present=True
        )
        self.assertFalse(result.can_owner_confirm)

    def test_local_repo_test_owner_candidate_can_be_confirmable_when_valid(self):
        for factory in (_owner_candidate,):
            candidate = factory()
            result = evaluate_candidate_safety(candidate, clock=CLOCK)
            self.assertTrue(result.can_owner_confirm)

    def test_batch_safety_report_counts_blocked_reviewable_confirmable(self):
        candidates = [_internet_candidate(), _owner_candidate()]
        report = evaluate_candidate_batch_safety(candidates, clock=CLOCK)
        self.assertEqual(report.summary["candidate_count"], 2)
        self.assertGreaterEqual(report.summary["reviewable_count"], 1)

    def test_owner_visible_safety_summary_compact_counts(self):
        result = evaluate_candidate_safety(_internet_candidate(), clock=CLOCK)
        summary = owner_visible_safety_summary(result)
        self.assertIn("candidate_id", summary)
        self.assertIn("reviewable_count", summary)

    def test_external_candidate_confirmation_allowed_returns_blockers(self):
        candidate = _internet_candidate()
        allowed, blockers = external_candidate_confirmation_allowed(
            candidate, clock=CLOCK, owner_confirmation_present=False
        )
        self.assertFalse(allowed)
        self.assertTrue(blockers)

    def test_safety_gate_read_only_for_store_candidates(self):
        store = ProjectMemoryStore(clock=CLOCK)
        candidate = _internet_candidate()

        def run_eval():
            evaluate_candidate_safety(candidate, store=store, clock=CLOCK)

        self.assertTrue(assert_safety_gate_read_only(store, [candidate], run_eval))

    def test_no_network_tool_provider_subprocess_calls_are_used(self):
        tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
        banned = ("requests", "urllib", "httpx", "subprocess", "openai", "socket")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(any(token in alias.name for token in banned))
            if isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(any(token in node.module for token in banned))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in {"Popen", "run", "call", "check_output"}:
                    self.fail("subprocess call detected")

    def test_no_file_persistence_created_by_safety_gate_functions(self):
        store = ProjectMemoryStore(clock=CLOCK)
        candidate = _internet_candidate()
        with tempfile.TemporaryDirectory() as tmpdir:
            def run_eval():
                evaluate_candidate_safety(candidate, store=store, clock=CLOCK)

            self.assertTrue(assert_no_file_persistence_created(run_eval, watch_dir=tmpdir))

    def test_module_has_no_import_time_side_effects(self):
        tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("import-time call detected")


if __name__ == "__main__":
    unittest.main()
