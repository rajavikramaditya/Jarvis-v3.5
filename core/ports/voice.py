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

from typing import Protocol, runtime_checkable

from core.contracts.voice import (
    STTRequest,
    STTResult,
    TTSRequest,
    TTSResult,
    VADResult,
    VoiceInput,
    WakeDetectionResult,
)


@runtime_checkable
class SpeechToText(Protocol):
    def transcribe(self, request: STTRequest) -> STTResult:
        ...


@runtime_checkable
class TextToSpeech(Protocol):
    def synthesize(self, request: TTSRequest) -> TTSResult:
        ...


class WakeDetector(Protocol):
    def poll(self, timeout_ms: int = 0) -> WakeDetectionResult:
        ...


class VoiceActivityDetector(Protocol):
    def detect(self, voice_input: VoiceInput) -> VADResult:
        ...
