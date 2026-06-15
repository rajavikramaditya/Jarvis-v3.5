# JARVIS v4 - MEMORY OS IMPLEMENTATION DEMO TESTS (Stage 2F S2F-M10)

from __future__ import annotations

import ast
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from core.services.v4.memory_os_implementation_demo import (
    DemoStepState,
    DemoVerdict,
    DemoStepResult,
    MemoryOSImplementationDemoReport,
    assert_demo_no_persistence_created,
    build_demo_clock,
    owner_visible_memory_os_demo_summary,
    run_external_safety_demo,
    run_health_conflict_dedupe_demo,
    run_ingestion_owner_review_demo,
    run_memory_os_implementation_demo,
    run_no_hidden_truth_demo,
    run_retrieval_demo,
    run_temporal_demo,
    stable_demo_id,
)
from core.services.v4.project_memory_store import ProjectMemoryStore

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "services"
    / "v4"
    / "memory_os_implementation_demo.py"
)
CLOCK = build_demo_clock()
CAPTURED = datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)


class MemoryOSImplementationDemoTests(unittest.TestCase):
    def test_stable_demo_id_deterministic(self):
        first = stable_demo_id("demo", "a", "b")
        second = stable_demo_id("demo", "a", "b")
        self.assertEqual(first, second)

    def test_build_demo_clock_deterministic(self):
        first = build_demo_clock()
        second = build_demo_clock()
        self.assertEqual(first.now(), second.now())
        self.assertEqual(first.now(), CAPTURED)

    def test_demo_step_result_as_dict_deterministic(self):
        step = DemoStepResult(
            step_id="s1",
            title="title",
            state=DemoStepState.PASS.value,
            summary="summary",
            evidence={"k": "v"},
            warnings=[],
            blockers=[],
            metadata={},
        )
        self.assertEqual(step.as_dict()["step_id"], "s1")

    def test_memory_os_implementation_demo_report_has_failures_false_for_pass_report(self):
        report = MemoryOSImplementationDemoReport(
            demo_id="d1",
            generated_at=CAPTURED,
            verdict=DemoVerdict.PASS.value,
            steps=[
                DemoStepResult(
                    step_id="s1",
                    title="t",
                    state=DemoStepState.PASS.value,
                    summary="s",
                    evidence={},
                    warnings=[],
                    blockers=[],
                    metadata={},
                )
            ],
        )
        self.assertFalse(report.has_failures())

    def test_memory_os_implementation_demo_report_has_failures_true_for_fail_report(self):
        report = MemoryOSImplementationDemoReport(
            demo_id="d1",
            generated_at=CAPTURED,
            verdict=DemoVerdict.FAIL_INTEGRATION_GAP.value,
            steps=[
                DemoStepResult(
                    step_id="s1",
                    title="t",
                    state=DemoStepState.FAIL.value,
                    summary="s",
                    evidence={},
                    warnings=[],
                    blockers=["x"],
                    metadata={},
                )
            ],
        )
        self.assertTrue(report.has_failures())

    def test_step_by_id_returns_expected_step(self):
        step = DemoStepResult(
            step_id="temporal_awareness",
            title="t",
            state=DemoStepState.PASS.value,
            summary="s",
            evidence={},
            warnings=[],
            blockers=[],
            metadata={},
        )
        report = MemoryOSImplementationDemoReport(
            demo_id="d1",
            generated_at=CAPTURED,
            verdict=DemoVerdict.PASS.value,
            steps=[step],
        )
        self.assertEqual(report.step_by_id("temporal_awareness"), step)

    def test_temporal_demo_passes_and_includes_runtime_now_project_kernel_memory_os_age(self):
        step = run_temporal_demo(CLOCK)
        self.assertEqual(step.state, DemoStepState.PASS.value)
        self.assertIn("runtime_now", step.evidence)
        self.assertIn("project_age_days", step.evidence)
        self.assertIn("kernel_age_days", step.evidence)
        self.assertIn("memory_os_age_days", step.evidence)

    def test_temporal_demo_ages_are_computed_from_fixed_clock(self):
        step = run_temporal_demo(CLOCK)
        self.assertEqual(step.evidence["project_age_days"], 14)
        self.assertEqual(step.evidence["kernel_age_days"], 10)
        self.assertEqual(step.evidence["memory_os_age_days"], 5)

    def test_ingestion_owner_review_demo_creates_dry_run_with_auto_flags_false(self):
        step, _, _ = run_ingestion_owner_review_demo(CLOCK)
        self.assertFalse(step.evidence["auto_persist"])
        self.assertFalse(step.evidence["auto_confirm"])

    def test_ingestion_owner_review_demo_requires_explicit_decision_before_confirmed_record(
        self,
    ):
        step, _, meta = run_ingestion_owner_review_demo(CLOCK)
        self.assertFalse(any(meta["pre_confirm_truth_checks"]))
        self.assertTrue(step.evidence["confirmed_record_ids"])

    def test_confirmed_record_can_answer_as_truth_true_only_after_owner_decision(self):
        _, store, meta = run_ingestion_owner_review_demo(CLOCK)
        self.assertFalse(any(meta["pre_confirm_truth_checks"]))
        self.assertTrue(any(meta["post_confirm_truth_checks"]))
        self.assertTrue(store.list_records()[0].can_answer_as_truth())

    def test_retrieval_demo_selects_confirmed_record(self):
        _, store, _ = run_ingestion_owner_review_demo(CLOCK)
        step, summary = run_retrieval_demo(store, CLOCK)
        self.assertEqual(step.state, DemoStepState.PASS.value)
        self.assertGreater(summary.get("selected_count", 0), 0)

    def test_retrieval_demo_includes_why_selected_and_evidence_refs(self):
        _, store, _ = run_ingestion_owner_review_demo(CLOCK)
        step, _ = run_retrieval_demo(store, CLOCK)
        cards = step.evidence["selected_cards"]
        self.assertTrue(cards[0]["why_selected"])
        self.assertTrue(cards[0]["evidence_refs"])

    def test_retrieval_demo_does_not_generate_final_answer(self):
        _, store, _ = run_ingestion_owner_review_demo(CLOCK)
        _, summary = run_retrieval_demo(store, CLOCK)
        self.assertNotIn("final_answer", summary)

    def test_health_conflict_dedupe_demo_returns_summaries(self):
        _, store, _ = run_ingestion_owner_review_demo(CLOCK)
        step, health, conflict = run_health_conflict_dedupe_demo(store, CLOCK)
        self.assertEqual(step.state, DemoStepState.PASS.value)
        self.assertIn("status", health)
        self.assertIn("status", conflict)

    def test_health_conflict_dedupe_demo_is_preview_only_read_only(self):
        _, store, _ = run_ingestion_owner_review_demo(CLOCK)
        before = store.as_dict()
        step, _, _ = run_health_conflict_dedupe_demo(store, CLOCK)
        self.assertEqual(store.as_dict(), before)
        self.assertEqual(step.state, DemoStepState.PASS.value)

    def test_external_safety_demo_shows_no_owner_confirm_not_confirmable(self):
        step, summary = run_external_safety_demo(CLOCK)
        self.assertFalse(step.evidence["internet_without_confirm"])
        self.assertEqual(
            summary["without_owner_confirmation"]["confirmable_count"],
            0,
        )

    def test_external_safety_demo_shows_owner_confirmed_safe_internet_candidate_confirmable(
        self,
    ):
        step, summary = run_external_safety_demo(CLOCK)
        self.assertTrue(step.evidence["internet_with_confirm"])
        self.assertEqual(summary["with_owner_confirmation"]["confirmable_count"], 1)

    def test_external_safety_demo_blocks_provider_llm_truth(self):
        step, _ = run_external_safety_demo(CLOCK)
        self.assertFalse(step.evidence["provider_with_confirm"])

    def test_no_hidden_truth_demo_proves_auto_flags_false(self):
        step = run_no_hidden_truth_demo(CLOCK)
        self.assertFalse(step.evidence["auto_persist"])
        self.assertFalse(step.evidence["auto_confirm"])

    def test_no_hidden_truth_demo_proves_release_tag_created_false(self):
        step = run_no_hidden_truth_demo(CLOCK)
        self.assertFalse(step.evidence["release_tag_created"])

    def test_run_memory_os_implementation_demo_returns_pass_or_pass_with_notes(self):
        report = run_memory_os_implementation_demo(clock=CLOCK)
        self.assertIn(
            report.verdict,
            {DemoVerdict.PASS.value, DemoVerdict.PASS_WITH_NOTES.value},
        )

    def test_run_memory_os_implementation_demo_includes_all_required_steps(self):
        report = run_memory_os_implementation_demo(clock=CLOCK)
        step_ids = {step.step_id for step in report.steps}
        self.assertEqual(
            step_ids,
            {
                "temporal_awareness",
                "ingestion_owner_review",
                "retrieval_discipline",
                "health_conflict_dedupe",
                "external_safety",
                "no_hidden_truth",
            },
        )

    def test_owner_visible_memory_os_demo_summary_compact_counts(self):
        report = run_memory_os_implementation_demo(clock=CLOCK)
        summary = owner_visible_memory_os_demo_summary(report)
        self.assertEqual(summary["step_count"], 6)
        self.assertIn("confirmed_record_count", summary)

    def test_owner_visible_memory_os_demo_summary_recommended_action_requires_owner_acceptance(
        self,
    ):
        report = run_memory_os_implementation_demo(clock=CLOCK)
        summary = owner_visible_memory_os_demo_summary(report)
        if report.verdict in {DemoVerdict.PASS.value, DemoVerdict.PASS_WITH_NOTES.value}:
            self.assertEqual(summary["recommended_next_action"], "owner_acceptance_review_required")

    def test_demo_does_not_persist_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            def run_demo():
                run_memory_os_implementation_demo(clock=CLOCK)

            self.assertTrue(assert_demo_no_persistence_created(run_demo, watch_dir=tmpdir))

    def test_demo_does_not_use_network_provider_tool_subprocess_imports_calls(self):
        tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
        banned = ("requests", "urllib", "httpx", "subprocess", "openai", "socket")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(any(token in alias.name for token in banned))
            if isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(any(token in node.module for token in banned))

    def test_demo_does_not_read_root_temp_jsonl_files(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("memory_os_confirmation.jsonl", source)

    def test_demo_output_is_deterministic_with_fixed_temporal_clock(self):
        first = run_memory_os_implementation_demo(clock=CLOCK)
        second = run_memory_os_implementation_demo(clock=CLOCK)
        self.assertEqual(first.verdict, second.verdict)
        self.assertEqual(first.demo_id, second.demo_id)
        self.assertEqual(first.confirmed_record_ids, second.confirmed_record_ids)

    def test_demo_report_as_dict_serializes_datetimes(self):
        report = run_memory_os_implementation_demo(clock=CLOCK)
        payload = report.as_dict()
        self.assertEqual(payload["generated_at"], "2026-06-15T00:00:00Z")

    def test_module_has_no_import_time_side_effects(self):
        tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("import-time call detected in memory_os_implementation_demo.py")


if __name__ == "__main__":
    unittest.main()
