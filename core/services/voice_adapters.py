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
    VADResult,
    VoiceInput,
    VoiceResponse,
    VoiceTranscript,
    WakeDetectionResult,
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
            created_at=self._response_created_at(request.request_id),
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

    def _response_created_at(self, request_id: str) -> str:
        return f"null-tts-created-at-{request_id}"

    def _metadata(self, request_id: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "request_id": request_id,
        }


class NullWakeDetector:
    ADAPTER_NAME = "NullWakeDetector"

    def poll(self, timeout_ms: int = 0) -> WakeDetectionResult:
        if not isinstance(timeout_ms, int):
            raise ValueError("timeout_ms_must_be_int")
        if timeout_ms < 0:
            raise ValueError("invalid_timeout_ms")

        if timeout_ms == 0:
            return WakeDetectionResult(
                detection_id=self._detection_id(timeout_ms),
                detected=False,
                status="not_detected",
                confidence=0.0,
                timeout_ms=timeout_ms,
                metadata=self._metadata(timeout_ms),
            )

        return WakeDetectionResult(
            detection_id=self._detection_id(timeout_ms),
            detected=True,
            status="detected",
            wake_word="null-wake",
            confidence=1.0,
            timeout_ms=timeout_ms,
            metadata=self._metadata(timeout_ms),
        )

    def _detection_id(self, timeout_ms: int) -> str:
        return f"null-wake-detection-{timeout_ms}"

    def _metadata(self, timeout_ms: int) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "timeout_ms": timeout_ms,
        }


class NullVoiceActivityDetector:
    ADAPTER_NAME = "NullVoiceActivityDetector"

    def detect(self, voice_input: VoiceInput) -> VADResult:
        if not isinstance(voice_input, VoiceInput):
            raise ValueError("voice_input_must_be_voice_input")

        if voice_input.duration_ms == 0:
            return VADResult(
                result_id=self._result_id(voice_input.input_id),
                input_id=voice_input.input_id,
                active=False,
                status="inactive",
                confidence=0.0,
                duration_ms=0,
                metadata=self._metadata(voice_input.input_id),
            )

        return VADResult(
            result_id=self._result_id(voice_input.input_id),
            input_id=voice_input.input_id,
            active=True,
            status="active",
            confidence=1.0,
            duration_ms=voice_input.duration_ms,
            metadata=self._metadata(voice_input.input_id),
        )

    def _result_id(self, input_id: str) -> str:
        return f"null-vad-result-{input_id}"

    def _metadata(self, input_id: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "input_id": input_id,
        }


class FakeSpeechToTextAdapter:
    ADAPTER_NAME = "FakeSpeechToTextAdapter"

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

        metadata = dict(request.voice_input.metadata or {})
        text = metadata.get("transcript")
        if not isinstance(text, str) or not text.strip():
            goal = metadata.get("goal", "read_file")
            path = metadata.get("path", request.voice_input.input_id)
            text = f"{goal} {path}".strip()

        transcript = VoiceTranscript(
            transcript_id=self._transcript_id(request.request_id),
            input_id=request.voice_input.input_id,
            text=text.strip(),
            language=request.language_hint or request.voice_input.locale or "und",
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

    def _result_id(self, request_id: str) -> str:
        return f"fake-stt-result-{request_id}"

    def _transcript_id(self, request_id: str) -> str:
        return f"fake-stt-transcript-{request_id}"

    def _metadata(self, request_id: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "request_id": request_id,
        }


class FakeTextToSpeechAdapter:
    ADAPTER_NAME = "FakeTextToSpeechAdapter"

    def synthesize(self, request: TTSRequest) -> TTSResult:
        if not isinstance(request, TTSRequest):
            raise ValueError("request_must_be_tts_request")

        response = VoiceResponse(
            response_id=self._response_id(request.request_id),
            text=request.text,
            mime_type=request.mime_type,
            duration_ms=len(request.text) * 10,
            voice_id=request.voice_id or "fake-voice",
            created_at=self._response_created_at(request.request_id),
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
        return f"fake-tts-response-{request_id}"

    def _result_id(self, request_id: str) -> str:
        return f"fake-tts-result-{request_id}"

    def _response_created_at(self, request_id: str) -> str:
        return f"fake-tts-created-at-{request_id}"

    def _metadata(self, request_id: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "request_id": request_id,
        }
