import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.execution import ProviderInvokeContract
from core.contracts.runtime import ActionRecord, GoalRequest
from core.services.action_approval_bridge import ActionApprovalBridge
from core.services.action_draft import ActionDraftService
from core.services.action_materializer import ActionMaterializer
from core.services.action_selection import ActionSelectionService
from core.services.execution_authorize_bridge import ExecutionAuthorizeBridge
from core.services.execution_invoke_plan_bridge import ExecutionInvokePlanBridge
from core.services.execution_prepare_bridge import ExecutionPrepareBridge
from core.services.execution_provider_invoke_contract_bridge import (
    ExecutionProviderInvokeContractBridge,
)
from core.services.execution_readiness_bridge import ExecutionReadinessBridge
from core.services.execution_readiness_harness import ExecutionReadinessHarness
from core.services.approvals import ApprovalService
from core.services.plan_draft import PlanDraftService
from core.services.policy_execution_bridge import PolicyExecutionBridge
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
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.sandbox",
    "core.services.tool_registry",
    "core.services.policy",
    "core.services.approval_gate",
}


EXECUTION_PROVIDER_INVOKE_CONTRACT_MODULE_PATHS = [
    "core/contracts/execution.py",
    "core/services/execution_provider_invoke_contract_bridge.py",
]

EXECUTION_PROVIDER_INVOKE_CONTRACT_LAYERS = {
    "provider_invoke_contract": (
        "core.contracts.execution",
        {"ProviderInvokeContract"},
    ),
    "execution_provider_invoke_contract_bridge": (
        "core.services.execution_provider_invoke_contract_bridge",
        {"ExecutionProviderInvokeContractBridge"},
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

EXECUTION_PROVIDER_INVOKE_CONTRACT_IMPORT_MODULES = (
    "core.contracts.execution",
    "core.services.execution_provider_invoke_contract_bridge",
)

DRY_RUN_PROBE_MARKERS = (
    "legacy.file.exists",
    "KIND_DRY_RUN_CALLS",
    '"exists"',
)

FORBIDDEN_COMPLETION_CLAIMS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
    "action_execution_complete",
}

EXECUTION_CLAIM_KEYS = FORBIDDEN_COMPLETION_CLAIMS | {"execution_complete"}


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


def _approval_review():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-provider-invoke-contract-exit-1",
            title="Provider invoke contract exit goal",
            objective="Verify provider invoke contract foundation exit readiness",
            constraints=["no execution"],
            acceptance_criteria=["provider_invoke_contract_verified"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    materialized = ActionMaterializer().materialize(selection)
    return ActionApprovalBridge().review(materialized)


def _policy_review():
    return PolicyExecutionBridge().review_readiness(_approval_review())


def _build_harness(approval_path):
    approval_service = ApprovalService(approval_path)
    return ExecutionReadinessHarness(
        prepare_bridge=ExecutionPrepareBridge(),
        readiness_bridge=ExecutionReadinessBridge(approval_service=approval_service),
        approval_service=approval_service,
    )


def _full_contract_chain(harness, authorize_bridge, invoke_plan_bridge, contract_bridge):
    policy_review = _policy_review()
    prepared = harness.prepare_bridge.prepare(policy_review)
    harness_package = harness.review(prepared)
    authorize_review = authorize_bridge.review_authorization(harness_package)
    invoke_plan_review = invoke_plan_bridge.review_invoke_plan(authorize_review)
    contract_review = contract_bridge.review_invoke_contract(invoke_plan_review)
    return (
        policy_review,
        prepared,
        harness_package,
        authorize_review,
        invoke_plan_review,
        contract_review,
    )


def _invoke_plan_review(kind="ask_user", **overrides):
    harness = _build_harness(Path(tempfile.mkdtemp()) / "approvals.json")
    harness_package = harness.review(_read_action(kind=kind, **overrides))
    authorization = ExecutionAuthorizeBridge().review_authorization(harness_package)
    return ExecutionInvokePlanBridge().review_invoke_plan(authorization)


class ExecutionProviderInvokeContractBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.harness = _build_harness(self.approval_path)
        self.authorize_bridge = ExecutionAuthorizeBridge()
        self.invoke_plan_bridge = ExecutionInvokePlanBridge()
        self.bridge = ExecutionProviderInvokeContractBridge()

    def _invoke_plan_from_harness(self, kind="ask_user", **overrides):
        harness_package = self.harness.review(_read_action(kind=kind, **overrides))
        authorization = self.authorize_bridge.review_authorization(harness_package)
        return self.invoke_plan_bridge.review_invoke_plan(authorization)

    def test_provider_invoke_contract_creation_from_invoke_plan(self):
        invoke_plan = self._invoke_plan_from_harness(kind="ask_user")
        result = self.bridge.review_invoke_contract(invoke_plan)

        self.assertEqual(result["service"], "execution_provider_invoke_contract_bridge")
        self.assertTrue(result["invoke_ready"])
        contract = result["contract"]
        self.assertEqual(contract["invoke_id"], "invoke-materialized-action-1")
        self.assertEqual(contract["action_id"], "materialized-action-1")
        self.assertEqual(contract["derived_operation"], "ask_user")
        self.assertEqual(contract["derived_tool_name"], "jarvis.action.ask_user")
        self.assertEqual(contract["authorization_status"], "authorized")
        self.assertTrue(contract["review_only"])
        self.assertFalse(contract["executable"])
        self.assertFalse(contract["executed"])
        self.assertFalse(contract["execution_complete"])
        self.assertEqual(
            contract["metadata"]["source_service"],
            "execution_invoke_plan_bridge",
        )

    def test_provider_invoke_contract_round_trip(self):
        invoke_plan = self._invoke_plan_from_harness(kind="verify")
        result = self.bridge.review_invoke_contract(invoke_plan)

        restored = ProviderInvokeContract.from_dict(result["contract"])
        self.assertEqual(restored.to_dict(), result["contract"])

    def test_invoke_ready_does_not_imply_execution(self):
        invoke_plan = self._invoke_plan_from_harness(kind="ask_user")
        result = self.bridge.review_invoke_contract(invoke_plan)
        contract = result["contract"]

        self.assertTrue(result["invoke_ready"])
        self.assertTrue(invoke_plan["invoke_planned"])
        self.assertFalse(result["executable"])
        self.assertFalse(contract["executable"])
        self.assertFalse(result["executed"])
        self.assertFalse(contract["executed"])
        self.assertFalse(result["execution_complete"])

    def test_blocked_invoke_plan_produces_non_ready_contract(self):
        invoke_plan = self._invoke_plan_from_harness(
            kind="file_write",
            risk_level="local_write",
        )
        result = self.bridge.review_invoke_contract(invoke_plan)
        contract = result["contract"]

        self.assertFalse(result["invoke_ready"])
        self.assertFalse(invoke_plan["invoke_planned"])
        self.assertEqual(contract["authorization_status"], "blocked")
        self.assertFalse(contract["executable"])

    def test_shell_exec_and_code_run_rejected(self):
        invoke_plan = self._invoke_plan_from_harness(kind="ask_user")

        for operation in ("shell_exec", "code_run"):
            with self.subTest(operation=operation):
                crafted = json.loads(json.dumps(invoke_plan))
                crafted["derived_operation"] = operation

                with self.assertRaises(ValueError):
                    self.bridge.review_invoke_contract(crafted)

    def test_invalid_input_fails_closed(self):
        invoke_plan = self._invoke_plan_from_harness(kind="ask_user")
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "execution_invoke_plan_bridge"},
            dict(invoke_plan, review_only=False),
            dict(invoke_plan, executed=True),
            dict(invoke_plan, execution_complete=True),
            dict(invoke_plan, executable=True),
            dict(invoke_plan, invoke_planned="yes"),
            dict(invoke_plan, blocked="no"),
            dict(invoke_plan, invoke_planned=True, blocked=True),
            dict(invoke_plan, authorization_status="pending"),
            {key: value for key, value in invoke_plan.items() if key != "action_id"},
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.review_invoke_contract(subject)

    def test_contract_direct_creation_enforces_review_only_non_executable(self):
        with self.assertRaises(ValueError):
            ProviderInvokeContract(
                invoke_id="invoke-1",
                action_id="action-1",
                derived_operation="ask_user",
                derived_tool_name="jarvis.action.ask_user",
                authorization_status="authorized",
                executable=True,
            )

    def test_invoke_contract_result_is_deterministic(self):
        invoke_plan = self._invoke_plan_from_harness(kind="ask_user")

        first = self.bridge.review_invoke_contract(invoke_plan)
        second = self.bridge.review_invoke_contract(invoke_plan)

        self.assertEqual(first, second)

    def test_invoke_contract_has_no_execution_claims(self):
        result = self.bridge.review_invoke_contract(
            self._invoke_plan_from_harness(kind="ask_user"),
        )

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                if key == "execution_complete":
                    self.assertFalse(result[key])
                else:
                    self.assertNotIn(key, result)

        self.assertNotIn("dry_run", result)
        self.assertNotIn("success", result["contract"])

    def test_invoke_contract_does_not_invoke_providers(self):
        source = (
            self.root / "core/services/execution_provider_invoke_contract_bridge.py"
        ).read_text(encoding="utf-8")
        code_lines = [
            line
            for line in source.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        joined_code = "\n".join(code_lines)

        self.bridge.review_invoke_contract(self._invoke_plan_from_harness(kind="ask_user"))

        self.assertNotIn(".invoke(", joined_code)
        self.assertNotIn("def invoke", joined_code)
        self.assertNotIn("ToolRegistry", joined_code)
        self.assertNotIn("ToolInvoker", joined_code)
        self.assertNotIn("ExecutionBoundary", joined_code)

    def test_execution_provider_invoke_contract_bridge_has_no_forbidden_imports(
        self,
    ):
        source = (
            self.root / "core/services/execution_provider_invoke_contract_bridge.py"
        ).read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.contracts.execution", joined)
        self.assertNotIn("core.services.tool_invoker", joined)
        self.assertNotIn("core.services.execution_boundary", joined)
        self.assertNotIn("core.services.tool_registry", joined)
        self.assertNotIn("core.services.policy", joined)
        self.assertNotIn("core.services.approval_gate", joined)

    def test_importing_execution_provider_invoke_contract_bridge_does_not_import_forbidden_modules(
        self,
    ):
        for module_name in {
            "core.services.execution_provider_invoke_contract_bridge",
            "core.contracts.execution",
        } | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_provider_invoke_contract_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
