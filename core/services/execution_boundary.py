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

from core.contracts.runtime import ActionRecord
from core.services.tool_invoker import ToolInvoker


class ExecutionBoundary:
    def __init__(self, tool_invoker: ToolInvoker):
        if not isinstance(tool_invoker, ToolInvoker):
            raise ValueError("tool_invoker_must_be_tool_invoker")
        self.tool_invoker = tool_invoker

    def execute(self, action: ActionRecord, call: dict) -> dict:
        return self.tool_invoker.prepare_call(action, call)
