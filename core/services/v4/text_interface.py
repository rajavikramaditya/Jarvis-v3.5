# =========================================================
# FILE: core/services/v4/text_interface.py
# JARVIS v4 - USER-FACING TEXT INTERFACE (Phase 9 / 9A)
# =========================================================
#
# CONTRACT:
# - Render bridge results as readable user-facing text via response composer
# - Hide internal packets in normal mode
# - No tool execution, memory writes, or runtime bypass
# =========================================================

from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.contracts.v4.tool_selection import ToolSelectionResult
from core.contracts.v4.research import ResearchWorkflowResult
from core.contracts.v4.coding import CodingWorkflowResult
from core.contracts.v4.learning import V4LearningIntegrationResult
from core.services.v4.coding_workflow import format_coding_summary
from core.services.v4.learning_integration_service import format_learning_summary
from core.services.v4.research_workflow import format_research_summary
from core.services.v4.response_composer import (
    RESPONSE_MODE_ANSWER,
    compose_owner_response,
    default_next_action,
    determine_response_mode,
    provider_unavailable_without_fallback,
)
from core.services.v4.tool_selection_service import format_tool_decision_summary

def _should_append_tool_summary(
    result: V4RuntimeBridgeResult,
    tool_result: ToolSelectionResult | None,
) -> bool:
    if tool_result is None:
        return False
    if determine_response_mode(result) == RESPONSE_MODE_ANSWER:
        return False
    return True


def _should_append_research_summary(
    result: V4RuntimeBridgeResult,
    research_result: ResearchWorkflowResult | None,
) -> bool:
    if research_result is None:
        return False
    goal_type = result.goal_intake_summary.get("goal_type")
    if goal_type in {"status_request", "capabilities", "identity", "greeting"}:
        return False
    return True


PROVIDER_UNAVAILABLE_MESSAGE = (
    "v4 intelligence provider unavailable.\n"
    "No action was executed.\n"
    "Configure provider or use deterministic demo/fallback mode."
)


def render_user_response(
    result: V4RuntimeBridgeResult,
    *,
    tool_result: ToolSelectionResult | None = None,
    research_result: ResearchWorkflowResult | None = None,
    coding_result: CodingWorkflowResult | None = None,
    learning_result: V4LearningIntegrationResult | None = None,
    debug: bool = False,
) -> str:
    if debug:
        return _render_debug_response(
            result,
            tool_result=tool_result,
            research_result=research_result,
            coding_result=coding_result,
            learning_result=learning_result,
        )

    composed = compose_owner_response(result)
    body = composed.body

    if _should_append_tool_summary(result, tool_result):
        body = body + "\n" + format_tool_decision_summary(tool_result)
    if _should_append_research_summary(result, research_result):
        body = body + "\n" + format_research_summary(research_result)
    if coding_result is not None:
        body = body + "\n" + format_coding_summary(coding_result)
    if learning_result is not None:
        body = body + "\n" + format_learning_summary(learning_result)
    return body


def exit_code_for_result(result: V4RuntimeBridgeResult) -> int:
    if provider_unavailable_without_fallback(result):
        return 1
    if result.status in {"failed", "rejected"}:
        return 1
    if result.status == "submitted":
        runtime = result.runtime_result or {}
        if runtime.get("completed") is not True or runtime.get("verified") is not True:
            return 1
    return 0


def render_json_response(
    result: V4RuntimeBridgeResult,
    *,
    tool_result: ToolSelectionResult | None = None,
    research_result: ResearchWorkflowResult | None = None,
    coding_result: CodingWorkflowResult | None = None,
    learning_result: V4LearningIntegrationResult | None = None,
) -> str:
    import json

    composed = compose_owner_response(result)
    payload = {
        "status": result.status,
        "raw_user_goal": result.raw_user_goal,
        "understood_goal": result.goal_intake_summary.get("interpreted_goal"),
        "goal_type": result.goal_intake_summary.get("goal_type"),
        "response_mode": composed.mode,
        "provider_used_for_answer": composed.provider_used,
        "approval_required": result.approval_required,
        "verification_required": result.verification_required,
        "runtime_called": result.runtime_called,
        "required_clarification": result.required_clarification,
        "safe_default": result.safe_default,
        "failure_reason": result.failure_reason,
        "plan_summary": result.plan_summary,
        "next_action": default_next_action(result),
    }
    if tool_result is not None:
        payload["tool_decision"] = {
            "status": tool_result.status,
            "selected_tool": tool_result.selected_tool,
            "risk_level": tool_result.risk_level,
            "approval_required": tool_result.approval_required,
            "verification_hint": tool_result.verification_hint,
        }
    if research_result is not None:
        payload["research"] = {
            "status": research_result.status,
            "research_scope": research_result.research_scope,
            "subquestions": research_result.subquestions,
            "evidence_count": len(research_result.evidence_items),
            "conflict_detected": research_result.conflict_detected,
            "uncertainty": research_result.uncertainty,
            "recommendation": research_result.recommendation,
        }
    if coding_result is not None:
        payload["coding"] = {
            "status": coding_result.status,
            "coding_intent": coding_result.coding_intent,
            "approval_required": coding_result.approval_required,
            "approved_change_applied": coding_result.approved_change_applied,
            "verification_status": coding_result.verification_status,
            "files_changed": coding_result.files_changed,
        }
    if learning_result is not None:
        payload["learning"] = {
            "status": learning_result.status,
            "learning_type": learning_result.learning_type,
            "should_learn": learning_result.should_learn,
            "stored": learning_result.stored,
            "approval_required": learning_result.approval_required,
            "storage_reference": learning_result.storage_reference,
        }
    return json.dumps(payload, indent=2, sort_keys=True)


def _render_debug_response(
    result: V4RuntimeBridgeResult,
    *,
    tool_result: ToolSelectionResult | None = None,
    research_result: ResearchWorkflowResult | None = None,
    coding_result: CodingWorkflowResult | None = None,
    learning_result: V4LearningIntegrationResult | None = None,
) -> str:
    composed = compose_owner_response(result)
    lines = [
        render_user_response(
            result,
            tool_result=tool_result,
            research_result=research_result,
            coding_result=coding_result,
            learning_result=learning_result,
            debug=False,
        ),
        "",
        "Debug:",
        f"response_mode: {composed.mode}",
        f"provider_used_for_answer: {str(composed.provider_used).lower()}",
    ]
    lines.append(f"planning_status: {result.evidence_debug_summary.get('planning_status')}")
    lines.append(f"provider_status: {result.evidence_debug_summary.get('provider_status')}")
    lines.append(f"used_fallback: {result.evidence_debug_summary.get('used_fallback')}")
    if result.v35_payload is not None:
        lines.append(f"runtime_eligible: {result.v35_payload.runtime_eligible}")
        lines.append(f"authoritative_entry: {result.v35_payload.authoritative_entry}")
    return "\n".join(lines)
