# =========================================================
# FILE: core/services/runtime_memory_ingest.py
# JARVIS v3.5 - RUNTIME MEMORY INGEST (ARTIFACT -> EPISODIC MEMORY)
# =========================================================
#
# CONTRACT:
# - Consume RuntimeLifecycleOrchestrator output (run, verification, artifact)
#   and persist ONE durable episodic MemoryItem per run.
# - Uses existing memory contracts + MemoryService only.
# - No new memory storage engine, embeddings, vector, or pgvector work.
# - No modifications to RuntimeStore, AgentRuntime, or any frozen module.
# - Deterministic + idempotent (stable memory_id per run); fail closed.
# - Outcome is recorded honestly (success/failure); failures stay visible.
# =========================================================

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService


class RuntimeMemoryIngestService:
    SERVICE_NAME = "runtime_memory_ingest"
    EPISODIC_SOURCE = "runtime_lifecycle_orchestrator"

    def __init__(self, memory_service: MemoryService):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        self.memory_service = memory_service

    def ingest(self, orchestrator_result) -> dict:
        result = self._validate(orchestrator_result)

        run = result["run"]
        verification = result["verification"]
        artifact = result.get("artifact")
        task = result.get("task") or {}
        action = result.get("action") or {}

        run_id = run["run_id"]
        objective = self._objective(run)
        outcome = self._outcome(run.get("status"))
        title = self._text(run.get("title")) or objective
        summary = f"{outcome}: {objective}"
        confidence = 1.0 if outcome == "success" else 0.5

        item = MemoryItem(
            memory_kind="episodic",
            scope="run",
            title=title,
            content_text=objective,
            summary_text=summary,
            confidence=confidence,
            memory_id=f"episodic-run-{run_id}",
            run_id=run_id,
            task_id=self._text(task.get("task_id")),
            action_id=self._text(action.get("action_id")),
            artifact_id=self._artifact_id(artifact),
            verification_id=self._text(verification.get("verification_id")),
            source=self.EPISODIC_SOURCE,
            status="active",
            episode_id=run_id,
            episode_title=title,
            episode_summary=summary,
            episode_outcome=outcome,
        )
        self.memory_service.save(item)

        return {
            "service": self.SERVICE_NAME,
            "ingested": True,
            "outcome": outcome,
            "memory_ids": [item.memory_id],
            "memory_records": [item.to_dict()],
        }

    def _validate(self, orchestrator_result) -> dict:
        if not isinstance(orchestrator_result, dict):
            raise ValueError("orchestrator_result_must_be_dict")

        run = orchestrator_result.get("run")
        if not isinstance(run, dict):
            raise ValueError("orchestrator_result_missing_run")
        if not self._text(run.get("run_id")):
            raise ValueError("run_missing_run_id")
        if not self._objective(run):
            raise ValueError("run_missing_objective")

        verification = orchestrator_result.get("verification")
        if not isinstance(verification, dict):
            raise ValueError("orchestrator_result_missing_verification")
        if not self._text(verification.get("verification_id")):
            raise ValueError("verification_missing_id")

        return orchestrator_result

    def _objective(self, run: dict) -> str:
        objective = self._text(run.get("objective"))
        if objective:
            return objective
        return self._text(run.get("title")) or ""

    def _outcome(self, status) -> str:
        if status == "completed":
            return "success"
        if status == "failed":
            return "failure"
        if isinstance(status, str) and status.strip():
            return status.strip()
        return "unknown"

    def _artifact_id(self, artifact):
        if isinstance(artifact, dict):
            return self._text(artifact.get("artifact_id"))
        return None

    def _text(self, value):
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None
