# =========================================================
# FILE: core/services/planning_chain.py
# JARVIS v3.5 - PLANNING CHAIN COMPOSITION
# =========================================================
#
# CONTRACT:
# - Composition-only wiring for PlanDraftService -> TaskDraftService -> ActionDraftService
# - Deterministic planning package creation from RunRecord or GoalRequest
# - Fail closed on invalid input
# - No persistence, execution, orchestration, or reasoning integration
# - No fake completion claims
# =========================================================

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.action_draft import ActionDraftService
from core.services.plan_draft import PlanDraftService
from core.services.task_draft import TaskDraftService


def describe_planning_chain() -> dict:
    return {
        "composition": "planning_chain",
        "direction": "plan_draft->task_draft->action_draft",
        "fail_closed": True,
        "automatic_execution": False,
        "persisted": False,
        "planning_complete": False,
        "execution_complete": False,
        "components": [
            "PlanDraftService",
            "TaskDraftService",
            "ActionDraftService",
        ],
    }


def create_planning_chain(
    plan_draft_service: PlanDraftService | None = None,
    task_draft_service: TaskDraftService | None = None,
    action_draft_service: ActionDraftService | None = None,
) -> "PlanningChain":
    return PlanningChain(
        plan_draft_service=plan_draft_service or PlanDraftService(),
        task_draft_service=task_draft_service or TaskDraftService(),
        action_draft_service=action_draft_service or ActionDraftService(),
    )


class PlanningChain:
    def __init__(
        self,
        plan_draft_service: PlanDraftService,
        task_draft_service: TaskDraftService,
        action_draft_service: ActionDraftService,
    ):
        if not isinstance(plan_draft_service, PlanDraftService):
            raise ValueError("plan_draft_service_must_be_plan_draft_service")
        if not isinstance(task_draft_service, TaskDraftService):
            raise ValueError("task_draft_service_must_be_task_draft_service")
        if not isinstance(action_draft_service, ActionDraftService):
            raise ValueError("action_draft_service_must_be_action_draft_service")

        self.plan_draft_service = plan_draft_service
        self.task_draft_service = task_draft_service
        self.action_draft_service = action_draft_service

    def compose(self, subject) -> dict:
        if not isinstance(subject, (RunRecord, GoalRequest)):
            raise ValueError("subject_must_be_run_record_or_goal_request")

        plan_draft = self.plan_draft_service.draft_plan(subject)
        task_draft = self.task_draft_service.draft_tasks(plan_draft)
        action_draft = self.action_draft_service.draft_actions(task_draft)

        return {
            "composition": "planning_chain",
            "direction": "plan_draft->task_draft->action_draft",
            "run_id": plan_draft["draft"]["run_id"],
            "plan_id": plan_draft["draft"]["plan_id"],
            "plan_draft": plan_draft,
            "task_draft": task_draft,
            "action_draft": action_draft,
            "persisted": False,
            "planning_complete": False,
            "execution_complete": False,
        }
