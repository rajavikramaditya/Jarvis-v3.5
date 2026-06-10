# =========================================================
# FILE: core/services/v4/text_interface.py
# JARVIS v4 - USER-FACING TEXT INTERFACE (Phase 9)
# =========================================================
#
# CONTRACT:
# - Render bridge results as readable user-facing text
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
from core.services.v4.tool_selection_service import format_tool_decision_summary

PROVIDER_UNAVAILABLE_MESSAGE = (
    "v4 intelligence provider unavailable.\n"
    "No action was executed.\n"
    "Configure provider or use deterministic demo/fallback mode."
)

_VERIFICATION_EVIDENCE_LABELS = {
    "PROJECT_STATUS.md": "PROJECT_STATUS.md",
    "docs/v4/V4_EXECUTION_ORDER.md": "active execution order",
    "memory_provenance": "memory provenance",
    "repository_evidence": "repository evidence",
    "repository_evidence_over_memory": "repository evidence over memory",
    "citations": "citations",
    "source_tradeoffs": "source tradeoffs",
    "tests": "tests",
    "diff_evidence": "diff evidence",
    "explicit_file_targets": "explicit file targets",
    "approval_record": "approval record",
    "direct_answer_check": "direct answer check",
    "interpreted_goal_evidence": "interpreted goal evidence",
    "provider_evidence": "provider evidence",
}

_GARBLED_EVIDENCE_ALIASES = {
    "memormd": "memory provenance",
}


def render_user_response(
    result: V4RuntimeBridgeResult,
    *,
    tool_result: ToolSelectionResult | None = None,
    research_result: ResearchWorkflowResult | None = None,
    coding_result: CodingWorkflowResult | None = None,
    learning_result: V4LearningIntegrationResult | None = None,
    debug: bool = False,
) -> str:
    if _provider_unavailable_without_fallback(result):
        return PROVIDER_UNAVAILABLE_MESSAGE

    if debug:
        return _render_debug_response(
            result,
            tool_result=tool_result,
            research_result=research_result,
            coding_result=coding_result,
            learning_result=learning_result,
        )

    if result.status == "blocked":
        body = _render_blocked_response(result)
    elif result.status == "rejected":
        body = _render_rejected_response(result)
    elif result.status == "failed":
        body = _render_failed_response(result)
    else:
        body = _render_ready_or_submitted_response(result)

    if tool_result is not None:
        body = body + "\n" + format_tool_decision_summary(tool_result)
    if research_result is not None:
        body = body + "\n" + format_research_summary(research_result)
    if coding_result is not None:
        body = body + "\n" + format_coding_summary(coding_result)
    if learning_result is not None:
        body = body + "\n" + format_learning_summary(learning_result)
    return body


def exit_code_for_result(result: V4RuntimeBridgeResult) -> int:
    if _provider_unavailable_without_fallback(result):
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

    payload = {
        "status": result.status,
        "raw_user_goal": result.raw_user_goal,
        "understood_goal": result.goal_intake_summary.get("interpreted_goal"),
        "goal_type": result.goal_intake_summary.get("goal_type"),
        "approval_required": result.approval_required,
        "verification_required": result.verification_required,
        "runtime_called": result.runtime_called,
        "required_clarification": result.required_clarification,
        "safe_default": result.safe_default,
        "failure_reason": result.failure_reason,
        "plan_summary": result.plan_summary,
        "next_action": _next_action(result),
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


def _provider_unavailable_without_fallback(result: V4RuntimeBridgeResult) -> bool:
    debug = result.evidence_debug_summary or {}
    provider_status = debug.get("provider_status")
    used_fallback = debug.get("used_fallback")
    if provider_status == "unavailable" and used_fallback is False:
        return True
    if result.status == "rejected" and result.failure_reason == "provider_unavailable":
        return True
    return False


def _render_blocked_response(result: V4RuntimeBridgeResult) -> str:
    lines = [
        "Clarification needed.",
        f"Reason: {_human_reason(result)}",
    ]
    if result.required_clarification:
        lines.append(f"Question: {result.required_clarification}")
    lines.append(f"Approval required: {_yes_no(result.approval_required)}")
    lines.append(f"Runtime called: no")
    if result.safe_default:
        lines.append(f"Safe default: {result.safe_default}")
    lines.append(f"Next action: {_next_action(result)}")
    return "\n".join(lines)


def _render_rejected_response(result: V4RuntimeBridgeResult) -> str:
    lines = [
        "v4 could not prepare a safe plan.",
        f"Reason: {result.failure_reason or 'invalid_plan'}",
        "No action was executed.",
        f"Next action: {_next_action(result)}",
    ]
    return "\n".join(lines)


def _render_failed_response(result: V4RuntimeBridgeResult) -> str:
    lines = [
        "Bridge/runtime error.",
        f"Error: {result.failure_reason or 'runtime_failure'}",
        "What was not done: the goal was not completed or verified.",
        f"Runtime called: {_yes_no(result.runtime_called)}",
        f"Next action: {_next_action(result)}",
    ]
    return "\n".join(lines)


def _render_ready_or_submitted_response(result: V4RuntimeBridgeResult) -> str:
    intake = result.goal_intake_summary
    plan = result.plan_summary or {}
    lines = [
        f"Understood goal: {intake.get('interpreted_goal') or intake.get('raw_input')}",
        f"Goal type: {intake.get('goal_type', 'unknown')}",
    ]
    if plan:
        task_count = plan.get("task_count", 0)
        lines.append(
            f"Plan: {plan.get('goal_summary')} ({task_count} task{'s' if task_count != 1 else ''})"
        )
    if result.verification_required:
        evidence = plan.get("evidence_required") or []
        if evidence:
            lines.append(f"Verification needed: {_format_verification_evidence(evidence)}")
        else:
            lines.append("Verification needed: yes")
    lines.append(f"Approval required: {_yes_no(result.approval_required)}")
    lines.append(f"Bridge status: {result.status}")
    lines.append(f"Runtime called: {_yes_no(result.runtime_called)}")
    if result.status == "submitted":
        runtime = result.runtime_result or {}
        lines.append(f"Runtime completed: {_yes_no(runtime.get('completed') is True)}")
        lines.append(f"Runtime verified: {_yes_no(runtime.get('verified') is True)}")
        if runtime.get("completed") is True and runtime.get("verified") is True:
            lines.append("Result: runtime executed and verified through v3.5 path.")
        else:
            lines.append("Result: runtime ran but the goal is not verified complete.")
    else:
        lines.append("Result: plan prepared only; execution not claimed.")
    lines.append(f"Next action: {_next_action(result)}")
    return "\n".join(lines)


def _render_debug_response(
    result: V4RuntimeBridgeResult,
    *,
    tool_result: ToolSelectionResult | None = None,
    research_result: ResearchWorkflowResult | None = None,
    coding_result: CodingWorkflowResult | None = None,
    learning_result: V4LearningIntegrationResult | None = None,
) -> str:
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
    ]
    lines.append(f"planning_status: {result.evidence_debug_summary.get('planning_status')}")
    lines.append(f"provider_status: {result.evidence_debug_summary.get('provider_status')}")
    lines.append(f"used_fallback: {result.evidence_debug_summary.get('used_fallback')}")
    if result.v35_payload is not None:
        lines.append(f"runtime_eligible: {result.v35_payload.runtime_eligible}")
        lines.append(f"authoritative_entry: {result.v35_payload.authoritative_entry}")
    return "\n".join(lines)


def _human_reason(result: V4RuntimeBridgeResult) -> str:
    if result.failure_reason == "destructive_file_operation":
        return "deleting files is risky and target files are unknown."
    if result.intent_decision_summary.get("why_needed"):
        return str(result.intent_decision_summary["why_needed"])
    return result.failure_reason or "clarification_required"


def _next_action(result: V4RuntimeBridgeResult) -> str:
    if _provider_unavailable_without_fallback(result):
        return "Configure provider per docs/v4/PROVIDER_SETUP.md or rely on deterministic fallback."
    if result.status == "blocked":
        return "Answer the clarification question, then rerun the v4 command."
    if result.status == "rejected":
        return "Rephrase the goal or inspect with --debug."
    if result.status == "failed":
        return "Review the error, fix inputs/paths, and retry if appropriate."
    if result.approval_required:
        return "Review the plan and provide explicit approval before any write/runtime action."
    if result.status == "ready" and result.v35_payload and result.v35_payload.runtime_eligible:
        return "Review the plan, then rerun with --execute --base-dir <dir> if approved."
    if result.status == "submitted" and (result.runtime_result or {}).get("verified") is True:
        return "Inspect runtime evidence or continue with the next approved step."
    return "Review the plan and continue through the approved v3.5 path when ready."


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _format_verification_evidence(evidence: list[str]) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    for raw in evidence:
        token = str(raw).strip()
        if not token:
            continue
        token = _GARBLED_EVIDENCE_ALIASES.get(token.lower(), token)
        label = _VERIFICATION_EVIDENCE_LABELS.get(token, _humanize_evidence_token(token))
        if label in seen:
            continue
        seen.add(label)
        labels.append(label)
    return " + ".join(labels)


def _humanize_evidence_token(token: str) -> str:
    lowered = token.lower()
    if lowered in _GARBLED_EVIDENCE_ALIASES:
        return _GARBLED_EVIDENCE_ALIASES[lowered]
    if lowered.endswith(".md") and "/" not in token:
        return token
    return token.replace("_", " ")
