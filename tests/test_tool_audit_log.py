import tempfile
import unittest
from pathlib import Path

from core.services.tool_audit_log import ToolAuditLog


class ToolAuditLogTests(unittest.TestCase):
    def test_append_and_read_works(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tool_audit.jsonl"
            audit_log = ToolAuditLog(path)
            first = {"action_id": "action-1", "status": "dry_run"}
            second = {"action_id": "action-2", "status": "blocked"}

            self.assertEqual(audit_log.append(first), first)
            self.assertEqual(audit_log.append(second), second)

            self.assertEqual(audit_log.read_all(), [first, second])

    def test_read_all_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            audit_log = ToolAuditLog(Path(temp_dir) / "missing.jsonl")

            self.assertEqual(audit_log.read_all(), [])

    def test_append_rejects_invalid_entry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            audit_log = ToolAuditLog(Path(temp_dir) / "tool_audit.jsonl")

            with self.assertRaises(ValueError) as error:
                audit_log.append(object())

            self.assertEqual(str(error.exception), "entry_must_be_dict")

    def test_constructing_audit_log_creates_no_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tool_audit.jsonl"

            ToolAuditLog(path)

            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
