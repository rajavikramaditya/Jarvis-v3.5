# =========================================================
# FILE: core/services/runtime_learning_harness.py
# JARVIS v3.5 - RUNTIME LEARNING HARNESS (COMPOSITION)
# =========================================================
#
# CONTRACT:
# - Compose existing services for a completed, verified run:
#     memory ingest -> artifact recall registration -> reflection generation.
# - Uses RuntimeMemoryIngestService, ArtifactRecallService,
#   RuntimeReflectionService only. No new bridges, review layers, or
#   execution chains.
# - Fail closed: only completed + verified runs are processed (no fake success).
# - No modifications to RuntimeStore/AgentRuntime or any frozen module.
# =========================================================

from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_memory_ingest import RuntimeMemoryIngestService
from core.services.runtime_reflection_service import RuntimeReflectionService


class RuntimeLearningHarness:
    SERVICE_NAME = "runtime_learning_harness"

    def __init__(
        self,
        runtime: AgentRuntime,
        memory_service: MemoryService,
        ingest_service: RuntimeMemoryIngestService | None = None,
        recall_service: ArtifactRecallService | None = None,
        reflection_service: RuntimeReflectionService | None = None,
    ):
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if ingest_service is not None and not isinstance(
            ingest_service,
            RuntimeMemoryIngestService,
        ):
            raise ValueError("ingest_service_must_be_runtime_memory_ingest_service")
        if recall_service is not None and not isinstance(
            recall_service,
            ArtifactRecallService,
        ):
            raise ValueError("recall_service_must_be_artifact_recall_service")
        if reflection_service is not None and not isinstance(
            reflection_service,
            RuntimeReflectionService,
        ):
            raise ValueError("reflection_service_must_be_runtime_reflection_service")

        self.runtime = runtime
        self.memory_service = memory_service
        self.ingest_service = ingest_service or RuntimeMemoryIngestService(
            memory_service,
        )
        self.recall_service = recall_service or ArtifactRecallService(memory_service)
        self.reflection_service = reflection_service or RuntimeReflectionService(
            runtime,
        )

    def run(self, orchestrator_result) -> dict:
        result = self._validate_completed_verified(orchestrator_result)

        # completed verified run -> memory ingest
        memory = self.ingest_service.ingest(result)

        # -> artifact recall registration (discoverable via prior-run recall)
        goal_input = self._goal_input_from_result(result)
        recall = self.recall_service.recall(goal_input)

        # -> reflection generation
        reflection = self.reflection_service.reflect(result)

        return {
            "service": self.SERVICE_NAME,
            "run": result["run"],
            "artifact": result.get("artifact"),
            "memory_records": memory["memory_records"],
            "reflection": reflection.to_dict(),
            "recall": recall,
        }

    def _validate_completed_verified(self, orchestrator_result) -> dict:
        if not isinstance(orchestrator_result, dict):
            raise ValueError("orchestrator_result_must_be_dict")
        if orchestrator_result.get("completed") is not True:
            raise ValueError("run_not_completed")
        if orchestrator_result.get("verified") is not True:
            raise ValueError("run_not_verified")
        if not isinstance(orchestrator_result.get("run"), dict):
            raise ValueError("orchestrator_result_missing_run")
        if not isinstance(orchestrator_result.get("verification"), dict):
            raise ValueError("orchestrator_result_missing_verification")
        if not isinstance(orchestrator_result.get("artifact"), dict):
            raise ValueError("orchestrator_result_missing_artifact")
        return orchestrator_result

    def _goal_input_from_result(self, result: dict) -> dict:
        action = result.get("action") or {}
        operation = action.get("kind") or ""

        path = ""
        artifact = result.get("artifact")
        if isinstance(artifact, dict):
            metadata = artifact.get("metadata")
            if isinstance(metadata, dict):
                raw_path = metadata.get("path", "")
                if isinstance(raw_path, str):
                    path = raw_path

        return {"goal": operation, "path": path}
