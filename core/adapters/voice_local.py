# =========================================================
# FILE: core/adapters/voice_local.py
# JARVIS v3.5 - LOCAL VOICE ADAPTER SKELETONS
# =========================================================
#
# CONTRACT:
# - Local STT/TTS adapter skeletons only
# - No backend package imports, microphone access, or audio processing
# - No runtime integration, filesystem writes, or orchestration
# =========================================================

from core.contracts.voice import STTRequest, STTResult, TTSRequest, TTSResult

BACKEND_NOT_AVAILABLE = "backend_not_available"


class WhisperSTTAdapter:
    ADAPTER_NAME = "WhisperSTTAdapter"

    def __init__(self, backend_available: bool = False):
        self._backend_available = backend_available

    def transcribe(self, request: STTRequest) -> STTResult:
        if not isinstance(request, STTRequest):
            raise ValueError("request_must_be_stt_request")

        if not self._backend_available:
            return self._unavailable_result(request)

        raise NotImplementedError(
            "WhisperSTTAdapter backend path is not wired yet",
        )

    def _unavailable_result(self, request: STTRequest) -> STTResult:
        return STTResult(
            result_id=self._result_id(request.request_id),
            request_id=request.request_id,
            status="failed",
            error_message=BACKEND_NOT_AVAILABLE,
            duration_ms=0,
            metadata=self._metadata(
                request.request_id,
                availability="not_available",
            ),
        )

    def _result_id(self, request_id: str) -> str:
        return f"local-stt-result-{request_id}"

    def _metadata(self, request_id: str, availability: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "request_id": request_id,
            "availability": availability,
            "blocked": True,
        }


class PiperTTSAdapter:
    ADAPTER_NAME = "PiperTTSAdapter"

    def __init__(self, backend_available: bool = False):
        self._backend_available = backend_available

    def synthesize(self, request: TTSRequest) -> TTSResult:
        if not isinstance(request, TTSRequest):
            raise ValueError("request_must_be_tts_request")

        if not self._backend_available:
            return self._unavailable_result(request)

        raise NotImplementedError(
            "PiperTTSAdapter backend path is not wired yet",
        )

    def _unavailable_result(self, request: TTSRequest) -> TTSResult:
        return TTSResult(
            result_id=self._result_id(request.request_id),
            request_id=request.request_id,
            status="failed",
            error_message=BACKEND_NOT_AVAILABLE,
            duration_ms=0,
            metadata=self._metadata(
                request.request_id,
                availability="not_available",
            ),
        )

    def _result_id(self, request_id: str) -> str:
        return f"local-tts-result-{request_id}"

    def _metadata(self, request_id: str, availability: str) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "request_id": request_id,
            "availability": availability,
            "blocked": True,
        }
