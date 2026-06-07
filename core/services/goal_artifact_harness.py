# =========================================================
# FILE: core/services/goal_artifact_harness.py
# JARVIS v3.5 - GOAL TO ARTIFACT VERTICAL SLICE HARNESS
# =========================================================
#
# CONTRACT:
# - Compose planning, action selection, materialization, and evidence harness
# - First vertical slice: goal -> plan -> task -> action -> execution -> artifact
# - Uses existing services only; no persistence, runtime, or approval mutation
# =========================================================

from core.contracts.runtime import GoalRequest
from core.services.action_draft import ActionDraftService
from core.services.action_evidence_harness import ActionEvidenceHarness
from core.services.action_materializer import ActionMaterializer
from core.services.action_selection import ActionSelectionService
from core.services.plan_draft import PlanDraftService
from core.services.task_draft import TaskDraftService

READ_GOAL_OPERATIONS = {
    "exists",
    "read_file",
    "list_folder",
}


class GoalArtifactHarness:
    SERVICE_NAME = "goal_artifact_harness"

    def __init__(
        self,
        plan_draft_service: PlanDraftService | None = None,
        task_draft_service: TaskDraftService | None = None,
        action_draft_service: ActionDraftService | None = None,
        action_selection_service: ActionSelectionService | None = None,
        materializer: ActionMaterializer | None = None,
        evidence_harness: ActionEvidenceHarness | None = None,
    ):
        if plan_draft_service is not None and not isinstance(
            plan_draft_service,
            PlanDraftService,
        ):
            raise ValueError("plan_draft_service_must_be_plan_draft_service")
        if task_draft_service is not None and not isinstance(
            task_draft_service,
            TaskDraftService,
        ):
            raise ValueError("task_draft_service_must_be_task_draft_service")
        if action_draft_service is not None and not isinstance(
            action_draft_service,
            ActionDraftService,
        ):
            raise ValueError("action_draft_service_must_be_action_draft_service")
        if action_selection_service is not None and not isinstance(
            action_selection_service,
            ActionSelectionService,
        ):
            raise ValueError(
                "action_selection_service_must_be_action_selection_service",
            )
        if materializer is not None and not isinstance(materializer, ActionMaterializer):
            raise ValueError("materializer_must_be_action_materializer")
        if evidence_harness is not None and not isinstance(
            evidence_harness,
            ActionEvidenceHarness,
        ):
            raise ValueError("evidence_harness_must_be_action_evidence_harness")

        self.plan_draft_service = plan_draft_service or PlanDraftService()
        self.task_draft_service = task_draft_service or TaskDraftService()
        self.action_draft_service = action_draft_service or ActionDraftService()
        self.action_selection_service = (
            action_selection_service or ActionSelectionService()
        )
        self.materializer = materializer or ActionMaterializer()
        self.evidence_harness = evidence_harness or ActionEvidenceHarness()

    def run(self, goal_input, base_dir) -> dict:
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        payload = self._validate_goal_input(goal_input)
        goal_text = payload["goal"]
        path = payload["path"]
        operation = self._resolve_read_operation(goal_text)

        goal_request = self._goal_request_from_goal(goal_text, operation)

        plan = self.plan_draft_service.draft_plan(goal_request)
        task = self.task_draft_service.draft_tasks(plan)
        action_draft = self.action_draft_service.draft_actions(task)
        action_selection = self.action_selection_service.select_next(action_draft)
        action = self.materializer.materialize(action_selection)

        executable_action = self._to_executable_read_action(
            action["action"],
            operation,
            path,
        )
        evidence_result = self.evidence_harness.run(executable_action, base_dir)

        return {
            "service": self.SERVICE_NAME,
            "goal": goal_text,
            "plan": plan,
            "task": task,
            "action": action,
            "artifact": evidence_result["artifact"],
            "executed": evidence_result["executed"],
            "verified": evidence_result["verified"],
        }

    def _validate_goal_input(self, goal_input) -> dict:
        if not isinstance(goal_input, dict):
            raise ValueError("goal_input_must_be_dict")

        goal = goal_input.get("goal")
        if goal is None or not str(goal).strip():
            raise ValueError("goal_required")

        path = goal_input.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("path_must_be_text")

        return {
            "goal": str(goal).strip(),
            "path": path.strip(),
        }

    def _resolve_read_operation(self, goal_text: str) -> str:
        operation = goal_text.strip().lower()
        if operation not in READ_GOAL_OPERATIONS:
            raise ValueError("unsupported_read_goal")
        return operation

    def _goal_request_from_goal(self, goal_text: str, operation: str) -> GoalRequest:
        goal_id = f"goal-{operation}-artifact-slice"
        return GoalRequest(
            goal_id=goal_id,
            title=f"Goal: {goal_text}",
            objective=operation,
            constraints=["read_only"],
            acceptance_criteria=[f"Execute {operation}"],
        )

    def _to_executable_read_action(
        self,
        materialized_action: dict,
        operation: str,
        path: str,
    ) -> dict:
        if not isinstance(materialized_action, dict):
            raise ValueError("materialized_action_must_be_dict")

        executable = dict(materialized_action)
        executable["kind"] = operation
        executable["status"] = "approved"
        executable["path"] = path
        return executable
