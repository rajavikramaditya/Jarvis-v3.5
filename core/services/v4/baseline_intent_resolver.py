# =========================================================
# FILE: core/services/v4/baseline_intent_resolver.py
# JARVIS v4 - STRUCTURAL BASELINE INTENT RESOLVER (Phase 9A.2)
# =========================================================
#
# CONTRACT:
# - Classify low-risk conversational intents using utterance structure
# - Closed linguistic marker sets only (not owner UAT phrase tables)
# - No regex engine; no provider claims
# - Degraded routing support only when provider intake unavailable
# - Classification is not owner-ready intelligence and must not emit assistant knowledge
# =========================================================

from core.contracts.v4.memory_organization import (
    InterpretationAuthority,
    MemorySourceType,
    classify_blank_brain_source,
)
from core.services.v4.goal_intake_analyzer import normalize_text

BASELINE_INTENT_TYPES = frozenset(
    {
        "identity",
        "capabilities",
        "status_request",
        "design_planning",
    }
)

REFLEX_ONLY_SIGNAL_GREETING = "social_reflex"
REFLEX_ONLY_SIGNAL_KNOWLEDGE = "knowledge_question_reflex"
REFLEX_ONLY_SIGNAL_UNKNOWN = "unknown_social_reflex"
REFLEX_ONLY_SIGNAL_MEMORY_TEACHING = "memory_teaching_reflex"

GREETING_LEMMAS = frozenset(
    {
        "hi",
        "hello",
        "hey",
        "hola",
        "namaste",
        "howdy",
        "greetings",
        "sup",
    }
)

GREETING_PREFIXES = (
    "good morning",
    "good evening",
    "good afternoon",
)

ASSISTANT_REFERENCES = frozenset(
    {
        "you",
        "your",
        "yourself",
        "jarvis",
        "assistant",
        "u",
        "tum",
        "tumhara",
        "tumhari",
        "aap",
        "aapka",
        "aapki",
    }
)

VOLITION_MARKERS = frozenset(
    {
        "want",
        "need",
        "help",
        "like",
        "looking",
        "trying",
        "would",
        "wish",
        "planning",
    }
)

CREATION_MARKERS = frozenset(
    {
        "design",
        "build",
        "create",
        "develop",
        "plan",
        "make",
        "prototype",
        "website",
        "site",
        "app",
        "portfolio",
    }
)

STATUS_MARKERS = frozenset({"status", "health", "state", "condition"})

MODAL_MARKERS = frozenset({"can", "could", "do", "help", "able", "capable", "capability", "capabilities"})

INTERROGATIVE_MARKERS = frozenset({"what", "how", "which", "who"})


def resolve_baseline_intent(raw_input: str) -> str | None:
    if not isinstance(raw_input, str) or not raw_input.strip():
        return None

    normalized = normalize_text(raw_input)
    tokens = normalized.split()
    if not tokens:
        return None

    if _matches_status_frame(tokens):
        return "status_request"
    if _matches_identity_frame(normalized, tokens):
        return "identity"
    if _matches_capabilities_frame(normalized, tokens):
        return "capabilities"
    if _matches_design_planning_frame(tokens):
        return "design_planning"
    return None


def detect_reflex_only_signal(raw_input: str) -> str | None:
    """Return structural reflex signal metadata only; not an authoritative goal type."""
    if not isinstance(raw_input, str) or not raw_input.strip():
        return None

    normalized = normalize_text(raw_input)
    tokens = normalized.split()
    if not tokens:
        return None

    if _matches_greeting_frame(normalized, tokens):
        return REFLEX_ONLY_SIGNAL_GREETING
    if _matches_memory_teaching_reflex_frame(normalized, tokens):
        return REFLEX_ONLY_SIGNAL_MEMORY_TEACHING
    return None


def baseline_reflex_authority() -> InterpretationAuthority:
    return classify_blank_brain_source(MemorySourceType.baseline_reflex)


def baseline_reflex_source_type() -> MemorySourceType:
    return MemorySourceType.baseline_reflex


def _matches_greeting_frame(normalized: str, tokens: list[str]) -> bool:
    if len(tokens) > 6:
        return False
    for prefix in GREETING_PREFIXES:
        if normalized.startswith(prefix):
            return True
    if tokens[0] in GREETING_LEMMAS:
        return True
    if len(tokens) >= 2 and tokens[0] in GREETING_LEMMAS and tokens[1] in ASSISTANT_REFERENCES:
        return True
    return False


def _matches_identity_frame(normalized: str, tokens: list[str]) -> bool:
    if any(token in {"capabilities", "capability"} for token in tokens):
        return False
    if tokens and tokens[0] == "who":
        if any(token in ASSISTANT_REFERENCES for token in tokens[1:4]):
            return True
    if tokens[:2] == ["tell", "me"] and "about" in tokens:
        if any(token in ASSISTANT_REFERENCES for token in tokens):
            return True
    if "about yourself" in normalized or "about you" in normalized:
        return True
    if tokens[:2] == ["what", "are"] and any(token in ASSISTANT_REFERENCES for token in tokens[2:4]):
        return True
    if tokens[:2] == ["what", "is"] and any(token in ASSISTANT_REFERENCES for token in tokens[2:4]):
        return True
    if ("nam" in tokens or "name" in tokens) and any(
        token in {"kya", "what", "ka", "ke", "hai", "hain", "ho"} for token in tokens
    ):
        if any(token in ASSISTANT_REFERENCES for token in tokens):
            return True
    if "kaun" in tokens and any(token in {"ho", "hai", "hain"} for token in tokens):
        return True
    return False


def _matches_memory_teaching_reflex_frame(normalized: str, tokens: list[str]) -> bool:
    if normalized.startswith("remember ") or (tokens and tokens[0] == "remember"):
        return True
    if "mera" in tokens and "nam" in tokens:
        return True
    return False


def _matches_capabilities_frame(normalized: str, tokens: list[str]) -> bool:
    if any(token in {"capabilities", "capability"} for token in tokens):
        return True
    if "kya" in tokens and "kar" in tokens and "sakte" in tokens:
        return True
    if not any(token in ASSISTANT_REFERENCES for token in tokens):
        return False
    if any(token in INTERROGATIVE_MARKERS for token in tokens[:4]):
        if any(token in MODAL_MARKERS for token in tokens):
            return True
    if tokens[:3] == ["how", "can", "you"]:
        return True
    return False


def _matches_status_frame(tokens: list[str]) -> bool:
    if not any(token in STATUS_MARKERS for token in tokens):
        return False
    return any(
        token in ASSISTANT_REFERENCES or token in {"system", "jarvis"}
        for token in tokens
    )


def _matches_design_planning_frame(tokens: list[str]) -> bool:
    has_volition = any(token in VOLITION_MARKERS for token in tokens)
    has_creation = any(token in CREATION_MARKERS for token in tokens)
    if has_volition and has_creation:
        return True
    if tokens and tokens[0] in {"design", "build", "create", "develop", "plan"}:
        return True
    if "design" in tokens or "build" in tokens or "create" in tokens:
        return len(tokens) >= 3
    return False
