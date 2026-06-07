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
from core.services.execution_authorize_bridge import ExecutionAuthorizeBridge
from core.services.execution_invoke_plan_bridge import ExecutionInvokePlanBridge
from core.services.execution_prepare_bridge import ExecutionPrepareBridge
from core.services.execution_readiness_bridge import ExecutionReadinessBridge
from core.services.execution_readiness_harness import ExecutionReadinessHarness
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
    "core.services.approvals",
}

EXECUTION_AUTHORIZE_MODULE_PATHS = [
    "core/services/execution_authorize_bridge.py",
]

EXECUTION_AUTHORIZE_LAYERS = {
    "execution_authorize_bridge": (
        "core.services.execution_authorize_bridge",
        {"ExecutionAuthorizeBridge"},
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

EXECUTION_AUTHORIZE_IMPORT_MODULES = ("core.services.execution_authorize_bridge",)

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
            goal_id="goal-execution-authorize-exit-1",
            title="Execution authorize exit goal",
            objective="Verify execution authorize bridge exit readiness",
            constraints=["no execution"],
            acceptance_criteria=["execution_authorize_verified"],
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


def _full_authorize_chain(harness, authorize_bridge):
    policy_review = _policy_review()
    prepared = harness.prepare_bridge.prepare(policy_review)
    harness_package = harness.review(prepared)
    authorize_review = authorize_bridge.review_authorization(harness_package)
    return policy_review, prepared, harness_package, authorize_review


class ExecutionAuthorizeBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.harness = _build_harness(self.approval_path)
        self.bridge = ExecutionAuthorizeBridge()

    def test_ready_read_action_becomes_authorized_review_only(self):
        harness_package = self.harness.review(_read_action(kind="ask_user"))
        result = self.bridge.review_authorization(harness_package)

        self.assertEqual(result["service"], "execution_authorize_bridge")
        self.assertTrue(result["authorized"])
        self.assertFalse(result["blocked"])
        self.assertEqual(result["reason"], "authorize_ready_review")
        self.assertEqual(result["derived_operation"], "ask_user")
        self.assertEqual(result["derived_tool_name"], "jarvis.action.ask_user")
        self.assertFalse(result["requires_approval"])
        self.assertTrue(result["review_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["execution_complete"])

    def test_authorized_does_not_mean_executable(self):
        harness_package = self.harness.review(_read_action(kind="verify"))
        result = self.bridge.review_authorization(harness_package)

        self.assertTrue(result["authorized"])
        self.assertTrue(harness_package["ready"])
        self.assertFalse(result["executable"])
        self.assertFalse(harness_package["executable"])
        self.assertFalse(result["executed"])

    def test_file_write_without_approval_blocked(self):
        harness_package = self.harness.review(
            _read_action(kind="file_write", risk_level="local_write"),
        )
        result = self.bridge.review_authorization(harness_package)

        self.assertFalse(result["authorized"])
        self.assertTrue(result["blocked"])
        self.assertEqual(result["reason"], "approval_required")
        self.assertFalse(result["executable"])
        self.assertTrue(harness_package["readiness_review"]["requires_approval"])

    def test_file_write_with_approval_authorized_review_only(self):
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
        result = self.bridge.review_authorization(harness_package)

        self.assertTrue(result["authorized"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])

    def test_shell_exec_and_code_run_rejected(self):
        harness_package = self.harness.review(_read_action(kind="ask_user"))

        for kind in ("shell_exec", "code_run"):
            with self.subTest(kind=kind):
                crafted = json.loads(json.dumps(harness_package))
                crafted["prepare_package"]["action_kind"] = kind
                crafted["prepare_package"]["derived_operation"] = kind
                crafted["readiness_review"]["derived_operation"] = kind

                with self.assertRaises(ValueError):
                    self.bridge.review_authorization(crafted)

    def test_invalid_input_fails_closed(self):
        harness_package = self.harness.review(_read_action(kind="ask_user"))
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "execution_readiness_harness"},
            dict(harness_package, review_only=False),
            dict(harness_package, executed=True),
            dict(harness_package, execution_complete=True),
            dict(harness_package, executable=True),
            dict(harness_package, persisted=True),
            dict(harness_package, ready=not harness_package["ready"]),
            {key: value for key, value in harness_package.items() if key != "prepare_package"},
            {key: value for key, value in harness_package.items() if key != "readiness_review"},
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.review_authorization(subject)

    def test_authorization_result_is_deterministic(self):
        harness_package = self.harness.review(_read_action(kind="ask_user"))

        first = self.bridge.review_authorization(harness_package)
        second = self.bridge.review_authorization(harness_package)

        self.assertEqual(first, second)

    def test_authorization_has_no_execution_claims(self):
        result = self.bridge.review_authorization(
            self.harness.review(_read_action(kind="ask_user")),
        )

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                if key == "execution_complete":
                    self.assertFalse(result[key])
                else:
                    self.assertNotIn(key, result)

    def test_authorization_does_not_invoke_providers(self):
        source = (
            self.root / "core/services/execution_authorize_bridge.py"
        ).read_text(encoding="utf-8")
        code_lines = [
            line
            for line in source.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        joined_code = "\n".join(code_lines)

        self.bridge.review_authorization(
            self.harness.review(_read_action(kind="ask_user")),
        )

        self.assertNotIn(".invoke(", joined_code)
        self.assertNotIn("def invoke", joined_code)
        self.assertNotIn("ToolRegistry", joined_code)
        self.assertNotIn("ToolInvoker", joined_code)
        self.assertNotIn("ExecutionBoundary", joined_code)

    def test_authorization_does_not_mutate_approval_state(self):
        before = self._approval_state()

        self.bridge.review_authorization(
            self.harness.review(_read_action(kind="ask_user")),
        )
        self.bridge.review_authorization(
            self.harness.review(
                _read_action(kind="file_write", risk_level="local_write"),
            ),
        )

        after = self._approval_state()
        self.assertEqual(before, after)
        self.assertFalse(self.approval_path.exists())

    def test_authorization_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.bridge.review_authorization(
            self.harness.review(_read_action(kind="ask_user")),
        )

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_execution_authorize_bridge_has_no_forbidden_imports(self):
        source = (
            self.root / "core/services/execution_authorize_bridge.py"
        ).read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertEqual(joined, "")

    def test_importing_execution_authorize_bridge_does_not_import_forbidden_modules(
        self,
    ):
        for module_name in {"core.services.execution_authorize_bridge"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_authorize_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


class ExecutionAuthorizeExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "goal-execution-authorize-exit-1"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.harness = _build_harness(self.approval_path)
        self.bridge = ExecutionAuthorizeBridge()

    def test_execution_authorize_inventory_is_complete(self):
        for relative_path in EXECUTION_AUTHORIZE_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        for layer_name, (module_name, symbols) in EXECUTION_AUTHORIZE_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_readiness_to_authorization_chain_from_policy_review(self):
        policy_review, prepared, harness_package, authorize_review = (
            _full_authorize_chain(self.harness, self.bridge)
        )

        self.assertEqual(harness_package["service"], "execution_readiness_harness")
        self.assertEqual(authorize_review["service"], "execution_authorize_bridge")
        self.assertEqual(
            harness_package["prepare_package"]["action_id"],
            prepared["action_id"],
        )
        self.assertEqual(
            harness_package["readiness_review"]["action_id"],
            prepared["action_id"],
        )
        self.assertEqual(authorize_review["action_id"], prepared["action_id"])
        self.assertEqual(prepared["action_kind"], policy_review["kind"])
        self.assertTrue(harness_package["ready"])
        self.assertTrue(authorize_review["authorized"])

    def test_authorized_review_does_not_imply_executable(self):
        _, _, harness_package, authorize_review = _full_authorize_chain(
            self.harness,
            self.bridge,
        )

        self.assertTrue(authorize_review["authorized"])
        self.assertTrue(harness_package["ready"])
        self.assertFalse(authorize_review["executable"])
        self.assertFalse(harness_package["executable"])
        self.assertFalse(authorize_review["executed"])
        self.assertFalse(harness_package["executed"])

    def test_file_write_without_approval_remains_blocked_at_authorize(self):
        harness_package = self.harness.review(
            _read_action(kind="file_write", risk_level="local_write"),
        )
        authorize_review = self.bridge.review_authorization(harness_package)

        self.assertFalse(harness_package["ready"])
        self.assertFalse(authorize_review["authorized"])
        self.assertTrue(authorize_review["blocked"])
        self.assertEqual(authorize_review["reason"], "approval_required")
        self.assertFalse(authorize_review["executable"])

    def test_shell_exec_and_code_run_remain_rejected_at_authorize(self):
        harness_package = self.harness.review(_read_action(kind="ask_user"))

        for kind in ("shell_exec", "code_run"):
            with self.subTest(kind=kind):
                crafted = json.loads(json.dumps(harness_package))
                crafted["prepare_package"]["action_kind"] = kind
                crafted["prepare_package"]["derived_operation"] = kind
                crafted["readiness_review"]["derived_operation"] = kind

                with self.assertRaises(ValueError):
                    self.bridge.review_authorization(crafted)

    def test_authorize_chain_has_no_dry_run_exists_probe_leakage(self):
        source = (
            self.root / "core/services/execution_authorize_bridge.py"
        ).read_text(encoding="utf-8")
        _, prepared, harness_package, authorize_review = _full_authorize_chain(
            self.harness,
            self.bridge,
        )

        for marker in DRY_RUN_PROBE_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(marker, source)

        self.assertNotEqual(prepared["derived_operation"], "exists")
        self.assertNotIn("legacy.file.exists", prepared["derived_tool_name"])
        self.assertNotEqual(authorize_review["derived_operation"], "exists")

    def test_authorize_chain_does_not_invoke_providers(self):
        code_lines = [
            line
            for line in (
                self.root / "core/services/execution_authorize_bridge.py"
            )
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        joined_code = "\n".join(code_lines)

        _full_authorize_chain(self.harness, self.bridge)

        self.assertNotIn(".invoke(", joined_code)
        self.assertNotIn("def invoke", joined_code)
        self.assertNotIn("ToolRegistry", joined_code)
        self.assertNotIn("ToolInvoker", joined_code)
        self.assertNotIn("ExecutionBoundary", joined_code)

    def test_authorize_chain_does_not_mutate_approvals_or_persist(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before_files = set(Path(self._tmpdir.name).iterdir())
        before_approvals = self._approval_state()

        _full_authorize_chain(self.harness, self.bridge)
        self.bridge.review_authorization(
            self.harness.review(
                _read_action(kind="file_write", risk_level="local_write"),
            ),
        )

        after_files = set(Path(self._tmpdir.name).iterdir())
        after_approvals = self._approval_state()
        self.assertEqual(before_files, after_files)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")
        self.assertEqual(before_approvals, after_approvals)
        self.assertFalse(self.approval_path.exists())

    def test_authorize_chain_does_not_fake_execution_success(self):
        _, _, harness_package, authorize_review = _full_authorize_chain(
            self.harness,
            self.bridge,
        )

        self.assertFalse(authorize_review["executed"])
        self.assertFalse(harness_package["executed"])
        self.assertFalse(authorize_review["executable"])
        self.assertNotIn("success", authorize_review)
        self.assertNotIn("dry_run", authorize_review)

    def test_authorize_chain_does_not_claim_completion(self):
        _, _, harness_package, authorize_review = _full_authorize_chain(
            self.harness,
            self.bridge,
        )

        for package in (harness_package, authorize_review):
            with self.subTest(package=package["service"]):
                self.assertFalse(package["executed"])
                self.assertFalse(package["execution_complete"])
                self.assertTrue(package["review_only"])

        for claim_key in FORBIDDEN_COMPLETION_CLAIMS:
            with self.subTest(claim_key=claim_key):
                self.assertNotIn(claim_key, authorize_review)

    def test_authorize_chain_wires_readiness_harness_to_authorize_bridge(self):
        _, prepared, harness_package, authorize_review = _full_authorize_chain(
            self.harness,
            self.bridge,
        )

        self.assertEqual(
            authorize_review["derived_operation"],
            harness_package["readiness_review"]["derived_operation"],
        )
        self.assertEqual(
            authorize_review["derived_tool_name"],
            harness_package["readiness_review"]["derived_tool_name"],
        )
        self.assertEqual(
            authorize_review["requires_approval"],
            prepared["requires_approval"],
        )
        self.assertEqual(authorize_review["authorized"], harness_package["ready"])

    def test_authorize_chain_output_is_deterministic(self):
        policy_review = _policy_review()
        prepared = self.harness.prepare_bridge.prepare(policy_review)
        harness_package = self.harness.review(prepared)

        first = self.bridge.review_authorization(harness_package)
        second = self.bridge.review_authorization(harness_package)

        self.assertEqual(first, second)

    def test_execution_authorize_has_no_legacy_coupling(self):
        found = self.scanner.find_violations_matching(
            self.root,
            EXECUTION_AUTHORIZE_MODULE_PATHS,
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
                    "import:core.services.tool_invoker",
                    "import:core.services.execution_boundary",
                    "import:core.services.execution_boundary_bridge",
                    "import:core.services.execution_dry_run_harness",
                    "import:core.services.policy",
                    "import:core.services.approval_gate",
                    "import:core.services.approvals",
                },
            ),
        )

        self.assertEqual(found, {})

        before = set(sys.modules)
        self._fresh_execution_authorize_import()
        newly_loaded = set(sys.modules) - before
        forbidden = {
            name
            for name in newly_loaded
            if name in FORBIDDEN_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))

    def _fresh_execution_authorize_import(self):
        for module_name in list(sys.modules):
            if module_name in EXECUTION_AUTHORIZE_IMPORT_MODULES:
                del sys.modules[module_name]

        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in EXECUTION_AUTHORIZE_IMPORT_MODULES:
            importlib.import_module(module_name)


class ExecutionInvokePlanPhaseExitReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.harness = _build_harness(self.approval_path)
        self.authorize_bridge = ExecutionAuthorizeBridge()
        self.invoke_plan_bridge = ExecutionInvokePlanBridge()

    def test_authorize_review_feeds_invoke_plan_without_exists_probe_leakage(self):
        _, prepared, _, authorize_review = _full_authorize_chain(
            self.harness,
            self.authorize_bridge,
        )
        invoke_plan_review = self.invoke_plan_bridge.review_invoke_plan(
            authorize_review,
        )

        self.assertEqual(
            invoke_plan_review["derived_operation"],
            authorize_review["derived_operation"],
        )
        self.assertEqual(invoke_plan_review["derived_operation"], prepared["derived_operation"])
        self.assertNotEqual(invoke_plan_review["derived_operation"], "exists")
        self.assertNotIn("legacy.file.exists", invoke_plan_review["derived_tool_name"])

    def test_invoke_plan_after_authorize_remains_non_executable(self):
        _, _, harness_package, authorize_review = _full_authorize_chain(
            self.harness,
            self.authorize_bridge,
        )
        invoke_plan_review = self.invoke_plan_bridge.review_invoke_plan(
            authorize_review,
        )

        self.assertTrue(authorize_review["authorized"])
        self.assertTrue(invoke_plan_review["invoke_planned"])
        self.assertTrue(authorize_review["review_only"])
        self.assertTrue(invoke_plan_review["review_only"])
        self.assertFalse(authorize_review["executable"])
        self.assertFalse(invoke_plan_review["executable"])
        self.assertFalse(authorize_review["executed"])
        self.assertFalse(invoke_plan_review["executed"])
        self.assertFalse(harness_package["executed"])

    def test_invoke_plan_phase_does_not_invoke_providers_or_mutate_approvals(self):
        before_approvals = self._approval_state()
        source = (
            self.root / "core/services/execution_invoke_plan_bridge.py"
        ).read_text(encoding="utf-8")
        code_lines = [
            line
            for line in source.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        joined_code = "\n".join(code_lines)

        _, _, _, authorize_review = _full_authorize_chain(
            self.harness,
            self.authorize_bridge,
        )
        self.invoke_plan_bridge.review_invoke_plan(authorize_review)

        self.assertNotIn(".invoke(", joined_code)
        self.assertNotIn("def invoke", joined_code)
        self.assertNotIn("ToolInvoker", joined_code)
        self.assertEqual(before_approvals, self._approval_state())
        self.assertFalse(self.approval_path.exists())

    def test_file_write_authorization_stays_blocked_at_invoke_plan_without_approval(
        self,
    ):
        harness_package = self.harness.review(
            _read_action(kind="file_write", risk_level="local_write"),
        )
        authorize_review = self.authorize_bridge.review_authorization(harness_package)
        invoke_plan_review = self.invoke_plan_bridge.review_invoke_plan(
            authorize_review,
        )

        self.assertFalse(authorize_review["authorized"])
        self.assertFalse(invoke_plan_review["invoke_planned"])
        self.assertTrue(invoke_plan_review["blocked"])
        self.assertFalse(invoke_plan_review["executable"])

    def test_shell_exec_derived_operation_rejected_at_invoke_plan(self):
        authorize_review = self.authorize_bridge.review_authorization(
            self.harness.review(_read_action(kind="ask_user")),
        )
        crafted = json.loads(json.dumps(authorize_review))
        crafted["derived_operation"] = "shell_exec"

        with self.assertRaises(ValueError):
            self.invoke_plan_bridge.review_invoke_plan(crafted)

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
