import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord, GoalRequest
from core.services.action_approval_bridge import ActionApprovalBridge
from core.services.action_draft import ActionDraftService
from core.services.action_materializer import ActionMaterializer
from core.services.action_selection import ActionSelectionService
from core.services.approvals import ApprovalService
from core.services.execution_prepare_bridge import ExecutionPrepareBridge
from core.services.execution_readiness_bridge import ExecutionReadinessBridge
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
    "core.services.tool_registry",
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


def _approval_review():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-execution-readiness-bridge-1",
            title="Execution readiness bridge goal",
            objective="Review execution readiness from prepare package",
            constraints=["no execution"],
            acceptance_criteria=["execution_readiness_reviewed"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    materialized = ActionMaterializer().materialize(selection)
    return ActionApprovalBridge().review(materialized)


def _prepare_package_from_policy_review():
    return ExecutionPrepareBridge().prepare(
        PolicyExecutionBridge().review_readiness(_approval_review()),
    )


def _prepare_package(kind="ask_user", **overrides):
    action = {
        "action_id": "materialized-action-1",
        "task_id": "task-1",
        "kind": kind,
        "status": "proposed",
        "risk_level": "read",
        "created_at": "materialized-at-action-1",
    }
    action.update(overrides)
    return ExecutionPrepareBridge().prepare(ActionRecord(**action))


def _fake_prepare_package(**overrides):
    package = _prepare_package()
    package.update(overrides)
    return package


class ExecutionReadinessBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.bridge = ExecutionReadinessBridge(
            approval_service=ApprovalService(self.approval_path),
        )

    def test_ask_user_prepare_package_readiness_reviewed(self):
        package = _prepare_package(kind="ask_user")
        result = self.bridge.review_readiness(package)

        self.assertEqual(result["service"], "execution_readiness_bridge")
        self.assertEqual(result["action_id"], package["action_id"])
        self.assertTrue(result["ready"])
        self.assertFalse(result["blocked"])
        self.assertEqual(result["reason"], "readiness_read_safe")
        self.assertEqual(result["derived_operation"], "ask_user")
        self.assertEqual(result["derived_tool_name"], "jarvis.action.ask_user")
        self.assertFalse(result["requires_approval"])
        self.assertTrue(result["review_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["execution_complete"])

    def test_verify_prepare_package_readiness_reviewed(self):
        package = _prepare_package(kind="verify")
        result = self.bridge.review_readiness(package)

        self.assertTrue(result["ready"])
        self.assertFalse(result["blocked"])
        self.assertEqual(result["derived_operation"], "verify")
        self.assertEqual(result["derived_tool_name"], "jarvis.action.verify")
        self.assertFalse(result["executable"])

    def test_policy_chain_prepare_package_readiness_reviewed(self):
        package = _prepare_package_from_policy_review()
        result = self.bridge.review_readiness(package)

        self.assertTrue(result["ready"])
        self.assertFalse(result["blocked"])
        self.assertEqual(result["derived_operation"], package["action_kind"])

    def test_file_write_prepare_package_blocked_without_approval(self):
        package = _prepare_package(kind="file_write", risk_level="local_write")
        result = self.bridge.review_readiness(package)

        self.assertFalse(result["ready"])
        self.assertTrue(result["blocked"])
        self.assertEqual(result["reason"], "approval_required")
        self.assertTrue(result["requires_approval"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])

    def test_file_write_prepare_package_ready_when_approval_exists(self):
        action_id = "materialized-file-write-1"
        approval_service = ApprovalService(self.approval_path)
        approval_service.record_decision(
            ApprovalDecision(
                approval_id=action_id,
                decision="approved",
                rationale="test approval",
                decided_by="tester",
            ),
        )
        bridge = ExecutionReadinessBridge(approval_service=approval_service)
        package = _prepare_package(
            action_id=action_id,
            kind="file_write",
            risk_level="local_write",
        )

        result = bridge.review_readiness(package)

        self.assertTrue(result["ready"])
        self.assertFalse(result["blocked"])
        self.assertEqual(result["reason"], "readiness_approved")
        self.assertFalse(result["executable"])

    def test_shell_exec_and_code_run_blocked_or_rejected(self):
        for kind in ("shell_exec", "code_run"):
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    self.bridge.review_readiness(
                        _fake_prepare_package(action_kind=kind, derived_operation=kind),
                    )

    def test_readiness_result_is_deterministic(self):
        package = _prepare_package_from_policy_review()

        first = self.bridge.review_readiness(package)
        second = self.bridge.review_readiness(package)

        self.assertEqual(first, second)

    def test_invalid_input_fails_closed(self):
        package = _prepare_package_from_policy_review()
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "execution_prepare_bridge"},
            dict(package, review_only=False),
            dict(package, executed=True),
            dict(package, execution_complete=True),
            dict(package, executable=True),
            dict(package, persisted=True),
            dict(package, derived_operation="exists"),
            dict(package, action_kind="shell_exec"),
            {key: value for key, value in package.items() if key != "action_id"},
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.review_readiness(subject)

    def test_readiness_has_no_execution_claims(self):
        result = self.bridge.review_readiness(_prepare_package())

        self.assertNotIn("ok", result)
        self.assertNotIn("success", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                if key == "execution_complete":
                    self.assertFalse(result[key])
                else:
                    self.assertNotIn(key, result)

    def test_readiness_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.bridge.review_readiness(_prepare_package_from_policy_review())

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_readiness_does_not_mutate_approval_state(self):
        package = _prepare_package(kind="file_write", risk_level="local_write")
        before = self._approval_state()

        self.bridge.review_readiness(package)

        after = self._approval_state()
        self.assertEqual(before, after)
        self.assertFalse(self.approval_path.exists())

    def test_readiness_does_not_invoke_providers(self):
        source = (
            self.root / "core/services/execution_readiness_bridge.py"
        ).read_text(encoding="utf-8")

        self.bridge.review_readiness(_prepare_package())

        self.assertNotIn("invoke", source)
        self.assertNotIn("ToolRegistry", source)
        self.assertNotIn("ToolInvoker", source)

    def test_execution_readiness_bridge_has_no_forbidden_imports(self):
        source = (
            self.root / "core/services/execution_readiness_bridge.py"
        ).read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.contracts.runtime", joined)
        self.assertIn("core.services.policy", joined)
        self.assertIn("core.services.approval_gate", joined)
        self.assertIn("core.services.approvals", joined)
        self.assertNotIn("core.services.tool_invoker", joined)
        self.assertNotIn("from core.services.execution_boundary import", joined)
        self.assertNotIn("core.services.runtime", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("ai.reasoning_engine", joined)

    def test_importing_execution_readiness_bridge_does_not_import_forbidden_modules(
        self,
    ):
        for module_name in {"core.services.execution_readiness_bridge"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_readiness_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
