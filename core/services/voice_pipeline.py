# =========================================================
# FILE: core/services/voice_pipeline.py
# JARVIS v3.5 - VOICE NULL PIPELINE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic composition of voice session lifecycle with null STT/TTS adapters
# - No microphone access, audio processing, RuntimeStore, orchestration, or reasoning
# - No Whisper, Piper, filesystem writes, or runtime integration
# =========================================================

from core.contracts.voice import (
    STTRequest,
    TTSRequest,
    VoiceInput,
    VoiceResponseReady,
    VoiceSession,
    VoiceSessionClosed,
    VoiceSessionStarted,
    VoiceTranscriptReady,
    VoiceTurnCompleted,
    VoiceTurnResult,
    VoiceTurnStarted,
)
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
)
from core.services.voice_events import VoiceEventPublisher
from core.services.voice_session import VoiceSessionService


class VoicePipeline:
    def __init__(
        self,
        session_service: VoiceSessionService,
        stt_adapter: NullSpeechToTextAdapter,
        tts_adapter: NullTextToSpeechAdapter,
        event_publisher: VoiceEventPublisher,
    ):
        if not isinstance(session_service, VoiceSessionService):
            raise ValueError("session_service_must_be_voice_session_service")
        if not isinstance(stt_adapter, NullSpeechToTextAdapter):
            raise ValueError("stt_adapter_must_be_null_speech_to_text_adapter")
        if not isinstance(tts_adapter, NullTextToSpeechAdapter):
            raise ValueError("tts_adapter_must_be_null_text_to_speech_adapter")
        if not isinstance(event_publisher, VoiceEventPublisher):
            raise ValueError("event_publisher_must_be_voice_event_publisher")

        self.session_service = session_service
        self.stt_adapter = stt_adapter
        self.tts_adapter = tts_adapter
        self.event_publisher = event_publisher

    def start_session(self) -> VoiceSession:
        session = self.session_service.create_session()
        self.event_publisher.publish(
            VoiceSessionStarted(
                event_id=self._session_started_event_id(session.session_id),
                session_id=session.session_id,
                created_at=session.started_at,
            ),
        )
        return session

    def process_input(
        self,
        session_id: str,
        voice_input: VoiceInput,
    ) -> VoiceTurnResult:
        if not isinstance(voice_input, VoiceInput):
            raise ValueError("voice_input_must_be_voice_input")

        session = self.session_service.get_session(session_id)
        if session is None:
            raise ValueError("unknown_session")
        if session.status != "active":
            raise ValueError("session_not_active")

        if voice_input.session_id != session_id:
            raise ValueError("session_id_mismatch")

        turn = self.session_service.start_turn(session_id, voice_input=voice_input)
        self.event_publisher.publish(
            VoiceTurnStarted(
                event_id=self._turn_started_event_id(turn.turn_id),
                session_id=session_id,
                turn_id=turn.turn_id,
                created_at=session.started_at,
            ),
        )

        stt_result = self.stt_adapter.transcribe(
            STTRequest(
                request_id=self._stt_request_id(turn.turn_id),
                voice_input=voice_input,
                language_hint=voice_input.locale,
            ),
        )
        if stt_result.transcript is not None:
            self.event_publisher.publish(
                VoiceTranscriptReady(
                    event_id=self._transcript_ready_event_id(turn.turn_id),
                    session_id=session_id,
                    turn_id=turn.turn_id,
                    transcript_id=stt_result.transcript.transcript_id,
                    created_at=session.started_at,
                ),
            )

        response_text = self._response_text(stt_result)
        tts_result = self.tts_adapter.synthesize(
            TTSRequest(
                request_id=self._tts_request_id(turn.turn_id),
                text=response_text,
                mime_type=voice_input.mime_type,
                voice_id=voice_input.locale,
            ),
        )
        if tts_result.response is not None:
            self.event_publisher.publish(
                VoiceResponseReady(
                    event_id=self._response_ready_event_id(turn.turn_id),
                    session_id=session_id,
                    turn_id=turn.turn_id,
                    response_id=tts_result.response.response_id,
                    created_at=session.started_at,
                ),
            )

        finished = self.session_service.finish_turn(
            turn.turn_id,
            transcript=stt_result.transcript,
            response=tts_result.response,
            status=self._turn_status(stt_result),
        )
        self.event_publisher.publish(
            VoiceTurnCompleted(
                event_id=self._turn_completed_event_id(turn.turn_id),
                session_id=session_id,
                turn_id=turn.turn_id,
                status=finished.status,
                created_at=session.started_at,
            ),
        )

        return VoiceTurnResult(
            turn_id=finished.turn_id,
            session_id=finished.session_id,
            status=finished.status,
            voice_input=voice_input,
            transcript=finished.transcript,
            response=finished.response,
            duration_ms=self._duration_ms(voice_input, tts_result),
        )

    def close_session(self, session_id: str) -> VoiceSession:
        session = self.session_service.close_session(session_id)
        self.event_publisher.publish(
            VoiceSessionClosed(
                event_id=self._session_closed_event_id(session.session_id),
                session_id=session.session_id,
                created_at=session.ended_at,
            ),
        )
        return session

    def _session_started_event_id(self, session_id: str) -> str:
        return f"event-session-started-{session_id}"

    def _turn_started_event_id(self, turn_id: str) -> str:
        return f"event-turn-started-{turn_id}"

    def _transcript_ready_event_id(self, turn_id: str) -> str:
        return f"event-transcript-ready-{turn_id}"

    def _response_ready_event_id(self, turn_id: str) -> str:
        return f"event-response-ready-{turn_id}"

    def _turn_completed_event_id(self, turn_id: str) -> str:
        return f"event-turn-completed-{turn_id}"

    def _session_closed_event_id(self, session_id: str) -> str:
        return f"event-session-closed-{session_id}"

    def _stt_request_id(self, turn_id: str) -> str:
        return f"stt-{turn_id}"

    def _tts_request_id(self, turn_id: str) -> str:
        return f"tts-{turn_id}"

    def _response_text(self, stt_result) -> str:
        if stt_result.status == "empty" or stt_result.transcript is None:
            return "null-pipeline:empty"

        return f"null-pipeline:{stt_result.transcript.text}"

    def _turn_status(self, stt_result) -> str:
        if stt_result.status == "empty":
            return "empty"
        return "completed"

    def _duration_ms(self, voice_input, tts_result) -> int:
        return voice_input.duration_ms + tts_result.duration_ms
