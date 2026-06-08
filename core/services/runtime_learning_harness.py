# =========================================================
# FILE: core/services/runtime_learning_harness.py
# JARVIS v3.5 - RUNTIME LEARNING HARNESS (Phase 11)
# =========================================================
#
# CONTRACT:
# - Process terminal runs (success or failure):
#     memory ingest -> reflection/lesson -> replay case -> correction record.
# - Success path also registers artifact recall.
# - Failures create lesson + correction; never masked as success.
# - No modifications to RuntimeStore/AgentRuntime or any frozen module.
# =========================================================

from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_correction_service import RuntimeCorrectionService
from core.services.runtime_memory_ingest import RuntimeMemoryIngestService
from core.services.runtime_reflection_service import RuntimeReflectionService
from core.services.runtime_replay_case_service import RuntimeReplayCaseService
from core.services.runtime_skill_candidate_service import RuntimeSkillCandidateService


class RuntimeLearningHarness:
    SERVICE_NAME = "runtime_learning_harness"

    def __init__(
        self,
        runtime: AgentRuntime,
        memory_service: MemoryService,
        ingest_service: RuntimeMemoryIngestService | None = None,
        recall_service: ArtifactRecallService | None = None,
        reflection_service: RuntimeReflectionService | None = None,
        replay_service: RuntimeReplayCaseService | None = None,
        correction_service: RuntimeCorrectionService | None = None,
        skill_candidate_service: RuntimeSkillCandidateService | None = None,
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
        if replay_service is not None and not isinstance(
            replay_service,
            RuntimeReplayCaseService,
        ):
            raise ValueError("replay_service_must_be_runtime_replay_case_service")
        if correction_service is not None and not isinstance(
            correction_service,
            RuntimeCorrectionService,
        ):
            raise ValueError("correction_service_must_be_runtime_correction_service")
        if skill_candidate_service is not None and not isinstance(
            skill_candidate_service,
            RuntimeSkillCandidateService,
        ):
            raise ValueError(
                "skill_candidate_service_must_be_runtime_skill_candidate_service",
            )

        self.runtime = runtime
        self.memory_service = memory_service
        self.ingest_service = ingest_service or RuntimeMemoryIngestService(
            memory_service,
        )
        self.recall_service = recall_service or ArtifactRecallService(memory_service)
        self.reflection_service = reflection_service or RuntimeReflectionService(
            runtime,
        )
        self.replay_service = replay_service or RuntimeReplayCaseService(memory_service)
        self.correction_service = correction_service or RuntimeCorrectionService(
            memory_service,
        )
        self.skill_candidate_service = skill_candidate_service or RuntimeSkillCandidateService(
            memory_service,
            self.recall_service,
        )

    def process(self, orchestrator_result) -> dict:
        if not isinstance(orchestrator_result, dict):
            raise ValueError("orchestrator_result_must_be_dict")
        if orchestrator_result.get("completed") is True and orchestrator_result.get(
            "verified",
        ) is True:
            return self._process_success(orchestrator_result)
        run = orchestrator_result.get("run")
        if isinstance(run, dict) and run.get("status") == "failed":
            return self._process_failure(orchestrator_result)
        raise ValueError("run_not_terminal")

    def run(self, orchestrator_result) -> dict:
        """Backward-compatible success-only entry."""
        result = self._validate_completed_verified(orchestrator_result)
        return self._process_success(result)

    def _process_success(self, result: dict) -> dict:
        memory = self.ingest_service.ingest(result)
        goal_input = self._goal_input_from_result(result)
        recall = self.recall_service.recall(goal_input)
        reflection = self.reflection_service.reflect(result)
        replay_case = self.replay_service.generate(result)
        correction = self.correction_service.record_from_run(result, reflection)
        skill_evaluation = self.skill_candidate_service.evaluate_after_success(result)

        return self._learning_result(
            result,
            outcome="success",
            memory_records=memory["memory_records"],
            reflection=reflection.to_dict(),
            recall=recall,
            replay_case=replay_case,
            correction=correction,
            skill_evaluation=skill_evaluation,
        )

    def _process_failure(self, result: dict) -> dict:
        memory = self.ingest_service.ingest(result)
        reflection = self.reflection_service.reflect(result)
        replay_case = self.replay_service.generate(result)
        correction = self.correction_service.record_from_run(result, reflection)

        return self._learning_result(
            result,
            outcome="failure",
            memory_records=memory["memory_records"],
            reflection=reflection.to_dict(),
            recall={"count": 0, "matched_runs": [], "matched_artifacts": []},
            replay_case=replay_case,
            correction=correction,
        )

    def _learning_result(
        self,
        result,
        *,
        outcome,
        memory_records,
        reflection,
        recall,
        replay_case,
        correction,
        skill_evaluation=None,
    ) -> dict:
        learning_records = {
            "memory_ids": [record.get("memory_id") for record in memory_records],
            "reflection_id": reflection.get("reflection_id"),
            "replay_case_id": replay_case.get("replay_case_id"),
            "correction_id": correction.get("correction_id"),
        }
        if isinstance(skill_evaluation, dict):
            candidate = skill_evaluation.get("skill_candidate")
            if isinstance(candidate, dict):
                learning_records["skill_candidate_id"] = candidate.get("skill_id")
        return {
            "service": self.SERVICE_NAME,
            "outcome": outcome,
            "run": result["run"],
            "artifact": result.get("artifact"),
            "memory_records": memory_records,
            "reflection": reflection,
            "recall": recall,
            "replay_case": replay_case,
            "correction": correction,
            "skill_evaluation": skill_evaluation,
            "learning_records": learning_records,
        }

    def _validate_completed_verified(self, orchestrator_result) -> dict:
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
