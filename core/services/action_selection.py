# =========================================================
# FILE: core/services/action_selection.py
# JARVIS v3.5 - ACTION SELECTION SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic next-candidate selection from action draft output only
# - No runtime writes, store writes, tool execution, action execution,
#   orchestration, or reasoning integration
# - Selected candidate remains non-executable and unexecuted
# =========================================================

SELECTED_STATUS = "selected"


class ActionSelectionService:
    SERVICE_NAME = "action_selection"
    ACTION_DRAFT_SERVICE_NAME = "action_draft"

    def select_next(self, action_draft_output: dict) -> dict:
        actions = self._validate_action_draft_output(action_draft_output)
        selected_action, selection_index = self._select_candidate(actions)

        return {
            "service": self.SERVICE_NAME,
            "plan_id": action_draft_output["plan_id"],
            "run_id": action_draft_output["run_id"],
            "selection_index": selection_index,
            "selected_action": selected_action,
            "persisted": False,
            "action_execution_complete": False,
            "executed": False,
        }

    def _validate_action_draft_output(self, action_draft_output) -> list[dict]:
        if not isinstance(action_draft_output, dict):
            raise ValueError("action_draft_output_must_be_dict")

        if action_draft_output.get("service") != self.ACTION_DRAFT_SERVICE_NAME:
            raise ValueError("action_draft_output_must_be_from_action_draft_service")

        if action_draft_output.get("action_execution_complete") is not False:
            raise ValueError("action_draft_must_not_claim_execution_complete")

        actions = action_draft_output.get("actions")
        if not isinstance(actions, list) or not actions:
            raise ValueError("action_draft_output_must_contain_actions")

        validated_actions = []
        for action in actions:
            validated_actions.append(self._validate_action(action))

        return validated_actions

    def _validate_action(self, action) -> dict:
        if not isinstance(action, dict):
            raise ValueError("action_draft_actions_must_be_dicts")

        required_fields = (
            "action_id",
            "task_id",
            "run_id",
            "kind",
            "status",
            "risk_level",
            "executable",
            "executed",
        )
        for field_name in required_fields:
            if field_name not in action:
                raise ValueError(f"action_draft_action_missing_{field_name}")

        if action["status"] != "proposed":
            raise ValueError("action_must_be_proposed_status")

        if action["executable"] is not False:
            raise ValueError("action_must_not_be_executable")

        if action["executed"] is not False:
            raise ValueError("action_must_not_be_executed")

        return action

    def _select_candidate(self, actions: list[dict]) -> tuple[dict, int]:
        ordered = sorted(actions, key=lambda action: action["action_id"])
        candidate = ordered[0]
        selection_index = actions.index(candidate)

        selected_action = {
            "action_id": candidate["action_id"],
            "task_id": candidate["task_id"],
            "plan_id": candidate.get("plan_id"),
            "run_id": candidate["run_id"],
            "kind": candidate["kind"],
            "status": SELECTED_STATUS,
            "risk_level": candidate["risk_level"],
            "summary": candidate.get("summary"),
            "executable": False,
            "executed": False,
            "requires_approval": candidate.get("requires_approval", False),
            "created_at": candidate.get("created_at"),
            "selected_at": f"action-selected-at-{candidate['action_id']}",
        }

        return selected_action, selection_index
