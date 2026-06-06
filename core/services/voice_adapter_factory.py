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
    def __init__(self, config: VoiceLocalConfig):
        if not isinstance(config, VoiceLocalConfig):
            raise ValueError("config_must_be_voice_local_config")

        self.config = config

    def create_stt(self):
        if not self.config.enabled:
            return NullSpeechToTextAdapter()

        return WhisperSTTAdapter()

    def create_tts(self):
        if not self.config.enabled:
            return NullTextToSpeechAdapter()

        return PiperTTSAdapter()
