import unittest

from core.contracts.v4 import (
    ClarificationDecision,
    FinalResponsePlan,
    GoalIntakeResult,
    IntentInterpretation,
    MemoryUseDecision,
    PlanDraft,
    PlanTaskItem,
    ProviderFailureResult,
    ReasoningRequest,
    ReasoningResponse,
    ToolUseDecision,
    VerificationStrategy,
)


class V4ReasoningContractsTests(unittest.TestCase):
    def test_valid_goal_intake_construction(self):
        intake = self._goal_intake()
        self.assertEqual(intake.goal_type, "project_planning")
        self.assertFalse(intake.clarification_required)

    def test_goal_intake_rejects_invalid_goal_type(self):
        with self.assertRaises(ValueError) as error:
            self._goal_intake(goal_type="chatbot_mode")
        self.assertEqual(str(error.exception), "invalid_goal_type")

    def test_goal_intake_serialization_round_trip(self):
        intake = self._goal_intake(intake_id="intake-1")
        restored = GoalIntakeResult.from_dict(intake.to_dict())
        self.assertEqual(restored.intake_id, "intake-1")
        self.assertEqual(restored.interpreted_goal, intake.interpreted_goal)
        self.assertEqual(restored.constraints, ["local-only"])

    def test_intent_interpretation_requires_confidence_bounds(self):
        with self.assertRaises(ValueError) as error:
            IntentInterpretation(
                intake_id="intake-1",
                interpreted_goal="Plan repo work",
                goal_type="project_planning",
                domain="software",
                expected_output="plan",
                workflow_type="planning",
                confidence=1.5,
            )
        self.assertEqual(str(error.exception), "invalid_confidence")

    def test_clarification_decision_requires_question_when_required(self):
        with self.assertRaises(ValueError) as error:
            ClarificationDecision(status="required")
        self.assertEqual(str(error.exception), "missing_question")

        decision = ClarificationDecision(
            status="required",
            question="Which repository?",
            why_needed="Target repo is unknown",
            suggested_options=["jarvis v3.5"],
        )
        self.assertEqual(decision.status, "required")

    def test_reasoning_request_and_response_round_trip(self):
        request = ReasoningRequest(
            request_type="plan_draft",
            output_contract="PlanDraft",
            input_context={"goal": "inspect repo"},
            request_id="req-1",
        )
        response = ReasoningResponse(
            request_id=request.request_id,
            provider_status="success",
            output_contract="PlanDraft",
            structured_payload={"goal_summary": "Inspect repo safely"},
        )
        restored_request = ReasoningRequest.from_dict(request.to_dict())
        restored_response = ReasoningResponse.from_dict(response.to_dict())
        self.assertEqual(restored_request.request_id, "req-1")
        self.assertTrue(restored_response.parse_valid)
        self.assertEqual(
            restored_response.structured_payload["goal_summary"],
            "Inspect repo safely",
        )

    def test_reasoning_response_invalid_parse_requires_error_message(self):
        with self.assertRaises(ValueError) as error:
            ReasoningResponse(
                request_id="req-1",
                provider_status="failure",
                output_contract="PlanDraft",
                structured_payload={},
                parse_valid=False,
            )
        self.assertEqual(str(error.exception), "missing_error_message")

    def test_plan_draft_risk_and_approval_fields(self):
        plan = PlanDraft(
            goal_summary="Read sample file",
            success_criteria=["artifact verified"],
            verification_approach="run read_file and inspect artifact",
            tasks=[
                PlanTaskItem(
                    task_id="task-1",
                    title="Read file",
                    description="Use read_file tool",
                )
            ],
            risk_level="read",
            approval_required=False,
        )
        self.assertEqual(plan.risk_level, "read")

        with self.assertRaises(ValueError) as error:
            PlanDraft(
                goal_summary="Modify repo",
                success_criteria=["change applied"],
                verification_approach="run tests",
                risk_level="high",
                approval_required=False,
            )
        self.assertEqual(str(error.exception), "high_risk_requires_approval")

    def test_plan_draft_serialization_round_trip(self):
        plan = PlanDraft(
            goal_summary="Research model routing",
            success_criteria=["sources cited", "uncertainty stated"],
            verification_approach="review research artifact",
            tasks=[
                PlanTaskItem(
                    task_id="task-1",
                    title="Gather sources",
                    description="Collect evidence",
                    depends_on=[],
                )
            ],
            tool_needs=["search"],
            memory_needs=["semantic"],
            plan_id="plan-1",
        )
        restored = PlanDraft.from_dict(plan.to_dict())
        self.assertEqual(restored.plan_id, "plan-1")
        self.assertEqual(restored.tasks[0].task_id, "task-1")

    def test_memory_use_decision_shape(self):
        decision = MemoryUseDecision(
            memory_needed=True,
            recall_query="prior project decisions",
            memory_types=["episodic", "semantic"],
            relevance_summary="Prior run outcomes",
        )
        self.assertTrue(decision.memory_needed)

        with self.assertRaises(ValueError) as error:
            MemoryUseDecision(memory_needed=True)
        self.assertEqual(str(error.exception), "missing_recall_query")

    def test_tool_use_decision_approval_requirement(self):
        decision = ToolUseDecision(
            tool_selected=True,
            tool_name="read_file",
            reason="Need file contents",
            input_arguments={"path": "sample.txt"},
            risk_level="read",
            approval_requirement="not_required",
        )
        self.assertEqual(decision.approval_requirement, "not_required")

        with self.assertRaises(ValueError) as error:
            ToolUseDecision(
                tool_selected=True,
                tool_name="write_file",
                reason="Apply change",
                input_arguments={"path": "sample.txt"},
                risk_level="critical",
                approval_requirement="not_required",
            )
        self.assertEqual(str(error.exception), "high_risk_tool_requires_approval")

    def test_verification_strategy_shape(self):
        strategy = VerificationStrategy(
            verification_approach="run unit tests and inspect artifact",
            evidence_required=["test_pass", "artifact_hash"],
            checks=["unittest", "artifact_manifest"],
            human_review_needed=True,
        )
        self.assertEqual(strategy.verification_status, "pending")

        with self.assertRaises(ValueError) as error:
            VerificationStrategy(
                verification_approach="none",
                evidence_required=[],
            )
        self.assertEqual(str(error.exception), "missing_evidence_required")

    def test_final_response_plan_construction(self):
        plan = FinalResponsePlan(
            user_message="Completed read_file with verified artifact.",
            evidence_summary="artifact hash stable",
            next_action="inspect-run",
            limitations=["read-only path only"],
            include_verification_summary=True,
        )
        restored = FinalResponsePlan.from_dict(plan.to_dict())
        self.assertEqual(restored.user_message, plan.user_message)
        self.assertTrue(restored.include_verification_summary)

    def test_provider_failure_result_shape(self):
        failure = ProviderFailureResult(
            provider_name="fake-provider",
            failure_code="provider_unavailable",
            failure_message="No provider configured",
            safe_user_message="v4 reasoning is unavailable right now.",
            provider_status="unavailable",
            retry_allowed=False,
            fallback_available=True,
            request_id="req-1",
        )
        restored = ProviderFailureResult.from_dict(failure.to_dict())
        self.assertEqual(restored.provider_status, "unavailable")
        self.assertTrue(restored.fallback_available)
        self.assertEqual(restored.request_id, "req-1")

    def test_from_dict_rejects_non_dict_payload(self):
        with self.assertRaises(ValueError) as error:
            GoalIntakeResult.from_dict(["not", "a", "dict"])
        self.assertEqual(str(error.exception), "payload_must_be_dict")

    def test_import_does_not_require_external_dependencies(self):
        module = __import__("core.contracts.v4.reasoning", fromlist=["reasoning"])
        source = module.__file__
        self.assertTrue(source.endswith("reasoning.py"))

    def _goal_intake(self, **overrides):
        payload = {
            "raw_input": "Jarvis, repo ka safe plan banao",
            "interpreted_goal": "Create a safe repository plan",
            "goal_type": "project_planning",
            "domain": "software",
            "expected_output": "structured plan",
            "constraints": ["local-only"],
            "known_context": ["v3.5 frozen"],
            "missing_information": [],
            "risk_hint": "read",
            "memory_need": True,
            "tool_need": False,
            "clarification_required": False,
        }
        payload.update(overrides)
        return GoalIntakeResult(**payload)


if __name__ == "__main__":
    unittest.main()
