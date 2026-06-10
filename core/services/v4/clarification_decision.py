# =========================================================
# FILE: core/services/v4/clarification_decision.py
# JARVIS v4 - CLARIFICATION DECISION SERVICE (Phase 5)
# =========================================================
#
# CONTRACT:
# - Targeted clarification decisions from intake + interpretation
# - Risk-aware, non-generic questions only
# - No tools, memory, planning, or runtime integration
# =========================================================

from core.contracts.v4.reasoning import (
    ClarificationDecision,
    GoalIntakeResult,
    IntentInterpretation,
    V4_TOOL_APPROVAL_REQUIREMENTS,
)
from core.services.v4.goal_intake_analyzer import normalize_text

GENERIC_QUESTION_MARKERS = (
    "aap kya chahte hain",
    "what do you want",
    "kya chahte ho",
    "please clarify your request",
    "can you explain more",
)

BRAINSTORM_SIGNALS = (
    "brainstorm",
    "brainstorming",
    "ideas",
    "explore options",
    "socho",
    "think through options",
    "options explore",
)

READ_ONLY_INSPECTION_SIGNALS = (
    "status samjho",
    "repo status",
    "inspect repo",
    "repository status",
    "codebase status",
    "read-only",
    "read only",
)


def decide_clarification(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
) -> ClarificationDecision:
    if not isinstance(intake, GoalIntakeResult):
        raise ValueError("intake_must_be_goal_intake_result")
    if not isinstance(interpretation, IntentInterpretation):
        raise ValueError("interpretation_must_be_intent_interpretation")

    if _should_skip_clarification(intake, interpretation):
        return ClarificationDecision(
            status="not_required",
            intake_id=intake.intake_id,
        )

    missing = interpretation.missing_information
    language = detect_response_language(intake.raw_input)
    template = _select_template(intake, missing)

    if template is None:
        if intake.goal_type == "uncertain":
            template = _uncertain_template(language)
        else:
            return ClarificationDecision(
                status="not_required",
                intake_id=intake.intake_id,
            )

    question = template["question"][language]
    why_needed = template["why_needed"][language]
    blocked_decision = template.get("blocked_decision")
    suggested_options = list(template.get("suggested_options", []))
    safe_default = template.get("safe_default_if_any", {}).get(language)

    _reject_generic_question(question)

    status = "required"
    if intake.risk_hint == "critical" and "approval_scope" in missing:
        status = "blocked"

    return ClarificationDecision(
        status=status,
        intake_id=intake.intake_id,
        question=question,
        why_needed=why_needed,
        blocked_decision=blocked_decision,
        suggested_options=suggested_options,
        safe_default_if_any=safe_default,
    )


def approval_hint_for_intake(intake: GoalIntakeResult) -> str:
    if intake.goal_type in {"approval_action_request", "file_operation"} and intake.risk_hint in {
        "high",
        "critical",
    }:
        return "explicit_confirmation"
    if intake.risk_hint == "high":
        return "required"
    return "not_required"


def clarification_required(decision: ClarificationDecision) -> bool:
    return decision.status in {"required", "blocked"}


def detect_response_language(raw_input: str) -> str:
    text = raw_input.strip()
    if any(ord(char) >= 0x0900 and ord(char) <= 0x097F for char in text):
        return "hindi"
    normalized = normalize_text(text)
    hinglish_markers = (
        " batao",
        " samjho",
        " ka ",
        " ke ",
        " kya ",
        " repo ka",
        " kaam",
        " pehle ",
        " karo",
        " se ",
        " purani ",
        " karni ",
    )
    if any(marker in normalized for marker in hinglish_markers):
        return "hinglish"
    return "english"


def _should_skip_clarification(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
) -> bool:
    text = normalize_text(intake.raw_input)

    if intake.goal_type == "casual_answer":
        return True

    if intake.goal_type in {
        "greeting",
        "identity",
        "capabilities",
        "status_request",
        "design_planning",
    }:
        return True

    if _contains_any(text, BRAINSTORM_SIGNALS):
        return True

    if intake.goal_type == "memory_recall":
        return True

    if (
        intake.goal_type == "repo_inspection"
        and _contains_any(text, READ_ONLY_INSPECTION_SIGNALS)
        and intake.risk_hint == "read"
        and "target_repository" not in interpretation.missing_information
    ):
        return True

    if intake.goal_type == "project_planning" and intake.risk_hint == "read":
        if "success_criteria" in interpretation.missing_information:
            return False
        return "project" in text or "step" in text or "plan" in text

    if intake.goal_type == "design_planning" and intake.risk_hint == "read":
        return True

    if not interpretation.missing_information and intake.goal_type != "uncertain":
        return True

    return False


def _select_template(intake: GoalIntakeResult, missing: list[str]) -> dict | None:
    if "target_files" in missing or (
        intake.goal_type == "file_operation" and intake.risk_hint in {"high", "critical"}
    ):
        return _delete_files_template()
    if "target_file" in missing and intake.goal_type == "coding":
        return _coding_target_template()
    if "research_scope" in missing:
        return _research_scope_template()
    if "target_repository" in missing and intake.goal_type in {
        "coding",
        "repo_inspection",
        "file_operation",
    }:
        return _repository_target_template(intake)
    if "approval_scope" in missing:
        return _approval_template(intake)
    if "success_criteria" in missing and intake.goal_type in {
        "project_planning",
        "task_planning",
    }:
        return _success_criteria_template(intake)
    if intake.goal_type == "uncertain" or "user_goal" in missing:
        return _uncertain_template(detect_response_language(intake.raw_input))
    return None


def _delete_files_template() -> dict:
    return {
        "question": {
            "english": (
                "Which files should be deleted, and do you want a read-only cleanup "
                "proposal first?"
            ),
            "hinglish": (
                "Kaun si files delete karni hain, aur kya pehle read-only cleanup "
                "proposal chahiye?"
            ),
            "hindi": (
                "Kaun si files delete karni hain, aur kya pehle read-only cleanup "
                "proposal chahiye?"
            ),
        },
        "why_needed": {
            "english": "Deleting files can cause irreversible side effects without explicit targets.",
            "hinglish": "Bina clear target ke file delete risky ho sakta hai.",
            "hindi": "Bina clear target ke file delete risky ho sakta hai.",
        },
        "blocked_decision": "destructive_file_operation",
        "suggested_options": [
            "Provide exact file paths",
            "Start with read-only cleanup proposal",
            "Cancel destructive action",
        ],
        "safe_default_if_any": {
            "english": "Start with a read-only cleanup proposal.",
            "hinglish": "Pehle read-only cleanup proposal se start karein.",
            "hindi": "Pehle read-only cleanup proposal se start karein.",
        },
    }


def _coding_target_template() -> dict:
    return {
        "question": {
            "english": (
                "Which repository, file, or module should I inspect for the code issue, "
                "and is a read-only diagnosis enough for now?"
            ),
            "hinglish": (
                "Code issue ke liye kaun sa repo, file, ya module target hai, aur kya "
                "abhi read-only diagnosis kaafi hai?"
            ),
            "hindi": (
                "Code issue ke liye kaun sa repo, file, ya module target hai, aur kya "
                "abhi read-only diagnosis kaafi hai?"
            ),
        },
        "why_needed": {
            "english": "Coding diagnosis needs a concrete target to avoid guessing.",
            "hinglish": "Coding diagnosis ke liye clear target chahiye.",
            "hindi": "Coding diagnosis ke liye clear target chahiye.",
        },
        "blocked_decision": "coding_scope",
        "suggested_options": [
            "Provide repo and file path",
            "Allow read-only diagnosis first",
        ],
        "safe_default_if_any": {
            "english": "Start with read-only diagnosis.",
            "hinglish": "Pehle read-only diagnosis se start karein.",
            "hindi": "Pehle read-only diagnosis se start karein.",
        },
    }


def _research_scope_template() -> dict:
    return {
        "question": {
            "english": (
                "Which topic, time horizon, and decision outcome should this research "
                "cover before I proceed?"
            ),
            "hinglish": (
                "Research ka exact topic, time horizon, aur decision outcome kya hona "
                "chahiye?"
            ),
            "hindi": (
                "Research ka exact topic, time horizon, aur decision outcome kya hona "
                "chahiye?"
            ),
        },
        "why_needed": {
            "english": "The research request is broad and needs a bounded scope.",
            "hinglish": "Research request ka scope abhi bahut broad hai.",
            "hindi": "Research request ka scope abhi bahut broad hai.",
        },
        "blocked_decision": "research_scope",
        "suggested_options": [
            "Limit to one provider strategy decision",
            "Limit to a 1-week evaluation window",
            "Provide a specific product/repo context",
        ],
        "safe_default_if_any": {
            "english": "Limit research to one decision and a short time horizon.",
            "hinglish": "Research ko ek decision aur short time horizon tak limit karein.",
            "hindi": "Research ko ek decision aur short time horizon tak limit karein.",
        },
    }


def _repository_target_template(intake: GoalIntakeResult) -> dict:
    if intake.goal_type == "file_operation":
        question_en = (
            "Which repository and files are in scope, and should I prepare a read-only "
            "inspection plan first?"
        )
    else:
        question_en = (
            "Which repository should be inspected, and is a read-only status review "
            "enough for now?"
        )
    return {
        "question": {
            "english": question_en,
            "hinglish": (
                "Kaun sa repository target hai, aur kya pehle read-only inspection plan "
                "banana chahiye?"
            ),
            "hindi": (
                "Kaun sa repository target hai, aur kya pehle read-only inspection plan "
                "banana chahiye?"
            ),
        },
        "why_needed": {
            "english": "Repository/file targets are missing, so scope must be narrowed safely.",
            "hinglish": "Repo/file target missing hai, isliye scope narrow karna hoga.",
            "hindi": "Repo/file target missing hai, isliye scope narrow karna hoga.",
        },
        "blocked_decision": "repository_scope",
        "suggested_options": [
            "Provide repository path",
            "Start with read-only inspection plan",
        ],
        "safe_default_if_any": {
            "english": "Start with a read-only inspection plan.",
            "hinglish": "Pehle read-only inspection plan se start karein.",
            "hindi": "Pehle read-only inspection plan se start karein.",
        },
    }


def _approval_template(intake: GoalIntakeResult) -> dict:
    return {
        "question": {
            "english": (
                "This action may modify or delete data. Do you want a read-only proposal "
                "first, or explicit approval to proceed?"
            ),
            "hinglish": (
                "Is task me repo files modify ho sakti hain. Kya main pehle read-only "
                "inspection plan banaun, ya aap direct target file bata rahe hain?"
            ),
            "hindi": (
                "Is task me repo files modify ho sakti hain. Kya main pehle read-only "
                "inspection plan banaun, ya aap direct target file bata rahe hain?"
            ),
        },
        "why_needed": {
            "english": "Side-effectful work requires explicit approval or a safe read-only default.",
            "hinglish": "Side-effect wale kaam ke liye approval ya safe read-only default chahiye.",
            "hindi": "Side-effect wale kaam ke liye approval ya safe read-only default chahiye.",
        },
        "blocked_decision": "approval_required",
        "suggested_options": [
            "Read-only inspection plan first",
            "Provide explicit approval and targets",
        ],
        "safe_default_if_any": {
            "english": "Prepare a read-only inspection plan first.",
            "hinglish": "Pehle read-only inspection plan banaun.",
            "hindi": "Pehle read-only inspection plan banaun.",
        },
    }


def _success_criteria_template(intake: GoalIntakeResult) -> dict:
    subject = "project" if intake.goal_type == "project_planning" else "task list"
    return {
        "question": {
            "english": f"What success criteria or deadline should define done for this {subject}?",
            "hinglish": f"Is {subject} ke liye success criteria ya deadline kya honi chahiye?",
            "hindi": f"Is {subject} ke liye success criteria ya deadline kya honi chahiye?",
        },
        "why_needed": {
            "english": "Planning intake needs a clear definition of done.",
            "hinglish": "Planning ke liye clear done criteria chahiye.",
            "hindi": "Planning ke liye clear done criteria chahiye.",
        },
        "blocked_decision": "planning_scope",
        "suggested_options": [
            "Provide deadline",
            "Provide success criteria",
            "Use a short 1-day planning horizon",
        ],
        "safe_default_if_any": {
            "english": "Use a short planning horizon with explicit success criteria.",
            "hinglish": "Short planning horizon aur clear success criteria use karein.",
            "hindi": "Short planning horizon aur clear success criteria use karein.",
        },
    }


def _uncertain_template(language: str) -> dict:
    return {
        "question": {
            "english": (
                "Do you want planning, research, repo inspection, or a safe read-only next "
                "step for this request?"
            ),
            "hinglish": (
                "Kya aap planning, research, repo inspection, ya safe read-only next step "
                "chahte hain?"
            ),
            "hindi": (
                "Kya aap planning, research, repo inspection, ya safe read-only next step "
                "chahte hain?"
            ),
        },
        "why_needed": {
            "english": "The request type is unclear and must be narrowed before proceeding.",
            "hinglish": "Request type unclear hai, isliye pehle narrow karna hoga.",
            "hindi": "Request type unclear hai, isliye pehle narrow karna hoga.",
        },
        "blocked_decision": "intent_unclear",
        "suggested_options": [
            "Project planning",
            "Research",
            "Repo inspection",
            "Simple explanation",
        ],
        "safe_default_if_any": {
            "english": "Start with a safe read-only repo inspection.",
            "hinglish": "Safe read-only repo inspection se start karein.",
            "hindi": "Safe read-only repo inspection se start karein.",
        },
    }


def _reject_generic_question(question: str) -> None:
    normalized = normalize_text(question)
    for marker in GENERIC_QUESTION_MARKERS:
        if marker in normalized:
            raise ValueError("generic_clarification_question_not_allowed")


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in text for phrase in phrases)
