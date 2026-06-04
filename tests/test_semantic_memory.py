import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from core.semantic_memory import SemanticMemory


class SemanticMemoryBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "semantic_memory.db")
        self.memory = SemanticMemory(db_path=self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_example_succeeds(self):
        packet = self.memory.save_example(
            raw_text="Turn on the living room lights",
            semantic_intent="control_lights",
            query_type="command",
            domain="home",
            confidence=0.82,
            source="test",
            metadata={"room": "living room"},
        )

        self.assertTrue(packet["success"])
        self.assertEqual(packet["data"]["operation"], "created")
        self.assertTrue(packet["data"]["id"])

    def test_duplicate_normalized_text_updates_existing_row_safely(self):
        first = self.memory.save_example(
            raw_text="Play some music",
            normalized_text="play some music",
            semantic_intent="play_music",
            confidence=0.4,
        )
        second = self.memory.save_example(
            raw_text="PLAY SOME MUSIC",
            normalized_text="play some music",
            semantic_intent="play_audio",
            confidence=0.9,
        )

        self.assertTrue(second["success"])
        self.assertEqual(second["data"]["operation"], "updated")
        self.assertEqual(first["data"]["id"], second["data"]["id"])

        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM semantic_examples")
            count = cursor.fetchone()[0]
            cursor.execute(
                """
                SELECT raw_text, semantic_intent, confidence
                FROM semantic_examples
                WHERE id=?
                """,
                (first["data"]["id"],),
            )
            row = cursor.fetchone()

        self.assertEqual(count, 1)
        self.assertEqual(row[0], "PLAY SOME MUSIC")
        self.assertEqual(row[1], "play_audio")
        self.assertEqual(row[2], 0.9)

    def test_search_similar_returns_relevant_example(self):
        relevant = self.memory.save_example(
            raw_text="Open the downloads folder",
            semantic_intent="open_folder",
            query_type="command",
            domain="files",
            confidence=0.8,
        )
        self.memory.save_example(
            raw_text="What is the weather today",
            semantic_intent="weather_lookup",
            query_type="question",
            domain="weather",
            confidence=0.8,
        )

        packet = self.memory.search_similar("open my downloads", limit=1)

        self.assertTrue(packet["success"])
        self.assertEqual(len(packet["data"]["results"]), 1)
        self.assertEqual(packet["data"]["results"][0]["id"], relevant["data"]["id"])

    def test_mark_verified_changes_verified_state(self):
        saved = self.memory.save_example(
            raw_text="Set an alarm",
            semantic_intent="set_alarm",
        )

        packet = self.memory.mark_verified(saved["data"]["id"])
        result = self.memory.search_similar("set alarm")["data"]["results"][0]

        self.assertTrue(packet["success"])
        self.assertTrue(result["verified"])

    def test_mark_rejected_changes_rejected_state(self):
        saved = self.memory.save_example(
            raw_text="Delete the draft",
            semantic_intent="delete_file",
        )

        packet = self.memory.mark_rejected(saved["data"]["id"])

        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT rejected FROM semantic_examples WHERE id=?",
                (saved["data"]["id"],),
            )
            rejected = cursor.fetchone()[0]

        self.assertTrue(packet["success"])
        self.assertEqual(rejected, 1)

    def test_rejected_examples_are_not_returned_by_default(self):
        saved = self.memory.save_example(
            raw_text="Summarize this article",
            semantic_intent="summarize_text",
            confidence=0.9,
        )
        self.memory.mark_rejected(saved["data"]["id"])

        default_packet = self.memory.search_similar("summarize article")
        included_packet = self.memory.search_similar(
            "summarize article",
            include_rejected=True,
        )

        self.assertEqual(default_packet["data"]["results"], [])
        self.assertEqual(len(included_packet["data"]["results"]), 1)
        self.assertTrue(included_packet["data"]["results"][0]["rejected"])


if __name__ == "__main__":
    unittest.main()
