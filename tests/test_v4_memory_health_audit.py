# JARVIS v4 - MEMORY HEALTH AUDIT TESTS (Stage 2F S2F-M4)

from __future__ import annotations

import ast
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
from core.services.v4.memory_health_audit import (
    HealthCategory,
    HealthFinding,
    HealthSeverity,
    MemoryHealthReport,
    ReportStatus,
    assert_read_only_audit,
    audit_evidence_candidates,
    audit_project_memory_store,
    build_memory_health_report,
    classify_report_status,
    detect_basic_candidate_duplicate_groups,
    detect_duplicate_record_groups,
    owner_visible_health_summary,
    stable_health_finding_id,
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
    / "memory_health_audit.py"
)
CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)


def _temporal(state: str) -> dict:
    return {"state": state, "reason": "test"}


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
        "checksum": "abc123",
        "temporal_status": _temporal(TemporalState.CURRENT.value),
        "metadata": {},
    }
    defaults.update(kwargs)
    return ProjectMemoryEvidence(**defaults)


def _record(**kwargs) -> ProjectMemoryRecordEnvelope:
    defaults = {
        "record_id": "rec-1",
        "record_type": "project_fact",
        "key": "git_head",
        "value": "abc123",
        "authority": "repo",
        "lifecycle": ProjectMemoryLifecycle.CONFIRMED.value,
        "confidence": 0.9,
        "scope": "project",
        "evidence_ids": ["ev-1"],
        "created_at": CAPTURED,
        "updated_at": CAPTURED,
        "temporal_status": _temporal(TemporalState.CURRENT.value),
        "metadata": {},
    }
    defaults.update(kwargs)
    return ProjectMemoryRecordEnvelope(**defaults)


def _repo_citation(**kwargs):
    defaults = {
        "source_type": CitationSourceType.REPO.value,
        "source_ref": "git:abc123",
        "boundary_kind": CitationBoundaryKind.QUOTE.value,
        "quote_text": "sample quote",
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


class MemoryHealthAuditTests(unittest.TestCase):
    def test_stable_health_finding_id_deterministic(self):
        first = stable_health_finding_id("temporal", "ev-1", "warning")
        second = stable_health_finding_id("temporal", "ev-1", "warning")
        self.assertEqual(first, second)

    def test_health_finding_as_dict_deterministic(self):
        finding = HealthFinding(
            finding_id="f1",
            severity=HealthSeverity.WARNING.value,
            category=HealthCategory.TEMPORAL.value,
            subject_type="evidence",
            subject_id="ev-1",
            title="title",
            detail="detail",
            recommended_action="action",
            evidence_refs=["ev-1"],
            blocked=False,
            metadata={},
        )
        self.assertEqual(finding.as_dict()["finding_id"], "f1")

    def test_memory_health_report_has_blockers_false_with_no_blockers(self):
        report = MemoryHealthReport(report_id="r1", generated_at=CAPTURED, findings=[])
        self.assertFalse(report.has_blockers())

    def test_memory_health_report_has_blockers_true_with_blocked_critical(self):
        finding = HealthFinding(
            finding_id="f1",
            severity=HealthSeverity.CRITICAL.value,
            category=HealthCategory.SAFETY.value,
            subject_type="candidate",
            subject_id="c1",
            title="blocked",
            detail="detail",
            recommended_action="review",
            evidence_refs=[],
            blocked=True,
            metadata={},
        )
        report = MemoryHealthReport(report_id="r1", generated_at=CAPTURED, findings=[finding])
        self.assertTrue(report.has_blockers())

    def test_findings_by_severity_filters(self):
        info = HealthFinding(
            finding_id="f1",
            severity=HealthSeverity.INFO.value,
            category=HealthCategory.STORE.value,
            subject_type="record",
            subject_id="r1",
            title="info",
            detail="detail",
            recommended_action="action",
            evidence_refs=[],
            blocked=False,
            metadata={},
        )
        warning = HealthFinding(
            finding_id="f2",
            severity=HealthSeverity.WARNING.value,
            category=HealthCategory.STORE.value,
            subject_type="record",
            subject_id="r2",
            title="warn",
            detail="detail",
            recommended_action="action",
            evidence_refs=[],
            blocked=False,
            metadata={},
        )
        report = MemoryHealthReport(report_id="r1", generated_at=CAPTURED, findings=[info, warning])
        self.assertEqual(len(report.findings_by_severity(HealthSeverity.WARNING.value)), 1)

    def test_findings_by_category_filters(self):
        finding = HealthFinding(
            finding_id="f1",
            severity=HealthSeverity.WARNING.value,
            category=HealthCategory.PROVENANCE.value,
            subject_type="evidence",
            subject_id="ev-1",
            title="title",
            detail="detail",
            recommended_action="action",
            evidence_refs=[],
            blocked=False,
            metadata={},
        )
        report = MemoryHealthReport(report_id="r1", generated_at=CAPTURED, findings=[finding])
        self.assertEqual(len(report.findings_by_category(HealthCategory.PROVENANCE.value)), 1)

    def test_classify_report_status_pass_with_no_findings(self):
        report = MemoryHealthReport(report_id="r1", generated_at=CAPTURED, findings=[])
        self.assertEqual(classify_report_status(report), ReportStatus.PASS.value)

    def test_classify_report_status_pass_with_warnings(self):
        finding = HealthFinding(
            finding_id="f1",
            severity=HealthSeverity.WARNING.value,
            category=HealthCategory.TEMPORAL.value,
            subject_type="evidence",
            subject_id="ev-1",
            title="warn",
            detail="detail",
            recommended_action="action",
            evidence_refs=[],
            blocked=False,
            metadata={},
        )
        report = MemoryHealthReport(report_id="r1", generated_at=CAPTURED, findings=[finding])
        self.assertEqual(classify_report_status(report), ReportStatus.PASS_WITH_WARNINGS.value)

    def test_classify_report_status_blocked_with_blocked_critical(self):
        finding = HealthFinding(
            finding_id="f1",
            severity=HealthSeverity.CRITICAL.value,
            category=HealthCategory.SAFETY.value,
            subject_type="candidate",
            subject_id="c1",
            title="blocked",
            detail="detail",
            recommended_action="review",
            evidence_refs=[],
            blocked=True,
            metadata={},
        )
        report = MemoryHealthReport(report_id="r1", generated_at=CAPTURED, findings=[finding])
        self.assertEqual(classify_report_status(report), ReportStatus.BLOCKED.value)

    def test_audit_store_evidence_missing_source_ref_creates_provenance_finding(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence(source_ref=None, source_path=None))
        findings = audit_project_memory_store(store, clock=CLOCK)
        self.assertTrue(
            any(
                finding.category == HealthCategory.PROVENANCE.value
                and "missing_source_reference" in finding.title
                for finding in findings
            )
        )

    def test_audit_store_evidence_unknown_temporal_creates_temporal_finding(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence(temporal_status=_temporal(TemporalState.UNKNOWN.value)))
        findings = audit_project_memory_store(store, clock=CLOCK)
        self.assertTrue(any(finding.category == HealthCategory.TEMPORAL.value for finding in findings))

    def test_audit_store_record_without_evidence_creates_provenance_finding(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_record(_record(evidence_ids=[]))
        findings = audit_project_memory_store(store, clock=CLOCK)
        self.assertTrue(
            any(
                finding.category == HealthCategory.PROVENANCE.value
                and "missing_evidence" in finding.title
                for finding in findings
            )
        )

    def test_audit_store_bad_confidence_creates_error(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence())
        store.add_record(_record(confidence=1.5))
        findings = audit_project_memory_store(store, clock=CLOCK)
        self.assertTrue(
            any(
                finding.severity == HealthSeverity.ERROR.value
                and "confidence" in finding.title
                for finding in findings
            )
        )

    def test_audit_store_provider_internet_truth_creates_critical_authority_finding(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence(evidence_id="ev-provider", authority="provider_output"))
        store.add_record(
            _record(
                record_id="rec-provider",
                authority=ProjectMemoryAuthority.PROVIDER_OUTPUT.value,
                lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
                evidence_ids=["ev-provider"],
            )
        )
        findings = audit_project_memory_store(store, clock=CLOCK)
        self.assertTrue(
            any(
                finding.category == HealthCategory.AUTHORITY.value
                and finding.severity == HealthSeverity.CRITICAL.value
                for finding in findings
            )
        )

    def test_audit_store_duplicate_key_type_creates_duplicate_group(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence())
        store.add_record(_record(record_id="rec-1"))
        store.add_record(_record(record_id="rec-2", value="other"))
        groups = detect_duplicate_record_groups(store)
        findings = audit_project_memory_store(store, clock=CLOCK)
        self.assertEqual(len(groups), 1)
        self.assertTrue(any(finding.category == HealthCategory.DUPLICATE.value for finding in findings))

    def test_audit_candidate_without_citation_creates_citation_finding(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[],
            authority="repo",
            clock=CLOCK,
        )
        findings = audit_evidence_candidates([candidate], clock=CLOCK)
        self.assertTrue(
            any(
                finding.category == HealthCategory.CITATION.value
                and "missing_citation" in finding.title
                for finding in findings
            )
        )

    def test_audit_candidate_blocked_validation_creates_safety_blocker(self):
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[_repo_citation()],
            authority="repo",
            safety_marker="blocked",
            clock=CLOCK,
        )
        findings = audit_evidence_candidates([candidate], clock=CLOCK)
        self.assertTrue(
            any(
                finding.category == HealthCategory.SAFETY.value
                and finding.blocked
                for finding in findings
            )
        )

    def test_audit_external_candidate_creates_candidate_only_warning(self):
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
        findings = audit_evidence_candidates([candidate], clock=CLOCK)
        self.assertTrue(
            any("external_source_candidate_only" in finding.title for finding in findings)
        )

    def test_audit_citation_missing_boundary_creates_boundary_finding(self):
        citation = create_citation(
            source_type=CitationSourceType.REPO.value,
            source_ref="git:abc",
            boundary_kind=CitationBoundaryKind.QUOTE.value,
            clock=CLOCK,
        )
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[citation],
            authority="repo",
            clock=CLOCK,
        )
        findings = audit_evidence_candidates([candidate], clock=CLOCK)
        self.assertTrue(
            any(finding.category == HealthCategory.BOUNDARY.value for finding in findings)
        )

    def test_audit_citation_missing_source_creates_provenance_finding(self):
        citation = create_citation(
            source_type=CitationSourceType.REPO.value,
            boundary_kind=CitationBoundaryKind.SUMMARY.value,
            summary_text="summary only",
            clock=CLOCK,
        )
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[citation],
            authority="repo",
            clock=CLOCK,
        )
        findings = audit_evidence_candidates([candidate], clock=CLOCK)
        self.assertTrue(
            any(
                finding.category == HealthCategory.PROVENANCE.value
                and "missing_source_reference" in finding.title
                for finding in findings
            )
        )

    def test_audit_candidate_can_be_truth_now_creates_safety_critical(self):
        candidate = _repo_candidate()
        with patch.object(type(candidate), "can_be_truth_now", return_value=True):
            findings = audit_evidence_candidates([candidate], clock=CLOCK)
        self.assertTrue(
            any(
                finding.category == HealthCategory.SAFETY.value
                and finding.severity == HealthSeverity.CRITICAL.value
                for finding in findings
            )
        )

    def test_detect_duplicate_record_groups_deterministic(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence())
        store.add_record(_record(record_id="rec-1"))
        store.add_record(_record(record_id="rec-2", value="other"))
        first = detect_duplicate_record_groups(store)
        second = detect_duplicate_record_groups(store)
        self.assertEqual(first, second)

    def test_detect_basic_candidate_duplicate_groups_deterministic(self):
        first_candidate = _repo_candidate()
        second_candidate = _repo_candidate()
        groups = detect_basic_candidate_duplicate_groups([first_candidate, second_candidate])
        self.assertEqual(len(groups), 1)

    def test_build_memory_health_report_combines_store_and_candidate_findings(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence(source_ref=None, source_path=None))
        candidate = create_evidence_candidate(
            candidate_type="project_fact",
            key="k",
            value="v",
            citations=[],
            authority="repo",
            clock=CLOCK,
        )
        report = build_memory_health_report(store=store, candidates=[candidate], clock=CLOCK)
        self.assertGreater(report.store_evidence_count, 0)
        self.assertEqual(report.candidate_count, 1)
        self.assertGreater(len(report.findings), 0)

    def test_build_memory_health_report_generated_at_uses_fixed_temporal_clock(self):
        report = build_memory_health_report(clock=CLOCK)
        self.assertEqual(report.generated_at, CAPTURED)

    def test_owner_visible_health_summary_contains_counts(self):
        report = build_memory_health_report(
            store=ProjectMemoryStore(clock=CLOCK),
            candidates=[_repo_candidate()],
            clock=CLOCK,
        )
        summary = owner_visible_health_summary(report)
        self.assertIn("finding_count", summary)
        self.assertIn("candidate_count", summary)
        self.assertIn("status", summary)

    def test_owner_visible_health_summary_top_findings_max_5(self):
        store = ProjectMemoryStore(clock=CLOCK)
        for index in range(8):
            store.add_evidence(
                _evidence(
                    evidence_id=f"ev-{index}",
                    source_ref=None,
                    source_path=None,
                )
            )
        report = build_memory_health_report(store=store, clock=CLOCK)
        summary = owner_visible_health_summary(report)
        self.assertLessEqual(len(summary["top_findings"]), 5)

    def test_owner_visible_health_summary_does_not_dump_raw_quote_text(self):
        candidate = _repo_candidate()
        report = build_memory_health_report(candidates=[candidate], clock=CLOCK)
        summary = owner_visible_health_summary(report)
        dumped = str(summary)
        self.assertNotIn("sample quote", dumped)

    def test_audit_is_read_only_for_project_memory_store(self):
        store = ProjectMemoryStore(clock=CLOCK)
        store.add_evidence(_evidence())
        store.add_record(_record())
        unchanged = assert_read_only_audit(
            store,
            None,
            lambda: audit_project_memory_store(store, clock=CLOCK),
        )
        self.assertTrue(unchanged)

    def test_audit_is_read_only_for_candidates(self):
        candidate = _repo_candidate()
        unchanged = assert_read_only_audit(
            None,
            [candidate],
            lambda: audit_evidence_candidates([candidate], clock=CLOCK),
        )
        self.assertTrue(unchanged)

    def test_no_persistence_file_is_created_by_audit_functions(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("memory_health_audit_must_not_execute_calls_at_import_time")

        with tempfile.TemporaryDirectory() as tmpdir:
            before = set(Path(tmpdir).iterdir())
            store = ProjectMemoryStore(clock=CLOCK)
            build_memory_health_report(store=store, candidates=[_repo_candidate()], clock=CLOCK)
            owner_visible_health_summary(
                build_memory_health_report(store=store, candidates=[_repo_candidate()], clock=CLOCK)
            )
            after = set(Path(tmpdir).iterdir())
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
