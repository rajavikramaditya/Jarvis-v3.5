import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest
from core.services.action_approval_bridge import ActionApprovalBridge
from core.services.action_draft import ActionDraftService, READ_SUGGEST_KIND
from core.services.action_materializer import ActionMaterializer, MATERIALIZED_STATUS
from core.services.action_selection import ActionSelectionService, SELECTED_STATUS
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.execution_boundary import ExecutionBoundary
from core.services.execution_boundary_bridge import ExecutionBoundaryBridge
from core.services.execution_dry_run_harness import ExecutionDryRunHarness
from core.services.plan_draft import PlanDraftService
from core.services.policy import PolicyService
from core.services.policy_execution_bridge import PolicyExecutionBridge
from core.services.task_draft import TaskDraftService
from core.services.tool_invoker import ToolInvoker
from core.services.tool_registry import ToolRegistryService
from tests.test_voice_boundaries import (
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
)


EXECUTION_DRY_RUN_MODULE_PATHS = [
    "core/services/action_materializer.py",
    "core/services/action_approval_bridge.py",
    "core/services/policy_execution_bridge.py",
    "core/services/execution_boundary_bridge.py",
    "core/services/execution_dry_run_harness.py",
]

EXECUTION_DRY_RUN_LAYERS = {
    "action_materializer": (
        "core.services.action_materializer",
        {"ActionMaterializer"},
    ),
    "action_approval_bridge": (
        "core.services.action_approval_bridge",
        {"ActionApprovalBridge"},
    ),
    "policy_execution_bridge": (
        "core.services.policy_execution_bridge",
        {"PolicyExecutionBridge"},
    ),
    "execution_boundary_bridge": (
        "core.services.execution_boundary_bridge",
        {"ExecutionBoundaryBridge"},
    ),
    "execution_dry_run_harness": (
        "core.services.execution_dry_run_harness",
        {"ExecutionDryRunHarness"},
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
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
    "action_execution_complete",
}

EXECUTION_DRY_RUN_IMPORT_MODULES = (
    "core.services.action_materializer",
    "core.services.action_approval_bridge",
    "core.services.policy_execution_bridge",
    "core.services.execution_boundary_bridge",
    "core.services.execution_dry_run_harness",
)


def _exit_goal(goal_id="execution-dry-run-exit-goal"):
    return GoalRequest(
        goal_id=goal_id,
        title="execution-dry-run-exit",
        objective="Verify execution dry-run bridge exit readiness",
        constraints=["no execution"],
        acceptance_criteria=["execution_dry_run_verified"],
    )


class _TrackingProvider:
    def __init__(self, specs):
        self.specs = specs
        self.invoked = 0

    def describe_tools(self, scope=None):
        return [dict(spec) for spec in self.specs]

    def invoke(self, call):
        self.invoked += 1
        return {"success": True}


def _build_harness(approval_path, provider):
    approval_service = ApprovalService(approval_path)
    registry = ToolRegistryService()
    registry.register_provider("legacy", provider)
    tool_invoker = ToolInvoker(
        registry=registry,
        policy=PolicyService(),
        approval_gate=ApprovalGate(approval_service),
        action_approval_linker=ActionApprovalLinker(approval_service),
    )
    boundary = ExecutionBoundary(
        tool_invoker,
        audit_log=None,
        ledger=None,
        sandbox_service=None,
    )
    return ExecutionDryRunHarness(
        materializer=ActionMaterializer(),
        approval_bridge=ActionApprovalBridge(approval_service=approval_service),
        policy_bridge=PolicyExecutionBridge(approval_service=approval_service),
        boundary_bridge=ExecutionBoundaryBridge(
            execution_boundary=boundary,
            approval_service=approval_service,
        ),
        approval_service=approval_service,
    )


def _full_execution_dry_run_chain(harness):
    goal = _exit_goal()
    plan_draft = PlanDraftService().draft_plan(goal)
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    package = harness.review(selection)
    return goal, plan_draft, task_draft, action_draft, selection, package


class ExecutionDryRunExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "execution-dry-run-exit-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.provider = _TrackingProvider(
            [
                {
                    "name": "legacy.file.exists",
                    "operation": "exists",
                    "risk_level": "read",
                },
            ],
        )
        self.harness = _build_harness(self.approval_path, self.provider)

    def test_execution_dry_run_inventory_is_complete(self):
        for relative_path in EXECUTION_DRY_RUN_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        for layer_name, (module_name, symbols) in EXECUTION_DRY_RUN_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_execution_dry_run_chain_from_selection_to_harness(self):
        goal, plan_draft, task_draft, action_draft, selection, package = (
            _full_execution_dry_run_chain(self.harness)
        )

        self.assertEqual(plan_draft["draft"]["run_id"], goal.goal_id)
        self.assertEqual(task_draft["run_id"], goal.goal_id)
        self.assertEqual(action_draft["run_id"], goal.goal_id)
        self.assertEqual(selection["run_id"], goal.goal_id)
        self.assertEqual(package["run_id"], goal.goal_id)
        self.assertEqual(package["service"], "execution_dry_run_harness")
        self.assertEqual(
            package["materialized_action"]["service"],
            "action_materializer",
        )
        self.assertEqual(
            package["approval_review"]["service"],
            "action_approval_bridge",
        )
        self.assertEqual(
            package["policy_review"]["service"],
            "policy_execution_bridge",
        )
        self.assertEqual(
            package["boundary_review"]["service"],
            "execution_boundary_bridge",
        )

    def test_execution_dry_run_all_reviews_remain_dry_run_not_executed(self):
        _, _, _, _, selection, package = _full_execution_dry_run_chain(self.harness)

        self.assertTrue(package["dry_run"])
        self.assertFalse(package["executed"])
        self.assertFalse(package["execution_complete"])
        self.assertFalse(package["persisted"])
        self.assertTrue(package["review_only"])
        self.assertEqual(
            selection["selected_action"]["status"],
            SELECTED_STATUS,
        )
        self.assertEqual(
            package["materialized_action"]["action"]["status"],
            MATERIALIZED_STATUS,
        )
        self.assertTrue(package["policy_review"]["ready"])
        self.assertEqual(package["boundary_review"]["boundary"]["status"], "dry_run")
        self.assertFalse(package["boundary_review"]["executed"])

    def test_execution_dry_run_does_not_persist_or_mutate_approvals(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before_files = set(Path(self._tmpdir.name).iterdir())
        before_approvals = self._approval_state()

        _full_execution_dry_run_chain(self.harness)

        after_files = set(Path(self._tmpdir.name).iterdir())
        after_approvals = self._approval_state()
        self.assertEqual(before_files, after_files)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")
        self.assertEqual(before_approvals, after_approvals)
        self.assertFalse(self.approval_path.exists())

    def test_execution_dry_run_does_not_invoke_providers(self):
        _full_execution_dry_run_chain(self.harness)

        self.assertEqual(self.provider.invoked, 0)

    def test_execution_dry_run_does_not_claim_completion(self):
        _, plan_draft, task_draft, action_draft, selection, package = (
            _full_execution_dry_run_chain(self.harness)
        )

        explicit_non_completion = {
            "execution_complete",
            "action_execution_complete",
            "executed",
        }
        for claim_key in explicit_non_completion:
            with self.subTest(claim_key=claim_key):
                if claim_key in package:
                    self.assertFalse(package[claim_key])
                if claim_key in selection:
                    self.assertFalse(selection[claim_key])
                if claim_key in action_draft:
                    self.assertFalse(action_draft[claim_key])

        for claim_key in FORBIDDEN_COMPLETION_CLAIMS - explicit_non_completion:
            with self.subTest(claim_key=claim_key):
                self.assertNotIn(claim_key, package)
                self.assertNotIn(claim_key, selection)

        for task in task_draft["tasks"]:
            with self.subTest(task_id=task["task_id"]):
                self.assertFalse(task["completed"])

        self.assertNotIn("verification_complete", package)
        self.assertNotIn("success", package)

    def test_execution_dry_run_does_not_fake_execution_success(self):
        _, _, _, _, selection, package = _full_execution_dry_run_chain(self.harness)

        self.assertFalse(package["executed"])
        self.assertFalse(selection["executed"])
        self.assertTrue(package["dry_run"])
        self.assertEqual(package["boundary_review"]["boundary"]["status"], "dry_run")
        self.assertNotEqual(
            package["materialized_action"]["action"]["status"],
            "completed",
        )

    def test_execution_dry_run_actions_remain_read_safe(self):
        _, _, _, action_draft, selection, package = _full_execution_dry_run_chain(
            self.harness,
        )

        for action in action_draft["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertEqual(action["kind"], READ_SUGGEST_KIND)
                self.assertEqual(action["risk_level"], "read")

        selected = selection["selected_action"]
        self.assertEqual(selected["risk_level"], "read")
        self.assertEqual(package["materialized_action"]["action"]["risk_level"], "read")
        self.assertNotIn("shell", selected["kind"])
        self.assertNotIn("write", selected["kind"])

    def test_execution_dry_run_has_no_legacy_coupling(self):
        found = self.scanner.find_violations_matching(
            self.root,
            EXECUTION_DRY_RUN_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS
            | frozenset(
                {
                    "import:core.conversation_state",
                    "import:main",
                    "dynamic_import:main",
                    "import:ai.ai_understanding",
                    "import:ai.planner",
                    "import:core.executor",
                    "import:core.services.runtime",
                    "import:core.services.runtime_store",
                },
            ),
        )

        self.assertEqual(found, {})

        before = set(sys.modules)
        self._fresh_execution_dry_run_import()
        newly_loaded = set(sys.modules) - before
        forbidden = {
            name
            for name in newly_loaded
            if name in LEGACY_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_execution_dry_run_harness_wires_all_bridge_layers(self):
        _, _, _, _, selection, package = _full_execution_dry_run_chain(self.harness)

        self.assertEqual(
            package["approval_review"]["action_id"],
            package["materialized_action"]["materialized_action_id"],
        )
        self.assertEqual(
            package["policy_review"]["action_id"],
            package["approval_review"]["action_id"],
        )
        self.assertEqual(
            package["boundary_review"]["action_id"],
            package["policy_review"]["action_id"],
        )
        self.assertEqual(package["plan_id"], selection["plan_id"])
        self.assertEqual(package["run_id"], selection["run_id"])

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))

    def _fresh_execution_dry_run_import(self):
        for module_name in list(sys.modules):
            if module_name in EXECUTION_DRY_RUN_IMPORT_MODULES:
                del sys.modules[module_name]

        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in EXECUTION_DRY_RUN_IMPORT_MODULES:
            importlib.import_module(module_name)


if __name__ == "__main__":
    unittest.main()
