import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import (
    VoiceResponseReady,
    VoiceSessionClosed,
    VoiceSessionStarted,
    VoiceTranscriptReady,
    VoiceTurnCompleted,
    VoiceTurnStarted,
)
from core.services.voice_events import VoiceEventPublisher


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


class VoiceEventPublisherTests(unittest.TestCase):
    def setUp(self):
        self.publisher = VoiceEventPublisher()

    def test_publish_event(self):
        event = VoiceSessionStarted(
            event_id="event-1",
            session_id="session-1",
            created_at="2026-06-06T12:00:00+00:00",
        )

        published = self.publisher.publish(event)

        self.assertEqual(published.to_dict(), event.to_dict())
        self.assertEqual(self.publisher.list_events(), [event])

    def test_publish_preserves_order(self):
        first = VoiceSessionStarted(
            event_id="event-1",
            session_id="session-1",
            created_at="2026-06-06T12:00:00+00:00",
        )
        second = VoiceTurnStarted(
            event_id="event-2",
            session_id="session-1",
            turn_id="turn-1",
            created_at="2026-06-06T12:00:01+00:00",
        )
        third = VoiceSessionClosed(
            event_id="event-3",
            session_id="session-1",
            created_at="2026-06-06T12:00:02+00:00",
        )

        self.publisher.publish(first)
        self.publisher.publish(second)
        self.publisher.publish(third)

        self.assertEqual(
            [event.to_dict() for event in self.publisher.list_events()],
            [first.to_dict(), second.to_dict(), third.to_dict()],
        )

    def test_clear_events(self):
        self.publisher.publish(
            VoiceSessionStarted(
                event_id="event-1",
                session_id="session-1",
                created_at="2026-06-06T12:00:00+00:00",
            ),
        )

        self.publisher.clear()

        self.assertEqual(self.publisher.list_events(), [])

    def test_multiple_event_types(self):
        events = [
            VoiceSessionStarted(
                event_id="event-1",
                session_id="session-1",
                created_at="2026-06-06T12:00:00+00:00",
            ),
            VoiceTurnStarted(
                event_id="event-2",
                session_id="session-1",
                turn_id="turn-1",
                created_at="2026-06-06T12:00:01+00:00",
            ),
            VoiceTranscriptReady(
                event_id="event-3",
                session_id="session-1",
                turn_id="turn-1",
                transcript_id="transcript-1",
                created_at="2026-06-06T12:00:02+00:00",
            ),
            VoiceResponseReady(
                event_id="event-4",
                session_id="session-1",
                turn_id="turn-1",
                response_id="response-1",
                created_at="2026-06-06T12:00:03+00:00",
            ),
            VoiceTurnCompleted(
                event_id="event-5",
                session_id="session-1",
                turn_id="turn-1",
                status="completed",
                created_at="2026-06-06T12:00:04+00:00",
            ),
            VoiceSessionClosed(
                event_id="event-6",
                session_id="session-1",
                created_at="2026-06-06T12:00:05+00:00",
            ),
        ]

        for event in events:
            self.publisher.publish(event)

        self.assertEqual(len(self.publisher.list_events()), 6)
        self.assertEqual(
            [event.event_id for event in self.publisher.list_events()],
            [event.event_id for event in events],
        )

    def test_list_events_returns_copy(self):
        event = VoiceSessionStarted(
            event_id="event-1",
            session_id="session-1",
            created_at="2026-06-06T12:00:00+00:00",
        )
        self.publisher.publish(event)

        listed = self.publisher.list_events()
        listed.clear()

        self.assertEqual(self.publisher.list_events(), [event])

    def test_publish_rejects_invalid_event(self):
        with self.assertRaises(ValueError) as error:
            self.publisher.publish({"event_id": "bad"})

        self.assertEqual(str(error.exception), "event_must_be_voice_event")

    def test_importing_voice_events_does_not_import_protected_modules(self):
        self._fresh_voice_events_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_event_publisher_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            VoiceEventPublisher()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_empty_publisher_summary_is_deterministic(self):
        self.assertEqual(
            self.publisher.describe(),
            {
                "total_count": 0,
                "type_counts": {
                    "VoiceSessionStarted": 0,
                    "VoiceTurnStarted": 0,
                    "VoiceTranscriptReady": 0,
                    "VoiceResponseReady": 0,
                    "VoiceTurnCompleted": 0,
                    "VoiceSessionClosed": 0,
                },
                "event_types": [],
            },
        )
        self.assertEqual(self.publisher.count_events_by_type()["VoiceSessionStarted"], 0)
        self.assertEqual(self.publisher.list_event_types(), [])

    def test_count_events_by_type_is_stable(self):
        self.publisher.publish(
            VoiceSessionStarted(
                event_id="event-1",
                session_id="session-1",
                created_at="2026-06-06T12:00:00+00:00",
            ),
        )
        self.publisher.publish(
            VoiceTurnStarted(
                event_id="event-2",
                session_id="session-1",
                turn_id="turn-1",
                created_at="2026-06-06T12:00:01+00:00",
            ),
        )
        self.publisher.publish(
            VoiceTurnStarted(
                event_id="event-3",
                session_id="session-1",
                turn_id="turn-2",
                created_at="2026-06-06T12:00:02+00:00",
            ),
        )
        self.publisher.publish(
            VoiceSessionClosed(
                event_id="event-4",
                session_id="session-1",
                created_at="2026-06-06T12:00:03+00:00",
            ),
        )

        first = self.publisher.count_events_by_type()
        second = self.publisher.count_events_by_type()

        self.assertEqual(first, second)
        self.assertEqual(
            first,
            {
                "VoiceSessionStarted": 1,
                "VoiceTurnStarted": 2,
                "VoiceTranscriptReady": 0,
                "VoiceResponseReady": 0,
                "VoiceTurnCompleted": 0,
                "VoiceSessionClosed": 1,
            },
        )

    def test_list_event_types_preserves_publish_order(self):
        self.publisher.publish(
            VoiceSessionStarted(
                event_id="event-1",
                session_id="session-1",
                created_at="2026-06-06T12:00:00+00:00",
            ),
        )
        self.publisher.publish(
            VoiceTurnStarted(
                event_id="event-2",
                session_id="session-1",
                turn_id="turn-1",
                created_at="2026-06-06T12:00:01+00:00",
            ),
        )
        self.publisher.publish(
            VoiceTranscriptReady(
                event_id="event-3",
                session_id="session-1",
                turn_id="turn-1",
                transcript_id="transcript-1",
                created_at="2026-06-06T12:00:02+00:00",
            ),
        )

        first = self.publisher.list_event_types()
        second = self.publisher.list_event_types()

        self.assertEqual(first, second)
        self.assertEqual(
            first,
            [
                "VoiceSessionStarted",
                "VoiceTurnStarted",
                "VoiceTranscriptReady",
            ],
        )

    def test_describe_matches_count_and_type_listing(self):
        self.publisher.publish(
            VoiceSessionStarted(
                event_id="event-1",
                session_id="session-1",
                created_at="2026-06-06T12:00:00+00:00",
            ),
        )
        self.publisher.publish(
            VoiceTurnCompleted(
                event_id="event-2",
                session_id="session-1",
                turn_id="turn-1",
                status="completed",
                created_at="2026-06-06T12:00:01+00:00",
            ),
        )

        summary = self.publisher.describe()

        self.assertEqual(summary["total_count"], 2)
        self.assertEqual(summary["type_counts"], self.publisher.count_events_by_type())
        self.assertEqual(summary["event_types"], self.publisher.list_event_types())

    def test_inspection_helpers_do_not_mutate_event_stream(self):
        event = VoiceSessionStarted(
            event_id="event-1",
            session_id="session-1",
            created_at="2026-06-06T12:00:00+00:00",
        )
        self.publisher.publish(event)
        before = self.publisher.list_events()

        self.publisher.describe()
        self.publisher.count_events_by_type()
        self.publisher.list_event_types()

        self.assertEqual(self.publisher.list_events(), before)

    def _fresh_voice_events_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_events":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_events")


if __name__ == "__main__":
    unittest.main()
