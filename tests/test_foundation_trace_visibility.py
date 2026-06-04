import tempfile
import unittest
from pathlib import Path

from core.foundation.trace_recorder import TraceRecorder


class FoundationTraceVisibilityTests(unittest.TestCase):
    def test_record_creates_visible_trace_entry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "traces.jsonl"
            recorder = TraceRecorder(path)

            trace = recorder.record(
                component="foundation",
                event_type="packet_persisted",
                metadata={"packet_id": "packet-1"},
            )

            self.assertTrue(path.exists())
            self.assertTrue(trace["trace_id"])
            self.assertEqual(trace["component"], "foundation")
            self.assertEqual(trace["event_type"], "packet_persisted")
            self.assertEqual(trace["severity"], "info")
            self.assertEqual(trace["metadata"]["packet_id"], "packet-1")
            self.assertTrue(trace["timestamp"])

    def test_read_all_returns_trace_entry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "traces.jsonl"
            recorder = TraceRecorder(path)
            trace = recorder.record(
                component="adapter",
                event_type="invoked",
                severity="debug",
                metadata={"operation": "exists"},
            )

            [restored] = recorder.read_all()

            self.assertEqual(restored["trace_id"], trace["trace_id"])
            self.assertEqual(restored["component"], "adapter")
            self.assertEqual(restored["event_type"], "invoked")
            self.assertEqual(restored["severity"], "debug")
            self.assertEqual(restored["metadata"], {"operation": "exists"})

    def test_invalid_severity_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "traces.jsonl"
            recorder = TraceRecorder(path)

            with self.assertRaises(ValueError):
                recorder.record(
                    component="foundation",
                    event_type="bad_severity",
                    severity="notice",
                    metadata={},
                )

            self.assertFalse(path.exists())

    def test_read_all_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "missing.jsonl"

            self.assertEqual(TraceRecorder(path).read_all(), [])


if __name__ == "__main__":
    unittest.main()
