# =========================================================
# FILE: core/services/execution_boundary.py
# JARVIS v3.5 - APPROVAL-ENFORCED EXECUTION BOUNDARY
# =========================================================
#
# CONTRACT:
# - Delegate to ToolInvoker only
# - No direct tool execution, runtime updates, file writes, or status changes
# - No orchestrator, executor, or reasoning integration
# =========================================================

from datetime import datetime, timezone

from core.contracts.runtime import ActionRecord
from core.services.sandbox import SandboxService
from core.services.tool_audit_log import ToolAuditLog
from core.services.tool_call_ledger import ToolCallLedger
from core.services.tool_invoker import ToolInvoker


class ExecutionBoundary:
    def __init__(
        self,
        tool_invoker: ToolInvoker,
        audit_log: ToolAuditLog | None = None,
        ledger: ToolCallLedger | None = None,
        sandbox_service: SandboxService | None = None,
    ):
        if not isinstance(tool_invoker, ToolInvoker):
            raise ValueError("tool_invoker_must_be_tool_invoker")
        if audit_log is not None and not isinstance(audit_log, ToolAuditLog):
            raise ValueError("audit_log_must_be_tool_audit_log")
        if ledger is not None and not isinstance(ledger, ToolCallLedger):
            raise ValueError("ledger_must_be_tool_call_ledger")
        if sandbox_service is not None and not isinstance(sandbox_service, SandboxService):
            raise ValueError("sandbox_service_must_be_sandbox_service")
        self.tool_invoker = tool_invoker
        self.audit_log = audit_log
        self.ledger = ledger
        self.sandbox_service = sandbox_service

    def execute(self, action: ActionRecord, call: dict) -> dict:
        call_id = self._call_id(call)
        if self.ledger is not None and call_id is not None and self.ledger.exists(call_id):
            result = self.ledger.get(call_id)
            result["idempotent"] = True
            return result

        if self.sandbox_service is not None:
            validation = self.sandbox_service.validate_request(call)
            if not validation["valid"]:
                result = self._blocked_from_sandbox(call, validation["reason"])
                if self.ledger is not None and call_id is not None:
                    result = dict(result)
                    result["idempotent"] = False
                    self.ledger.record(call_id, result)
                if self.audit_log is not None:
                    self.audit_log.append(self._audit_entry(action, result))
                return result

        result = self.tool_invoker.prepare_call(action, call)
        if self.ledger is not None and call_id is not None:
            result = dict(result)
            result["idempotent"] = False
            self.ledger.record(call_id, result)
        if self.audit_log is not None:
            self.audit_log.append(self._audit_entry(action, result))
        return result

    def _call_id(self, call):
        if not isinstance(call, dict):
            return None

        value = call.get("call_id")
        if not isinstance(value, str) or not value.strip():
            return None

        return value.strip()

    def _blocked_from_sandbox(self, call, reason):
        return {
            "status": "blocked",
            "allowed": False,
            "reason": reason,
            "tool": self._call_text(call, "tool"),
            "operation": self._call_text(call, "operation"),
            "risk_level": self._call_text(call, "risk_level"),
        }

    def _call_text(self, call, field_name):
        if not isinstance(call, dict):
            return None

        value = call.get(field_name)
        if not isinstance(value, str) or not value.strip():
            return None

        return value.strip()

    def _audit_entry(self, action, result):
        return {
            "action_id": getattr(action, "action_id", None),
            "operation": result.get("operation"),
            "tool": result.get("tool"),
            "status": result.get("status"),
            "allowed": result.get("allowed"),
            "reason": result.get("reason"),
            "risk_level": result.get("risk_level"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
