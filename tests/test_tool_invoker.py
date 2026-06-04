import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.policy import PolicyService
from core.services.tool_invoker import ToolInvoker
from core.services.tool_registry import ToolRegistryService


class ToolInvokerTests(unittest.TestCase):
    def test_read_call_returns_dry_run_and_no_approval_request(self):
        with self._workspace() as context:
            action = self._action("read")
            call = {"tool": "legacy.file.exists", "operation": "exists"}

            result = context["invoker"].prepare_call(action, call)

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
            self.assertIsNone(context["approval_service"].get_request(action.action_id))

    def test_local_write_without_approval_blocks_and_creates_request(self):
        with self._workspace() as context:
            action = self._action("read")
            call = {"tool": "legacy.file.write_file", "operation": "write_file"}

            result = context["invoker"].prepare_call(action, call)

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
            request = context["approval_service"].get_request(action.action_id)
            self.assertEqual(request.approval_id, action.action_id)
            self.assertEqual(request.risk_level, "local_write")

    def test_local_write_with_approval_returns_dry_run(self):
        with self._workspace() as context:
            action = self._action("read")
            context["approval_service"].record_decision(
                ApprovalDecision(
                    approval_id=action.action_id,
                    decision="approved",
                    rationale="Approved for dry run",
                    decided_by="tester",
                ),
            )
            call = {"tool": "legacy.file.write_file", "operation": "write_file"}

            result = context["invoker"].prepare_call(action, call)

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
            self.assertIsNotNone(context["approval_service"].get_request(action.action_id))

    def test_destructive_unapproved_call_blocks(self):
        with self._workspace() as context:
            action = self._action("read")
            call = {"tool": "legacy.shell.run", "operation": "run_command"}

            result = context["invoker"].prepare_call(action, call)

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["allowed"], False)
            self.assertEqual(result["reason"], "approval_required")
            self.assertEqual(result["risk_level"], "destructive")

    def test_missing_tool_blocks(self):
        with self._workspace() as context:
            action = self._action("read")
            call = {"tool": "legacy.file.missing", "operation": "exists"}

            result = context["invoker"].prepare_call(action, call)

            self.assertEqual(
                result,
                {
                    "status": "blocked",
                    "allowed": False,
                    "reason": "missing_tool",
                    "tool": "legacy.file.missing",
                    "operation": "exists",
                    "risk_level": "read",
                },
            )

    def test_provider_invoke_is_never_called(self):
        with self._workspace() as context:
            action = self._action("read")

            context["invoker"].prepare_call(
                action,
                {"tool": "legacy.file.exists", "operation": "exists"},
            )
            context["invoker"].invoke(
                {"tool": "legacy.file.exists", "operation": "exists"},
            )

            self.assertEqual(context["provider"].invoked, 0)

    def test_invoke_read_call_returns_dry_run_without_provider_invoke(self):
        with self._workspace() as context:
            result = context["invoker"].invoke(
                {"tool": "legacy.file.exists", "operation": "exists"},
            )

            self.assertEqual(result["status"], "dry_run")
            self.assertEqual(result["allowed"], True)
            self.assertEqual(result["reason"], "read_allowed")
            self.assertEqual(context["provider"].invoked, 0)

    def test_invoke_write_call_blocks_without_action_context(self):
        with self._workspace() as context:
            result = context["invoker"].invoke(
                {"tool": "legacy.file.write_file", "operation": "write_file"},
            )

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["allowed"], False)
            self.assertEqual(result["reason"], "approval_required")
            self.assertEqual(context["provider"].invoked, 0)

    def test_action_record_is_not_mutated_and_no_runtime_store_file_created(self):
        with self._workspace() as context:
            action = self._action("read")
            before = action.to_dict()
            runtime_path = context["root"] / "runtime_store.json"

            context["invoker"].prepare_call(
                action,
                {"tool": "legacy.file.write_file", "operation": "write_file"},
            )

            self.assertEqual(action.to_dict(), before)
            self.assertFalse(runtime_path.exists())

    def _workspace(self):
        return _ToolInvokerWorkspace()

    def _action(self, risk_level):
        return ActionRecord(
            task_id="task-1",
            kind="file_operation",
            status="proposed",
            risk_level=risk_level,
        )


class _ToolInvokerWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.approval_service = ApprovalService(self.root / "approvals.json")
        self.registry = ToolRegistryService()
        self.provider = _Provider(
            [
                self._spec("legacy.file.exists", "exists"),
                self._spec("legacy.file.write_file", "write_file"),
                self._spec("legacy.shell.run", "run_command"),
            ],
        )
        self.registry.register_provider("legacy", self.provider)
        invoker = ToolInvoker(
            registry=self.registry,
            policy=PolicyService(),
            approval_gate=ApprovalGate(self.approval_service),
            action_approval_linker=ActionApprovalLinker(self.approval_service),
        )
        return {
            "root": self.root,
            "approval_service": self.approval_service,
            "provider": self.provider,
            "invoker": invoker,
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
