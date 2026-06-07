import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import ActionRecord, GoalRequest
from core.services.action_approval_bridge import ActionApprovalBridge
from core.services.action_draft import ActionDraftService
from core.services.action_materializer import ActionMaterializer
from core.services.action_selection import ActionSelectionService
from core.services.approvals import ApprovalService
from core.services.plan_draft import PlanDraftService
from core.services.policy_execution_bridge import PolicyExecutionBridge
from core.services.task_draft import TaskDraftService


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
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.sandbox",
}


EXECUTION_CLAIM_KEYS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "execution_complete",
}


def _approval_review():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-policy-execution-bridge-1",
            title="Policy execution bridge goal",
            objective="Review execution readiness path",
            constraints=["no execution"],
            acceptance_criteria=["execution_readiness_reviewed"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    materialized = ActionMaterializer().materialize(selection)
    return ActionApprovalBridge().review(materialized)


def _write_risk_approval_review():
    action = ActionRecord(
        action_id="materialized-write-action-1",
        task_id="task-write-1",
        kind="ask_user",
        status="proposed",
        risk_level="local_write",
        created_at="materialized-at-write-action-1",
    )
    return ActionApprovalBridge().review(action)


class PolicyExecutionBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        approval_service = ApprovalService(self.approval_path)
        self.bridge = PolicyExecutionBridge(approval_service=approval_service)

    def test_valid_approval_review_enters_policy_execution_readiness_path(self):
        approval_review = _approval_review()
        result = self.bridge.review_readiness(approval_review)

        self.assertEqual(result["service"], "policy_execution_bridge")
        self.assertEqual(result["action_id"], approval_review["action_id"])
        self.assertEqual(result["task_id"], approval_review["task_id"])
        self.assertTrue(result["review_only"])
        self.assertFalse(result["executable"])
        self.assertTrue(result["ready"])
        self.assertFalse(result["blocked"])
        self.assertEqual(result["reason"], "read_safe")
        self.assertEqual(result["policy"]["risk_level"], "read")
        self.assertTrue(result["gate"]["allowed"])
        self.assertTrue(result["readiness"]["safe"])

    def test_write_risk_approval_review_remains_blocked(self):
        approval_review = _write_risk_approval_review()
        result = self.bridge.review_readiness(approval_review)

        self.assertFalse(result["ready"])
        self.assertTrue(result["blocked"])
        self.assertFalse(result["executable"])
        self.assertEqual(result["reason"], "approval_required")
        self.assertFalse(result["readiness"]["safe"])

    def test_readiness_result_is_deterministic(self):
        approval_review = _approval_review()

        first = self.bridge.review_readiness(approval_review)
        second = self.bridge.review_readiness(approval_review)

        self.assertEqual(first, second)

    def test_invalid_input_fails_closed(self):
        approval_review = _approval_review()
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "action_approval_bridge"},
            dict(approval_review, review_only=False),
            dict(approval_review, executed=True),
            dict(approval_review, action_execution_complete=True),
            dict(approval_review, approval_mutated=True),
            dict(approval_review, policy="read"),
            dict(approval_review, gate="allowed"),
            dict(approval_review, policy={"requires_approval": False}),
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.review_readiness(subject)

    def test_review_has_no_execution_or_fake_success_claims(self):
        result = self.bridge.review_readiness(_approval_review())

        self.assertFalse(result["executed"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["executable"])
        self.assertNotIn("ok", result)
        self.assertNotIn("success", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, result)

    def test_review_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.bridge.review_readiness(_approval_review())

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")
        self.assertFalse(self.approval_path.exists())

    def test_review_does_not_mutate_approval_state(self):
        approval_review = _approval_review()
        before = self._approval_state()

        self.bridge.review_readiness(approval_review)

        after = self._approval_state()
        self.assertEqual(before, after)

    def test_policy_execution_bridge_has_no_forbidden_imports(self):
        source = (self.root / "core/services/policy_execution_bridge.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.services.policy", joined)
        self.assertIn("core.services.approval_gate", joined)
        self.assertIn("core.services.approvals", joined)
        self.assertNotIn("core.services.tool_invoker", joined)
        self.assertNotIn("core.services.execution_boundary", joined)
        self.assertNotIn("core.services.runtime", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("ai.reasoning_engine", joined)

    def test_importing_policy_execution_bridge_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.policy_execution_bridge"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.policy_execution_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
