# =========================================================
# FILE: core/services/runtime_metric_recorder.py
# JARVIS v3.5 - RUNTIME METRIC RECORDER
# =========================================================
#
# CONTRACT:
# - Local structured metric recording (JSONL append)
# - No external services or dependencies
# - No import-time filesystem writes
# =========================================================

import json
from pathlib import Path

from core.contracts.telemetry import MetricRecord


class RuntimeMetricRecorder:
    def __init__(self, path="data/runtime/runtime_metrics.jsonl"):
        self.path = Path(path)

    def record(
        self,
        name: str,
        value: float,
        unit: str,
        tags=None,
    ) -> dict:
        metric = MetricRecord(
            name=name,
            value=value,
            unit=unit,
            tags=tags or {},
        ).to_dict()

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(metric, ensure_ascii=False, sort_keys=True))
            handle.write("\n")

        return dict(metric)

    def read_all(self) -> list[dict]:
        if not self.path.exists():
            return []

        metrics = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                payload = json.loads(line)
                metrics.append(MetricRecord.from_dict(payload).to_dict())

        return metrics
