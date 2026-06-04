# =========================================================
# FILE: core/services/runtime_store.py
# JARVIS v3.5 - RUNTIME LIFECYCLE STORE SKELETON
# =========================================================
#
# CONTRACT:
# - Durable local persistence boundary for runtime lifecycle records
# - No orchestrator, planner, tool, verifier, or autonomy integration
# - No database, migrations, user I/O, or import-time filesystem writes
# =========================================================

import json
from pathlib import Path

from core.contracts.artifacts import ArtifactLink, ArtifactManifest, ArtifactRecord
from core.contracts.runtime import (
    ActionRecord,
    GoalRequest,
    PlanRecord,
    ReflectionRecord,
    RunRecord,
    TaskRecord,
    VerificationResult,
)


class RuntimeStore:
    def __init__(self, path):
        self.path = Path(path)

    def create_run(self, goal: GoalRequest) -> RunRecord:
        if not isinstance(goal, GoalRequest):
            raise ValueError("goal_must_be_goal_request")

        run = RunRecord(
            run_id=goal.goal_id,
            title=goal.title,
            objective=goal.objective,
            status="pending",
        )
        state = self._read_state()
        state["runs"].append(run.to_dict())
        self._write_state(state)
        return run

    def get_run(self, run_id: str) -> RunRecord | None:
        for record in self._read_state()["runs"]:
            if record["run_id"] == run_id:
                return RunRecord.from_dict(record)
        return None

    def create_plan(self, run_id: str, plan: PlanRecord) -> PlanRecord:
        if not isinstance(plan, PlanRecord):
            raise ValueError("plan_must_be_plan_record")
        if plan.run_id != run_id:
            raise ValueError("plan_run_id_mismatch")

        state = self._read_state()
        state["plans"].append(plan.to_dict())
        self._write_state(state)
        return plan

    def get_plan(self, plan_id: str) -> PlanRecord | None:
        for record in self._read_state()["plans"]:
            if record["plan_id"] == plan_id:
                return PlanRecord.from_dict(record)
        return None

    def create_task(self, run_id: str, task: TaskRecord) -> TaskRecord:
        if not isinstance(task, TaskRecord):
            raise ValueError("task_must_be_task_record")
        if task.run_id != run_id:
            raise ValueError("task_run_id_mismatch")

        state = self._read_state()
        state["tasks"].append(task.to_dict())
        self._write_state(state)
        return task

    def list_tasks(self, run_id: str) -> list[TaskRecord]:
        return [
            TaskRecord.from_dict(record)
            for record in self._read_state()["tasks"]
            if record["run_id"] == run_id
        ]

    def create_action(self, task_id: str, action: ActionRecord) -> ActionRecord:
        if not isinstance(action, ActionRecord):
            raise ValueError("action_must_be_action_record")
        if action.task_id != task_id:
            raise ValueError("action_task_id_mismatch")

        state = self._read_state()
        state["actions"].append(action.to_dict())
        self._write_state(state)
        return action

    def list_actions(self, task_id: str) -> list[ActionRecord]:
        return [
            ActionRecord.from_dict(record)
            for record in self._read_state()["actions"]
            if record["task_id"] == task_id
        ]

    def create_verification(self, result: VerificationResult) -> VerificationResult:
        if not isinstance(result, VerificationResult):
            raise ValueError("result_must_be_verification_result")

        state = self._read_state()
        state["verifications"].append(result.to_dict())
        self._write_state(state)
        return result

    def get_verification(self, verification_id: str) -> VerificationResult | None:
        for record in self._read_state()["verifications"]:
            if record["verification_id"] == verification_id:
                return VerificationResult.from_dict(record)
        return None

    def list_verifications(
        self,
        subject_kind: str,
        subject_id: str,
    ) -> list[VerificationResult]:
        return [
            VerificationResult.from_dict(record)
            for record in self._read_state()["verifications"]
            if record["subject_kind"] == subject_kind
            and record["subject_id"] == subject_id
        ]

    def create_artifact(self, artifact: ArtifactRecord) -> ArtifactRecord:
        if not isinstance(artifact, ArtifactRecord):
            raise ValueError("artifact_must_be_artifact_record")

        state = self._read_state()
        state["artifacts"].append(artifact.to_dict())
        self._write_state(state)
        return artifact

    def get_artifact(self, artifact_id: str) -> ArtifactRecord | None:
        for record in self._read_state()["artifacts"]:
            if record["artifact_id"] == artifact_id:
                return ArtifactRecord.from_dict(record)
        return None

    def link_artifact(self, link: ArtifactLink) -> ArtifactLink:
        if not isinstance(link, ArtifactLink):
            raise ValueError("link_must_be_artifact_link")

        state = self._read_state()
        state["artifact_links"].append(link.to_dict())
        self._write_state(state)
        return link

    def list_artifact_links(
        self,
        parent_id: str | None = None,
        child_id: str | None = None,
    ) -> list[ArtifactLink]:
        return [
            ArtifactLink.from_dict(record)
            for record in self._read_state()["artifact_links"]
            if (parent_id is None or record["parent_id"] == parent_id)
            and (child_id is None or record["child_id"] == child_id)
        ]

    def create_artifact_manifest(
        self,
        manifest: ArtifactManifest,
    ) -> ArtifactManifest:
        if not isinstance(manifest, ArtifactManifest):
            raise ValueError("manifest_must_be_artifact_manifest")

        state = self._read_state()
        state["artifact_manifests"].append(manifest.to_dict())
        self._write_state(state)
        return manifest

    def get_artifact_manifest(self, manifest_id: str) -> ArtifactManifest | None:
        for record in self._read_state()["artifact_manifests"]:
            if record["manifest_id"] == manifest_id:
                return ArtifactManifest.from_dict(record)
        return None

    def create_reflection(self, reflection: ReflectionRecord) -> ReflectionRecord:
        if not isinstance(reflection, ReflectionRecord):
            raise ValueError("reflection_must_be_reflection_record")

        state = self._read_state()
        state["reflections"].append(reflection.to_dict())
        self._write_state(state)
        return reflection

    def get_reflection(self, reflection_id: str) -> ReflectionRecord | None:
        for record in self._read_state()["reflections"]:
            if record["reflection_id"] == reflection_id:
                return ReflectionRecord.from_dict(record)
        return None

    def list_reflections(self, run_id: str) -> list[ReflectionRecord]:
        return [
            ReflectionRecord.from_dict(record)
            for record in self._read_state()["reflections"]
            if record["run_id"] == run_id
        ]

    def _read_state(self):
        if not self.path.exists():
            return self._empty_state()

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, dict):
            raise ValueError("runtime_store_state_must_be_dict")

        state = self._empty_state()
        for key in state:
            records = payload.get(key, [])
            if not isinstance(records, list):
                raise ValueError(f"{key}_must_be_list")
            state[key] = [dict(record) for record in records]

        return state

    def _write_state(self, state):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")

    def _empty_state(self):
        return {
            "runs": [],
            "plans": [],
            "tasks": [],
            "actions": [],
            "verifications": [],
            "artifacts": [],
            "artifact_links": [],
            "artifact_manifests": [],
            "reflections": [],
        }
