# =========================================================
# FILE: core/services/v4/memory_types.py
# JARVIS v4 - MEMORY REASONING TYPE CONSTANTS (Phase 6)
# =========================================================

V4_MEMORY_REASONING_TYPES = {
    "user_profile_preferences",
    "project_context",
    "active_goals",
    "past_decisions",
    "episodic_runs",
    "user_corrections",
    "known_failures",
    "skills_procedures",
    "research_artifacts",
    "coding_conventions",
}

V4_MEMORY_RELEVANCE_LEVELS = {
    "none",
    "low",
    "medium",
    "high",
}

V4_MEMORY_PREFERRED_SOURCES = {
    "none",
    "memory",
    "repository_evidence",
}

GOAL_TYPE_MEMORY_TYPES = {
    "casual_answer": set(),
    "project_planning": {
        "project_context",
        "active_goals",
        "past_decisions",
    },
    "research": {
        "project_context",
        "user_profile_preferences",
        "research_artifacts",
    },
    "coding": {
        "project_context",
        "coding_conventions",
        "user_profile_preferences",
        "known_failures",
    },
    "repo_inspection": {
        "project_context",
        "past_decisions",
        "episodic_runs",
    },
    "file_operation": {
        "project_context",
        "past_decisions",
        "user_corrections",
    },
    "memory_recall": {
        "past_decisions",
        "project_context",
        "episodic_runs",
    },
    "task_planning": {
        "active_goals",
        "project_context",
        "past_decisions",
    },
    "approval_action_request": {
        "project_context",
        "past_decisions",
        "user_corrections",
    },
    "uncertain": set(),
}

PREFERENCE_SIGNALS = (
    "mere rules",
    "my rules",
    "follow karna",
    "preferences",
    "convention",
    "style guide",
    "coding rules",
)

PAST_DECISION_SIGNALS = (
    "pehle ",
    "kyun kiya",
    "why did we",
    "freeze",
    "past decision",
    "remember when",
)

PROJECT_SIGNALS = (
    "project",
    "next step",
    "roadmap",
    "checkpoint",
    "v4",
    "jarvis",
)
