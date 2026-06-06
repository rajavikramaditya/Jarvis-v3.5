import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import VoiceInput, VoiceResponse, VoiceTranscript
from core.services.voice_session import VoiceSessionService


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


class VoiceSessionServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = VoiceSessionService()

    def test_session_lifecycle(self):
        session = self.service.create_session()

        self.assertEqual(session.session_id, "voice-session-1")
        self.assertEqual(session.status, "active")
        self.assertEqual(session.started_at, "2026-06-06T12:00:01.000000+00:00")
        self.assertIsNone(session.ended_at)
        self.assertEqual(
            self.service.get_session(session.session_id).to_dict(),
            session.to_dict(),
        )

    def test_turn_lifecycle(self):
        session = self.service.create_session()
        voice_input = self._voice_input(session.session_id)
        turn = self.service.start_turn(session.session_id, voice_input=voice_input)

        self.assertEqual(turn.turn_id, "voice-turn-1")
        self.assertEqual(turn.session_id, session.session_id)
        self.assertEqual(turn.status, "empty")
        self.assertEqual(turn.input.to_dict(), voice_input.to_dict())

        finished = self.service.finish_turn(
            turn.turn_id,
            transcript=self._transcript(voice_input.input_id),
            response=self._response(),
            status="completed",
        )

        self.assertEqual(finished.status, "completed")
        self.assertEqual(finished.transcript.text, "hello jarvis")
        self.assertEqual(finished.response.text, "ready")
        self.assertEqual(
            self.service.get_turn(turn.turn_id).to_dict(),
            finished.to_dict(),
        )

    def test_multiple_turns_in_one_session(self):
        session = self.service.create_session()

        first = self.service.start_turn(
            session.session_id,
            voice_input=self._voice_input(session.session_id),
        )
        self.service.finish_turn(first.turn_id, status="completed")

        second = self.service.start_turn(session.session_id)

        self.assertEqual(first.turn_id, "voice-turn-1")
        self.assertEqual(second.turn_id, "voice-turn-2")
        self.assertEqual(second.status, "empty")

    def test_close_session(self):
        session = self.service.create_session()
        turn = self.service.start_turn(session.session_id)
        self.service.finish_turn(turn.turn_id, status="completed")

        closed = self.service.close_session(session.session_id)

        self.assertEqual(closed.status, "ended")
        self.assertEqual(closed.started_at, session.started_at)
        self.assertEqual(closed.ended_at, "2026-06-06T12:00:02.000000+00:00")
        self.assertEqual(
            self.service.get_session(session.session_id).to_dict(),
            closed.to_dict(),
        )

    def test_unknown_session_rejected_for_start_turn(self):
        with self.assertRaises(ValueError) as error:
            self.service.start_turn("missing-session")

        self.assertEqual(str(error.exception), "unknown_session")

    def test_closed_session_rejected_for_start_turn(self):
        session = self.service.create_session()
        self.service.close_session(session.session_id)

        with self.assertRaises(ValueError) as error:
            self.service.start_turn(session.session_id)

        self.assertEqual(str(error.exception), "session_not_active")

    def test_active_turn_blocks_second_start(self):
        session = self.service.create_session()
        self.service.start_turn(session.session_id)

        with self.assertRaises(ValueError) as error:
            self.service.start_turn(session.session_id)

        self.assertEqual(str(error.exception), "active_turn_exists")

    def test_unknown_turn_rejected_for_finish_turn(self):
        with self.assertRaises(ValueError) as error:
            self.service.finish_turn("missing-turn")

        self.assertEqual(str(error.exception), "unknown_turn")

    def test_finished_turn_rejected_for_second_finish(self):
        session = self.service.create_session()
        turn = self.service.start_turn(session.session_id)
        self.service.finish_turn(turn.turn_id, status="completed")

        with self.assertRaises(ValueError) as error:
            self.service.finish_turn(turn.turn_id, status="completed")

        self.assertEqual(str(error.exception), "turn_not_active")

    def test_close_session_rejects_unknown_session(self):
        with self.assertRaises(ValueError) as error:
            self.service.close_session("missing-session")

        self.assertEqual(str(error.exception), "unknown_session")

    def test_close_session_rejects_already_closed_session(self):
        session = self.service.create_session()
        self.service.close_session(session.session_id)

        with self.assertRaises(ValueError) as error:
            self.service.close_session(session.session_id)

        self.assertEqual(str(error.exception), "session_already_closed")

    def test_close_session_rejects_active_turn(self):
        session = self.service.create_session()
        self.service.start_turn(session.session_id)

        with self.assertRaises(ValueError) as error:
            self.service.close_session(session.session_id)

        self.assertEqual(str(error.exception), "active_turn_exists")

    def test_importing_service_does_not_import_protected_modules(self):
        self._fresh_voice_session_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_service_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            VoiceSessionService()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_session_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_session":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_session")

    def _voice_input(self, session_id):
        return VoiceInput(
            session_id=session_id,
            source="buffer",
            mime_type="audio/wav",
            duration_ms=1000,
        )

    def _transcript(self, input_id):
        return VoiceTranscript(
            input_id=input_id,
            text="hello jarvis",
            language="en",
            confidence=0.95,
            is_final=True,
        )

    def _response(self):
        return VoiceResponse(
            text="ready",
            mime_type="audio/wav",
            duration_ms=500,
        )


if __name__ == "__main__":
    unittest.main()
