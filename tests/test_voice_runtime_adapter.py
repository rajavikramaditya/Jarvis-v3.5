import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.voice_runtime import NullVoiceRuntimeBridgeAdapter
from core.contracts.voice import (
    BRIDGE_NOT_AVAILABLE,
    VoiceRuntimeContext,
    VoiceRuntimeInspectionRequest,
    VoiceRuntimeRequest,
)
from core.ports.voice_runtime import VoiceRuntimeBridgePort
from core.services.voice_runtime_bridge import VoiceRuntimeBridge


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

RUNTIME_MODULES = {
    "core.services.runtime",
    "core.services.runtime_store",
}


class VoiceRuntimeAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = NullVoiceRuntimeBridgeAdapter()
        self.bridge = VoiceRuntimeBridge()

    def test_adapter_satisfies_voice_runtime_bridge_port(self):
        self.assertIsInstance(self.adapter, VoiceRuntimeBridgePort)

    def test_submit_returns_fail_closed_response(self):
        request = VoiceRuntimeRequest(
            request_id="adapter-request-1",
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="schedule a reminder",
        )

        response = self.adapter.submit(request)

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)
        self.assertEqual(response.error_message, BRIDGE_NOT_AVAILABLE)

    def test_submit_context_returns_fail_closed_response(self):
        context = VoiceRuntimeContext(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello jarvis",
        )

        response = self.adapter.submit_context(context)

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)

    def test_inspect_returns_fail_closed_response(self):
        response = self.adapter.inspect("run-1")

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)
        self.assertEqual(response.run_id, "run-1")

    def test_inspect_request_returns_fail_closed_response(self):
        request = VoiceRuntimeInspectionRequest(
            inspection_id="inspection-request-1",
            run_id="run-1",
            session_id="session-1",
        )

        response = self.adapter.inspect_request(request)

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)
        self.assertEqual(response.inspection_id, "inspection-request-1")

    def test_adapter_outputs_match_bridge_foundation(self):
        request = VoiceRuntimeRequest(
            request_id="adapter-request-1",
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello jarvis",
            created_at="2026-06-07T10:00:00+00:00",
        )
        context = VoiceRuntimeContext(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello jarvis",
        )
        inspection_request = VoiceRuntimeInspectionRequest(
            inspection_id="inspection-request-1",
            run_id="run-1",
            created_at="2026-06-07T10:00:00+00:00",
        )

        self.assertEqual(
            self.adapter.submit(request).to_dict(),
            self.bridge.submit(request).to_dict(),
        )
        self.assertEqual(
            self.adapter.submit_context(context).to_dict(),
            self.bridge.submit_context(context).to_dict(),
        )
        self.assertEqual(
            self.adapter.inspect("run-1").to_dict(),
            self.bridge.inspect("run-1").to_dict(),
        )
        self.assertEqual(
            self.adapter.inspect_request(inspection_request).to_dict(),
            self.bridge.inspect_request(inspection_request).to_dict(),
        )

    def test_adapter_outputs_are_deterministic(self):
        request = VoiceRuntimeRequest(
            request_id="adapter-request-1",
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello jarvis",
        )

        first = self.adapter.submit(request)
        second = self.adapter.submit(request)

        self.assertEqual(first.to_dict(), second.to_dict())

    def test_describe_is_stable(self):
        first = self.adapter.describe()
        second = self.adapter.describe()

        self.assertEqual(first, second)
        self.assertEqual(first["availability"], "not_available")
        self.assertEqual(first["mode"], "fail_closed")
        self.assertTrue(first["fail_closed"])
        self.assertEqual(
            first["operations"],
            ["submit", "submit_context", "inspect", "inspect_request"],
        )

    def test_importing_voice_runtime_adapter_does_not_import_protected_modules(self):
        self._fresh_voice_runtime_adapter_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_voice_runtime_adapter_does_not_import_runtime_modules(self):
        self._fresh_voice_runtime_adapter_import()

        imported = RUNTIME_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_runtime_adapter_has_no_forbidden_imports(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "core/adapters/voice_runtime.py").read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("ai.reasoning_engine", source)
        self.assertNotIn("import main", source)

    def test_constructing_voice_runtime_adapter_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            NullVoiceRuntimeBridgeAdapter()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_runtime_adapter_import(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.adapters.voice_runtime",
                "core.services.voice_runtime_bridge",
                "core.ports.voice_runtime",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES | RUNTIME_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.adapters.voice_runtime")


if __name__ == "__main__":
    unittest.main()
