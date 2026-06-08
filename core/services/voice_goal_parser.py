# =========================================================
# FILE: core/services/voice_goal_parser.py
# JARVIS v3.5 - VOICE GOAL PARSER (Phase 16)
# =========================================================
#
# CONTRACT:
# - Deterministic transcript -> goal_input parsing for voice runtime.
# - No LLM, network calls, or runtime store access.
# =========================================================


def parse_voice_goal(transcript_text: str) -> dict:
    if not isinstance(transcript_text, str) or not transcript_text.strip():
        raise ValueError("transcript_required")

    text = transcript_text.strip()

    if text.startswith("goal:"):
        parts = {}
        for token in text.split():
            if ":" not in token:
                continue
            key, value = token.split(":", 1)
            parts[key.strip()] = value.strip()
        goal = parts.get("goal")
        if not goal:
            raise ValueError("goal_required")
        return {"goal": goal, "path": parts.get("path", "")}

    pieces = text.split(None, 1)
    goal = pieces[0].strip()
    if not goal:
        raise ValueError("goal_required")
    path = pieces[1].strip() if len(pieces) == 2 else ""
    return {"goal": goal, "path": path}
