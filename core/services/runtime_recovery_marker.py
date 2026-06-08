# =========================================================
# FILE: core/services/runtime_recovery_marker.py
# JARVIS v3.5 - RUNTIME RECOVERY MARKER (Phase 18)
# =========================================================
#
# CONTRACT:
# - Local shutdown/recovery marker for crash/restart detection.
# - No background processes or external services.
# =========================================================

import json
from datetime import datetime, timezone
from pathlib import Path

STATE_RUNNING = "running"
STATE_SHUTDOWN_CLEAN = "shutdown_clean"
STATE_CRASH_DETECTED = "crash_detected"
STATE_RECOVERED = "recovered"


class RuntimeRecoveryMarker:
    SERVICE_NAME = "runtime_recovery_marker"

    def __init__(self, path):
        self.path = Path(path)

    def read(self) -> dict:
        if not self.path.exists():
            return self._default_state()

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            raise ValueError("recovery_marker_must_be_dict")
        return payload

    def mark_running(self) -> dict:
        current = self.read()
        state = {
            "service": self.SERVICE_NAME,
            "state": STATE_RUNNING,
            "previous_state": current.get("state"),
            "updated_at": self._now(),
        }
        self._write(state)
        return state

    def mark_shutdown_clean(self) -> dict:
        state = {
            "service": self.SERVICE_NAME,
            "state": STATE_SHUTDOWN_CLEAN,
            "previous_state": self.read().get("state"),
            "updated_at": self._now(),
        }
        self._write(state)
        return state

    def mark_recovered(self) -> dict:
        state = {
            "service": self.SERVICE_NAME,
            "state": STATE_RECOVERED,
            "previous_state": self.read().get("state"),
            "updated_at": self._now(),
        }
        self._write(state)
        return state

    def detect_crash_on_startup(self) -> dict:
        current = self.read()
        if current.get("state") == STATE_RUNNING:
            crashed = {
                "service": self.SERVICE_NAME,
                "state": STATE_CRASH_DETECTED,
                "previous_state": STATE_RUNNING,
                "updated_at": self._now(),
            }
            self._write(crashed)
            return {
                "crash_detected": True,
                "marker": crashed,
            }
        return {
            "crash_detected": False,
            "marker": current,
        }

    def _default_state(self) -> dict:
        return {
            "service": self.SERVICE_NAME,
            "state": STATE_SHUTDOWN_CLEAN,
            "previous_state": None,
            "updated_at": self._now(),
        }

    def _write(self, state: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()
