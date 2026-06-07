# =========================================================
# FILE: core/services/runtime_experience_harness.py
# JARVIS v3.5 - RUNTIME EXPERIENCE HARNESS (CP181)
# =========================================================
#
# CONTRACT:
# - Compose RuntimeExperienceIndex + ExperienceReuseService +
#   ExperienceAwarePlanningContext into one queryable experience flow.
# - Answers: "Have I solved something similar before?" with structured
#   prior experience (runs, artifacts, reflections, assumptions, hints).
# - Composition only; reuses existing outcome/learning stack indirectly
#   via memory + runtime reads. No new bridges, review layers, or execution.
# - No LLM, embeddings, vector search, or pgvector.
# - No RuntimeStore/AgentRuntime/main.py/orchestrator modifications.
# =========================================================

from core.services.experience_aware_planning_context import ExperienceAwarePlanningContext
from core.services.experience_reuse_service import ExperienceReuseService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_experience_index import RuntimeExperienceIndex


class RuntimeExperienceHarness:
    SERVICE_NAME = "runtime_experience_harness"
    SIMILAR_QUESTION = "have_i_solved_similar_before"

    def __init__(
        self,
        runtime: AgentRuntime,
        memory_service: MemoryService,
        experience_index: RuntimeExperienceIndex | None = None,
        reuse_service: ExperienceReuseService | None = None,
        planning_context: ExperienceAwarePlanningContext | None = None,
    ):
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if experience_index is not None and not isinstance(
            experience_index,
            RuntimeExperienceIndex,
        ):
            raise ValueError("experience_index_must_be_runtime_experience_index")
        if reuse_service is not None and not isinstance(
            reuse_service,
            ExperienceReuseService,
        ):
            raise ValueError("reuse_service_must_be_experience_reuse_service")
        if planning_context is not None and not isinstance(
            planning_context,
            ExperienceAwarePlanningContext,
        ):
            raise ValueError(
                "planning_context_must_be_experience_aware_planning_context",
            )

        self.runtime = runtime
        self.memory_service = memory_service
        self.experience_index = experience_index or RuntimeExperienceIndex(memory_service)
        self.reuse_service = reuse_service or ExperienceReuseService(
            runtime,
            memory_service,
            self.experience_index,
        )
        self.planning_context = planning_context or ExperienceAwarePlanningContext(
            memory_service,
            runtime,
            self.reuse_service,
        )

    def query_similar(self, goal_input) -> dict:
        index = self.experience_index.lookup(goal_input)
        reuse = self.reuse_service.retrieve(goal_input)
        context = self.planning_context.build(goal_input)

        return {
            "service": self.SERVICE_NAME,
            "question": self.SIMILAR_QUESTION,
            "answered": True,
            "has_prior_experience": reuse["has_prior_experience"],
            "goal_key": reuse["goal_key"],
            "experience_count": reuse["experience_count"],
            "index": index,
            "reuse": reuse,
            "planning_context": context,
        }
