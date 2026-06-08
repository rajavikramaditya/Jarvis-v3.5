# =========================================================
# FILE: core/services/runtime_health_service.py
# JARVIS v3.5 - RUNTIME HEALTH SERVICE (Phase 18)
# =========================================================
#
# CONTRACT:
# - Local health checks over runtime store, memory store, and recovery marker.
# - Read-only validation; no external services.
# =========================================================

import json
from pathlib import Path

from core.services.runtime_recovery_marker import (
    STATE_CRASH_DETECTED,
    RuntimeRecoveryMarker,
)
from core.storage.runtime_store_migrations import migrate_state
from core.storage.runtime_store_schema import COLLECTION_KEYS, record_counts
from core.services.runtime_observability_service import RuntimeObservabilityService


class RuntimeHealthService:
    SERVICE_NAME = "runtime_health_service"
    STATUS_HEALTHY = "healthy"
    STATUS_DEGRADED = "degraded"
    STATUS_UNHEALTHY = "unhealthy"

    def check(
        self,
        *,
        store_path: str,
        memory_path: str,
        marker_path: str | None = None,
    ) -> dict:
        checks = []
        checks.append(self._check_runtime_store(store_path))
        checks.append(self._check_memory_store(memory_path))
        if marker_path:
            checks.append(self._check_recovery_marker(marker_path))
        checks.append(self._check_observability(store_path))

        if any(check["status"] == self.STATUS_UNHEALTHY for check in checks):
            overall = self.STATUS_UNHEALTHY
        elif any(check["status"] == self.STATUS_DEGRADED for check in checks):
            overall = self.STATUS_DEGRADED
        else:
            overall = self.STATUS_HEALTHY

        return {
            "service": self.SERVICE_NAME,
            "status": overall,
            "checks": checks,
        }

    def service_status(
        self,
        *,
        store_path: str,
        memory_path: str,
        marker_path: str | None = None,
    ) -> dict:
        health = self.check(
            store_path=store_path,
            memory_path=memory_path,
            marker_path=marker_path,
        )
        marker = None
        if marker_path and Path(marker_path).exists():
            marker = RuntimeRecoveryMarker(marker_path).read()
        return {
            "service": self.SERVICE_NAME,
            "health": health,
            "recovery_marker": marker,
            "paths": {
                "store_path": store_path,
                "memory_path": memory_path,
                "marker_path": marker_path,
            },
        }

    def _check_runtime_store(self, store_path: str) -> dict:
        name = "runtime_store"
        path = Path(store_path)
        if not path.exists():
            return self._check_result(
                name,
                self.STATUS_DEGRADED,
                details={"exists": False, "reason": "store_missing"},
            )
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            state, _ = migrate_state(payload)
        except (OSError, ValueError, json.JSONDecodeError) as error:
            return self._check_result(
                name,
                self.STATUS_UNHEALTHY,
                details={"exists": True, "error": str(error)},
            )

        missing_keys = [key for key in COLLECTION_KEYS if key not in state]
        link_issues = self._artifact_link_integrity(state)
        status = self.STATUS_HEALTHY
        if missing_keys or link_issues:
            status = self.STATUS_DEGRADED

        return self._check_result(
            name,
            status,
            details={
                "exists": True,
                "record_counts": record_counts(state),
                "missing_keys": missing_keys,
                "artifact_link_issues": link_issues,
            },
        )

    def _check_memory_store(self, memory_path: str) -> dict:
        name = "memory_store"
        path = Path(memory_path)
        if not path.exists():
            return self._check_result(
                name,
                self.STATUS_DEGRADED,
                details={"exists": False, "reason": "memory_missing"},
            )
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            items = payload.get("items", [])
            if not isinstance(items, list):
                raise ValueError("items_must_be_list")
        except (OSError, ValueError, json.JSONDecodeError) as error:
            return self._check_result(
                name,
                self.STATUS_UNHEALTHY,
                details={"exists": True, "error": str(error)},
            )

        return self._check_result(
            name,
            self.STATUS_HEALTHY,
            details={"exists": True, "item_count": len(items)},
        )

    def _check_recovery_marker(self, marker_path: str) -> dict:
        name = "recovery_marker"
        marker = RuntimeRecoveryMarker(marker_path).read()
        state = marker.get("state")
        status = self.STATUS_HEALTHY
        if state == STATE_CRASH_DETECTED:
            status = self.STATUS_DEGRADED
        return self._check_result(
            name,
            status,
            details={"state": state, "updated_at": marker.get("updated_at")},
        )

    def _artifact_link_integrity(self, state: dict) -> list:
        artifact_ids = {
            record.get("artifact_id")
            for record in state.get("artifacts", [])
            if isinstance(record, dict) and record.get("artifact_id")
        }
        issues = []
        for link in state.get("artifact_links", []):
            if not isinstance(link, dict):
                issues.append("invalid_link_record")
                continue
            child_id = link.get("child_id")
            if child_id not in artifact_ids:
                issues.append(f"missing_artifact:{child_id}")
        return issues

    def _check_observability(self, store_path: str) -> dict:
        trace_path, metrics_path = RuntimeObservabilityService.paths_for_store(store_path)
        observability = RuntimeObservabilityService(
            trace_path=trace_path,
            metrics_path=metrics_path,
        )
        report = observability.health_check()
        status = report.get("status", self.STATUS_DEGRADED)
        if status == "healthy":
            mapped = self.STATUS_HEALTHY
        elif status == "unhealthy":
            mapped = self.STATUS_UNHEALTHY
        else:
            mapped = self.STATUS_DEGRADED

        return self._check_result(
            "runtime_observability",
            mapped,
            details={
                "trace_path": trace_path,
                "metrics_path": metrics_path,
                "trace_count": report.get("trace_count", 0),
                "metric_count": report.get("metric_count", 0),
                "event_counts": report.get("event_counts", {}),
                "metric_totals": report.get("metric_totals", {}),
                "trace_file": report.get("trace_file"),
                "metrics_file": report.get("metrics_file"),
            },
        )

    def _check_result(self, name, status, *, details) -> dict:
        return {
            "name": name,
            "status": status,
            "details": details,
        }
