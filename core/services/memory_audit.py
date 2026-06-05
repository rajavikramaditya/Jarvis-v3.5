# =========================================================
# FILE: core/services/memory_audit.py
# JARVIS v3.5 - MEMORY RETRIEVAL AUDIT LOG
# =========================================================
#
# CONTRACT:
# - Optional append-only retrieval audit log
# - No memory writes, semantic search, embeddings, LLM calls, or runtime integration
# =========================================================

import json
from pathlib import Path


class MemoryAuditLog:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else None
        self._entries = []

    def append(self, entry: dict):
        if not isinstance(entry, dict):
            raise ValueError("entry_must_be_dict")

        record = dict(entry)
        if self.path is None:
            self._entries.append(record)
            return record

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True))
            handle.write("\n")
        return record

    def list_entries(self):
        if self.path is None:
            return [dict(entry) for entry in self._entries]

        if not self.path.exists():
            return []

        entries = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                text = line.strip()
                if text:
                    entries.append(json.loads(text))
        return entries
