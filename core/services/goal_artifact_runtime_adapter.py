# =========================================================
# FILE: core/services/goal_artifact_runtime_adapter.py
# JARVIS v3.5 - GOAL ARTIFACT RUNTIME ADAPTER
# =========================================================
#
# CONTRACT:
# - Bridge runtime-level GoalRequest / RunRecord subjects to GoalArtifactHarness
# - Path required from subject metadata only; no store/runtime/orchestrator integration
# - No persistence, runtime mutation, or fake success claims
# =========================================================

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.goal_artifact_harness import GoalArtifactHarness


class GoalArtifactRuntimeAdapter:
    SERVICE_NAME = "goal_artifact_runtime_adapter"

    def __init__(self, harness: GoalArtifactHarness | None = None):
        if harness is not None and not isinstance(harness, GoalArtifactHarness):
            raise ValueError("harness_must_be_goal_artifact_harness")
        self.harness = harness or GoalArtifactHarness()

    def run(self, subject, base_dir) -> dict:
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        normalized = self._normalize_subject(subject)
        path = self._extract_path(normalized["metadata"])
        goal_input = {
            "goal": normalized["goal"],
            "path": path,
        }

        harness_result = self.harness.run(goal_input, base_dir)

        return {
            "service": self.SERVICE_NAME,
            "run_id": normalized["run_id"],
            "goal_id": normalized["goal_id"],
            "artifact": harness_result["artifact"],
            "executed": harness_result["executed"],
            "verified": harness_result["verified"],
        }

    def _normalize_subject(self, subject) -> dict:
        if isinstance(subject, GoalRequest):
            return self._normalize_goal_request(subject)

        if isinstance(subject, RunRecord):
            return self._normalize_run_record(subject)

        if isinstance(subject, dict):
            return self._normalize_dict_subject(subject)

        raise ValueError("subject_must_be_goal_request_run_record_or_dict")

    def _normalize_goal_request(self, goal: GoalRequest) -> dict:
        return {
            "goal_id": goal.goal_id,
            "run_id": None,
            "goal": goal.objective,
            "metadata": self._metadata_from_subject(goal),
        }

    def _normalize_run_record(self, run: RunRecord) -> dict:
        return {
            "goal_id": None,
            "run_id": run.run_id,
            "goal": run.objective,
            "metadata": self._metadata_from_subject(run),
        }

    def _normalize_dict_subject(self, payload: dict) -> dict:
        metadata = payload.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            raise ValueError("metadata_must_be_dict")

        objective = payload.get("objective")
        if objective is None or not str(objective).strip():
            raise ValueError("objective_required")

        if "run_id" in payload and "status" in payload:
            run_id = payload.get("run_id")
            if run_id is None or not str(run_id).strip():
                raise ValueError("run_id_required")

            return {
                "goal_id": None,
                "run_id": str(run_id).strip(),
                "goal": str(objective).strip(),
                "metadata": dict(metadata) if metadata is not None else None,
            }

        if "goal_id" in payload or (
            "title" in payload and "constraints" in payload
        ):
            goal_id = payload.get("goal_id")
            return {
                "goal_id": str(goal_id).strip() if goal_id else None,
                "run_id": None,
                "goal": str(objective).strip(),
                "metadata": dict(metadata) if metadata is not None else None,
            }

        raise ValueError("subject_dict_must_match_goal_request_or_run_record")

    def _metadata_from_subject(self, subject) -> dict | None:
        metadata = getattr(subject, "metadata", None)
        if metadata is None:
            return None
        if not isinstance(metadata, dict):
            raise ValueError("metadata_must_be_dict")
        return dict(metadata)

    def _extract_path(self, metadata) -> str:
        if metadata is None:
            raise ValueError("metadata_path_required")

        path = metadata.get("path")
        if path is None:
            raise ValueError("metadata_path_required")

        if not isinstance(path, str):
            raise ValueError("metadata_path_must_be_text")

        return path.strip()
