# =========================================================
# FILE: core/services/v4/tool_metadata.py
# JARVIS v4 - TOOL METADATA CATALOG (Phase 10)
# =========================================================
#
# CONTRACT:
# - Minimal v4 tool metadata aligned with v3.5 read-only runtime tools
# - No tool execution or registry mutation
# =========================================================

V4_TOOL_CATALOG: dict[str, dict] = {
    "read_project_status": {
        "tool_name": "read_project_status",
        "label": "read-only project status inspection",
        "v35_operation": "read_file",
        "default_inputs": {"path": "PROJECT_STATUS.md"},
        "required_inputs": ["path"],
        "side_effect_type": "read_only",
        "risk_level": "read",
        "goal_types": {"project_planning", "task_planning"},
        "verification_hint": "Cite PROJECT_STATUS.md and docs/master/JARVIS_MASTER_ROADMAP.md evidence.",
    },
    "read_execution_order": {
        "tool_name": "read_execution_order",
        "label": "read-only master roadmap inspection",
        "v35_operation": "read_file",
        "default_inputs": {"path": "docs/master/JARVIS_MASTER_ROADMAP.md"},
        "required_inputs": ["path"],
        "side_effect_type": "read_only",
        "risk_level": "read",
        "goal_types": {"project_planning", "task_planning"},
        "verification_hint": "Compare active checkpoint against master roadmap evidence.",
    },
    "repo_inspection": {
        "tool_name": "repo_inspection",
        "label": "read-only repository inspection",
        "v35_operation": "read_file",
        "default_inputs": {"path": "."},
        "required_inputs": ["path"],
        "side_effect_type": "read_only",
        "risk_level": "read",
        "goal_types": {"coding", "repo_inspection"},
        "verification_hint": "Use repository evidence before proposing any write change.",
    },
    "evidence_retrieval": {
        "tool_name": "evidence_retrieval",
        "label": "research evidence retrieval proposal",
        "v35_operation": "read_file",
        "default_inputs": {"path": "."},
        "required_inputs": ["query"],
        "side_effect_type": "read_only",
        "risk_level": "medium",
        "goal_types": {"research"},
        "verification_hint": "Require citations and source comparison before recommendation.",
    },
    "memory_recall_preparation": {
        "tool_name": "memory_recall_preparation",
        "label": "targeted memory recall preparation",
        "v35_operation": "read_file",
        "default_inputs": {"path": "PROJECT_STATUS.md"},
        "required_inputs": ["recall_query"],
        "side_effect_type": "read_only",
        "risk_level": "read",
        "goal_types": {"memory_recall"},
        "verification_hint": "Require memory provenance and repository cross-check.",
    },
    "read_only_cleanup_proposal": {
        "tool_name": "read_only_cleanup_proposal",
        "label": "read-only cleanup proposal",
        "v35_operation": "read_file",
        "default_inputs": {"path": "."},
        "required_inputs": ["targets"],
        "side_effect_type": "proposal_only",
        "risk_level": "high",
        "goal_types": {"file_operation", "approval_action_request"},
        "verification_hint": "Identify explicit targets and approval before any deletion.",
    },
    "artifact_draft_proposal": {
        "tool_name": "artifact_draft_proposal",
        "label": "local draft or artifact proposal",
        "v35_operation": "read_file",
        "default_inputs": {"path": "."},
        "required_inputs": ["artifact_kind"],
        "side_effect_type": "draft",
        "risk_level": "medium",
        "goal_types": set(),
        "verification_hint": "Review draft content before persistence or execution.",
    },
}


def lookup_tool(tool_name: str) -> dict | None:
    if not isinstance(tool_name, str) or not tool_name.strip():
        return None
    return V4_TOOL_CATALOG.get(tool_name.strip())


def tools_for_goal_type(goal_type: str) -> list[dict]:
    return [
        metadata
        for metadata in V4_TOOL_CATALOG.values()
        if goal_type in metadata.get("goal_types", set())
    ]
