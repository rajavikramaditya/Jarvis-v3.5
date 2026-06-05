# =========================================================
# FILE: core/services/tool_call_ledger.py
# JARVIS v3.5 - TOOL CALL IDEMPOTENCY LEDGER
# =========================================================
#
# CONTRACT:
# - Local JSON ledger for dry-run tool-boundary idempotency
# - No tool execution, runtime updates, approvals, or import-time writes
# =========================================================

import json
from pathlib import Path


class ToolCallLedger:
    def __init__(self, path):
        self.path = Path(path)

    def record(self, call_id: str, result: dict) -> dict:
        call_id = self._validate_call_id(call_id)
        if not isinstance(result, dict):
            raise ValueError("result_must_be_dict")

        records = self._read_records()
        if call_id in records:
            return dict(records[call_id])

        payload = dict(result)
        records[call_id] = payload
        self._write_records(records)
        return dict(payload)

    def get(self, call_id: str) -> dict | None:
        call_id = self._validate_call_id(call_id)
        result = self._read_records().get(call_id)
        if result is None:
            return None
        return dict(result)

    def exists(self, call_id: str) -> bool:
        call_id = self._validate_call_id(call_id)
        return call_id in self._read_records()

    def _read_records(self):
        if not self.path.exists():
            return {}

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, dict):
            raise ValueError("ledger_must_be_dict")

        return payload

    def _write_records(self, records):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(records, handle, ensure_ascii=False, sort_keys=True)

    def _validate_call_id(self, call_id):
        if not isinstance(call_id, str) or not call_id.strip():
            raise ValueError("invalid_call_id")
        return call_id.strip()
