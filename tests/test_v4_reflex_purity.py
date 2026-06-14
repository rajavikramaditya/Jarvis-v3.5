# JARVIS v4 - REFLEX PURITY TESTS (Stage 2A S2-M5)

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from core.contracts.v4.memory_organization import (
    InterpretationAuthority,
    MemorySourceType,
    classify_blank_brain_source,
    is_authoritative_source,
)
from core.services.v4.baseline_intent_resolver import (
    baseline_reflex_authority,
    baseline_reflex_source_type,
    detect_reflex_only_signal,
    resolve_baseline_intent,
)
from core.services.v4.goal_intake import GoalIntakeService
from core.services.v4.response_composer import compose_owner_response
from core.services.v4.semantic_intake import (
    UNLEARNED_REFLEX_INTERPRETED_GOAL,
    apply_baseline_semantic_intake,
    blank_brain_context_entry,
    parse_blank_brain_context,
)
from core.services.v4.goal_intake_analyzer import analyze_goal_intake
from tests.v4_eval_helpers import run_v4_cli

REPO_ROOT = Path(__file__).resolve().parents[1]
ALLOWED_SOURCE_PATHS = (
    REPO_ROOT / "core" / "services" / "v4" / "baseline_intent_resolver.py",
    REPO_ROOT / "core" / "services" / "v4" / "semantic_intake.py",
    REPO_ROOT / "core" / "services" / "v4" / "goal_intake_analyzer.py",
    REPO_ROOT / "core" / "services" / "v4" / "response_composer.py",
)


def _source_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class ReflexPurityContractTests(unittest.TestCase):
    def test_baseline_reflex_source_maps_to_reflex_only_via_memory_os(self):
        self.assertEqual(baseline_reflex_source_type(), MemorySourceType.baseline_reflex)
        self.assertEqual(baseline_reflex_authority(), InterpretationAuthority.reflex_only)
        self.assertEqual(
            classify_blank_brain_source(MemorySourceType.baseline_reflex),
            InterpretationAuthority.reflex_only,
        )

    def test_blank_brain_context_entry_uses_memory_os_authority(self):
        entry = blank_brain_context_entry("social_reflex")
        payload = parse_blank_brain_context([entry])
        self.assertIsNotNone(payload)
        assert payload is not None
        self.assertEqual(payload["source_type"], MemorySourceType.baseline_reflex.value)
        self.assertEqual(payload["authority"], InterpretationAuthority.reflex_only.value)
        self.assertFalse(payload["learned"])


class ReflexPurityIntakeTests(unittest.TestCase):
    def test_greeting_like_input_does_not_claim_learned_meaning(self):
        result = GoalIntakeService().intake("hello jarvis")
        self.assertEqual(result.intake.interpreted_goal, UNLEARNED_REFLEX_INTERPRETED_GOAL)
        self.assertFalse(parse_blank_brain_context(result.intake.known_context)["learned"])
        self.assertIsNone(resolve_baseline_intent("hello jarvis"))

    def test_greeting_like_input_does_not_use_greeting_baseline_metadata(self):
        result = GoalIntakeService().intake("good morning")
        self.assertEqual(result.intake.domain, "unlearned_reflex")
        self.assertNotIn("greeting_response", result.intake.expected_output)

    def test_casual_knowledge_input_does_not_claim_learned_factual_meaning(self):
        result = GoalIntakeService().intake("what is python")
        self.assertEqual(result.intake.interpreted_goal, UNLEARNED_REFLEX_INTERPRETED_GOAL)
        self.assertEqual(result.intake.goal_type, "casual_answer")

    def test_hindi_kya_hai_knowledge_input_does_not_claim_learned_factual_meaning(self):
        result = GoalIntakeService().intake("python kya hai")
        self.assertEqual(result.intake.interpreted_goal, UNLEARNED_REFLEX_INTERPRETED_GOAL)
        self.assertEqual(result.intake.goal_type, "casual_answer")

    def test_unknown_local_greeting_token_remains_unlearned(self):
        result = GoalIntakeService().intake("ram ram")
        self.assertEqual(result.intake.interpreted_goal, UNLEARNED_REFLEX_INTERPRETED_GOAL)
        self.assertIsNone(detect_reflex_only_signal("ram ram"))

    def test_remember_style_input_does_not_create_active_memory_truth(self):
        _, out = run_v4_cli("remember you are a artificial inteligent model")
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertNotIn("Clarification needed.", out)
        self.assertNotIn("MemoryRecord", out)
        self.assertIn("Memory teaching is not wired", out)

    def test_owner_name_style_input_does_not_create_active_memory_truth(self):
        _, out = run_v4_cli("mera nam vikram hai")
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertNotIn("Clarification needed.", out)
        self.assertNotIn("MemoryRecord", out)

    def test_semantic_intake_applies_memory_os_reflex_model(self):
        base = analyze_goal_intake("neutral social opener token")
        intake = apply_baseline_semantic_intake("hello jarvis", base)
        metadata = parse_blank_brain_context(intake.known_context)
        self.assertEqual(metadata["authority"], InterpretationAuthority.reflex_only.value)
        self.assertEqual(metadata["source_type"], MemorySourceType.baseline_reflex.value)


class ReflexPurityVerifiedRouteTests(unittest.TestCase):
    def test_capability_query_still_answers_from_capability_registry(self):
        _, out = run_v4_cli("tum kya kar sakte ho")
        self.assertIn("Goal type: capabilities", out)
        self.assertIn("capability registry facts", out)
        self.assertNotIn("Unlearned reflex-only input.", out)

    def test_status_query_still_answers_from_project_status(self):
        _, out = run_v4_cli("what is your status")
        self.assertIn("Goal type: status_request", out)
        self.assertIn("Status summary from project and health facts", out)
        self.assertNotIn("Unlearned reflex-only input.", out)

    def test_identity_query_still_answers_from_identity_state(self):
        _, out = run_v4_cli("what is your name")
        self.assertIn("Goal type: identity", out)
        self.assertIn("identity state facts", out)
        self.assertNotIn("Unlearned reflex-only input.", out)

    def test_hindi_identity_query_uses_identity_state_not_casual_answer(self):
        result = GoalIntakeService().intake("tumhara nam kya hai")
        self.assertEqual(result.intake.goal_type, "identity")
        self.assertNotEqual(result.intake.interpreted_goal, UNLEARNED_REFLEX_INTERPRETED_GOAL)


class ReflexPurityComposerTests(unittest.TestCase):
    def test_demoted_output_contains_learned_false_marker(self):
        _, out = run_v4_cli("what is python")
        self.assertIn("Learned: false", out)
        self.assertIn("baseline_reflex", out)

    def test_demoted_output_contains_no_execution_claim(self):
        _, out = run_v4_cli("hello jarvis")
        self.assertIn("Runtime called: no", out)
        self.assertIn("no execution claimed", out)

    def test_demoted_output_has_no_hardcoded_greeting_answer(self):
        _, out = run_v4_cli("good morning")
        self.assertNotIn("Good morning", out)
        self.assertNotIn("Hello", out)
        self.assertIn("Unlearned reflex-only input.", out)

    def test_provider_and_local_model_remain_non_authority_in_demoted_path(self):
        result = GoalIntakeService().intake("what is python")
        composed = compose_owner_response(
            _bridge_result_from_intake(result),
            load_config_from_env=False,
        )
        self.assertNotIn("Answer source: reasoning provider", composed.body)
        self.assertIn("reflex_only", composed.body)


def _bridge_result_from_intake(service_result):
    from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload, V4RuntimeBridgeResult

    intake = service_result.intake
    return V4RuntimeBridgeResult(
        status="ready",
        raw_user_goal=intake.raw_input,
        goal_intake_summary={
            "raw_input": intake.raw_input,
            "interpreted_goal": intake.interpreted_goal,
            "goal_type": intake.goal_type,
            "known_context": list(intake.known_context),
        },
        intent_decision_summary={},
        memory_decision_summary={},
        plan_summary={"goal_summary": intake.goal_type, "task_count": 1, "evidence_required": []},
        v35_payload=V4RuntimeBridgePayload(
            goal_input={"goal": intake.raw_input},
            goal_request={"goal": intake.raw_input},
            planning_context={"goal_type": intake.goal_type},
            runtime_eligible=False,
            authoritative_entry="run_goal_outcome",
        ),
        approval_required=False,
        verification_required=False,
        runtime_called=False,
        evidence_debug_summary={
            "provider_status": "unconfigured",
            "used_fallback": True,
        },
    )


class ReflexPurityAntiHardcodeTests(unittest.TestCase):
    def test_no_phrase_table_added_for_greetings_in_allowed_sources(self):
        resolver_source = _source_text(ALLOWED_SOURCE_PATHS[0])
        self.assertNotIn("BASELINE_GREETING_ANSWERS", resolver_source)
        self.assertNotIn("greeting_response", resolver_source)

    def test_no_phrase_table_added_for_identity_or_name_in_allowed_sources(self):
        combined = "\n".join(_source_text(path) for path in ALLOWED_SOURCE_PATHS)
        self.assertNotIn("NAME_ANSWER_TABLE", combined)
        self.assertNotIn("IDENTITY_ANSWER_TABLE", combined)

    def test_no_phrase_table_added_for_casual_knowledge_in_allowed_sources(self):
        composer_source = _source_text(ALLOWED_SOURCE_PATHS[3])
        self.assertNotIn("simple knowledge question", composer_source)

    def test_no_regex_semantic_understanding_added(self):
        for path in ALLOWED_SOURCE_PATHS:
            tree = ast.parse(_source_text(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    if isinstance(func, ast.Attribute) and func.attr == "compile":
                        self.fail(f"regex compile found in {path.name}")
                    if isinstance(func, ast.Name) and func.id == "compile":
                        self.fail(f"regex compile found in {path.name}")

    def test_memory_os_chain_contracts_still_importable_after_s2_m5(self):
        import importlib

        from core.services.v4.memory_observation_store import MemoryObservationStore
        from core.services.v4.memory_confirmation_service import MemoryConfirmationService
        from core.services.v4.memory_pattern_builder import MemoryPatternBuilder

        memory_org = importlib.import_module("core.contracts.v4.memory_organization")
        InterpretationSource = memory_org.InterpretationSource
        ConfidenceLabel = memory_org.ConfidenceLabel
        MemoryProvenance = memory_org.MemoryProvenance
        MemorySourceType = memory_org.MemorySourceType
        classify_blank_brain_source = memory_org.classify_blank_brain_source
        is_authoritative_source = memory_org.is_authoritative_source

        self.assertIsNotNone(MemoryObservationStore)
        self.assertIsNotNone(MemoryConfirmationService)
        self.assertIsNotNone(MemoryPatternBuilder)
        baseline_reflex = MemorySourceType.baseline_reflex
        source = InterpretationSource(
            schema_version="1.0",
            source_type=baseline_reflex,
            authority=classify_blank_brain_source(baseline_reflex),
            confidence=ConfidenceLabel.weak,
            learned=False,
            verified=False,
            limitations=("reflex_only",),
            provenance=MemoryProvenance(
                schema_version="1.0",
                source_type=baseline_reflex,
                source_event_id=None,
                created_at="2026-06-13T00:00:00+00:00",
                created_by="reflex_purity_test",
                evidence_refs=(),
            ),
        )
        self.assertFalse(is_authoritative_source(source))


if __name__ == "__main__":
    unittest.main()
