# =========================================================
# FILE: core/services/v4/goal_intake_analyzer.py
# JARVIS v4 - DETERMINISTIC GOAL INTAKE ANALYZER (Phase 4)
# =========================================================
#
# CONTRACT:
# - Structured intake hints from natural language input
# - Keyword/phrase signals only (no regex-heavy parsing)
# - No provider calls, tools, memory, or runtime integration
# =========================================================

from core.contracts.v4.reasoning import GoalIntakeResult, V4_GOAL_TYPES


GOAL_SIGNALS: dict[str, tuple[str, ...]] = {
    "file_operation": (
        "delete ",
        "remove ",
        "purge ",
        "wipe ",
        "erase ",
        "old files",
        "file delete",
        "files from",
        "hatao",
        "delete kar",
        "हटाओ",
        "फाइल",
        "फाइलें",
    ),
    "memory_recall": (
        "pehle ",
        "remember when",
        "why did we",
        "kyun kiya",
        "recall ",
        "history of",
        "what did we",
        "freeze kyun",
        "past ",
    ),
    "coding": (
        "code me",
        "code issue",
        "code fix",
        "bug ",
        "fix proposal",
        "fix the",
        "fix karte",
        "debug ",
        "issue dhundo",
        "error in code",
        "patch ",
        "refactor ",
        "mere rules",
        "follow karna",
    ),
    "repo_inspection": (
        "repo ka status",
        "repository status",
        "inspect repo",
        "repo inspect",
        "repo ka ",
        "repository ",
        "codebase status",
        "repo status",
        "status samjho",
        "रिपोजिटरी",
    ),
    "research": (
        "research ",
        "research kar",
        "compare ",
        "strategy kya",
        "best model",
        "provider strategy",
        "evaluate options",
        "analysis of",
        "study ",
    ),
    "task_planning": (
        "checklist",
        "todo list",
        "to-do list",
        "kal ke kaam",
        "tasks for tomorrow",
        "daily tasks",
        "kaam ki list",
        "task list",
    ),
    "project_planning": (
        "next best step",
        "project ka",
        "project plan",
        "roadmap",
        "milestones",
        "safe plan",
        "plan do",
        "project status",
        "next step",
    ),
    "approval_action_request": (
        "approve ",
        "execute now",
        "run this action",
        "go ahead and",
        "perform ",
        "action request",
    ),
    "casual_answer": (
        "what is ",
        "what are ",
        "who is ",
        "how does ",
        "explain ",
        "tell me about",
        "mausam",
        "weather",
        "define ",
        "kya hoti",
        "kya hai",
        "kya hain",
    ),
}

GOAL_PRIORITY: tuple[str, ...] = (
    "file_operation",
    "memory_recall",
    "coding",
    "repo_inspection",
    "research",
    "task_planning",
    "project_planning",
    "approval_action_request",
    "casual_answer",
    "uncertain",
)

RISK_SIGNALS: dict[str, tuple[str, ...]] = {
    "critical": ("delete ", "remove ", "wipe ", "purge ", "erase ", "hatao", "हटाओ"),
    "high": ("execute ", "approve ", "write ", "modify ", "fix ", "patch "),
    "medium": ("fix proposal", "code ", "repo ", "inspect ", "research "),
}

MEMORY_SIGNALS: tuple[str, ...] = (
    "pehle",
    "remember",
    "recall",
    "history",
    "kyun kiya",
    "what did we",
    "past ",
    "freeze",
    "v3.5",
    "project ka",
    "kal ke",
)

TOOL_SIGNALS: tuple[str, ...] = (
    "repo",
    "repository",
    "file",
    "files",
    "code",
    "delete",
    "inspect",
    "research",
    "checklist",
    "project",
    "fix",
    "status",
    "dhundo",
)

DOMAIN_BY_GOAL_TYPE: dict[str, str] = {
    "casual_answer": "general",
    "project_planning": "project_management",
    "research": "research",
    "coding": "software",
    "repo_inspection": "software",
    "file_operation": "software",
    "memory_recall": "project_history",
    "task_planning": "productivity",
    "approval_action_request": "operations",
    "uncertain": "unknown",
}

EXPECTED_OUTPUT_BY_GOAL_TYPE: dict[str, str] = {
    "casual_answer": "direct_answer",
    "project_planning": "structured_plan",
    "research": "research_summary",
    "coding": "fix_proposal",
    "repo_inspection": "repo_assessment",
    "file_operation": "operation_plan",
    "memory_recall": "memory_backed_answer",
    "task_planning": "task_checklist",
    "approval_action_request": "approval_summary",
    "uncertain": "clarification_request",
}

INTERPRETED_GOAL_BY_TYPE: dict[str, str] = {
    "casual_answer": "Answer a general informational question.",
    "project_planning": "Identify the next best step or plan for the user's project.",
    "research": "Research the topic and summarize findings or strategy options.",
    "coding": "Find code issues and propose a safe fix approach.",
    "repo_inspection": "Understand repository status and propose a safe next plan.",
    "file_operation": "Handle a file operation request with explicit risk awareness.",
    "memory_recall": "Answer using prior project or session context.",
    "task_planning": "Create a checklist or task plan for upcoming work.",
    "approval_action_request": "Review an action that may require explicit approval.",
    "uncertain": "Clarify the user's goal before proceeding.",
}


def normalize_text(raw_input: str) -> str:
    return " ".join(raw_input.lower().strip().split())


IMPERATIVE_COMMAND_MARKERS = (
    "karo",
    "kar",
    "kro",
    "do",
)

INTERROGATIVE_TOKENS = (
    "kya",
    "what",
    "how",
    "why",
    "who",
    "which",
    "kab",
    "where",
    "when",
)


def is_ambiguous_short_imperative(raw_input: str) -> bool:
    """Short command-like input with no clear target should clarify, not execute."""
    text = normalize_text(raw_input)
    tokens = text.split()
    if not tokens or len(tokens) > 3:
        return False
    if any(token in INTERROGATIVE_TOKENS for token in tokens):
        return False
    if _contains_any(text, TOOL_SIGNALS) or _contains_any(text, MEMORY_SIGNALS):
        return False
    return tokens[-1] in IMPERATIVE_COMMAND_MARKERS


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in text for phrase in phrases)


def _score_goal_types(text: str) -> dict[str, int]:
    scores = {goal_type: 0 for goal_type in V4_GOAL_TYPES}
    for goal_type, phrases in GOAL_SIGNALS.items():
        scores[goal_type] = sum(1 for phrase in phrases if phrase in text)
    if max(scores.values()) == 0:
        scores["uncertain"] = 1
    return scores


def classify_goal_type(text: str) -> str:
    scores = _score_goal_types(text)
    best_score = max(scores.values())
    candidates = [goal_type for goal_type, score in scores.items() if score == best_score]
    for goal_type in GOAL_PRIORITY:
        if goal_type in candidates:
            return goal_type
    return "uncertain"


def classify_risk_hint(text: str, goal_type: str) -> str:
    for level in ("critical", "high", "medium"):
        if _contains_any(text, RISK_SIGNALS[level]):
            return level
    if goal_type in {"file_operation", "approval_action_request"}:
        return "high"
    if goal_type in {"coding", "repo_inspection", "research"}:
        return "medium"
    return "read"


def needs_memory(text: str, goal_type: str) -> bool:
    if goal_type == "memory_recall":
        return True
    return _contains_any(text, MEMORY_SIGNALS)


def needs_tools(text: str, goal_type: str) -> bool:
    if goal_type in {
        "repo_inspection",
        "file_operation",
        "coding",
        "research",
        "project_planning",
        "task_planning",
        "approval_action_request",
    }:
        return True
    return _contains_any(text, TOOL_SIGNALS)


def missing_information_hints(text: str, goal_type: str) -> list[str]:
    hints: list[str] = []
    if goal_type in {"repo_inspection", "file_operation", "coding"} and "repo" not in text:
        hints.append("target_repository")
    if goal_type == "file_operation" and "file" not in text and "files" not in text:
        hints.append("target_files")
    if goal_type == "project_planning" and "project" not in text:
        hints.append("project_scope")
    if goal_type == "task_planning" and not _contains_any(
        text,
        ("kal", "tomorrow", "today", "date"),
    ):
        hints.append("time_horizon")
    if goal_type == "uncertain":
        hints.append("user_goal")
    return hints


def requires_clarification(text: str, goal_type: str, missing_information: list[str]) -> bool:
    if goal_type in {
        "greeting",
        "identity",
        "capabilities",
        "status_request",
        "design_planning",
        "casual_answer",
    }:
        return False
    if goal_type == "uncertain":
        return True
    if missing_information:
        return True
    if goal_type == "file_operation" and classify_risk_hint(text, goal_type) in {
        "high",
        "critical",
    }:
        return True
    return False


def analyze_goal_intake(raw_input: str) -> GoalIntakeResult:
    if not isinstance(raw_input, str) or not raw_input.strip():
        raise ValueError("raw_input_must_be_non_empty")

    text = normalize_text(raw_input)
    goal_type = classify_goal_type(text)
    missing_information = missing_information_hints(text, goal_type)
    return GoalIntakeResult(
        raw_input=raw_input.strip(),
        interpreted_goal=INTERPRETED_GOAL_BY_TYPE[goal_type],
        goal_type=goal_type,
        domain=DOMAIN_BY_GOAL_TYPE[goal_type],
        expected_output=EXPECTED_OUTPUT_BY_GOAL_TYPE[goal_type],
        missing_information=missing_information,
        risk_hint=classify_risk_hint(text, goal_type),
        memory_need=needs_memory(text, goal_type),
        tool_need=needs_tools(text, goal_type),
        clarification_required=requires_clarification(
            text,
            goal_type,
            missing_information,
        ),
    )
