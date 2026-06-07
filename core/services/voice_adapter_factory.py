# =========================================================
# FILE: core/services/voice_adapter_factory.py
# JARVIS v3.5 - VOICE ADAPTER FACTORY
# =========================================================
#
# CONTRACT:
# - Select null or local voice adapter skeletons from VoiceLocalConfig
# - No backend loading, file checks, microphone access, or audio processing
# - No runtime integration, orchestration, or reasoning integration
# =========================================================

from core.adapters.voice_local import PiperTTSAdapter, WhisperSTTAdapter
from core.contracts.voice import VoiceLocalConfig
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
)


class VoiceAdapterFactory:
    """Side-effect-free composition boundary for null or local voice adapters."""

    def __init__(self, config: VoiceLocalConfig):
        if not isinstance(config, VoiceLocalConfig):
            raise ValueError("config_must_be_voice_local_config")

        self.config = config

    def describe(self) -> dict:
        return {
            "enabled": self.config.enabled,
            "stt_adapter": self._stt_adapter_name(),
            "tts_adapter": self._tts_adapter_name(),
        }

    def to_dict(self) -> dict:
        return self.describe()

    def create_stt(self):
        return self._stt_adapter_class()()

    def create_tts(self):
        return self._tts_adapter_class()()

    def _stt_adapter_class(self):
        if not self.config.enabled:
            return NullSpeechToTextAdapter

        return WhisperSTTAdapter

    def _tts_adapter_class(self):
        if not self.config.enabled:
            return NullTextToSpeechAdapter

        return PiperTTSAdapter

    def _stt_adapter_name(self) -> str:
        return self._stt_adapter_class().ADAPTER_NAME

    def _tts_adapter_name(self) -> str:
        return self._tts_adapter_class().ADAPTER_NAME
