import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.execution_boundary import ExecutionBoundary
from core.services.policy import PolicyService
from core.services.tool_invoker import ToolInvoker
from core.services.tool_registry import ToolRegistryService


class ExecutionBoundaryTests(unittest.TestCase):
    def test_read_dry_run_passes_through(self):
        with self._workspace() as context:
            action = self._action("read")
            call = {"tool": "legacy.file.exists", "operation": "exists"}

            result = context["boundary"].execute(action, call)

            self.assertEqual(
                result,
                {
                    "status": "dry_run",
                    "allowed": True,
                    "reason": "read_allowed",
                    "tool": "legacy.file.exists",
                    "operation": "exists",
                    "risk_level": "read",
                },
            )

    def test_blocked_result_passes_through(self):
        with self._workspace() as context:
            action = self._action("read")
            call = {"tool": "legacy.file.write_file", "operation": "write_file"}

            result = context["boundary"].execute(action, call)

            self.assertEqual(
                result,
                {
                    "status": "blocked",
                    "allowed": False,
                    "reason": "approval_required",
                    "tool": "legacy.file.write_file",
                    "operation": "write_file",
                    "risk_level": "local_write",
                },
            )

    def test_approved_write_dry_run_passes_through(self):
        with self._workspace() as context:
            action = self._action("read")
            context["approval_service"].record_decision(
                ApprovalDecision(
                    approval_id=action.action_id,
                    decision="approved",
                    rationale="Approved dry run",
                    decided_by="tester",
                ),
            )
            call = {"tool": "legacy.file.write_file", "operation": "write_file"}

            result = context["boundary"].execute(action, call)

            self.assertEqual(
                result,
                {
                    "status": "dry_run",
                    "allowed": True,
                    "reason": "approved",
                    "tool": "legacy.file.write_file",
                    "operation": "write_file",
                    "risk_level": "local_write",
                },
            )

    def test_provider_invoke_is_never_called(self):
        with self._workspace() as context:
            action = self._action("read")

            context["boundary"].execute(
                action,
                {"tool": "legacy.file.exists", "operation": "exists"},
            )

            self.assertEqual(context["provider"].invoked, 0)

    def test_no_runtime_store_usage_or_status_mutation(self):
        with self._workspace() as context:
            action = self._action("read")
            before = action.to_dict()
            runtime_path = context["root"] / "runtime_store.json"

            context["boundary"].execute(
                action,
                {"tool": "legacy.file.write_file", "operation": "write_file"},
            )

            self.assertEqual(action.to_dict(), before)
            self.assertFalse(runtime_path.exists())

    def test_boundary_rejects_invalid_tool_invoker(self):
        with self.assertRaises(ValueError) as error:
            ExecutionBoundary(object())

        self.assertEqual(str(error.exception), "tool_invoker_must_be_tool_invoker")

    def _workspace(self):
        return _ExecutionBoundaryWorkspace()

    def _action(self, risk_level):
        return ActionRecord(
            task_id="task-1",
            kind="file_operation",
            status="proposed",
            risk_level=risk_level,
        )


class _ExecutionBoundaryWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.approval_service = ApprovalService(self.root / "approvals.json")
        self.registry = ToolRegistryService()
        self.provider = _Provider(
            [
                self._spec("legacy.file.exists", "exists"),
                self._spec("legacy.file.write_file", "write_file"),
            ],
        )
        self.registry.register_provider("legacy", self.provider)
        tool_invoker = ToolInvoker(
            registry=self.registry,
            policy=PolicyService(),
            approval_gate=ApprovalGate(self.approval_service),
            action_approval_linker=ActionApprovalLinker(self.approval_service),
        )
        return {
            "root": self.root,
            "approval_service": self.approval_service,
            "provider": self.provider,
            "boundary": ExecutionBoundary(tool_invoker),
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()

    def _spec(self, name, operation):
        return {
            "name": name,
            "operation": operation,
            "risk_level": "read",
        }


class _Provider:
    def __init__(self, specs):
        self.specs = specs
        self.invoked = 0

    def describe_tools(self, scope=None):
        return [dict(spec) for spec in self.specs]

    def invoke(self, call):
        self.invoked += 1
        return {"success": True}


if __name__ == "__main__":
    unittest.main()
