import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import (
    ActionRecord,
    GoalRequest,
    PlanRecord,
    RunRecord,
    TaskRecord,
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


if __name__ == "__main__":
    unittest.main()
