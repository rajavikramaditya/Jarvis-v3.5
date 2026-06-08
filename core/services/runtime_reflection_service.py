# =========================================================
# FILE: core/services/runtime_reflection_service.py
# JARVIS v3.5 - RUNTIME REFLECTION SERVICE (FOUNDATION)
# =========================================================
#
# CONTRACT:
# - Generate a ReflectionRecord from RuntimeLifecycleOrchestrator output
#   (run, verification, artifact) and persist via AgentRuntime public API.
# - Deterministic success/failure/lesson + evidence references only.
# - Reflection/lesson records only; learning loop composition is harness-owned.
# - No modifications to RuntimeStore/AgentRuntime or any frozen module.
# - Failures are reflected honestly; never masked as success.
# =========================================================

from core.contracts.runtime import ReflectionRecord
from core.services.runtime import AgentRuntime


class RuntimeReflectionService:
    SERVICE_NAME = "runtime_reflection_service"

    def __init__(self, runtime: AgentRuntime):
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        self.runtime = runtime

    def reflect(self, orchestrator_result) -> ReflectionRecord:
        result = self._validate(orchestrator_result)

        run = result["run"]
        verification = result["verification"]
        artifact = result.get("artifact")
        task = result.get("task") or {}
        action = result.get("action") or {}

        completed = result.get("completed") is True
        verified = result.get("verified") is True
        executed = result.get("executed") is True
        outcome = "success" if (completed and verified) else "failure"
        objective = self._text(run.get("objective")) or self._text(run.get("title")) or "run"

        if outcome == "success":
            summary = f"Run succeeded: {objective}"
            lessons = [f"{objective} executed and verified successfully."]
            follow_up_actions = []
        else:
            reason = self._failure_reason(verification, executed, verified)
            summary = f"Run failed: {objective}"
            lessons = [f"{objective} did not complete verified ({reason})."]
            follow_up_actions = ["Investigate failure cause and retry with corrected inputs."]

        metadata = {
            "outcome": outcome,
            "executed": executed,
            "verified": verified,
            "completed": completed,
            "evidence": {
                "run_id": self._text(run.get("run_id")),
                "task_id": self._text(task.get("task_id")),
                "action_id": self._text(action.get("action_id")),
                "verification_id": self._text(verification.get("verification_id")),
                "artifact_id": self._artifact_id(artifact),
            },
        }

        record = ReflectionRecord(
            run_id=run["run_id"],
            summary=summary,
            lessons=lessons,
            follow_up_actions=follow_up_actions,
            metadata=metadata,
        )
        self.runtime.create_reflection(record)
        return record

    def _validate(self, orchestrator_result) -> dict:
        if not isinstance(orchestrator_result, dict):
            raise ValueError("orchestrator_result_must_be_dict")

        run = orchestrator_result.get("run")
        if not isinstance(run, dict):
            raise ValueError("orchestrator_result_missing_run")
        if not self._text(run.get("run_id")):
            raise ValueError("run_missing_run_id")

        verification = orchestrator_result.get("verification")
        if not isinstance(verification, dict):
            raise ValueError("orchestrator_result_missing_verification")

        return orchestrator_result

    def _failure_reason(self, verification: dict, executed: bool, verified: bool) -> str:
        if not executed:
            return "not_executed"
        if not verified:
            status = verification.get("overall_status")
            if isinstance(status, str) and status.strip():
                return f"verification_{status.strip()}"
            return "verification_failed"
        return "not_completed"

    def _artifact_id(self, artifact):
        if isinstance(artifact, dict):
            return self._text(artifact.get("artifact_id"))
        return None

    def _text(self, value):
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None
