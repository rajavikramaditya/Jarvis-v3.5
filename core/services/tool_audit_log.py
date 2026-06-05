# =========================================================
# FILE: core/services/tool_audit_log.py
# JARVIS v3.5 - TOOL INVOCATION AUDIT LOG
# =========================================================
#
# CONTRACT:
# - Append-only JSONL audit log for tool-boundary decisions
# - No tool execution, runtime updates, approvals, or import-time writes
# =========================================================

import json
from pathlib import Path


class ToolAuditLog:
    def __init__(self, path):
        self.path = Path(path)

    def append(self, entry: dict) -> dict:
        if not isinstance(entry, dict):
            raise ValueError("entry_must_be_dict")

        payload = dict(entry)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True))
            handle.write("\n")

        return payload

    def read_all(self) -> list[dict]:
        if not self.path.exists():
            return []

        entries = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                payload = json.loads(line)
                if not isinstance(payload, dict):
                    raise ValueError("audit_entry_must_be_dict")
                entries.append(payload)

        return entries
