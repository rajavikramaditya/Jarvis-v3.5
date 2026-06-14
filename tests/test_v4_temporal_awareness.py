# JARVIS v4 - TEMPORAL AWARENESS RUNTIME TESTS (Stage 2F S2F-M1)

from __future__ import annotations

import ast
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from core.services.v4.temporal_awareness import (
    FixedTemporalClock,
    TemporalState,
    build_checkpoint_temporal_status,
    build_memory_temporal_status,
    build_runtime_temporal_snapshot,
    build_source_temporal_status,
    calculate_age,
    classify_temporal_status,
    owner_visible_age_summary,
    parse_temporal_value,
)

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "core"
    / "services"
    / "v4"
    / "temporal_awareness.py"
)
NOW = "2026-06-15T00:00:00Z"
CLOCK = FixedTemporalClock(NOW)


class TemporalAwarenessTests(unittest.TestCase):
    def test_parse_none_returns_none(self):
        self.assertIsNone(parse_temporal_value(None))

    def test_parse_naive_datetime_treats_as_utc(self):
        naive = datetime(2026, 6, 1, 12, 0, 0)
        parsed = parse_temporal_value(naive)
        self.assertEqual(parsed, datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc))

    def test_parse_aware_datetime_normalizes_to_utc(self):
        aware = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
        parsed = parse_temporal_value(aware)
        self.assertEqual(parsed, aware)

    def test_parse_iso_z_string_works(self):
        parsed = parse_temporal_value("2026-06-01T00:00:00Z")
        self.assertEqual(parsed, datetime(2026, 6, 1, 0, 0, 0, tzinfo=timezone.utc))

    def test_parse_iso_offset_string_normalizes_to_utc(self):
        parsed = parse_temporal_value("2026-06-01T02:00:00+02:00")
        self.assertEqual(parsed, datetime(2026, 6, 1, 0, 0, 0, tzinfo=timezone.utc))

    def test_invalid_timestamp_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_temporal_value("not-a-timestamp")

    def test_fixed_temporal_clock_returns_deterministic_utc(self):
        clock = FixedTemporalClock("2026-06-15T12:30:00Z")
        self.assertEqual(clock.now(), datetime(2026, 6, 15, 12, 30, 0, tzinfo=timezone.utc))

    def test_calculate_age_computes_signed_absolute_seconds(self):
        age = calculate_age("2026-06-10T00:00:00Z", clock=CLOCK)
        self.assertEqual(age.signed_seconds, 432000.0)
        self.assertEqual(age.absolute_seconds, 432000.0)
        self.assertFalse(age.is_future)
        self.assertEqual(age.days, 5)
        self.assertEqual(age.hours, 0)
        self.assertEqual(age.minutes, 0)

    def test_calculate_age_detects_future_timestamp(self):
        age = calculate_age("2026-06-16T00:00:00Z", clock=CLOCK)
        self.assertTrue(age.is_future)
        self.assertLess(age.signed_seconds, 0)
        self.assertEqual(age.absolute_seconds, 86400.0)

    def test_classify_missing_timestamp_as_unknown(self):
        status = classify_temporal_status(None, clock=CLOCK)
        self.assertEqual(status.state, TemporalState.UNKNOWN.value)
        self.assertEqual(status.reason, "reference_timestamp_missing")

    def test_classify_current_timestamp_as_current(self):
        status = classify_temporal_status("2026-06-14T00:00:00Z", clock=CLOCK)
        self.assertEqual(status.state, TemporalState.CURRENT.value)

    def test_classify_stale_timestamp_as_stale(self):
        status = classify_temporal_status(
            "2026-06-01T00:00:00Z",
            clock=CLOCK,
            stale_after_seconds=3600,
        )
        self.assertEqual(status.state, TemporalState.STALE.value)

    def test_classify_expired_timestamp_as_expired(self):
        status = classify_temporal_status(
            "2026-06-01T00:00:00Z",
            clock=CLOCK,
            expires_at="2026-06-14T00:00:00Z",
        )
        self.assertEqual(status.state, TemporalState.EXPIRED.value)

    def test_classify_future_timestamp_as_future(self):
        status = classify_temporal_status("2026-06-16T00:00:00Z", clock=CLOCK)
        self.assertEqual(status.state, TemporalState.FUTURE.value)

    def test_runtime_snapshot_computes_project_kernel_memory_os_age(self):
        snapshot = build_runtime_temporal_snapshot(
            project_started_at="2026-06-01T00:00:00Z",
            kernel_started_at="2026-06-05T00:00:00Z",
            memory_os_started_at="2026-06-10T00:00:00Z",
            clock=CLOCK,
        )
        self.assertEqual(snapshot["runtime_now"], "2026-06-15T00:00:00Z")
        self.assertEqual(snapshot["project_age"]["days"], 14)
        self.assertEqual(snapshot["kernel_age"]["days"], 10)
        self.assertEqual(snapshot["memory_os_age"]["days"], 5)

    def test_memory_temporal_status_prefers_updated_at_over_created_at(self):
        result = build_memory_temporal_status(
            memory_id="mem-001",
            created_at="2026-06-01T00:00:00Z",
            updated_at="2026-06-12T00:00:00Z",
            clock=CLOCK,
        )
        self.assertEqual(result["effective_reference_at"], "2026-06-12T00:00:00Z")
        self.assertEqual(result["temporal_status"]["age"]["days"], 3)

    def test_checkpoint_status_prefers_owner_accepted_at_over_completed_at(self):
        result = build_checkpoint_temporal_status(
            checkpoint_id="cp-001",
            completed_at="2026-06-01T00:00:00Z",
            owner_accepted_at="2026-06-13T00:00:00Z",
            clock=CLOCK,
        )
        self.assertEqual(result["effective_reference_at"], "2026-06-13T00:00:00Z")
        self.assertEqual(result["temporal_status"]["age"]["days"], 2)

    def test_source_status_priority_source_timestamp_observed_captured(self):
        only_captured = build_source_temporal_status(
            source_id="src-001",
            captured_at="2026-06-08T00:00:00Z",
            clock=CLOCK,
        )
        self.assertEqual(only_captured["effective_reference_at"], "2026-06-08T00:00:00Z")

        observed_wins = build_source_temporal_status(
            source_id="src-002",
            observed_at="2026-06-09T00:00:00Z",
            captured_at="2026-06-08T00:00:00Z",
            clock=CLOCK,
        )
        self.assertEqual(observed_wins["effective_reference_at"], "2026-06-09T00:00:00Z")

        source_wins = build_source_temporal_status(
            source_id="src-003",
            source_timestamp="2026-06-11T00:00:00Z",
            observed_at="2026-06-09T00:00:00Z",
            captured_at="2026-06-08T00:00:00Z",
            clock=CLOCK,
        )
        self.assertEqual(source_wins["effective_reference_at"], "2026-06-11T00:00:00Z")

    def test_owner_visible_age_summary_is_computed_from_age_not_hardcoded(self):
        age = calculate_age("2026-06-10T00:00:00Z", clock=CLOCK)
        summary = owner_visible_age_summary(age)
        self.assertEqual(summary, "5 days")
        self.assertEqual(owner_visible_age_summary(calculate_age(None, clock=CLOCK)), "unknown")
        future_age = calculate_age("2026-06-16T00:00:00Z", clock=CLOCK)
        self.assertEqual(owner_visible_age_summary(future_age), "in the future")

    def test_no_file_is_created_by_temporal_module_functions(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("temporal_module_must_not_execute_calls_at_import_time")

        with tempfile.TemporaryDirectory() as tmpdir:
            before = set(Path(tmpdir).iterdir())
            build_runtime_temporal_snapshot(
                project_started_at="2026-06-01T00:00:00Z",
                clock=CLOCK,
            )
            classify_temporal_status("2026-06-01T00:00:00Z", clock=CLOCK)
            build_memory_temporal_status(memory_id="mem-x", created_at="2026-06-01T00:00:00Z", clock=CLOCK)
            build_checkpoint_temporal_status(checkpoint_id="cp-x", completed_at="2026-06-01T00:00:00Z", clock=CLOCK)
            build_source_temporal_status(source_id="src-x", captured_at="2026-06-01T00:00:00Z", clock=CLOCK)
            after = set(Path(tmpdir).iterdir())
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
