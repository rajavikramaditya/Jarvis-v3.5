# =========================================================
# FILE: core/services/voice_adapters.py
# JARVIS v3.5 - VOICE ADAPTER SKELETONS
# =========================================================
#
# CONTRACT:
# - Deterministic placeholder voice adapters only
# - No microphone access, audio processing, or runtime integration
# - No Whisper, Piper, filesystem writes, orchestration, or reasoning integration
# =========================================================

from core.contracts.voice import (
    STTRequest,
    STTResult,
    TTSRequest,
    TTSResult,
    VoiceInput,
    VoiceResponse,
    VoiceTranscript,
)


class NullSpeechToTextAdapter:
    ADAPTER_NAME = "NullSpeechToTextAdapter"

    def transcribe(self, request: STTRequest) -> STTResult:
        if not isinstance(request, STTRequest):
            raise ValueError("request_must_be_stt_request")

        if request.voice_input.duration_ms == 0:
            return STTResult(
                result_id=self._result_id(request.request_id),
                request_id=request.request_id,
                status="empty",
                duration_ms=0,
                metadata=self._metadata(request.request_id),
            )

        language = request.language_hint or request.voice_input.locale or "und"
        transcript = VoiceTranscript(
            transcript_id=self._transcript_id(request.request_id),
            input_id=request.voice_input.input_id,
            text=self._transcript_text(request.voice_input),
            language=language,
            confidence=1.0,
            is_final=True,
        )

        return STTResult(
            result_id=self._result_id(request.request_id),
            request_id=request.request_id,
            status="completed",
            transcript=transcript,
            duration_ms=request.voice_input.duration_ms,
            metadata=self._metadata(request.request_id),
        )

    def _transcript_text(self, voice_input: VoiceInput) -> str:
        return f"null-stt:{voice_input.input_id}"

    def _result_id(self, request_id: str) -> str:
        return f"null-stt-result-{request_id}"

    def _transcript_id(self, request_id: str) -> str:
        return f"null-stt-transcript-{request_id}"

    def _metadata(self, request_id: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "request_id": request_id,
        }


class NullTextToSpeechAdapter:
    ADAPTER_NAME = "NullTextToSpeechAdapter"

    def synthesize(self, request: TTSRequest) -> TTSResult:
        if not isinstance(request, TTSRequest):
            raise ValueError("request_must_be_tts_request")

        response = VoiceResponse(
            response_id=self._response_id(request.request_id),
            text=request.text,
            mime_type=request.mime_type,
            duration_ms=self._duration_ms(request.text),
            voice_id=request.voice_id or "null-voice",
        )

        return TTSResult(
            result_id=self._result_id(request.request_id),
            request_id=request.request_id,
            status="completed",
            response=response,
            duration_ms=response.duration_ms,
            metadata=self._metadata(request.request_id),
        )

    def _response_id(self, request_id: str) -> str:
        return f"null-tts-response-{request_id}"

    def _result_id(self, request_id: str) -> str:
        return f"null-tts-result-{request_id}"

    def _duration_ms(self, text: str) -> int:
        return len(text) * 10

    def _metadata(self, request_id: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "request_id": request_id,
        }
