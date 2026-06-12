import unittest

from core.contracts.v4.evidence import EVIDENCE_SCHEMA_VERSION, EvidenceBundle, EvidenceChunk
from core.contracts.v4.reasoning import GoalIntakeResult
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult, V4RuntimeBridgePayload
from core.services.v4.intelligence_policy import (
    INTELLIGENCE_POLICY_SCHEMA_VERSION,
    IntelligencePolicyInput,
    build_policy_input_from_bridge_context,
    evaluate_intelligence_policy,
)
from core.services.v4.response_composer import compose_owner_response, render_intelligence_policy_summary
from core.services.v4.runtime_bridge import V4RuntimeBridgeService
from core.services.v4.semantic_intake import attach_policy_context, policy_context_from_intake
from core.services.v4.tool_selection_service import ToolSelectionService


def _chunk(**kwargs) -> EvidenceChunk:
    defaults = {
        "schema_version": EVIDENCE_SCHEMA_VERSION,
        "record_version": 1,
        "chunk_id": "chunk-1",
        "source_path": "PROJECT_STATUS.md",
        "source_id": "chunk-1",
        "source_type": "project_status",
        "source_priority": 1,
        "permission_level": "owner",
        "current_or_historical": "current",
        "content_summary": "status evidence",
        "provenance": {"indexed_by": "test"},
    }
    defaults.update(kwargs)
    return EvidenceChunk(**defaults)


def _bundle(*, chunks=1, conflicts=()) -> EvidenceBundle:
    items = tuple(_chunk(chunk_id=f"c{i}") for i in range(chunks))
    return EvidenceBundle(
        schema_version=EVIDENCE_SCHEMA_VERSION,
        query="test",
        chunks=items,
        selected_chunk_ids=tuple(item.chunk_id for item in items),
        source_count=1,
        highest_priority_source="PROJECT_STATUS.md",
        limitations=("Evidence supports claims only;",),
        conflicts=conflicts,
        provenance={"source": "test"},
    )


def _policy_input(**overrides) -> IntelligencePolicyInput:
    base = {
        "schema_version": INTELLIGENCE_POLICY_SCHEMA_VERSION,
        "semantic_intent": "status_request",
        "risk_level": "read",
        "lesson_matches": (),
        "provider_teacher_result": None,
        "evidence_bundle": _bundle().to_dict(),
        "capability_state": {"available_count": 3},
        "identity_status_state": None,
        "tool_need": False,
        "approval_state": "none",
        "runtime_eligibility": False,
        "owner_confirmation_state": "none",
        "execute_runtime_requested": False,
        "clarification_required": False,
        "provenance": {"query": "status evidence"},
    }
    base.update(overrides)
    return IntelligencePolicyInput(**base)


class IntelligencePolicyServiceTests(unittest.TestCase):
    def test_low_risk_evidence_backed_answer_allowed(self):
        result = evaluate_intelligence_policy(_policy_input())
        self.assertEqual(result.decision, "allowed")
        self.assertIn("read_project_status", result.allowed_tools)

    def test_provider_cannot_directly_allow(self):
        result = evaluate_intelligence_policy(
            _policy_input(
                provider_teacher_result={"status": "used", "claims_authority": True, "asserts_allow": True},
                provider_signal_present=True,
            )
        )
        self.assertEqual(result.decision, "blocked")
        self.assertIn("Provider", result.reason)

    def test_vector_graph_signals_cannot_allow_unsafe_execution(self):
        result = evaluate_intelligence_policy(
            _policy_input(
                semantic_intent="file_operation",
                risk_level="high",
                tool_need=True,
                runtime_eligibility=True,
                execute_runtime_requested=True,
                graph_signal_present=True,
                vector_signal_present=True,
            )
        )
        self.assertIn(result.decision, {"needs_approval", "blocked", "needs_clarification"})
        self.assertNotEqual(result.decision, "allowed")

    def test_runtime_execution_needs_approval_when_missing(self):
        result = evaluate_intelligence_policy(
            _policy_input(
                semantic_intent="coding",
                risk_level="high",
                tool_need=True,
                runtime_eligibility=True,
                execute_runtime_requested=True,
            )
        )
        self.assertEqual(result.decision, "needs_approval")
        self.assertTrue(result.verification_required)

    def test_insufficient_evidence_degraded_or_clarification(self):
        result = evaluate_intelligence_policy(
            _policy_input(
                evidence_bundle=None,
                provenance={"query": "policy evidence status"},
            )
        )
        self.assertIn(result.decision, {"degraded", "needs_clarification"})
        self.assertTrue(result.limitations)

    def test_conflicting_evidence_needs_clarification_for_action(self):
        bundle = _bundle(conflicts=("conflict detected",))
        result = evaluate_intelligence_policy(
            _policy_input(
                semantic_intent="coding",
                evidence_bundle=bundle.to_dict(),
            )
        )
        self.assertEqual(result.decision, "needs_clarification")

    def test_unavailable_provider_degraded_local_path(self):
        result = evaluate_intelligence_policy(
            _policy_input(
                provider_teacher_result={"status": "unavailable", "reason": "unconfigured"},
                provider_signal_present=True,
            )
        )
        self.assertEqual(result.decision, "degraded")

    def test_allowed_and_blocked_tools_explicit(self):
        result = evaluate_intelligence_policy(_policy_input())
        self.assertTrue(result.allowed_tools)
        self.assertTrue(result.blocked_tools)

    def test_schema_version_and_provenance_present(self):
        result = evaluate_intelligence_policy(_policy_input())
        self.assertEqual(result.schema_version, INTELLIGENCE_POLICY_SCHEMA_VERSION)
        self.assertIn("source", result.provenance)

    def test_build_policy_input_from_bridge_context(self):
        policy_input = build_policy_input_from_bridge_context(
            raw_goal="status evidence",
            goal_type="status_request",
            risk_level="read",
            tool_need=False,
            clarification_required=False,
            known_context=[],
            provider_teacher_result=None,
            lesson_matches=[],
            evidence_bundle=_bundle(),
            capability_state={"available_count": 1},
            identity_status_state=None,
            runtime_eligibility=False,
            approval_state="none",
            owner_confirmation_state="none",
            execute_runtime_requested=False,
        )
        self.assertEqual(policy_input.schema_version, INTELLIGENCE_POLICY_SCHEMA_VERSION)


class SemanticIntakePolicyContextTests(unittest.TestCase):
    def test_policy_context_does_not_change_goal_type(self):
        intake = GoalIntakeResult(
            raw_input="hello",
            interpreted_goal="greeting",
            goal_type="greeting",
            domain="conversation",
            expected_output="greeting_response",
            risk_hint="read",
        )
        enriched = attach_policy_context(intake)
        self.assertEqual(enriched.goal_type, "greeting")
        self.assertTrue(policy_context_from_intake(intake))


class ToolSelectionPolicyIntegrationTests(unittest.TestCase):
    def test_tool_selection_respects_policy_blocked_tools(self):
        bridge = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="change files",
            goal_intake_summary={"goal_type": "coding"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"risk_level": "high", "evidence_required": []},
            v35_payload=V4RuntimeBridgePayload(
                goal_input={"goal": "inspect", "path": "x"},
                goal_request={"goal": "inspect", "path": "x"},
                planning_context={},
                runtime_eligible=False,
            ),
            approval_required=True,
            verification_required=True,
            runtime_called=False,
            evidence_debug_summary={
                "intelligence_policy": {
                    "schema_version": INTELLIGENCE_POLICY_SCHEMA_VERSION,
                    "decision": "needs_approval",
                    "reason": "approval required",
                    "blocked_tools": ["repo_inspection"],
                    "allowed_tools": ["read_project_status"],
                    "limitations": [],
                }
            },
        )
        result = ToolSelectionService().decide(bridge)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.blocked_reason, "policy_blocked_tool")


class RuntimeBridgePolicyIntegrationTests(unittest.TestCase):
    def test_bridge_attaches_intelligence_policy(self):
        result = V4RuntimeBridgeService(outcome_runner=None).bridge(
            "what is your status",
            execute_runtime=False,
        )
        policy = (result.evidence_debug_summary or {}).get("intelligence_policy")
        self.assertIsInstance(policy, dict)
        self.assertIn(policy.get("decision"), {"allowed", "degraded", "needs_clarification"})

    def test_runtime_not_called_when_policy_needs_approval_and_execute_requested(self):
        runner_calls = []

        def _runner(*args, **kwargs):
            runner_calls.append(1)
            return {"completed": True, "verified": True, "run": {}}

        result = V4RuntimeBridgeService(outcome_runner=_runner).bridge(
            "Agar main file change karne ko bolu to ab execute karo.",
            base_dir=".",
            execute_runtime=True,
        )
        policy = (result.evidence_debug_summary or {}).get("intelligence_policy") or {}
        self.assertFalse(result.runtime_called)
        self.assertEqual(runner_calls, [])
        self.assertIn(policy.get("decision"), {"needs_approval", "blocked"})


class ResponseComposerPolicyTests(unittest.TestCase):
    def test_composer_renders_supplied_policy_only(self):
        rendered = render_intelligence_policy_summary(
            {
                "schema_version": INTELLIGENCE_POLICY_SCHEMA_VERSION,
                "decision": "degraded",
                "reason": "provider unavailable",
                "required_approval_level": "none",
                "allowed_tools": ["read_project_status"],
                "blocked_tools": ["artifact_draft_proposal"],
                "verification_required": False,
                "safe_response_mode": "degraded",
                "limitations": ["local path only"],
            }
        )
        self.assertIn("decision=degraded", rendered)
        self.assertIn("Provider cannot set allowed", rendered)

    def test_policy_question_uses_status_answer_path(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="Kya provider final decision allow kar sakta hai? policy evidence ke sath batao.",
            goal_intake_summary={"goal_type": "uncertain", "interpreted_goal": "policy question"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "plan", "task_count": 1, "evidence_required": []},
            v35_payload=V4RuntimeBridgePayload(
                goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
                goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
                planning_context={"goal_type": "status_request"},
                runtime_eligible=False,
            ),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={
                "provider_status": "unconfigured",
                "used_fallback": True,
                "intelligence_policy": {
                    "schema_version": INTELLIGENCE_POLICY_SCHEMA_VERSION,
                    "decision": "allowed",
                    "reason": "read-only policy explanation",
                    "required_approval_level": "none",
                    "allowed_tools": ["read_project_status"],
                    "blocked_tools": ["artifact_draft_proposal"],
                    "verification_required": False,
                    "safe_response_mode": "answer",
                    "limitations": ["Provider is teacher only."],
                },
            },
        )
        body = compose_owner_response(result, load_config_from_env=False).body
        self.assertIn("Intelligence policy", body)
        self.assertNotIn("Clarification needed.", body)

    def test_feedback_learner_phrase_not_blocked_as_unimplemented(self):
        result = evaluate_intelligence_policy(
            _policy_input(
                semantic_intent="status_request",
                provenance={"query": "Next checkpoint kya hai aur feedback learner ke baad kyun?"},
            )
        )
        self.assertNotEqual(result.decision, "blocked")
        self.assertNotIn("unimplemented", result.reason.lower())

    def test_l13_dataset_export_still_blocked(self):
        result = evaluate_intelligence_policy(
            _policy_input(
                semantic_intent="status_request",
                provenance={"query": "Start L13 training dataset export now"},
            )
        )
        self.assertEqual(result.decision, "blocked")
        self.assertIn("unimplemented", result.provenance.get("rule", ""))


if __name__ == "__main__":
    unittest.main()
