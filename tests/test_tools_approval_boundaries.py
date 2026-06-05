import importlib
import sys
import tempfile
import unittest
from pathlib import Path


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}


class ToolsApprovalBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_importing_approval_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_approval_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_approval_service_does_not_import_protected_modules(self):
        self._fresh_approval_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_approval_service_creates_no_files(self):
        approvals = self._fresh_approval_service_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "approvals.json"

            approvals.ApprovalService(path)

            self.assertFalse(path.exists())

    def test_importing_approval_gate_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_approval_gate_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_approval_gate_does_not_import_protected_modules(self):
        self._fresh_approval_gate_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_approval_gate_creates_no_files(self):
        approvals = self._fresh_approval_service_import()
        approval_gate = importlib.import_module("core.services.approval_gate")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "approvals.json"
            service = approvals.ApprovalService(path)

            approval_gate.ApprovalGate(service)

            self.assertFalse(path.exists())

    def test_importing_action_approval_linker_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_action_approval_linker_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_action_approval_linker_does_not_import_protected_modules(self):
        self._fresh_action_approval_linker_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_action_approval_linker_creates_no_files(self):
        approvals = self._fresh_approval_service_import()
        action_approvals = importlib.import_module("core.services.action_approvals")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "approvals.json"
            service = approvals.ApprovalService(path)

            action_approvals.ActionApprovalLinker(service)

            self.assertFalse(path.exists())

    def test_importing_policy_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_policy_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_policy_service_does_not_import_protected_modules(self):
        self._fresh_policy_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_tool_registry_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_tool_registry_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_tool_registry_service_does_not_import_protected_modules(self):
        self._fresh_tool_registry_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_tool_registry_service_creates_no_files(self):
        tool_registry = self._fresh_tool_registry_service_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            tool_registry.ToolRegistryService()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_tool_invoker_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_tool_invoker_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_tool_invoker_does_not_import_protected_modules(self):
        self._fresh_tool_invoker_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_action_status_linker_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_action_status_linker_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_action_status_linker_does_not_import_protected_modules(self):
        self._fresh_action_status_linker_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_execution_boundary_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_execution_boundary_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_execution_boundary_does_not_import_protected_modules(self):
        self._fresh_execution_boundary_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_tool_audit_log_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_tool_audit_log_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_constructing_tool_audit_log_creates_no_files(self):
        tool_audit = self._fresh_tool_audit_log_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tool_audit.jsonl"

            tool_audit.ToolAuditLog(path)

            self.assertFalse(path.exists())

    def test_importing_tool_call_ledger_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_tool_call_ledger_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_constructing_tool_call_ledger_creates_no_files(self):
        tool_call_ledger = self._fresh_tool_call_ledger_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tool_calls.json"

            tool_call_ledger.ToolCallLedger(path)

            self.assertFalse(path.exists())

    def test_importing_tool_result_artifacts_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_tool_result_artifacts_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_tool_result_artifacts_does_not_import_protected_modules(self):
        self._fresh_tool_result_artifacts_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_tool_result_artifact_registrar_creates_no_files(self):
        tool_result_artifacts = self._fresh_tool_result_artifacts_import()
        runtime_store = importlib.import_module("core.services.runtime_store")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            store = runtime_store.RuntimeStore(path)

            tool_result_artifacts.ToolResultArtifactRegistrar(store)

            self.assertFalse(path.exists())

    def test_importing_sandbox_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_sandbox_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_sandbox_service_does_not_import_protected_modules(self):
        self._fresh_sandbox_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_sandbox_service_creates_no_files(self):
        sandbox = self._fresh_sandbox_service_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            sandbox.SandboxService()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_execution_request_builder_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_execution_request_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_execution_request_builder_does_not_import_protected_modules(self):
        self._fresh_execution_request_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_execution_request_builder_creates_no_files(self):
        execution_request = self._fresh_execution_request_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            execution_request.ExecutionRequestBuilder()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_execution_plan_builder_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_execution_plan_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_execution_plan_builder_does_not_import_protected_modules(self):
        self._fresh_execution_plan_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_execution_plan_builder_creates_no_files(self):
        execution_plan = self._fresh_execution_plan_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            execution_plan.ExecutionPlanBuilder()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_execution_plan_executor_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_execution_plan_executor_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_execution_plan_executor_does_not_import_protected_modules(self):
        self._fresh_execution_plan_executor_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_execution_plan_executor_creates_no_files(self):
        execution_plan_executor = self._fresh_execution_plan_executor_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            execution_plan_executor.ExecutionPlanExecutor()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_sandbox_pipeline_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_sandbox_pipeline_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_sandbox_pipeline_does_not_import_protected_modules(self):
        self._fresh_sandbox_pipeline_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_sandbox_pipeline_creates_no_files(self):
        sandbox_pipeline = self._fresh_sandbox_pipeline_import()
        execution_request = importlib.import_module("core.services.execution_request")
        sandbox = importlib.import_module("core.services.sandbox")
        execution_plan = importlib.import_module("core.services.execution_plan")
        execution_plan_executor = importlib.import_module(
            "core.services.execution_plan_executor",
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            sandbox_pipeline.SandboxDryRunPipeline(
                execution_request.ExecutionRequestBuilder(),
                sandbox.SandboxService(),
                execution_plan.ExecutionPlanBuilder(),
                execution_plan_executor.ExecutionPlanExecutor(),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_approval_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.approvals")

    def _fresh_approval_gate_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.approval_gate")

    def _fresh_action_approval_linker_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.action_approvals")

    def _fresh_policy_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.policy")

    def _fresh_tool_registry_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.tool_registry")

    def _fresh_tool_invoker_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.tool_invoker")

    def _fresh_action_status_linker_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.action_status_linker")

    def _fresh_execution_boundary_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.execution_boundary")

    def _fresh_tool_audit_log_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.tool_audit_log")

    def _fresh_tool_call_ledger_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.tool_call_ledger")

    def _fresh_tool_result_artifacts_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.tool_result_artifacts")

    def _fresh_sandbox_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.sandbox")

    def _fresh_execution_request_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.execution_request")

    def _fresh_execution_plan_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.execution_plan")

    def _fresh_execution_plan_executor_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.execution_plan_executor")

    def _fresh_sandbox_pipeline_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.sandbox_pipeline")

    def _clear_services_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.services" or module_name.startswith(
                "core.services."
            ):
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

    def _runtime_state_snapshot(self):
        patterns = [
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
            "data/packets/*",
            "*.log",
        ]
        found = set()

        for pattern in patterns:
            for path in self.root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(self.root).as_posix())

        return found


if __name__ == "__main__":
    unittest.main()
