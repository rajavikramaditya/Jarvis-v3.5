# =========================================================
# FILE: core/services/voice_loop.py
# JARVIS v3.5 - VOICE LOOP FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic buffer/file voice input loop over VoicePipeline
# - No microphone access, live audio capture, or backend loading
# - No RuntimeStore, orchestration, or reasoning integration
# =========================================================

from core.contracts.voice import VoiceInput, VoiceLocalConfig, VoiceSession, VoiceTurnResult
from core.services.voice_adapter_factory import VoiceAdapterFactory
from core.services.voice_events import VoiceEventPublisher
from core.services.voice_pipeline import VoicePipeline
from core.services.voice_session import VoiceSessionService


class VoiceLoop:
    ALLOWED_INPUT_SOURCES = frozenset({"buffer", "file"})

    def __init__(
        self,
        config: VoiceLocalConfig,
        *,
        session_service: VoiceSessionService | None = None,
        event_publisher: VoiceEventPublisher | None = None,
        adapter_factory: VoiceAdapterFactory | None = None,
    ):
        if not isinstance(config, VoiceLocalConfig):
            raise ValueError("config_must_be_voice_local_config")

        self.config = config
        self.session_service = session_service or VoiceSessionService()
        self.event_publisher = event_publisher or VoiceEventPublisher()
        self.adapter_factory = adapter_factory or VoiceAdapterFactory(config)
        self.pipeline = VoicePipeline(
            self.session_service,
            self.adapter_factory.create_stt(),
            self.adapter_factory.create_tts(),
            self.event_publisher,
        )
        self._session: VoiceSession | None = None
        self._running = False

    def start(self) -> VoiceSession:
        if self._running:
            raise ValueError("voice_loop_already_running")

        self._session = self.pipeline.start_session()
        self._running = True
        return self._session

    def stop(self) -> VoiceSession:
        if not self._running or self._session is None:
            raise ValueError("voice_loop_not_running")

        session = self.pipeline.close_session(self._session.session_id)
        self._session = None
        self._running = False
        return session

    def run_once(self, voice_input: VoiceInput) -> VoiceTurnResult:
        if not self._running or self._session is None:
            raise ValueError("voice_loop_not_running")

        self._validate_voice_input(voice_input)
        bound_input = self._bind_session(voice_input)
        return self.pipeline.process_input(self._session.session_id, bound_input)

    def _validate_voice_input(self, voice_input: VoiceInput) -> None:
        if not isinstance(voice_input, VoiceInput):
            raise ValueError("voice_input_must_be_voice_input")

        if voice_input.source not in self.ALLOWED_INPUT_SOURCES:
            raise ValueError("invalid_voice_input_source")

    def _bind_session(self, voice_input: VoiceInput) -> VoiceInput:
        if voice_input.session_id == self._session.session_id:
            return voice_input

        return VoiceInput(
            input_id=voice_input.input_id,
            session_id=self._session.session_id,
            source=voice_input.source,
            mime_type=voice_input.mime_type,
            duration_ms=voice_input.duration_ms,
            captured_at=voice_input.captured_at,
            locale=voice_input.locale,
            artifact_id=voice_input.artifact_id,
            metadata=dict(voice_input.metadata),
        )
