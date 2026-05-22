# =========================================================
# FILE: ai/semantic_schema.py
# JARVIS v3.5 — SEMANTIC PACKET SCHEMA
# =========================================================
#
# CONTRACT:
# - Ye file semantic/cognition packet ka stable contract define karti hai.
# - Meaning decide nahi karegi.
# - Routing nahi karegi.
# - Memory/action execute nahi karegi.
# - Final user-facing response nahi banayegi.
# - ai_understanding.py is schema ko use karke packet banayega.
# =========================================================

from copy import deepcopy
from typing import Any, Dict

SCHEMA_VERSION = "0.22"


SEMANTIC_INTENTS = {
    "greeting",
    "presence_check",
    "social_status",
    "assistant_identity",
    "runtime_health",
    "system_test",
    "farewell",
    "unsafe_request",
    "memory_save",
    "memory_query",
    "memory_update",
    "memory_delete",
    "action_request",
    "system_control",
    "website_build_request",
    "app_build_request",
    "code_debug_request",
    "learning_request",
    "clarification_response",
    "unknown",
}


QUERY_TYPES = {
    "small_talk_greeting",
    "presence_check",
    "farewell",
    "unsafe_request",
    "small_talk_status_question",
    "identity_question",
    "reference_resolution",
    "task_continuation",
    "runtime_status_question",
    "diagnostic_test_request",
    "personal_fact_save",
    "personal_preference_save",
    "personal_goal_save",
    "personal_fact_query",
    "personal_preference_query",
    "personal_goal_query",
    "memory_general_query",
    "device_action_request",
    "app_open_request",
    "app_close_request",
    "volume_control_request",
    "website_build_request",
    "app_build_request",
    "code_error_fix_request",
    "concept_learning_request",
    "general_question",
    "ambiguous_request",
    "unsupported_request",
    # legacy query_type compatibility
    "greeting",
    "social_status_question",
    "assistant_identity_question",
    "runtime_question",
    "system_test_request",
    "action_request",
    "preference_question",
    "goal_question",
    "memory_question",
    "memory_statement",
}


DEFAULT_PACKET = {
    "type": "cognition_packet",
    "version": SCHEMA_VERSION,
    "raw_text": "",
    "processed_text": "",
    "normalized_text": "",
    "fast_intent": "unknown",
    "intent": "unknown",
    "semantic_intent": "unknown",
    "query_type": "unsupported_request",
    "semantic_domain": "unknown",
    "confidence": 0.0,
    "certainty": "low",
    "needs_memory": False,
    "should_save_memory": False,
    "needs_action": False,
    "needs_self_awareness": False,
    "needs_direct_response": False,
    "needs_planning": False,
    "needs_tools": False,
    "needs_clarification": False,
    "target": None,
    "value": None,
    "entities": {},
    "missing_info": [],
    "risk_level": "none",
    "source": "ai_understanding",
    "evidence": [],
    "next_recommended_action": None,
    "state": {},
    "context": {},
    # old pipeline compatibility
    "target_memory_type": None,
    "memory_query": "",
    "allow_general_memory_search": False,
}


def certainty_from_confidence(confidence: float) -> str:
    try:
        score = float(confidence)
    except Exception:
        return "low"

    if score >= 0.80:
        return "high"
    if score >= 0.50:
        return "medium"
    return "low"


def clamp_confidence(value: Any) -> float:
    try:
        score = float(value)
    except Exception:
        score = 0.0

    return max(0.0, min(score, 1.0))


def build_packet(**overrides: Any) -> Dict[str, Any]:
    packet = deepcopy(DEFAULT_PACKET)
    packet.update(overrides)

    if packet.get("processed_text") and not packet.get("normalized_text"):
        packet["normalized_text"] = packet["processed_text"]

    if packet.get("normalized_text") and not packet.get("processed_text"):
        packet["processed_text"] = packet["normalized_text"]

    if packet.get("fast_intent") and packet.get("intent") in {None, "", "unknown"}:
        packet["intent"] = packet["fast_intent"]

    if packet.get("intent") and packet.get("fast_intent") in {None, "", "unknown"}:
        packet["fast_intent"] = packet["intent"]

    packet["confidence"] = clamp_confidence(packet.get("confidence", 0.0))
    packet["certainty"] = certainty_from_confidence(packet["confidence"])

    if packet.get("semantic_intent") not in SEMANTIC_INTENTS:
        packet["semantic_intent"] = "unknown"

    if packet.get("query_type") not in QUERY_TYPES:
        packet["query_type"] = "unsupported_request"

    if not packet.get("memory_query"):
        packet["memory_query"] = (
            packet.get("processed_text")
            or packet.get("normalized_text")
            or packet.get("raw_text", "")
        )

    return packet
