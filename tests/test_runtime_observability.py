# =========================================================
# FILE: tests/test_runtime_observability.py
# JARVIS v3.5 - RUNTIME OBSERVABILITY (audit gap closure)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.services.runtime_diagnostics_service import RuntimeDiagnosticsService
from core.services.runtime_health_service import RuntimeHealthService
from core.services.runtime_observability_service import RuntimeObservabilityService
from core.services.runtime_outcome_harness import run_goal_outcome


class RuntimeObservabilityTests(unittest.TestCase):
    def _paths(self, tmp):
        base = Path(tmp) / "base"
        base.mkdir()
        (base / "sample.txt").write_text("hello", encoding="utf-8")
        store_path = Path(tmp) / "store.json"
        trace_path, metrics_path = RuntimeObservabilityService.paths_for_store(
            str(store_path),
        )
        return {
            "base_dir": str(base),
            "store_path": str(store_path),
            "memory_path": str(Path(tmp) / "memory.json"),
            "trace_path": trace_path,
            "metrics_path": metrics_path,
        }

    def test_successful_run_records_traces_and_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            out = run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                paths["base_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )

            self.assertIn("observability", out)
            self.assertGreaterEqual(out["observability"]["trace_count"], 4)
            self.assertGreaterEqual(out["observability"]["metric_count"], 3)

            observability = RuntimeObservabilityService(
                trace_path=paths["trace_path"],
                metrics_path=paths["metrics_path"],
            )
            summary = observability.summarize(run_id=out["run"]["run_id"])

            self.assertIn("run_started", summary["event_counts"])
            self.assertIn("run_completed", summary["event_counts"])
            self.assertIn("artifact_produced", summary["event_counts"])
            self.assertIn("memory_ingest_completed", summary["event_counts"])
            self.assertIn("reflection_completed", summary["event_counts"])
            self.assertGreater(summary["metric_totals"]["runtime.runs.completed"], 0)

            traces = observability.trace_recorder.read_all()
            self.assertTrue(all(trace["run_id"] == out["run"]["run_id"] for trace in traces))

    def test_failed_run_records_failure_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            out = run_goal_outcome(
                {"goal": "read_file", "path": "missing.txt"},
                paths["base_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )

            observability = RuntimeObservabilityService(
                trace_path=paths["trace_path"],
                metrics_path=paths["metrics_path"],
            )
            summary = observability.summarize(run_id=out["run"]["run_id"])

            self.assertIn("run_failed", summary["event_counts"])
            self.assertGreater(summary["metric_totals"]["runtime.runs.failed"], 0)

    def test_health_check_includes_observability(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                paths["base_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )

            health = RuntimeHealthService().check(
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )
            names = [check["name"] for check in health["checks"]]
            self.assertIn("runtime_observability", names)

            observability_check = next(
                check for check in health["checks"] if check["name"] == "runtime_observability"
            )
            self.assertEqual(observability_check["status"], "healthy")
            self.assertGreater(observability_check["details"]["trace_count"], 0)

    def test_diagnose_run_includes_observability_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            out = run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                paths["base_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )

            report = RuntimeDiagnosticsService().diagnose_run(
                out["run"]["run_id"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )

            self.assertIn("observability", report)
            self.assertEqual(report["observability"]["run_id"], out["run"]["run_id"])
            self.assertIn("run_completed", report["observability"]["event_counts"])

    def test_observability_files_are_valid_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                paths["base_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )

            for path in (paths["trace_path"], paths["metrics_path"]):
                lines = Path(path).read_text(encoding="utf-8").strip().splitlines()
                self.assertTrue(lines)
                for line in lines:
                    json.loads(line)


if __name__ == "__main__":
    unittest.main()
