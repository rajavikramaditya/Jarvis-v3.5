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
from core.services.tool_audit_log import ToolAuditLog
from core.services.tool_invoker import ToolInvoker


class ExecutionBoundary:
    def __init__(self, tool_invoker: ToolInvoker, audit_log: ToolAuditLog | None = None):
        if not isinstance(tool_invoker, ToolInvoker):
            raise ValueError("tool_invoker_must_be_tool_invoker")
        if audit_log is not None and not isinstance(audit_log, ToolAuditLog):
            raise ValueError("audit_log_must_be_tool_audit_log")
        self.tool_invoker = tool_invoker
        self.audit_log = audit_log

    def execute(self, action: ActionRecord, call: dict) -> dict:
        result = self.tool_invoker.prepare_call(action, call)
        if self.audit_log is not None:
            self.audit_log.append(self._audit_entry(action, result))
        return result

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
