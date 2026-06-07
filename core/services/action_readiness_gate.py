# =========================================================
# FILE: core/services/action_readiness_gate.py
# JARVIS v3.5 - ACTION READINESS GATE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic readiness decision from action selection output only
# - No runtime writes, store writes, tool execution, shell execution,
#   file writes, approval mutation, orchestration, or reasoning integration
# - Selected non-executable actions remain blocked with explicit reasons
# =========================================================

SELECTED_STATUS = "selected"
NOT_EXECUTABLE_REASON = "selected_action_not_executable"
NOT_EXECUTABLE_BLOCKER = "Selected action remains non-executable and cannot run"


class ActionReadinessGate:
    SERVICE_NAME = "action_readiness_gate"
    ACTION_SELECTION_SERVICE_NAME = "action_selection"

    def assess(self, action_selection_output: dict) -> dict:
        selected_action = self._validate_action_selection_output(action_selection_output)
        decision = self._decision_for_selected_action(selected_action)

        return {
            "service": self.SERVICE_NAME,
            "plan_id": action_selection_output["plan_id"],
            "run_id": action_selection_output["run_id"],
            "action_id": selected_action["action_id"],
            "ready": decision["ready"],
            "blocked": decision["blocked"],
            "reason": decision["reason"],
            "blocker": decision["blocker"],
            "selected_action": selected_action,
            "persisted": False,
            "action_execution_complete": False,
            "executed": False,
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

        if selected_action["executed"] is not False:
            raise ValueError("selected_action_must_not_be_executed")

        return selected_action

    def _decision_for_selected_action(self, selected_action: dict) -> dict:
        if selected_action["executable"] is not False:
            return {
                "ready": False,
                "blocked": True,
                "reason": NOT_EXECUTABLE_REASON,
                "blocker": NOT_EXECUTABLE_BLOCKER,
            }

        return {
            "ready": False,
            "blocked": True,
            "reason": NOT_EXECUTABLE_REASON,
            "blocker": (
                f"{NOT_EXECUTABLE_BLOCKER}: {selected_action['action_id']}"
            ),
        }
