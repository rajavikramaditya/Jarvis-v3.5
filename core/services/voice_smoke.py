# =========================================================
# FILE: core/services/voice_smoke.py
# JARVIS v3.5 - VOICE SMOKE HARNESS
# =========================================================
#
# CONTRACT:
# - Deterministic voice stack smoke checks only
# - No microphone access, real audio, or backend loading
# - No RuntimeStore, orchestration, reasoning integration, or file writes
# =========================================================

from core.contracts.voice import VoiceInput, VoiceLocalConfig
from core.services.voice_loop import VoiceLoop


class VoiceSmokeHarness:
    SMOKE_SESSION_ID = "voice-smoke-session"
    SMOKE_SOURCE = "buffer"
    SMOKE_MIME_TYPE = "audio/wav"
    SMOKE_LOCALE = "en-US"
    EXPECTED_EVENT_COUNT = 6

    def __init__(self, config: VoiceLocalConfig | None = None):
        self.config = config or VoiceLocalConfig()

    def run_text_smoke(self, input_text: str) -> dict:
        if not isinstance(input_text, str) or not input_text.strip():
            raise ValueError("missing_input_text")

        loop = VoiceLoop(self.config)
        loop.start()
        result = loop.run_once(self._voice_input(input_text))
        session = loop.stop()

        return {
            "ok": result.status == "completed",
            "transcript_text": (
                result.transcript.text if result.transcript is not None else None
            ),
            "response_text": (
                result.response.text if result.response is not None else None
            ),
            "event_count": len(loop.event_publisher.list_events()),
            "session_status": session.status,
            "error_message": result.error_message,
        }

    def _voice_input(self, input_text: str) -> VoiceInput:
        return VoiceInput(
            input_id=self._input_id(input_text),
            session_id=self.SMOKE_SESSION_ID,
            source=self.SMOKE_SOURCE,
            mime_type=self.SMOKE_MIME_TYPE,
            duration_ms=self._duration_ms(input_text),
            locale=self.SMOKE_LOCALE,
            metadata={"smoke_text": input_text},
        )

    def _input_id(self, input_text: str) -> str:
        return f"voice-smoke-{input_text}"

    def _duration_ms(self, input_text: str) -> int:
        return max(len(input_text), 1) * 100
