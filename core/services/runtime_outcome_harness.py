# =========================================================
# FILE: core/services/runtime_outcome_harness.py
# JARVIS v3.5 - RUNTIME OUTCOME HARNESS (CP176)
# =========================================================
#
# CONTRACT:
# - Compose RuntimeLifecycleOrchestrator + RuntimeLearningHarness into ONE flow:
#     goal -> run -> artifact -> memory ingest -> reflection.
# - Composition only; no new bridges, review layers, execution chains, or
#   persistence engines. No frozen-module modifications.
# - Fail closed: learning runs ONLY for completed + verified runs (no fake
#   success); failed runs return visibly with no memory/reflection.
# - Optional planning_context threads recall references into planning (CP177).
# =========================================================

from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_learning_harness import RuntimeLearningHarness
from core.services.runtime_lifecycle_orchestrator import (
    DEFAULT_STORE_PATH,
    RuntimeLifecycleOrchestrator,
)
from core.services.runtime_store import RuntimeStore


class RuntimeOutcomeHarness:
    SERVICE_NAME = "runtime_outcome_harness"

    def __init__(
        self,
        runtime: AgentRuntime,
        memory_service: MemoryService,
        orchestrator: RuntimeLifecycleOrchestrator | None = None,
        learning_harness: RuntimeLearningHarness | None = None,
    ):
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if orchestrator is not None and not isinstance(
            orchestrator,
            RuntimeLifecycleOrchestrator,
        ):
            raise ValueError("orchestrator_must_be_runtime_lifecycle_orchestrator")
        if learning_harness is not None and not isinstance(
            learning_harness,
            RuntimeLearningHarness,
        ):
            raise ValueError("learning_harness_must_be_runtime_learning_harness")

        self.runtime = runtime
        self.memory_service = memory_service
        self.orchestrator = orchestrator or RuntimeLifecycleOrchestrator(runtime)
        self.learning_harness = learning_harness or RuntimeLearningHarness(
            runtime,
            memory_service,
        )

    def run(self, goal_input, base_dir, planning_context=None) -> dict:
        run_result = self.orchestrator.run(
            goal_input,
            base_dir,
            planning_context=planning_context,
        )

        memory_records = []
        reflection = None
        if run_result.get("completed") is True and run_result.get("verified") is True:
            learning = self.learning_harness.run(run_result)
            memory_records = learning["memory_records"]
            reflection = learning["reflection"]

        return {
            "service": self.SERVICE_NAME,
            "completed": run_result["completed"],
            "verified": run_result["verified"],
            "planning_context": run_result.get("planning_context"),
            "memory_influence": run_result.get("memory_influence"),
            "run": run_result["run"],
            "plan": run_result["plan"],
            "task": run_result["task"],
            "action": run_result["action"],
            "verification": run_result["verification"],
            "artifact": run_result["artifact"],
            "memory_records": memory_records,
            "reflection": reflection,
        }


def run_goal_outcome(
    goal_input,
    base_dir,
    store_path=DEFAULT_STORE_PATH,
    memory_path="data/runtime/memory_store.json",
    planning_context=None,
) -> dict:
    """Convenience entry: goal -> run -> artifact -> memory -> reflection.

    Builds AgentRuntime + MemoryService over the given paths and composes the
    outcome harness. Existing public APIs only.
    """
    if store_path is None or not str(store_path).strip():
        raise ValueError("store_path_required")
    if memory_path is None or not str(memory_path).strip():
        raise ValueError("memory_path_required")

    runtime = AgentRuntime(RuntimeStore(store_path))
    memory_service = MemoryService(memory_path)
    harness = RuntimeOutcomeHarness(runtime, memory_service)
    return harness.run(goal_input, base_dir, planning_context=planning_context)
