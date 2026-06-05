import tempfile
import unittest
from pathlib import Path

from core.services.tool_call_ledger import ToolCallLedger


class ToolCallLedgerTests(unittest.TestCase):
    def test_record_get_exists_work(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ledger = ToolCallLedger(Path(temp_dir) / "tool_calls.json")
            result = {"status": "dry_run", "allowed": True}

            recorded = ledger.record("call-1", result)

            self.assertEqual(recorded, result)
            self.assertTrue(ledger.exists("call-1"))
            self.assertEqual(ledger.get("call-1"), result)

    def test_missing_call_returns_none_and_false(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ledger = ToolCallLedger(Path(temp_dir) / "tool_calls.json")

            self.assertFalse(ledger.exists("missing"))
            self.assertIsNone(ledger.get("missing"))

    def test_repeated_record_returns_original_result(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ledger = ToolCallLedger(Path(temp_dir) / "tool_calls.json")

            first = ledger.record("call-1", {"status": "blocked", "reason": "first"})
            second = ledger.record("call-1", {"status": "dry_run", "reason": "second"})

            self.assertEqual(first, {"status": "blocked", "reason": "first"})
            self.assertEqual(second, first)
            self.assertEqual(ledger.get("call-1"), first)

    def test_records_survive_new_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tool_calls.json"

            ToolCallLedger(path).record("call-1", {"status": "dry_run"})

            self.assertEqual(
                ToolCallLedger(path).get("call-1"),
                {"status": "dry_run"},
            )

    def test_constructing_ledger_creates_no_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "tool_calls.json"

            ToolCallLedger(path)

            self.assertFalse(path.exists())

    def test_invalid_call_id_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ledger = ToolCallLedger(Path(temp_dir) / "tool_calls.json")

            with self.assertRaises(ValueError) as error:
                ledger.record("", {"status": "dry_run"})

            self.assertEqual(str(error.exception), "invalid_call_id")

    def test_invalid_result_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ledger = ToolCallLedger(Path(temp_dir) / "tool_calls.json")

            with self.assertRaises(ValueError) as error:
                ledger.record("call-1", object())

            self.assertEqual(str(error.exception), "result_must_be_dict")


if __name__ == "__main__":
    unittest.main()
