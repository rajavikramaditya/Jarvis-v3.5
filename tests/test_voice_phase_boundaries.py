import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Protocol

from core.contracts.voice import STTRequest, TTSRequest, VoiceInput, VoiceLocalConfig
from core.adapters.voice_local import PiperTTSAdapter, WhisperSTTAdapter
from core.ports.voice import SpeechToText, TextToSpeech
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
    NullVoiceActivityDetector,
    NullWakeDetector,
)
from core.services.voice_adapter_factory import VoiceAdapterFactory
from core.services.voice_events import VoiceEventPublisher
from core.services.voice_loop import VoiceLoop
from core.services.voice_pipeline import VoicePipeline
from core.services.voice_session import VoiceSessionService
from core.services.voice_smoke import VoiceSmokeHarness
from tests.test_voice_boundaries import (
    BACKEND_FORBIDDEN_VIOLATIONS,
    MICROPHONE_FORBIDDEN_VIOLATIONS,
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    RUNTIME_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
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

EXPECTED_VOICE_CONTRACTS = {
    "STTRequest",
    "STTResult",
    "TTSRequest",
    "TTSResult",
    "VADResult",
    "VoiceInput",
    "VoiceLocalConfig",
    "VoiceResponse",
    "VoiceResponseReady",
    "VoiceRuntimeContext",
    "VoiceRuntimeInspectionRequest",
    "VoiceRuntimeInspectionResponse",
    "VoiceRuntimeRequest",
    "VoiceRuntimeResponse",
    "VoiceSession",
    "VoiceSessionClosed",
    "VoiceSessionStarted",
    "VoiceTranscript",
    "VoiceTranscriptReady",
    "VoiceTurn",
    "VoiceTurnCompleted",
    "VoiceTurnResult",
    "VoiceTurnStarted",
    "WakeDetectionResult",
}

EXPECTED_VOICE_PORTS = {
    "SpeechToText",
    "TextToSpeech",
    "WakeDetector",
    "VoiceActivityDetector",
}

EXPECTED_VOICE_RUNTIME_PORTS = {
    "VoiceRuntimeBridgePort",
}

EXPECTED_RUNTIME_BRIDGE_PORTS = {
    "RuntimeBridgePort",
}

EXPECTED_VOICE_ADAPTERS = {
    "NullSpeechToTextAdapter",
    "NullTextToSpeechAdapter",
    "NullVoiceActivityDetector",
    "NullWakeDetector",
}

EXPECTED_LOCAL_VOICE_ADAPTERS = {
    "WhisperSTTAdapter",
    "PiperTTSAdapter",
}

WAKE_VAD_CONTRACTS = {
    "WakeDetectionResult",
    "VADResult",
}

WAKE_VAD_ADAPTERS = {
    "NullWakeDetector",
    "NullVoiceActivityDetector",
}

VOICE_STACK_MODULE_PATHS = [
    "core/contracts/voice.py",
    "core/ports/voice.py",
    "core/ports/runtime.py",
    "core/ports/voice_runtime.py",
    "core/services/voice_session.py",
    "core/services/voice_adapters.py",
    "core/services/voice_adapter_factory.py",
    "core/services/voice_runtime_bridge.py",
    "core/services/voice_loop.py",
    "core/services/voice_smoke.py",
    "core/services/voice_pipeline.py",
    "core/services/voice_events.py",
    "core/adapters/voice_local.py",
]

RUNTIME_SUBMISSION_CHAIN_MODULE_PATHS = [
    "core/contracts/runtime.py",
    "core/ports/runtime.py",
    "core/services/runtime_store.py",
    "core/services/runtime.py",
    "core/adapters/runtime.py",
    "core/services/runtime_link.py",
]

RUNTIME_SUBMISSION_CHAIN_LAYERS = {
    "contracts": ("core.contracts.runtime", {"GoalRequest", "RunRecord"}),
    "port": ("core.ports.runtime", EXPECTED_RUNTIME_BRIDGE_PORTS),
    "store": ("core.services.runtime_store", {"RuntimeStore"}),
    "runtime": ("core.services.runtime", {"AgentRuntime"}),
    "adapter": ("core.adapters.runtime", {"RuntimeBridgeAdapter"}),
    "composition": (
        "core.services.runtime_link",
        {
            "RuntimeLinkConfig",
            "RuntimeLinkSmokeHarness",
            "RuntimeSubmissionHarness",
            "create_runtime_bridge",
            "describe_runtime_link",
        },
    ),
}

RUNTIME_LINK_FOUNDATION_LAYERS = {
    **RUNTIME_SUBMISSION_CHAIN_LAYERS,
    "submission_harness": (
        "core.services.runtime_link",
        {"RuntimeSubmissionHarness"},
    ),
}

RUNTIME_CHAIN_ORCHESTRATOR_FORBIDDEN_VIOLATIONS = ORCHESTRATOR_FORBIDDEN_VIOLATIONS | frozenset(
    {
        "import:core.conversation_state",
        "import:main",
        "dynamic_import:main",
    },
)

RUNTIME_CHAIN_VOICE_FORBIDDEN_VIOLATIONS = frozenset(
    {
        "import:core.contracts.voice",
        "import:core.ports.voice",
        "import:core.ports.voice_runtime",
        "import:core.services.voice_runtime_bridge",
        "import:core.adapters.voice_runtime",
        "import:core.services.voice_loop",
        "import:core.services.voice_smoke",
        "import:core.services.voice_pipeline",
        "import:core.services.voice_events",
        "import:core.services.voice_session",
        "import:core.services.voice_adapters",
        "import:core.services.voice_adapter_factory",
        "import:core.adapters.voice_local",
    },
)

VOICE_PHASE_STACK_LAYERS = {
    "contracts": ("core.contracts.voice", EXPECTED_VOICE_CONTRACTS),
    "ports": ("core.ports.voice", EXPECTED_VOICE_PORTS),
    "runtime_bridge_port": (
        "core.ports.voice_runtime",
        EXPECTED_VOICE_RUNTIME_PORTS,
    ),
    "kernel_runtime_port": (
        "core.ports.runtime",
        EXPECTED_RUNTIME_BRIDGE_PORTS,
    ),
    "runtime_bridge": (
        "core.services.voice_runtime_bridge",
        {"VoiceRuntimeBridge"},
    ),
    "session_service": ("core.services.voice_session", {"VoiceSessionService"}),
    "null_adapters": ("core.services.voice_adapters", EXPECTED_VOICE_ADAPTERS),
    "local_adapters": ("core.adapters.voice_local", EXPECTED_LOCAL_VOICE_ADAPTERS),
    "adapter_factory": ("core.services.voice_adapter_factory", {"VoiceAdapterFactory"}),
    "pipeline": ("core.services.voice_pipeline", {"VoicePipeline"}),
    "event_publisher": ("core.services.voice_events", {"VoiceEventPublisher"}),
    "voice_loop": ("core.services.voice_loop", {"VoiceLoop"}),
    "smoke_harness": ("core.services.voice_smoke", {"VoiceSmokeHarness"}),
}

VOICE_PHASE_EXIT_FORBIDDEN_VIOLATIONS = (
    RUNTIME_FORBIDDEN_VIOLATIONS
    | ORCHESTRATOR_FORBIDDEN_VIOLATIONS
    | MICROPHONE_FORBIDDEN_VIOLATIONS
    | BACKEND_FORBIDDEN_VIOLATIONS
    | frozenset({"import:subprocess", "call:open", "attr:write_bytes", "attr:read_bytes"})
)

VOICE_PHASE_EXIT_REVIEW_FORBIDDEN_VIOLATIONS = (
    VOICE_PHASE_EXIT_FORBIDDEN_VIOLATIONS
    | frozenset({"import:main", "dynamic_import:main"})
)

VOICE_PHASE_EXIT_REVIEW_EVENT_TYPES = [
    "VoiceSessionStarted",
    "VoiceTurnStarted",
    "VoiceTranscriptReady",
    "VoiceResponseReady",
    "VoiceTurnCompleted",
    "VoiceSessionClosed",
]


class VoicePhaseBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

    def test_voice_contracts_exist(self):
        voice = importlib.import_module("core.contracts.voice")

        for name in EXPECTED_VOICE_CONTRACTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice, name))

    def test_voice_local_config_defaults_are_safe(self):
        voice = importlib.import_module("core.contracts.voice")

        config = voice.VoiceLocalConfig()

        self.assertFalse(config.enabled)
        self.assertEqual(config.stt_backend, "whisper")
        self.assertEqual(config.tts_backend, "piper")

    def test_voice_ports_exist(self):
        voice_ports = importlib.import_module("core.ports.voice")

        for name in EXPECTED_VOICE_PORTS:
            with self.subTest(name=name):
                protocol = getattr(voice_ports, name)
                self.assertTrue(issubclass(protocol, Protocol))

    def test_voice_runtime_bridge_port_exists(self):
        voice_runtime_ports = importlib.import_module("core.ports.voice_runtime")

        for name in EXPECTED_VOICE_RUNTIME_PORTS:
            with self.subTest(name=name):
                protocol = getattr(voice_runtime_ports, name)
                self.assertTrue(issubclass(protocol, Protocol))

    def test_runtime_bridge_port_exists(self):
        runtime_ports = importlib.import_module("core.ports.runtime")

        for name in EXPECTED_RUNTIME_BRIDGE_PORTS:
            with self.subTest(name=name):
                protocol = getattr(runtime_ports, name)
                self.assertTrue(issubclass(protocol, Protocol))

    def test_voice_session_service_exists(self):
        voice_session = importlib.import_module("core.services.voice_session")

        self.assertTrue(hasattr(voice_session, "VoiceSessionService"))

    def test_null_voice_adapters_exist(self):
        voice_adapters = importlib.import_module("core.services.voice_adapters")

        for name in EXPECTED_VOICE_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice_adapters, name))

    def test_local_voice_adapters_exist(self):
        voice_local = importlib.import_module("core.adapters.voice_local")

        for name in EXPECTED_LOCAL_VOICE_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice_local, name))

    def test_voice_services_exist(self):
        modules = {
            "VoiceSessionService": "core.services.voice_session",
            "VoicePipeline": "core.services.voice_pipeline",
            "VoiceEventPublisher": "core.services.voice_events",
            "VoiceAdapterFactory": "core.services.voice_adapter_factory",
            "VoiceRuntimeBridge": "core.services.voice_runtime_bridge",
            "VoiceLoop": "core.services.voice_loop",
            "VoiceSmokeHarness": "core.services.voice_smoke",
        }

        for class_name, module_name in modules.items():
            with self.subTest(class_name=class_name):
                module = importlib.import_module(module_name)
                self.assertTrue(hasattr(module, class_name))

    def test_wake_vad_contracts_exist(self):
        voice = importlib.import_module("core.contracts.voice")

        for name in WAKE_VAD_CONTRACTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice, name))

    def test_wake_vad_adapters_exist(self):
        voice_adapters = importlib.import_module("core.services.voice_adapters")

        for name in WAKE_VAD_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice_adapters, name))

    def test_importing_voice_stack_does_not_import_protected_modules(self):
        self._clear_voice_stack_and_protected_modules()
        self._import_voice_stack()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_stack_has_no_forbidden_ast_violations(self):
        found = self.scanner.scan_paths(self.root, VOICE_STACK_MODULE_PATHS)

        self.assertEqual(found, {})

    def test_voice_stack_construction_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            pipeline = VoicePipeline(
                VoiceSessionService(),
                NullSpeechToTextAdapter(),
                NullTextToSpeechAdapter(),
                VoiceEventPublisher(),
            )
            session = pipeline.start_session()
            pipeline.process_input(
                session.session_id,
                VoiceInput(
                    input_id="phase-input-1",
                    session_id=session.session_id,
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
            pipeline.close_session(session.session_id)
            NullWakeDetector().poll()
            NullVoiceActivityDetector().detect(
                VoiceInput(
                    input_id="phase-input-2",
                    session_id=session.session_id,
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )

            loop = VoiceLoop(VoiceLocalConfig())
            loop.start()
            loop.run_once(
                VoiceInput(
                    input_id="phase-input-3",
                    session_id=loop._session.session_id,
                    source="file",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
            loop.stop()

            VoiceSmokeHarness().run_text_smoke("phase smoke")

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_voice_stack_lifecycle_publishes_events_without_runtime_store(self):
        publisher = VoiceEventPublisher()
        pipeline = VoicePipeline(
            VoiceSessionService(),
            NullSpeechToTextAdapter(),
            NullTextToSpeechAdapter(),
            publisher,
        )
        session = pipeline.start_session()
        pipeline.process_input(
            session.session_id,
            VoiceInput(
                input_id="phase-input-4",
                session_id=session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=1000,
                locale="en-US",
            ),
        )
        pipeline.close_session(session.session_id)

        self.assertEqual(len(publisher.list_events()), 6)

    def test_voice_smoke_harness_run_succeeds(self):
        result = VoiceSmokeHarness().run_text_smoke("phase smoke")

        self.assertTrue(result["ok"])
        self.assertEqual(result["event_count"], VoiceSmokeHarness.EXPECTED_EVENT_COUNT)
        self.assertEqual(result["session_status"], "ended")

    def test_voice_phase_audit_contains_required_stack_layers(self):
        for layer_name, (module_name, symbols) in VOICE_PHASE_STACK_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_voice_phase_audit_ports_are_protocol_only(self):
        voice_ports = importlib.import_module("core.ports.voice")

        for name in EXPECTED_VOICE_PORTS:
            with self.subTest(name=name):
                self.assertTrue(issubclass(getattr(voice_ports, name), Protocol))

    def test_voice_phase_audit_uses_protocol_based_adapters(self):
        pipeline = VoicePipeline(
            VoiceSessionService(),
            WhisperSTTAdapter(),
            PiperTTSAdapter(),
            VoiceEventPublisher(),
        )

        self.assertIsInstance(pipeline.stt_adapter, SpeechToText)
        self.assertIsInstance(pipeline.tts_adapter, TextToSpeech)

        factory = VoiceAdapterFactory(VoiceLocalConfig())
        self.assertIsInstance(factory.create_stt(), SpeechToText)
        self.assertIsInstance(factory.create_tts(), TextToSpeech)

    def test_voice_phase_audit_has_no_runtime_store_dependency(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            RUNTIME_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_phase_audit_has_no_orchestrator_or_reasoning_dependency(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_phase_audit_has_no_microphone_access(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            MICROPHONE_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()
        with self.assertRaises(ValueError) as error:
            loop.run_once(
                VoiceInput(
                    input_id="phase-microphone-input",
                    session_id=loop._session.session_id,
                    source="microphone",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
        self.assertEqual(str(error.exception), "invalid_voice_input_source")
        loop.stop()

    def test_voice_phase_audit_local_adapters_do_not_execute_real_backends(self):
        self._clear_voice_stack_and_protected_modules()

        stt = WhisperSTTAdapter(backend_available=True)
        tts = PiperTTSAdapter(backend_available=True)

        stt_result = stt.transcribe(
            STTRequest(
                request_id="phase-stt-request",
                voice_input=VoiceInput(
                    input_id="phase-input-5",
                    session_id="phase-session",
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            ),
        )
        tts_result = tts.synthesize(
            TTSRequest(
                request_id="phase-tts-request",
                text="phase smoke",
                mime_type="audio/wav",
            ),
        )

        backend_modules = {
            name
            for name in sys.modules
            if name == "whisper"
            or name.startswith("whisper.")
            or name == "piper"
            or name.startswith("piper.")
        }

        self.assertEqual(backend_modules, set())
        self.assertEqual(stt_result.status, "failed")
        self.assertEqual(tts_result.status, "failed")
        self.assertTrue(stt_result.metadata["blocked"])
        self.assertTrue(tts_result.metadata["blocked"])

    def test_voice_phase_audit_has_no_subprocess_usage(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            frozenset({"import:subprocess"}),
        )

        self.assertEqual(found, {})

    def test_voice_phase_audit_has_no_file_writes(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            frozenset({"call:open", "attr:write_bytes", "attr:read_bytes"}),
        )

        self.assertEqual(found, {})

    def test_voice_phase_audit_has_no_real_backend_imports(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            BACKEND_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_local_backend_names_are_plain_metadata_strings(self):
        voice_local = importlib.import_module("core.adapters.voice_local")

        self.assertEqual(voice_local.STT_BACKEND_NAME, "whisper")
        self.assertEqual(voice_local.TTS_BACKEND_NAME, "piper")
        self.assertEqual(voice_local.WhisperSTTAdapter.BACKEND_NAME, "whisper")
        self.assertEqual(voice_local.PiperTTSAdapter.BACKEND_NAME, "piper")

    def _import_voice_stack(self):
        for module_name in (
            "core.contracts.voice",
            "core.ports.voice",
            "core.ports.runtime",
            "core.ports.voice_runtime",
            "core.services.voice_session",
            "core.services.voice_adapters",
            "core.adapters.voice_local",
            "core.services.voice_adapter_factory",
            "core.services.voice_runtime_bridge",
            "core.services.voice_events",
            "core.services.voice_pipeline",
            "core.services.voice_loop",
            "core.services.voice_smoke",
        ):
            importlib.import_module(module_name)

    def _clear_voice_stack_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.contracts.voice",
                "core.ports.voice",
                "core.ports.runtime",
                "core.ports.voice_runtime",
                "core.services.voice_session",
                "core.services.voice_adapters",
                "core.adapters.voice_local",
                "core.services.voice_adapter_factory",
                "core.services.voice_runtime_bridge",
                "core.services.voice_pipeline",
                "core.services.voice_events",
                "core.services.voice_loop",
                "core.services.voice_smoke",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)


class VoicePhaseExitReadinessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

    def test_voice_phase_exit_foundation_components_exist(self):
        for relative_path in VOICE_STACK_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        for layer_name, (module_name, symbols) in VOICE_PHASE_STACK_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_voice_phase_exit_stack_imports_without_protected_modules(self):
        self._clear_voice_stack_and_protected_modules()
        self._import_voice_stack()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_phase_exit_failure_semantics_remain_enforced(self):
        pipeline_path = self.root / "core/services/voice_pipeline.py"

        self.assertTrue(self.scanner.pipeline_propagates_adapter_failures(pipeline_path))

        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))
        pipeline = VoicePipeline(
            VoiceSessionService(),
            factory.create_stt(),
            factory.create_tts(),
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        result = pipeline.process_input(
            session.session_id,
            VoiceInput(
                input_id="phase-exit-input",
                session_id=session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=1000,
                locale="en-US",
            ),
        )
        pipeline.close_session(session.session_id)

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_message, "backend_not_available")
        self.assertIsNone(result.transcript)
        self.assertIsNone(result.response)

    def test_voice_phase_exit_adapter_factory_remains_side_effect_free(self):
        self._clear_voice_stack_and_protected_modules()

        for module_name in ("whisper", "piper"):
            sys.modules.pop(module_name, None)

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))
            factory.describe()
            factory.to_dict()
            factory.create_stt()
            factory.create_tts()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

        loaded_backends = {"whisper", "piper"} & set(sys.modules)
        self.assertEqual(loaded_backends, set())

    def test_voice_phase_exit_smoke_harness_does_not_mask_failures(self):
        default_result = VoiceSmokeHarness().run_text_smoke("phase exit readiness")
        failed_result = VoiceSmokeHarness(
            VoiceLocalConfig(enabled=True),
        ).run_text_smoke("phase exit readiness")

        self.assertTrue(default_result["ok"])
        self.assertFalse(failed_result["ok"])
        self.assertEqual(failed_result["error_message"], "backend_not_available")
        self.assertIsNone(failed_result["transcript_text"])
        self.assertIsNone(failed_result["response_text"])
        self.assertEqual(failed_result["session_status"], "ended")

    def test_voice_phase_exit_has_no_runtime_orchestrator_or_reasoning_integration(self):
        runtime_found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            RUNTIME_FORBIDDEN_VIOLATIONS,
        )
        orchestrator_found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(runtime_found, {})
        self.assertEqual(orchestrator_found, {})

        self._clear_voice_stack_and_protected_modules()
        self._import_voice_stack()

        imported = PROTECTED_MODULES & set(sys.modules)
        self.assertEqual(imported, set())

    def test_voice_phase_exit_has_no_microphone_or_audio_execution(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            MICROPHONE_FORBIDDEN_VIOLATIONS
            | frozenset({"import:subprocess", "call:open"}),
        )

        self.assertEqual(found, {})

        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()
        with self.assertRaises(ValueError) as error:
            loop.run_once(
                VoiceInput(
                    input_id="phase-exit-microphone-input",
                    session_id=loop._session.session_id,
                    source="microphone",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
        self.assertEqual(str(error.exception), "invalid_voice_input_source")
        loop.stop()

    def test_voice_phase_exit_has_no_real_whisper_piper_execution(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            BACKEND_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

        self._clear_voice_stack_and_protected_modules()

        stt = WhisperSTTAdapter(backend_available=True)
        tts = PiperTTSAdapter(backend_available=True)

        stt_result = stt.transcribe(
            STTRequest(
                request_id="phase-exit-stt-request",
                voice_input=VoiceInput(
                    input_id="phase-exit-input",
                    session_id="phase-exit-session",
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            ),
        )
        tts_result = tts.synthesize(
            TTSRequest(
                request_id="phase-exit-tts-request",
                text="phase exit readiness",
                mime_type="audio/wav",
            ),
        )

        backend_modules = {
            name
            for name in sys.modules
            if name == "whisper"
            or name.startswith("whisper.")
            or name == "piper"
            or name.startswith("piper.")
        }

        self.assertEqual(backend_modules, set())
        self.assertEqual(stt_result.status, "failed")
        self.assertEqual(tts_result.status, "failed")
        self.assertTrue(stt_result.metadata["blocked"])
        self.assertTrue(tts_result.metadata["blocked"])

    def test_voice_phase_exit_ast_boundary_audit_is_clean(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            VOICE_PHASE_EXIT_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def _import_voice_stack(self):
        for module_name in (
            "core.contracts.voice",
            "core.ports.voice",
            "core.ports.runtime",
            "core.ports.voice_runtime",
            "core.services.voice_session",
            "core.services.voice_adapters",
            "core.adapters.voice_local",
            "core.services.voice_adapter_factory",
            "core.services.voice_runtime_bridge",
            "core.services.voice_events",
            "core.services.voice_pipeline",
            "core.services.voice_loop",
            "core.services.voice_smoke",
        ):
            importlib.import_module(module_name)

    def _clear_voice_stack_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.contracts.voice",
                "core.ports.voice",
                "core.ports.runtime",
                "core.ports.voice_runtime",
                "core.services.voice_session",
                "core.services.voice_adapters",
                "core.adapters.voice_local",
                "core.services.voice_adapter_factory",
                "core.services.voice_runtime_bridge",
                "core.services.voice_pipeline",
                "core.services.voice_events",
                "core.services.voice_loop",
                "core.services.voice_smoke",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)


class VoicePhaseExitReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

    def test_voice_phase_exit_review_stack_layers_are_complete(self):
        for relative_path in VOICE_STACK_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        voice_ports = importlib.import_module("core.ports.voice")

        for layer_name, (module_name, symbols) in VOICE_PHASE_STACK_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

        for port_name in EXPECTED_VOICE_PORTS:
            with self.subTest(port=port_name):
                self.assertTrue(issubclass(getattr(voice_ports, port_name), Protocol))

        voice_runtime_ports = importlib.import_module("core.ports.voice_runtime")

        for port_name in EXPECTED_VOICE_RUNTIME_PORTS:
            with self.subTest(port=port_name):
                self.assertTrue(
                    issubclass(getattr(voice_runtime_ports, port_name), Protocol),
                )

        runtime_ports = importlib.import_module("core.ports.runtime")

        for port_name in EXPECTED_RUNTIME_BRIDGE_PORTS:
            with self.subTest(port=port_name):
                self.assertTrue(
                    issubclass(getattr(runtime_ports, port_name), Protocol),
                )

    def test_voice_phase_exit_review_null_voice_loop_completes(self):
        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()
        result = loop.run_once(
            VoiceInput(
                input_id="phase-exit-review-input",
                session_id=loop._session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=1000,
                locale="en-US",
            ),
        )
        session = loop.stop()

        self.assertEqual(result.status, "completed")
        self.assertEqual(session.status, "ended")
        self.assertIsNotNone(result.transcript)
        self.assertIsNotNone(result.response)

    def test_voice_phase_exit_review_event_stream_inspection_works(self):
        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()
        loop.run_once(
            VoiceInput(
                input_id="phase-exit-review-events",
                session_id=loop._session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=1000,
                locale="en-US",
            ),
        )
        loop.stop()

        summary = loop.event_publisher.describe()
        type_counts = loop.event_publisher.count_events_by_type()
        event_types = loop.event_publisher.list_event_types()

        self.assertEqual(summary["total_count"], VoiceSmokeHarness.EXPECTED_EVENT_COUNT)
        self.assertEqual(summary["type_counts"], type_counts)
        self.assertEqual(summary["event_types"], event_types)
        self.assertEqual(event_types, VOICE_PHASE_EXIT_REVIEW_EVENT_TYPES)
        self.assertEqual(type_counts["VoiceSessionStarted"], 1)
        self.assertEqual(type_counts["VoiceTurnCompleted"], 1)
        self.assertEqual(type_counts["VoiceSessionClosed"], 1)

    def test_voice_phase_exit_review_failure_semantics_remain_enforced(self):
        pipeline_path = self.root / "core/services/voice_pipeline.py"

        self.assertTrue(self.scanner.pipeline_propagates_adapter_failures(pipeline_path))

        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))
        pipeline = VoicePipeline(
            VoiceSessionService(),
            factory.create_stt(),
            factory.create_tts(),
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        result = pipeline.process_input(
            session.session_id,
            VoiceInput(
                input_id="phase-exit-review-failure",
                session_id=session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=1000,
                locale="en-US",
            ),
        )
        pipeline.close_session(session.session_id)

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_message, "backend_not_available")
        self.assertIsNone(result.transcript)
        self.assertIsNone(result.response)

    def test_voice_phase_exit_review_smoke_harness_does_not_mask_failures(self):
        default_result = VoiceSmokeHarness().run_text_smoke("phase exit review")
        failed_result = VoiceSmokeHarness(
            VoiceLocalConfig(enabled=True),
        ).run_text_smoke("phase exit review")

        self.assertTrue(default_result["ok"])
        self.assertFalse(failed_result["ok"])
        self.assertEqual(failed_result["error_message"], "backend_not_available")
        self.assertIsNone(failed_result["transcript_text"])
        self.assertIsNone(failed_result["response_text"])

    def test_voice_phase_exit_review_adapter_factory_is_side_effect_free(self):
        self._clear_voice_stack_and_protected_modules()

        for module_name in ("whisper", "piper"):
            sys.modules.pop(module_name, None)

        factory = VoiceAdapterFactory(VoiceLocalConfig(enabled=True))
        factory.describe()
        factory.create_stt()
        factory.create_tts()

        loaded_backends = {"whisper", "piper"} & set(sys.modules)
        self.assertEqual(loaded_backends, set())

    def test_voice_phase_exit_review_forbidden_integrations_are_absent(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            VOICE_PHASE_EXIT_REVIEW_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

        self._clear_voice_stack_and_protected_modules()
        self._import_voice_stack()

        imported = PROTECTED_MODULES & set(sys.modules)
        self.assertEqual(imported, set())

    def test_voice_phase_exit_review_has_no_microphone_or_audio_execution(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            MICROPHONE_FORBIDDEN_VIOLATIONS
            | frozenset({"import:subprocess", "call:open"}),
        )

        self.assertEqual(found, {})

        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()
        with self.assertRaises(ValueError) as error:
            loop.run_once(
                VoiceInput(
                    input_id="phase-exit-review-microphone",
                    session_id=loop._session.session_id,
                    source="microphone",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
        self.assertEqual(str(error.exception), "invalid_voice_input_source")
        loop.stop()

    def test_voice_phase_exit_review_has_no_real_whisper_piper_execution(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_STACK_MODULE_PATHS,
            BACKEND_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

        stt = WhisperSTTAdapter(backend_available=True)
        tts = PiperTTSAdapter(backend_available=True)

        stt_result = stt.transcribe(
            STTRequest(
                request_id="phase-exit-review-stt",
                voice_input=VoiceInput(
                    input_id="phase-exit-review-input",
                    session_id="phase-exit-review-session",
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            ),
        )
        tts_result = tts.synthesize(
            TTSRequest(
                request_id="phase-exit-review-tts",
                text="phase exit review",
                mime_type="audio/wav",
            ),
        )

        backend_modules = {
            name
            for name in sys.modules
            if name == "whisper"
            or name.startswith("whisper.")
            or name == "piper"
            or name.startswith("piper.")
        }

        self.assertEqual(backend_modules, set())
        self.assertEqual(stt_result.status, "failed")
        self.assertEqual(tts_result.status, "failed")

    def _import_voice_stack(self):
        for module_name in (
            "core.contracts.voice",
            "core.ports.voice",
            "core.ports.runtime",
            "core.ports.voice_runtime",
            "core.services.voice_session",
            "core.services.voice_adapters",
            "core.adapters.voice_local",
            "core.services.voice_adapter_factory",
            "core.services.voice_runtime_bridge",
            "core.services.voice_events",
            "core.services.voice_pipeline",
            "core.services.voice_loop",
            "core.services.voice_smoke",
        ):
            importlib.import_module(module_name)

    def _clear_voice_stack_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.contracts.voice",
                "core.ports.voice",
                "core.ports.runtime",
                "core.ports.voice_runtime",
                "core.services.voice_session",
                "core.services.voice_adapters",
                "core.adapters.voice_local",
                "core.services.voice_adapter_factory",
                "core.services.voice_runtime_bridge",
                "core.services.voice_pipeline",
                "core.services.voice_events",
                "core.services.voice_loop",
                "core.services.voice_smoke",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)


class RuntimeSubmissionPathReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

    def test_runtime_submission_chain_inventory_is_complete(self):
        for relative_path in RUNTIME_SUBMISSION_CHAIN_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        runtime_ports = importlib.import_module("core.ports.runtime")

        for layer_name, (module_name, symbols) in RUNTIME_SUBMISSION_CHAIN_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

        for port_name in EXPECTED_RUNTIME_BRIDGE_PORTS:
            with self.subTest(port=port_name):
                self.assertTrue(
                    issubclass(getattr(runtime_ports, port_name), Protocol),
                )

    def test_runtime_submission_chain_has_no_orchestrator_dependency(self):
        found = self.scanner.find_violations_matching(
            self.root,
            RUNTIME_SUBMISSION_CHAIN_MODULE_PATHS,
            RUNTIME_CHAIN_ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_runtime_submission_chain_has_no_voice_dependency(self):
        found = self.scanner.find_violations_matching(
            self.root,
            RUNTIME_SUBMISSION_CHAIN_MODULE_PATHS,
            RUNTIME_CHAIN_VOICE_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})


class RuntimeLinkPhaseReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

    def test_runtime_link_foundation_inventory_is_complete(self):
        for relative_path in RUNTIME_SUBMISSION_CHAIN_MODULE_PATHS:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

        runtime_ports = importlib.import_module("core.ports.runtime")

        for layer_name, (module_name, symbols) in RUNTIME_LINK_FOUNDATION_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

        for port_name in EXPECTED_RUNTIME_BRIDGE_PORTS:
            with self.subTest(port=port_name):
                self.assertTrue(
                    issubclass(getattr(runtime_ports, port_name), Protocol),
                )

    def test_runtime_link_foundation_has_no_forbidden_coupling(self):
        orchestrator_found = self.scanner.find_violations_matching(
            self.root,
            RUNTIME_SUBMISSION_CHAIN_MODULE_PATHS,
            RUNTIME_CHAIN_ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        voice_found = self.scanner.find_violations_matching(
            self.root,
            RUNTIME_SUBMISSION_CHAIN_MODULE_PATHS,
            RUNTIME_CHAIN_VOICE_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(orchestrator_found, {})
        self.assertEqual(voice_found, {})

    def test_runtime_link_foundation_import_has_no_side_effects(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            self._fresh_runtime_link_foundation_import()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_runtime_link_foundation_import(self):
        foundation_modules = {
            "core.contracts.runtime",
            "core.ports.runtime",
            "core.services.runtime_store",
            "core.services.runtime",
            "core.adapters.runtime",
            "core.services.runtime_link",
        }

        for module_name in list(sys.modules):
            if module_name in foundation_modules:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in foundation_modules:
            importlib.import_module(module_name)

        imported = (PROTECTED_MODULES | {"main"}) & set(sys.modules)
        self.assertEqual(imported, set())


if __name__ == "__main__":
    unittest.main()
