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

from core.contracts.voice import VoiceInput, VoiceLocalConfig, VoiceRuntimeRequest
from core.services.voice_loop import VoiceLoop
from core.services.voice_runtime_bridge import VoiceRuntimeBridge


class VoiceSmokeHarness:
    SMOKE_SESSION_ID = "voice-smoke-session"
    SMOKE_SOURCE = "buffer"
    SMOKE_MIME_TYPE = "audio/wav"
    SMOKE_LOCALE = "en-US"
    EXPECTED_EVENT_COUNT = 6
    DEFAULT_BRIDGE_RUN_ID = "voice-smoke-run"

    def __init__(
        self,
        config: VoiceLocalConfig | None = None,
        *,
        runtime_bridge: VoiceRuntimeBridge | None = None,
    ):
        self.config = config or VoiceLocalConfig()
        self.runtime_bridge = runtime_bridge

    def run_text_smoke(self, input_text: str) -> dict:
        if not isinstance(input_text, str) or not input_text.strip():
            raise ValueError("missing_input_text")

        turn_result, session, event_count = self._run_voice_turn(input_text)

        return self._build_text_smoke_result(
            turn_result,
            session,
            event_count,
        )

    def run_bridge_smoke(
        self,
        input_text: str,
        *,
        run_id: str = DEFAULT_BRIDGE_RUN_ID,
    ) -> dict:
        if not isinstance(input_text, str) or not input_text.strip():
            raise ValueError("missing_input_text")

        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("missing_run_id")

        turn_result, session, event_count = self._run_voice_turn(input_text)
        voice_result = self._build_text_smoke_result(
            turn_result,
            session,
            event_count,
        )
        bridge_result = self._probe_runtime_bridge(
            turn_result,
            input_text,
            run_id.strip(),
        )

        return {
            **voice_result,
            **bridge_result,
        }

    def _run_voice_turn(self, input_text: str):
        loop = VoiceLoop(self.config)
        loop.start()
        result = loop.run_once(self._voice_input(input_text))
        session = loop.stop()
        event_count = len(loop.event_publisher.list_events())

        return result, session, event_count

    def _build_text_smoke_result(self, turn_result, session, event_count) -> dict:
        return {
            "ok": turn_result.status == "completed",
            "transcript_text": (
                turn_result.transcript.text if turn_result.transcript is not None else None
            ),
            "response_text": (
                turn_result.response.text if turn_result.response is not None else None
            ),
            "event_count": event_count,
            "session_status": session.status,
            "error_message": turn_result.error_message,
        }

    def _probe_runtime_bridge(self, turn_result, input_text: str, run_id: str) -> dict:
        bridge = self.runtime_bridge or VoiceRuntimeBridge()
        transcript_text = (
            turn_result.transcript.text
            if turn_result.transcript is not None
            else input_text.strip()
        )

        submit_response = bridge.submit(
            VoiceRuntimeRequest(
                request_id=self._bridge_request_id(turn_result.turn_id),
                session_id=turn_result.session_id,
                turn_id=turn_result.turn_id,
                transcript_text=transcript_text,
                run_id=run_id,
            ),
        )
        inspect_response = bridge.inspect(run_id)

        return {
            "bridge_checked": True,
            "bridge_ok": False,
            "bridge_status": submit_response.status,
            "bridge_availability": submit_response.availability,
            "bridge_blocked_reason": submit_response.blocked_reason,
            "bridge_inspect_status": inspect_response.status,
            "bridge_inspect_availability": inspect_response.availability,
            "bridge_inspect_blocked_reason": inspect_response.blocked_reason,
        }

    def _bridge_request_id(self, turn_id: str) -> str:
        return f"voice-smoke-bridge-request-{turn_id}"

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
