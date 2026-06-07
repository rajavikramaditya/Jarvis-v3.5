import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest
from core.services.action_draft import ActionDraftService, FORBIDDEN_ACTION_KINDS, READ_SUGGEST_KIND
from core.services.action_readiness_gate import (
    NOT_EXECUTABLE_BLOCKER,
    NOT_EXECUTABLE_REASON,
    ActionReadinessGate,
)
from core.services.action_selection import ActionSelectionService, SELECTED_STATUS
from core.services.plan_draft import PlanDraftService
from core.services.planning_chain import create_planning_chain
from core.services.runtime_link import RuntimeLinkConfig, RuntimeSubmissionHarness
from core.services.runtime_store import RuntimeStore
from core.services.task_draft import TaskDraftService
from tests.test_voice_boundaries import (
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
)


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
    "core.services.approvals",
    "core.services.approval_gate",
}

EXECUTION_CLAIM_KEYS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
}

EXECUTION_FOUNDATION_MODULE_PATHS = [
    "core/services/plan_draft.py",
    "core/services/task_draft.py",
    "core/services/action_draft.py",
    "core/services/planning_chain.py",
    "core/services/action_selection.py",
    "core/services/action_readiness_gate.py",
    "core/services/runtime_link.py",
]

EXECUTION_FOUNDATION_LAYERS = {
    "runtime_submission": (
        "core.services.runtime_link",
        {"RuntimeSubmissionHarness"},
    ),
    "planning_chain": (
        "core.services.planning_chain",
        {"PlanningChain", "create_planning_chain"},
    ),
    "action_selection": (
        "core.services.action_selection",
        {"ActionSelectionService"},
    ),
    "action_readiness_gate": (
        "core.services.action_readiness_gate",
        {"ActionReadinessGate"},
    ),
}

LEGACY_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
}

FORBIDDEN_COMPLETION_CLAIMS = {
    "execution_complete",
    "task_execution_complete",
    "action_execution_complete",
    "verification_complete",
    "tool_execution_complete",
}

EXECUTION_FOUNDATION_IMPORT_MODULES = (
    "core.services.plan_draft",
    "core.services.task_draft",
    "core.services.action_draft",
    "core.services.planning_chain",
    "core.services.action_selection",
    "core.services.action_readiness_gate",
    "core.services.runtime_link",
)


def _action_selection_output():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-action-readiness-1",
            title="Action readiness goal",
            objective="Assess selected action readiness",
            constraints=["no execution"],
            acceptance_criteria=["readiness_assessed"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    return ActionSelectionService().select_next(action_draft)


class ActionReadinessGateTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.gate = ActionReadinessGate()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.temp_dir = Path(self._tmpdir.name)

    def test_selected_non_executable_action_is_blocked(self):
        selection = _action_selection_output()
        result = self.gate.assess(selection)

        self.assertEqual(result["service"], "action_readiness_gate")
        self.assertEqual(result["plan_id"], selection["plan_id"])
        self.assertEqual(result["run_id"], selection["run_id"])
        self.assertEqual(result["action_id"], selection["selected_action"]["action_id"])
        self.assertFalse(result["ready"])
        self.assertTrue(result["blocked"])
        self.assertEqual(result["reason"], NOT_EXECUTABLE_REASON)
        self.assertIn(NOT_EXECUTABLE_BLOCKER, result["blocker"])
        self.assertFalse(result["persisted"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["executed"])
        self.assertEqual(result["selected_action"]["status"], SELECTED_STATUS)
        self.assertFalse(result["selected_action"]["executable"])
        self.assertFalse(result["selected_action"]["executed"])

    def test_invalid_input_fails_closed(self):
        invalid_inputs = [
            None,
            {},
            {"service": "action_selection"},
            {
                "service": "action_selection",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "selected_action": {},
                "action_execution_complete": False,
                "executed": False,
            },
            {
                "service": "action_selection",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "selected_action": {
                    "action_id": "action-1",
                    "task_id": "task-1",
                    "run_id": "run-1",
                    "kind": "suggest",
                    "status": "proposed",
                    "risk_level": "read",
                    "executable": False,
                    "executed": False,
                },
                "action_execution_complete": False,
                "executed": False,
            },
            {
                "service": "action_selection",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "selected_action": {
                    "action_id": "action-1",
                    "task_id": "task-1",
                    "run_id": "run-1",
                    "kind": "suggest",
                    "status": "selected",
                    "risk_level": "read",
                    "executable": False,
                    "executed": True,
                },
                "action_execution_complete": False,
                "executed": False,
            },
            {
                "service": "action_selection",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "selected_action": {
                    "action_id": "action-1",
                    "task_id": "task-1",
                    "run_id": "run-1",
                    "kind": "suggest",
                    "status": "selected",
                    "risk_level": "read",
                    "executable": False,
                    "executed": False,
                },
                "action_execution_complete": True,
                "executed": False,
            },
            {
                "service": "action_selection",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "selected_action": {
                    "action_id": "action-1",
                    "task_id": "task-1",
                    "run_id": "run-1",
                    "kind": "suggest",
                    "status": "selected",
                    "risk_level": "read",
                    "executable": False,
                    "executed": False,
                },
                "action_execution_complete": False,
                "executed": True,
            },
            object(),
            42,
        ]

        for action_selection_output in invalid_inputs:
            with self.subTest(action_selection_output=action_selection_output):
                with self.assertRaises(ValueError):
                    self.gate.assess(action_selection_output)

    def test_action_readiness_result_is_deterministic(self):
        selection = _action_selection_output()

        first = self.gate.assess(selection)
        second = self.gate.assess(selection)

        self.assertEqual(first, second)

    def test_action_readiness_gate_has_no_persistence_side_effects(self):
        marker = self.temp_dir / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(self.temp_dir.iterdir())

        self.gate.assess(_action_selection_output())

        after = set(self.temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_action_readiness_gate_has_no_forbidden_imports(self):
        source = (self.root / "core/services/action_readiness_gate.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]

        self.assertEqual(import_lines, [])
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.action_selection", source)
        self.assertNotIn("core.services.approvals", source)
        self.assertNotIn("ai.reasoning_engine", source)

    def test_action_readiness_gate_has_no_execution_claims(self):
        result = self.gate.assess(_action_selection_output())

        self.assertFalse(result["ready"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["executed"])
        self.assertNotIn("ok", result)
        self.assertNotIn("success", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, result)

    def test_importing_action_readiness_gate_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.action_readiness_gate"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.action_readiness_gate")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


def _exit_goal(goal_id="execution-foundation-exit-goal"):
    return GoalRequest(
        goal_id=goal_id,
        title="execution-foundation-exit",
        objective="Verify non-executing execution foundation exit readiness",
        constraints=["no execution"],
        acceptance_criteria=["execution_foundation_verified"],
    )


def _full_execution_foundation_chain(store_path):
    goal = _exit_goal()
    config = RuntimeLinkConfig(store_path=store_path)
    submission = RuntimeSubmissionHarness().submit_goal(config, goal)
    persisted = RuntimeStore(store_path).get_run(submission["run_id"])
    package = create_planning_chain().compose(persisted)
    selection = ActionSelectionService().select_next(package["action_draft"])
    readiness = ActionReadinessGate().assess(selection)
    return goal, submission, package, selection, readiness


class ExecutionFoundationExitReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "execution_foundation_exit_state.json"

    def test_execution_foundation_inventory_is_complete(self):
        for relative_path in EXECUTION_FOUNDATION_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        for layer_name, (module_name, symbols) in EXECUTION_FOUNDATION_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_execution_foundation_chain_from_goal_to_readiness_gate(self):
        goal, submission, package, selection, readiness = _full_execution_foundation_chain(
            self.store_path,
        )

        self.assertTrue(submission["ok"])
        self.assertEqual(submission["run_id"], goal.goal_id)
        self.assertEqual(package["composition"], "planning_chain")
        self.assertEqual(selection["service"], "action_selection")
        self.assertEqual(readiness["service"], "action_readiness_gate")
        self.assertEqual(readiness["run_id"], goal.goal_id)

    def test_execution_foundation_actions_remain_selected_blocked_not_executed(self):
        _, _, _, selection, readiness = _full_execution_foundation_chain(self.store_path)

        selected = selection["selected_action"]
        self.assertEqual(selected["status"], SELECTED_STATUS)
        self.assertFalse(selected["executable"])
        self.assertFalse(selected["executed"])
        self.assertFalse(readiness["ready"])
        self.assertTrue(readiness["blocked"])
        self.assertEqual(readiness["reason"], NOT_EXECUTABLE_REASON)
        self.assertIn(NOT_EXECUTABLE_BLOCKER, readiness["blocker"])
        self.assertFalse(readiness["executed"])

    def test_execution_foundation_does_not_persist_actions(self):
        _, _, package, selection, readiness = _full_execution_foundation_chain(
            self.store_path,
        )
        store = RuntimeStore(self.store_path)
        payload = json.loads(self.store_path.read_text(encoding="utf-8"))

        self.assertEqual(len(payload["runs"]), 1)
        self.assertEqual(payload["plans"], [])
        self.assertEqual(payload["tasks"], [])
        self.assertEqual(payload["actions"], [])
        self.assertFalse(readiness["persisted"])
        self.assertFalse(selection["persisted"])
        self.assertFalse(package["persisted"])
        self.assertIsNone(store.get_plan(package["plan_id"]))

    def test_execution_foundation_does_not_execute_tools_shell_or_files(self):
        _, _, package, selection, _ = _full_execution_foundation_chain(self.store_path)

        for action in package["action_draft"]["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertEqual(action["kind"], READ_SUGGEST_KIND)
                self.assertEqual(action["risk_level"], "read")
                self.assertNotIn(action["kind"], FORBIDDEN_ACTION_KINDS)

        selected = selection["selected_action"]
        self.assertNotIn("write", selected["kind"])
        self.assertNotIn("shell", selected["kind"])
        self.assertNotIn("file", selected["kind"])

    def test_execution_foundation_does_not_mutate_approvals(self):
        readiness_source = (
            self.root / "core/services/action_readiness_gate.py"
        ).read_text(encoding="utf-8")
        selection_source = (
            self.root / "core/services/action_selection.py"
        ).read_text(encoding="utf-8")

        self.assertNotIn("core.services.approvals", readiness_source)
        self.assertNotIn("ApprovalService", readiness_source)
        self.assertNotIn("core.services.approvals", selection_source)

        _, _, _, selection, readiness = _full_execution_foundation_chain(self.store_path)
        self.assertFalse(selection["selected_action"].get("requires_approval", True))
        self.assertFalse(readiness["selected_action"].get("requires_approval", True))

    def test_execution_foundation_does_not_claim_completion(self):
        _, submission, package, selection, readiness = _full_execution_foundation_chain(
            self.store_path,
        )

        explicit_non_completion = {
            "execution_complete",
            "action_execution_complete",
            "task_execution_complete",
            "executed",
        }
        for claim_key in explicit_non_completion:
            with self.subTest(claim_key=claim_key):
                if claim_key in readiness:
                    self.assertFalse(readiness[claim_key])
                if claim_key in selection:
                    self.assertFalse(selection[claim_key])
                if claim_key in package:
                    self.assertFalse(package[claim_key])

        for claim_key in FORBIDDEN_COMPLETION_CLAIMS - explicit_non_completion:
            with self.subTest(claim_key=claim_key):
                self.assertNotIn(claim_key, readiness)
                self.assertNotIn(claim_key, submission)
                self.assertNotIn(claim_key, submission["summary"])

        for task in package["task_draft"]["tasks"]:
            with self.subTest(task_id=task["task_id"]):
                self.assertFalse(task["completed"])

        self.assertNotIn("verification_complete", readiness)
        self.assertNotIn("success", readiness)

    def test_execution_foundation_has_no_legacy_coupling(self):
        found = self.scanner.find_violations_matching(
            self.root,
            EXECUTION_FOUNDATION_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS
            | frozenset(
                {
                    "import:core.conversation_state",
                    "import:main",
                    "dynamic_import:main",
                    "import:ai.ai_understanding",
                    "import:ai.planner",
                    "import:core.executor",
                },
            ),
        )

        self.assertEqual(found, {})

        before = set(sys.modules)
        self._fresh_execution_foundation_import()
        newly_loaded = set(sys.modules) - before
        forbidden = {
            name
            for name in newly_loaded
            if name in LEGACY_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_execution_foundation_does_not_fake_execution_success(self):
        _, submission, _, selection, readiness = _full_execution_foundation_chain(
            self.store_path,
        )

        self.assertFalse(readiness["ready"])
        self.assertFalse(readiness["executed"])
        self.assertFalse(selection["executed"])
        self.assertEqual(submission["run_status"], "pending")
        self.assertNotEqual(submission["run_status"], "completed")

    def _fresh_execution_foundation_import(self):
        for module_name in list(sys.modules):
            if module_name in EXECUTION_FOUNDATION_IMPORT_MODULES:
                del sys.modules[module_name]

        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in EXECUTION_FOUNDATION_IMPORT_MODULES:
            importlib.import_module(module_name)


if __name__ == "__main__":
    unittest.main()
