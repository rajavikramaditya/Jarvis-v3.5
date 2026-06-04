import importlib
import sys
import unittest
from pathlib import Path

from core.contracts.telemetry import AuditRecord, MetricRecord, TraceRecord


class TelemetryContractsTests(unittest.TestCase):
    def test_contract_creation(self):
        trace = TraceRecord(
            run_id="run-1",
            component="runtime",
            event_type="started",
            severity="info",
            metadata={"step": 1},
        )
        metric = MetricRecord(
            name="run.duration",
            value=12.5,
            unit="ms",
            tags={"component": "runtime"},
        )
        audit = AuditRecord(
            actor_id="user-1",
            action="approve",
            target="approval-1",
            outcome="approved",
        )

        self.assertEqual(trace.severity, "info")
        self.assertEqual(metric.value, 12.5)
        self.assertEqual(audit.outcome, "approved")

    def test_validation(self):
        trace = TraceRecord(
            run_id="run-1",
            component="runtime",
            event_type="tick",
            severity="debug",
            metadata={},
        )

        self.assertEqual(trace.metadata, {})

    def test_serialization_round_trip(self):
        trace = TraceRecord(
            trace_id="trace-123",
            run_id="run-123",
            component="planner",
            event_type="drafted",
            severity="info",
            metadata={"plan_id": "plan-1"},
        )
        metric = MetricRecord(
            metric_id="metric-123",
            name="tokens.used",
            value=100,
            unit="count",
            tags={"provider": "local"},
        )
        audit = AuditRecord(
            audit_id="audit-123",
            actor_id="user-1",
            action="reject",
            target="approval-1",
            outcome="rejected",
        )

        restored_trace = TraceRecord.from_dict(trace.to_dict())
        restored_metric = MetricRecord.from_dict(metric.to_dict())
        restored_audit = AuditRecord.from_dict(audit.to_dict())

        self.assertEqual(restored_trace.trace_id, "trace-123")
        self.assertEqual(restored_trace.metadata["plan_id"], "plan-1")
        self.assertEqual(restored_metric.metric_id, "metric-123")
        self.assertEqual(restored_metric.value, 100.0)
        self.assertEqual(restored_audit.audit_id, "audit-123")
        self.assertEqual(restored_audit.action, "reject")

    def test_invalid_severity_rejected(self):
        with self.assertRaises(ValueError):
            TraceRecord(
                run_id="run-1",
                component="runtime",
                event_type="started",
                severity="notice",
                metadata={},
            )

    def test_invalid_metric_rejected(self):
        with self.assertRaises(ValueError):
            MetricRecord(
                name="",
                value=1,
                unit="count",
                tags={},
            )

        with self.assertRaises(ValueError):
            MetricRecord(
                name="run.duration",
                value="fast",
                unit="ms",
                tags={},
            )

    def test_invalid_audit_fields_rejected(self):
        with self.assertRaises(ValueError):
            AuditRecord(
                actor_id="user-1",
                action="",
                target="approval-1",
                outcome="approved",
            )

        with self.assertRaises(ValueError):
            AuditRecord(
                actor_id="user-1",
                action="approve",
                target="approval-1",
                outcome="",
            )

    def test_import_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        sys.modules.pop("core.contracts.telemetry", None)
        importlib.import_module("core.contracts.telemetry")

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def _runtime_state_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        patterns = [
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
            "*.log",
        ]
        found = set()

        for pattern in patterns:
            for path in root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(root).as_posix())

        return found


if __name__ == "__main__":
    unittest.main()
