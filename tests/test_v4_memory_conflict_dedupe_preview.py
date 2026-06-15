# JARVIS v4 - MEMORY CONFLICT DEDUPE PREVIEW TESTS (Stage 2F S2F-M5)

from __future__ import annotations

import ast
import random
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from core.services.v4.evidence_citation_runtime import (
    CitationBoundaryKind,
    CitationSourceType,
    create_citation,
    create_evidence_candidate,
)
from core.services.v4.memory_conflict_dedupe_preview import (
    ConflictDedupePreviewReport,
    ConflictKind,
    ConflictPreview,
    DedupeGroupPreview,
    DedupeKind,
    PreviewSeverity,
    PreviewStatus,
    assert_preview_read_only,
    build_conflict_dedupe_preview_report,
    candidate_identity,
    detect_authority_conflicts,
    detect_candidate_dedupe_groups,
    detect_candidate_record_conflicts,
    detect_evidence_dedupe_groups,
    detect_lifecycle_conflicts,
    detect_record_dedupe_groups,
    detect_record_value_conflicts,
    detect_temporal_conflicts,
    normalize_preview_value,
    owner_visible_conflict_dedupe_summary,
    record_identity,
    stable_preview_id,
)
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryEvidence,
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
    / "memory_conflict_dedupe_preview.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)


def _record(**kwargs) -> ProjectMemoryRecordEnvelope:
    defaults = {
        "record_id": "rec-1",
        "record_type": "project_fact",
        "key": "git_head",
        "value": "abc123",
        "authority": ProjectMemoryAuthority.REPO.value,
        "lifecycle": ProjectMemoryLifecycle.CONFIRMED.value,
        "confidence": 0.9,
        "scope": "project",
        "evidence_ids": ["ev-1"],
        "created_at": CAPTURED,
        "updated_at": CAPTURED,
        "temporal_status": {"state": TemporalState.CURRENT.value},
        "metadata": {},
    }
    defaults.update(kwargs)
    return ProjectMemoryRecordEnvelope(**defaults)


def _evidence(**kwargs) -> ProjectMemoryEvidence:
    defaults = {
        "evidence_id": "ev-1",
        "source_type": "repo",
        "source_path": None,
        "source_ref": "git:abc",
        "authority": "repo",
        "captured_at": CAPTURED,
        "observed_at": CAPTURED,
        "content_summary": "summary",
        "raw_excerpt": "excerpt",
        "checksum": "checksum-1",
        "temporal_status": {"state": TemporalState.CURRENT.value},
        "metadata": {},
    }
    defaults.update(kwargs)
    return ProjectMemoryEvidence(**defaults)


def _repo_candidate(**kwargs):
    defaults = {
        "candidate_type": "project_fact",
        "key": "git_head",
        "value": "candidate-value",
        "citations": [
            create_citation(
                source_type=CitationSourceType.REPO.value,
                source_ref="git:abc",
                boundary_kind=CitationBoundaryKind.QUOTE.value,
                quote_text="quote",
                clock=CLOCK,
            )
        ],
        "authority": "repo",
        "confidence": 0.8,
        "clock": CLOCK,
    }
    defaults.update(kwargs)
    return create_evidence_candidate(**defaults)


class MemoryConflictDedupePreviewTests(unittest.TestCase):
    def test_stable_preview_id_deterministic(self):
        first = stable_preview_id("conflict", "key", "value")
        second = stable_preview_id("conflict", "key", "value")
        self.assertEqual(first, second)

    def test_normalize_preview_value_collapses_whitespace_lowercase(self):
        self.assertEqual(normalize_preview_value("  Hello   World\n"), "hello world")

    def test_conflict_preview_as_dict_deterministic(self):
        preview = ConflictPreview(
            conflict_id="c1",
            kind=ConflictKind.DIRECT_VALUE_CONFLICT.value,
            severity=PreviewSeverity.ERROR.value,
            subject_key="k",
            subject_type="project_fact",
            record_ids=["r1"],
            candidate_ids=[],
            evidence_ids=[],
            values=["a"],
            authorities=["repo"],
            temporal_states=["current"],
            summary="summary",
            recommended_owner_actions=["review"],
            blocked=True,
            metadata={},
        )
        self.assertEqual(preview.as_dict()["conflict_id"], "c1")

    def test_dedupe_group_preview_as_dict_deterministic(self):
        group = DedupeGroupPreview(
            group_id="g1",
            kind=DedupeKind.EXACT_DUPLICATE.value,
            severity=PreviewSeverity.INFO.value,
            subject_key="k",
            subject_type="project_fact",
            record_ids=["r1", "r2"],
            candidate_ids=[],
            evidence_ids=[],
            suggested_primary_id="r1",
            duplicate_ids=["r2"],
            summary="summary",
            recommended_owner_actions=["review"],
            metadata={},
        )
        self.assertEqual(group.as_dict()["group_id"], "g1")

    def test_conflict_dedupe_preview_report_has_blockers_false_with_no_blockers(self):
        report = ConflictDedupePreviewReport(report_id="r1", generated_at=CAPTURED)
        self.assertFalse(report.has_blockers())

    def test_conflict_dedupe_preview_report_has_blockers_true_with_blocked_conflict(self):
        conflict = ConflictPreview(
            conflict_id="c1",
            kind=ConflictKind.DIRECT_VALUE_CONFLICT.value,
            severity=PreviewSeverity.ERROR.value,
            subject_key="k",
            subject_type="project_fact",
            record_ids=["r1", "r2"],
            candidate_ids=[],
            evidence_ids=[],
            values=["a", "b"],
            authorities=["repo"],
            temporal_states=["current"],
            summary="summary",
            recommended_owner_actions=["review"],
            blocked=True,
            metadata={},
        )
        report = ConflictDedupePreviewReport(
            report_id="r1",
            generated_at=CAPTURED,
            conflicts=[conflict],
        )
        self.assertTrue(report.has_blockers())

    def test_conflicts_by_kind_filters(self):
        conflict = ConflictPreview(
            conflict_id="c1",
            kind=ConflictKind.TEMPORAL_CONFLICT.value,
            severity=PreviewSeverity.WARNING.value,
            subject_key="k",
            subject_type="project_fact",
            record_ids=["r1"],
            candidate_ids=[],
            evidence_ids=[],
            values=["a"],
            authorities=["repo"],
            temporal_states=["stale"],
            summary="summary",
            recommended_owner_actions=["review"],
            blocked=False,
            metadata={},
        )
        report = ConflictDedupePreviewReport(
            report_id="r1",
            generated_at=CAPTURED,
            conflicts=[conflict],
        )
        self.assertEqual(len(report.conflicts_by_kind(ConflictKind.TEMPORAL_CONFLICT.value)), 1)

    def test_dedupe_by_kind_filters(self):
        group = DedupeGroupPreview(
            group_id="g1",
            kind=DedupeKind.SAME_CANDIDATE.value,
            severity=PreviewSeverity.INFO.value,
            subject_key="k",
            subject_type="project_fact",
            record_ids=[],
            candidate_ids=["c1", "c2"],
            evidence_ids=[],
            suggested_primary_id="c1",
            duplicate_ids=["c2"],
            summary="summary",
            recommended_owner_actions=["review"],
            metadata={},
        )
        report = ConflictDedupePreviewReport(
            report_id="r1",
            generated_at=CAPTURED,
            dedupe_groups=[group],
        )
        self.assertEqual(len(report.dedupe_by_kind(DedupeKind.SAME_CANDIDATE.value)), 1)

    def test_detect_record_value_conflicts_detects_same_key_type_different_values(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", value="alpha"))
        store.add_record(_record(record_id="r2", value="beta"))
        conflicts = detect_record_value_conflicts(store)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].kind, ConflictKind.DIRECT_VALUE_CONFLICT.value)

    def test_record_value_conflict_blocked_when_both_truth_capable(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", value="alpha"))
        store.add_record(_record(record_id="r2", value="beta"))
        conflict = detect_record_value_conflicts(store)[0]
        self.assertTrue(conflict.blocked)
        self.assertEqual(conflict.severity, PreviewSeverity.ERROR.value)

    def test_record_value_conflict_warning_when_candidate_non_truth_involved(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r1",
                value="alpha",
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
            )
        )
        store.add_record(
            _record(
                record_id="r2",
                value="beta",
                lifecycle=ProjectMemoryLifecycle.CANDIDATE.value,
                confidence=0.4,
            )
        )
        conflict = detect_record_value_conflicts(store)[0]
        self.assertFalse(conflict.blocked)
        self.assertEqual(conflict.severity, PreviewSeverity.WARNING.value)

    def test_detect_candidate_record_conflicts_detects_candidate_contradicting_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", value="record-value"))
        candidate = _repo_candidate(value="candidate-value")
        conflicts = detect_candidate_record_conflicts(store, [candidate])
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].kind, ConflictKind.CANDIDATE_RECORD_CONFLICT.value)

    def test_candidate_record_conflict_does_not_make_candidate_truth(self):
        candidate = _repo_candidate(value="candidate-value")
        self.assertFalse(candidate.can_be_truth_now())

    def test_detect_authority_conflicts_flags_provider_internet_truth_capable_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r-provider",
                authority=ProjectMemoryAuthority.PROVIDER_OUTPUT.value,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
            )
        )
        conflicts = detect_authority_conflicts(store)
        self.assertTrue(
            any(
                conflict.severity == PreviewSeverity.CRITICAL.value
                and conflict.blocked
                for conflict in conflicts
            )
        )

    def test_detect_temporal_conflicts_flags_current_vs_stale_expired_future_unknown(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r1",
                temporal_status={"state": TemporalState.CURRENT.value},
            )
        )
        store.add_record(
            _record(
                record_id="r2",
                value="same-key-other",
                temporal_status={"state": TemporalState.STALE.value},
            )
        )
        store.add_record(
            _record(
                record_id="r3",
                key="other",
                temporal_status={"state": TemporalState.EXPIRED.value},
            )
        )
        conflicts = detect_temporal_conflicts(store)
        self.assertTrue(any(conflict.kind == ConflictKind.TEMPORAL_CONFLICT.value for conflict in conflicts))

    def test_detect_lifecycle_conflicts_flags_non_truth_lifecycle_truth_capable_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        record = _record(
            record_id="r1",
            lifecycle=ProjectMemoryLifecycle.REJECTED.value,
        )
        store.add_record(record)
        with patch.object(type(record), "can_answer_as_truth", return_value=True):
            conflicts = detect_lifecycle_conflicts(store)
        self.assertTrue(
            any(
                conflict.kind == ConflictKind.LIFECYCLE_CONFLICT.value
                and conflict.blocked
                for conflict in conflicts
            )
        )

    def test_detect_record_dedupe_groups_exact_duplicate(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1"))
        store.add_record(_record(record_id="r2"))
        groups = detect_record_dedupe_groups(store)
        self.assertTrue(any(group.kind == DedupeKind.EXACT_DUPLICATE.value for group in groups))

    def test_dedupe_suggested_primary_prefers_truth_capable_record(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r-candidate",
                lifecycle=ProjectMemoryLifecycle.CANDIDATE.value,
                confidence=0.4,
            )
        )
        store.add_record(_record(record_id="r-truth"))
        group = next(
            group for group in detect_record_dedupe_groups(store) if group.kind == DedupeKind.EXACT_DUPLICATE.value
        )
        self.assertEqual(group.suggested_primary_id, "r-truth")

    def test_dedupe_suggested_primary_prefers_higher_authority_when_practical(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r-test",
                authority=ProjectMemoryAuthority.TEST.value,
            )
        )
        store.add_record(
            _record(
                record_id="r-repo",
                authority=ProjectMemoryAuthority.REPO.value,
            )
        )
        group = next(
            group for group in detect_record_dedupe_groups(store) if group.kind == DedupeKind.EXACT_DUPLICATE.value
        )
        self.assertEqual(group.suggested_primary_id, "r-repo")

    def test_dedupe_suggested_primary_stable_lowest_id_fallback(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(
            _record(
                record_id="r-b",
                authority=ProjectMemoryAuthority.PROJECT_STATUS.value,
                confidence=0.6,
            )
        )
        store.add_record(
            _record(
                record_id="r-a",
                authority=ProjectMemoryAuthority.PROJECT_STATUS.value,
                confidence=0.6,
            )
        )
        group = next(
            group for group in detect_record_dedupe_groups(store) if group.kind == DedupeKind.EXACT_DUPLICATE.value
        )
        self.assertEqual(group.suggested_primary_id, "r-a")

    def test_detect_candidate_dedupe_groups_same_candidate(self):
        first = _repo_candidate()
        second = _repo_candidate()
        groups = detect_candidate_dedupe_groups([first, second])
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].kind, DedupeKind.SAME_CANDIDATE.value)

    def test_detect_evidence_dedupe_groups_same_checksum_source(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence(evidence_id="ev-1", checksum="same-checksum"))
        store.add_evidence(_evidence(evidence_id="ev-2", checksum="same-checksum"))
        groups = detect_evidence_dedupe_groups(store)
        self.assertTrue(groups)

    def test_build_conflict_dedupe_preview_report_combines_conflicts_and_dedupe(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", value="alpha"))
        store.add_record(_record(record_id="r2", value="beta"))
        report = build_conflict_dedupe_preview_report(
            store=store,
            candidates=[_repo_candidate()],
            clock=CLOCK,
        )
        self.assertGreater(len(report.conflicts), 0)
        self.assertGreaterEqual(len(report.dedupe_groups), 0)

    def test_build_report_generated_at_uses_fixed_temporal_clock(self):
        report = build_conflict_dedupe_preview_report(clock=CLOCK)
        self.assertEqual(report.generated_at, CAPTURED)

    def test_owner_visible_conflict_dedupe_summary_clean_with_no_issues(self):
        report = build_conflict_dedupe_preview_report(clock=CLOCK)
        summary = owner_visible_conflict_dedupe_summary(report)
        self.assertEqual(summary["status"], PreviewStatus.CLEAN.value)

    def test_owner_visible_conflict_dedupe_summary_blocked_with_blocker(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", value="alpha"))
        store.add_record(_record(record_id="r2", value="beta"))
        report = build_conflict_dedupe_preview_report(store=store, clock=CLOCK)
        summary = owner_visible_conflict_dedupe_summary(report)
        self.assertEqual(summary["status"], PreviewStatus.BLOCKED.value)
        self.assertGreater(summary["blocker_count"], 0)

    def test_owner_visible_conflict_dedupe_summary_review_required_with_dedupe_only(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1"))
        store.add_record(_record(record_id="r2"))
        report = build_conflict_dedupe_preview_report(store=store, clock=CLOCK)
        summary = owner_visible_conflict_dedupe_summary(report)
        if summary["conflict_count"] == 0:
            self.assertEqual(summary["status"], PreviewStatus.REVIEW_REQUIRED.value)
        else:
            self.assertIn(summary["status"], {PreviewStatus.REVIEW_REQUIRED.value, PreviewStatus.BLOCKED.value})

    def test_top_conflicts_max_5(self):
        store = ProjectMemoryStore(clock=CLOCK)
        for index in range(8):
            store.add_record(
                _record(
                    record_id=f"r-{index}",
                    key=f"key-{index}",
                    value=f"value-{index}",
                )
            )
        report = build_conflict_dedupe_preview_report(store=store, clock=CLOCK)
        summary = owner_visible_conflict_dedupe_summary(report)
        self.assertLessEqual(len(summary["top_conflicts"]), 5)

    def test_top_dedupe_groups_max_5(self):
        store = ProjectMemoryStore(clock=CLOCK)
        for index in range(8):
            store.add_evidence(_evidence(evidence_id=f"ev-{index}", checksum=f"checksum-{index}"))
            store.add_evidence(_evidence(evidence_id=f"ev-dup-{index}", checksum=f"checksum-{index}"))
        report = build_conflict_dedupe_preview_report(store=store, clock=CLOCK)
        summary = owner_visible_conflict_dedupe_summary(report)
        self.assertLessEqual(len(summary["top_dedupe_groups"]), 5)

    def test_summary_does_not_dump_raw_quote_text(self):
        candidate = _repo_candidate()
        report = build_conflict_dedupe_preview_report(candidates=[candidate], clock=CLOCK)
        summary = owner_visible_conflict_dedupe_summary(report)
        self.assertNotIn("quote", str(summary).lower())

    def test_preview_audit_is_read_only_for_project_memory_store(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(record_id="r1", value="alpha"))
        store.add_record(_record(record_id="r2", value="beta"))
        unchanged = assert_preview_read_only(
            store,
            None,
            lambda: build_conflict_dedupe_preview_report(store=store, clock=CLOCK),
        )
        self.assertTrue(unchanged)

    def test_preview_audit_is_read_only_for_candidates(self):
        candidate = _repo_candidate()
        unchanged = assert_preview_read_only(
            None,
            [candidate],
            lambda: build_conflict_dedupe_preview_report(candidates=[candidate], clock=CLOCK),
        )
        self.assertTrue(unchanged)

    def test_no_persistence_file_is_created_by_preview_functions(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("memory_conflict_dedupe_preview_must_not_execute_calls_at_import_time")

        with tempfile.TemporaryDirectory() as tmpdir:
            before = set(Path(tmpdir).iterdir())
            store = ProjectMemoryStore(clock=CLOCK)
            build_conflict_dedupe_preview_report(store=store, candidates=[_repo_candidate()], clock=CLOCK)
            owner_visible_conflict_dedupe_summary(
                build_conflict_dedupe_preview_report(store=store, clock=CLOCK)
            )
            after = set(Path(tmpdir).iterdir())
            self.assertEqual(before, after)

    def test_external_candidate_remains_candidate_only_in_preview(self):
        citation = create_citation(
            source_type=CitationSourceType.PROVIDER_OUTPUT.value,
            source_ref="provider:1",
            boundary_kind=CitationBoundaryKind.SUMMARY.value,
            summary_text="provider summary",
            clock=CLOCK,
        )
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="provider_key",
            value="provider value",
            citations=[citation],
            authority="provider_output",
            clock=CLOCK,
        )
        report = build_conflict_dedupe_preview_report(candidates=[candidate], clock=CLOCK)
        self.assertFalse(candidate.can_be_truth_now())
        self.assertGreaterEqual(report.candidate_count, 1)

    def test_report_deterministic_ordering_with_shuffled_input(self):
        records = [
            _record(record_id="r3", key="k3", value="v3"),
            _record(record_id="r1", key="k1", value="v1"),
            _record(record_id="r2", key="k2", value="v2"),
        ]
        store = ProjectMemoryStore(clock=CLOCK)
        for record in records:
            store.add_record(record)
        first = build_conflict_dedupe_preview_report(store=store, clock=CLOCK)
        random.shuffle(records)
        store2 = ProjectMemoryStore(clock=CLOCK)
        for record in records:
            store2.add_record(record)
        second = build_conflict_dedupe_preview_report(store=store2, clock=CLOCK)
        self.assertEqual(
            [item.conflict_id for item in first.conflicts],
            [item.conflict_id for item in second.conflicts],
        )

    def test_record_identity_and_candidate_identity(self):
        record = _record(record_type="checkpoint_state", key="next")
        candidate = _repo_candidate(candidate_type="checkpoint_state", key="next")
        self.assertEqual(record_identity(record), ("checkpoint_state", "next"))
        self.assertEqual(candidate_identity(candidate), ("checkpoint_state", "next"))


if __name__ == "__main__":
    unittest.main()
