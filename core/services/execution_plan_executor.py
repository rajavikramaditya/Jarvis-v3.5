# =========================================================
# FILE: core/services/execution_plan_executor.py
# JARVIS v3.5 - SANDBOX DRY-RUN PLAN EXECUTOR
# =========================================================
#
# CONTRACT:
# - Execute canonical execution plans in dry-run mode only
# - No provider invocation, runtime updates, status transitions, or filesystem writes
# =========================================================


REQUIRED_FIELDS = {
    "call_id",
    "action_id",
    "tool",
    "operation",
    "execution_mode",
}


class ExecutionPlanExecutor:
    def execute(self, plan: dict) -> dict:
        if not isinstance(plan, dict):
            raise ValueError("invalid_plan")

        payload = dict(plan)
        for field_name in REQUIRED_FIELDS:
            self._require_text(payload.get(field_name))

        return {
            "status": "dry_run",
            "allowed": True,
            "reason": "sandbox_dry_run",
            "call_id": payload["call_id"].strip(),
            "action_id": payload["action_id"].strip(),
            "tool": payload["tool"].strip(),
            "operation": payload["operation"].strip(),
            "execution_mode": payload["execution_mode"].strip(),
        }

    def _require_text(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("invalid_plan")
