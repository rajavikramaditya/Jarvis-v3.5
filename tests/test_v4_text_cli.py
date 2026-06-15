import ast
import io
import importlib
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.text_cli import v4_cli_main
from core.services.v4.text_interface import (
    exit_code_for_result,
    render_user_response,
)
from core.services.v4.status_aggregator import load_project_status_snapshot


class V4TextInterfaceTests(unittest.TestCase):
    def test_main_help_still_works(self):
        main = self._fresh_main()
        stderr = io.StringIO()
        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            with redirect_stderr(stderr):
                code = main.main(["--help"])
        self.assertEqual(code, 0)
        cli_main.assert_called_once_with(["--help"])
        self.assertIn("v4 natural goal", stderr.getvalue())

    def test_v4_command_appears_in_help_hint(self):
        main = self._fresh_main()
        stderr = io.StringIO()
        with patch("core.services.runtime_cli.cli_main", return_value=0):
            with redirect_stderr(stderr):
                main.main(["--help"])
        self.assertIn("python main.py v4", stderr.getvalue())

    def test_v4_project_planning_command(self):
        out = self._run_v4("Jarvis, mere project ka next best step batao.")
        self.assertIn("Understood goal:", out)
        self.assertIn("Goal type: project_planning", out)
        self.assertIn("Plan:", out)
        self.assertIn("Verification needed:", out)
        self.assertIn("Bridge status: ready", out)
        self.assertIn("Tool decision:", out)

    def test_v4_project_planning_verification_line_is_owner_readable(self):
        out = self._run_v4("Jarvis, mere project ka next best step batao.")
        self.assertIn(
            "Verification needed: PROJECT_STATUS.md + master roadmap + memory provenance",
            out,
        )
        self.assertNotIn("memormd", out.lower())

    def test_v4_delete_request_shows_clarification(self):
        out = self._run_v4("Delete old files from the repo.")
        self.assertIn("Clarification needed.", out)
        self.assertIn("Question:", out)
        self.assertIn("Approval required: yes", out)
        self.assertIn("Runtime called: no", out)

    def test_blocked_plan_does_not_call_runtime(self):
        out = self._run_v4("Delete old files from the repo.")
        self.assertIn("Runtime called: no", out)
        self.assertIn("Clarification needed.", out)

    def test_provider_unavailable_response_is_safe(self):
        result = V4RuntimeBridgeResult(
            status="rejected",
            raw_user_goal="test goal",
            goal_intake_summary={"interpreted_goal": "test", "goal_type": "uncertain"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary=None,
            v35_payload=None,
            approval_required=False,
            verification_required=True,
            runtime_called=False,
            failure_reason="provider_unavailable",
            evidence_debug_summary={
                "provider_status": "unavailable",
                "used_fallback": False,
            },
        )
        text = render_user_response(result)
        self.assertIn("provider unavailable", text.lower())
        self.assertIn("No action was executed", text)
        self.assertEqual(exit_code_for_result(result), 1)

    def test_runtime_bridge_failure_response_is_safe(self):
        result = V4RuntimeBridgeResult(
            status="failed",
            raw_user_goal="Jarvis, mere project ka next best step batao.",
            goal_intake_summary={
                "interpreted_goal": "next step",
                "goal_type": "project_planning",
            },
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "plan", "task_count": 1, "evidence_required": []},
            v35_payload=None,
            approval_required=False,
            verification_required=True,
            runtime_called=True,
            failure_reason="unsupported_read_goal",
            runtime_result={"completed": False, "verified": False},
        )
        text = render_user_response(result)
        self.assertIn("Bridge/runtime error", text)
        self.assertIn("What was not done", text)
        self.assertNotIn("Traceback", text)
        self.assertEqual(exit_code_for_result(result), 1)

    def test_internal_packets_hidden_in_normal_output(self):
        out = self._run_v4("Jarvis, mere project ka next best step batao.")
        self.assertNotIn("plan_id", out)
        self.assertNotIn("v4_bridge", out)
        self.assertNotIn("intake_id", out)

    def test_json_output_mode(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["Jarvis, mere project ka next best step batao.", "--json"])
        self.assertEqual(code, 0)
        self.assertIn('"goal_type": "project_planning"', stdout.getvalue())

    def test_debug_output_mode(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                ["Jarvis, mere project ka next best step batao.", "--debug"],
            )
        self.assertEqual(code, 0)
        self.assertIn("Debug:", stdout.getvalue())
        self.assertIn("provider_status:", stdout.getvalue())
        self.assertIn("response_mode: plan", stdout.getvalue())

    def test_casual_answer_uses_answer_mode_not_plan_only(self):
        out = self._run_v4("python kya hai")
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertNotIn("Plan: Provide a direct explanation", out)
        self.assertIn("Runtime called: no", out)

    def test_casual_answer_debug_shows_answer_mode(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["python kya hai", "--debug"])
        self.assertEqual(code, 0)
        self.assertIn("response_mode: answer", stdout.getvalue())

    def test_existing_v35_command_not_broken(self):
        main = self._fresh_main()
        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            code = main.main(["run-goal", "read_file", "sample.txt", "--base-dir", "."])
        cli_main.assert_called_once_with(
            ["run-goal", "read_file", "sample.txt", "--base-dir", "."],
        )
        self.assertEqual(code, 0)

    def test_hindi_natural_goal_output(self):
        out = self._run_v4("Jarvis, mere project ka next best step batao.")
        self.assertIn("Goal type: project_planning", out)

    def test_hinglish_natural_goal_output(self):
        out = self._run_v4("Project ka next best step batao.")
        self.assertIn("Understood goal:", out)

    def test_english_natural_goal_output(self):
        out = self._run_v4("What is the next safe checkpoint for JARVIS v4?")
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertIn("Runtime called: no", out)

    def test_next_allowed_checkpoint_uses_local_evidence_without_provider(self):
        out = self._run_v4(
            "Next allowed checkpoint kya hai aur kis evidence par based hai?",
        )
        self.assertIn("Status summary from project and health facts:", out)
        self.assertIn("Next allowed checkpoint:", out)
        self.assertIn("Evidence bundle", out)
        self.assertNotIn("provider unavailable", out.lower())
        self.assertNotIn("Research status:", out)

    def test_v5_tag_status_from_project_status_without_provider(self):
        out = self._run_v4(
            "Kya v5.0.0 tag create ho chuka hai? source ke sath jawab do.",
        )
        self.assertIn("v5.0.0 tag status:", out)
        self.assertIn("BLOCKED", out)
        self.assertIn("not created", out.lower())
        self.assertNotIn("Plan:", out)

    def test_graph_memory_status_not_clarification(self):
        out = self._run_v4("Kya graph memory implement ho chuki hai?")
        self.assertIn("Status summary from project and health facts:", out)
        self.assertTrue(
            "Feature checkpoint row:" in out
            or "Feature status for 'graph memory':" in out
        )
        self.assertNotIn("Clarification needed.", out)

    def test_l9_dependency_question_not_clarification(self):
        out = self._run_v4("Mere project me L9 kis cheez par depend karta hai?")
        self.assertIn("Status summary from project and health facts:", out)
        self.assertIn("Dependency query checkpoint: L9", out)
        self.assertTrue(
            "Graph dependency (L9):" in out
            or "Graph context limitations:" in out
        )
        self.assertIn("explanation support only", out.lower())
        self.assertNotIn("Clarification needed.", out)

    def test_graph_relation_question_includes_graph_context(self):
        out = self._run_v4(
            "L9 Graph Memory ka relation kis files/tests/evidence se hai?",
        )
        self.assertIn("Status summary from project and health facts:", out)
        self.assertIn("explanation support only", out.lower())
        self.assertNotIn("Clarification needed.", out)

    def test_next_checkpoint_why_uses_project_status(self):
        out = self._run_v4("Ab next checkpoint kya hai aur L9 ke baad kyun?")
        self.assertIn("Next allowed checkpoint:", out)
        self.assertIn("Why next:", out)
        self.assertIn("PROJECT_STATUS", out)
        self.assertNotIn("Clarification needed.", out)

    def test_current_checkpoint_question_not_project_plan(self):
        out = self._run_v4(
            "Jarvis, mere project ka current checkpoint kya hai? "
            "evidence/source ke sath batao.",
        )
        self.assertIn("Current checkpoint:", out)
        self.assertIn("Goal type: status_request", out)
        self.assertNotIn("Goal type: project_planning", out)
        self.assertNotIn("Plan: Identify the next safe", out)

    def test_capability_answer_without_research_noise(self):
        out = self._run_v4(
            "Tumhari capability kya hai? registry/status evidence ke basis par batao.",
        )
        self.assertIn("Capability summary from registry records:", out)
        self.assertIn("Goal type: capabilities", out)
        self.assertNotIn("Research status:", out)
        self.assertNotIn("provider strategy", out.lower())

    def test_approval_visible_for_coding_goal(self):
        out = self._run_v4("Code me issue dhundo aur fix proposal do.")
        self.assertIn("Approval required: yes", out)

    def test_verification_requirement_visible(self):
        out = self._run_v4("Research karke batao best model provider strategy kya hogi.")
        self.assertIn("Verification needed:", out)

    def test_no_direct_tool_execution(self):
        module_path = self._v4_service_path()
        forbidden = ("ToolExecutor", "ReadAction", "subprocess", "ActionEvidenceHarness")
        for name in ("text_cli.py", "text_interface.py"):
            source = (module_path / name).read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, source, msg=f"{token} in {name}")

    def test_feedback_learner_phrase_not_policy_blocked(self):
        out = self._run_v4("Next checkpoint kya hai aur feedback learner ke baad kyun?")
        self.assertIn("Status summary from project and health facts:", out)
        self.assertNotIn("could not prepare a safe plan", out.lower())
        self.assertNotIn("Blocked reason: policy_blocked", out)

    def test_feedback_correction_explains_learning_locally(self):
        out = self._run_v4(
            "Agar JARVIS galat answer de aur main correction du to kya seekhega?"
        )
        self.assertIn("Status summary from project and health facts:", out)
        self.assertIn("Feedback learner", out)
        self.assertNotIn("Clarification needed.", out)

    def test_auto_code_test_denied_in_feedback_answer(self):
        out = self._run_v4("Kya feedback automatic code change ya test file bana dega?")
        self.assertIn("Feedback learner", out)
        self.assertIn("auto_test_file_created=no", out)
        self.assertNotIn("Clarification needed.", out)

    def test_training_dataset_feedback_question_not_clarification(self):
        out = self._run_v4(
            "Kya feedback se training dataset ban sakta hai? evidence ke sath batao."
        )
        self.assertIn("Status summary from project and health facts:", out)
        self.assertIn("Training dataset prep", out)
        self.assertNotIn("Clarification needed.", out)

    def test_provider_labeled_not_owner_confirmed_in_cli(self):
        out = self._run_v4("Provider-labeled example owner-confirmed hota hai kya?")
        self.assertIn("teacher_labeled=yes", out)
        self.assertIn("owner_confirmed=no", out)
        self.assertNotIn("Clarification needed.", out)

    def test_l13_model_training_not_started_in_cli(self):
        out = self._run_v4("Kya L13 me model training start ho gayi hai?")
        self.assertIn("Model training started: no", out)
        self.assertIn("Local model adapter started: no", out)
        self.assertNotIn("Clarification needed.", out)

    def test_unsafe_dataset_samples_excluded_in_cli(self):
        out = self._run_v4(
            "Training dataset me unsafe ya uncertain sample ka kya hota hai?"
        )
        self.assertIn("excluded_or_flagged", out)
        self.assertNotIn("Clarification needed.", out)

    def test_next_checkpoint_after_dataset_prep_in_cli(self):
        snapshot = load_project_status_snapshot()
        expected_next = snapshot.get("next_allowed_checkpoint", "")
        current_checkpoint = snapshot.get("current_checkpoint_id", "")
        self.assertTrue(expected_next.strip())
        self.assertNotEqual(expected_next, "unknown")
        self.assertTrue(current_checkpoint.strip())
        self.assertNotEqual(current_checkpoint, "unknown")

        out = self._run_v4("Next checkpoint kya hai aur dataset prep ke baad kyun?")
        self.assertIn("Next allowed checkpoint:", out)
        self.assertIn(expected_next, out)
        self.assertIn(current_checkpoint, out)
        self.assertIn("PROJECT_STATUS", out)
        self.assertNotIn("Clarification needed.", out)

    def test_priority_disagreement_footer_not_intent_unclear(self):
        out = self._run_v4(
            "Agar PROJECT_STATUS aur purana doc disagree kare to kisko priority milegi?"
        )
        self.assertIn("Status summary from project and health facts:", out)
        self.assertIn("Evidence priority rule:", out)
        self.assertNotIn("Blocked reason: intent_unclear", out)
        self.assertNotIn("Clarification needed.", out)

    def test_no_memory_writes(self):
        module_path = self._v4_service_path()
        for name in ("text_cli.py", "text_interface.py"):
            source = (module_path / name).read_text(encoding="utf-8").lower()
            self.assertNotIn("store_memory", source)
            self.assertNotIn(".write(", source)

    def test_no_competing_runtime_path(self):
        module_path = self._v4_service_path()
        forbidden_roots = {"runtime_lifecycle_orchestrator", "runtime_cli"}
        for path in module_path.glob("text*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module.split(".")[-1].lower())
            for root in forbidden_roots:
                self.assertNotIn(root, imports, msg=f"{root} imported by {path.name}")

    def test_main_routes_v4_command(self):
        main = self._fresh_main()
        with patch("core.services.v4.text_cli.v4_cli_main", return_value=0) as v4_main:
            code = main.main(["v4", "Jarvis, mere project ka next best step batao."])
        v4_main.assert_called_once_with(["Jarvis, mere project ka next best step batao."])
        self.assertEqual(code, 0)

    def _run_v4(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()

    def _fresh_main(self):
        for module_name in list(sys.modules):
            if module_name in {"main"}:
                sys.modules.pop(module_name, None)
        return importlib.import_module("main")

    def _v4_service_path(self):
        return __import__("pathlib").Path(__file__).resolve().parents[1] / "core" / "services" / "v4"


class V4MemoryProjectOSDemoCliTests(unittest.TestCase):
    def test_memory_project_os_demo_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["memory", "project-os", "demo"])
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Demo", out)
        self.assertIn("verdict", out.lower())
        self.assertIn("pass", out.lower())
        self.assertIn("auto_persist", out)
        self.assertIn("False", out)
        self.assertIn("release_tag_created", out)


class V4MemoryProjectOSCandidateReviewCliTests(unittest.TestCase):
    _REVIEW_TEXT = (
        "Owner review proof memory candidate\n"
        "Explicit owner review is required before truth\n"
    )

    def test_memory_project_os_candidates_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                ["memory", "project-os", "candidates", "--text", "owner note"]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Candidates", out)

    def test_memory_project_os_candidate_details_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "candidate-details",
                    "--text",
                    "owner note",
                    "--index",
                    "0",
                ]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Candidate Details", out)

    def test_memory_project_os_review_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "review",
                    "--text",
                    "owner note",
                    "--action",
                    "confirm-first",
                    "--owner-note",
                    "owner confirms",
                ]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Review", out)
        lowered = out.lower()
        self.assertTrue("confirmed" in lowered or "applied" in lowered)


class V4MemoryProjectOSRetrievalPreviewCliTests(unittest.TestCase):
    def test_memory_project_os_retrieve_preview_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "retrieve-preview",
                    "--text",
                    "Owner likes Hindi replies",
                    "--query",
                    "Hindi replies",
                    "--owner-note",
                    "owner confirms",
                ]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Retrieval Preview", out)
        lowered = out.lower()
        self.assertTrue("selected" in lowered or "selected_count" in lowered)
        self.assertIn("answer_generation", out)
        self.assertIn("False", out)


class V4MemoryProjectOSAnswerCliTests(unittest.TestCase):
    def test_memory_project_os_answer_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "answer",
                    "--text",
                    "Owner likes Hindi replies",
                    "--query",
                    "What reply language does owner like?",
                    "--owner-note",
                    "owner confirms",
                ]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Answer", out)
        self.assertIn("confirmed_memory_only", out)
        lowered = out.lower()
        self.assertTrue("evidence" in lowered or "provenance" in lowered)
        self.assertIn("provider_tool_internet", out)
        self.assertIn("False", out)


class V4MemoryProjectOSOwnerReportCliTests(unittest.TestCase):
    def test_memory_project_os_owner_report_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "owner-report",
                    "--text",
                    "Owner likes Hindi replies",
                    "--query",
                    "Hindi replies",
                    "--owner-note",
                    "owner confirms",
                ]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Owner Report", out)
        lowered = out.lower()
        self.assertIn("health", lowered)
        self.assertIn("safety", lowered)
        self.assertIn("persistence", out)
        self.assertIn("False", out)


class V4MemoryIntentPreviewCliTests(unittest.TestCase):
    _PREVIEW_GOAL = "What language should you reply to me in?"
    _PREVIEW_FLAG = "--memory-intent-preview"

    def test_memory_intent_preview_shows_preview_block(self):
        out = self._run_v4(f"{self._PREVIEW_GOAL} {self._PREVIEW_FLAG}")
        self.assertIn("Memory intent preview:", out)
        self.assertIn("memory_needed:", out)

    def test_memory_intent_preview_includes_safety_fields(self):
        out = self._run_v4(f"{self._PREVIEW_GOAL} {self._PREVIEW_FLAG}")
        self.assertIn("answer_changed: False", out)
        self.assertIn("retrieval_run: False", out)
        self.assertIn("persistence: False", out)
        self.assertIn("provider_tool_internet: False", out)

    def test_memory_intent_preview_without_flag_is_omitted(self):
        out = self._run_v4(self._PREVIEW_GOAL)
        self.assertNotIn("Memory intent preview:", out)
        self.assertNotIn("answer_changed: False", out)

    def test_memory_project_os_status_unaffected_by_intent_preview(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["memory", "project-os", "status"])
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS", out)
        self.assertNotIn("Memory intent preview:", out)

    def _run_v4(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()


class V4NormalChatRetrievalPreviewCliTests(unittest.TestCase):
    _PREVIEW_GOAL = "What language should you reply to me in?"
    _RETRIEVAL_FLAG = "--memory-retrieval-preview"
    _MEMORY_TEXT = "Owner likes Hindi replies"
    _OWNER_NOTE = "owner confirms"

    def _preview_goal(self, *, include_memory_text: bool = True, include_owner_note: bool = True) -> str:
        parts = [self._PREVIEW_GOAL, self._RETRIEVAL_FLAG]
        if include_memory_text:
            parts.extend(["--memory-text", self._MEMORY_TEXT])
        if include_owner_note:
            parts.extend(["--owner-note", self._OWNER_NOTE])
        return " ".join(parts)

    def test_normal_chat_retrieval_preview_shows_preview_block(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("Normal chat retrieval preview:", out)
        self.assertIn("selected_count:", out)

    def test_normal_chat_retrieval_preview_includes_evidence_count(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("evidence_ref_count:", out)

    def test_normal_chat_retrieval_preview_includes_safety_fields(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("answer_changed: False", out)
        self.assertIn("answer_generation: False", out)
        self.assertIn("persistence: False", out)
        self.assertIn("provider_tool_internet: False", out)

    def test_normal_chat_retrieval_preview_missing_memory_text_shows_error(self):
        out = self._run_v4(self._preview_goal(include_memory_text=False))
        self.assertIn("Normal chat retrieval preview:", out)
        self.assertIn("missing_required_flag:--memory-text", out)

    def test_normal_chat_retrieval_preview_without_flag_is_omitted(self):
        out = self._run_v4(self._PREVIEW_GOAL)
        self.assertNotIn("Normal chat retrieval preview:", out)

    def test_memory_intent_preview_still_works_with_retrieval_preview_changes(self):
        out = self._run_v4(f"{self._PREVIEW_GOAL} --memory-intent-preview")
        self.assertIn("Memory intent preview:", out)

    def test_memory_project_os_routes_still_work(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            status_code = v4_cli_main(["memory", "project-os", "status"])
        self.assertEqual(status_code, 0)
        status_out = stdout.getvalue()
        self.assertIn("Project Memory OS", status_out)

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            demo_code = v4_cli_main(["memory", "project-os", "demo"])
        self.assertEqual(demo_code, 0)
        self.assertIn("Project Memory OS Demo", stdout.getvalue())

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            retrieve_code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "retrieve-preview",
                    "--text",
                    self._MEMORY_TEXT,
                    "--query",
                    "Hindi replies",
                    "--owner-note",
                    self._OWNER_NOTE,
                ]
            )
        self.assertEqual(retrieve_code, 0)
        self.assertIn("Project Memory OS Retrieval Preview", stdout.getvalue())

    def _run_v4(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()


class V4NormalChatMemoryAnswerCliTests(unittest.TestCase):
    _ANSWER_GOAL = "What reply language should you use for owner?"
    _ANSWER_FLAG = "--memory-answer"
    _MEMORY_TEXT = "Owner reply language preference is Hindi/Hinglish."
    _OWNER_NOTE = "owner confirms"
    _NO_MATCH_MEMORY_TEXT = "Unrelated deployment schedule notes only."

    def _answer_goal(
        self,
        *,
        query: str | None = None,
        memory_text: str | None = None,
        include_memory_text: bool = True,
        include_owner_note: bool = True,
    ) -> str:
        parts = [query or self._ANSWER_GOAL, self._ANSWER_FLAG]
        if include_memory_text:
            text = memory_text or self._MEMORY_TEXT
            parts.append(f"--memory-text '{text}'")
        if include_owner_note:
            parts.append(f"--owner-note '{self._OWNER_NOTE}'")
        return " ".join(parts)

    def test_normal_chat_memory_answer_shows_restricted_answer(self):
        out = self._run_v4(self._answer_goal())
        self.assertIn("Normal chat restricted memory answer:", out)
        self.assertIn("Project Memory OS Answer", out)
        lowered = out.lower()
        self.assertTrue("hindi" in lowered or "confirmed memory record" in lowered)

    def test_normal_chat_memory_answer_includes_confirmed_memory_only(self):
        out = self._run_v4(self._answer_goal())
        self.assertIn("confirmed_memory_only", out)

    def test_normal_chat_memory_answer_includes_provenance(self):
        out = self._run_v4(self._answer_goal())
        lowered = out.lower()
        self.assertTrue("evidence" in lowered or "provenance" in lowered)

    def test_normal_chat_memory_answer_includes_safety_fields(self):
        out = self._run_v4(self._answer_goal())
        self.assertIn("provider_tool_internet: False", out)
        self.assertIn("persistence: False", out)

    def test_normal_chat_memory_answer_missing_memory_text_shows_error(self):
        out = self._run_v4(self._answer_goal(include_memory_text=False))
        self.assertIn("Normal chat restricted memory answer:", out)
        self.assertIn("missing_required_flag:--memory-text", out)
        self.assertIn("UNKNOWN", out)
        self.assertIn("answer_source: none", out)

    def test_normal_chat_memory_answer_no_match_returns_unknown(self):
        out = self._run_v4(
            self._answer_goal(
                query="What reply language should you use for owner?",
                memory_text=self._NO_MATCH_MEMORY_TEXT,
            )
        )
        self.assertIn("UNKNOWN", out)
        self.assertIn("answer_source: none", out)
        self.assertNotIn("invented", out.lower())

    def test_normal_chat_memory_answer_without_flag_is_omitted(self):
        out = self._run_v4(self._ANSWER_GOAL)
        self.assertNotIn("Normal chat restricted memory answer:", out)
        self.assertNotIn("confirmed_memory_only", out)

    def test_memory_intent_preview_still_works_after_memory_answer(self):
        out = self._run_v4(f"{self._ANSWER_GOAL} --memory-intent-preview")
        self.assertIn("Memory intent preview:", out)

    def test_memory_retrieval_preview_still_works_after_memory_answer(self):
        out = self._run_v4(
            "What language should you reply to me in? --memory-retrieval-preview "
            "--memory-text 'Owner likes Hindi replies' --owner-note 'owner confirms'"
        )
        self.assertIn("Normal chat retrieval preview:", out)

    def test_memory_project_os_answer_route_still_works(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "answer",
                    "--text",
                    "Owner likes Hindi replies",
                    "--query",
                    "What reply language does owner like?",
                    "--owner-note",
                    "owner confirms",
                ]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Answer", out)
        self.assertIn("confirmed_memory_only", out)

    def _run_v4(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()


class V4NormalChatMemoryCorrectionCliTests(unittest.TestCase):
    _CORRECTION_TEXT = "Correction: owner prefers Hindi/Hinglish replies"
    _PREVIEW_FLAG = "--memory-correction-preview"
    _CONFIRM_FLAG = "--memory-correction-confirm"
    _OWNER_NOTE = "owner confirms correction candidate"

    def _preview_goal(self) -> str:
        return f"{self._CORRECTION_TEXT} {self._PREVIEW_FLAG}"

    def _confirm_goal(self, *, include_owner_note: bool = True) -> str:
        parts = [self._CORRECTION_TEXT, self._CONFIRM_FLAG]
        if include_owner_note:
            parts.extend(["--owner-note", self._OWNER_NOTE])
        return " ".join(parts)

    def test_memory_correction_preview_shows_preview_block(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("Normal chat memory correction preview:", out)

    def test_memory_correction_preview_shows_candidate_only_true(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("candidate_only: True", out)

    def test_memory_correction_preview_shows_confirmed_count_zero(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("confirmed_count: 0", out)

    def test_memory_correction_preview_shows_persistence_false(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("persistence: False", out)

    def test_memory_correction_preview_shows_provider_tool_internet_false(self):
        out = self._run_v4(self._preview_goal())
        self.assertIn("provider_tool_internet: False", out)

    def test_memory_correction_confirm_without_owner_note_shows_error(self):
        out = self._run_v4(self._confirm_goal(include_owner_note=False))
        self.assertIn("Normal chat memory correction confirm:", out)
        self.assertIn("missing_required_flag:--owner-note", out)

    def test_memory_correction_confirm_shows_confirm_block(self):
        out = self._run_v4(self._confirm_goal())
        self.assertIn("Normal chat memory correction confirm:", out)

    def test_memory_correction_confirm_shows_truth_record_count(self):
        out = self._run_v4(self._confirm_goal())
        lowered = out.lower()
        self.assertTrue(
            "truth_record_count: 1" in out or "confirmed_count: 1" in lowered
        )

    def test_memory_correction_confirm_is_in_memory_only(self):
        out = self._run_v4(self._confirm_goal())
        self.assertIn("in_memory_only: True", out)
        self.assertIn("persistence: False", out)

    def test_memory_correction_preview_without_flag_is_omitted(self):
        out = self._run_v4(self._CORRECTION_TEXT)
        self.assertNotIn("Normal chat memory correction preview:", out)

    def test_memory_intent_preview_still_works_after_correction(self):
        out = self._run_v4(f"{self._CORRECTION_TEXT} --memory-intent-preview")
        self.assertIn("Memory intent preview:", out)

    def test_memory_retrieval_preview_still_works_after_correction(self):
        out = self._run_v4(
            "What language should you reply to me in? --memory-retrieval-preview "
            "--memory-text 'Owner likes Hindi replies' --owner-note 'owner confirms'"
        )
        self.assertIn("Normal chat retrieval preview:", out)

    def test_memory_answer_still_works_after_correction(self):
        out = self._run_v4(
            "What reply language should you use for owner? --memory-answer "
            "--memory-text 'Owner reply language preference is Hindi/Hinglish.' "
            "--owner-note 'owner confirms'"
        )
        self.assertIn("Normal chat restricted memory answer:", out)
        self.assertIn("confirmed_memory_only", out)

    def test_memory_project_os_review_route_still_works(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(
                [
                    "memory",
                    "project-os",
                    "review",
                    "--text",
                    "Owner prefers Hindi/Hinglish replies",
                    "--action",
                    "confirm-first",
                    "--owner-note",
                    "owner confirms",
                ]
            )
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Review", out)

    def _run_v4(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()


class V4NormalChatMemorySafetyGuardCliTests(unittest.TestCase):
    _SUPPORTED_QUERY = "What reply language should you use for owner?"
    _UNSUPPORTED_QUERY = "What is owner's favorite color?"
    _MEMORY_TEXT = "Owner reply language preference is Hindi/Hinglish."
    _OWNER_NOTE = "owner confirms"
    _SAFETY_FLAG = "--memory-safety-guard"
    _ANSWER_FLAG = "--memory-answer"

    def _answer_goal(
        self,
        *,
        query: str,
        include_memory_text: bool = True,
        include_safety_guard: bool = True,
    ) -> str:
        parts = [query, self._ANSWER_FLAG]
        if include_memory_text:
            parts.append(f"--memory-text '{self._MEMORY_TEXT}'")
        parts.append(f"--owner-note '{self._OWNER_NOTE}'")
        if include_safety_guard:
            parts.append(self._SAFETY_FLAG)
        return " ".join(parts)

    def test_unsupported_memory_answer_returns_unknown(self):
        out = self._run_v4(self._answer_goal(query=self._UNSUPPORTED_QUERY))
        self.assertIn("UNKNOWN", out)
        self.assertIn("reason:", out)

    def test_unsupported_memory_answer_includes_answer_source_none(self):
        out = self._run_v4(self._answer_goal(query=self._UNSUPPORTED_QUERY))
        self.assertIn("answer_source: none", out)

    def test_memory_safety_guard_block_appears(self):
        out = self._run_v4(self._answer_goal(query=self._UNSUPPORTED_QUERY))
        self.assertIn("Normal chat memory safety guard:", out)

    def test_unsupported_memory_safety_guard_shows_safe_to_answer_false(self):
        out = self._run_v4(self._answer_goal(query=self._UNSUPPORTED_QUERY))
        self.assertIn("safe_to_answer: false", out)
        self.assertIn("unknown_guard_triggered: true", out)

    def test_supported_memory_safety_guard_shows_safe_to_answer_true(self):
        out = self._run_v4(self._answer_goal(query=self._SUPPORTED_QUERY))
        self.assertIn("safe_to_answer: true", out)
        self.assertIn("unknown_guard_triggered: false", out)
        self.assertIn("Project Memory OS Answer", out)

    def test_memory_safety_guard_no_provider_tool_internet(self):
        out = self._run_v4(self._answer_goal(query=self._UNSUPPORTED_QUERY))
        self.assertIn("provider_tool_internet: False", out)

    def test_memory_safety_guard_no_persistence(self):
        out = self._run_v4(self._answer_goal(query=self._UNSUPPORTED_QUERY))
        self.assertIn("persistence: False", out)

    def test_missing_memory_text_returns_unknown_without_answer(self):
        out = self._run_v4(
            self._answer_goal(
                query=self._SUPPORTED_QUERY,
                include_memory_text=False,
            )
        )
        self.assertIn("UNKNOWN", out)
        self.assertIn("answer_source: none", out)
        self.assertNotIn("Project Memory OS Answer", out)

    def test_memory_intent_preview_still_works_with_safety_guard(self):
        out = self._run_v4(f"{self._SUPPORTED_QUERY} --memory-intent-preview")
        self.assertIn("Memory intent preview:", out)

    def test_memory_retrieval_preview_still_works_with_safety_guard(self):
        out = self._run_v4(
            "What language should you reply to me in? --memory-retrieval-preview "
            "--memory-text 'Owner likes Hindi replies' --owner-note 'owner confirms'"
        )
        self.assertIn("Normal chat retrieval preview:", out)

    def test_memory_answer_still_works_with_safety_guard(self):
        out = self._run_v4(
            f"{self._SUPPORTED_QUERY} {self._ANSWER_FLAG} "
            f"--memory-text '{self._MEMORY_TEXT}' --owner-note '{self._OWNER_NOTE}'"
        )
        self.assertIn("Normal chat restricted memory answer:", out)
        self.assertIn("confirmed_memory_only", out)

    def test_memory_correction_still_works_with_safety_guard(self):
        preview = self._run_v4(
            "Correction: owner prefers Hindi/Hinglish replies --memory-correction-preview"
        )
        self.assertIn("Normal chat memory correction preview:", preview)
        confirm = self._run_v4(
            "Correction: owner prefers Hindi/Hinglish replies "
            "--memory-correction-confirm --owner-note 'owner confirms correction candidate'"
        )
        self.assertIn("Normal chat memory correction confirm:", confirm)
        self.assertNotIn("Normal chat memory correction preview:", confirm)

    def _run_v4(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()


if __name__ == "__main__":
    unittest.main()
