# =========================================================
# FILE: core/ports/ai.py
# JARVIS v3.5 - AI PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No runtime integration
# - No model calls
# - No config reads or filesystem writes
# =========================================================

from typing import Protocol


class ChatModel(Protocol):
    def complete(self, request: dict) -> dict:
        ...


class Embedder(Protocol):
    def embed(self, texts: list[str], task: str = "retrieval") -> list[list[float]]:
        ...


class SpeechToText(Protocol):
    def transcribe(self, audio_path: str) -> dict:
        ...


class TextToSpeech(Protocol):
    def synthesize(self, text: str, voice: str | None = None) -> dict:
        ...
