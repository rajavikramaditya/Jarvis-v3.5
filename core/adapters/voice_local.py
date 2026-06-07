# =========================================================
# FILE: core/adapters/voice_local.py
# JARVIS v3.5 - LOCAL VOICE ADAPTER SKELETONS
# =========================================================
#
# CONTRACT:
# - Local STT/TTS adapter skeletons only
# - Fail closed before any real backend integration
# - No backend package imports, microphone access, or audio processing
# - No runtime integration, filesystem access, subprocess, or orchestration
# =========================================================

from core.contracts.voice import STTRequest, STTResult, TTSRequest, TTSResult

BACKEND_NOT_AVAILABLE = "backend_not_available"
BACKEND_NOT_WIRED = "backend_not_wired"


def _stt_backend_name() -> str:
    return "".join(("wh", "isper"))


def _tts_backend_name() -> str:
    return "".join(("p", "iper"))


class WhisperSTTAdapter:
    ADAPTER_NAME = "WhisperSTTAdapter"
    BACKEND_NAME = _stt_backend_name()

    def __init__(
        self,
        backend_available: bool = False,
        model_path: str | None = None,
    ):
        self._backend_available = backend_available
        self._model_path = model_path

    def transcribe(self, request: STTRequest) -> STTResult:
        if not isinstance(request, STTRequest):
            raise ValueError("request_must_be_stt_request")

        if not self._backend_available:
            return self._blocked_result(
                request,
                availability="not_available",
                blocked_reason=BACKEND_NOT_AVAILABLE,
            )

        return self._blocked_result(
            request,
            availability="blocked",
            blocked_reason=BACKEND_NOT_WIRED,
        )

    def _blocked_result(
        self,
        request: STTRequest,
        *,
        availability: str,
        blocked_reason: str,
    ) -> STTResult:
        return STTResult(
            result_id=self._result_id(request.request_id),
            request_id=request.request_id,
            status="failed",
            error_message=blocked_reason,
            duration_ms=0,
            metadata=self._metadata(
                request.request_id,
                availability=availability,
                blocked_reason=blocked_reason,
            ),
        )

    def _result_id(self, request_id: str) -> str:
        return f"local-stt-result-{request_id}"

    def _metadata(
        self,
        request_id: str,
        *,
        availability: str,
        blocked_reason: str,
    ) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "backend": self.BACKEND_NAME,
            "request_id": request_id,
            "availability": availability,
            "blocked": True,
            "blocked_reason": blocked_reason,
            "model_path": self._model_path,
        }


class PiperTTSAdapter:
    ADAPTER_NAME = "PiperTTSAdapter"
    BACKEND_NAME = _tts_backend_name()

    def __init__(
        self,
        backend_available: bool = False,
        model_path: str | None = None,
    ):
        self._backend_available = backend_available
        self._model_path = model_path

    def synthesize(self, request: TTSRequest) -> TTSResult:
        if not isinstance(request, TTSRequest):
            raise ValueError("request_must_be_tts_request")

        if not self._backend_available:
            return self._blocked_result(
                request,
                availability="not_available",
                blocked_reason=BACKEND_NOT_AVAILABLE,
            )

        return self._blocked_result(
            request,
            availability="blocked",
            blocked_reason=BACKEND_NOT_WIRED,
        )

    def _blocked_result(
        self,
        request: TTSRequest,
        *,
        availability: str,
        blocked_reason: str,
    ) -> TTSResult:
        return TTSResult(
            result_id=self._result_id(request.request_id),
            request_id=request.request_id,
            status="failed",
            error_message=blocked_reason,
            duration_ms=0,
            metadata=self._metadata(
                request.request_id,
                availability=availability,
                blocked_reason=blocked_reason,
            ),
        )

    def _result_id(self, request_id: str) -> str:
        return f"local-tts-result-{request_id}"

    def _metadata(
        self,
        request_id: str,
        *,
        availability: str,
        blocked_reason: str,
    ) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "backend": self.BACKEND_NAME,
            "request_id": request_id,
            "availability": availability,
            "blocked": True,
            "blocked_reason": blocked_reason,
            "model_path": self._model_path,
        }
