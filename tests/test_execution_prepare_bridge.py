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
from core.services.execution_prepare_bridge import ExecutionPrepareBridge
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
}


EXECUTION_PREPARE_MODULE_PATHS = [
    "core/services/execution_prepare_bridge.py",
]

EXECUTION_PREPARE_LAYERS = {
    "execution_prepare_bridge": (
        "core.services.execution_prepare_bridge",
        {"ExecutionPrepareBridge"},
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

EXECUTION_PREPARE_IMPORT_MODULES = ("core.services.execution_prepare_bridge",)

DRY_RUN_PROBE_MARKERS = (
    "legacy.file.exists",
    "KIND_DRY_RUN_CALLS",
    '"exists"',
)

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
            goal_id="goal-execution-prepare-bridge-1",
            title="Execution prepare bridge goal",
            objective="Prepare execution package from approval review",
            constraints=["no execution"],
            acceptance_criteria=["execution_prepared"],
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


class ExecutionPrepareBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.bridge = ExecutionPrepareBridge()

    def test_valid_action_record_preparation(self):
        action = _read_action()
        result = self.bridge.prepare(action)

        self.assertEqual(result["service"], "execution_prepare_bridge")
        self.assertEqual(result["action_id"], action.action_id)
        self.assertEqual(result["action_kind"], "ask_user")
        self.assertEqual(result["risk_level"], "read")
        self.assertEqual(result["derived_operation"], "ask_user")
        self.assertEqual(result["derived_tool_name"], "jarvis.action.ask_user")
        self.assertFalse(result["requires_approval"])
        self.assertTrue(result["review_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["persisted"])
        self.assertFalse(result["execution_complete"])

    def test_valid_approval_review_preparation(self):
        approval_review = _approval_review()
        result = self.bridge.prepare(approval_review)

        self.assertEqual(result["action_id"], approval_review["action_id"])
        self.assertEqual(result["action_kind"], approval_review["kind"])
        self.assertEqual(result["derived_operation"], approval_review["kind"])
        self.assertEqual(
            result["derived_tool_name"],
            f"jarvis.action.{approval_review['kind']}",
        )
        self.assertNotEqual(result["derived_operation"], "exists")

    def test_valid_policy_review_preparation(self):
        policy_review = _policy_review()
        result = self.bridge.prepare(policy_review)

        self.assertEqual(result["action_id"], policy_review["action_id"])
        self.assertEqual(result["action_kind"], policy_review["kind"])
        self.assertEqual(result["derived_operation"], policy_review["kind"])
        self.assertEqual(
            result["derived_tool_name"],
            f"jarvis.action.{policy_review['kind']}",
        )
        self.assertNotIn("legacy.file.exists", result["derived_tool_name"])

    def test_verify_kind_derives_verify_operation_not_exists_probe(self):
        action = _read_action(kind="verify")
        result = self.bridge.prepare(action)

        self.assertEqual(result["derived_operation"], "verify")
        self.assertEqual(result["derived_tool_name"], "jarvis.action.verify")
        self.assertNotEqual(result["derived_operation"], "exists")

    def test_write_risk_action_reports_requires_approval_without_execution(self):
        action = _read_action(risk_level="local_write")
        result = self.bridge.prepare(action)

        self.assertTrue(result["requires_approval"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["executable"])

    def test_preparation_result_is_deterministic(self):
        action = _read_action()

        first = self.bridge.prepare(action)
        second = self.bridge.prepare(action)

        self.assertEqual(first, second)

    def test_invalid_input_fails_closed(self):
        approval_review = _approval_review()
        policy_review = _policy_review()
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "action_approval_bridge"},
            dict(approval_review, review_only=False),
            dict(approval_review, executed=True),
            dict(approval_review, approval_mutated=True),
            dict(policy_review, executable=True),
            dict(policy_review, readiness="safe"),
            _read_action(kind="shell_exec"),
            _read_action(kind="code_run"),
            _read_action(status="running"),
            _read_action(status="completed"),
            {
                "action_id": "bad",
                "task_id": "task-1",
                "kind": "ask_user",
            },
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.prepare(subject)

    def test_prepare_has_no_execution_claims(self):
        result = self.bridge.prepare(_read_action())

        self.assertNotIn("ok", result)
        self.assertNotIn("success", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                if key == "execution_complete":
                    self.assertFalse(result[key])
                else:
                    self.assertNotIn(key, result)

    def test_prepare_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.bridge.prepare(_approval_review())

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")
        self.assertFalse(self.approval_path.exists())

    def test_prepare_does_not_mutate_approval_state(self):
        approval_service = ApprovalService(self.approval_path)
        approval_review = ActionApprovalBridge(
            approval_service=approval_service,
        ).review(
            ActionMaterializer().materialize(
                ActionSelectionService().select_next(
                    ActionDraftService().draft_actions(
                        TaskDraftService().draft_tasks(
                            PlanDraftService().draft_plan(
                                GoalRequest(
                                    goal_id="goal-prepare-approval-mutation",
                                    title="Prepare approval mutation goal",
                                    objective="Ensure no approval mutation",
                                    constraints=[],
                                    acceptance_criteria=[],
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        )
        before = self._approval_state()

        self.bridge.prepare(approval_review)

        after = self._approval_state()
        self.assertEqual(before, after)

    def test_prepare_does_not_invoke_providers(self):
        source = (self.root / "core/services/execution_prepare_bridge.py").read_text(
            encoding="utf-8",
        )

        self.bridge.prepare(_read_action())

        self.assertNotIn("invoke", source)
        self.assertNotIn("ToolRegistry", source)
        self.assertNotIn("ToolInvoker", source)

    def test_execution_prepare_bridge_has_no_forbidden_imports(self):
        source = (self.root / "core/services/execution_prepare_bridge.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.contracts.runtime", joined)
        self.assertIn("core.services.policy", joined)
        self.assertNotIn("core.services.tool_invoker", joined)
        self.assertNotIn("from core.services.execution_boundary import", joined)
        self.assertNotIn("core.services.runtime", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("core.services.approvals", joined)
        self.assertNotIn("ai.reasoning_engine", joined)

    def test_importing_execution_prepare_bridge_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.execution_prepare_bridge"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_prepare_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


def _full_prepare_chain():
    policy_review = _policy_review()
    prepared = ExecutionPrepareBridge().prepare(policy_review)
    return policy_review, prepared


class ExecutionPrepareExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "execution-prepare-exit-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.bridge = ExecutionPrepareBridge()

    def test_execution_prepare_inventory_is_complete(self):
        for relative_path in EXECUTION_PREPARE_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        for layer_name, (module_name, symbols) in EXECUTION_PREPARE_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_execution_prepare_chain_from_policy_review(self):
        policy_review, prepared = _full_prepare_chain()

        self.assertEqual(prepared["service"], "execution_prepare_bridge")
        self.assertEqual(prepared["action_id"], policy_review["action_id"])
        self.assertEqual(prepared["action_kind"], policy_review["kind"])
        self.assertEqual(prepared["derived_operation"], policy_review["kind"])
        self.assertEqual(
            prepared["derived_tool_name"],
            f"jarvis.action.{policy_review['kind']}",
        )

    def test_execution_prepare_derives_operation_from_action_kind(self):
        for kind in ("ask_user", "verify"):
            with self.subTest(kind=kind):
                prepared = self.bridge.prepare(_read_action(kind=kind))
                self.assertEqual(prepared["derived_operation"], kind)
                self.assertEqual(prepared["derived_tool_name"], f"jarvis.action.{kind}")

    def test_execution_prepare_has_no_dry_run_exists_probe_leakage(self):
        source = (self.root / "core/services/execution_prepare_bridge.py").read_text(
            encoding="utf-8",
        )
        policy_review, prepared = _full_prepare_chain()

        for marker in DRY_RUN_PROBE_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(marker, source)

        self.assertNotEqual(prepared["derived_operation"], "exists")
        self.assertNotIn("legacy.file.exists", prepared["derived_tool_name"])

    def test_execution_prepare_package_remains_review_only_non_executable(self):
        prepared = self.bridge.prepare(_policy_review())

        self.assertTrue(prepared["review_only"])
        self.assertFalse(prepared["executable"])
        self.assertFalse(prepared["executed"])
        self.assertFalse(prepared["persisted"])
        self.assertFalse(prepared["execution_complete"])

    def test_unsafe_shell_exec_and_code_run_fail_closed_at_prepare(self):
        for kind in ("shell_exec", "code_run"):
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    self.bridge.prepare(_read_action(kind=kind))

    def test_file_write_prepare_fails_closed_to_execution(self):
        prepared = self.bridge.prepare(
            _read_action(kind="file_write", risk_level="local_write"),
        )

        self.assertTrue(prepared["requires_approval"])
        self.assertFalse(prepared["executable"])
        self.assertFalse(prepared["executed"])
        self.assertFalse(prepared["execution_complete"])
        self.assertEqual(prepared["derived_operation"], "file_write")

    def test_execution_prepare_does_not_persist_or_mutate_approvals(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before_files = set(Path(self._tmpdir.name).iterdir())
        before_approvals = self._approval_state()

        _full_prepare_chain()

        after_files = set(Path(self._tmpdir.name).iterdir())
        after_approvals = self._approval_state()
        self.assertEqual(before_files, after_files)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")
        self.assertEqual(before_approvals, after_approvals)
        self.assertFalse(self.approval_path.exists())

    def test_execution_prepare_does_not_invoke_providers(self):
        source = (self.root / "core/services/execution_prepare_bridge.py").read_text(
            encoding="utf-8",
        )

        _full_prepare_chain()

        self.assertNotIn("invoke", source)
        self.assertNotIn("ToolRegistry", source)
        self.assertNotIn("ToolInvoker", source)

    def test_execution_prepare_has_no_legacy_coupling(self):
        found = self.scanner.find_violations_matching(
            self.root,
            EXECUTION_PREPARE_MODULE_PATHS,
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
                },
            ),
        )

        self.assertEqual(found, {})

        before = set(sys.modules)
        self._fresh_execution_prepare_import()
        newly_loaded = set(sys.modules) - before
        forbidden = {
            name
            for name in newly_loaded
            if name in LEGACY_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))

    def _fresh_execution_prepare_import(self):
        for module_name in list(sys.modules):
            if module_name in EXECUTION_PREPARE_IMPORT_MODULES:
                del sys.modules[module_name]

        for module_name in LEGACY_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in EXECUTION_PREPARE_IMPORT_MODULES:
            importlib.import_module(module_name)


if __name__ == "__main__":
    unittest.main()
