# =========================================================
# FILE: core/services/voice_cli.py
# JARVIS v3.5 - VOICE CLI HELPER (Phase 16)
# =========================================================
#
# CONTRACT:
# - Optional CLI helper for voice goal submission via authoritative runtime path.
# - No microphone access; transcript text only.
# =========================================================

from core.contracts.voice import VoiceRuntimeRequest
from core.services.voice_runtime_bridge import VoiceRuntimeBridge
from core.services.voice_runtime_service import VoiceRuntimeService


def run_voice_goal_cli(
    *,
    transcript_text: str,
    base_dir: str,
    store_path: str,
    memory_path: str,
    session_id: str = "voice-cli-session",
    turn_id: str = "voice-cli-turn",
) -> dict:
    if not isinstance(transcript_text, str) or not transcript_text.strip():
        raise ValueError("transcript_required")

    service = VoiceRuntimeService()
    session = service.start_session()
    bridge = VoiceRuntimeBridge(service)

    request = VoiceRuntimeRequest(
        request_id=f"voice-cli-{session.session_id}",
        session_id=session.session_id,
        turn_id=turn_id,
        transcript_text=transcript_text.strip(),
        metadata={
            "base_dir": base_dir,
            "store_path": store_path,
            "memory_path": memory_path,
            "interface": "voice_cli",
        },
    )
    response = bridge.submit(request)

    return {
        "interface": "voice_cli",
        "session_id": session.session_id,
        "authoritative_entry": response.metadata.get("authoritative_entry"),
        "status": response.status,
        "run_id": response.run_id,
        "summary_text": response.summary_text,
        "approvals": response.metadata.get("approvals"),
        "lifecycle_stages": response.metadata.get("lifecycle_stages"),
        "response": response.to_dict(),
    }
