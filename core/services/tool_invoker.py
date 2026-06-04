# =========================================================
# FILE: core/services/tool_invoker.py
# JARVIS v3.5 - APPROVAL-ENFORCED TOOL INVOCATION SKELETON
# =========================================================
#
# CONTRACT:
# - Approval-enforced dry-run skeleton only
# - No provider invocation, runtime updates, status changes, or persistence
# - No orchestrator, executor, or reasoning integration
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.action_approvals import ActionApprovalLinker
from core.services.approval_gate import ApprovalGate
from core.services.policy import PolicyService
from core.services.tool_registry import ToolRegistryService


class ToolInvoker:
    def __init__(
        self,
        registry: ToolRegistryService,
        policy: PolicyService,
        approval_gate: ApprovalGate,
        action_approval_linker: ActionApprovalLinker,
    ):
        if not isinstance(registry, ToolRegistryService):
            raise ValueError("registry_must_be_tool_registry_service")
        if not isinstance(policy, PolicyService):
            raise ValueError("policy_must_be_policy_service")
        if not isinstance(approval_gate, ApprovalGate):
            raise ValueError("approval_gate_must_be_approval_gate")
        if not isinstance(action_approval_linker, ActionApprovalLinker):
            raise ValueError(
                "action_approval_linker_must_be_action_approval_linker"
            )

        self.registry = registry
        self.policy = policy
        self.approval_gate = approval_gate
        self.action_approval_linker = action_approval_linker

    def prepare_call(self, action: ActionRecord, call: dict) -> dict:
        if not isinstance(action, ActionRecord):
            raise ValueError("action_must_be_action_record")

        classification = self.policy.classify_call(call)
        risk_level = classification["risk_level"]
        tool_name = self._tool_name(call)
        operation = self._operation(call)
        provider = self._resolve_provider(tool_name, operation)

        if provider is None:
            return self._result(
                status="blocked",
                allowed=False,
                reason="missing_tool",
                tool=tool_name,
                operation=operation,
                risk_level=risk_level,
            )

        gate_action = self._action_with_risk(action, risk_level)

        if classification["requires_approval"]:
            self.action_approval_linker.ensure_request_for_action(gate_action)

        gate_result = self.approval_gate.can_proceed(gate_action)
        if not gate_result["allowed"]:
            return self._result(
                status="blocked",
                allowed=False,
                reason=gate_result["reason"],
                tool=tool_name,
                operation=operation,
                risk_level=risk_level,
            )

        return self._result(
            status="dry_run",
            allowed=True,
            reason=gate_result["reason"],
            tool=tool_name,
            operation=operation,
            risk_level=risk_level,
        )

    def invoke(self, call: dict) -> dict:
        classification = self.policy.classify_call(call)
        risk_level = classification["risk_level"]
        tool_name = self._tool_name(call)
        operation = self._operation(call)
        provider = self._resolve_provider(tool_name, operation)

        if provider is None:
            return self._result(
                status="blocked",
                allowed=False,
                reason="missing_tool",
                tool=tool_name,
                operation=operation,
                risk_level=risk_level,
            )

        if classification["requires_approval"]:
            return self._result(
                status="blocked",
                allowed=False,
                reason="approval_required",
                tool=tool_name,
                operation=operation,
                risk_level=risk_level,
            )

        return self._result(
            status="dry_run",
            allowed=True,
            reason="read_allowed",
            tool=tool_name,
            operation=operation,
            risk_level=risk_level,
        )

    def _action_with_risk(self, action, risk_level):
        return ActionRecord(
            action_id=action.action_id,
            task_id=action.task_id,
            kind=action.kind,
            status=action.status,
            risk_level=risk_level,
            created_at=action.created_at,
        )

    def _resolve_provider(self, tool_name, operation):
        if tool_name is not None:
            return self.registry.resolve_tool(name=tool_name)

        return self.registry.resolve_tool(operation=operation)

    def _tool_name(self, call):
        if not isinstance(call, dict):
            return None

        value = call.get("tool") or call.get("name")
        if not isinstance(value, str) or not value.strip():
            return None

        return value.strip()

    def _operation(self, call):
        if not isinstance(call, dict):
            return None

        value = call.get("operation")
        if not isinstance(value, str) or not value.strip():
            return None

        return value.strip()

    def _result(self, status, allowed, reason, tool, operation, risk_level):
        return {
            "status": status,
            "allowed": allowed,
            "reason": reason,
            "tool": tool,
            "operation": operation,
            "risk_level": risk_level,
        }
