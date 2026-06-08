# =========================================================
# FILE: core/storage/runtime_event_log.py
# JARVIS v3.5 - RUNTIME APPEND-ONLY EVENT LOG (Phase 14)
# =========================================================
#
# CONTRACT:
# - Append-only JSONL audit/export path for runtime storage changes.
# - No state mutation, PostgreSQL, or runtime integration.
# =========================================================

import json
from datetime import datetime, timezone
from pathlib import Path


class RuntimeEventLog:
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

    def event_count(self) -> int:
        return len(self.list_events())
