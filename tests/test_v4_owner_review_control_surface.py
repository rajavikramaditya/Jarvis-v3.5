# JARVIS v4 - OWNER REVIEW CONTROL SURFACE TESTS (Stage 2F S2F-M7)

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
    EvidenceCandidate,
    create_citation,
    create_evidence_candidate,
)
from core.services.v4.knowledge_ingestion_dry_run import (
    IngestionQualityState,
    IngestionStage,
    run_ingestion_dry_run_from_text,
)
from core.services.v4.owner_review_control_surface import (
    OwnerDecisionStatus,
    OwnerReviewAction,
    OwnerReviewState,
    apply_owner_review_batch,
    apply_owner_review_decision,
    assert_no_file_persistence_created,
    assert_review_read_only_until_decision,
    build_owner_review_decision,
    create_review_session_from_candidates,
    create_review_session_from_dry_run,
    get_review_candidate_details,
    list_review_candidate_cards,
    owner_visible_decision_summary,
    owner_visible_review_session_summary,
    stable_review_id,
)
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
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
    / "owner_review_control_surface.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)


def _owner_citation(**kwargs):
    defaults = {
        "source_type": CitationSourceType.OWNER_PROVIDED_DOCUMENT.value,
        "source_ref": "owner-note-1",
        "boundary_kind": CitationBoundaryKind.QUOTE.value,
        "quote_text": "owner provided evidence quote",
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_citation(**defaults)


def _owner_candidate(**kwargs):
    defaults = {
        "candidate_type": "project_fact",
        "key": "owner_fact_key",
        "value": "owner confirmed fact value",
        "citations": [_owner_citation()],
        "authority": "owner",
        "confidence": 0.85,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


def _repo_citation(**kwargs):
    defaults = {
        "source_type": CitationSourceType.REPO.value,
        "source_ref": "git:abc123",
        "boundary_kind": CitationBoundaryKind.QUOTE.value,
        "quote_text": "repo evidence quote",
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_citation(**defaults)


def _repo_candidate(**kwargs):
    defaults = {
        "candidate_type": "project_fact",
        "key": "repo_fact_key",
        "value": "repo fact value",
        "citations": [_repo_citation()],
        "authority": "repo",
        "confidence": 0.8,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


def _provider_candidate(**kwargs):
    defaults = {
        "candidate_type": "project_fact",
        "key": "provider_fact_key",
        "value": "provider output value",
        "citations": [
            create_citation(
                source_type=CitationSourceType.PROVIDER_OUTPUT.value,
                source_ref="provider:response-1",
                boundary_kind=CitationBoundaryKind.SUMMARY.value,
                summary_text="provider summary output",
                captured_at=CAPTURED,
                observed_at=CAPTURED,
                source_timestamp=CAPTURED,
                clock=CLOCK,
            )
        ],
        "authority": "provider_output",
        "confidence": 0.7,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


def _internet_candidate(**kwargs):
    defaults = {
        "candidate_type": "external_evidence",
        "key": "internet_fact_key",
        "value": "internet evidence value",
        "citations": [
            create_citation(
                source_type=CitationSourceType.INTERNET_SOURCE.value,
                source_url="https://example.com/evidence",
                source_ref="web:example",
                boundary_kind=CitationBoundaryKind.QUOTE.value,
                quote_text="internet evidence quote",
                captured_at=CAPTURED,
                observed_at=CAPTURED,
                source_timestamp=CAPTURED,
                clock=CLOCK,
            )
        ],
        "authority": "internet",
        "confidence": 0.8,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


class OwnerReviewControlSurfaceTests(unittest.TestCase):
    def test_stable_review_id_deterministic(self):
        first = stable_review_id("decision", "confirm", "abc")
        second = stable_review_id("decision", "confirm", "abc")
        self.assertEqual(first, second)

    def test_create_review_session_from_candidates_creates_pending_states(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        self.assertEqual(
            session.candidate_states[candidate.candidate_id],
            OwnerReviewState.PENDING.value,
        )

    def test_create_review_session_from_dry_run_imports_dry_run_summary(self):
        dry = run_ingestion_dry_run_from_text(
            text="Owner review dry run\nSecond line",
            source_type="owner_provided_document",
            source_name="review-test",
            clock=CLOCK,
        )
        session = create_review_session_from_dry_run(dry, clock=CLOCK)
        self.assertEqual(session.source_batch_id, dry.batch_id)
        self.assertIn("candidate_count", session.dry_run_summary)
        self.assertIn("status", session.health_summary)

    def test_pending_candidate_ids_returns_pending_only(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        session.candidate_states[candidate.candidate_id] = OwnerReviewState.REJECTED.value
        pending = _owner_candidate(key="pending_key")
        session.candidates.append(pending)
        session.candidate_states[pending.candidate_id] = OwnerReviewState.PENDING.value
        self.assertEqual(session.pending_candidate_ids(), [pending.candidate_id])

    def test_list_review_candidate_cards_deterministic(self):
        candidates = [_owner_candidate(key="a"), _owner_candidate(key="b")]
        session = create_review_session_from_candidates(candidates, clock=CLOCK)
        first = [card.candidate_id for card in list_review_candidate_cards(session)]
        second = [card.candidate_id for card in list_review_candidate_cards(session)]
        self.assertEqual(first, second)
        self.assertEqual(first, sorted(first))

    def test_candidate_card_value_preview_bounded(self):
        long_value = "x" * 200
        candidate = _owner_candidate(value=long_value)
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        card = list_review_candidate_cards(session)[0]
        self.assertLessEqual(len(card.value_preview), 120)

    def test_get_review_candidate_details_includes_citations(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        details = get_review_candidate_details(session, candidate.candidate_id)
        self.assertGreater(len(details.citations), 0)

    def test_get_review_candidate_details_blocks_invalid_candidate(self):
        invalid = create_evidence_candidate(
            candidate_type="project_fact",
            key="",
            value="",
            citations=[],
            authority="owner",
            clock=CLOCK,
        )
        session = create_review_session_from_candidates([invalid], clock=CLOCK)
        details = get_review_candidate_details(session, invalid.candidate_id)
        self.assertFalse(details.can_confirm)
        self.assertIn("invalid_candidate", details.confirm_blockers)

    def test_get_review_candidate_details_blocks_candidate_without_citation(self):
        no_cite = create_evidence_candidate(
            candidate_type="project_fact",
            key="no_cite",
            value="value",
            citations=[],
            authority="owner",
            clock=CLOCK,
        )
        session = create_review_session_from_candidates([no_cite], clock=CLOCK)
        details = get_review_candidate_details(session, no_cite.candidate_id)
        self.assertFalse(details.can_confirm)
        self.assertIn("missing_citation", details.confirm_blockers)

    def test_get_review_candidate_details_blocks_provider_candidate_from_confirm(self):
        candidate = _provider_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        details = get_review_candidate_details(session, candidate.candidate_id)
        self.assertFalse(details.can_confirm)
        self.assertIn("provider_cannot_own_truth", details.confirm_blockers)
        self.assertIn("safety_gate_result", details.metadata)

    def test_get_review_candidate_details_allows_valid_repo_test_owner_document_candidate(self):
        for factory in (_owner_candidate, _repo_candidate):
            candidate = factory()
            session = create_review_session_from_candidates([candidate], clock=CLOCK)
            details = get_review_candidate_details(session, candidate.candidate_id)
            self.assertTrue(details.can_confirm, msg=factory.__name__)

    def test_build_owner_review_decision_deterministic_with_fixed_temporal_clock(self):
        candidate = _owner_candidate()
        first = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="note",
            clock=CLOCK,
        )
        second = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="note",
            clock=CLOCK,
        )
        self.assertEqual(first.decision_id, second.decision_id)
        self.assertEqual(first.decided_at, CAPTURED)

    def test_apply_details_only_causes_no_mutation(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        before_records = len(store.list_records())
        decision = build_owner_review_decision(
            action=OwnerReviewAction.DETAILS_ONLY.value,
            candidate_ids=[candidate.candidate_id],
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(results[0].status, OwnerDecisionStatus.SKIPPED.value)
        self.assertEqual(len(store.list_records()), before_records)

    def test_apply_empty_selection_skipped_no_mutation(self):
        session = create_review_session_from_candidates([_owner_candidate()], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[],
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(results[0].status, OwnerDecisionStatus.SKIPPED.value)
        self.assertEqual(len(store.list_records()), 0)

    def test_apply_candidate_not_found_invalid(self):
        session = create_review_session_from_candidates([_owner_candidate()], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=["missing-id"],
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(results[0].status, OwnerDecisionStatus.INVALID.value)

    def test_confirm_valid_candidate_adds_evidence_to_store(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="owner confirms",
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertGreater(len(store.list_evidence()), 0)

    def test_confirm_valid_candidate_adds_confirmed_record_to_store(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="owner confirms",
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        records = store.list_records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].lifecycle, ProjectMemoryLifecycle.CONFIRMED.value)
        self.assertEqual(results[0].record_id, records[0].record_id)

    def test_confirmed_record_can_answer_as_truth_true_when_authority_confidence_temporal_valid(
        self,
    ):
        candidate = _owner_candidate(confidence=0.9)
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="owner confirms",
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertTrue(store.list_records()[0].can_answer_as_truth())

    def test_confirm_invalid_candidate_blocked_no_store_truth(self):
        invalid = create_evidence_candidate(
            candidate_type="project_fact",
            key="",
            value="",
            citations=[],
            authority="owner",
            clock=CLOCK,
        )
        session = create_review_session_from_candidates([invalid], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[invalid.candidate_id],
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(results[0].status, OwnerDecisionStatus.BLOCKED.value)
        self.assertEqual(len(store.list_records()), 0)

    def test_confirm_provider_candidate_remains_blocked_from_confirm(self):
        candidate = _provider_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="attempt confirm",
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(results[0].status, OwnerDecisionStatus.BLOCKED.value)
        self.assertEqual(len(store.list_records()), 0)

    def test_owner_review_details_include_safety_gate_metadata_for_external_candidate(self):
        candidate = _internet_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        details = get_review_candidate_details(session, candidate.candidate_id)
        self.assertIn("safety_gate_result", details.metadata)
        self.assertFalse(details.can_confirm)

    def test_safe_internet_candidate_can_be_confirmed_with_explicit_decision_after_s2f_m9(self):
        candidate = _internet_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="owner confirms internet evidence",
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(results[0].status, OwnerDecisionStatus.APPLIED.value)
        self.assertEqual(len(store.list_records()), 1)

    def test_unsafe_external_candidate_remains_blocked(self):
        candidate = _internet_candidate(safety_marker="blocked")
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[candidate.candidate_id],
            owner_note="attempt confirm unsafe",
            clock=CLOCK,
        )
        results = apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(results[0].status, OwnerDecisionStatus.BLOCKED.value)
        self.assertEqual(len(store.list_records()), 0)

    def test_reject_changes_session_state_no_truth_record(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.REJECT.value,
            candidate_ids=[candidate.candidate_id],
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(
            session.candidate_states[candidate.candidate_id],
            OwnerReviewState.REJECTED.value,
        )
        self.assertEqual(len(store.list_records()), 0)

    def test_defer_changes_session_state_no_truth_record(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.DEFER.value,
            candidate_ids=[candidate.candidate_id],
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(
            session.candidate_states[candidate.candidate_id],
            OwnerReviewState.DEFERRED.value,
        )
        self.assertEqual(len(store.list_records()), 0)

    def test_request_more_evidence_changes_session_state_no_truth_record(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.REQUEST_MORE_EVIDENCE.value,
            candidate_ids=[candidate.candidate_id],
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(
            session.candidate_states[candidate.candidate_id],
            OwnerReviewState.NEEDS_MORE_EVIDENCE.value,
        )
        self.assertEqual(len(store.list_records()), 0)

    def test_mark_historical_changes_state_no_truth_record(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.MARK_HISTORICAL.value,
            candidate_ids=[candidate.candidate_id],
            historical=True,
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(
            session.candidate_states[candidate.candidate_id],
            OwnerReviewState.HISTORICAL_ONLY.value,
        )
        self.assertEqual(len(store.list_records()), 0)

    def test_archive_changes_state_no_truth_record(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.ARCHIVE.value,
            candidate_ids=[candidate.candidate_id],
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        self.assertEqual(
            session.candidate_states[candidate.candidate_id],
            OwnerReviewState.ARCHIVED.value,
        )
        self.assertEqual(len(store.list_records()), 0)

    def test_assign_scope_updates_session_metadata_only(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.ASSIGN_SCOPE.value,
            candidate_ids=[candidate.candidate_id],
            scope="session-only",
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        overrides = session.metadata["candidate_overrides"][candidate.candidate_id]
        self.assertEqual(overrides["scope"], "session-only")
        self.assertEqual(len(store.list_records()), 0)

    def test_lower_authority_updates_session_metadata_only(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.LOWER_AUTHORITY.value,
            candidate_ids=[candidate.candidate_id],
            authority="unknown",
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        overrides = session.metadata["candidate_overrides"][candidate.candidate_id]
        self.assertEqual(overrides["authority"], "unknown")
        self.assertEqual(len(store.list_records()), 0)

    def test_change_salience_updates_session_metadata_only(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CHANGE_SALIENCE.value,
            candidate_ids=[candidate.candidate_id],
            salience="low",
            clock=CLOCK,
        )
        apply_owner_review_decision(session, store, decision, clock=CLOCK)
        overrides = session.metadata["candidate_overrides"][candidate.candidate_id]
        self.assertEqual(overrides["salience"], "low")
        self.assertEqual(len(store.list_records()), 0)

    def test_apply_batch_summarizes_counts(self):
        first = _owner_candidate(key="batch_a")
        second = _owner_candidate(key="batch_b")
        session = create_review_session_from_candidates([first, second], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        decisions = [
            build_owner_review_decision(
                action=OwnerReviewAction.CONFIRM.value,
                candidate_ids=[first.candidate_id],
                owner_note="confirm",
                clock=CLOCK,
            ),
            build_owner_review_decision(
                action=OwnerReviewAction.REJECT.value,
                candidate_ids=[second.candidate_id],
                clock=CLOCK,
            ),
        ]
        summary = apply_owner_review_batch(session, store, decisions, clock=CLOCK)
        self.assertEqual(summary["decision_count"], 2)
        self.assertEqual(summary["confirmed_count"], 1)
        self.assertEqual(summary["rejected_count"], 1)
        self.assertEqual(summary["store_record_count"], 1)

    def test_no_default_accept_all_creating_session_does_not_mutate_store(self):
        candidate = _owner_candidate()
        store = ProjectMemoryStore(clock=CLOCK)
        create_review_session_from_candidates([candidate], clock=CLOCK)
        self.assertEqual(len(store.list_records()), 0)
        self.assertEqual(len(store.list_evidence()), 0)

    def test_owner_visible_review_session_summary_counts_states(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        apply_owner_review_decision(
            session,
            store,
            build_owner_review_decision(
                action=OwnerReviewAction.CONFIRM.value,
                candidate_ids=[candidate.candidate_id],
                owner_note="confirm",
                clock=CLOCK,
            ),
            clock=CLOCK,
        )
        summary = owner_visible_review_session_summary(session)
        self.assertEqual(summary["confirmed_count"], 1)
        self.assertEqual(summary["pending_count"], 0)

    def test_owner_visible_decision_summary_counts_result_statuses(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)
        results = apply_owner_review_decision(
            session,
            store,
            build_owner_review_decision(
                action=OwnerReviewAction.CONFIRM.value,
                candidate_ids=[candidate.candidate_id],
                owner_note="confirm",
                clock=CLOCK,
            ),
            clock=CLOCK,
        )
        summary = owner_visible_decision_summary(results)
        self.assertEqual(summary["applied_count"], 1)
        self.assertEqual(len(summary["confirmed_records"]), 1)

    def test_assert_review_read_only_until_decision_passes_for_card_details_calls(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates([candidate], clock=CLOCK)
        store = ProjectMemoryStore(clock=CLOCK)

        def read_only_calls():
            list_review_candidate_cards(session)
            get_review_candidate_details(session, candidate.candidate_id)

        self.assertTrue(
            assert_review_read_only_until_decision(session, store, read_only_calls)
        )

    def test_conflict_blocker_prevents_confirmation_when_practical_using_existing_store(
        self,
    ):
        existing = ProjectMemoryStore(clock=CLOCK)
        existing_record = ProjectMemoryRecordEnvelope(
            record_id="existing-record",
            record_type="project_fact",
            key="conflict_key",
            value="existing truth value",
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
        existing.add_record(existing_record)

        candidate = _owner_candidate(key="conflict_key", value="contradicting candidate value")
        session = create_review_session_from_candidates(
            [candidate],
            metadata={"preview_store": existing},
            clock=CLOCK,
        )
        details = get_review_candidate_details(session, candidate.candidate_id)
        self.assertFalse(details.can_confirm)
        self.assertTrue(any("conflict_blocker" in blocker for blocker in details.confirm_blockers))

        store = ProjectMemoryStore(clock=CLOCK)
        results = apply_owner_review_decision(
            session,
            store,
            build_owner_review_decision(
                action=OwnerReviewAction.CONFIRM.value,
                candidate_ids=[candidate.candidate_id],
                owner_note="attempt confirm",
                clock=CLOCK,
            ),
            clock=CLOCK,
        )
        self.assertEqual(results[0].status, OwnerDecisionStatus.BLOCKED.value)
        self.assertEqual(len(store.list_records()), 0)

    def test_dry_run_blocked_report_prevents_confirmation_if_practical(self):
        candidate = _owner_candidate()
        session = create_review_session_from_candidates(
            [candidate],
            metadata={"dry_run_blocked": True},
            clock=CLOCK,
        )
        session.dry_run_summary = {
            "stage": IngestionStage.BLOCKED.value,
            "quality_state": IngestionQualityState.BLOCKED.value,
        }
        details = get_review_candidate_details(session, candidate.candidate_id)
        self.assertFalse(details.can_confirm)
        self.assertIn("dry_run_report_blocked", details.confirm_blockers)

    def test_no_file_persistence_created_by_review_functions(self):
        candidate = _owner_candidate()
        with tempfile.TemporaryDirectory() as tmpdir:
            def review_workflow():
                session = create_review_session_from_candidates([candidate], clock=CLOCK)
                store = ProjectMemoryStore(clock=CLOCK)
                apply_owner_review_decision(
                    session,
                    store,
                    build_owner_review_decision(
                        action=OwnerReviewAction.CONFIRM.value,
                        candidate_ids=[candidate.candidate_id],
                        owner_note="confirm",
                        clock=CLOCK,
                    ),
                    clock=CLOCK,
                )

            self.assertTrue(
                assert_no_file_persistence_created(review_workflow, watch_dir=tmpdir)
            )

    def test_module_has_no_import_time_side_effects(self):
        tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("import-time call detected in owner_review_control_surface.py")


if __name__ == "__main__":
    unittest.main()
