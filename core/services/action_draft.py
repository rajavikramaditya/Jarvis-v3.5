# =========================================================
# FILE: core/services/action_draft.py
# JARVIS v3.5 - ACTION DRAFT SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic draft action creation from task draft output only
# - No runtime writes, store writes, tool execution, shell execution,
#   file writes, approval changes, orchestration, or reasoning integration
# - Actions remain proposed, non-executable, and unexecuted
# =========================================================

READ_SUGGEST_KIND = "suggest"
READ_RISK_LEVEL = "read"
PROPOSED_STATUS = "proposed"

FORBIDDEN_ACTION_KINDS = {
    "write_file",
    "shell",
    "execute",
    "run_command",
    "tool",
}


class ActionDraftService:
    SERVICE_NAME = "action_draft"
    TASK_DRAFT_SERVICE_NAME = "task_draft"

    def draft_actions(self, task_draft_output: dict) -> dict:
        tasks = self._validate_task_draft_output(task_draft_output)
        actions = [self._action_from_task(task) for task in tasks]

        return {
            "service": self.SERVICE_NAME,
            "plan_id": task_draft_output["plan_id"],
            "run_id": task_draft_output["run_id"],
            "actions": actions,
            "persisted": False,
            "action_execution_complete": False,
            "task_execution_complete": False,
        }

    def _validate_task_draft_output(self, task_draft_output) -> list[dict]:
        if not isinstance(task_draft_output, dict):
            raise ValueError("task_draft_output_must_be_dict")

        if task_draft_output.get("service") != self.TASK_DRAFT_SERVICE_NAME:
            raise ValueError("task_draft_output_must_be_from_task_draft_service")

        if task_draft_output.get("task_execution_complete") is not False:
            raise ValueError("task_draft_must_not_claim_execution_complete")

        tasks = task_draft_output.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            raise ValueError("task_draft_output_must_contain_tasks")

        validated_tasks = []
        for task in tasks:
            validated_tasks.append(self._validate_task(task))

        return validated_tasks

    def _validate_task(self, task) -> dict:
        if not isinstance(task, dict):
            raise ValueError("task_draft_tasks_must_be_dicts")

        required_fields = (
            "task_id",
            "run_id",
            "title",
            "description",
            "status",
            "executable",
            "completed",
        )
        for field_name in required_fields:
            if field_name not in task:
                raise ValueError(f"task_draft_task_missing_{field_name}")

        if task["status"] != "draft":
            raise ValueError("task_must_be_draft_status")

        if task["executable"] is not False:
            raise ValueError("task_must_not_be_executable")

        if task["completed"] is not False:
            raise ValueError("task_must_not_be_completed")

        return task

    def _action_from_task(self, task: dict) -> dict:
        task_id = task["task_id"]
        return {
            "action_id": f"action-draft-{task_id}",
            "task_id": task_id,
            "plan_id": task.get("plan_id"),
            "run_id": task["run_id"],
            "kind": READ_SUGGEST_KIND,
            "status": PROPOSED_STATUS,
            "risk_level": READ_RISK_LEVEL,
            "summary": f"Suggest approach for: {task['title']}",
            "executable": False,
            "executed": False,
            "requires_approval": False,
            "created_at": f"action-draft-at-{task_id}",
        }
