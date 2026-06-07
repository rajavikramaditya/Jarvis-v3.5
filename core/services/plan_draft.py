# =========================================================
# FILE: core/services/plan_draft.py
# JARVIS v3.5 - PLAN DRAFT SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic draft plan creation from RunRecord or GoalRequest only
# - No runtime writes, store writes, tool execution, action execution,
#   orchestration, or reasoning integration
# - No fake completion or persistence
# =========================================================

from core.contracts.runtime import GoalRequest, PlanRecord, RunRecord


class PlanDraftService:
    SERVICE_NAME = "plan_draft"

    def draft_plan(self, subject) -> dict:
        if isinstance(subject, RunRecord):
            plan = self._draft_from_run(subject)
        elif isinstance(subject, GoalRequest):
            plan = self._draft_from_goal(subject)
        else:
            raise ValueError("subject_must_be_run_record_or_goal_request")

        return {
            "service": self.SERVICE_NAME,
            "draft": plan.to_dict(),
            "persisted": False,
            "planning_complete": False,
        }

    def _draft_from_run(self, run: RunRecord) -> PlanRecord:
        run_id = run.run_id
        return PlanRecord(
            plan_id=f"plan-draft-{run_id}",
            run_id=run_id,
            status="draft",
            assumptions=self._assumptions_from_title(run.title),
            open_questions=self._open_questions_from_objective(run.objective),
            completion_tests=self._completion_tests_from_objective(run.objective),
            created_at=f"plan-draft-at-{run_id}",
        )

    def _draft_from_goal(self, goal: GoalRequest) -> PlanRecord:
        run_id = goal.goal_id
        return PlanRecord(
            plan_id=f"plan-draft-{run_id}",
            run_id=run_id,
            status="draft",
            assumptions=self._assumptions_from_constraints(goal.constraints, goal.title),
            open_questions=self._open_questions_from_acceptance(
                goal.acceptance_criteria,
                goal.objective,
            ),
            completion_tests=self._completion_tests_from_acceptance(
                goal.acceptance_criteria,
                goal.objective,
            ),
            created_at=f"plan-draft-at-{run_id}",
        )

    @staticmethod
    def _assumptions_from_title(title: str) -> list[str]:
        return [f"Run scope aligns with: {title}"]

    @staticmethod
    def _assumptions_from_constraints(constraints: list[str], title: str) -> list[str]:
        if constraints:
            return [f"Constraint: {item}" for item in constraints]
        return [f"Goal scope aligns with: {title}"]

    @staticmethod
    def _open_questions_from_objective(objective: str) -> list[str]:
        return [f"What steps are required to: {objective}?"]

    @staticmethod
    def _open_questions_from_acceptance(
        acceptance_criteria: list[str],
        objective: str,
    ) -> list[str]:
        if acceptance_criteria:
            return [f"What evidence satisfies: {item}?" for item in acceptance_criteria]
        return [f"What steps are required to: {objective}?"]

    @staticmethod
    def _completion_tests_from_objective(objective: str) -> list[str]:
        return [f"Objective satisfied: {objective}"]

    @staticmethod
    def _completion_tests_from_acceptance(
        acceptance_criteria: list[str],
        objective: str,
    ) -> list[str]:
        if acceptance_criteria:
            return list(acceptance_criteria)
        return [f"Objective satisfied: {objective}"]
