# JARVIS v4 - ASSISTANT RESPONSE COMPOSER TESTS (Phase 9A / Checkpoint 4)

import unittest
from pathlib import Path

from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload, V4RuntimeBridgeResult
from core.services.v4.reasoning_provider import FakeReasoningProvider
import core.services.v4.response_composer as response_composer_module
from core.services.v4.response_composer import (
    RESPONSE_MODE_ANSWER,
    RESPONSE_MODE_CLARIFICATION,
    RESPONSE_MODE_PLAN,
    RESPONSE_MODE_PROVIDER_UNAVAILABLE,
    compose_owner_response,
    determine_response_mode,
)
from core.services.v4.text_cli import v4_cli_main
from core.services.v4.text_interface import render_user_response
from tests.v4_eval_helpers import run_v4_cli


def _minimal_payload(**overrides) -> V4RuntimeBridgePayload:
    base = {
        "goal_input": {"goal": "inspect", "path": "PROJECT_STATUS.md"},
        "goal_request": {"goal": "inspect", "path": "PROJECT_STATUS.md"},
        "planning_context": {"goal_type": "casual_answer"},
        "runtime_eligible": False,
        "authoritative_entry": "run_goal_outcome",
    }
    base.update(overrides)
    return V4RuntimeBridgePayload(**base)


def _ready_casual_result(**overrides) -> V4RuntimeBridgeResult:
    payload = {
        "status": "ready",
        "raw_user_goal": "python kya hai",
        "goal_intake_summary": {
            "interpreted_goal": "Unverified reflex-only input; no learned semantic meaning is available.",
            "goal_type": "casual_answer",
        },
        "intent_decision_summary": {},
        "memory_decision_summary": {},
        "plan_summary": {
            "goal_summary": "Provide a direct explanation without heavy planning overhead.",
            "task_count": 1,
            "evidence_required": ["direct_answer_check"],
        },
        "v35_payload": _minimal_payload(),
        "approval_required": False,
        "verification_required": True,
        "runtime_called": False,
        "evidence_debug_summary": {
            "provider_status": "unconfigured",
            "used_fallback": True,
        },
    }
    payload.update(overrides)
    return V4RuntimeBridgeResult(**payload)


class V4ResponseComposerTests(unittest.TestCase):
    def test_casual_answer_uses_answer_mode(self):
        result = _ready_casual_result()
        self.assertEqual(determine_response_mode(result), RESPONSE_MODE_ANSWER)

    def test_project_planning_uses_plan_mode(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="next step",
            goal_intake_summary={
                "interpreted_goal": "next step",
                "goal_type": "project_planning",
            },
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "plan", "task_count": 4, "evidence_required": []},
            v35_payload=_minimal_payload(planning_context={"goal_type": "project_planning"}),
            approval_required=False,
            verification_required=True,
            runtime_called=False,
        )
        self.assertEqual(determine_response_mode(result), RESPONSE_MODE_PLAN)

    def test_blocked_uses_clarification_mode(self):
        result = V4RuntimeBridgeResult(
            status="blocked",
            raw_user_goal="hello jarvis",
            goal_intake_summary={"interpreted_goal": "clarify", "goal_type": "uncertain"},
            intent_decision_summary={"why_needed": "unclear intent"},
            memory_decision_summary={},
            plan_summary=None,
            v35_payload=None,
            approval_required=False,
            verification_required=True,
            runtime_called=False,
            failure_reason="intent_unclear",
            required_clarification="Which path do you want?",
        )
        self.assertEqual(determine_response_mode(result), RESPONSE_MODE_CLARIFICATION)

    def test_casual_answer_without_provider_is_not_plan_only(self):
        composed = compose_owner_response(
            _ready_casual_result(),
            load_config_from_env=False,
        )
        self.assertEqual(composed.mode, RESPONSE_MODE_ANSWER)
        self.assertFalse(composed.provider_used)
        self.assertIn("Unlearned reflex-only input.", composed.body)
        self.assertIn("Learned: false", composed.body)
        self.assertNotIn("Plan: Provide a direct explanation", composed.body)
        self.assertNotIn("simple knowledge question", composed.body)
        self.assertIn("Runtime called: no", composed.body)

    def test_casual_answer_with_provider_does_not_override_unlearned_reflex(self):
        provider = FakeReasoningProvider(
            responses={
                "FinalResponsePlan": {
                    "user_message": "Python ek programming language hai.",
                },
            },
        )
        composed = compose_owner_response(
            _ready_casual_result(),
            provider=provider,
            load_config_from_env=False,
        )
        self.assertEqual(composed.mode, RESPONSE_MODE_ANSWER)
        self.assertFalse(composed.provider_used)
        self.assertIn("Unlearned reflex-only input.", composed.body)
        self.assertNotIn("Python ek programming language hai.", composed.body)
        self.assertNotIn("Answer source: reasoning provider", composed.body)
        self.assertNotIn("Plan: Provide a direct explanation", composed.body)

    def test_provider_unavailable_mode(self):
        result = V4RuntimeBridgeResult(
            status="rejected",
            raw_user_goal="test",
            goal_intake_summary={"interpreted_goal": "test", "goal_type": "uncertain"},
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
        self.assertEqual(
            determine_response_mode(result),
            RESPONSE_MODE_PROVIDER_UNAVAILABLE,
        )

    def test_render_user_response_casual_answer_via_cli(self):
        _, out = run_v4_cli("python kya hai")
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertNotIn("Plan: Provide a direct explanation", out)
        self.assertIn("Runtime called: no", out)

    def test_render_user_response_does_not_claim_provider_without_provider(self):
        text = render_user_response(_ready_casual_result())
        self.assertNotIn("Answer source: reasoning provider", text)

    def test_plan_mode_preserved_for_project_planning(self):
        _, out = run_v4_cli("Jarvis, mere project ka next best step batao.")
        self.assertIn("Goal type: project_planning", out)
        self.assertIn("Plan:", out)
        self.assertIn("plan prepared only", out)

    def test_composer_does_not_store_system_baseline_knowledge_table(self):
        self.assertFalse(hasattr(response_composer_module, "_SYSTEM_BASELINE_MESSAGES"))

    def test_composer_renders_only_supplied_identity_fields(self):
        from core.contracts.v4.identity_state import IdentityState

        state = IdentityState(
            assistant_name="Fixture Name",
            owner_defined_purpose="fixture purpose",
            current_version_or_layer="fixture layer",
            certified_kernel_dependency="fixture kernel",
            current_mode="fixture mode",
            release_status="blocked",
            owner_acceptance_status="pending",
            safety_boundary="fixture boundary",
            source_path="tests/fixture.json",
            last_updated="2026-06-11",
        )
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="who are you",
            goal_intake_summary={
                "interpreted_goal": "Handle identity inquiry pending verified identity state.",
                "goal_type": "identity",
            },
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "identity", "task_count": 1, "evidence_required": []},
            v35_payload=_minimal_payload(planning_context={"goal_type": "identity"}),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
        )
        composed = compose_owner_response(
            result,
            load_config_from_env=False,
            identity_state=state,
        )
        self.assertIn("Assistant name: Fixture Name", composed.body)
        self.assertIn("Release status: blocked", composed.body)
        self.assertNotIn("Owner-ready intelligence remains blocked", composed.body)

    def test_composer_source_has_no_hidden_status_claim_paragraphs(self):
        source = Path(response_composer_module.__file__).read_text(encoding="utf-8")
        self.assertNotIn("Owner-ready intelligence remains blocked", source)
        self.assertNotIn("v5.0.0 tag remains blocked", source)

    def test_identity_without_provider_renders_identity_state_facts(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="who are you",
            goal_intake_summary={
                "interpreted_goal": "Handle identity inquiry pending verified identity state.",
                "goal_type": "identity",
            },
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={
                "goal_summary": "identity",
                "task_count": 1,
                "evidence_required": [],
            },
            v35_payload=_minimal_payload(planning_context={"goal_type": "identity"}),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={
                "provider_status": "unconfigured",
                "used_fallback": True,
            },
        )
        composed = compose_owner_response(result, load_config_from_env=False)
        self.assertEqual(composed.mode, RESPONSE_MODE_ANSWER)
        self.assertFalse(composed.provider_used)
        self.assertIn("identity state facts", composed.body)
        self.assertIn("Assistant name: JARVIS", composed.body)
        self.assertNotIn("I am JARVIS v4", composed.body)

    def test_capabilities_without_provider_renders_registry_facts(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="what can you do",
            goal_intake_summary={
                "interpreted_goal": "Handle capabilities inquiry pending verified capability registry.",
                "goal_type": "capabilities",
            },
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={
                "goal_summary": "capabilities",
                "task_count": 1,
                "evidence_required": [],
            },
            v35_payload=_minimal_payload(planning_context={"goal_type": "capabilities"}),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={
                "provider_status": "unconfigured",
                "used_fallback": True,
            },
        )
        composed = compose_owner_response(result, load_config_from_env=False)
        self.assertEqual(composed.mode, RESPONSE_MODE_ANSWER)
        self.assertIn("capability registry facts", composed.body)
        self.assertIn("v5 system status inspection", composed.body)
        self.assertNotIn("I can help with project planning", composed.body)

    def test_greeting_without_provider_renders_unlearned_reflex_limitation(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="hello jarvis",
            goal_intake_summary={
                "interpreted_goal": "Unverified reflex-only input; no learned semantic meaning is available.",
                "goal_type": "greeting",
            },
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={
                "goal_summary": "greeting",
                "task_count": 1,
                "evidence_required": [],
            },
            v35_payload=_minimal_payload(planning_context={"goal_type": "greeting"}),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={
                "provider_status": "unconfigured",
                "used_fallback": True,
            },
        )
        composed = compose_owner_response(result, load_config_from_env=False)
        self.assertIn("Unlearned reflex-only input.", composed.body)
        self.assertIn("Learned: false", composed.body)
        self.assertNotIn("Hello. I am JARVIS", composed.body)

    def test_training_dataset_answer_uses_supplied_payload_only(self):
        from core.services.v4.response_composer import render_training_dataset_summary

        payload = {
            "schema_version": "1.0",
            "focus": "unsafe_sample_handling",
            "current_checkpoint": "L13 — fixture checkpoint",
            "current_checkpoint_status": "fixture complete",
            "next_allowed_checkpoint": "L14 — fixture next",
            "status_source": "tests/fixture/PROJECT_STATUS.md",
            "model_training_started": False,
            "local_model_adapter_started": False,
            "provider_label_rule": {"teacher_labeled": True, "owner_confirmed": False},
            "unsafe_sample_handling": "excluded_or_flagged",
            "bundle_summary": {
                "included_count": 2,
                "excluded_count": 1,
                "validation_valid": True,
                "split_counts": {"train": 1, "dev": 1, "eval": 0, "holdout": 0},
            },
            "training_plan": {
                "status": "draft",
                "owner_approval_required": True,
                "training_method_candidate": "none",
            },
            "limitations": ["fixture limitation"],
        }
        summary = render_training_dataset_summary(payload)
        self.assertIn("fixture checkpoint", summary)
        self.assertIn("Model training started: no", summary)
        self.assertIn("excluded_or_flagged", summary)
        self.assertIn("status=draft", summary)

    def test_training_dataset_status_request_answer_mode_without_provider(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="Kya L13 me model training start ho gayi hai?",
            goal_intake_summary={
                "interpreted_goal": "Handle status inquiry pending verified status state.",
                "goal_type": "status_request",
            },
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "status", "task_count": 1, "evidence_required": []},
            v35_payload=_minimal_payload(planning_context={"goal_type": "status_request"}),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
        )
        composed = compose_owner_response(result, load_config_from_env=False)
        self.assertEqual(composed.mode, RESPONSE_MODE_ANSWER)
        self.assertFalse(composed.provider_used)
        self.assertIn("Training dataset prep", composed.body)
        self.assertIn("Model training started: no", composed.body)
        self.assertNotIn("Clarification needed.", composed.body)


if __name__ == "__main__":
    unittest.main()
