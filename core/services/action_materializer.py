# =========================================================
# FILE: core/services/action_materializer.py
# JARVIS v3.5 - ACTION MATERIALIZER FOUNDATION
# =========================================================
#
# CONTRACT:
# - Bridge draft action selection output into a real ActionRecord contract
# - Deterministic mapping only; no persistence, execution, or approval mutation
# - No runtime/store/orchestrator/reasoning integration
# - Does not modify the existing execution subsystem
# =========================================================

from core.contracts.runtime import ActionRecord


SELECTED_STATUS = "selected"
MATERIALIZED_STATUS = "proposed"
READ_RISK_LEVEL = "read"

DRAFT_KIND_MAP = {
    "suggest": "ask_user",
    "verify": "verify",
    "ask_user": "ask_user",
}


class ActionMaterializer:
    SERVICE_NAME = "action_materializer"
    ACTION_SELECTION_SERVICE_NAME = "action_selection"

    def materialize(self, action_selection_output: dict) -> dict:
        selected_action = self._validate_action_selection_output(action_selection_output)
        materialized = self._materialize_action(selected_action)

        return {
            "service": self.SERVICE_NAME,
            "plan_id": action_selection_output.get("plan_id"),
            "run_id": action_selection_output.get("run_id"),
            "draft_action_id": selected_action["action_id"],
            "materialized_action_id": materialized.action_id,
            "action": materialized.to_dict(),
            "persisted": False,
            "executed": False,
            "action_execution_complete": False,
        }

    def _validate_action_selection_output(self, action_selection_output) -> dict:
        if not isinstance(action_selection_output, dict):
            raise ValueError("action_selection_output_must_be_dict")

        if action_selection_output.get("service") != self.ACTION_SELECTION_SERVICE_NAME:
            raise ValueError(
                "action_selection_output_must_be_from_action_selection_service",
            )

        if action_selection_output.get("action_execution_complete") is not False:
            raise ValueError("action_selection_must_not_claim_execution_complete")

        if action_selection_output.get("executed") is not False:
            raise ValueError("action_selection_must_not_claim_executed")

        selected_action = action_selection_output.get("selected_action")
        if not isinstance(selected_action, dict):
            raise ValueError("action_selection_output_must_contain_selected_action")

        return self._validate_selected_action(selected_action)

    def _validate_selected_action(self, selected_action) -> dict:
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
            if field_name not in selected_action:
                raise ValueError(f"selected_action_missing_{field_name}")

        if selected_action["status"] != SELECTED_STATUS:
            raise ValueError("selected_action_must_have_selected_status")

        if selected_action["executable"] is not False:
            raise ValueError("selected_action_must_not_be_executable")

        if selected_action["executed"] is not False:
            raise ValueError("selected_action_must_not_be_executed")

        if selected_action["risk_level"] != READ_RISK_LEVEL:
            raise ValueError("selected_action_must_be_read_risk")

        if selected_action["kind"] not in DRAFT_KIND_MAP:
            raise ValueError("unsafe_draft_action_kind")

        if not isinstance(selected_action["task_id"], str) or not selected_action["task_id"].strip():
            raise ValueError("selected_action_missing_task_id")

        if not isinstance(selected_action["action_id"], str) or not selected_action["action_id"].strip():
            raise ValueError("selected_action_missing_action_id")

        return selected_action

    def _materialize_action(self, selected_action: dict) -> ActionRecord:
        draft_action_id = selected_action["action_id"]
        return ActionRecord(
            action_id=f"materialized-{draft_action_id}",
            task_id=selected_action["task_id"],
            kind=DRAFT_KIND_MAP[selected_action["kind"]],
            status=MATERIALIZED_STATUS,
            risk_level=READ_RISK_LEVEL,
            created_at=f"materialized-at-{draft_action_id}",
        )
