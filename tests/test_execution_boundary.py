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
from core.services.tool_audit_log import ToolAuditLog
from core.services.tool_call_ledger import ToolCallLedger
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

    def test_writes_one_audit_entry_when_audit_log_provided(self):
        with self._workspace(with_audit=True) as context:
            action = self._action("read")

            result = context["boundary"].execute(
                action,
                {"tool": "legacy.file.exists", "operation": "exists"},
            )

            entries = context["audit_log"].read_all()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["action_id"], action.action_id)
            self.assertEqual(entries[0]["operation"], result["operation"])
            self.assertEqual(entries[0]["tool"], result["tool"])
            self.assertEqual(entries[0]["status"], result["status"])
            self.assertEqual(entries[0]["allowed"], result["allowed"])
            self.assertEqual(entries[0]["reason"], result["reason"])
            self.assertEqual(entries[0]["risk_level"], result["risk_level"])
            self.assertTrue(entries[0]["timestamp"])

    def test_no_audit_file_created_if_no_audit_log_provided(self):
        with self._workspace() as context:
            action = self._action("read")
            audit_path = context["root"] / "tool_audit.jsonl"

            context["boundary"].execute(
                action,
                {"tool": "legacy.file.exists", "operation": "exists"},
            )

            self.assertFalse(audit_path.exists())

    def test_blocked_and_dry_run_results_are_audited(self):
        with self._workspace(with_audit=True) as context:
            action = self._action("read")

            context["boundary"].execute(
                action,
                {"tool": "legacy.file.exists", "operation": "exists"},
            )
            context["boundary"].execute(
                action,
                {"tool": "legacy.file.write_file", "operation": "write_file"},
            )

            entries = context["audit_log"].read_all()
            self.assertEqual([entry["status"] for entry in entries], ["dry_run", "blocked"])

    def test_repeated_call_id_returns_same_stored_result(self):
        with self._workspace(with_ledger=True) as context:
            action = self._action("read")
            call = {
                "call_id": "call-1",
                "tool": "legacy.file.exists",
                "operation": "exists",
            }

            first = context["boundary"].execute(action, call)
            second = context["boundary"].execute(action, call)

            self.assertEqual(first["status"], "dry_run")
            self.assertFalse(first["idempotent"])
            self.assertEqual(second, {**first, "idempotent": True})
            self.assertEqual(context["provider"].invoked, 0)

    def test_repeated_call_id_does_not_create_duplicate_audit_entry(self):
        with self._workspace(with_audit=True, with_ledger=True) as context:
            action = self._action("read")
            call = {
                "call_id": "call-1",
                "tool": "legacy.file.exists",
                "operation": "exists",
            }

            context["boundary"].execute(action, call)
            context["boundary"].execute(action, call)

            entries = context["audit_log"].read_all()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["status"], "dry_run")

    def test_call_without_call_id_keeps_current_behavior(self):
        with self._workspace(with_ledger=True) as context:
            action = self._action("read")
            call = {"tool": "legacy.file.exists", "operation": "exists"}

            first = context["boundary"].execute(action, call)
            second = context["boundary"].execute(action, call)

            self.assertEqual(first, second)
            self.assertNotIn("idempotent", first)
            self.assertFalse((context["root"] / "tool_calls.json").exists())

    def test_blocked_result_is_idempotent(self):
        with self._workspace(with_ledger=True) as context:
            action = self._action("read")
            call = {
                "call_id": "call-1",
                "tool": "legacy.file.write_file",
                "operation": "write_file",
            }

            first = context["boundary"].execute(action, call)
            second = context["boundary"].execute(action, call)

            self.assertEqual(first["status"], "blocked")
            self.assertFalse(first["idempotent"])
            self.assertEqual(second, {**first, "idempotent": True})

    def test_dry_run_result_is_idempotent(self):
        with self._workspace(with_ledger=True) as context:
            action = self._action("read")
            call = {
                "call_id": "call-1",
                "tool": "legacy.file.exists",
                "operation": "exists",
            }

            first = context["boundary"].execute(action, call)
            second = context["boundary"].execute(action, call)

            self.assertEqual(first["status"], "dry_run")
            self.assertFalse(first["idempotent"])
            self.assertTrue(second["idempotent"])

    def test_boundary_rejects_invalid_ledger(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                ExecutionBoundary(context["tool_invoker"], ledger=object())

            self.assertEqual(str(error.exception), "ledger_must_be_tool_call_ledger")

    def test_boundary_rejects_invalid_tool_invoker(self):
        with self.assertRaises(ValueError) as error:
            ExecutionBoundary(object())

        self.assertEqual(str(error.exception), "tool_invoker_must_be_tool_invoker")

    def test_boundary_rejects_invalid_audit_log(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                ExecutionBoundary(context["tool_invoker"], object())

            self.assertEqual(str(error.exception), "audit_log_must_be_tool_audit_log")

    def _workspace(self, with_audit=False, with_ledger=False):
        return _ExecutionBoundaryWorkspace(
            with_audit=with_audit,
            with_ledger=with_ledger,
        )

    def _action(self, risk_level):
        return ActionRecord(
            task_id="task-1",
            kind="file_operation",
            status="proposed",
            risk_level=risk_level,
        )


class _ExecutionBoundaryWorkspace:
    def __init__(self, with_audit=False, with_ledger=False):
        self.with_audit = with_audit
        self.with_ledger = with_ledger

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
        self.tool_invoker = ToolInvoker(
            registry=self.registry,
            policy=PolicyService(),
            approval_gate=ApprovalGate(self.approval_service),
            action_approval_linker=ActionApprovalLinker(self.approval_service),
        )
        self.audit_log = (
            ToolAuditLog(self.root / "tool_audit.jsonl") if self.with_audit else None
        )
        self.ledger = (
            ToolCallLedger(self.root / "tool_calls.json") if self.with_ledger else None
        )
        return {
            "root": self.root,
            "approval_service": self.approval_service,
            "provider": self.provider,
            "tool_invoker": self.tool_invoker,
            "audit_log": self.audit_log,
            "ledger": self.ledger,
            "boundary": ExecutionBoundary(
                self.tool_invoker,
                audit_log=self.audit_log,
                ledger=self.ledger,
            ),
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
