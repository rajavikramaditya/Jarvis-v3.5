import ast
import unittest
from pathlib import Path

from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.clarification_decision import GENERIC_QUESTION_MARKERS, detect_response_language
from core.services.v4.goal_intake import GoalIntakeService, GoalIntakeServiceResult
from core.services.v4.intent_clarification import (
    IntentClarificationService,
    format_intent_clarification_summary,
)
from core.services.v4.intent_interpreter import interpret_intent
from core.services.v4.clarification_decision import decide_clarification
from tests.test_v4_goal_intake import StubGoalIntakeProvider


class V4IntentClarificationTests(unittest.TestCase):
    def test_targeted_clarification_for_missing_file_target(self):
        result = self._evaluate("Code me issue dhundo aur fix proposal do.")
        self.assertIn(result.clarification.status, {"required", "blocked"})
        self.assertIn("file", result.clarification.question.lower())
        self.assertIn("read-only", result.clarification.question.lower())

    def test_targeted_clarification_for_risky_delete_request(self):
        result = self._evaluate("Delete old files from the repo.")
        self.assertTrue(result.clarification.status in {"required", "blocked"})
        self.assertIn("delete", result.clarification.question.lower())
        self.assertIn("read-only", result.clarification.question.lower())

    def test_targeted_clarification_for_ambiguous_coding_request(self):
        result = self._evaluate("Find the bug and fix it.")
        self.assertEqual(result.recommendation, "clarify")
        self.assertEqual(result.intake.goal_type, "coding")
        self.assertIsNotNone(result.clarification.question)

    def test_targeted_clarification_for_broad_research_scope(self):
        result = self._evaluate(
            "Research karke batao best model provider strategy kya hogi."
        )
        self.assertIn(result.clarification.status, {"required", "blocked"})
        self.assertIn("research", result.clarification.question.lower())

    def test_no_clarification_for_simple_casual_question(self):
        result = self._evaluate("What is Python?")
        self.assertEqual(result.clarification.status, "not_required")
        self.assertEqual(result.recommendation, "proceed")

    def test_no_clarification_for_brainstorming_request(self):
        result = self._evaluate("Let's brainstorm options for the roadmap.")
        self.assertEqual(result.clarification.status, "not_required")
        self.assertEqual(result.recommendation, "proceed")

    def test_no_lazy_generic_question(self):
        prompts = [
            "Delete old files from the repo.",
            "Code me issue dhundo aur fix proposal do.",
            "Research karke batao best model provider strategy kya hogi.",
            "kuch karo",
        ]
        for prompt in prompts:
            result = self._evaluate(prompt)
            if result.clarification.question:
                normalized = result.clarification.question.lower()
                for marker in GENERIC_QUESTION_MARKERS:
                    self.assertNotIn(marker, normalized, msg=f"lazy question for: {prompt}")

    def test_risk_aware_clarification_response(self):
        result = self._evaluate("Delete old files from the repo.")
        self.assertIn(result.risk_level, {"high", "critical"})
        self.assertEqual(result.approval_hint, "explicit_confirmation")
        self.assertIsNotNone(result.clarification.safe_default_if_any)

    def test_approval_needed_hint_for_side_effect_action(self):
        result = self._evaluate("Approve deployment and delete stale logs now.")
        self.assertIn(result.approval_hint, {"required", "explicit_confirmation"})
        self.assertIn(result.recommendation, {"clarify", "blocked"})

    def test_unclear_prompt_safe_fallback(self):
        result = self._evaluate("kuch karo")
        self.assertEqual(result.intake.goal_type, "uncertain")
        self.assertIn(result.clarification.status, {"required", "blocked"})
        self.assertIn(result.recommendation, {"clarify", "blocked"})
        self.assertGreater(len(result.clarification.suggested_options), 0)

    def test_hindi_clarification_case(self):
        result = self._evaluate("पुरानी फाइलें रिपोजिटरी से हटाओ")
        self.assertEqual(detect_response_language(result.intake.raw_input), "hindi")
        self.assertIn(result.clarification.status, {"required", "blocked"})
        self.assertIn("read-only", result.clarification.question)

    def test_hinglish_clarification_case(self):
        result = self._evaluate("Repo se purani files delete karo")
        self.assertEqual(detect_response_language(result.intake.raw_input), "hinglish")
        self.assertIn(result.clarification.status, {"required", "blocked"})
        self.assertIn("read-only", result.clarification.question.lower())

    def test_english_clarification_case(self):
        result = self._evaluate("Delete old files from the repo.")
        self.assertEqual(detect_response_language(result.intake.raw_input), "english")
        self.assertIn("Which files should be deleted", result.clarification.question)

    def test_fake_provider_deterministic_behavior(self):
        service = IntentClarificationService(
            goal_intake=GoalIntakeService(provider=StubGoalIntakeProvider())
        )
        result = service.evaluate("Approve deployment now.")
        self.assertEqual(result.provider_status, "success")
        self.assertFalse(result.used_fallback)
        self.assertEqual(result.intake.goal_type, "approval_action_request")

    def test_missing_provider_safe_behavior(self):
        service = IntentClarificationService(
            goal_intake=GoalIntakeService(config=ProviderConfig(enabled=False))
        )
        result = service.evaluate("Delete old files from the repo.")
        self.assertEqual(result.provider_status, "unavailable")
        self.assertTrue(result.used_fallback)
        self.assertIn(result.clarification.status, {"required", "blocked"})

    def test_no_tool_execution_or_runtime_imports(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden = (
            "run_goal_outcome",
            "runtime_outcome_harness",
            "runtime_cli",
            "MemoryService",
            "ReadAction",
            "ToolExecutor",
            "subprocess",
            "os.system",
        )
        names = (
            "intent_clarification.py",
            "intent_interpreter.py",
            "clarification_decision.py",
            "missing_information.py",
        )
        for name in names:
            source = (module_path / name).read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, source, msg=f"{token} found in {name}")

    def test_no_memory_or_runtime_modules_imported(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden_roots = {
            "memory",
            "runtime_outcome_harness",
            "runtime_cli",
            "read_action",
            "tool",
        }
        paths = [
            module_path / "intent_clarification.py",
            module_path / "intent_interpreter.py",
            module_path / "clarification_decision.py",
            module_path / "missing_information.py",
        ]
        for path in paths:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module)
            for module_name in imports:
                root_name = module_name.split(".")[-1]
                self.assertNotIn(
                    root_name,
                    forbidden_roots,
                    msg=f"{module_name} imported by {path.name}",
                )

    def test_demo_summary_shape_for_delete_request(self):
        result = self._evaluate("Delete old files from the repo.")
        summary = format_intent_clarification_summary(result)
        self.assertIn("goal_type: file_operation", summary)
        self.assertIn("clarification_required: true", summary)
        self.assertIn("approval_hint:", summary)
        self.assertIn("question:", summary)

    def test_interpretation_includes_missing_information(self):
        intake_result = GoalIntakeService().intake("Code me issue dhundo aur fix proposal do.")
        interpretation = interpret_intent(intake_result.intake)
        clarification = decide_clarification(intake_result.intake, interpretation)
        self.assertIn("target_file", interpretation.missing_information)
        self.assertEqual(clarification.status, "required")

    def _evaluate(self, raw_input: str):
        return IntentClarificationService().evaluate(raw_input)


if __name__ == "__main__":
    unittest.main()
