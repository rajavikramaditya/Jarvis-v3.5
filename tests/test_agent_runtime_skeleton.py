import json
import tempfile
import unittest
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
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore


class AgentRuntimeSkeletonTests(unittest.TestCase):
    def test_submit_goal_returns_run_record(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())

            self.assertIsInstance(run, RunRecord)
            self.assertEqual(run.status, "pending")
            self.assertEqual(run.title, "Build lifecycle")

    def test_returned_run_can_be_loaded_from_runtime_store(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())

            restored = context["store"].get_run(run.run_id)

            self.assertEqual(restored.to_dict(), run.to_dict())

    def test_new_runtime_store_instance_can_read_run(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            run = runtime.submit_goal(self._goal())

            restored = RuntimeStore(path).get_run(run.run_id)

            self.assertEqual(restored.to_dict(), run.to_dict())

    def test_submit_goal_does_not_create_plan_task_or_action_records(self):
        with self._workspace() as context:
            context["runtime"].submit_goal(self._goal())

            payload = json.loads(context["path"].read_text(encoding="utf-8"))

            self.assertEqual(payload["plans"], [])
            self.assertEqual(payload["tasks"], [])
            self.assertEqual(payload["actions"], [])

    def test_get_run_returns_none_for_unknown_run(self):
        with self._workspace() as context:
            self.assertIsNone(context["runtime"].get_run("missing-run"))

    def test_invalid_actor_id_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError):
                context["runtime"].submit_goal(self._goal(), actor_id="")

    def test_create_draft_plan_persists_plan_for_existing_run(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            plan = self._plan(run.run_id)

            created = context["runtime"].create_draft_plan(run.run_id, plan)

            self.assertEqual(created.to_dict(), plan.to_dict())
            self.assertEqual(
                context["store"].get_plan(plan.plan_id).to_dict(),
                plan.to_dict(),
            )

    def test_get_plan_returns_persisted_plan(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            plan = context["runtime"].create_draft_plan(
                run.run_id,
                self._plan(run.run_id),
            )

            restored = context["runtime"].get_plan(plan.plan_id)

            self.assertEqual(restored.to_dict(), plan.to_dict())

    def test_new_runtime_store_instance_can_read_persisted_plan(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            run = runtime.submit_goal(self._goal())
            plan = runtime.create_draft_plan(run.run_id, self._plan(run.run_id))

            restored = RuntimeStore(path).get_plan(plan.plan_id)

            self.assertEqual(restored.to_dict(), plan.to_dict())

    def test_create_draft_plan_rejects_unknown_run_id(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["runtime"].create_draft_plan(
                    "missing-run",
                    self._plan("missing-run"),
                )

            self.assertEqual(str(error.exception), "unknown_run_id")

    def test_create_draft_plan_does_not_create_task_or_action_records(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            context["runtime"].create_draft_plan(run.run_id, self._plan(run.run_id))

            payload = json.loads(context["path"].read_text(encoding="utf-8"))

            self.assertEqual(len(payload["plans"]), 1)
            self.assertEqual(payload["tasks"], [])
            self.assertEqual(payload["actions"], [])

    def test_create_task_persists_task_for_existing_run(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            task = self._task(run.run_id)

            created = context["runtime"].create_task(run.run_id, task)

            self.assertEqual(created.to_dict(), task.to_dict())
            self.assertEqual(
                [item.to_dict() for item in context["store"].list_tasks(run.run_id)],
                [task.to_dict()],
            )

    def test_list_tasks_returns_tasks_for_run_id(self):
        with self._workspace() as context:
            first_run = context["runtime"].submit_goal(self._goal())
            second_run = context["runtime"].submit_goal(self._goal())
            first_task = self._task(first_run.run_id, "First task")
            second_task = self._task(second_run.run_id, "Second task")

            context["runtime"].create_task(first_run.run_id, first_task)
            context["runtime"].create_task(second_run.run_id, second_task)

            tasks = context["runtime"].list_tasks(first_run.run_id)

            self.assertEqual([item.to_dict() for item in tasks], [first_task.to_dict()])

    def test_new_runtime_store_instance_can_read_persisted_tasks(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            run = runtime.submit_goal(self._goal())
            task = runtime.create_task(run.run_id, self._task(run.run_id))

            restored = RuntimeStore(path).list_tasks(run.run_id)

            self.assertEqual([item.to_dict() for item in restored], [task.to_dict()])

    def test_create_task_rejects_unknown_run_id(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["runtime"].create_task(
                    "missing-run",
                    self._task("missing-run"),
                )

            self.assertEqual(str(error.exception), "unknown_run_id")

    def test_create_task_does_not_create_action_records(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            context["runtime"].create_task(run.run_id, self._task(run.run_id))

            payload = json.loads(context["path"].read_text(encoding="utf-8"))

            self.assertEqual(len(payload["tasks"]), 1)
            self.assertEqual(payload["actions"], [])

    def test_create_action_persists_action_for_existing_task(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = self._action(task.task_id)

            created = context["runtime"].create_action(task.task_id, action)

            self.assertEqual(created.to_dict(), action.to_dict())
            self.assertEqual(
                [item.to_dict() for item in context["store"].list_actions(task.task_id)],
                [action.to_dict()],
            )

    def test_list_actions_returns_actions_for_task_id(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            first_task = context["runtime"].create_task(
                run.run_id,
                self._task(run.run_id, "First task"),
            )
            second_task = context["runtime"].create_task(
                run.run_id,
                self._task(run.run_id, "Second task"),
            )
            first_action = self._action(first_task.task_id, "inspect")
            second_action = self._action(second_task.task_id, "inspect-other")

            context["runtime"].create_action(first_task.task_id, first_action)
            context["runtime"].create_action(second_task.task_id, second_action)

            actions = context["runtime"].list_actions(first_task.task_id)

            self.assertEqual(
                [item.to_dict() for item in actions],
                [first_action.to_dict()],
            )

    def test_new_runtime_store_instance_can_read_persisted_actions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            run = runtime.submit_goal(self._goal())
            task = runtime.create_task(run.run_id, self._task(run.run_id))
            action = runtime.create_action(task.task_id, self._action(task.task_id))

            restored = RuntimeStore(path).list_actions(task.task_id)

            self.assertEqual([item.to_dict() for item in restored], [action.to_dict()])

    def test_create_action_rejects_unknown_task_id(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["runtime"].create_action(
                    "missing-task",
                    self._action("missing-task"),
                )

            self.assertEqual(str(error.exception), "unknown_task_id")

    def test_create_action_does_not_execute_tools(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = context["runtime"].create_action(
                task.task_id,
                self._action(task.task_id, "tool_call"),
            )

            payload = json.loads(context["path"].read_text(encoding="utf-8"))

            self.assertEqual(len(payload["actions"]), 1)
            self.assertEqual(payload["actions"][0], action.to_dict())
            self.assertEqual(action.status, "proposed")

    def test_create_verification_persists_result(self):
        with self._workspace() as context:
            result = self._verification("action", "action-1")

            created = context["runtime"].create_verification(result)

            self.assertEqual(created.to_dict(), result.to_dict())
            self.assertEqual(
                context["store"]
                .get_verification(result.verification_id)
                .to_dict(),
                result.to_dict(),
            )

    def test_create_verification_preserves_evidence_fields(self):
        with self._workspace() as context:
            result = self._verification("action", "action-1")

            context["runtime"].create_verification(result)
            restored = context["runtime"].get_verification(result.verification_id)

            self.assertEqual(restored.evidence_ids, ["evidence-1"])
            self.assertEqual(restored.artifact_ids, ["artifact-1"])
            self.assertEqual(restored.source_ids, ["source-1"])

    def test_get_verification_returns_persisted_result(self):
        with self._workspace() as context:
            result = context["runtime"].create_verification(
                self._verification("action", "action-1"),
            )

            restored = context["runtime"].get_verification(result.verification_id)

            self.assertEqual(restored.to_dict(), result.to_dict())

    def test_list_verifications_returns_matching_subject_results(self):
        with self._workspace() as context:
            first = self._verification("action", "action-1")
            second = self._verification("action", "action-2")

            context["runtime"].create_verification(first)
            context["runtime"].create_verification(second)

            results = context["runtime"].list_verifications("action", "action-1")

            self.assertEqual([item.to_dict() for item in results], [first.to_dict()])

    def test_new_runtime_store_instance_can_read_persisted_verification(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            result = runtime.create_verification(
                self._verification("action", "action-1"),
            )

            restored = RuntimeStore(path).get_verification(result.verification_id)

            self.assertEqual(restored.to_dict(), result.to_dict())

    def test_new_runtime_store_instance_can_read_persisted_verification_evidence(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            result = runtime.create_verification(
                self._verification("action", "action-1"),
            )

            restored = RuntimeStore(path).get_verification(result.verification_id)

            self.assertEqual(restored.evidence_ids, ["evidence-1"])
            self.assertEqual(restored.artifact_ids, ["artifact-1"])
            self.assertEqual(restored.source_ids, ["source-1"])

    def test_create_verification_does_not_update_action_status(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = context["runtime"].create_action(
                task.task_id,
                self._action(task.task_id),
            )

            context["runtime"].create_verification(
                self._verification("action", action.action_id),
            )

            actions = context["runtime"].list_actions(task.task_id)

            self.assertEqual(actions[0].status, "proposed")

    def test_create_verification_does_not_create_artifacts(self):
        with self._workspace() as context:
            context["runtime"].create_verification(
                self._verification("action", "action-1"),
            )

            payload = json.loads(context["path"].read_text(encoding="utf-8"))

            self.assertEqual(payload["artifacts"], [])
            self.assertEqual(payload["artifact_links"], [])
            self.assertEqual(payload["artifact_manifests"], [])

    def test_create_artifact_persists_record(self):
        with self._workspace() as context:
            artifact = self._artifact("verification-1")

            created = context["runtime"].create_artifact(artifact)

            self.assertEqual(created.to_dict(), artifact.to_dict())
            self.assertEqual(
                context["store"].get_artifact(artifact.artifact_id).to_dict(),
                artifact.to_dict(),
            )

    def test_get_artifact_returns_persisted_record(self):
        with self._workspace() as context:
            artifact = context["runtime"].create_artifact(
                self._artifact("verification-1"),
            )

            restored = context["runtime"].get_artifact(artifact.artifact_id)

            self.assertEqual(restored.to_dict(), artifact.to_dict())

    def test_link_artifact_persists_and_lists_links(self):
        with self._workspace() as context:
            first = ArtifactLink(
                parent_id="verification-1",
                child_id="artifact-1",
                relation="produced",
            )
            second = ArtifactLink(
                parent_id="verification-1",
                child_id="artifact-2",
                relation="produced",
            )

            context["runtime"].link_artifact(first)
            context["runtime"].link_artifact(second)

            links = context["runtime"].list_artifact_links(
                parent_id="verification-1",
                child_id="artifact-1",
            )

            self.assertEqual([item.to_dict() for item in links], [first.to_dict()])

    def test_create_artifact_manifest_persists_manifest(self):
        with self._workspace() as context:
            manifest = self._manifest(["artifact-1"])

            created = context["runtime"].create_artifact_manifest(manifest)
            restored = context["runtime"].get_artifact_manifest(manifest.manifest_id)

            self.assertEqual(created.to_dict(), manifest.to_dict())
            self.assertEqual(restored.to_dict(), manifest.to_dict())

    def test_new_runtime_store_instance_can_read_persisted_artifact_manifest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            artifact = runtime.create_artifact(self._artifact("verification-1"))
            manifest = runtime.create_artifact_manifest(
                self._manifest([artifact.artifact_id]),
            )

            restored_store = RuntimeStore(path)

            self.assertEqual(
                restored_store.get_artifact(artifact.artifact_id).to_dict(),
                artifact.to_dict(),
            )
            self.assertEqual(
                restored_store.get_artifact_manifest(manifest.manifest_id).to_dict(),
                manifest.to_dict(),
            )

    def test_create_artifact_does_not_write_artifact_bytes_or_update_status(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = context["runtime"].create_action(
                task.task_id,
                self._action(task.task_id),
            )
            before_files = self._workspace_files(context["path"].parent)

            context["runtime"].create_artifact(self._artifact(action.action_id))

            after_files = self._workspace_files(context["path"].parent)
            actions = context["runtime"].list_actions(task.task_id)

            self.assertEqual(after_files, before_files)
            self.assertEqual(actions[0].status, "proposed")

    def test_create_reflection_persists_record(self):
        with self._workspace() as context:
            reflection = self._reflection("run-1")

            created = context["runtime"].create_reflection(reflection)

            self.assertEqual(created.to_dict(), reflection.to_dict())
            self.assertEqual(
                context["store"]
                .get_reflection(reflection.reflection_id)
                .to_dict(),
                reflection.to_dict(),
            )

    def test_get_reflection_returns_persisted_record(self):
        with self._workspace() as context:
            reflection = context["runtime"].create_reflection(
                self._reflection("run-1"),
            )

            restored = context["runtime"].get_reflection(reflection.reflection_id)

            self.assertEqual(restored.to_dict(), reflection.to_dict())

    def test_list_reflections_returns_matching_run_records(self):
        with self._workspace() as context:
            first = self._reflection("run-1")
            second = self._reflection("run-2")

            context["runtime"].create_reflection(first)
            context["runtime"].create_reflection(second)

            results = context["runtime"].list_reflections("run-1")

            self.assertEqual([item.to_dict() for item in results], [first.to_dict()])

    def test_new_runtime_store_instance_can_read_persisted_reflection(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            reflection = runtime.create_reflection(self._reflection("run-1"))

            restored = RuntimeStore(path).get_reflection(reflection.reflection_id)

            self.assertEqual(restored.to_dict(), reflection.to_dict())

    def test_create_reflection_does_not_write_memory_or_update_status(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = context["runtime"].create_action(
                task.task_id,
                self._action(task.task_id),
            )
            before_files = self._workspace_files(context["path"].parent)

            context["runtime"].create_reflection(self._reflection(run.run_id))

            after_files = self._workspace_files(context["path"].parent)
            restored_run = context["runtime"].get_run(run.run_id)
            restored_task = context["runtime"].list_tasks(run.run_id)[0]
            restored_action = context["runtime"].list_actions(task.task_id)[0]

            self.assertEqual(after_files, before_files)
            self.assertEqual(restored_run.status, "pending")
            self.assertEqual(restored_task.status, "pending")
            self.assertEqual(restored_action.status, "proposed")

    def test_status_transition_delegates_to_runtime_store(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            plan = context["runtime"].create_draft_plan(
                run.run_id,
                self._plan(run.run_id),
            )
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = context["runtime"].create_action(
                task.task_id,
                self._action(task.task_id),
            )

            transitioned_run = context["runtime"].transition_run(
                run.run_id,
                "planning",
            )
            transitioned_plan = context["runtime"].transition_plan(
                plan.plan_id,
                "ready",
            )
            transitioned_task = context["runtime"].transition_task(
                task.task_id,
                "ready",
            )
            transitioned_action = context["runtime"].transition_action(
                action.action_id,
                "approved",
            )

            self.assertEqual(transitioned_run.status, "planning")
            self.assertEqual(transitioned_plan.status, "ready")
            self.assertEqual(transitioned_task.status, "ready")
            self.assertEqual(transitioned_action.status, "approved")
            self.assertEqual(
                context["store"].get_run(run.run_id).status,
                "planning",
            )
            self.assertEqual(
                context["store"].get_plan(plan.plan_id).status,
                "ready",
            )
            self.assertEqual(
                context["store"].list_tasks(run.run_id)[0].status,
                "ready",
            )
            self.assertEqual(
                context["store"].list_actions(task.task_id)[0].status,
                "approved",
            )

    def test_invalid_runtime_status_transition_is_rejected(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())

            with self.assertRaises(ValueError) as error:
                context["runtime"].transition_run(run.run_id, "completed")

            self.assertEqual(str(error.exception), "invalid_status_transition")

    def test_unknown_runtime_transition_ids_are_rejected(self):
        with self._workspace() as context:
            attempts = [
                (
                    "unknown_run_id",
                    lambda: context["runtime"].transition_run("missing", "planning"),
                ),
                (
                    "unknown_plan_id",
                    lambda: context["runtime"].transition_plan("missing", "ready"),
                ),
                (
                    "unknown_task_id",
                    lambda: context["runtime"].transition_task("missing", "ready"),
                ),
                (
                    "unknown_action_id",
                    lambda: context["runtime"].transition_action(
                        "missing",
                        "approved",
                    ),
                ),
            ]

            for message, attempt in attempts:
                with self.assertRaises(ValueError) as error:
                    attempt()
                self.assertEqual(str(error.exception), message)

    def test_action_transition_does_not_cascade_to_parent_records(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            plan = context["runtime"].create_draft_plan(
                run.run_id,
                self._plan(run.run_id),
            )
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = context["runtime"].create_action(
                task.task_id,
                self._action(task.task_id),
            )

            context["runtime"].transition_action(action.action_id, "approved")

            self.assertEqual(context["runtime"].get_run(run.run_id).status, "pending")
            self.assertEqual(context["runtime"].get_plan(plan.plan_id).status, "draft")
            self.assertEqual(context["runtime"].list_tasks(run.run_id)[0].status, "pending")
            self.assertEqual(
                context["runtime"].list_actions(task.task_id)[0].status,
                "approved",
            )

    def test_pause_resume_cancel_delegates_to_runtime_store(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            plan = context["runtime"].create_draft_plan(
                run.run_id,
                self._plan(run.run_id),
            )
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))
            action = context["runtime"].create_action(
                task.task_id,
                self._action(task.task_id),
            )

            context["runtime"].transition_run(run.run_id, "planning")
            context["runtime"].transition_run(run.run_id, "running")
            context["runtime"].transition_plan(plan.plan_id, "ready")
            context["runtime"].transition_plan(plan.plan_id, "active")
            context["runtime"].transition_task(task.task_id, "ready")
            context["runtime"].transition_task(task.task_id, "in_progress")

            paused_run = context["runtime"].pause_run(run.run_id)
            resumed_run = context["runtime"].resume_run(run.run_id)
            paused_plan = context["runtime"].pause_plan(plan.plan_id)
            resumed_plan = context["runtime"].resume_plan(plan.plan_id)
            paused_task = context["runtime"].pause_task(task.task_id)
            resumed_task = context["runtime"].resume_task(task.task_id)

            self.assertEqual(paused_run.status, "blocked")
            self.assertEqual(resumed_run.status, "running")
            self.assertEqual(paused_plan.status, "blocked")
            self.assertEqual(resumed_plan.status, "active")
            self.assertEqual(paused_task.status, "blocked")
            self.assertEqual(resumed_task.status, "in_progress")
            self.assertEqual(
                context["runtime"].list_actions(task.task_id)[0].to_dict(),
                action.to_dict(),
            )

    def test_cancel_delegates_to_runtime_store(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())
            plan = context["runtime"].create_draft_plan(
                run.run_id,
                self._plan(run.run_id),
            )
            task = context["runtime"].create_task(run.run_id, self._task(run.run_id))

            cancelled_run = context["runtime"].cancel_run(run.run_id)
            cancelled_plan = context["runtime"].cancel_plan(plan.plan_id)
            cancelled_task = context["runtime"].cancel_task(task.task_id)

            self.assertEqual(cancelled_run.status, "cancelled")
            self.assertEqual(cancelled_plan.status, "cancelled")
            self.assertEqual(cancelled_task.status, "cancelled")

    def test_invalid_pause_resume_cancel_is_rejected(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())

            with self.assertRaises(ValueError) as error:
                context["runtime"].pause_run(run.run_id)

            self.assertEqual(str(error.exception), "invalid_status_transition")

    def test_unknown_pause_resume_cancel_ids_are_rejected(self):
        with self._workspace() as context:
            attempts = [
                ("unknown_run_id", lambda: context["runtime"].pause_run("missing")),
                ("unknown_plan_id", lambda: context["runtime"].resume_plan("missing")),
                ("unknown_task_id", lambda: context["runtime"].cancel_task("missing")),
            ]

            for message, attempt in attempts:
                with self.assertRaises(ValueError) as error:
                    attempt()
                self.assertEqual(str(error.exception), message)

    def _workspace(self):
        return _AgentRuntimeWorkspace()

    def _goal(self):
        return GoalRequest(
            title="Build lifecycle",
            objective="Persist a run without planning",
            constraints=["no planner", "no tools"],
            acceptance_criteria=["run can be loaded"],
        )

    def _plan(self, run_id):
        return PlanRecord(
            run_id=run_id,
            status="draft",
            assumptions=[],
            open_questions=[],
            completion_tests=["plan persists"],
        )

    def _task(self, run_id, title="Persist task"):
        return TaskRecord(
            run_id=run_id,
            title=title,
            description="Persist a caller-supplied task",
            status="pending",
            priority=1,
            depends_on=[],
            acceptance_criteria=["task persists"],
        )

    def _action(self, task_id, kind="inspect"):
        return ActionRecord(
            task_id=task_id,
            kind=kind,
            status="proposed",
            risk_level="read",
        )

    def _verification(self, subject_kind, subject_id):
        return VerificationResult(
            subject_kind=subject_kind,
            subject_id=subject_id,
            overall_status="passed",
            checks=[{"name": "recorded", "status": "passed"}],
            evidence_ids=["evidence-1"],
            artifact_ids=["artifact-1"],
            source_ids=["source-1"],
        )

    def _artifact(self, producer_id):
        return ArtifactRecord(
            kind="report",
            uri=f"artifact://{producer_id}",
            mime_type="text/plain",
            sha256="0" * 64,
            bytes=0,
            producer_kind="verification",
            producer_id=producer_id,
            metadata={"source": "test"},
            retention_class="standard",
        )

    def _manifest(self, artifact_ids):
        return ArtifactManifest(
            artifact_ids=artifact_ids,
            metadata={"source": "test"},
        )

    def _reflection(self, run_id):
        return ReflectionRecord(
            run_id=run_id,
            summary="The run state was recorded.",
            lessons=["Keep lifecycle state explicit"],
            follow_up_actions=["Review next checkpoint"],
            metadata={"source": "test"},
        )

    def _workspace_files(self, workspace):
        return {
            path.relative_to(workspace).as_posix()
            for path in workspace.rglob("*")
            if path.is_file()
        }


class _AgentRuntimeWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        path = Path(self.temp_dir.name) / "runtime_store.json"
        store = RuntimeStore(path)
        runtime = AgentRuntime(store)
        return {
            "path": path,
            "runtime": runtime,
            "store": store,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class PlanTaskContractReadinessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_runtime_contracts_include_lifecycle_status_sets(self):
        import core.contracts.runtime as runtime_contracts

        self.assertIn("draft", runtime_contracts.PLAN_STATUSES)
        self.assertIn("pending", runtime_contracts.TASK_STATUSES)
        self.assertIn("proposed", runtime_contracts.ACTION_STATUSES)
        self.assertIn("pending", runtime_contracts.RUN_STATUSES)

    def test_agent_runtime_source_has_no_orchestrator_or_reasoning_imports(self):
        source = (self.root / "core/services/runtime.py").read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("ai.reasoning_engine", joined)
        self.assertNotIn("ai.ai_understanding", joined)
        self.assertNotIn("main", joined)

    def test_runtime_store_supports_plan_task_action_persistence_without_execution(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            run = runtime.submit_goal(
                GoalRequest(
                    title="Readiness run",
                    objective="Persist lifecycle records only",
                    constraints=[],
                    acceptance_criteria=["records persist"],
                ),
            )
            plan = runtime.create_draft_plan(
                run.run_id,
                PlanRecord(
                    run_id=run.run_id,
                    status="draft",
                    assumptions=[],
                    open_questions=[],
                    completion_tests=["plan ready"],
                ),
            )
            task = runtime.create_task(
                run.run_id,
                TaskRecord(
                    run_id=run.run_id,
                    title="Readiness task",
                    description="Persist without execution",
                    status="pending",
                    priority=1,
                    depends_on=[],
                    acceptance_criteria=["task ready"],
                ),
            )
            action = runtime.create_action(
                task.task_id,
                ActionRecord(
                    task_id=task.task_id,
                    kind="inspect",
                    status="proposed",
                    risk_level="read",
                ),
            )

            payload = json.loads(path.read_text(encoding="utf-8"))

            self.assertEqual(run.status, "pending")
            self.assertEqual(plan.status, "draft")
            self.assertEqual(task.status, "pending")
            self.assertEqual(action.status, "proposed")
            self.assertEqual(len(payload["plans"]), 1)
            self.assertEqual(len(payload["tasks"]), 1)
            self.assertEqual(len(payload["actions"]), 1)
            self.assertNotEqual(action.status, "completed")
            self.assertNotEqual(action.status, "running")

    def test_submit_goal_path_does_not_auto_create_plan_task_or_action(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))

            runtime.submit_goal(
                GoalRequest(
                    title="Goal only",
                    objective="No auto plan/task/action",
                    constraints=[],
                    acceptance_criteria=["run only"],
                ),
            )

            payload = json.loads(path.read_text(encoding="utf-8"))

            self.assertEqual(len(payload["runs"]), 1)
            self.assertEqual(payload["plans"], [])
            self.assertEqual(payload["tasks"], [])
            self.assertEqual(payload["actions"], [])


if __name__ == "__main__":
    unittest.main()
