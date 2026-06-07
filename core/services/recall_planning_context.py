# =========================================================
# FILE: core/services/recall_planning_context.py
# JARVIS v3.5 - RECALL PLANNING CONTEXT (CP177)
# =========================================================
#
# CONTRACT:
# - Given a goal, build a deterministic planning context from prior experience:
#     {prior_runs, prior_artifacts, prior_reflections, recall_count}.
# - Reuses ArtifactRecallService (memory) + AgentRuntime.list_reflections only.
# - Deterministic; no LLM, embeddings, vector search, or pgvector.
# - Read-only; fail closed (recall input validation delegated to recall service).
# - No frozen-module modifications.
# =========================================================

from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime


class RecallPlanningContext:
    SERVICE_NAME = "recall_planning_context"

    def __init__(
        self,
        memory_service: MemoryService,
        runtime: AgentRuntime,
        recall_service: ArtifactRecallService | None = None,
    ):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        if recall_service is not None and not isinstance(
            recall_service,
            ArtifactRecallService,
        ):
            raise ValueError("recall_service_must_be_artifact_recall_service")

        self.memory_service = memory_service
        self.runtime = runtime
        self.recall_service = recall_service or ArtifactRecallService(memory_service)

    def build(self, goal_input) -> dict:
        recall = self.recall_service.recall(goal_input)

        prior_runs = list(recall["matched_runs"])
        prior_artifacts = list(recall["matched_artifacts"])
        prior_reflections = self._prior_reflections(prior_runs)

        return {
            "service": self.SERVICE_NAME,
            "goal_key": recall["goal_key"],
            "prior_runs": prior_runs,
            "prior_artifacts": prior_artifacts,
            "prior_reflections": prior_reflections,
            "recall_count": recall["count"],
        }

    def _prior_reflections(self, prior_runs) -> list:
        reflections = []
        seen = set()
        for run_id in prior_runs:
            for reflection in self.runtime.list_reflections(run_id):
                if reflection.reflection_id in seen:
                    continue
                seen.add(reflection.reflection_id)
                reflections.append(
                    {
                        "reflection_id": reflection.reflection_id,
                        "run_id": reflection.run_id,
                        "summary": reflection.summary,
                    }
                )
        return reflections
