import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest
from core.services.action_approval_bridge import ActionApprovalBridge
from core.services.action_draft import ActionDraftService
from core.services.action_materializer import ActionMaterializer
from core.services.action_selection import ActionSelectionService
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
    "execution_complete",
    "action_execution_complete",
}


def _action_selection_output():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-execution-dry-run-harness-1",
            title="Execution dry-run harness goal",
            objective="Compose execution dry-run review chain",
            constraints=["no execution"],
            acceptance_criteria=["dry_run_reviewed"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    return ActionSelectionService().select_next(action_draft)


def _selection_with(selected_action, **overrides):
    base = {
        "service": "action_selection",
        "plan_id": "plan-1",
        "run_id": "run-1",
        "selection_index": 0,
        "selected_action": selected_action,
        "persisted": False,
        "action_execution_complete": False,
        "executed": False,
    }
    base.update(overrides)
    return base


def _safe_selected_action(**overrides):
    action = {
        "action_id": "action-draft-task-1",
        "task_id": "task-1",
        "plan_id": "plan-1",
        "run_id": "run-1",
        "kind": "suggest",
        "status": "selected",
        "risk_level": "read",
        "summary": "Suggest approach",
        "executable": False,
        "executed": False,
        "requires_approval": False,
        "created_at": "action-draft-at-task-1",
        "selected_at": "action-selected-at-action-draft-task-1",
    }
    action.update(overrides)
    return action


class _TrackingProvider:
    def __init__(self, specs):
        self.specs = specs
        self.invoked = 0

    def describe_tools(self, scope=None):
        return [dict(spec) for spec in self.specs]

    def invoke(self, call):
        self.invoked += 1
        return {"success": True}


class ExecutionDryRunHarnessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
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
        approval_service = ApprovalService(self.approval_path)
        registry = ToolRegistryService()
        registry.register_provider("legacy", self.provider)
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
        self.harness = ExecutionDryRunHarness(
            materializer=ActionMaterializer(),
            approval_bridge=ActionApprovalBridge(approval_service=approval_service),
            policy_bridge=PolicyExecutionBridge(approval_service=approval_service),
            boundary_bridge=ExecutionBoundaryBridge(
                execution_boundary=boundary,
                approval_service=approval_service,
            ),
            approval_service=approval_service,
        )

    def test_valid_selected_action_produces_full_dry_run_package(self):
        selection = _action_selection_output()
        result = self.harness.review(selection)

        self.assertEqual(result["service"], "execution_dry_run_harness")
        self.assertEqual(result["plan_id"], selection["plan_id"])
        self.assertEqual(result["run_id"], selection["run_id"])
        self.assertEqual(
            result["materialized_action"]["service"],
            "action_materializer",
        )
        self.assertEqual(
            result["approval_review"]["service"],
            "action_approval_bridge",
        )
        self.assertEqual(
            result["policy_review"]["service"],
            "policy_execution_bridge",
        )
        self.assertEqual(
            result["boundary_review"]["service"],
            "execution_boundary_bridge",
        )

    def test_dry_run_true_executed_false(self):
        result = self.harness.review(_action_selection_output())

        self.assertTrue(result["dry_run"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["execution_complete"])
        self.assertFalse(result["persisted"])
        self.assertTrue(result["review_only"])
        self.assertTrue(result["boundary_review"]["dry_run"])
        self.assertFalse(result["boundary_review"]["executed"])

    def test_approval_policy_boundary_reviews_included(self):
        result = self.harness.review(_action_selection_output())

        self.assertIn("materialized_action", result)
        self.assertIn("approval_review", result)
        self.assertIn("policy_review", result)
        self.assertIn("boundary_review", result)
        self.assertEqual(
            result["approval_review"]["action_id"],
            result["materialized_action"]["materialized_action_id"],
        )
        self.assertEqual(
            result["policy_review"]["action_id"],
            result["approval_review"]["action_id"],
        )
        self.assertEqual(
            result["boundary_review"]["action_id"],
            result["policy_review"]["action_id"],
        )
        self.assertTrue(result["policy_review"]["ready"])
        self.assertEqual(result["boundary_review"]["boundary"]["status"], "dry_run")

    def test_invalid_input_fails_closed(self):
        selection = _action_selection_output()
        invalid_inputs = [
            None,
            {},
            object(),
            42,
            {"service": "action_draft"},
            dict(selection, executed=True),
            dict(selection, action_execution_complete=True),
            dict(selection, persisted=True),
            dict(selection, selected_action=None),
            _selection_with(_safe_selected_action(status="proposed")),
            _selection_with(_safe_selected_action(executable=True)),
            _selection_with(_safe_selected_action(risk_level="local_write")),
            _selection_with(_safe_selected_action(kind="shell")),
        ]

        for subject in invalid_inputs:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.harness.review(subject)

    def test_review_does_not_mutate_approval_state(self):
        selection = _action_selection_output()
        before = self._approval_state()

        self.harness.review(selection)

        after = self._approval_state()
        self.assertEqual(before, after)
        self.assertFalse(self.approval_path.exists())

    def test_review_has_no_provider_invocation(self):
        self.harness.review(_action_selection_output())

        self.assertEqual(self.provider.invoked, 0)

    def test_review_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.harness.review(_action_selection_output())

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_review_has_no_execution_claims(self):
        result = self.harness.review(_action_selection_output())

        self.assertNotIn("ok", result)
        self.assertNotIn("success", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                if key == "execution_complete":
                    self.assertFalse(result[key])
                else:
                    self.assertNotIn(key, result)

    def test_review_result_is_deterministic(self):
        selection = _action_selection_output()

        first = self.harness.review(selection)
        second = self.harness.review(selection)

        self.assertEqual(first, second)

    def test_execution_dry_run_harness_has_no_forbidden_imports(self):
        source = (self.root / "core/services/execution_dry_run_harness.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.services.action_materializer", joined)
        self.assertIn("core.services.action_approval_bridge", joined)
        self.assertIn("core.services.policy_execution_bridge", joined)
        self.assertIn("core.services.execution_boundary_bridge", joined)
        self.assertNotIn("core.services.runtime", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("from core.services.tool_invoker import", joined)
        self.assertNotIn("from core.services.execution_boundary import", joined)
        self.assertNotIn("ai.reasoning_engine", joined)

    def test_importing_execution_dry_run_harness_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.execution_dry_run_harness"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_dry_run_harness")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
