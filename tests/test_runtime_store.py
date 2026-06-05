import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from core.contracts.artifacts import ArtifactLink, ArtifactManifest, ArtifactRecord
from core.contracts.runtime import (
    ActionRecord,
    GoalRequest,
    PlanRecord,
    ReflectionRecord,
    TaskRecord,
    VerificationResult,
)
from core.services.runtime_store import RuntimeStore


class RuntimeStoreTests(unittest.TestCase):
    def test_create_get_run_works(self):
        with self._store() as store:
            goal = self._goal()

            run = store.create_run(goal)
            restored = store.get_run(run.run_id)

            self.assertEqual(run.run_id, goal.goal_id)
            self.assertEqual(restored.to_dict(), run.to_dict())

    def test_create_get_plan_works(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            plan = self._plan(run.run_id)

            created = store.create_plan(run.run_id, plan)
            restored = store.get_plan(plan.plan_id)

            self.assertEqual(created.to_dict(), plan.to_dict())
            self.assertEqual(restored.to_dict(), plan.to_dict())

    def test_create_list_tasks_by_run_id_works(self):
        with self._store() as store:
            first_run = store.create_run(self._goal("First"))
            second_run = store.create_run(self._goal("Second"))
            first_task = self._task(first_run.run_id, "First task")
            second_task = self._task(second_run.run_id, "Second task")

            store.create_task(first_run.run_id, first_task)
            store.create_task(second_run.run_id, second_task)

            tasks = store.list_tasks(first_run.run_id)

            self.assertEqual([task.to_dict() for task in tasks], [first_task.to_dict()])

    def test_create_list_actions_by_task_id_works(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            task = store.create_task(run.run_id, self._task(run.run_id))
            action = self._action(task.task_id)

            store.create_action(task.task_id, action)

            actions = store.list_actions(task.task_id)

            self.assertEqual([item.to_dict() for item in actions], [action.to_dict()])

    def test_create_get_verification_works(self):
        with self._store() as store:
            result = self._verification("action", "action-1")

            created = store.create_verification(result)
            restored = store.get_verification(result.verification_id)

            self.assertEqual(created.to_dict(), result.to_dict())
            self.assertEqual(restored.to_dict(), result.to_dict())

    def test_create_get_verification_preserves_evidence_fields(self):
        with self._store() as store:
            result = self._verification("action", "action-1")

            store.create_verification(result)
            restored = store.get_verification(result.verification_id)

            self.assertEqual(restored.evidence_ids, ["evidence-1"])
            self.assertEqual(restored.artifact_ids, ["artifact-1"])
            self.assertEqual(restored.source_ids, ["source-1"])

    def test_list_verifications_filters_by_subject_kind_and_id(self):
        with self._store() as store:
            first = self._verification("action", "action-1")
            second = self._verification("task", "action-1")
            third = self._verification("action", "action-2")

            store.create_verification(first)
            store.create_verification(second)
            store.create_verification(third)

            results = store.list_verifications("action", "action-1")

            self.assertEqual([item.to_dict() for item in results], [first.to_dict()])

    def test_create_get_artifact_works(self):
        with self._store() as store:
            artifact = self._artifact("report-1")

            created = store.create_artifact(artifact)
            restored = store.get_artifact(artifact.artifact_id)

            self.assertEqual(created.to_dict(), artifact.to_dict())
            self.assertEqual(restored.to_dict(), artifact.to_dict())

    def test_list_artifact_links_filters_by_parent_and_child(self):
        with self._store() as store:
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
            third = ArtifactLink(
                parent_id="verification-2",
                child_id="artifact-1",
                relation="references",
            )

            store.link_artifact(first)
            store.link_artifact(second)
            store.link_artifact(third)

            by_parent = store.list_artifact_links(parent_id="verification-1")
            by_child = store.list_artifact_links(child_id="artifact-1")
            by_both = store.list_artifact_links(
                parent_id="verification-1",
                child_id="artifact-1",
            )

            self.assertEqual(
                [item.to_dict() for item in by_parent],
                [first.to_dict(), second.to_dict()],
            )
            self.assertEqual(
                [item.to_dict() for item in by_child],
                [first.to_dict(), third.to_dict()],
            )
            self.assertEqual([item.to_dict() for item in by_both], [first.to_dict()])

    def test_create_get_artifact_manifest_works(self):
        with self._store() as store:
            manifest = self._manifest(["artifact-1", "artifact-2"])

            created = store.create_artifact_manifest(manifest)
            restored = store.get_artifact_manifest(manifest.manifest_id)

            self.assertEqual(created.to_dict(), manifest.to_dict())
            self.assertEqual(restored.to_dict(), manifest.to_dict())

    def test_create_get_reflection_works(self):
        with self._store() as store:
            reflection = self._reflection("run-1")

            created = store.create_reflection(reflection)
            restored = store.get_reflection(reflection.reflection_id)

            self.assertEqual(created.to_dict(), reflection.to_dict())
            self.assertEqual(restored.to_dict(), reflection.to_dict())

    def test_list_reflections_filters_by_run_id(self):
        with self._store() as store:
            first = self._reflection("run-1")
            second = self._reflection("run-2")

            store.create_reflection(first)
            store.create_reflection(second)

            results = store.list_reflections("run-1")

            self.assertEqual([item.to_dict() for item in results], [first.to_dict()])

    def test_persisted_records_survive_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            run = first_store.create_run(self._goal())
            plan = first_store.create_plan(run.run_id, self._plan(run.run_id))
            task = first_store.create_task(run.run_id, self._task(run.run_id))
            action = first_store.create_action(task.task_id, self._action(task.task_id))

            second_store = RuntimeStore(path)

            self.assertEqual(second_store.get_run(run.run_id).to_dict(), run.to_dict())
            self.assertEqual(
                second_store.get_plan(plan.plan_id).to_dict(),
                plan.to_dict(),
            )
            self.assertEqual(
                [item.to_dict() for item in second_store.list_tasks(run.run_id)],
                [task.to_dict()],
            )
            self.assertEqual(
                [item.to_dict() for item in second_store.list_actions(task.task_id)],
                [action.to_dict()],
            )

    def test_persisted_verification_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            result = first_store.create_verification(
                self._verification("action", "action-1"),
            )

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_verification(result.verification_id).to_dict(),
                result.to_dict(),
            )

    def test_persisted_verification_evidence_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            result = first_store.create_verification(
                self._verification("action", "action-1"),
            )

            restored = RuntimeStore(path).get_verification(result.verification_id)

            self.assertEqual(restored.evidence_ids, ["evidence-1"])
            self.assertEqual(restored.artifact_ids, ["artifact-1"])
            self.assertEqual(restored.source_ids, ["source-1"])

    def test_persisted_artifact_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            artifact = first_store.create_artifact(self._artifact("report-1"))

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_artifact(artifact.artifact_id).to_dict(),
                artifact.to_dict(),
            )

    def test_persisted_manifest_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            manifest = first_store.create_artifact_manifest(
                self._manifest(["artifact-1"]),
            )

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_artifact_manifest(manifest.manifest_id).to_dict(),
                manifest.to_dict(),
            )

    def test_persisted_reflection_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            reflection = first_store.create_reflection(self._reflection("run-1"))

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_reflection(reflection.reflection_id).to_dict(),
                reflection.to_dict(),
            )

    def test_allowed_run_status_transitions_work(self):
        with self._store() as store:
            run = store.create_run(self._goal())

            planning = store.transition_run(run.run_id, "planning")
            running = store.transition_run(run.run_id, "running")
            blocked = store.transition_run(run.run_id, "blocked")
            resumed = store.transition_run(run.run_id, "running")
            completed = store.transition_run(run.run_id, "completed")

            self.assertEqual(planning.status, "planning")
            self.assertEqual(running.status, "running")
            self.assertEqual(blocked.status, "blocked")
            self.assertEqual(resumed.status, "running")
            self.assertEqual(completed.status, "completed")
            self.assertEqual(completed.run_id, run.run_id)
            self.assertEqual(completed.title, run.title)
            self.assertTrue(completed.updated_at)
            self.assertGreaterEqual(
                datetime.fromisoformat(completed.updated_at),
                datetime.fromisoformat(run.updated_at),
            )

    def test_allowed_plan_task_and_action_status_transitions_work(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            plan = store.create_plan(run.run_id, self._plan(run.run_id))
            task = store.create_task(run.run_id, self._task(run.run_id))
            action = store.create_action(task.task_id, self._action(task.task_id))

            ready_plan = store.transition_plan(plan.plan_id, "ready")
            active_plan = store.transition_plan(plan.plan_id, "active")
            blocked_plan = store.transition_plan(plan.plan_id, "blocked")
            resumed_plan = store.transition_plan(plan.plan_id, "active")
            completed_plan = store.transition_plan(plan.plan_id, "completed")

            ready_task = store.transition_task(task.task_id, "ready")
            started_task = store.transition_task(task.task_id, "in_progress")
            blocked_task = store.transition_task(task.task_id, "blocked")
            resumed_task = store.transition_task(task.task_id, "in_progress")
            completed_task = store.transition_task(task.task_id, "completed")

            approved_action = store.transition_action(action.action_id, "approved")
            running_action = store.transition_action(action.action_id, "running")
            completed_action = store.transition_action(action.action_id, "completed")

            self.assertEqual(ready_plan.status, "ready")
            self.assertEqual(active_plan.status, "active")
            self.assertEqual(blocked_plan.status, "blocked")
            self.assertEqual(resumed_plan.status, "active")
            self.assertEqual(completed_plan.status, "completed")
            self.assertEqual(ready_task.status, "ready")
            self.assertEqual(started_task.status, "in_progress")
            self.assertEqual(blocked_task.status, "blocked")
            self.assertEqual(resumed_task.status, "in_progress")
            self.assertEqual(completed_task.status, "completed")
            self.assertEqual(approved_action.status, "approved")
            self.assertEqual(running_action.status, "running")
            self.assertEqual(completed_action.status, "completed")
            self.assertEqual(completed_plan.run_id, plan.run_id)
            self.assertEqual(completed_task.title, task.title)
            self.assertEqual(completed_action.kind, action.kind)

    def test_cancel_fail_and_reject_transitions_work(self):
        with self._store() as store:
            first_run = store.create_run(self._goal("Cancel run"))
            second_run = store.create_run(self._goal("Fail run"))
            plan = store.create_plan(second_run.run_id, self._plan(second_run.run_id))
            task = store.create_task(second_run.run_id, self._task(second_run.run_id))
            action = store.create_action(task.task_id, self._action(task.task_id))
            rejected = store.create_action(task.task_id, self._action(task.task_id))

            self.assertEqual(
                store.transition_run(first_run.run_id, "cancelled").status,
                "cancelled",
            )
            store.transition_run(second_run.run_id, "planning")
            self.assertEqual(
                store.transition_run(second_run.run_id, "cancelled").status,
                "cancelled",
            )
            store.transition_plan(plan.plan_id, "ready")
            self.assertEqual(
                store.transition_plan(plan.plan_id, "cancelled").status,
                "cancelled",
            )
            store.transition_task(task.task_id, "ready")
            self.assertEqual(
                store.transition_task(task.task_id, "cancelled").status,
                "cancelled",
            )
            self.assertEqual(
                store.transition_action(action.action_id, "cancelled").status,
                "cancelled",
            )
            self.assertEqual(
                store.transition_action(rejected.action_id, "rejected").status,
                "rejected",
            )

    def test_invalid_status_transitions_are_rejected(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            plan = store.create_plan(run.run_id, self._plan(run.run_id))
            task = store.create_task(run.run_id, self._task(run.run_id))
            action = store.create_action(task.task_id, self._action(task.task_id))

            invalid_attempts = [
                lambda: store.transition_run(run.run_id, "completed"),
                lambda: store.transition_plan(plan.plan_id, "active"),
                lambda: store.transition_task(task.task_id, "completed"),
                lambda: store.transition_action(action.action_id, "running"),
            ]

            for attempt in invalid_attempts:
                with self.assertRaises(ValueError) as error:
                    attempt()
                self.assertEqual(str(error.exception), "invalid_status_transition")

    def test_terminal_statuses_cannot_transition(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            plan = store.create_plan(run.run_id, self._plan(run.run_id))
            task = store.create_task(run.run_id, self._task(run.run_id))
            action = store.create_action(task.task_id, self._action(task.task_id))

            store.transition_run(run.run_id, "cancelled")
            store.transition_plan(plan.plan_id, "ready")
            store.transition_plan(plan.plan_id, "active")
            store.transition_plan(plan.plan_id, "completed")
            store.transition_task(task.task_id, "ready")
            store.transition_task(task.task_id, "in_progress")
            store.transition_task(task.task_id, "failed")
            store.transition_action(action.action_id, "rejected")

            terminal_attempts = [
                lambda: store.transition_run(run.run_id, "planning"),
                lambda: store.transition_plan(plan.plan_id, "failed"),
                lambda: store.transition_task(task.task_id, "in_progress"),
                lambda: store.transition_action(action.action_id, "approved"),
            ]

            for attempt in terminal_attempts:
                with self.assertRaises(ValueError) as error:
                    attempt()
                self.assertEqual(str(error.exception), "invalid_status_transition")

    def test_unknown_transition_ids_are_rejected(self):
        with self._store() as store:
            unknown_attempts = [
                ("unknown_run_id", lambda: store.transition_run("missing", "planning")),
                ("unknown_plan_id", lambda: store.transition_plan("missing", "ready")),
                ("unknown_task_id", lambda: store.transition_task("missing", "ready")),
                (
                    "unknown_action_id",
                    lambda: store.transition_action("missing", "approved"),
                ),
            ]

            for message, attempt in unknown_attempts:
                with self.assertRaises(ValueError) as error:
                    attempt()
                self.assertEqual(str(error.exception), message)

    def test_transitioned_status_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            run = first_store.create_run(self._goal())
            plan = first_store.create_plan(run.run_id, self._plan(run.run_id))
            task = first_store.create_task(run.run_id, self._task(run.run_id))
            action = first_store.create_action(task.task_id, self._action(task.task_id))

            first_store.transition_run(run.run_id, "planning")
            first_store.transition_plan(plan.plan_id, "ready")
            first_store.transition_task(task.task_id, "ready")
            first_store.transition_action(action.action_id, "approved")

            second_store = RuntimeStore(path)

            self.assertEqual(second_store.get_run(run.run_id).status, "planning")
            self.assertEqual(second_store.get_plan(plan.plan_id).status, "ready")
            self.assertEqual(second_store.list_tasks(run.run_id)[0].status, "ready")
            self.assertEqual(
                second_store.list_actions(task.task_id)[0].status,
                "approved",
            )

    def test_pause_resume_cancel_run_works_from_valid_states(self):
        with self._store() as store:
            pause_run = store.create_run(self._goal("Pause run"))
            cancel_run = store.create_run(self._goal("Cancel run"))

            store.transition_run(pause_run.run_id, "planning")
            store.transition_run(pause_run.run_id, "running")
            paused = store.pause_run(pause_run.run_id)
            resumed = store.resume_run(pause_run.run_id)
            cancelled = store.cancel_run(cancel_run.run_id)

            self.assertEqual(paused.status, "blocked")
            self.assertEqual(resumed.status, "running")
            self.assertEqual(cancelled.status, "cancelled")

    def test_pause_resume_cancel_plan_works_from_valid_states(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            pause_plan = store.create_plan(run.run_id, self._plan(run.run_id))
            cancel_plan = store.create_plan(run.run_id, self._plan(run.run_id))

            store.transition_plan(pause_plan.plan_id, "ready")
            store.transition_plan(pause_plan.plan_id, "active")
            paused = store.pause_plan(pause_plan.plan_id)
            resumed = store.resume_plan(pause_plan.plan_id)
            cancelled = store.cancel_plan(cancel_plan.plan_id)

            self.assertEqual(paused.status, "blocked")
            self.assertEqual(resumed.status, "active")
            self.assertEqual(cancelled.status, "cancelled")

    def test_pause_resume_cancel_task_works_from_valid_states(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            pause_task = store.create_task(run.run_id, self._task(run.run_id))
            cancel_task = store.create_task(run.run_id, self._task(run.run_id))

            store.transition_task(pause_task.task_id, "ready")
            store.transition_task(pause_task.task_id, "in_progress")
            paused = store.pause_task(pause_task.task_id)
            resumed = store.resume_task(pause_task.task_id)
            cancelled = store.cancel_task(cancel_task.task_id)

            self.assertEqual(paused.status, "blocked")
            self.assertEqual(resumed.status, "in_progress")
            self.assertEqual(cancelled.status, "cancelled")

    def test_pause_resume_cancel_rejects_terminal_states(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            plan = store.create_plan(run.run_id, self._plan(run.run_id))
            task = store.create_task(run.run_id, self._task(run.run_id))

            store.cancel_run(run.run_id)
            store.cancel_plan(plan.plan_id)
            store.cancel_task(task.task_id)

            attempts = [
                lambda: store.pause_run(run.run_id),
                lambda: store.resume_plan(plan.plan_id),
                lambda: store.cancel_task(task.task_id),
            ]

            for attempt in attempts:
                with self.assertRaises(ValueError) as error:
                    attempt()
                self.assertEqual(str(error.exception), "invalid_status_transition")

    def test_pause_resume_cancel_unknown_ids_are_rejected(self):
        with self._store() as store:
            attempts = [
                ("unknown_run_id", lambda: store.pause_run("missing")),
                ("unknown_run_id", lambda: store.resume_run("missing")),
                ("unknown_run_id", lambda: store.cancel_run("missing")),
                ("unknown_plan_id", lambda: store.pause_plan("missing")),
                ("unknown_plan_id", lambda: store.resume_plan("missing")),
                ("unknown_plan_id", lambda: store.cancel_plan("missing")),
                ("unknown_task_id", lambda: store.pause_task("missing")),
                ("unknown_task_id", lambda: store.resume_task("missing")),
                ("unknown_task_id", lambda: store.cancel_task("missing")),
            ]

            for message, attempt in attempts:
                with self.assertRaises(ValueError) as error:
                    attempt()
                self.assertEqual(str(error.exception), message)

    def test_pause_resume_cancel_status_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            run = first_store.create_run(self._goal())
            plan = first_store.create_plan(run.run_id, self._plan(run.run_id))
            task = first_store.create_task(run.run_id, self._task(run.run_id))

            first_store.transition_run(run.run_id, "planning")
            first_store.transition_run(run.run_id, "running")
            first_store.pause_run(run.run_id)
            first_store.transition_plan(plan.plan_id, "ready")
            first_store.cancel_plan(plan.plan_id)
            first_store.transition_task(task.task_id, "ready")
            first_store.transition_task(task.task_id, "in_progress")
            first_store.pause_task(task.task_id)

            second_store = RuntimeStore(path)

            self.assertEqual(second_store.get_run(run.run_id).status, "blocked")
            self.assertEqual(second_store.get_plan(plan.plan_id).status, "cancelled")
            self.assertEqual(second_store.list_tasks(run.run_id)[0].status, "blocked")

    def test_pause_resume_cancel_does_not_cascade_or_change_actions(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            plan = store.create_plan(run.run_id, self._plan(run.run_id))
            task = store.create_task(run.run_id, self._task(run.run_id))
            action = store.create_action(task.task_id, self._action(task.task_id))

            store.transition_run(run.run_id, "planning")
            store.transition_run(run.run_id, "running")
            store.pause_run(run.run_id)

            self.assertEqual(store.get_plan(plan.plan_id).status, "draft")
            self.assertEqual(store.list_tasks(run.run_id)[0].status, "pending")
            self.assertEqual(
                store.list_actions(task.task_id)[0].to_dict(),
                action.to_dict(),
            )

            store.transition_plan(plan.plan_id, "ready")
            store.transition_plan(plan.plan_id, "active")
            store.pause_plan(plan.plan_id)

            self.assertEqual(store.get_run(run.run_id).status, "blocked")
            self.assertEqual(store.list_tasks(run.run_id)[0].status, "pending")
            self.assertEqual(
                store.list_actions(task.task_id)[0].to_dict(),
                action.to_dict(),
            )

    def test_unknown_run_returns_none(self):
        with self._store() as store:
            self.assertIsNone(store.get_run("missing-run"))

    def test_unknown_plan_returns_none(self):
        with self._store() as store:
            self.assertIsNone(store.get_plan("missing-plan"))

    def test_mismatched_parent_ids_are_rejected(self):
        with self._store() as store:
            with self.assertRaises(ValueError):
                store.create_plan("other-run", self._plan("run-1"))

            with self.assertRaises(ValueError):
                store.create_task("other-run", self._task("run-1"))

            with self.assertRaises(ValueError):
                store.create_action("other-task", self._action("task-1"))

    def _store(self):
        return _RuntimeStoreWorkspace()

    def _goal(self, title="Goal"):
        return GoalRequest(
            title=title,
            objective="Create runtime lifecycle state",
            constraints=["no integration"],
            acceptance_criteria=["records persist"],
        )

    def _plan(self, run_id):
        return PlanRecord(
            run_id=run_id,
            status="draft",
            assumptions=[],
            open_questions=[],
            completion_tests=["state exists"],
        )

    def _task(self, run_id, title="Task"):
        return TaskRecord(
            run_id=run_id,
            title=title,
            description="Persist a task",
            status="pending",
            priority=1,
            depends_on=[],
            acceptance_criteria=["task listed"],
        )

    def _action(self, task_id):
        return ActionRecord(
            task_id=task_id,
            kind="inspect",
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


class _RuntimeStoreWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        path = Path(self.temp_dir.name) / "runtime_store.json"
        return RuntimeStore(path)

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
