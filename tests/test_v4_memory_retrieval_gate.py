# JARVIS v4 - MEMORY RETRIEVAL GATE TESTS (Stage 2F S2F-M8)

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
from core.services.v4.memory_retrieval_gate import (
    RetrievalDecisionState,
    RetrievalExclusionReason,
    RetrievalMode,
    RetrievalQuery,
    RetrievalScope,
    assert_no_file_persistence_created,
    assert_retrieval_read_only,
    authority_rank,
    build_conflict_blocker_index,
    explain_selected_record,
    is_truth_eligible_record,
    owner_visible_retrieval_summary,
    record_relevance_score,
    retrieve_project_memory,
    stable_retrieval_id,
    temporal_rank,
    tokenize_query,
)
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryLifecycle,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
)
from core.services.v4.temporal_awareness import FixedTemporalClock, TemporalState

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "services"
    / "v4"
    / "memory_retrieval_gate.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)


def _record(
    *,
    record_id: str,
    key: str,
    value: str,
    authority=ProjectMemoryAuthority.REPO.value,
    lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
    confidence=0.9,
    scope="project",
    evidence_ids=None,
    temporal_state=TemporalState.CURRENT.value,
    metadata=None,
):
    resolved_evidence = ["evidence-1"] if evidence_ids is None else list(evidence_ids)
    return ProjectMemoryRecordEnvelope(
        record_id=record_id,
        record_type="project_fact",
        key=key,
        value=value,
        authority=authority,
        lifecycle=lifecycle,
        confidence=confidence,
        scope=scope,
        evidence_ids=resolved_evidence,
        created_at=CAPTURED,
        updated_at=CAPTURED,
        temporal_status={"state": temporal_state},
        metadata=dict(metadata or {}),
    )


def _query(**kwargs):
    defaults = {
        "query_text": "owner review control surface",
        "scope": RetrievalScope.PROJECT.value,
        "mode": RetrievalMode.TRUTH.value,
        "max_records": 5,
        "max_evidence_refs": 10,
        "relevance_threshold": 0.1,
        "include_historical": False,
        "include_candidates": False,
        "require_evidence": True,
    }
    defaults.update(kwargs)
    return RetrievalQuery(**defaults)


class MemoryRetrievalGateTests(unittest.TestCase):
    def test_stable_retrieval_id_deterministic(self):
        first = stable_retrieval_id("result", "query", "truth")
        second = stable_retrieval_id("result", "query", "truth")
        self.assertEqual(first, second)

    def test_tokenize_query_deterministic(self):
        first = tokenize_query("Owner Review Control Surface")
        second = tokenize_query("Owner Review Control Surface")
        self.assertEqual(first, second)
        self.assertIn("owner", first)

    def test_tokenize_query_ignores_very_short_tokens(self):
        tokens = tokenize_query("a bb cc dd")
        self.assertNotIn("a", tokens)
        self.assertIn("bb", tokens)

    def test_record_relevance_score_matches_key_value_type(self):
        record = _record(record_id="r1", key="owner_review", value="control surface completed")
        tokens = tokenize_query("owner review control")
        score = record_relevance_score(record, tokens)
        self.assertGreater(score, 0.0)

    def test_record_relevance_score_zero_for_unrelated_query(self):
        record = _record(record_id="r1", key="unrelated", value="different topic")
        score = record_relevance_score(record, tokenize_query("owner review"))
        self.assertEqual(score, 0.0)

    def test_authority_rank_orders_repo_test_owner_above_audit_provider_internet(self):
        self.assertGreater(authority_rank("owner"), authority_rank("audit_doc"))
        self.assertGreater(authority_rank("repo"), authority_rank("audit_doc"))
        self.assertGreater(authority_rank("test"), authority_rank("provider_output"))
        self.assertEqual(authority_rank("internet"), 0)

    def test_temporal_rank_orders_current_above_stale(self):
        self.assertGreater(temporal_rank(TemporalState.CURRENT.value), temporal_rank(TemporalState.STALE.value))

    def test_is_truth_eligible_true_for_confirmed_repo_test_owner_with_evidence_current_confidence(self):
        for authority in ("owner", "repo", "test"):
            eligible, reasons = is_truth_eligible_record(_record(record_id="r", key="k", value="v", authority=authority))
            self.assertTrue(eligible, msg=authority)
            self.assertEqual(reasons, [])

    def test_is_truth_eligible_false_for_candidate_lifecycle(self):
        eligible, reasons = is_truth_eligible_record(
            _record(record_id="r", key="k", value="v", lifecycle=ProjectMemoryLifecycle.CANDIDATE.value)
        )
        self.assertFalse(eligible)
        self.assertIn(RetrievalExclusionReason.LIFECYCLE_NOT_ELIGIBLE.value, reasons)

    def test_is_truth_eligible_false_for_provider_tool_internet_inferred_unknown_authority(self):
        for authority in ("provider_output", "tool_output", "internet", "inferred", "unknown"):
            eligible, reasons = is_truth_eligible_record(
                _record(record_id="r", key="k", value="v", authority=authority)
            )
            self.assertFalse(eligible, msg=authority)
            self.assertIn(RetrievalExclusionReason.AUTHORITY_NOT_ELIGIBLE.value, reasons)

    def test_is_truth_eligible_false_for_expired_future_unknown_temporal(self):
        for state in (TemporalState.EXPIRED.value, TemporalState.FUTURE.value, TemporalState.UNKNOWN.value):
            eligible, reasons = is_truth_eligible_record(
                _record(record_id="r", key="k", value="v", temporal_state=state)
            )
            self.assertFalse(eligible, msg=state)
            self.assertIn(RetrievalExclusionReason.TEMPORAL_NOT_ELIGIBLE.value, reasons)

    def test_is_truth_eligible_false_for_low_confidence(self):
        eligible, reasons = is_truth_eligible_record(
            _record(record_id="r", key="k", value="v", confidence=0.2)
        )
        self.assertFalse(eligible)
        self.assertIn(RetrievalExclusionReason.LOW_CONFIDENCE.value, reasons)

    def test_is_truth_eligible_false_when_evidence_required_and_missing(self):
        eligible, reasons = is_truth_eligible_record(
            _record(record_id="r", key="k", value="v", evidence_ids=[]),
            require_evidence=True,
        )
        self.assertFalse(eligible)
        self.assertIn(RetrievalExclusionReason.MISSING_EVIDENCE.value, reasons)

    def test_retrieve_selects_relevant_confirmed_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        target = _record(
            record_id="r-target",
            key="S2F-M7",
            value="Owner review control surface completed",
        )
        store.add_record(target)
        store.add_record(_record(record_id="r-other", key="other", value="unrelated content"))
        result = retrieve_project_memory(store, _query(), clock=CLOCK)
        self.assertEqual(result.selected_record_ids(), ["r-target"])

    def test_retrieve_excludes_unrelated_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r-target", key="review", value="owner review control surface"))
        store.add_record(_record(record_id="r-other", key="other", value="unrelated content"))
        result = retrieve_project_memory(store, _query(), clock=CLOCK)
        excluded_ids = {item.record_id for item in result.excluded}
        self.assertIn("r-other", excluded_ids)

    def test_retrieve_enforces_scope(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r-project", key="review", value="owner review", scope="project"))
        store.add_record(_record(record_id="r-session", key="review", value="owner review", scope="session"))
        result = retrieve_project_memory(
            store,
            _query(scope=RetrievalScope.PROJECT.value),
            clock=CLOCK,
        )
        self.assertEqual(result.selected_record_ids(), ["r-project"])

    def test_retrieve_enforces_max_records(self):
        store = ProjectMemoryStore(clock=CLOCK)
        for index in range(4):
            store.add_record(
                _record(
                    record_id=f"r-{index}",
                    key=f"review-{index}",
                    value="owner review control surface",
                    evidence_ids=[f"ev-{index}"],
                )
            )
        result = retrieve_project_memory(store, _query(max_records=2), clock=CLOCK)
        self.assertLessEqual(len(result.selected), 2)

    def test_retrieve_enforces_max_evidence_refs(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(record_id="r1", key="review one", value="owner review control", evidence_ids=["ev1", "ev2"])
        )
        store.add_record(
            _record(record_id="r2", key="review two", value="owner review control", evidence_ids=["ev3", "ev4"])
        )
        result = retrieve_project_memory(store, _query(max_records=5, max_evidence_refs=2), clock=CLOCK)
        self.assertLessEqual(result.evidence_ref_count, 2)

    def test_retrieve_uses_deterministic_ordering(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r-b",
                key="review b",
                value="owner review control surface",
                authority=ProjectMemoryAuthority.REPO.value,
                confidence=0.8,
            )
        )
        store.add_record(
            _record(
                record_id="r-a",
                key="review a",
                value="owner review control surface",
                authority=ProjectMemoryAuthority.OWNER.value,
                confidence=0.95,
            )
        )
        first = retrieve_project_memory(store, _query(max_records=2), clock=CLOCK)
        second = retrieve_project_memory(store, _query(max_records=2), clock=CLOCK)
        self.assertEqual(
            [item.record_id for item in first.selected],
            [item.record_id for item in second.selected],
        )

    def test_retrieve_excludes_conflict_blocked_records(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", key="same-key", value="value one"))
        store.add_record(_record(record_id="r2", key="same-key", value="value two"))
        index = build_conflict_blocker_index(store)
        self.assertTrue(index)
        result = retrieve_project_memory(store, _query(query_text="value", relevance_threshold=0.0), clock=CLOCK)
        self.assertEqual(len(result.blocked), 2)
        self.assertEqual(len(result.selected), 0)

    def test_retrieve_includes_candidate_as_needs_review_when_include_candidates_true(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="candidate-key",
            value="candidate value",
            citations=[
                create_citation(
                    source_type=CitationSourceType.OWNER_PROVIDED_DOCUMENT.value,
                    source_ref="owner-note",
                    boundary_kind=CitationBoundaryKind.QUOTE.value,
                    quote_text="candidate quote",
                    clock=CLOCK,
                )
            ],
            authority="owner",
            clock=CLOCK,
        )
        store = ProjectMemoryStore(clock=CLOCK)
        result = retrieve_project_memory(
            store,
            _query(include_candidates=True),
            candidates=[candidate],
            clock=CLOCK,
        )
        self.assertEqual(len(result.needs_review), 1)
        self.assertEqual(result.needs_review[0].record_id, candidate.candidate_id)

    def test_retrieve_does_not_select_candidate_as_truth(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="owner review",
            value="owner review control surface candidate",
            citations=[
                create_citation(
                    source_type=CitationSourceType.OWNER_PROVIDED_DOCUMENT.value,
                    source_ref="owner-note",
                    boundary_kind=CitationBoundaryKind.QUOTE.value,
                    quote_text="candidate quote",
                    clock=CLOCK,
                )
            ],
            authority="owner",
            clock=CLOCK,
        )
        store = ProjectMemoryStore(clock=CLOCK)
        result = retrieve_project_memory(
            store,
            _query(include_candidates=True),
            candidates=[candidate],
            clock=CLOCK,
        )
        selected_ids = result.selected_record_ids()
        self.assertNotIn(candidate.candidate_id, selected_ids)

    def test_historical_mode_can_include_historical_archived_superseded_context_but_marks_not_truth(
        self,
    ):
        store = ProjectMemoryStore(clock=CLOCK)
        archived = _record(
            record_id="r-archived",
            key="historical checkpoint",
            value="archived owner review note",
            lifecycle=ProjectMemoryLifecycle.ARCHIVED.value,
        )
        store.add_record(archived)
        result = retrieve_project_memory(
            store,
            _query(mode=RetrievalMode.HISTORICAL.value, query_text="owner review archived"),
            clock=CLOCK,
        )
        self.assertEqual(result.selected_record_ids(), ["r-archived"])
        self.assertIn("historical_context_not_truth", result.selected[0].reasons)

    def test_audit_mode_can_inspect_records_without_answer_generation(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r-audit",
                key="audit key",
                value="audit inspection value",
                lifecycle=ProjectMemoryLifecycle.NEEDS_REVIEW.value,
            )
        )
        result = retrieve_project_memory(
            store,
            RetrievalQuery(
                query_text="",
                scope=RetrievalScope.GLOBAL.value,
                mode=RetrievalMode.AUDIT.value,
                max_records=5,
                max_evidence_refs=5,
                relevance_threshold=0.0,
                include_historical=False,
                include_candidates=False,
                require_evidence=False,
            ),
            clock=CLOCK,
        )
        self.assertEqual(result.selected_record_ids(), ["r-audit"])
        self.assertIn("audit_selected_not_answer", result.selected[0].reasons)

    def test_owner_visible_retrieval_summary_compact_counts(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", key="review", value="owner review control surface"))
        result = retrieve_project_memory(store, _query(), clock=CLOCK)
        summary = owner_visible_retrieval_summary(result)
        self.assertEqual(summary["selected_count"], 1)
        self.assertIn("excluded_count", summary)

    def test_owner_visible_retrieval_summary_includes_why_selected(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", key="review", value="owner review control surface"))
        result = retrieve_project_memory(store, _query(), clock=CLOCK)
        summary = owner_visible_retrieval_summary(result)
        self.assertTrue(summary["selected_cards"][0]["why_selected"])

    def test_owner_visible_retrieval_summary_top_exclusions_max_5(self):
        store = ProjectMemoryStore(clock=CLOCK)
        for index in range(8):
            store.add_record(_record(record_id=f"r-{index}", key=f"k{index}", value=f"unrelated {index}"))
        result = retrieve_project_memory(store, _query(), clock=CLOCK)
        summary = owner_visible_retrieval_summary(result)
        self.assertLessEqual(len(summary["top_exclusions"]), 5)

    def test_explain_selected_record_includes_provenance_evidence_refs(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", key="review", value="owner review control surface"))
        result = retrieve_project_memory(store, _query(), clock=CLOCK)
        explanation = explain_selected_record(result.selected[0])
        self.assertEqual(explanation["record_id"], "r1")
        self.assertTrue(explanation["why_selected"])
        self.assertEqual(explanation["evidence_refs"], ["evidence-1"])

    def test_retrieval_is_read_only_for_project_memory_store(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", key="review", value="owner review control surface"))

        def run_retrieval():
            retrieve_project_memory(store, _query(), clock=CLOCK)

        self.assertTrue(assert_retrieval_read_only(store, None, run_retrieval))

    def test_retrieval_is_read_only_for_candidates(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="candidate-key",
            value="candidate value",
            citations=[
                create_citation(
                    source_type=CitationSourceType.OWNER_PROVIDED_DOCUMENT.value,
                    source_ref="owner-note",
                    boundary_kind=CitationBoundaryKind.QUOTE.value,
                    quote_text="candidate quote",
                    clock=CLOCK,
                )
            ],
            authority="owner",
            clock=CLOCK,
        )
        store = ProjectMemoryStore(clock=CLOCK)

        def run_retrieval():
            retrieve_project_memory(
                store,
                _query(include_candidates=True),
                candidates=[candidate],
                clock=CLOCK,
            )

        self.assertTrue(assert_retrieval_read_only(store, [candidate], run_retrieval))

    def test_no_inject_all_memory_selected_count_lte_budget(self):
        store = ProjectMemoryStore(clock=CLOCK)
        for index in range(10):
            store.add_record(
                _record(
                    record_id=f"r-{index}",
                    key=f"review {index}",
                    value="owner review control surface",
                    evidence_ids=[f"ev-{index}"],
                )
            )
        result = retrieve_project_memory(store, _query(max_records=3), clock=CLOCK)
        self.assertLessEqual(len(result.selected), 3)

    def test_no_provider_tool_internet_truth_even_with_high_lexical_match(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r-provider",
                key="owner review",
                value="owner review control surface from provider",
                authority=ProjectMemoryAuthority.PROVIDER_OUTPUT.value,
            )
        )
        store.add_record(
            _record(
                record_id="r-owner",
                key="owner review",
                value="owner review control surface confirmed",
                authority=ProjectMemoryAuthority.OWNER.value,
            )
        )
        result = retrieve_project_memory(store, _query(), clock=CLOCK)
        self.assertEqual(result.selected_record_ids(), ["r-owner"])
        provider_decisions = [
            item for item in result.excluded + result.blocked if item.record_id == "r-provider"
        ]
        self.assertTrue(provider_decisions)
        self.assertIn(
            RetrievalExclusionReason.AUTHORITY_NOT_ELIGIBLE.value,
            provider_decisions[0].exclusion_reasons,
        )

    def test_no_phrase_table_hardcoded_project_answer_behavior(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", key="S2F-M7", value="Owner review control surface completed"))
        unrelated = retrieve_project_memory(
            store,
            _query(query_text="quantum physics lattice"),
            clock=CLOCK,
        )
        self.assertEqual(unrelated.selected_record_ids(), [])
        lexical = retrieve_project_memory(store, _query(query_text="S2F-M7"), clock=CLOCK)
        self.assertEqual(lexical.selected_record_ids(), ["r1"])

    def test_no_file_persistence_created_by_retrieval_functions(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", key="review", value="owner review control surface"))

        with tempfile.TemporaryDirectory() as tmpdir:
            def run_retrieval():
                retrieve_project_memory(store, _query(), clock=CLOCK)

            self.assertTrue(assert_no_file_persistence_created(run_retrieval, watch_dir=tmpdir))

    def test_module_has_no_import_time_side_effects(self):
        tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("import-time call detected in memory_retrieval_gate.py")


if __name__ == "__main__":
    unittest.main()
