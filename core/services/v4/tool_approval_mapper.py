# =========================================================
# FILE: core/services/v4/tool_approval_mapper.py
# JARVIS v4 - TOOL APPROVAL MAPPING (Phase 10)
# =========================================================

from core.contracts.v4.reasoning import V4_TOOL_APPROVAL_REQUIREMENTS


def map_approval(
    *,
    side_effect_type: str,
    risk_level: str,
    plan_requires_approval: bool,
    blocked: bool,
) -> tuple[bool, str, str]:
    if blocked:
        return True, "explicit_confirmation", "Blocked or unclear goal; no executable tool without clarification."

    if side_effect_type in {"delete", "write", "external"}:
        requirement = "explicit_confirmation" if risk_level == "critical" else "required"
        return True, requirement, f"{side_effect_type} side effects require human approval."

    if side_effect_type == "draft":
        requirement = "required" if plan_requires_approval or risk_level in {"medium", "high", "critical"} else "not_required"
        return requirement != "not_required", requirement, "Draft or artifact persistence may require approval."

    if side_effect_type == "proposal_only":
        return True, "required", "Destructive proposal requires approval before any execution."

    if risk_level in {"high", "critical"} or plan_requires_approval:
        requirement = "explicit_confirmation" if risk_level == "critical" else "required"
        return True, requirement, "High-risk or plan-gated action requires approval."

    return False, "not_required", "Read-only inspection does not require approval."


def approval_requirement_valid(value: str) -> bool:
    return value in V4_TOOL_APPROVAL_REQUIREMENTS
