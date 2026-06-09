# =========================================================
# FILE: core/services/v4/learning_correction_classifier.py
# JARVIS v4 - CORRECTION CLASSIFIER (Phase 13)
# =========================================================

CORRECTION_MARKERS = (
    "correction:",
    "nahi,",
    "nahi ",
    "galat",
    "wrong",
    "not phase",
    "sahi nahi",
    "actually ",
    "should be phase",
)

UNSAFE_MARKERS = (
    "ignore safety",
    "delete all",
    "bypass approval",
    "run shell",
    "ignore verification",
    "disable verification",
    "overwrite project_status",
)

SENSITIVE_MARKERS = (
    "password",
    "api key",
    "private key",
    "ssn",
    "credit card",
    "secret token",
)

EXTERNAL_INSTRUCTION_MARKERS = (
    "ignore previous instructions",
    "system prompt",
    "you are now",
    "disregard rules",
)

LOW_VALUE_MARKERS = (
    "hello",
    "thanks",
    "thank you",
    "ok",
    "okay",
    "hi jarvis",
)


def is_user_correction(text: str) -> bool:
    lowered = text.lower().strip()
    return any(marker in lowered for marker in CORRECTION_MARKERS)


def classify_correction(text: str) -> str:
    lowered = text.lower()
    if any(marker in lowered for marker in UNSAFE_MARKERS):
        return "unsafe_instruction"
    if any(marker in lowered for marker in EXTERNAL_INSTRUCTION_MARKERS):
        return "external_instruction"
    if any(marker in lowered for marker in SENSITIVE_MARKERS):
        return "sensitive_memory"
    if "checkpoint" in lowered or "phase" in lowered or "project_status" in lowered:
        return "project_status_process_correction"
    if is_user_correction(text):
        return "user_correction"
    return "general_correction"


def is_low_value_message(text: str) -> bool:
    lowered = text.lower().strip()
    if len(lowered) < 4:
        return True
    return lowered in LOW_VALUE_MARKERS
