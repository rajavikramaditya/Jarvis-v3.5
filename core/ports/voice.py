# =========================================================
# FILE: core/ports/voice.py
# JARVIS v3.5 - VOICE PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No runtime integration
# - No microphone access, audio processing, or voice loop behavior
# =========================================================

from typing import Protocol

from core.contracts.voice import (
    VADResult,
    VoiceInput,
    VoiceResponse,
    VoiceTranscript,
    WakeDetectionResult,
)


class SpeechToText(Protocol):
    def transcribe(self, voice_input: VoiceInput) -> VoiceTranscript:
        ...


class TextToSpeech(Protocol):
    def synthesize(
        self,
        text: str,
        *,
        voice_id: str | None = None,
    ) -> VoiceResponse:
        ...


class WakeDetector(Protocol):
    def poll(self, timeout_ms: int = 0) -> WakeDetectionResult:
        ...


class VoiceActivityDetector(Protocol):
    def detect(self, voice_input: VoiceInput) -> VADResult:
        ...
