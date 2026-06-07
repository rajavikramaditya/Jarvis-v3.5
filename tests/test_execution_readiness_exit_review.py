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
from core.services.execution_authorize_bridge import ExecutionAuthorizeBridge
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


EXECUTION_READINESS_MODULE_PATHS = [
    "core/services/execution_prepare_bridge.py",
    "core/services/execution_readiness_bridge.py",
    "core/services/execution_readiness_harness.py",
]

EXECUTION_READINESS_LAYERS = {
    "execution_prepare_bridge": (
        "core.services.execution_prepare_bridge",
        {"ExecutionPrepareBridge"},
    ),
    "execution_readiness_bridge": (
        "core.services.execution_readiness_bridge",
        {"ExecutionReadinessBridge"},
    ),
    "execution_readiness_harness": (
        "core.services.execution_readiness_harness",
        {"ExecutionReadinessHarness"},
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

FORBIDDEN_MODULES = LEGACY_MODULES | {
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.runtime_link",
    "core.services.runtime_cli",
    "core.adapters.runtime",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.sandbox",
    "core.services.tool_registry",
}

EXECUTION_READINESS_IMPORT_MODULES = (
    "core.services.execution_prepare_bridge",
    "core.services.execution_readiness_bridge",
    "core.services.execution_readiness_harness",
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


def _approval_review():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-execution-readiness-exit-1",
            title="Execution readiness exit goal",
            objective="Verify execution readiness harness exit readiness",
            constraints=["no execution"],
            acceptance_criteria=["execution_readiness_verified"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    materialized = ActionMaterializer().materialize(selection)
    return ActionApprovalBridge().review(materialized)


def _policy_review():
    return PolicyExecutionBridge().review_readiness(_approval_review())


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


def _prepare_package(kind="ask_user", **overrides):
    return ExecutionPrepareBridge().prepare(_read_action(kind=kind, **overrides))


def _build_harness(approval_path):
    approval_service = ApprovalService(approval_path)
    return ExecutionReadinessHarness(
        prepare_bridge=ExecutionPrepareBridge(),
        readiness_bridge=ExecutionReadinessBridge(approval_service=approval_service),
        approval_service=approval_service,
    )


def _full_readiness_chain(harness):
    policy_review = _policy_review()
    prepared = harness.prepare_bridge.prepare(policy_review)
    package = harness.review(prepared)
    return policy_review, prepared, package


class ExecutionReadinessExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "goal-execution-readiness-exit-1"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.harness = _build_harness(self.approval_path)

    def test_execution_readiness_inventory_is_complete(self):
        for relative_path in EXECUTION_READINESS_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        for layer_name, (module_name, symbols) in EXECUTION_READINESS_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_valid_action_record_path(self):
        action = _read_action(kind="ask_user")
        package = self.harness.review(action)

        self.assertEqual(package["service"], "execution_readiness_harness")
        self.assertEqual(package["prepare_package"]["service"], "execution_prepare_bridge")
        self.assertEqual(package["prepare_package"]["action_kind"], "ask_user")
        self.assertEqual(
            package["readiness_review"]["service"],
            "execution_readiness_bridge",
        )
        self.assertEqual(package["prepare_package"]["action_id"], action.action_id)

    def test_valid_prepare_package_path(self):
        prepared = _prepare_package(kind="verify")
        package = self.harness.review(prepared)

        self.assertIs(package["prepare_package"], prepared)
        self.assertEqual(package["prepare_package"]["action_kind"], "verify")
        self.assertEqual(
            package["readiness_review"]["action_id"],
            prepared["action_id"],
        )

    def test_readiness_review_included(self):
        package = self.harness.review(_read_action(kind="ask_user"))

        readiness_review = package["readiness_review"]
        self.assertEqual(readiness_review["service"], "execution_readiness_bridge")
        self.assertIn("ready", readiness_review)
        self.assertIn("blocked", readiness_review)
        self.assertIn("reason", readiness_review)
        self.assertEqual(package["ready"], readiness_review["ready"])

    def test_ready_true_does_not_mean_executable(self):
        package = self.harness.review(_read_action(kind="ask_user"))

        self.assertTrue(package["ready"])
        self.assertFalse(package["executable"])
        self.assertFalse(package["readiness_review"]["executable"])
        self.assertFalse(package["executed"])
        self.assertFalse(package["execution_complete"])

    def test_file_write_blocked_without_approval(self):
        package = self.harness.review(
            _read_action(kind="file_write", risk_level="local_write"),
        )

        self.assertFalse(package["ready"])
        self.assertTrue(package["readiness_review"]["blocked"])
        self.assertEqual(package["readiness_review"]["reason"], "approval_required")
        self.assertFalse(package["executable"])

    def test_shell_exec_and_code_run_fail_closed(self):
        for kind in ("shell_exec", "code_run"):
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    self.harness.review(_read_action(kind=kind))

    def test_shell_exec_prepare_package_rejected_at_readiness(self):
        prepared = _prepare_package(kind="ask_user")
        prepared["action_kind"] = "shell_exec"
        prepared["derived_operation"] = "shell_exec"

        with self.assertRaises(ValueError):
            self.harness.review(prepared)

    def test_readiness_harness_does_not_invoke_providers(self):
        source = (
            self.root / "core/services/execution_readiness_harness.py"
        ).read_text(encoding="utf-8")

        _full_readiness_chain(self.harness)

        self.assertNotIn("invoke", source)
        self.assertNotIn("ToolRegistry", source)
        self.assertNotIn("ToolInvoker", source)
        self.assertNotIn("ExecutionBoundary", source)

    def test_readiness_harness_does_not_mutate_approvals(self):
        before = self._approval_state()

        self.harness.review(_read_action(kind="ask_user"))
        self.harness.review(
            _read_action(kind="file_write", risk_level="local_write"),
        )
        _full_readiness_chain(self.harness)

        after = self._approval_state()
        self.assertEqual(before, after)
        self.assertFalse(self.approval_path.exists())

    def test_readiness_harness_does_not_persist(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before_files = set(Path(self._tmpdir.name).iterdir())

        _full_readiness_chain(self.harness)

        after_files = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(before_files, after_files)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_readiness_harness_has_no_dry_run_exists_probe_leakage(self):
        source = (
            self.root / "core/services/execution_readiness_harness.py"
        ).read_text(encoding="utf-8")
        _, prepared, package = _full_readiness_chain(self.harness)

        for marker in DRY_RUN_PROBE_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(marker, source)

        self.assertNotEqual(prepared["derived_operation"], "exists")
        self.assertNotIn("legacy.file.exists", prepared["derived_tool_name"])
        self.assertNotEqual(
            package["readiness_review"]["derived_operation"],
            "exists",
        )

    def test_readiness_harness_has_no_legacy_coupling(self):
        found = self.scanner.find_violations_matching(
            self.root,
            ["core/services/execution_readiness_harness.py"],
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
                },
            ),
        )

        self.assertEqual(found, {})

        before = set(sys.modules)
        self._fresh_execution_readiness_import()
        newly_loaded = set(sys.modules) - before
        forbidden = {
            name
            for name in newly_loaded
            if name in FORBIDDEN_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_readiness_harness_does_not_claim_completion(self):
        _, _, package = _full_readiness_chain(self.harness)

        self.assertFalse(package["executed"])
        self.assertFalse(package["execution_complete"])
        self.assertFalse(package["persisted"])
        self.assertTrue(package["review_only"])

        for claim_key in FORBIDDEN_COMPLETION_CLAIMS:
            with self.subTest(claim_key=claim_key):
                self.assertNotIn(claim_key, package)

        self.assertNotIn("success", package)
        self.assertNotIn("dry_run", package)

    def test_readiness_harness_wires_prepare_and_readiness_layers(self):
        policy_review, prepared, package = _full_readiness_chain(self.harness)

        self.assertEqual(
            package["prepare_package"]["action_id"],
            prepared["action_id"],
        )
        self.assertEqual(
            package["readiness_review"]["action_id"],
            prepared["action_id"],
        )
        self.assertEqual(prepared["action_kind"], policy_review["kind"])
        self.assertEqual(prepared["derived_operation"], policy_review["kind"])

    def test_readiness_harness_output_is_deterministic(self):
        action = _read_action(kind="verify")

        first = self.harness.review(action)
        second = self.harness.review(action)

        self.assertEqual(first, second)

    def test_invalid_input_fails_closed(self):
        prepared = _prepare_package()
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "execution_prepare_bridge"},
            dict(prepared, review_only=False),
            dict(prepared, executable=True),
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.harness.review(subject)

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))

    def _fresh_execution_readiness_import(self):
        for module_name in list(sys.modules):
            if module_name in EXECUTION_READINESS_IMPORT_MODULES:
                del sys.modules[module_name]

        for module_name in FORBIDDEN_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in EXECUTION_READINESS_IMPORT_MODULES:
            importlib.import_module(module_name)


class ExecutionAuthorizePhaseExitReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.harness = _build_harness(self.approval_path)
        self.authorize_bridge = ExecutionAuthorizeBridge()

    def test_readiness_harness_feeds_authorize_without_exists_probe_leakage(self):
        _, prepared, harness_package = _full_readiness_chain(self.harness)
        authorize_review = self.authorize_bridge.review_authorization(harness_package)

        self.assertEqual(
            authorize_review["derived_operation"],
            prepared["derived_operation"],
        )
        self.assertNotEqual(authorize_review["derived_operation"], "exists")
        self.assertNotIn("legacy.file.exists", authorize_review["derived_tool_name"])
        self.assertEqual(
            harness_package["readiness_review"]["derived_operation"],
            prepared["derived_operation"],
        )

    def test_authorize_after_readiness_remains_non_executable(self):
        _, _, harness_package = _full_readiness_chain(self.harness)
        authorize_review = self.authorize_bridge.review_authorization(harness_package)

        self.assertTrue(harness_package["ready"])
        self.assertTrue(authorize_review["authorized"])
        self.assertTrue(harness_package["review_only"])
        self.assertTrue(authorize_review["review_only"])
        self.assertFalse(harness_package["executable"])
        self.assertFalse(authorize_review["executable"])
        self.assertFalse(harness_package["executed"])
        self.assertFalse(authorize_review["executed"])
        self.assertFalse(harness_package["execution_complete"])
        self.assertFalse(authorize_review["execution_complete"])

    def test_authorize_phase_does_not_invoke_providers_or_mutate_approvals(self):
        before_approvals = self._approval_state()
        source = (
            self.root / "core/services/execution_authorize_bridge.py"
        ).read_text(encoding="utf-8")
        code_lines = [
            line
            for line in source.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        joined_code = "\n".join(code_lines)

        _, _, harness_package = _full_readiness_chain(self.harness)
        self.authorize_bridge.review_authorization(harness_package)

        self.assertNotIn(".invoke(", joined_code)
        self.assertNotIn("def invoke", joined_code)
        self.assertEqual(before_approvals, self._approval_state())
        self.assertFalse(self.approval_path.exists())

    def test_file_write_readiness_stays_blocked_at_authorize_without_approval(self):
        harness_package = self.harness.review(
            _read_action(kind="file_write", risk_level="local_write"),
        )
        authorize_review = self.authorize_bridge.review_authorization(harness_package)

        self.assertFalse(harness_package["ready"])
        self.assertFalse(authorize_review["authorized"])
        self.assertTrue(authorize_review["blocked"])
        self.assertFalse(authorize_review["executable"])

    def test_shell_exec_prepare_package_rejected_at_authorize(self):
        harness_package = json.loads(
            json.dumps(self.harness.review(_read_action(kind="ask_user"))),
        )
        harness_package["prepare_package"]["action_kind"] = "shell_exec"
        harness_package["prepare_package"]["derived_operation"] = "shell_exec"
        harness_package["readiness_review"]["derived_operation"] = "shell_exec"

        with self.assertRaises(ValueError):
            self.authorize_bridge.review_authorization(harness_package)

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
