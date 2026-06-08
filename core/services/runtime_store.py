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
from datetime import datetime, timezone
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
from core.storage.runtime_event_log import RuntimeEventLog
from core.storage.runtime_store_migrations import migrate_state
from core.storage.runtime_store_schema import empty_state, record_counts


RUN_TRANSITIONS = {
    "pending": {"planning", "cancelled"},
    "planning": {"running", "cancelled"},
    "running": {"blocked", "completed", "failed", "cancelled"},
    "blocked": {"running", "cancelled"},
}

PLAN_TRANSITIONS = {
    "draft": {"ready", "cancelled"},
    "ready": {"active", "cancelled"},
    "active": {"blocked", "completed", "failed", "cancelled"},
    "blocked": {"active", "cancelled"},
}

TASK_TRANSITIONS = {
    "pending": {"ready", "cancelled"},
    "ready": {"in_progress", "cancelled"},
    "in_progress": {"blocked", "completed", "failed", "cancelled"},
    "blocked": {"in_progress", "cancelled"},
}

ACTION_TRANSITIONS = {
    "proposed": {"approved", "rejected", "cancelled"},
    "approved": {"running", "cancelled"},
    "running": {"completed", "failed", "cancelled"},
}


class RuntimeStore:
    def __init__(self, path, event_log: RuntimeEventLog | None = None):
        if event_log is not None and not isinstance(event_log, RuntimeEventLog):
            raise ValueError("event_log_must_be_runtime_event_log")
        self.path = Path(path)
        self.event_log = event_log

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

    def transition_run(self, run_id: str, new_status: str) -> RunRecord:
        return self._transition_record(
            collection_name="runs",
            id_field="run_id",
            record_id=run_id,
            new_status=new_status,
            transitions=RUN_TRANSITIONS,
            unknown_error="unknown_run_id",
            record_factory=RunRecord.from_dict,
            update_timestamp=True,
        )

    def transition_plan(self, plan_id: str, new_status: str) -> PlanRecord:
        return self._transition_record(
            collection_name="plans",
            id_field="plan_id",
            record_id=plan_id,
            new_status=new_status,
            transitions=PLAN_TRANSITIONS,
            unknown_error="unknown_plan_id",
            record_factory=PlanRecord.from_dict,
        )

    def transition_task(self, task_id: str, new_status: str) -> TaskRecord:
        return self._transition_record(
            collection_name="tasks",
            id_field="task_id",
            record_id=task_id,
            new_status=new_status,
            transitions=TASK_TRANSITIONS,
            unknown_error="unknown_task_id",
            record_factory=TaskRecord.from_dict,
        )

    def transition_action(self, action_id: str, new_status: str) -> ActionRecord:
        return self._transition_record(
            collection_name="actions",
            id_field="action_id",
            record_id=action_id,
            new_status=new_status,
            transitions=ACTION_TRANSITIONS,
            unknown_error="unknown_action_id",
            record_factory=ActionRecord.from_dict,
        )

    def pause_run(self, run_id: str) -> RunRecord:
        return self.transition_run(run_id, "blocked")

    def resume_run(self, run_id: str) -> RunRecord:
        return self.transition_run(run_id, "running")

    def cancel_run(self, run_id: str) -> RunRecord:
        return self.transition_run(run_id, "cancelled")

    def pause_plan(self, plan_id: str) -> PlanRecord:
        return self.transition_plan(plan_id, "blocked")

    def resume_plan(self, plan_id: str) -> PlanRecord:
        return self.transition_plan(plan_id, "active")

    def cancel_plan(self, plan_id: str) -> PlanRecord:
        return self.transition_plan(plan_id, "cancelled")

    def pause_task(self, task_id: str) -> TaskRecord:
        return self.transition_task(task_id, "blocked")

    def resume_task(self, task_id: str) -> TaskRecord:
        return self.transition_task(task_id, "in_progress")

    def cancel_task(self, task_id: str) -> TaskRecord:
        return self.transition_task(task_id, "cancelled")

    def _read_state(self):
        if not self.path.exists():
            return self._empty_state()

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, dict):
            raise ValueError("runtime_store_state_must_be_dict")

        state, migrated = migrate_state(payload)
        if migrated:
            self._write_state(state, event_type="schema_migrated")

        return state

    def _write_state(self, state, *, event_type="state_persisted"):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        self._append_event(state, event_type=event_type)

    def _empty_state(self):
        return empty_state()

    def _append_event(self, state, *, event_type):
        if self.event_log is None:
            return
        self.event_log.append(
            {
                "event_type": event_type,
                "schema_version": state.get("schema_version"),
                "storage_backend": state.get("storage_backend"),
                "record_counts": record_counts(state),
            },
        )

    def _transition_record(
        self,
        collection_name,
        id_field,
        record_id,
        new_status,
        transitions,
        unknown_error,
        record_factory,
        update_timestamp=False,
    ):
        state = self._read_state()

        for index, record in enumerate(state[collection_name]):
            if record[id_field] != record_id:
                continue

            allowed_statuses = transitions.get(record["status"], set())
            if new_status not in allowed_statuses:
                raise ValueError("invalid_status_transition")

            updated = dict(record)
            updated["status"] = new_status

            if update_timestamp:
                updated["updated_at"] = datetime.now(timezone.utc).isoformat()

            state[collection_name][index] = updated
            self._write_state(state)
            return record_factory(updated)

        raise ValueError(unknown_error)
