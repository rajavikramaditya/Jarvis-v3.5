# =========================================================
# FILE: core/services/goal_artifact_harness.py
# JARVIS v3.5 - GOAL TO ARTIFACT VERTICAL SLICE HARNESS
# =========================================================
#
# DEPRECATED (Phase 09): Superseded by runtime_outcome_harness.run_goal_outcome().
# Retained for historical tests only. Do not use for new blueprint runtime work.
#
# CONTRACT:
# - Compose planning, read-action planning, and evidence harness
# - Vertical slice: goal -> plan -> task -> action -> execution -> artifact
# - Uses existing services only; no persistence, runtime, or approval mutation
# =========================================================

from core.contracts.runtime import GoalRequest
from core.services.action_draft import ActionDraftService
from core.services.action_evidence_harness import ActionEvidenceHarness
from core.services.action_materializer import ActionMaterializer
from core.services.action_selection import ActionSelectionService
from core.services.plan_draft import PlanDraftService
from core.services.read_action_planner import ReadActionPlanner
from core.services.task_draft import TaskDraftService


class GoalArtifactHarness:
    SERVICE_NAME = "goal_artifact_harness"

    def __init__(
        self,
        plan_draft_service: PlanDraftService | None = None,
        task_draft_service: TaskDraftService | None = None,
        action_draft_service: ActionDraftService | None = None,
        action_selection_service: ActionSelectionService | None = None,
        materializer: ActionMaterializer | None = None,
        read_action_planner: ReadActionPlanner | None = None,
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
        if read_action_planner is not None and not isinstance(
            read_action_planner,
            ReadActionPlanner,
        ):
            raise ValueError("read_action_planner_must_be_read_action_planner")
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
        self.read_action_planner = read_action_planner or ReadActionPlanner()
        self.evidence_harness = evidence_harness or ActionEvidenceHarness()

    def run(self, goal_input, base_dir, *, allow_deprecated: bool = False) -> dict:
        from core.services.legacy_runtime_retirement import block_deprecated_runtime

        block_deprecated_runtime(
            "GoalArtifactHarness.run()",
            allow_deprecated=allow_deprecated,
        )

        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        if not isinstance(goal_input, dict):
            raise ValueError("goal_input_must_be_dict")

        goal_text = goal_input.get("goal")
        if goal_text is None or not str(goal_text).strip():
            raise ValueError("goal_required")

        goal_text = str(goal_text).strip()
        goal_request = self._goal_request_from_goal(goal_text)

        plan = self.plan_draft_service.draft_plan(goal_request)
        task = self.task_draft_service.draft_tasks(plan)
        action_draft = self.action_draft_service.draft_actions(task)
        action_selection = self.action_selection_service.select_next(action_draft)
        action = self.materializer.materialize(action_selection)

        planner_output = self.read_action_planner.plan(goal_input)
        executable_action = self._executable_action_from_planner(
            action["action"],
            planner_output,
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

    def _goal_request_from_goal(self, goal_text: str) -> GoalRequest:
        goal_id = f"goal-artifact-{goal_text.strip().lower()}"
        return GoalRequest(
            goal_id=goal_id,
            title=f"Goal: {goal_text}",
            objective=goal_text,
            constraints=["read_only"],
            acceptance_criteria=[f"Execute {goal_text}"],
        )

    def _executable_action_from_planner(
        self,
        materialized_action: dict,
        planner_output: dict,
    ) -> dict:
        if not isinstance(materialized_action, dict):
            raise ValueError("materialized_action_must_be_dict")

        if planner_output.get("service") != ReadActionPlanner.SERVICE_NAME:
            raise ValueError("planner_output_must_be_from_read_action_planner")

        if planner_output.get("executable") is not True:
            raise ValueError("planner_output_must_be_executable")

        executable = dict(materialized_action)
        executable["kind"] = planner_output["action_kind"]
        executable["status"] = "approved"
        executable["path"] = planner_output["path"]
        return executable
