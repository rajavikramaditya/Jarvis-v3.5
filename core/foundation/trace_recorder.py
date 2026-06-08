# =========================================================
# FILE: core/foundation/trace_recorder.py
# JARVIS v3.5 - FOUNDATION TRACE RECORDER
# =========================================================
#
# CONTRACT:
# - Explicit visible trace recording boundary
# - No runtime diagnostics import
# - No database or subprocess behavior
# - No import-time filesystem writes
# =========================================================

import json
from pathlib import Path

from core.contracts.telemetry import TraceRecord


class TraceRecorder:
    def __init__(self, path="data/cache/foundation_traces.jsonl"):
        self.path = Path(path)

    def record(
        self,
        component,
        event_type,
        severity="info",
        metadata=None,
        run_id="foundation",
    ) -> dict:
        trace = TraceRecord(
            run_id=run_id,
            component=component,
            event_type=event_type,
            severity=severity,
            metadata=metadata or {},
        ).to_dict()

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(trace, ensure_ascii=False, sort_keys=True))
            handle.write("\n")

        return dict(trace)

    def read_all(self) -> list[dict]:
        if not self.path.exists():
            return []

        traces = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                payload = json.loads(line)
                traces.append(TraceRecord.from_dict(payload).to_dict())

        return traces
