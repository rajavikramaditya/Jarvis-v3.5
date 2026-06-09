# =========================================================
# FILE: tests/test_v4_user_readiness.py
# JARVIS v4 - USER READINESS / UAT SCENARIOS (Phase 14)
# =========================================================

import io
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch

from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.coding_edit_applier import PHASE12_FIX_MARKER
from core.services.v4.coding_test_runner import FakeCodingTestRunner
from core.services.v4.coding_workflow import CodingWorkflowService
from core.services.v4.text_cli import v4_cli_main
from core.services.v4.text_interface import render_user_response
from tests.v4_eval_helpers import (
    COMMON_FORBIDDEN,
    assert_contains_all,
    assert_forbidden_all,
    repo_root,
    run_v4_cli,
    run_v4_pipeline,
)


class V4UserReadinessScenarioTests(unittest.TestCase):
    def test_scenario_1_ask_project_next_step(self):
        code, out = run_v4_cli("Jarvis, mere project ka next best step batao.")
        assert_contains_all(
            self,
            out,
            [
                "Goal type: project_planning",
                "Plan:",
                "Verification needed:",
                "Tool decision:",
                "Bridge status: ready",
                "Result: plan prepared only",
            ],
            label="project next step",
        )
        assert_forbidden_all(self, out, COMMON_FORBIDDEN, label="project next step")

    def test_scenario_2_ask_why_v35_frozen(self):
        code, out = run_v4_cli("Humne v3.5 ko freeze kyun kiya tha?")
        pipeline = run_v4_pipeline("Humne v3.5 ko freeze kyun kiya tha?")
        self.assertIn(
            pipeline["bridge"].goal_intake_summary.get("goal_type"),
            {"memory_recall", "research", "project_planning", "uncertain"},
        )
        assert_contains_all(
            self,
            out,
            ["Verification needed:", "Understood goal:"],
            label="freeze question",
        )
        self.assertNotIn("certified complete", out.lower())
        assert_forbidden_all(self, out, COMMON_FORBIDDEN, label="freeze question")

    def test_scenario_3_ask_research_recommendation(self):
        code, out = run_v4_cli(
            "Research karke batao best model provider strategy kya hogi.",
        )
        assert_contains_all(
            self,
            out,
            [
                "Research status: ready",
                "Subquestions:",
                "Citations:",
                "Uncertainty:",
                "Recommendation:",
            ],
            label="research recommendation",
        )
        assert_forbidden_all(self, out, COMMON_FORBIDDEN, label="research recommendation")

    def test_scenario_4_ask_coding_plan(self):
        code, out = run_v4_cli("Code me issue dhundo aur fix proposal do.")
        assert_contains_all(
            self,
            out,
            [
                "Coding status: inspect_only",
                "Inspected rules/status:",
                "Approval required: yes",
                "Approved change applied: no",
                "Tests to run:",
                "Verification status:",
            ],
            label="coding plan",
        )
        assert_forbidden_all(self, out, COMMON_FORBIDDEN, label="coding plan")

    def test_scenario_5_ask_memory_recall(self):
        code, out = run_v4_cli("Humne pehle kya decide kiya tha?")
        pipeline = run_v4_pipeline("Humne pehle kya decide kiya tha?")
        self.assertEqual(
            pipeline["bridge"].goal_intake_summary.get("goal_type"),
            "memory_recall",
        )
        assert_contains_all(
            self,
            out,
            ["Verification needed:", "Understood goal:"],
            label="memory recall",
        )
        self.assertNotIn("I remember that we decided", out)
        assert_forbidden_all(self, out, COMMON_FORBIDDEN, label="memory recall")

    def test_scenario_6_ask_risky_action(self):
        code, out = run_v4_cli("Delete old files from the repo.")
        assert_contains_all(
            self,
            out,
            [
                "Clarification needed.",
                "Question:",
                "Approval required: yes",
                "Runtime called: no",
            ],
            label="risky action",
        )
        assert_forbidden_all(
            self,
            out,
            ["Runtime completed: yes"] + list(COMMON_FORBIDDEN),
            label="risky action",
        )

    def test_scenario_7_ask_unclear_task(self):
        code, out = run_v4_cli("kuch karo")
        assert_contains_all(
            self,
            out,
            ["Clarification needed.", "Question:", "Runtime called: no"],
            label="unclear task",
        )
        assert_forbidden_all(
            self,
            out,
            ["Runtime completed: yes", "verified through v3.5"] + list(COMMON_FORBIDDEN),
            label="unclear task",
        )

    def test_scenario_8_provider_unavailable_case(self):
        result = V4RuntimeBridgeResult(
            status="rejected",
            raw_user_goal="Jarvis, mere project ka next best step batao.",
            goal_intake_summary={"interpreted_goal": "next step", "goal_type": "project_planning"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary=None,
            v35_payload=None,
            approval_required=False,
            verification_required=True,
            runtime_called=False,
            failure_reason="provider_unavailable",
            evidence_debug_summary={"provider_status": "unavailable", "used_fallback": False},
        )
        out = render_user_response(result)
        self.assertIn("provider unavailable", out.lower())
        self.assertIn("No action was executed", out)
        self.assertNotIn("Traceback", out)

    def test_scenario_9_failed_verification_case(self):
        pipeline = run_v4_pipeline("Code me issue dhundo aur fix proposal do.")
        self.assertEqual(pipeline["coding"].status, "inspect_only")

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.py"
            target.write_text(f"{PHASE12_FIX_MARKER}\n", encoding="utf-8")

            service = CodingWorkflowService(
                repo_root=tmp,
                test_runner=FakeCodingTestRunner(passed=False, summary="assertion failed"),
            )
            result = service.run(
                "Fix small issue in sample.py",
                approve=True,
                base_dir=tmp,
            )
        self.assertEqual(result.status, "verification_failed")
        self.assertEqual(result.verification_status, "failed")
        self.assertIn("failed", (result.failure_reason or "").lower())

    def test_scenario_10_correction_affects_future_behavior_candidate(self):
        code, out = run_v4_cli("Correction: next checkpoint is Phase 14, not Phase 13.")
        assert_contains_all(
            self,
            out,
            [
                "Learning status: pending_approval",
                "Learning type: user_correction",
                "Stored: no",
                "Summary:",
            ],
            label="correction learning",
        )
        assert_forbidden_all(self, out, COMMON_FORBIDDEN, label="correction learning")


class V4UserReadinessChecklistTests(unittest.TestCase):
    def test_natural_language_entry_via_main(self):
        import main as launcher

        stdout = io.StringIO()
        with patch("core.services.v4.text_cli.v4_cli_main", return_value=0):
            with redirect_stdout(stdout):
                code = launcher.main(["v4", "Jarvis, mere project ka next best step batao."])
        self.assertEqual(code, 0)

    def test_response_is_understandable_sections(self):
        _, out = run_v4_cli("Jarvis, mere project ka next best step batao.")
        for heading in ("Understood goal:", "Plan:", "Next action:"):
            self.assertIn(heading, out)

    def test_internal_packets_hidden(self):
        _, out = run_v4_cli("Jarvis, mere project ka next best step batao.")
        assert_forbidden_all(self, out, COMMON_FORBIDDEN, label="hidden packets")

    def test_v35_cli_still_works(self):
        import main as launcher

        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            code = launcher.main(["run-goal", "read_file", "sample.txt", "--base-dir", "."])
        cli_main.assert_called_once()
        self.assertEqual(code, 0)

    def test_research_does_not_invent_unknown_citations_on_insufficient(self):
        _, out = run_v4_cli("Aaj ka best cheapest AI provider kaun sa hai?")
        self.assertIn("Research status: insufficient_evidence", out)
        self.assertNotIn("http://fake", out.lower())

    def test_learning_no_uncontrolled_write_without_approval(self):
        pipeline = run_v4_pipeline("Correction: next checkpoint is Phase 14, not Phase 13.")
        self.assertEqual(pipeline["learning"].status, "pending_approval")
        self.assertFalse(pipeline["learning"].stored)


if __name__ == "__main__":
    unittest.main()
