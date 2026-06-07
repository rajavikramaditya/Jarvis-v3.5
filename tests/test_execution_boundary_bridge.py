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
}


def _policy_execution_review():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-execution-boundary-bridge-1",
            title="Execution boundary bridge goal",
            objective="Review execution boundary dry-run path",
            constraints=["no execution"],
            acceptance_criteria=["execution_boundary_reviewed"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    materialized = ActionMaterializer().materialize(selection)
    approval_review = ActionApprovalBridge().review(materialized)
    return PolicyExecutionBridge().review_readiness(approval_review)


class _TrackingProvider:
    def __init__(self, specs):
        self.specs = specs
        self.invoked = 0

    def describe_tools(self, scope=None):
        return [dict(spec) for spec in self.specs]

    def invoke(self, call):
        self.invoked += 1
        return {"success": True}


class ExecutionBoundaryBridgeTests(unittest.TestCase):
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
        self.boundary = ExecutionBoundary(
            tool_invoker,
            audit_log=None,
            ledger=None,
            sandbox_service=None,
        )
        self.bridge = ExecutionBoundaryBridge(
            execution_boundary=self.boundary,
            approval_service=approval_service,
        )

    def test_valid_policy_reviewed_action_reaches_execution_boundary(self):
        policy_review = _policy_execution_review()
        result = self.bridge.review(policy_review)

        self.assertEqual(result["service"], "execution_boundary_bridge")
        self.assertEqual(result["action_id"], policy_review["action_id"])
        self.assertTrue(result["review_only"])
        self.assertTrue(result["dry_run"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["persisted"])
        self.assertEqual(result["boundary"]["status"], "dry_run")
        self.assertTrue(result["boundary"]["allowed"])
        self.assertEqual(result["boundary"]["reason"], "read_allowed")
        self.assertEqual(self.provider.invoked, 0)

    def test_dry_run_remains_true(self):
        result = self.bridge.review(_policy_execution_review())

        self.assertTrue(result["dry_run"])
        self.assertEqual(result["boundary"]["status"], "dry_run")

    def test_executed_remains_false(self):
        result = self.bridge.review(_policy_execution_review())

        self.assertFalse(result["executed"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["approval_mutated"])

    def test_review_result_is_deterministic(self):
        policy_review = _policy_execution_review()

        first = self.bridge.review(policy_review)
        second = self.bridge.review(policy_review)

        self.assertEqual(first, second)

    def test_invalid_input_fails_closed(self):
        policy_review = _policy_execution_review()
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "policy_execution_bridge"},
            dict(policy_review, review_only=False),
            dict(policy_review, executed=True),
            dict(policy_review, dry_run=True),
            dict(policy_review, ready=False),
            dict(policy_review, blocked=True),
            dict(policy_review, executable=True),
            dict(policy_review, readiness={"safe": False}),
            dict(policy_review, policy="read"),
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.review(subject)

    def test_review_has_no_execution_claims(self):
        result = self.bridge.review(_policy_execution_review())

        self.assertNotIn("ok", result)
        self.assertNotIn("success", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, result)

    def test_review_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.bridge.review(_policy_execution_review())

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")
        self.assertFalse(self.approval_path.exists())

    def test_review_does_not_mutate_approval_state(self):
        policy_review = _policy_execution_review()
        before = self._approval_state()

        self.bridge.review(policy_review)

        after = self._approval_state()
        self.assertEqual(before, after)

    def test_execution_boundary_bridge_has_no_forbidden_imports(self):
        source = (self.root / "core/services/execution_boundary_bridge.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.services.execution_boundary", joined)
        self.assertIn("core.services.tool_invoker", joined)
        self.assertIn("core.services.tool_registry", joined)
        self.assertNotIn("core.services.runtime", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("ai.reasoning_engine", joined)
        self.assertNotIn("core.services.sandbox", joined)

    def test_importing_execution_boundary_bridge_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.execution_boundary_bridge"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_boundary_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
