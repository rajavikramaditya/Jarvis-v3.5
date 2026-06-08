# =========================================================
# FILE: tests/test_production_hardening.py
# JARVIS v3.5 - PRODUCTION HARDENING (Phase 18)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.services.runtime import AgentRuntime
from core.services.runtime_backup_service import RuntimeBackupService
from core.services.runtime_diagnostics_service import RuntimeDiagnosticsService
from core.services.runtime_health_service import RuntimeHealthService
from core.services.runtime_outcome_harness import run_goal_outcome
from core.services.runtime_recovery_marker import (
    STATE_CRASH_DETECTED,
    RuntimeRecoveryMarker,
)
from core.services.runtime_store import RuntimeStore


class ProductionHardeningTests(unittest.TestCase):
    def _paths(self, tmp):
        base = Path(tmp) / "base"
        base.mkdir()
        (base / "sample.txt").write_text("hello", encoding="utf-8")
        return {
            "base_dir": str(base),
            "store_path": str(Path(tmp) / "store.json"),
            "memory_path": str(Path(tmp) / "memory.json"),
            "marker_path": str(Path(tmp) / "recovery_marker.json"),
            "export_dir": str(Path(tmp) / "export"),
            "restore_store": str(Path(tmp) / "restore_store.json"),
            "restore_memory": str(Path(tmp) / "restore_memory.json"),
        }

    def _seed_runtime(self, paths):
        out = run_goal_outcome(
            {"goal": "read_file", "path": "sample.txt"},
            paths["base_dir"],
            store_path=paths["store_path"],
            memory_path=paths["memory_path"],
        )
        return out

    def test_health_check_reports_service_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            self._seed_runtime(paths)
            health = RuntimeHealthService().check(
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
                marker_path=paths["marker_path"],
            )
            self.assertEqual(health["status"], "healthy")
            self.assertEqual(len(health["checks"]), 4)

    def test_backup_export_and_restore_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            self._seed_runtime(paths)
            backup = RuntimeBackupService()
            manifest = backup.export_bundle(
                paths["export_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )
            self.assertTrue((Path(paths["export_dir"]) / "backup_manifest.json").exists())
            self.assertIn("runtime_store.json", manifest["files"])

            result = backup.restore_bundle(
                paths["export_dir"],
                store_path=paths["restore_store"],
                memory_path=paths["restore_memory"],
            )
            self.assertTrue(result["valid"])
            self.assertTrue(result["restored"])

            original = json.loads(Path(paths["store_path"]).read_text(encoding="utf-8"))
            restored = json.loads(Path(paths["restore_store"]).read_text(encoding="utf-8"))
            self.assertEqual(original["runs"], restored["runs"])

    def test_restore_dry_run_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            self._seed_runtime(paths)
            backup = RuntimeBackupService()
            backup.export_bundle(
                paths["export_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )
            validation = backup.validate_restore(paths["export_dir"])
            self.assertTrue(validation["valid"])
            self.assertTrue(validation["dry_run"])
            self.assertFalse(validation["restored"])

    def test_delete_local_data_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            self._seed_runtime(paths)
            backup = RuntimeBackupService()
            with self.assertRaises(ValueError):
                backup.delete_local_data(
                    store_path=paths["store_path"],
                    memory_path=paths["memory_path"],
                    confirm=False,
                )
            deleted = backup.delete_local_data(
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
                marker_path=paths["marker_path"],
                confirm=True,
            )
            self.assertEqual(deleted["count"], 2)

    def test_failure_diagnostic_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            failed = run_goal_outcome(
                {"goal": "read_file", "path": "missing.txt"},
                paths["base_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )
            report = RuntimeDiagnosticsService().diagnose_outcome(failed)
            codes = [finding["code"] for finding in report["findings"]]
            self.assertIn("run_failed", codes)
            self.assertIn("verification_failed", codes)
            self.assertIn("observability", failed)
            self.assertEqual(report["observability"], failed["observability"])

    def test_runtime_recovers_after_crash_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            marker = RuntimeRecoveryMarker(paths["marker_path"])
            marker.mark_running()
            diagnostics = RuntimeDiagnosticsService()
            startup = diagnostics.startup_recovery_report(
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
                marker_path=paths["marker_path"],
            )
            self.assertTrue(startup["crash_detected"])
            self.assertEqual(
                startup["recovery_marker"]["state"],
                STATE_CRASH_DETECTED,
            )

            shutdown = diagnostics.shutdown_report(marker_path=paths["marker_path"])
            self.assertEqual(shutdown["shutdown"], "clean")

    def test_diagnose_run_after_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            out = self._seed_runtime(paths)
            report = RuntimeDiagnosticsService().diagnose_run(
                out["run"]["run_id"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )
            self.assertEqual(report["run_status"], "completed")
            self.assertGreaterEqual(report["reflection_count"], 1)
            self.assertIn("observability", report)
            self.assertIn("run_completed", report["observability"]["event_counts"])

    def test_restored_store_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            out = self._seed_runtime(paths)
            backup = RuntimeBackupService()
            backup.export_bundle(
                paths["export_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )
            backup.restore_bundle(
                paths["export_dir"],
                store_path=paths["restore_store"],
                memory_path=paths["restore_memory"],
            )
            runtime = AgentRuntime(RuntimeStore(paths["restore_store"]))
            self.assertIsNotNone(runtime.get_run(out["run"]["run_id"]))


if __name__ == "__main__":
    unittest.main()
