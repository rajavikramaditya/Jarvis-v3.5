# =========================================================
# FILE: core/services/runtime.py
# JARVIS v3.5 - AGENT RUNTIME SKELETON
# =========================================================
#
# CONTRACT:
# - Minimal runtime lifecycle entry point over RuntimeStore
# - No orchestrator, reasoning, planner, tool, verifier, or autonomy integration
# - No user I/O and no import-time filesystem writes
# =========================================================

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
from core.services.runtime_store import RuntimeStore


class AgentRuntime:
    def __init__(self, store: RuntimeStore):
        if not isinstance(store, RuntimeStore):
            raise ValueError("store_must_be_runtime_store")
        self.store = store

    def submit_goal(self, goal: GoalRequest, actor_id: str = "user") -> RunRecord:
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError("actor_id_must_be_text")
        return self.store.create_run(goal)

    def get_run(self, run_id: str) -> RunRecord | None:
        return self.store.get_run(run_id)

    def create_draft_plan(self, run_id: str, plan: PlanRecord) -> PlanRecord:
        if self.store.get_run(run_id) is None:
            raise ValueError("unknown_run_id")
        return self.store.create_plan(run_id, plan)

    def get_plan(self, plan_id: str) -> PlanRecord | None:
        return self.store.get_plan(plan_id)

    def create_task(self, run_id: str, task: TaskRecord) -> TaskRecord:
        if self.store.get_run(run_id) is None:
            raise ValueError("unknown_run_id")
        return self.store.create_task(run_id, task)

    def list_tasks(self, run_id: str) -> list[TaskRecord]:
        return self.store.list_tasks(run_id)

    def create_action(self, task_id: str, action: ActionRecord) -> ActionRecord:
        if self._get_task(task_id) is None:
            raise ValueError("unknown_task_id")
        return self.store.create_action(task_id, action)

    def list_actions(self, task_id: str) -> list[ActionRecord]:
        return self.store.list_actions(task_id)

    def create_verification(
        self,
        result: VerificationResult,
    ) -> VerificationResult:
        return self.store.create_verification(result)

    def get_verification(self, verification_id: str) -> VerificationResult | None:
        return self.store.get_verification(verification_id)

    def list_verifications(
        self,
        subject_kind: str,
        subject_id: str,
    ) -> list[VerificationResult]:
        return self.store.list_verifications(subject_kind, subject_id)

    def create_artifact(self, artifact: ArtifactRecord) -> ArtifactRecord:
        return self.store.create_artifact(artifact)

    def get_artifact(self, artifact_id: str) -> ArtifactRecord | None:
        return self.store.get_artifact(artifact_id)

    def link_artifact(self, link: ArtifactLink) -> ArtifactLink:
        return self.store.link_artifact(link)

    def list_artifact_links(
        self,
        parent_id: str | None = None,
        child_id: str | None = None,
    ) -> list[ArtifactLink]:
        return self.store.list_artifact_links(parent_id, child_id)

    def create_artifact_manifest(
        self,
        manifest: ArtifactManifest,
    ) -> ArtifactManifest:
        return self.store.create_artifact_manifest(manifest)

    def get_artifact_manifest(self, manifest_id: str) -> ArtifactManifest | None:
        return self.store.get_artifact_manifest(manifest_id)

    def create_reflection(self, reflection: ReflectionRecord) -> ReflectionRecord:
        return self.store.create_reflection(reflection)

    def get_reflection(self, reflection_id: str) -> ReflectionRecord | None:
        return self.store.get_reflection(reflection_id)

    def list_reflections(self, run_id: str) -> list[ReflectionRecord]:
        return self.store.list_reflections(run_id)

    def transition_run(self, run_id: str, new_status: str) -> RunRecord:
        return self.store.transition_run(run_id, new_status)

    def transition_plan(self, plan_id: str, new_status: str) -> PlanRecord:
        return self.store.transition_plan(plan_id, new_status)

    def transition_task(self, task_id: str, new_status: str) -> TaskRecord:
        return self.store.transition_task(task_id, new_status)

    def transition_action(self, action_id: str, new_status: str) -> ActionRecord:
        return self.store.transition_action(action_id, new_status)

    def pause_run(self, run_id: str) -> RunRecord:
        return self.store.pause_run(run_id)

    def resume_run(self, run_id: str) -> RunRecord:
        return self.store.resume_run(run_id)

    def cancel_run(self, run_id: str) -> RunRecord:
        return self.store.cancel_run(run_id)

    def pause_plan(self, plan_id: str) -> PlanRecord:
        return self.store.pause_plan(plan_id)

    def resume_plan(self, plan_id: str) -> PlanRecord:
        return self.store.resume_plan(plan_id)

    def cancel_plan(self, plan_id: str) -> PlanRecord:
        return self.store.cancel_plan(plan_id)

    def pause_task(self, task_id: str) -> TaskRecord:
        return self.store.pause_task(task_id)

    def resume_task(self, task_id: str) -> TaskRecord:
        return self.store.resume_task(task_id)

    def cancel_task(self, task_id: str) -> TaskRecord:
        return self.store.cancel_task(task_id)

    def _get_task(self, task_id: str) -> TaskRecord | None:
        for run in self.store._read_state()["runs"]:
            for task in self.store.list_tasks(run["run_id"]):
                if task.task_id == task_id:
                    return task
        return None
