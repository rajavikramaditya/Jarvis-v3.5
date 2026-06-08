# =========================================================
# FILE: core/services/runtime_goal_artifact_harness.py
# JARVIS v3.5 - RUNTIME GOAL ARTIFACT HARNESS
# =========================================================
#
# DEPRECATED (Phase 09): Superseded by runtime_outcome_harness.run_goal_outcome().
# Partial persistence only; no memory ingest or reflection. Do not use for new work.
#
# CONTRACT:
# - Composition-only: RuntimeSubmissionHarness -> persisted RunRecord ->
#   GoalArtifactRuntimeAdapter -> verified artifact
# - No plan/task/action persistence, run completion claims, or runtime mutation
#   beyond normal goal submission
# =========================================================

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.goal_artifact_runtime_adapter import GoalArtifactRuntimeAdapter
from core.services.runtime_link import (
    RuntimeLinkConfig,
    RuntimeSubmissionHarness,
    create_runtime_store,
    validate_runtime_link_config,
)


class RuntimeGoalArtifactHarness:
    SERVICE_NAME = "runtime_goal_artifact_harness"

    def __init__(
        self,
        submission_harness: RuntimeSubmissionHarness | None = None,
        artifact_adapter: GoalArtifactRuntimeAdapter | None = None,
    ):
        if submission_harness is not None and not isinstance(
            submission_harness,
            RuntimeSubmissionHarness,
        ):
            raise ValueError("submission_harness_must_be_runtime_submission_harness")
        if artifact_adapter is not None and not isinstance(
            artifact_adapter,
            GoalArtifactRuntimeAdapter,
        ):
            raise ValueError("artifact_adapter_must_be_goal_artifact_runtime_adapter")

        self.submission_harness = submission_harness or RuntimeSubmissionHarness()
        self.artifact_adapter = artifact_adapter or GoalArtifactRuntimeAdapter()

    def run(self, config, goal, base_dir, *, allow_deprecated: bool = False) -> dict:
        from core.services.legacy_runtime_retirement import block_deprecated_runtime

        block_deprecated_runtime(
            "RuntimeGoalArtifactHarness.run()",
            allow_deprecated=allow_deprecated,
        )

        validate_runtime_link_config(config)

        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        goal_request, metadata_path = self._resolve_goal(goal)
        self._ensure_goal_metadata(goal_request, metadata_path)

        runtime_submission = self.submission_harness.submit_goal(config, goal_request)

        persisted_run = create_runtime_store(config).get_run(runtime_submission["run_id"])
        if persisted_run is None:
            raise ValueError("persisted_run_missing")

        run_for_adapter = self._run_with_metadata(persisted_run, metadata_path)
        artifact_result = self.artifact_adapter.run(run_for_adapter, base_dir)

        return {
            "service": self.SERVICE_NAME,
            "run_id": runtime_submission["run_id"],
            "goal_id": goal_request.goal_id,
            "runtime_submission": runtime_submission,
            "artifact_result": artifact_result,
            "executed": artifact_result["executed"],
            "verified": artifact_result["verified"],
        }

    def _resolve_goal(self, goal) -> tuple[GoalRequest, str]:
        if isinstance(goal, GoalRequest):
            goal_request = goal
            metadata_path = self._extract_metadata_path(goal_request)
            return goal_request, metadata_path

        if isinstance(goal, dict):
            return self._goal_from_dict(goal)

        raise ValueError("goal_must_be_goal_request_or_dict")

    def _goal_from_dict(self, payload: dict) -> tuple[GoalRequest, str]:
        metadata = payload.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            raise ValueError("metadata_must_be_dict")

        metadata_path = self._extract_path_from_metadata(metadata)

        goal_payload = {
            key: value
            for key, value in payload.items()
            if key != "metadata"
        }
        goal_request = GoalRequest.from_dict(goal_payload)
        object.__setattr__(goal_request, "metadata", dict(metadata))
        return goal_request, metadata_path

    def _extract_metadata_path(self, goal: GoalRequest) -> str:
        metadata = getattr(goal, "metadata", None)
        return self._extract_path_from_metadata(metadata)

    def _extract_path_from_metadata(self, metadata) -> str:
        if metadata is None:
            raise ValueError("metadata_path_required")

        path = metadata.get("path")
        if path is None:
            raise ValueError("metadata_path_required")

        if not isinstance(path, str):
            raise ValueError("metadata_path_must_be_text")

        return path.strip()

    def _ensure_goal_metadata(self, goal: GoalRequest, metadata_path: str) -> None:
        metadata = getattr(goal, "metadata", None)
        if metadata is None:
            object.__setattr__(goal, "metadata", {"path": metadata_path})
            return

        if not isinstance(metadata, dict):
            raise ValueError("metadata_must_be_dict")

        if "path" not in metadata:
            metadata = dict(metadata)
            metadata["path"] = metadata_path
            object.__setattr__(goal, "metadata", metadata)

    def _run_with_metadata(self, run: RunRecord, metadata_path: str) -> RunRecord:
        object.__setattr__(run, "metadata", {"path": metadata_path})
        return run
