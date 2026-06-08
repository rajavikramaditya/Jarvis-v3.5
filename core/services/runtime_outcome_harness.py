# =========================================================
# FILE: core/services/runtime_outcome_harness.py
# JARVIS v3.5 - AUTHORITATIVE GOAL-TO-OUTCOME ENTRY (Phase 09/11)
# =========================================================
#
# CONTRACT:
# - AUTHORITATIVE blueprint runtime path for full goal-to-outcome lifecycle:
#     goal -> run -> plan -> task -> action -> verification -> artifact
#     -> memory ingest -> reflection -> replay case -> correction.
# - Single callable entry: run_goal_outcome() / RuntimeOutcomeHarness.run().
# - Composition only; no new bridges, review layers, or persistence engines.
# - Learning runs for terminal outcomes (completed+verified OR failed).
# - Failures remain visible; learning never masks failed runs as success.
# - Optional planning_context threads recall/memory/correction influence.
#
# SUPERSEDES (deprecated — do not use for new work):
# - goal_artifact_harness.py (in-memory, non-persisting)
# - runtime_goal_artifact_harness.py (partial persistence, no learning)
# - run_goal_to_artifact() (lifecycle only, no memory/reflection)
# =========================================================

from core.services.experience_reuse_service import ExperienceReuseService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_learning_harness import RuntimeLearningHarness
from core.services.runtime_lifecycle_orchestrator import (
    DEFAULT_STORE_PATH,
    RuntimeLifecycleOrchestrator,
)
from core.services.runtime_store import RuntimeStore


AUTHORITATIVE_ENTRY = "run_goal_outcome"
LIFECYCLE_STAGES = (
    "goal",
    "run",
    "plan",
    "task",
    "action",
    "verification",
    "artifact",
    "memory_ingest",
    "reflection",
)


class RuntimeOutcomeHarness:
    SERVICE_NAME = "runtime_outcome_harness"

    def __init__(
        self,
        runtime: AgentRuntime,
        memory_service: MemoryService,
        orchestrator: RuntimeLifecycleOrchestrator | None = None,
        learning_harness: RuntimeLearningHarness | None = None,
        reuse_service: ExperienceReuseService | None = None,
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
        if reuse_service is not None and not isinstance(
            reuse_service,
            ExperienceReuseService,
        ):
            raise ValueError("reuse_service_must_be_experience_reuse_service")

        self.runtime = runtime
        self.memory_service = memory_service
        self.orchestrator = orchestrator or RuntimeLifecycleOrchestrator(runtime)
        self.learning_harness = learning_harness or RuntimeLearningHarness(
            runtime,
            memory_service,
        )
        self.reuse_service = reuse_service or ExperienceReuseService(
            runtime,
            memory_service,
        )

    def run(self, goal_input, base_dir, planning_context=None) -> dict:
        enriched_context = self._enrich_planning_context(goal_input, planning_context)
        run_result = self.orchestrator.run(
            goal_input,
            base_dir,
            planning_context=enriched_context,
        )

        memory_records = []
        reflection = None
        replay_case = None
        correction = None
        learning_records = None
        learning_processed = False
        learning_reason = "run_not_terminal"
        learning_outcome = None

        if self._is_terminal(run_result):
            learning = self.learning_harness.process(run_result)
            memory_records = learning["memory_records"]
            reflection = learning["reflection"]
            replay_case = learning["replay_case"]
            correction = learning["correction"]
            learning_records = learning["learning_records"]
            learning_processed = True
            learning_outcome = learning["outcome"]
            learning_reason = (
                "completed_verified"
                if learning_outcome == "success"
                else "failed_run_lesson"
            )

        lifecycle_stages = self._lifecycle_stages(
            run_result=run_result,
            learning_processed=learning_processed,
        )

        return {
            "service": self.SERVICE_NAME,
            "authoritative_entry": AUTHORITATIVE_ENTRY,
            "lifecycle_stages": lifecycle_stages,
            "completed": run_result["completed"],
            "verified": run_result["verified"],
            "learning_processed": learning_processed,
            "learning_reason": learning_reason,
            "learning_outcome": learning_outcome,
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
            "replay_case": replay_case,
            "correction": correction,
            "learning_records": learning_records,
        }

    def _enrich_planning_context(self, goal_input, planning_context) -> dict | None:
        reuse = self.reuse_service.retrieve(goal_input)
        prior_corrections = reuse.get("prior_corrections") or []
        prior_replay_cases = reuse.get("prior_replay_cases") or []
        prior_skill_candidates = reuse.get("prior_skill_candidates") or []
        reuse_hints = reuse.get("planning_hints") or []

        if (
            not prior_corrections
            and not prior_replay_cases
            and not prior_skill_candidates
            and planning_context is None
        ):
            return None
        if (
            not prior_corrections
            and not prior_replay_cases
            and not prior_skill_candidates
            and planning_context is not None
        ):
            return planning_context

        base = dict(planning_context or {})
        hints = list(base.get("planning_hints") or [])
        for hint in reuse_hints:
            if hint not in hints:
                hints.append(hint)
        base["planning_hints"] = hints
        base["prior_corrections"] = prior_corrections
        base["prior_replay_cases"] = prior_replay_cases
        base["prior_skill_candidates"] = prior_skill_candidates
        return base

    def _is_terminal(self, run_result: dict) -> bool:
        if run_result.get("completed") is True and run_result.get("verified") is True:
            return True
        run = run_result.get("run")
        return isinstance(run, dict) and run.get("status") == "failed"

    def _lifecycle_stages(self, run_result: dict, learning_processed: bool) -> list:
        stages = [
            "goal",
            "run",
            "plan",
            "task",
            "action",
            "verification",
        ]
        if run_result.get("artifact") is not None:
            stages.append("artifact")
        if learning_processed:
            stages.extend(["memory_ingest", "reflection"])
        return stages


def run_goal_outcome(
    goal_input,
    base_dir,
    store_path=DEFAULT_STORE_PATH,
    memory_path="data/runtime/memory_store.json",
    planning_context=None,
) -> dict:
    """Authoritative entry: goal -> run -> artifact -> memory -> reflection.

    This is the single blueprint-runtime vertical entry. Builds AgentRuntime +
    MemoryService over the given paths and composes the outcome harness.
    """
    if store_path is None or not str(store_path).strip():
        raise ValueError("store_path_required")
    if memory_path is None or not str(memory_path).strip():
        raise ValueError("memory_path_required")

    runtime = AgentRuntime(RuntimeStore(store_path))
    memory_service = MemoryService(memory_path)
    harness = RuntimeOutcomeHarness(runtime, memory_service)
    return harness.run(goal_input, base_dir, planning_context=planning_context)
