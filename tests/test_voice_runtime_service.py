# =========================================================
# FILE: tests/test_voice_runtime_service.py
# JARVIS v3.5 - VOICE RUNTIME SERVICE (Phase 16)
# =========================================================

import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import VoiceInput, VoiceRuntimeContext, VoiceRuntimeRequest
from core.services.runtime_outcome_harness import AUTHORITATIVE_ENTRY
from core.services.voice_adapters import (
    FakeSpeechToTextAdapter,
    FakeTextToSpeechAdapter,
)
from core.services.voice_goal_parser import parse_voice_goal
from core.services.voice_runtime_bridge import VoiceRuntimeBridge
from core.services.voice_runtime_service import VoiceRuntimeService


class VoiceGoalParserTests(unittest.TestCase):
    def test_parse_simple_transcript(self):
        goal = parse_voice_goal("read_file sample.txt")
        self.assertEqual(goal, {"goal": "read_file", "path": "sample.txt"})

    def test_parse_structured_transcript(self):
        goal = parse_voice_goal("goal:read_file path:sample.txt")
        self.assertEqual(goal, {"goal": "read_file", "path": "sample.txt"})


class FakeAdapterTests(unittest.TestCase):
    def test_fake_stt_uses_metadata_transcript(self):
        import importlib
        import sys

        for module_name in ("core.contracts.voice", "core.services.voice_adapters"):
            sys.modules.pop(module_name, None)

        voice = importlib.import_module("core.contracts.voice")
        voice_adapters = importlib.import_module("core.services.voice_adapters")
        adapter = voice_adapters.FakeSpeechToTextAdapter()
        result = adapter.transcribe(
            voice.STTRequest(
                request_id="req-1",
                voice_input=voice.VoiceInput(
                    input_id="input-1",
                    session_id="session-1",
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=100,
                    metadata={"transcript": "read_file sample.txt"},
                ),
            ),
        )

        self.assertEqual(result.status, "completed")
        self.assertEqual(result.transcript.text, "read_file sample.txt")


class VoiceRuntimeServiceTests(unittest.TestCase):
    def _ctx(self, tmp):
        base = Path(tmp) / "base"
        base.mkdir()
        (base / "sample.txt").write_text("hello", encoding="utf-8")
        return {
            "base_dir": str(base),
            "store_path": str(Path(tmp) / "store.json"),
            "memory_path": str(Path(tmp) / "memory.json"),
        }

    def test_spoken_input_creates_goal_and_reaches_authoritative_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._ctx(tmp)
            service = VoiceRuntimeService()
            session = service.start_session()
            voice_input = VoiceInput(
                input_id="input-1",
                session_id=session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=500,
                metadata={"transcript": "read_file sample.txt"},
            )

            result = service.process_voice_input(
                session_id=session.session_id,
                voice_input=voice_input,
                **paths,
            )

            self.assertEqual(result["authoritative_entry"], AUTHORITATIVE_ENTRY)
            self.assertTrue(result["completed"])
            self.assertTrue(result["verified"])
            self.assertIsNotNone(result["run_id"])
            self.assertIn("memory_ingest", result["lifecycle_stages"])
            self.assertIn("reflection", result["lifecycle_stages"])

    def test_spoken_summary_returned_via_tts_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._ctx(tmp)
            service = VoiceRuntimeService(
                tts_adapter=FakeTextToSpeechAdapter(),
            )
            session = service.start_session()
            result = service.submit_request(
                VoiceRuntimeRequest(
                    session_id=session.session_id,
                    turn_id="turn-1",
                    transcript_text="read_file sample.txt",
                    metadata=paths,
                ),
            )

            self.assertIn("Completed read_file sample.txt", result["summary_text"])
            self.assertEqual(result["tts_result"]["status"], "completed")
            self.assertIn(
                "Completed read_file sample.txt",
                result["tts_result"]["response"]["text"],
            )

    def test_approvals_remain_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._ctx(tmp)
            service = VoiceRuntimeService()
            session = service.start_session()
            result = service.submit_request(
                VoiceRuntimeRequest(
                    session_id=session.session_id,
                    turn_id="turn-1",
                    transcript_text="read_file sample.txt",
                    metadata=paths,
                ),
            )

            approvals = result["approvals"]
            self.assertTrue(approvals["visible"])
            self.assertIsNotNone(approvals["action_id"])
            self.assertIsNotNone(approvals["action_status"])
            self.assertEqual(approvals["risk_level"], "read")

    def test_voice_session_state_tracks_turn(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._ctx(tmp)
            service = VoiceRuntimeService()
            session = service.start_session()
            service.submit_request(
                VoiceRuntimeRequest(
                    session_id=session.session_id,
                    turn_id="turn-1",
                    transcript_text="read_file sample.txt",
                    metadata=paths,
                ),
            )

            closed = service.session_service.get_session(session.session_id)
            self.assertEqual(closed.status, "active")


class VoiceRuntimeBridgeWiredTests(unittest.TestCase):
    def test_wired_bridge_routes_to_authoritative_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            (base / "sample.txt").write_text("hello", encoding="utf-8")
            service = VoiceRuntimeService()
            session = service.start_session()
            bridge = VoiceRuntimeBridge(service)

            response = bridge.submit(
                VoiceRuntimeRequest(
                    session_id=session.session_id,
                    turn_id="turn-1",
                    transcript_text="read_file sample.txt",
                    metadata={
                        "base_dir": str(base),
                        "store_path": str(Path(tmp) / "store.json"),
                        "memory_path": str(Path(tmp) / "memory.json"),
                    },
                ),
            )

            self.assertEqual(response.status, "completed")
            self.assertEqual(response.availability, "available")
            self.assertIsNotNone(response.run_id)
            self.assertIn("Completed read_file", response.summary_text)
            self.assertTrue(response.metadata["approvals"]["visible"])

    def test_unwired_bridge_remains_fail_closed(self):
        bridge = VoiceRuntimeBridge()
        response = bridge.submit(
            VoiceRuntimeRequest(
                session_id="session-1",
                turn_id="turn-1",
                transcript_text="read_file sample.txt",
            ),
        )
        self.assertEqual(response.status, "blocked")

    def test_submit_context_uses_same_runtime_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            (base / "sample.txt").write_text("hello", encoding="utf-8")
            service = VoiceRuntimeService()
            session = service.start_session()
            bridge = VoiceRuntimeBridge(service)

            response = bridge.submit_context(
                VoiceRuntimeContext(
                    session_id=session.session_id,
                    turn_id="turn-1",
                    transcript_text="read_file sample.txt",
                    metadata={
                        "base_dir": str(base),
                        "store_path": str(Path(tmp) / "store.json"),
                        "memory_path": str(Path(tmp) / "memory.json"),
                    },
                ),
            )

            self.assertEqual(response.status, "completed")
            self.assertEqual(
                response.metadata["authoritative_entry"],
                AUTHORITATIVE_ENTRY,
            )


if __name__ == "__main__":
    unittest.main()
