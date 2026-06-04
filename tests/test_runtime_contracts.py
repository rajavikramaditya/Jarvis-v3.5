import unittest

from core.contracts.runtime import (
    ActionRecord,
    GoalRequest,
    PlanRecord,
    ReflectionRecord,
    RunRecord,
    TaskRecord,
    VerificationResult,
)


class RuntimeContractsTests(unittest.TestCase):
    def test_contract_creation_works(self):
        goal = GoalRequest(
            title="Build runtime",
            objective="Create durable runtime contracts",
            constraints=["no integration"],
            acceptance_criteria=["tests pass"],
        )
        run = RunRecord(
            title=goal.title,
            objective=goal.objective,
            status="pending",
        )
        plan = PlanRecord(
            run_id=run.run_id,
            status="draft",
            assumptions=[],
            open_questions=[],
            completion_tests=["contract tests pass"],
        )
        task = TaskRecord(
            run_id=run.run_id,
            title="Create contracts",
            description="Add dataclasses",
            status="pending",
            priority=1,
            depends_on=[],
            acceptance_criteria=["serializes"],
        )
        action = ActionRecord(
            task_id=task.task_id,
            kind="write_file",
            status="proposed",
            risk_level="local_write",
        )
        verification = VerificationResult(
            subject_kind="action",
            subject_id=action.action_id,
            overall_status="passed",
            checks=[{"name": "unit", "status": "passed"}],
        )
        reflection = ReflectionRecord(
            run_id=run.run_id,
            summary="The run state persisted successfully.",
            lessons=["Keep state explicit"],
            follow_up_actions=["Add next lifecycle object"],
            metadata={"source": "test"},
        )

        self.assertTrue(goal.goal_id)
        self.assertEqual(plan.run_id, run.run_id)
        self.assertEqual(action.task_id, task.task_id)
        self.assertEqual(verification.subject_id, action.action_id)
        self.assertEqual(reflection.run_id, run.run_id)

    def test_required_fields_enforced(self):
        with self.assertRaises(ValueError):
            GoalRequest(
                title="",
                objective="Objective",
                constraints=[],
                acceptance_criteria=[],
            )

        with self.assertRaises(TypeError):
            RunRecord(
                title="Run",
                objective="Objective",
            )

        with self.assertRaises(ValueError):
            ReflectionRecord(
                run_id="run-1",
                summary="",
                lessons=[],
                follow_up_actions=[],
                metadata={},
            )

        with self.assertRaises(ValueError):
            ReflectionRecord(
                run_id="run-1",
                summary="Summary",
                lessons="lesson",
                follow_up_actions=[],
                metadata={},
            )

        with self.assertRaises(ValueError):
            ReflectionRecord(
                run_id="run-1",
                summary="Summary",
                lessons=[],
                follow_up_actions=[],
                metadata=[],
            )

    def test_status_validation_works(self):
        with self.assertRaises(ValueError):
            RunRecord(
                title="Run",
                objective="Objective",
                status="unknown",
            )

        with self.assertRaises(ValueError):
            VerificationResult(
                subject_kind="task",
                subject_id="task-1",
                overall_status="complete-ish",
                checks=[],
            )

    def test_risk_level_validation_works(self):
        with self.assertRaises(ValueError):
            ActionRecord(
                task_id="task-1",
                kind="delete",
                status="proposed",
                risk_level="medium",
            )

    def test_serialization_round_trip_works(self):
        task = TaskRecord(
            task_id="task-123",
            run_id="run-123",
            title="Task",
            description="Description",
            status="ready",
            priority=2,
            depends_on=["task-001"],
            acceptance_criteria=["done"],
        )

        restored = TaskRecord.from_dict(task.to_dict())

        self.assertEqual(restored.task_id, "task-123")
        self.assertEqual(restored.run_id, "run-123")
        self.assertEqual(restored.depends_on, ["task-001"])
        self.assertEqual(restored.acceptance_criteria, ["done"])

    def test_no_mutable_default_bugs(self):
        first = GoalRequest(
            title="One",
            objective="First",
            constraints=[],
            acceptance_criteria=[],
        )
        second = GoalRequest(
            title="Two",
            objective="Second",
            constraints=[],
            acceptance_criteria=[],
        )

        first.constraints.append("new constraint")

        self.assertEqual(second.constraints, [])

    def test_from_dict_copies_mutable_values(self):
        payload = {
            "subject_kind": "task",
            "subject_id": "task-1",
            "overall_status": "passed",
            "checks": [{"name": "unit", "status": "passed"}],
        }

        result = VerificationResult.from_dict(payload)
        payload["checks"][0]["status"] = "failed"

        self.assertEqual(result.checks[0]["status"], "passed")

    def test_reflection_round_trip_copies_mutable_values(self):
        reflection = ReflectionRecord(
            reflection_id="reflection-123",
            run_id="run-123",
            summary="Summary",
            lessons=["lesson"],
            follow_up_actions=["follow up"],
            metadata={"key": "value"},
        )

        payload = reflection.to_dict()
        restored = ReflectionRecord.from_dict(payload)
        payload["lessons"].append("mutated")
        payload["follow_up_actions"].append("mutated")
        payload["metadata"]["key"] = "mutated"

        self.assertEqual(restored.reflection_id, "reflection-123")
        self.assertEqual(restored.lessons, ["lesson"])
        self.assertEqual(restored.follow_up_actions, ["follow up"])
        self.assertEqual(restored.metadata, {"key": "value"})


if __name__ == "__main__":
    unittest.main()
