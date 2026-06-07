import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord
from core.services.approvals import ApprovalService
from core.services.execution_authorize_bridge import ExecutionAuthorizeBridge
from core.services.execution_invoke_plan_bridge import ExecutionInvokePlanBridge
from core.services.execution_prepare_bridge import ExecutionPrepareBridge
from core.services.execution_readiness_bridge import ExecutionReadinessBridge
from core.services.execution_readiness_harness import ExecutionReadinessHarness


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
    "core.services.policy",
    "core.services.approval_gate",
    "core.services.approvals",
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


def _read_action(kind="ask_user", **overrides):
    action = {
        "action_id": "materialized-action-1",
        "task_id": "task-1",
        "kind": kind,
        "status": "proposed",
        "risk_level": "read",
        "created_at": "materialized-at-action-1",
    }
    action.update(overrides)
    return ActionRecord(**action)


def _build_harness(approval_path):
    approval_service = ApprovalService(approval_path)
    return ExecutionReadinessHarness(
        prepare_bridge=ExecutionPrepareBridge(),
        readiness_bridge=ExecutionReadinessBridge(approval_service=approval_service),
        approval_service=approval_service,
    )


class ExecutionInvokePlanBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.harness = _build_harness(self.approval_path)
        self.authorize_bridge = ExecutionAuthorizeBridge()
        self.bridge = ExecutionInvokePlanBridge()

    def _authorization_review(self, kind="ask_user", **overrides):
        harness_package = self.harness.review(_read_action(kind=kind, **overrides))
        return self.authorize_bridge.review_authorization(harness_package)

    def test_authorized_read_review_produces_invoke_plan_review_only(self):
        authorization = self._authorization_review(kind="ask_user")
        result = self.bridge.review_invoke_plan(authorization)

        self.assertEqual(result["service"], "execution_invoke_plan_bridge")
        self.assertTrue(result["invoke_planned"])
        self.assertFalse(result["blocked"])
        self.assertEqual(result["reason"], "invoke_plan_ready_review")
        self.assertEqual(result["authorization_status"], "authorized")
        self.assertEqual(result["derived_operation"], "ask_user")
        self.assertEqual(result["derived_tool_name"], "jarvis.action.ask_user")
        self.assertTrue(result["review_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["execution_complete"])

    def test_invoke_planned_does_not_mean_executable(self):
        authorization = self._authorization_review(kind="verify")
        result = self.bridge.review_invoke_plan(authorization)

        self.assertTrue(result["invoke_planned"])
        self.assertTrue(authorization["authorized"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["execution_complete"])

    def test_blocked_authorization_stays_blocked(self):
        authorization = self._authorization_review(
            kind="file_write",
            risk_level="local_write",
        )
        result = self.bridge.review_invoke_plan(authorization)

        self.assertFalse(authorization["authorized"])
        self.assertTrue(authorization["blocked"])
        self.assertFalse(result["invoke_planned"])
        self.assertTrue(result["blocked"])
        self.assertEqual(result["reason"], "approval_required")
        self.assertEqual(result["authorization_status"], "blocked")
        self.assertFalse(result["executable"])

    def test_file_write_with_approval_invoke_planned_review_only(self):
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
        harness = _build_harness(self.approval_path)
        harness_package = harness.review(
            _read_action(
                action_id=action_id,
                kind="file_write",
                risk_level="local_write",
            ),
        )
        authorization = self.authorize_bridge.review_authorization(harness_package)
        result = self.bridge.review_invoke_plan(authorization)

        self.assertTrue(authorization["authorized"])
        self.assertTrue(result["invoke_planned"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])

    def test_shell_exec_and_code_run_rejected(self):
        authorization = self._authorization_review(kind="ask_user")

        for operation in ("shell_exec", "code_run"):
            with self.subTest(operation=operation):
                crafted = json.loads(json.dumps(authorization))
                crafted["derived_operation"] = operation

                with self.assertRaises(ValueError):
                    self.bridge.review_invoke_plan(crafted)

    def test_invalid_input_fails_closed(self):
        authorization = self._authorization_review(kind="ask_user")
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "execution_authorize_bridge"},
            dict(authorization, review_only=False),
            dict(authorization, executed=True),
            dict(authorization, execution_complete=True),
            dict(authorization, executable=True),
            dict(authorization, authorized="yes"),
            dict(authorization, blocked="no"),
            dict(authorization, authorized=True, blocked=True),
            {key: value for key, value in authorization.items() if key != "action_id"},
            {
                key: value
                for key, value in authorization.items()
                if key != "derived_operation"
            },
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.review_invoke_plan(subject)

    def test_invoke_plan_result_is_deterministic(self):
        authorization = self._authorization_review(kind="ask_user")

        first = self.bridge.review_invoke_plan(authorization)
        second = self.bridge.review_invoke_plan(authorization)

        self.assertEqual(first, second)

    def test_invoke_plan_has_no_execution_claims(self):
        result = self.bridge.review_invoke_plan(
            self._authorization_review(kind="ask_user"),
        )

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                if key == "execution_complete":
                    self.assertFalse(result[key])
                else:
                    self.assertNotIn(key, result)

        self.assertNotIn("dry_run", result)

    def test_invoke_plan_does_not_invoke_providers(self):
        source = (
            self.root / "core/services/execution_invoke_plan_bridge.py"
        ).read_text(encoding="utf-8")
        code_lines = [
            line
            for line in source.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        joined_code = "\n".join(code_lines)

        self.bridge.review_invoke_plan(self._authorization_review(kind="ask_user"))

        self.assertNotIn(".invoke(", joined_code)
        self.assertNotIn("def invoke", joined_code)
        self.assertNotIn("ToolRegistry", joined_code)
        self.assertNotIn("ToolInvoker", joined_code)
        self.assertNotIn("ExecutionBoundary", joined_code)

    def test_invoke_plan_does_not_mutate_approval_state(self):
        before = self._approval_state()

        self.bridge.review_invoke_plan(self._authorization_review(kind="ask_user"))
        self.bridge.review_invoke_plan(
            self._authorization_review(kind="file_write", risk_level="local_write"),
        )

        after = self._approval_state()
        self.assertEqual(before, after)
        self.assertFalse(self.approval_path.exists())

    def test_invoke_plan_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.bridge.review_invoke_plan(self._authorization_review(kind="ask_user"))

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_execution_invoke_plan_bridge_has_no_forbidden_imports(self):
        source = (
            self.root / "core/services/execution_invoke_plan_bridge.py"
        ).read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertEqual(joined, "")

    def test_importing_execution_invoke_plan_bridge_does_not_import_forbidden_modules(
        self,
    ):
        for module_name in {"core.services.execution_invoke_plan_bridge"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_invoke_plan_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
