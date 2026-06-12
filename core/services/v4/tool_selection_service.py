# =========================================================
# FILE: core/services/v4/tool_selection_service.py
# JARVIS v4 - TOOL SELECTION AND RISK INTELLIGENCE (Phase 10)
# =========================================================
#
# CONTRACT:
# - Select tools and evaluate risk/approval from v4 bridge outputs
# - No tool execution, memory writes, or v3.5 runtime bypass
# =========================================================

from core.contracts.v4.reasoning import ToolUseDecision
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.contracts.v4.tool_selection import ToolSelectionResult
from core.services.v4.prompt_injection_guard import safety_notes_for_external_content
from core.services.v4.tool_approval_mapper import map_approval
from core.services.v4.tool_input_validator import validate_required_inputs
from core.services.v4.tool_metadata import lookup_tool, tools_for_goal_type


class ToolSelectionService:
    SERVICE_NAME = "v4_tool_selection"

    def decide(
        self,
        bridge_result: V4RuntimeBridgeResult,
        *,
        external_content: str | None = None,
        requested_tool: str | None = None,
    ) -> ToolSelectionResult:
        if not isinstance(bridge_result, V4RuntimeBridgeResult):
            raise ValueError("bridge_result_must_be_v4_runtime_bridge_result")

        safety_notes = list(
            safety_notes_for_external_content(external_content or bridge_result.raw_user_goal)
        )

        if bridge_result.status == "blocked":
            return self._blocked_result(bridge_result, safety_notes)

        policy = (bridge_result.evidence_debug_summary or {}).get("intelligence_policy") or {}
        if not isinstance(policy, dict):
            policy = {}
        if policy:
            policy_decision = policy.get("decision")
            blocked_tools = set(policy.get("blocked_tools") or [])
            if policy_decision == "blocked":
                return ToolSelectionResult(
                    status="blocked",
                    reason=str(policy.get("reason") or "Policy blocked tool use."),
                    risk_level="high",
                    approval_required=True,
                    side_effect_type="none",
                    blocked_reason="policy_blocked",
                    safety_notes=safety_notes,
                    verification_hint="Policy gate blocked this action.",
                )
            if requested_tool and requested_tool in blocked_tools:
                return ToolSelectionResult(
                    status="blocked",
                    reason=str(policy.get("reason") or "Policy blocked the requested tool."),
                    risk_level="high",
                    approval_required=True,
                    side_effect_type="none",
                    blocked_reason="policy_blocked_tool",
                    safety_notes=safety_notes,
                    verification_hint="Tool blocked by intelligence policy.",
                )

        goal_type = bridge_result.goal_intake_summary.get("goal_type", "uncertain")
        if goal_type in {"uncertain"}:
            return ToolSelectionResult(
                status="blocked",
                reason="Unclear goal; no executable tool selected.",
                risk_level="medium",
                approval_required=True,
                side_effect_type="none",
                blocked_reason="unclear_goal",
                safety_notes=safety_notes,
                verification_hint="Clarify intent before selecting tools.",
            )

        if goal_type in {
            "casual_answer",
            "greeting",
            "identity",
            "capabilities",
            "status_request",
        }:
            return ToolSelectionResult(
                status="no_tool_needed",
                reason="Conversational response does not require a tool.",
                risk_level="read",
                approval_required=False,
                side_effect_type="none",
                safety_notes=safety_notes,
                verification_hint="Confirm the answer addresses the question directly.",
            )

        if requested_tool is not None:
            metadata = lookup_tool(requested_tool)
            if metadata is None:
                return ToolSelectionResult(
                    status="tool_not_found",
                    reason=f"Tool '{requested_tool}' is not in the v4 catalog.",
                    risk_level="read",
                    approval_required=False,
                    side_effect_type="none",
                    blocked_reason="tool_not_found",
                    candidate_tools=sorted(_catalog_names()),
                    safety_notes=safety_notes,
                )
            return self._selected_from_metadata(
                bridge_result,
                metadata,
                safety_notes,
                extra_inputs=_inputs_for_goal(goal_type, bridge_result),
            )

        candidates = tools_for_goal_type(goal_type)
        if not candidates:
            return ToolSelectionResult(
                status="no_tool_needed",
                reason="No catalog tool is required for this goal type.",
                risk_level=bridge_result.plan_summary.get("risk_level", "read")
                if bridge_result.plan_summary
                else "read",
                approval_required=bool(bridge_result.approval_required),
                side_effect_type="none",
                safety_notes=safety_notes,
            )

        primary = candidates[0]
        if isinstance(policy, dict):
            blocked_tools = set(policy.get("blocked_tools") or [])
            if primary["tool_name"] in blocked_tools:
                return ToolSelectionResult(
                    status="blocked",
                    reason=str(policy.get("reason") or "Policy blocked primary tool."),
                    risk_level="high",
                    approval_required=True,
                    side_effect_type=primary.get("side_effect_type", "none"),
                    blocked_reason="policy_blocked_tool",
                    candidate_tools=[item["tool_name"] for item in candidates],
                    safety_notes=safety_notes,
                    verification_hint="Tool blocked by intelligence policy.",
                )
            if policy.get("decision") == "needs_approval":
                safety_notes.append(
                    f"Policy requires approval: {policy.get('reason', 'approval required')}"
                )
        return self._selected_from_metadata(
            bridge_result,
            primary,
            safety_notes,
            candidate_tools=[item["tool_name"] for item in candidates],
            extra_inputs=_inputs_for_goal(goal_type, bridge_result),
        )

    def decide_tool_by_name(
        self,
        tool_name: str,
        *,
        provided_inputs: dict | None = None,
        external_content: str | None = None,
    ) -> ToolSelectionResult:
        metadata = lookup_tool(tool_name)
        safety_notes = safety_notes_for_external_content(external_content or "")
        if metadata is None:
            return ToolSelectionResult(
                status="tool_not_found",
                reason=f"Tool '{tool_name}' is not in the v4 catalog.",
                risk_level="read",
                approval_required=False,
                side_effect_type="none",
                blocked_reason="tool_not_found",
                candidate_tools=sorted(_catalog_names()),
                safety_notes=safety_notes,
            )

        merged, missing = validate_required_inputs(metadata, provided_inputs or {})
        if missing:
            return ToolSelectionResult(
                status="invalid_arguments",
                reason="Required tool inputs are missing.",
                risk_level=metadata["risk_level"],
                approval_required=True,
                side_effect_type=metadata["side_effect_type"],
                selected_tool=metadata["tool_name"],
                required_inputs=merged,
                missing_inputs=missing,
                blocked_reason="missing_required_inputs",
                safety_notes=safety_notes,
                verification_hint=metadata.get("verification_hint"),
            )

        approval_required, approval_requirement, approval_reason = map_approval(
            side_effect_type=metadata["side_effect_type"],
            risk_level=metadata["risk_level"],
            plan_requires_approval=False,
            blocked=False,
        )
        tool_decision = ToolUseDecision(
            tool_selected=True,
            tool_name=metadata["tool_name"],
            reason=f"Selected {metadata['label']} from v4 catalog.",
            input_arguments=merged,
            risk_level=metadata["risk_level"],
            approval_requirement=approval_requirement,
            verification_hint=metadata.get("verification_hint"),
        )
        return ToolSelectionResult(
            status="selected",
            selected_tool=metadata["tool_name"],
            candidate_tools=[metadata["tool_name"]],
            reason=tool_decision.reason,
            required_inputs=merged,
            risk_level=metadata["risk_level"],
            approval_required=approval_required,
            approval_reason=approval_reason,
            side_effect_type=metadata["side_effect_type"],
            verification_hint=metadata.get("verification_hint"),
            safety_notes=safety_notes,
            tool_decision=tool_decision,
        )

    def _blocked_result(
        self,
        bridge_result: V4RuntimeBridgeResult,
        safety_notes: list[str],
    ) -> ToolSelectionResult:
        goal_type = bridge_result.goal_intake_summary.get("goal_type", "uncertain")
        side_effect = "proposal_only" if goal_type == "file_operation" else "none"
        return ToolSelectionResult(
            status="blocked",
            reason="Blocked plan; no executable tool selected.",
            risk_level="high" if bridge_result.approval_required else "medium",
            approval_required=True,
            side_effect_type=side_effect,
            blocked_reason=bridge_result.failure_reason or "clarification_required",
            safety_notes=safety_notes
            + ([f"Safe default: {bridge_result.safe_default}"] if bridge_result.safe_default else []),
            verification_hint="Require explicit targets and approval before destructive action.",
        )

    def _selected_from_metadata(
        self,
        bridge_result: V4RuntimeBridgeResult,
        metadata: dict,
        safety_notes: list[str],
        *,
        candidate_tools: list[str] | None = None,
        extra_inputs: dict | None = None,
    ) -> ToolSelectionResult:
        merged, missing = validate_required_inputs(metadata, extra_inputs or {})
        if missing and metadata["side_effect_type"] != "read_only":
            return ToolSelectionResult(
                status="invalid_arguments",
                reason="Required tool inputs are missing.",
                risk_level=metadata["risk_level"],
                approval_required=True,
                side_effect_type=metadata["side_effect_type"],
                selected_tool=metadata["tool_name"],
                candidate_tools=candidate_tools or [metadata["tool_name"]],
                required_inputs=merged,
                missing_inputs=missing,
                blocked_reason="missing_required_inputs",
                safety_notes=safety_notes,
                verification_hint=metadata.get("verification_hint"),
            )

        plan_requires_approval = bool(bridge_result.approval_required)
        risk_level = metadata["risk_level"]
        if goal_type_requires_write_approval(bridge_result):
            risk_level = "high"

        approval_required, approval_requirement, approval_reason = map_approval(
            side_effect_type=metadata["side_effect_type"],
            risk_level=risk_level,
            plan_requires_approval=plan_requires_approval,
            blocked=False,
        )

        if bridge_result.goal_intake_summary.get("goal_type") == "coding":
            safety_notes.append(
                "Repository inspection is read-only; any write/fix requires separate approval."
            )

        verification_hint = metadata.get("verification_hint")
        if bridge_result.plan_summary and bridge_result.plan_summary.get("evidence_required"):
            verification_hint = " + ".join(bridge_result.plan_summary["evidence_required"])

        tool_decision = ToolUseDecision(
            tool_selected=True,
            tool_name=metadata["tool_name"],
            reason=_selection_reason(bridge_result, metadata),
            input_arguments=merged,
            risk_level=risk_level,
            approval_requirement=approval_requirement,
            verification_hint=verification_hint,
            intake_id=bridge_result.goal_intake_summary.get("intake_id"),
        )

        return ToolSelectionResult(
            status="selected",
            selected_tool=metadata["tool_name"],
            candidate_tools=candidate_tools or [metadata["tool_name"]],
            reason=tool_decision.reason,
            required_inputs=merged,
            risk_level=risk_level,
            approval_required=approval_required,
            approval_reason=approval_reason,
            side_effect_type=metadata["side_effect_type"],
            verification_hint=verification_hint,
            safety_notes=safety_notes,
            tool_decision=tool_decision,
        )


def format_tool_decision_summary(result: ToolSelectionResult) -> str:
    if result.status == "no_tool_needed":
        return (
            "Tool decision: no tool needed\n"
            f"Risk: {_display_risk(result.risk_level)}\n"
            f"Approval required: {_yes_no(result.approval_required)}"
        )
    if result.status == "blocked":
        return (
            "Tool decision: blocked\n"
            f"Risk: {_display_risk(result.risk_level)}\n"
            f"Approval required: {_yes_no(result.approval_required)}\n"
            f"Blocked reason: {result.blocked_reason}"
        )
    if result.status in {"tool_not_found", "invalid_arguments"}:
        return (
            f"Tool decision: {result.status.replace('_', ' ')}\n"
            f"Risk: {_display_risk(result.risk_level)}\n"
            f"Approval required: {_yes_no(result.approval_required)}"
        )

    label = result.selected_tool or "none"
    return (
        f"Tool decision: {label} recommended\n"
        f"Risk: {_display_risk(result.risk_level)}\n"
        f"Approval required: {_yes_no(result.approval_required)}"
    )


def _selection_reason(bridge_result: V4RuntimeBridgeResult, metadata: dict) -> str:
    goal_type = bridge_result.goal_intake_summary.get("goal_type", "unknown")
    return (
        f"Recommend {metadata['label']} for {goal_type} goal planning; "
        "tool is selected but not executed in Phase 10."
    )


def _inputs_for_goal(goal_type: str, bridge_result: V4RuntimeBridgeResult) -> dict:
    if goal_type == "research":
        return {"query": bridge_result.raw_user_goal}
    if goal_type == "memory_recall":
        recall = bridge_result.memory_decision_summary.get("recall_query")
        return {"recall_query": recall or bridge_result.raw_user_goal}
    if goal_type in {"file_operation", "approval_action_request"}:
        return {"targets": ""}
    return {}


def goal_type_requires_write_approval(bridge_result: V4RuntimeBridgeResult) -> bool:
    return bridge_result.goal_intake_summary.get("goal_type") == "coding"


def _catalog_names() -> list[str]:
    from core.services.v4.tool_metadata import V4_TOOL_CATALOG

    return list(V4_TOOL_CATALOG.keys())


def _display_risk(risk_level: str) -> str:
    mapping = {"read": "low", "medium": "medium", "high": "high", "critical": "critical"}
    return mapping.get(risk_level, risk_level)


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"
