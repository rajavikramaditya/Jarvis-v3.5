# =========================================================
# FILE: core/services/runtime_observability_service.py
# JARVIS v3.5 - RUNTIME OBSERVABILITY SERVICE
# =========================================================
#
# CONTRACT:
# - Local structured traces + metrics for authoritative runtime path
# - JSONL append-only recording; no external services
# - Composes foundation TraceRecorder + RuntimeMetricRecorder
# =========================================================

import json
from pathlib import Path

from core.foundation.trace_recorder import TraceRecorder
from core.services.runtime_metric_recorder import RuntimeMetricRecorder


class RuntimeObservabilityService:
    SERVICE_NAME = "runtime_observability_service"
    COMPONENT = "runtime_outcome"
    DEFAULT_TRACE_PATH = "data/runtime/runtime_traces.jsonl"
    DEFAULT_METRICS_PATH = "data/runtime/runtime_metrics.jsonl"

    EVENT_RUN_STARTED = "run_started"
    EVENT_RUN_COMPLETED = "run_completed"
    EVENT_RUN_FAILED = "run_failed"
    EVENT_ARTIFACT_PRODUCED = "artifact_produced"
    EVENT_MEMORY_INGEST_COMPLETED = "memory_ingest_completed"
    EVENT_REFLECTION_COMPLETED = "reflection_completed"

    METRIC_RUNS_COMPLETED = "runtime.runs.completed"
    METRIC_RUNS_FAILED = "runtime.runs.failed"
    METRIC_ARTIFACTS_PRODUCED = "runtime.artifacts.produced"
    METRIC_MEMORY_INGEST_RECORDS = "runtime.memory.ingest.records"
    METRIC_REFLECTIONS_COMPLETED = "runtime.reflections.completed"

    def __init__(
        self,
        trace_path=DEFAULT_TRACE_PATH,
        metrics_path=DEFAULT_METRICS_PATH,
        trace_recorder: TraceRecorder | None = None,
        metric_recorder: RuntimeMetricRecorder | None = None,
    ):
        self.trace_recorder = trace_recorder or TraceRecorder(trace_path)
        self.metric_recorder = metric_recorder or RuntimeMetricRecorder(metrics_path)
        self.trace_path = Path(trace_path)
        self.metrics_path = Path(metrics_path)

    @classmethod
    def paths_for_store(cls, store_path: str) -> tuple[str, str]:
        parent = Path(store_path).parent
        return (
            str(parent / "runtime_traces.jsonl"),
            str(parent / "runtime_metrics.jsonl"),
        )

    def record_trace(
        self,
        run_id: str,
        event_type: str,
        *,
        severity: str = "info",
        metadata=None,
    ) -> dict:
        return self.trace_recorder.record(
            component=self.COMPONENT,
            event_type=event_type,
            severity=severity,
            metadata=metadata or {},
            run_id=run_id,
        )

    def record_metric(
        self,
        name: str,
        value: float,
        unit: str,
        *,
        tags=None,
    ) -> dict:
        return self.metric_recorder.record(name, value, unit, tags or {})

    def record_outcome(self, outcome: dict) -> dict:
        run = outcome.get("run") or {}
        run_id = str(run.get("run_id") or "unknown")
        goal_input = outcome.get("planning_context") or {}
        if not isinstance(goal_input, dict):
            goal_input = {}

        traces = []
        metrics = []

        traces.append(
            self.record_trace(
                run_id,
                self.EVENT_RUN_STARTED,
                metadata={
                    "objective": run.get("objective"),
                    "run_status": run.get("status"),
                },
            ),
        )

        artifact = outcome.get("artifact")
        if artifact is not None:
            traces.append(
                self.record_trace(
                    run_id,
                    self.EVENT_ARTIFACT_PRODUCED,
                    metadata={
                        "artifact_id": artifact.get("artifact_id"),
                        "operation": artifact.get("operation"),
                    },
                ),
            )
            metrics.append(
                self.record_metric(
                    self.METRIC_ARTIFACTS_PRODUCED,
                    1.0,
                    "count",
                    tags={"run_id": run_id},
                ),
            )

        if outcome.get("completed") is True and outcome.get("verified") is True:
            traces.append(
                self.record_trace(
                    run_id,
                    self.EVENT_RUN_COMPLETED,
                    metadata={"learning_processed": outcome.get("learning_processed")},
                ),
            )
            metrics.append(
                self.record_metric(
                    self.METRIC_RUNS_COMPLETED,
                    1.0,
                    "count",
                    tags={"run_id": run_id, "status": "success"},
                ),
            )
        else:
            traces.append(
                self.record_trace(
                    run_id,
                    self.EVENT_RUN_FAILED,
                    severity="error",
                    metadata={
                        "run_status": run.get("status"),
                        "verified": outcome.get("verified"),
                    },
                ),
            )
            metrics.append(
                self.record_metric(
                    self.METRIC_RUNS_FAILED,
                    1.0,
                    "count",
                    tags={"run_id": run_id, "status": run.get("status") or "failed"},
                ),
            )

        memory_records = outcome.get("memory_records") or []
        if memory_records:
            traces.append(
                self.record_trace(
                    run_id,
                    self.EVENT_MEMORY_INGEST_COMPLETED,
                    metadata={"count": len(memory_records)},
                ),
            )
            metrics.append(
                self.record_metric(
                    self.METRIC_MEMORY_INGEST_RECORDS,
                    float(len(memory_records)),
                    "count",
                    tags={"run_id": run_id},
                ),
            )

        reflection = outcome.get("reflection")
        if reflection is not None:
            traces.append(
                self.record_trace(
                    run_id,
                    self.EVENT_REFLECTION_COMPLETED,
                    metadata={"reflection_id": reflection.get("reflection_id")},
                ),
            )
            metrics.append(
                self.record_metric(
                    self.METRIC_REFLECTIONS_COMPLETED,
                    1.0,
                    "count",
                    tags={"run_id": run_id},
                ),
            )

        return {
            "service": self.SERVICE_NAME,
            "run_id": run_id,
            "trace_count": len(traces),
            "metric_count": len(metrics),
            "trace_path": str(self.trace_path),
            "metrics_path": str(self.metrics_path),
        }

    def summarize(self, *, run_id: str | None = None) -> dict:
        traces = self.trace_recorder.read_all()
        metrics = self.metric_recorder.read_all()

        if run_id is not None:
            traces = [trace for trace in traces if trace.get("run_id") == run_id]
            metrics = [
                metric
                for metric in metrics
                if (metric.get("tags") or {}).get("run_id") == run_id
            ]

        event_counts: dict[str, int] = {}
        for trace in traces:
            event_type = trace.get("event_type")
            if event_type:
                event_counts[event_type] = event_counts.get(event_type, 0) + 1

        metric_totals: dict[str, float] = {}
        for metric in metrics:
            name = metric.get("name")
            if name:
                metric_totals[name] = metric_totals.get(name, 0.0) + float(
                    metric.get("value", 0),
                )

        return {
            "service": self.SERVICE_NAME,
            "run_id": run_id,
            "trace_count": len(traces),
            "metric_count": len(metrics),
            "event_counts": event_counts,
            "metric_totals": metric_totals,
            "recent_traces": traces[-10:],
            "trace_path": str(self.trace_path),
            "metrics_path": str(self.metrics_path),
        }

    def health_check(self) -> dict:
        trace_status, trace_details = self._file_status(self.trace_path, "traces")
        metric_status, metric_details = self._file_status(self.metrics_path, "metrics")

        if "unhealthy" in {trace_status, metric_status}:
            overall = "unhealthy"
        elif "degraded" in {trace_status, metric_status}:
            overall = "degraded"
        else:
            overall = "healthy"

        summary = self.summarize()
        return {
            "service": self.SERVICE_NAME,
            "status": overall,
            "trace_file": trace_details,
            "metrics_file": metric_details,
            "trace_count": summary["trace_count"],
            "metric_count": summary["metric_count"],
            "event_counts": summary["event_counts"],
            "metric_totals": summary["metric_totals"],
        }

    def _file_status(self, path: Path, label: str) -> tuple[str, dict]:
        if not path.exists():
            return "degraded", {"exists": False, "label": label, "path": str(path)}

        try:
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    json.loads(line)
        except (OSError, ValueError, json.JSONDecodeError) as error:
            return "unhealthy", {
                "exists": True,
                "label": label,
                "path": str(path),
                "error": str(error),
            }

        return "healthy", {"exists": True, "label": label, "path": str(path)}
