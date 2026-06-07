import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.voice_local import PiperTTSAdapter, WhisperSTTAdapter
from core.contracts.voice import STTRequest, TTSRequest, VoiceInput, VoiceLocalConfig
from core.services.voice_adapter_factory import VoiceAdapterFactory
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
)


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}


class VoiceAdapterFactoryTests(unittest.TestCase):
    def test_disabled_config_returns_null_adapters(self):
        factory = VoiceAdapterFactory(VoiceLocalConfig())

        stt = factory.create_stt()
        tts = factory.create_tts()

        self.assertIsInstance(stt, NullSpeechToTextAdapter)
        self.assertIsInstance(tts, NullTextToSpeechAdapter)

    def test_enabled_config_returns_local_skeleton_adapters(self):
        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))

        stt = factory.create_stt()
        tts = factory.create_tts()

        self.assertIsInstance(stt, WhisperSTTAdapter)
        self.assertIsInstance(tts, PiperTTSAdapter)

    def test_enabled_local_adapters_return_not_available_outputs(self):
        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))
        stt = factory.create_stt()
        tts = factory.create_tts()

        stt_result = stt.transcribe(
            STTRequest(
                request_id="stt-request-1",
                voice_input=self._voice_input("input-1", 1000),
            ),
        )
        tts_result = tts.synthesize(
            TTSRequest(
                request_id="tts-request-1",
                text="ready",
                mime_type="audio/wav",
            ),
        )

        self.assertEqual(stt_result.status, "failed")
        self.assertEqual(stt_result.error_message, "backend_not_available")
        self.assertEqual(stt_result.metadata["availability"], "not_available")
        self.assertEqual(tts_result.status, "failed")
        self.assertEqual(tts_result.error_message, "backend_not_available")
        self.assertEqual(tts_result.metadata["availability"], "not_available")

    def test_disabled_null_adapters_remain_deterministic(self):
        factory = VoiceAdapterFactory(VoiceLocalConfig())
        stt = factory.create_stt()

        result = stt.transcribe(
            STTRequest(
                request_id="stt-request-1",
                voice_input=self._voice_input("input-1", 1000),
            ),
        )

        self.assertEqual(result.status, "completed")
        self.assertEqual(result.transcript.text, "null-stt:input-1")

    def test_invalid_config_type_is_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceAdapterFactory({"enabled": True})

        self.assertEqual(str(error.exception), "config_must_be_voice_local_config")

    def test_invalid_voice_local_config_is_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceAdapterFactory(
                VoiceLocalConfig(stt_backend="cloud"),
            )

        self.assertEqual(str(error.exception), "invalid_stt_backend")

    def test_importing_voice_adapter_factory_does_not_import_protected_modules(self):
        self._fresh_voice_adapter_factory_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_adapter_factory_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            VoiceAdapterFactory(VoiceLocalConfig())
            VoiceAdapterFactory(VoiceLocalConfig(enabled=True))

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_disabled_describe_reports_null_adapters(self):
        factory = VoiceAdapterFactory(VoiceLocalConfig())

        self.assertEqual(
            factory.describe(),
            {
                "enabled": False,
                "stt_adapter": "NullSpeechToTextAdapter",
                "tts_adapter": "NullTextToSpeechAdapter",
            },
        )

    def test_enabled_describe_reports_local_adapters(self):
        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))

        self.assertEqual(
            factory.describe(),
            {
                "enabled": True,
                "stt_adapter": "WhisperSTTAdapter",
                "tts_adapter": "PiperTTSAdapter",
            },
        )

    def test_describe_and_to_dict_outputs_are_stable(self):
        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))

        first_describe = factory.describe()
        second_describe = factory.describe()
        first_to_dict = factory.to_dict()
        second_to_dict = factory.to_dict()

        self.assertEqual(first_describe, second_describe)
        self.assertEqual(first_to_dict, second_to_dict)
        self.assertEqual(first_describe, first_to_dict)

    def test_describe_matches_created_adapter_types(self):
        disabled = VoiceAdapterFactory(VoiceLocalConfig())
        enabled = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))

        disabled_describe = disabled.describe()
        enabled_describe = enabled.describe()

        self.assertEqual(
            disabled_describe["stt_adapter"],
            disabled.create_stt().__class__.ADAPTER_NAME,
        )
        self.assertEqual(
            disabled_describe["tts_adapter"],
            disabled.create_tts().__class__.ADAPTER_NAME,
        )
        self.assertEqual(
            enabled_describe["stt_adapter"],
            enabled.create_stt().__class__.ADAPTER_NAME,
        )
        self.assertEqual(
            enabled_describe["tts_adapter"],
            enabled.create_tts().__class__.ADAPTER_NAME,
        )

    def test_factory_methods_do_not_load_backends(self):
        for module_name in ("whisper", "piper"):
            sys.modules.pop(module_name, None)

        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))
        factory.describe()
        factory.to_dict()
        factory.create_stt()
        factory.create_tts()

        loaded = {"whisper", "piper"} & set(sys.modules)

        self.assertEqual(loaded, set())

    def test_factory_methods_create_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())
            factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))

            factory.describe()
            factory.to_dict()
            factory.create_stt()
            factory.create_tts()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_adapter_factory_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_adapter_factory":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_adapter_factory")

    def _voice_input(self, input_id, duration_ms):
        return VoiceInput(
            input_id=input_id,
            session_id="session-1",
            source="buffer",
            mime_type="audio/wav",
            duration_ms=duration_ms,
        )


if __name__ == "__main__":
    unittest.main()
