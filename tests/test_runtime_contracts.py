import unittest

from core.contracts.runtime import (
    ActionRecord,
    GoalRequest,
    PlanRecord,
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

        self.assertTrue(goal.goal_id)
        self.assertEqual(plan.run_id, run.run_id)
        self.assertEqual(action.task_id, task.task_id)
        self.assertEqual(verification.subject_id, action.action_id)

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


if __name__ == "__main__":
    unittest.main()
