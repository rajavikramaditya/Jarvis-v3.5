# =========================================================
# FILE: core/services/task_draft.py
# JARVIS v3.5 - TASK DRAFT SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic draft task creation from plan draft output only
# - No runtime writes, store writes, tool execution, action execution,
#   orchestration, or reasoning integration
# - Tasks remain draft-only and non-executable
# =========================================================

from core.contracts.runtime import PlanRecord


class TaskDraftService:
    SERVICE_NAME = "task_draft"
    PLAN_DRAFT_SERVICE_NAME = "plan_draft"

    def draft_tasks(self, plan_draft_output: dict) -> dict:
        plan = self._validate_plan_draft_output(plan_draft_output)
        tasks = self._tasks_from_plan(plan)

        return {
            "service": self.SERVICE_NAME,
            "plan_id": plan.plan_id,
            "run_id": plan.run_id,
            "tasks": tasks,
            "persisted": False,
            "task_execution_complete": False,
        }

    def _validate_plan_draft_output(self, plan_draft_output) -> PlanRecord:
        if not isinstance(plan_draft_output, dict):
            raise ValueError("plan_draft_output_must_be_dict")

        if plan_draft_output.get("service") != self.PLAN_DRAFT_SERVICE_NAME:
            raise ValueError("plan_draft_output_must_be_from_plan_draft_service")

        draft = plan_draft_output.get("draft")
        if not isinstance(draft, dict):
            raise ValueError("plan_draft_output_must_contain_draft_dict")

        plan = PlanRecord.from_dict(draft)
        if plan.status != "draft":
            raise ValueError("plan_must_be_draft_status")

        return plan

    def _tasks_from_plan(self, plan: PlanRecord) -> list[dict]:
        completion_tests = plan.completion_tests
        if not completion_tests:
            completion_tests = [f"Review plan {plan.plan_id}"]

        tasks = []
        previous_task_id = None

        for index, test in enumerate(completion_tests):
            task_id = f"task-draft-{plan.plan_id}-{index}"
            task = {
                "task_id": task_id,
                "plan_id": plan.plan_id,
                "run_id": plan.run_id,
                "title": f"Draft task {index + 1}",
                "description": test,
                "status": "draft",
                "priority": index + 1,
                "depends_on": [previous_task_id] if previous_task_id else [],
                "acceptance_criteria": [test],
                "executable": False,
                "completed": False,
            }
            tasks.append(task)
            previous_task_id = task_id

        return tasks
