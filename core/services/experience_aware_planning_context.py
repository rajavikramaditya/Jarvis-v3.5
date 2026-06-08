# =========================================================
# FILE: core/services/experience_aware_planning_context.py
# JARVIS v3.5 - EXPERIENCE-AWARE PLANNING CONTEXT (CP180)
# =========================================================
#
# CONTRACT:
# - Extend RecallPlanningContext with reusable planning hints from prior runs.
# - Composes ExperienceReuseService + RecallPlanningContext only.
# - Deterministic; no LLM, embeddings, vector search, or pgvector.
# - Read-only; no frozen-module modifications.
# =========================================================

from core.services.experience_reuse_service import ExperienceReuseService
from core.services.memory import MemoryService
from core.services.recall_planning_context import RecallPlanningContext
from core.services.runtime import AgentRuntime


class ExperienceAwarePlanningContext(RecallPlanningContext):
    SERVICE_NAME = "experience_aware_planning_context"

    def __init__(
        self,
        memory_service: MemoryService,
        runtime: AgentRuntime,
        reuse_service: ExperienceReuseService | None = None,
        **kwargs,
    ):
        super().__init__(memory_service, runtime, **kwargs)
        if reuse_service is not None and not isinstance(
            reuse_service,
            ExperienceReuseService,
        ):
            raise ValueError("reuse_service_must_be_experience_reuse_service")
        self.reuse_service = reuse_service or ExperienceReuseService(
            runtime,
            memory_service,
        )

    def build(self, goal_input) -> dict:
        base = super().build(goal_input)
        reuse = self.reuse_service.retrieve(goal_input)
        hints = self._planning_hints(base, reuse)

        return {
            **base,
            "service": self.SERVICE_NAME,
            "has_prior_experience": reuse["has_prior_experience"],
            "experience_count": reuse["experience_count"],
            "prior_assumptions": reuse["prior_assumptions"],
            "reusable_artifacts": self._artifact_summaries(reuse["prior_artifacts"]),
            "planning_hints": hints,
            "recall_bundle": base.get("recall_bundle"),
            "memory_influence": base.get("memory_influence"),
        }

    def _planning_hints(self, base: dict, reuse: dict) -> list:
        hints = []
        count = reuse.get("experience_count", 0)
        if isinstance(count, int) and count > 0:
            hints.append(f"hint:prior_success_count:{count}")

        for run_id in base.get("prior_runs") or []:
            if isinstance(run_id, str) and run_id.strip():
                hints.append(f"hint:reuse_run:{run_id.strip()}")

        for artifact in reuse.get("prior_artifacts") or []:
            artifact_id = artifact.get("artifact_id")
            if isinstance(artifact_id, str) and artifact_id.strip():
                hints.append(f"hint:reuse_artifact:{artifact_id.strip()}")

        for reflection in reuse.get("prior_reflections") or []:
            lessons = reflection.get("lessons")
            if isinstance(lessons, list):
                for lesson in lessons:
                    if isinstance(lesson, str) and lesson.strip():
                        hints.append(f"hint:prior_lesson:{lesson.strip()}")
                        break

        for assumption_block in reuse.get("prior_assumptions") or []:
            for assumption in assumption_block.get("assumptions") or []:
                if isinstance(assumption, str) and assumption.strip():
                    hints.append(f"hint:prior_assumption:{assumption.strip()}")

        return hints

    def _artifact_summaries(self, prior_artifacts) -> list:
        summaries = []
        for artifact in prior_artifacts:
            metadata = artifact.get("metadata")
            operation = None
            path = None
            if isinstance(metadata, dict):
                operation = metadata.get("operation")
                path = metadata.get("path")
            summaries.append(
                {
                    "artifact_id": artifact.get("artifact_id"),
                    "run_id": metadata.get("run_id") if isinstance(metadata, dict) else None,
                    "operation": operation,
                    "path": path,
                    "sha256": artifact.get("sha256"),
                }
            )
        return summaries
