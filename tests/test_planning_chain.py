import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.planning_chain import (
    PlanningChain,
    create_planning_chain,
    describe_planning_chain,
)
from core.services.plan_draft import PlanDraftService
from core.services.task_draft import TaskDraftService
from core.services.action_draft import ActionDraftService


FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.runtime_link",
    "core.services.runtime_cli",
    "core.adapters.runtime",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
}

EXECUTION_CLAIM_KEYS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
}


def _goal(
    goal_id="goal-planning-chain-1",
    title="Planning chain goal",
    objective="Compose draft planning package",
):
    return GoalRequest(
        goal_id=goal_id,
        title=title,
        objective=objective,
        constraints=["no execution"],
        acceptance_criteria=["chain_composed"],
    )


def _run(
    run_id="run-planning-chain-1",
    title="Planning chain run",
    objective="Compose draft planning package",
):
    return RunRecord(
        run_id=run_id,
        title=title,
        objective=objective,
        status="pending",
        created_at="run-created-at",
        updated_at="run-updated-at",
    )


class PlanningChainTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.chain = create_planning_chain()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.temp_dir = Path(self._tmpdir.name)

    def test_valid_chain_from_goal_request(self):
        goal = _goal()
        package = self.chain.compose(goal)

        self.assertEqual(package["composition"], "planning_chain")
        self.assertEqual(package["direction"], "plan_draft->task_draft->action_draft")
        self.assertEqual(package["run_id"], goal.goal_id)
        self.assertEqual(package["plan_id"], f"plan-draft-{goal.goal_id}")
        self.assertFalse(package["persisted"])
        self.assertFalse(package["planning_complete"])
        self.assertFalse(package["execution_complete"])

        self.assertEqual(package["plan_draft"]["service"], "plan_draft")
        self.assertEqual(package["task_draft"]["service"], "task_draft")
        self.assertEqual(package["action_draft"]["service"], "action_draft")
        self.assertEqual(len(package["task_draft"]["tasks"]), 1)
        self.assertEqual(len(package["action_draft"]["actions"]), 1)

    def test_valid_chain_from_run_record(self):
        run = _run()
        package = self.chain.compose(run)

        self.assertEqual(package["run_id"], run.run_id)
        self.assertEqual(package["plan_id"], f"plan-draft-{run.run_id}")
        self.assertEqual(package["plan_draft"]["draft"]["status"], "draft")
        self.assertEqual(len(package["task_draft"]["tasks"]), 1)
        self.assertEqual(len(package["action_draft"]["actions"]), 1)

    def test_invalid_input_fails_closed(self):
        invalid_subjects = [None, {}, "", object(), 42, ["goal"]]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.chain.compose(subject)

    def test_statuses_remain_draft_and_proposed_only(self):
        package = self.chain.compose(_goal())

        self.assertEqual(package["plan_draft"]["draft"]["status"], "draft")

        for task in package["task_draft"]["tasks"]:
            with self.subTest(task_id=task["task_id"]):
                self.assertEqual(task["status"], "draft")
                self.assertFalse(task["executable"])
                self.assertFalse(task["completed"])

        for action in package["action_draft"]["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertEqual(action["status"], "proposed")
                self.assertFalse(action["executable"])
                self.assertFalse(action["executed"])

    def test_planning_chain_has_no_persistence_side_effects(self):
        marker = self.temp_dir / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(self.temp_dir.iterdir())

        self.chain.compose(_goal())
        self.chain.compose(_run())

        after = set(self.temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_planning_chain_has_no_execution_claims(self):
        package = self.chain.compose(_goal())

        self.assertFalse(package["planning_complete"])
        self.assertFalse(package["execution_complete"])
        self.assertFalse(package["plan_draft"]["planning_complete"])
        self.assertFalse(package["task_draft"]["task_execution_complete"])
        self.assertFalse(package["action_draft"]["action_execution_complete"])

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, package)
                self.assertNotIn(key, package["plan_draft"])
                self.assertNotIn(key, package["task_draft"])
                self.assertNotIn(key, package["action_draft"])

    def test_planning_chain_output_is_deterministic(self):
        goal = _goal()

        first = self.chain.compose(goal)
        second = self.chain.compose(goal)

        self.assertEqual(first, second)

    def test_describe_planning_chain_is_deterministic(self):
        first = describe_planning_chain()
        second = describe_planning_chain()

        self.assertEqual(first, second)
        self.assertFalse(first["planning_complete"])
        self.assertFalse(first["execution_complete"])

    def test_create_planning_chain_rejects_invalid_services(self):
        with self.assertRaises(ValueError):
            PlanningChain(object(), object(), object())

    def test_planning_chain_has_no_forbidden_imports(self):
        source = (self.root / "core/services/planning_chain.py").read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined_imports = "\n".join(import_lines)

        self.assertIn("core.contracts.runtime", joined_imports)
        self.assertIn("core.services.plan_draft", joined_imports)
        self.assertIn("core.services.task_draft", joined_imports)
        self.assertIn("core.services.action_draft", joined_imports)
        self.assertNotIn("core.orchestrator", joined_imports)
        self.assertNotIn("core.services.runtime", joined_imports)
        self.assertNotIn("core.services.runtime_store", joined_imports)
        self.assertNotIn("ai.reasoning_engine", joined_imports)
        self.assertNotIn("core.adapters.runtime", joined_imports)

    def test_importing_planning_chain_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.planning_chain"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.planning_chain")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


PLANNING_CHAIN_EXIT_MODULE_PATHS = [
    "core/services/plan_draft.py",
    "core/services/task_draft.py",
    "core/services/action_draft.py",
    "core/services/planning_chain.py",
]


class PlanningChainPhaseExitReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.chain = create_planning_chain()

    def test_planning_chain_exit_inventory_includes_draft_services(self):
        for relative_path in PLANNING_CHAIN_EXIT_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        self.assertIsInstance(PlanDraftService(), PlanDraftService)
        self.assertIsInstance(TaskDraftService(), TaskDraftService)
        self.assertIsInstance(ActionDraftService(), ActionDraftService)
        self.assertIsInstance(self.chain, PlanningChain)

    def test_planning_chain_exit_compose_preserves_draft_proposed_statuses(self):
        package = self.chain.compose(_goal())

        self.assertEqual(package["plan_draft"]["draft"]["status"], "draft")
        self.assertTrue(
            all(task["status"] == "draft" for task in package["task_draft"]["tasks"]),
        )
        self.assertTrue(
            all(
                action["status"] == "proposed"
                for action in package["action_draft"]["actions"]
            ),
        )

    def test_planning_chain_exit_does_not_claim_completion(self):
        description = describe_planning_chain()
        package = self.chain.compose(_goal())

        self.assertFalse(description["planning_complete"])
        self.assertFalse(description["execution_complete"])
        self.assertFalse(package["planning_complete"])
        self.assertFalse(package["execution_complete"])
        self.assertFalse(package["plan_draft"]["planning_complete"])


class ExecutionFoundationExitReviewTests(unittest.TestCase):
    def setUp(self):
        self.chain = create_planning_chain()

    def test_execution_foundation_exit_planning_chain_feeds_action_draft_without_execution(self):
        package = self.chain.compose(_goal())
        action_draft = package["action_draft"]

        self.assertEqual(action_draft["service"], "action_draft")
        self.assertFalse(action_draft["action_execution_complete"])
        self.assertTrue(action_draft["actions"])
        for action in action_draft["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertEqual(action["status"], "proposed")
                self.assertFalse(action["executable"])
                self.assertFalse(action["executed"])

    def test_execution_foundation_exit_planning_chain_does_not_claim_task_or_action_complete(self):
        package = self.chain.compose(_goal())

        for task in package["task_draft"]["tasks"]:
            with self.subTest(task_id=task["task_id"]):
                self.assertFalse(task["completed"])

        self.assertFalse(package["execution_complete"])
        self.assertFalse(package["action_draft"]["action_execution_complete"])
        self.assertNotIn("verification_complete", package)


if __name__ == "__main__":
    unittest.main()
