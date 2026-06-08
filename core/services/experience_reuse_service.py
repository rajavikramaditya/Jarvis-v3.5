# =========================================================
# FILE: core/services/experience_reuse_service.py
# JARVIS v3.5 - EXPERIENCE REUSE SERVICE (CP179)
# =========================================================
#
# CONTRACT:
# - Retrieve prior successful artifacts, reflections, and plan assumptions
#   for a goal using existing public Runtime + Memory APIs only.
# - Deterministic; read-only; fail closed on malformed goal input.
# - No LLM, embeddings, vector search, or pgvector.
# - No RuntimeStore/AgentRuntime modifications.
# =========================================================

from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_correction_service import RuntimeCorrectionService
from core.services.runtime_experience_index import RuntimeExperienceIndex
from core.services.runtime_replay_case_service import RuntimeReplayCaseService
from core.services.runtime_skill_candidate_service import RuntimeSkillCandidateService


class ExperienceReuseService:
    SERVICE_NAME = "experience_reuse_service"

    def __init__(
        self,
        runtime: AgentRuntime,
        memory_service: MemoryService,
        experience_index: RuntimeExperienceIndex | None = None,
        recall_service: ArtifactRecallService | None = None,
        correction_service: RuntimeCorrectionService | None = None,
        replay_service: RuntimeReplayCaseService | None = None,
        skill_candidate_service: RuntimeSkillCandidateService | None = None,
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
        if recall_service is not None and not isinstance(
            recall_service,
            ArtifactRecallService,
        ):
            raise ValueError("recall_service_must_be_artifact_recall_service")

        self.runtime = runtime
        self.memory_service = memory_service
        self.recall_service = recall_service or ArtifactRecallService(memory_service)
        self.experience_index = experience_index or RuntimeExperienceIndex(
            memory_service,
            self.recall_service,
        )
        self.correction_service = correction_service or RuntimeCorrectionService(
            memory_service,
        )
        self.replay_service = replay_service or RuntimeReplayCaseService(memory_service)
        self.skill_candidate_service = skill_candidate_service or RuntimeSkillCandidateService(
            memory_service,
            self.recall_service,
        )

    def retrieve(self, goal_input) -> dict:
        recall = self.recall_service.recall(goal_input)
        index = self.experience_index.lookup(goal_input)
        prior_artifacts = self._prior_artifacts(index["matched_artifacts"])
        prior_reflections = self._prior_reflections(index["matched_runs"])
        prior_assumptions = self._prior_assumptions(prior_artifacts)
        prior_corrections = self.correction_service.list_for_goal(goal_input)
        prior_replay_cases = self.replay_service.list_for_goal(goal_input)
        prior_skill_candidates = self.skill_candidate_service.recall_for_goal(goal_input)
        planning_hints = self._planning_hints(
            prior_corrections,
            prior_replay_cases,
            prior_skill_candidates,
        )

        return {
            "service": self.SERVICE_NAME,
            "goal_key": index["goal_key"],
            "has_prior_experience": index["count"] > 0,
            "experience_count": index["count"],
            "prior_runs": list(index["matched_runs"]),
            "prior_artifacts": prior_artifacts,
            "prior_reflections": prior_reflections,
            "prior_assumptions": prior_assumptions,
            "prior_corrections": prior_corrections,
            "prior_replay_cases": prior_replay_cases,
            "prior_skill_candidates": prior_skill_candidates,
            "planning_hints": planning_hints,
            "recall_bundle": recall["recall_bundle"],
        }

    def _planning_hints(
        self,
        prior_corrections,
        prior_replay_cases,
        prior_skill_candidates=None,
    ) -> list:
        hints = []
        for correction in prior_corrections:
            lesson = correction.get("lesson")
            if isinstance(lesson, str) and lesson.strip():
                hints.append(f"hint:correction:{lesson.strip()}")
        for replay_case in prior_replay_cases:
            replay_id = replay_case.get("replay_case_id")
            if isinstance(replay_id, str) and replay_id.strip():
                hints.append(f"hint:replay_case:{replay_id.strip()}")
        for skill in prior_skill_candidates or []:
            skill_id = skill.get("skill_id")
            if isinstance(skill_id, str) and skill_id.strip():
                hints.append(f"hint:skill_candidate:{skill_id.strip()}")
        return hints

    def _prior_artifacts(self, artifact_ids) -> list:
        artifacts = []
        for artifact_id in artifact_ids:
            record = self.runtime.get_artifact(artifact_id)
            if record is None:
                continue
            artifacts.append(record.to_dict())
        return artifacts

    def _prior_reflections(self, run_ids) -> list:
        reflections = []
        seen = set()
        for run_id in run_ids:
            for reflection in self.runtime.list_reflections(run_id):
                if reflection.reflection_id in seen:
                    continue
                seen.add(reflection.reflection_id)
                reflections.append(reflection.to_dict())
        return reflections

    def _prior_assumptions(self, prior_artifacts) -> list:
        assumptions = []
        seen_plans = set()
        for artifact in prior_artifacts:
            metadata = artifact.get("metadata")
            if not isinstance(metadata, dict):
                continue
            plan_id = metadata.get("plan_id")
            run_id = metadata.get("run_id")
            if not isinstance(plan_id, str) or not plan_id.strip():
                continue
            if plan_id in seen_plans:
                continue
            seen_plans.add(plan_id)

            plan = self.runtime.get_plan(plan_id)
            if plan is None:
                continue

            assumptions.append(
                {
                    "run_id": run_id,
                    "plan_id": plan_id,
                    "assumptions": list(plan.assumptions),
                }
            )
        return assumptions
