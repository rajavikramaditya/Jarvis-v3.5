import tempfile
import unittest
from pathlib import Path

from core.services.memory_audit import MemoryAuditLog


class MemoryAuditLogTests(unittest.TestCase):
    def test_append_and_list_entries_work_in_memory(self):
        audit = MemoryAuditLog()

        entry = audit.append({"query": {"query_text": "engine"}, "result_count": 1})

        self.assertEqual(entry["result_count"], 1)
        self.assertEqual(audit.list_entries(), [entry])

    def test_entries_survive_new_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory_audit.jsonl"
            audit = MemoryAuditLog(path)

            audit.append(
                {
                    "query": {"query_text": "engine"},
                    "result_count": 1,
                    "timestamp": "2026-01-01T00:00:00+00:00",
                }
            )

            restored = MemoryAuditLog(path)

            self.assertEqual(restored.list_entries()[0]["result_count"], 1)

    def test_constructor_creates_no_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory_audit.jsonl"

            MemoryAuditLog(path)

            self.assertFalse(path.exists())

    def test_invalid_entry_rejected(self):
        audit = MemoryAuditLog()

        with self.assertRaises(ValueError) as error:
            audit.append(object())

        self.assertEqual(str(error.exception), "entry_must_be_dict")


if __name__ == "__main__":
    unittest.main()
