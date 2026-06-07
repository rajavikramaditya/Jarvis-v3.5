import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Protocol

from core.adapters.runtime import RuntimeBridgeAdapter
from core.contracts.runtime import GoalRequest, RunRecord, ActionRecord, ACTION_STATUSES, RISK_LEVELS
from core.ports.runtime import RuntimeBridgePort
from core.services.runtime_cli import submit_runtime_goal
from core.services.runtime_link import (
    RuntimeLinkConfig,
    RuntimePlanningHarness,
    RuntimeSubmissionHarness,
    create_runtime_bridge,
    describe_runtime_link,
)
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.action_draft import ActionDraftService, READ_SUGGEST_KIND
from core.services.action_materializer import ActionMaterializer, DRAFT_KIND_MAP
from core.services.action_selection import ActionSelectionService
from core.services.plan_draft import PlanDraftService
from core.services.planning_chain import create_planning_chain, describe_planning_chain
from core.services.task_draft import TaskDraftService
from tests.test_voice_boundaries import (
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
)

RUNTIME_FOUNDATION_MODULE_PATHS = [
    "core/contracts/runtime.py",
    "core/ports/runtime.py",
    "core/services/runtime_store.py",
    "core/services/runtime.py",
    "core/adapters/runtime.py",
    "core/services/runtime_link.py",
    "core/services/runtime_cli.py",
]

RUNTIME_FOUNDATION_LAYERS = {
    "contracts": ("core.contracts.runtime", {"GoalRequest", "RunRecord"}),
    "port": ("core.ports.runtime", {"RuntimeBridgePort"}),
    "store": ("core.services.runtime_store", {"RuntimeStore"}),
    "runtime": ("core.services.runtime", {"AgentRuntime"}),
    "adapter": ("core.adapters.runtime", {"RuntimeBridgeAdapter"}),
    "composition": (
        "core.services.runtime_link",
        {
            "RuntimeLinkConfig",
            "RuntimeLinkSmokeHarness",
            "RuntimeSubmissionHarness",
            "create_runtime_bridge",
            "describe_runtime_link",
        },
    ),
    "dev_cli": ("core.services.runtime_cli", {"submit_runtime_goal"}),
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

FORBIDDEN_SCOPE_CLAIM_KEYS = {
    "planning_complete",
    "task_execution_complete",
    "tool_execution_complete",
    "action_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
}

FOUNDATION_IMPORT_MODULES = (
    "core.contracts.runtime",
    "core.ports.runtime",
    "core.services.runtime_store",
    "core.services.runtime",
    "core.adapters.runtime",
    "core.services.runtime_link",
    "core.services.runtime_cli",
)


class RuntimeFoundationExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "runtime-foundation-exit-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "foundation_exit_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)

    def _exit_goal(self):
        return GoalRequest(
            goal_id=self.EXIT_GOAL_ID,
            title="runtime-foundation-exit",
            objective="Verify runtime foundation exit readiness",
            constraints=[],
            acceptance_criteria=["foundation_exit_verified"],
        )

    def test_runtime_foundation_inventory_is_complete(self):
        for relative_path in RUNTIME_FOUNDATION_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        runtime_ports = importlib.import_module("core.ports.runtime")

        for layer_name, (module_name, symbols) in RUNTIME_FOUNDATION_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

        self.assertTrue(issubclass(runtime_ports.RuntimeBridgePort, Protocol))

    def test_runtime_foundation_supports_goal_submission(self):
        result = submit_runtime_goal(
            title="Foundation exit goal",
            objective="Submit through dev CLI",
            store_path=self.store_path,
            goal_id=self.EXIT_GOAL_ID,
        )

        self.assertTrue(result["ok"])
        self.assertEqual(result["run_id"], self.EXIT_GOAL_ID)
        self.assertEqual(result["run_status"], "pending")

    def test_runtime_foundation_supports_run_persistence(self):
        submit_runtime_goal(
            title="Foundation exit goal",
            objective="Persist run record",
            store_path=self.store_path,
            goal_id=self.EXIT_GOAL_ID,
        )

        store = RuntimeStore(self.store_path)
        persisted = store.get_run(self.EXIT_GOAL_ID)

        self.assertIsNotNone(persisted)
        self.assertIsInstance(persisted, RunRecord)
        self.assertEqual(persisted.status, "pending")

    def test_runtime_foundation_supports_run_inspection(self):
        adapter = create_runtime_bridge(self.config)
        submitted = adapter.submit_run(self._exit_goal())
        inspected = adapter.inspect_run(submitted.run_id)

        self.assertIsInstance(submitted, RunRecord)
        self.assertIsInstance(inspected, RunRecord)
        self.assertEqual(inspected.run_id, submitted.run_id)
        self.assertEqual(inspected.to_dict(), submitted.to_dict())

    def test_runtime_foundation_supports_structured_summary(self):
        harness = RuntimeSubmissionHarness()
        result = harness.submit_goal(self.config, self._exit_goal())
        summary = result["summary"]

        self.assertIn("goal_title", summary)
        self.assertIn("goal_objective", summary)
        self.assertIn("run_id", summary)
        self.assertIn("run_status", summary)
        self.assertIn("inspect_matches_submitted", summary)
        self.assertIn("persisted_matches_submitted", summary)
        self.assertIn("link_description", summary)
        self.assertIn("adapter_description", summary)

    def test_runtime_foundation_invalid_inputs_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="   ",
                objective="Valid objective",
                store_path=self.store_path,
            )

        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="Valid objective",
                store_path=self._tmpdir.name,
            )

        self.assertFalse(self.store_path.exists())

    def test_runtime_foundation_summary_does_not_fake_success(self):
        result = submit_runtime_goal(
            title="Foundation exit goal",
            objective="Verify summary truthfulness",
            store_path=self.store_path,
            goal_id=self.EXIT_GOAL_ID,
        )
        summary = result["summary"]

        expected_ok = (
            summary["inspect_matches_submitted"]
            and summary["persisted_matches_submitted"]
            and result["persisted_matches_submitted"]
        )

        self.assertEqual(result["ok"], expected_ok)
        self.assertTrue(result["ok"])

    def test_runtime_foundation_has_no_legacy_coupling(self):
        orchestrator_found = self.scanner.find_violations_matching(
            self.root,
            RUNTIME_FOUNDATION_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS
            | frozenset(
                {
                    "import:core.conversation_state",
                    "import:main",
                    "dynamic_import:main",
                    "import:ai.ai_understanding",
                    "import:ai.planner",
                    "import:core.cognitive_selector",
                },
            ),
        )

        self.assertEqual(orchestrator_found, {})

        before = set(sys.modules)
        self._fresh_foundation_import()
        newly_loaded = set(sys.modules) - before
        forbidden = {
            name
            for name in newly_loaded
            if name in LEGACY_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_runtime_foundation_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "foundation-exit-import"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        self._fresh_foundation_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def test_runtime_foundation_does_not_claim_planning_complete(self):
        self._assert_foundation_does_not_claim_scope("planning_complete")

    def test_runtime_foundation_does_not_claim_task_execution_complete(self):
        self._assert_foundation_does_not_claim_scope("task_execution_complete")

    def test_runtime_foundation_does_not_claim_tool_or_action_execution_complete(self):
        self._assert_foundation_does_not_claim_scope("tool_execution_complete")
        self._assert_foundation_does_not_claim_scope("action_execution_complete")

    def test_runtime_foundation_does_not_claim_verification_complete(self):
        self._assert_foundation_does_not_claim_scope("verification_complete")

    def test_runtime_foundation_does_not_claim_orchestrator_integration_complete(self):
        self._assert_foundation_does_not_claim_scope(
            "orchestrator_integration_complete",
        )

    def test_runtime_foundation_describe_marks_automatic_execution_disabled(self):
        composition = describe_runtime_link(self.config)
        adapter = create_runtime_bridge(self.config)

        self.assertFalse(composition["automatic_execution"])
        self.assertTrue(composition["fail_closed"])
        self.assertTrue(adapter.describe()["fail_closed"])
        self.assertIsInstance(adapter, RuntimeBridgePort)

    def _assert_foundation_does_not_claim_scope(self, claim_key: str):
        self.assertIn(claim_key, FORBIDDEN_SCOPE_CLAIM_KEYS)

        result = submit_runtime_goal(
            title="Foundation scope check",
            objective="Verify foundation scope limits",
            store_path=self.store_path,
            goal_id=f"{self.EXIT_GOAL_ID}-{claim_key}",
        )

        self.assertNotIn(claim_key, result)
        self.assertNotIn(claim_key, result["summary"])
        self.assertEqual(result["run_status"], "pending")

        composition = describe_runtime_link(self.config)
        adapter_description = create_runtime_bridge(self.config).describe()

        self.assertNotIn(claim_key, composition)
        self.assertNotIn(claim_key, adapter_description)

    def _fresh_foundation_import(self):
        for module_name in list(sys.modules):
            if module_name in FOUNDATION_IMPORT_MODULES:
                del sys.modules[module_name]

        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in FOUNDATION_IMPORT_MODULES:
            importlib.import_module(module_name)


class PlanTaskContractReadinessTests(unittest.TestCase):
    READINESS_GOAL_ID = "plan-task-readiness-goal"

    PLAN_TASK_CONTRACT_SYMBOLS = (
        "GoalRequest",
        "RunRecord",
        "PlanRecord",
        "TaskRecord",
        "ActionRecord",
        "PLAN_STATUSES",
        "TASK_STATUSES",
        "ACTION_STATUSES",
        "RUN_STATUSES",
    )

    AGENT_RUNTIME_BOUNDARY_METHODS = (
        "create_draft_plan",
        "create_task",
        "create_action",
        "get_plan",
        "list_tasks",
        "list_actions",
        "transition_plan",
        "transition_task",
        "transition_action",
    )

    RUNTIME_STORE_BOUNDARY_METHODS = (
        "create_plan",
        "create_task",
        "create_action",
        "get_plan",
        "list_tasks",
        "list_actions",
        "transition_plan",
        "transition_task",
        "transition_action",
    )

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "plan_task_readiness.json"

    def test_runtime_contracts_expose_plan_task_action_primitives(self):
        runtime_contracts = importlib.import_module("core.contracts.runtime")

        for symbol in self.PLAN_TASK_CONTRACT_SYMBOLS:
            with self.subTest(symbol=symbol):
                self.assertTrue(hasattr(runtime_contracts, symbol))

    def test_next_phase_can_start_from_agent_runtime_and_store_boundaries(self):
        for method in self.AGENT_RUNTIME_BOUNDARY_METHODS:
            with self.subTest(layer="AgentRuntime", method=method):
                self.assertTrue(hasattr(AgentRuntime, method))

        for method in self.RUNTIME_STORE_BOUNDARY_METHODS:
            with self.subTest(layer="RuntimeStore", method=method):
                self.assertTrue(hasattr(RuntimeStore, method))

    def test_runtime_foundation_does_not_execute_plan_task_or_action(self):
        result = submit_runtime_goal(
            title="Foundation readiness goal",
            objective="Verify foundation stops at run submission",
            store_path=self.store_path,
            goal_id=self.READINESS_GOAL_ID,
        )
        payload = json.loads(self.store_path.read_text(encoding="utf-8"))

        self.assertTrue(result["ok"])
        self.assertEqual(result["run_status"], "pending")
        self.assertEqual(len(payload["runs"]), 1)
        self.assertEqual(payload["plans"], [])
        self.assertEqual(payload["tasks"], [])
        self.assertEqual(payload["actions"], [])

    def test_runtime_bridge_port_does_not_yet_expose_plan_task_execution(self):
        runtime_ports = importlib.import_module("core.ports.runtime")

        self.assertTrue(hasattr(runtime_ports.RuntimeBridgePort, "submit_run"))
        self.assertTrue(hasattr(runtime_ports.RuntimeBridgePort, "inspect_run"))
        self.assertFalse(hasattr(runtime_ports.RuntimeBridgePort, "create_task"))
        self.assertFalse(hasattr(runtime_ports.RuntimeBridgePort, "execute_action"))

    def test_plan_task_readiness_has_no_legacy_coupling(self):
        found = self.scanner.find_violations_matching(
            self.root,
            RUNTIME_FOUNDATION_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS
            | frozenset(
                {
                    "import:core.conversation_state",
                    "import:main",
                    "import:ai.ai_understanding",
                    "import:ai.planner",
                },
            ),
        )

        self.assertEqual(found, {})

    def test_plan_task_readiness_does_not_fake_execution_success(self):
        result = submit_runtime_goal(
            title="No fake execution",
            objective="Verify readiness does not claim execution",
            store_path=self.store_path,
            goal_id=self.READINESS_GOAL_ID,
        )

        self.assertEqual(result["run_status"], "pending")
        self.assertNotEqual(result["run_status"], "completed")
        self.assertFalse(result["summary"].get("task_execution_complete", False))
        self.assertFalse(result["summary"].get("action_execution_complete", False))


PLANNING_FOUNDATION_MODULE_PATHS = [
    "core/services/plan_draft.py",
    "core/services/task_draft.py",
    "core/services/action_draft.py",
    "core/services/planning_chain.py",
    "core/services/runtime_link.py",
]

PLANNING_FOUNDATION_LAYERS = {
    "plan_draft": ("core.services.plan_draft", {"PlanDraftService"}),
    "task_draft": ("core.services.task_draft", {"TaskDraftService"}),
    "action_draft": ("core.services.action_draft", {"ActionDraftService"}),
    "planning_chain": (
        "core.services.planning_chain",
        {
            "PlanningChain",
            "create_planning_chain",
            "describe_planning_chain",
        },
    ),
    "runtime_planning_harness": (
        "core.services.runtime_link",
        {"RuntimePlanningHarness"},
    ),
}

PLANNING_IMPORT_MODULES = (
    "core.services.plan_draft",
    "core.services.task_draft",
    "core.services.action_draft",
    "core.services.planning_chain",
    "core.services.runtime_link",
)

FORBIDDEN_EXECUTION_ACTION_KINDS = {
    "write_file",
    "shell",
    "execute",
    "run_command",
    "tool",
}


class PlanningPhaseExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "planning-phase-exit-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "planning_phase_exit_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)
        self.harness = RuntimePlanningHarness()
        self.chain = create_planning_chain()

    def _exit_goal(self):
        return GoalRequest(
            goal_id=self.EXIT_GOAL_ID,
            title="planning-phase-exit",
            objective="Verify planning foundation exit readiness",
            constraints=["no execution"],
            acceptance_criteria=["planning_exit_verified"],
        )

    def test_planning_foundation_inventory_is_complete(self):
        for relative_path in PLANNING_FOUNDATION_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        for layer_name, (module_name, symbols) in PLANNING_FOUNDATION_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

        chain_description = describe_planning_chain()
        self.assertEqual(chain_description["composition"], "planning_chain")
        self.assertFalse(chain_description["planning_complete"])
        self.assertFalse(chain_description["execution_complete"])

    def test_planning_foundation_supports_draft_chain_composition(self):
        goal = self._exit_goal()
        package = self.chain.compose(goal)

        self.assertEqual(package["plan_draft"]["service"], "plan_draft")
        self.assertEqual(package["task_draft"]["service"], "task_draft")
        self.assertEqual(package["action_draft"]["service"], "action_draft")
        self.assertEqual(package["plan_draft"]["draft"]["status"], "draft")
        self.assertTrue(package["task_draft"]["tasks"])
        self.assertTrue(package["action_draft"]["actions"])

    def test_planning_foundation_supports_runtime_run_persistence(self):
        result = self.harness.submit_and_plan(self.config, self._exit_goal())

        store = RuntimeStore(self.store_path)
        persisted = store.get_run(result["run_id"])

        self.assertTrue(result["ok"])
        self.assertIsNotNone(persisted)
        self.assertIsInstance(persisted, RunRecord)
        self.assertEqual(persisted.status, "pending")
        self.assertTrue(self.store_path.exists())

    def test_planning_foundation_supports_planning_package_from_persisted_run(self):
        goal = self._exit_goal()
        submission = RuntimeSubmissionHarness().submit_goal(self.config, goal)
        persisted = RuntimeStore(self.store_path).get_run(submission["run_id"])
        package = self.chain.compose(persisted)
        harness_result = self.harness.submit_and_plan(
            RuntimeLinkConfig(store_path=Path(self._tmpdir.name) / "harness_compare.json"),
            goal,
        )

        self.assertIsNotNone(persisted)
        self.assertEqual(package["run_id"], persisted.run_id)
        self.assertEqual(
            package["plan_draft"]["draft"]["run_id"],
            persisted.run_id,
        )
        self.assertEqual(
            harness_result["planning_package"]["plan_id"],
            package["plan_id"],
        )

    def test_planning_foundation_does_not_persist_plan_task_or_action_drafts(self):
        result = self.harness.submit_and_plan(self.config, self._exit_goal())
        store = RuntimeStore(self.store_path)
        payload = json.loads(self.store_path.read_text(encoding="utf-8"))

        self.assertFalse(result["persisted_plan"])
        self.assertEqual(len(payload["runs"]), 1)
        self.assertEqual(payload["plans"], [])
        self.assertEqual(payload["tasks"], [])
        self.assertEqual(payload["actions"], [])
        self.assertIsNone(store.get_plan(result["planning_package"]["plan_id"]))
        self.assertEqual(store.list_tasks(result["run_id"]), [])

    def test_planning_foundation_does_not_execute_tools_or_actions(self):
        result = self.harness.submit_and_plan(self.config, self._exit_goal())
        package = result["planning_package"]

        for task in package["task_draft"]["tasks"]:
            with self.subTest(task_id=task["task_id"]):
                self.assertFalse(task["executable"])
                self.assertFalse(task["completed"])

        for action in package["action_draft"]["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertEqual(action["kind"], READ_SUGGEST_KIND)
                self.assertEqual(action["risk_level"], "read")
                self.assertFalse(action["executable"])
                self.assertFalse(action["executed"])
                self.assertNotIn(action["kind"], FORBIDDEN_EXECUTION_ACTION_KINDS)

    def test_planning_foundation_does_not_claim_planning_or_execution_complete(self):
        result = self.harness.submit_and_plan(self.config, self._exit_goal())
        package = result["planning_package"]

        explicit_non_completion_keys = {
            "planning_complete",
            "execution_complete",
            "task_execution_complete",
            "action_execution_complete",
        }
        for claim_key in explicit_non_completion_keys:
            with self.subTest(claim_key=claim_key):
                if claim_key in result:
                    self.assertFalse(result[claim_key])
                if claim_key in package:
                    self.assertFalse(package[claim_key])
                if claim_key in package["plan_draft"]:
                    self.assertFalse(package["plan_draft"][claim_key])
                if claim_key in package["task_draft"]:
                    self.assertFalse(package["task_draft"][claim_key])
                if claim_key in package["action_draft"]:
                    self.assertFalse(package["action_draft"][claim_key])

        for claim_key in FORBIDDEN_SCOPE_CLAIM_KEYS - explicit_non_completion_keys:
            with self.subTest(claim_key=claim_key):
                self.assertNotIn(claim_key, result)
                self.assertNotIn(claim_key, package)
                self.assertNotIn(claim_key, package["plan_draft"])
                self.assertNotIn(claim_key, package["task_draft"])
                self.assertNotIn(claim_key, package["action_draft"])

    def test_planning_foundation_invalid_inputs_fail_closed(self):
        with self.assertRaises(ValueError):
            self.harness.submit_and_plan(
                RuntimeLinkConfig(store_path="   "),
                self._exit_goal(),
            )

        with self.assertRaises(ValueError):
            self.harness.submit_and_plan(self.config, object())

        with self.assertRaises(ValueError):
            self.chain.compose(object())

        self.assertFalse(self.store_path.exists())

    def test_planning_foundation_has_no_legacy_coupling(self):
        found = self.scanner.find_violations_matching(
            self.root,
            PLANNING_FOUNDATION_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS
            | frozenset(
                {
                    "import:core.conversation_state",
                    "import:main",
                    "dynamic_import:main",
                    "import:ai.ai_understanding",
                    "import:ai.planner",
                    "import:core.cognitive_selector",
                    "import:core.executor",
                },
            ),
        )

        self.assertEqual(found, {})

        before = set(sys.modules)
        self._fresh_planning_import()
        newly_loaded = set(sys.modules) - before
        forbidden = {
            name
            for name in newly_loaded
            if name in LEGACY_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_planning_foundation_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "planning-exit-import"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        self._fresh_planning_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def test_planning_foundation_services_compose_without_runtime_mutation(self):
        goal = self._exit_goal()
        plan_service = PlanDraftService()
        task_service = TaskDraftService()
        action_service = ActionDraftService()

        plan_draft = plan_service.draft_plan(goal)
        task_draft = task_service.draft_tasks(plan_draft)
        action_draft = action_service.draft_actions(task_draft)

        self.assertFalse(plan_draft["persisted"])
        self.assertFalse(task_draft["task_execution_complete"])
        self.assertFalse(action_draft["action_execution_complete"])
        self.assertFalse(self.store_path.exists())

    def _fresh_planning_import(self):
        for module_name in list(sys.modules):
            if module_name in PLANNING_IMPORT_MODULES:
                del sys.modules[module_name]

        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in PLANNING_IMPORT_MODULES:
            importlib.import_module(module_name)


ACTION_CONTRACT_REVIEW_MODULE_PATHS = [
    "core/services/action_materializer.py",
    "core/services/action_selection.py",
    "core/contracts/runtime.py",
]

APPROVED_MATERIALIZED_KINDS = frozenset(DRAFT_KIND_MAP.values())
DRAFT_ONLY_ACTION_VALUES = frozenset({"selected", "draft", "suggest"})


def _materialized_action_from_goal(goal):
    plan_draft = PlanDraftService().draft_plan(goal)
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    materialized = ActionMaterializer().materialize(selection)
    return selection, materialized, ActionRecord.from_dict(materialized["action"])


class ActionContractValidationReviewTests(unittest.TestCase):
    REVIEW_GOAL_ID = "action-contract-validation-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def _review_goal(self):
        return GoalRequest(
            goal_id=self.REVIEW_GOAL_ID,
            title="action-contract-validation",
            objective="Verify materialized ActionRecord contract compatibility",
            constraints=["no execution"],
            acceptance_criteria=["action_record_valid"],
        )

    def test_action_contract_review_inventory_includes_materializer(self):
        for relative_path in ACTION_CONTRACT_REVIEW_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        materializer = importlib.import_module("core.services.action_materializer")
        self.assertTrue(hasattr(materializer, "ActionMaterializer"))

    def test_materialized_action_from_draft_chain_is_valid_action_record(self):
        _, materialized, action = _materialized_action_from_goal(self._review_goal())

        self.assertIsInstance(action, ActionRecord)
        self.assertEqual(materialized["materialized_action_id"], action.action_id)
        self.assertEqual(materialized["draft_action_id"], f"action-draft-task-draft-plan-draft-{self.REVIEW_GOAL_ID}-0")

    def test_materialized_action_uses_contract_valid_status_and_kind(self):
        _, _, action = _materialized_action_from_goal(self._review_goal())

        self.assertIn(action.status, ACTION_STATUSES)
        self.assertIn(action.kind, APPROVED_MATERIALIZED_KINDS)
        self.assertEqual(action.status, "proposed")
        self.assertEqual(action.kind, "ask_user")
        self.assertEqual(action.risk_level, "read")
        self.assertIn(action.risk_level, RISK_LEVELS)

    def test_no_draft_only_values_reach_materialized_action_record(self):
        selection, materialized, action = _materialized_action_from_goal(self._review_goal())

        self.assertEqual(selection["selected_action"]["status"], "selected")
        self.assertEqual(selection["selected_action"]["kind"], "suggest")

        for field_name in ("status", "kind"):
            with self.subTest(field_name=field_name):
                self.assertNotIn(getattr(action, field_name), DRAFT_ONLY_ACTION_VALUES)

        action_payload = materialized["action"]
        for value in action_payload.values():
            if isinstance(value, str):
                with self.subTest(value=value):
                    self.assertNotIn(value, DRAFT_ONLY_ACTION_VALUES)

    def test_materialization_review_has_no_fake_execution_state(self):
        _, materialized, action = _materialized_action_from_goal(self._review_goal())

        self.assertFalse(materialized["persisted"])
        self.assertFalse(materialized["executed"])
        self.assertFalse(materialized["action_execution_complete"])
        self.assertNotIn("execution_complete", materialized)
        self.assertNotEqual(action.status, "completed")
        self.assertNotEqual(action.status, "running")


if __name__ == "__main__":
    unittest.main()
