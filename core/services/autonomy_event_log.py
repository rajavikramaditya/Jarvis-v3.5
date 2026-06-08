# =========================================================
# FILE: core/services/autonomy_event_log.py
# JARVIS v3.5 - AUTONOMY EVENT LOG (Phase 17)
# =========================================================
#
# CONTRACT:
# - Append-only audit log for autonomy proposals and decisions.
# - No execution, scheduling, or background behavior.
# =========================================================

import json
from datetime import datetime, timezone
from pathlib import Path


class AutonomyEventLog:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else None
        self._entries = []

    def append(self, event: dict) -> dict:
        if not isinstance(event, dict):
            raise ValueError("event_must_be_dict")

        record = dict(event)
        record.setdefault(
            "timestamp",
            datetime.now(timezone.utc).isoformat(),
        )

        if self.path is None:
            self._entries.append(record)
            return record

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
            handle.write("\n")
        return record

    def list_events(self) -> list[dict]:
        if self.path is None:
            return [dict(entry) for entry in self._entries]

        if not self.path.exists():
            return []

        events = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                text = line.strip()
                if text:
                    events.append(json.loads(text))
        return events
