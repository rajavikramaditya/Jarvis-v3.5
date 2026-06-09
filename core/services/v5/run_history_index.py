# JARVIS v5 - RUN HISTORY AND STATUS INDEX (Phase 2)

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.runtime import RunRecord
from core.contracts.v5.history import RunHistoryItem, RunHistorySummary, RunStatusSummary
from core.contracts.v5.status import SystemStatusSummary
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.storage.runtime_store_migrations import migrate_state

V35_TO_V5_RUN_STATUS = {
    "pending": "pending",
    "planning": "pending",
    "running": "running",
    "blocked": "paused",
    "completed": "completed",
    "failed": "failed",
    "cancelled": "cancelled",
}

V35_TO_V5_VERIFICATION_STATUS = {
    "pending": "pending",
    "passed": "passed",
    "failed": "failed",
    "warning": "inconclusive",
    "skipped": "unknown",
}

LIFECYCLE_STAGE_ORDER = (
    "goal",
    "run",
    "plan",
    "task",
    "action",
    "verification",
    "artifact",
    "memory_ingest",
    "reflection",
)


class RunHistoryIndexService:
    SERVICE_NAME = "v5_run_history_index"

    def __init__(
        self,
        *,
        store_path: str | Path,
        runtime: AgentRuntime | None = None,
    ):
        self.store_path = Path(store_path)
        self._runtime = runtime

    def build_history_summary(
        self,
        *,
        status_filter: str | None = None,
        sort_newest_first: bool = True,
        limit: int | None = None,
    ) -> RunHistorySummary:
        state, load_notes = self._load_state()
        runtime = self._runtime_for_state(state)
        items: list[RunHistoryItem] = []
        skipped_malformed = 0

        for record in state.get("runs", []):
            item, skipped = self._build_history_item(record, runtime)
            if skipped:
                skipped_malformed += 1
                continue
            if status_filter is not None and item.status != status_filter:
                continue
            items.append(item)

        items = self._sort_items(items, newest_first=sort_newest_first)
        if limit is not None:
            items = items[: max(limit, 0)]

        completed_count = sum(1 for item in items if item.status == "completed")
        failed_count = sum(1 for item in items if item.status == "failed")
        pending_count = sum(
            1 for item in items if item.status in {"pending", "running", "paused"}
        )

        return RunHistorySummary(
            total_runs=len(items),
            completed_count=completed_count,
            failed_count=failed_count,
            pending_count=pending_count,
            items=items,
        )

    def build_run_status_summary(self, run_id: str) -> RunStatusSummary | None:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("missing_run_id")

        state, _ = self._load_state()
        runtime = self._runtime_for_state(state)
        record = self._find_run_record(state, run_id.strip())
        if record is None:
            return None

        item, skipped = self._build_history_item(record, runtime)
        if skipped or item is None:
            return None

        lifecycle_stage = item.lifecycle_stages[-1] if item.lifecycle_stages else None
        return RunStatusSummary(
            run_id=item.run_id,
            status=item.status,
            status_label=_status_label(item.status),
            verification_status=item.verification_status,
            lifecycle_stage=lifecycle_stage,
            verified=item.verified,
            completed=item.completed,
            source_reference=item.source_reference,
        )

    def build_system_status_summary(self) -> SystemStatusSummary:
        state, load_notes = self._load_state()
        runtime = self._runtime_for_state(state)
        warnings = list(load_notes.get("warnings", []))
        skipped_malformed = 0

        for record in state.get("runs", []):
            _, skipped = self._build_history_item(record, runtime)
            if skipped:
                skipped_malformed += 1

        if skipped_malformed:
            warnings.append(f"skipped_malformed_run_records={skipped_malformed}")

        if load_notes.get("source_missing"):
            return SystemStatusSummary(
                health="unknown",
                status_label="Unknown",
                summary="Run history source is missing.",
                active_warnings=warnings,
                source_reference=str(self.store_path),
            )

        if load_notes.get("source_unreadable"):
            return SystemStatusSummary(
                health="degraded",
                status_label="Degraded",
                summary="Run history source exists but could not be read safely.",
                active_warnings=warnings,
                source_reference=str(self.store_path),
            )

        runs = state.get("runs", [])
        if not runs:
            return SystemStatusSummary(
                health="healthy",
                status_label="Healthy",
                summary="Run history source is readable and currently empty.",
                active_warnings=warnings,
                source_reference=str(self.store_path),
            )

        failed_count = sum(
            1
            for record in runs
            if V35_TO_V5_RUN_STATUS.get(record.get("status"), "pending") == "failed"
        )
        health = "degraded" if failed_count or warnings else "healthy"
        summary = (
            f"Indexed {len(runs)} persisted run(s) from runtime storage."
            if health == "healthy"
            else f"Indexed {len(runs)} persisted run(s); degraded signals present."
        )
        return SystemStatusSummary(
            health=health,
            status_label=_health_label(health),
            summary=summary,
            active_warnings=warnings,
            source_reference=str(self.store_path),
        )

    def _runtime_for_state(self, state: dict) -> AgentRuntime | None:
        if self._runtime is not None:
            return self._runtime
        if not state.get("runs"):
            return None
        return AgentRuntime(RuntimeStore(self.store_path))

    def _load_state(self) -> tuple[dict, dict]:
        notes = {"warnings": []}
        if not self.store_path.exists():
            notes["source_missing"] = True
            return {"runs": []}, notes

        try:
            payload = json.loads(self.store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return {"runs": []}, notes

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            notes["warnings"].append("runtime_store_payload_not_dict")
            return {"runs": []}, notes

        try:
            state, _ = migrate_state(payload)
        except ValueError:
            notes["source_unreadable"] = True
            notes["warnings"].append("runtime_store_migration_failed")
            return {"runs": []}, notes

        runs = state.get("runs", [])
        if not isinstance(runs, list):
            notes["warnings"].append("runtime_store_runs_not_list")
            state = dict(state)
            state["runs"] = []
        return state, notes

    def _find_run_record(self, state: dict, run_id: str) -> dict | None:
        for record in state.get("runs", []):
            if isinstance(record, dict) and record.get("run_id") == run_id:
                return record
        return None

    def _build_history_item(
        self,
        record,
        runtime: AgentRuntime | None,
    ) -> tuple[RunHistoryItem | None, bool]:
        if not isinstance(record, dict):
            return None, True

        try:
            run = RunRecord.from_dict(record)
        except ValueError:
            return None, True

        verification_status, verified = _resolve_verification(runtime, run.run_id)
        artifact_refs = _resolve_artifact_refs(runtime, run.run_id)
        summary_text = _resolve_summary(runtime, run)
        lifecycle_stages = _resolve_lifecycle_stages(runtime, run.run_id, artifact_refs)

        status = V35_TO_V5_RUN_STATUS.get(run.status, "pending")
        if status == "paused":
            mapped_status = "pending"
        else:
            mapped_status = status

        item = RunHistoryItem(
            run_id=run.run_id,
            status=mapped_status,
            command="run-goal",
            summary=summary_text,
            created_at=run.created_at,
            updated_at=run.updated_at,
            verification_status=verification_status,
            verified=verified,
            completed=run.status == "completed",
            lifecycle_stages=lifecycle_stages,
            artifact_refs=artifact_refs,
            source_reference=_run_source_reference(self.store_path, run.run_id),
        )
        return item, False

    @staticmethod
    def _sort_items(items: list[RunHistoryItem], *, newest_first: bool) -> list[RunHistoryItem]:
        ordered = sorted(
            items,
            key=lambda item: item.updated_at or item.created_at,
            reverse=newest_first,
        )
        return ordered


def _resolve_verification(runtime: AgentRuntime | None, run_id: str) -> tuple[str, bool]:
    if runtime is None:
        return "unknown", False

    statuses: list[str] = []
    for subject_kind in ("run", "task", "action"):
        if subject_kind == "run":
            subject_ids = [run_id]
        elif subject_kind == "task":
            subject_ids = [task.task_id for task in runtime.list_tasks(run_id)]
        else:
            subject_ids = []
            for task in runtime.list_tasks(run_id):
                subject_ids.extend(action.action_id for action in runtime.list_actions(task.task_id))

        for subject_id in subject_ids:
            for verification in runtime.list_verifications(subject_kind, subject_id):
                mapped = V35_TO_V5_VERIFICATION_STATUS.get(
                    verification.overall_status,
                    "unknown",
                )
                statuses.append(mapped)

    if not statuses:
        return "unknown", False
    if "failed" in statuses:
        return "failed", False
    if all(status == "passed" for status in statuses):
        return "passed", True
    if "pending" in statuses:
        return "pending", False
    return statuses[-1], statuses[-1] == "passed"


def _resolve_artifact_refs(runtime: AgentRuntime | None, run_id: str) -> list[str]:
    if runtime is None:
        return []
    return [link.child_id for link in runtime.list_artifact_links(parent_id=run_id)]


def _resolve_summary(runtime: AgentRuntime | None, run: RunRecord) -> str:
    if runtime is not None:
        reflections = runtime.list_reflections(run.run_id)
        if reflections:
            return reflections[-1].summary
    if run.objective.strip():
        return run.objective
    return run.title


def _resolve_lifecycle_stages(
    runtime: AgentRuntime | None,
    run_id: str,
    artifact_refs: list[str],
) -> list[str]:
    stages = ["goal", "run"]
    if runtime is None:
        return stages

    if runtime.list_tasks(run_id):
        stages.append("plan")
        stages.append("task")
        for task in runtime.list_tasks(run_id):
            if runtime.list_actions(task.task_id):
                stages.append("action")
                break

    verifications = []
    for task in runtime.list_tasks(run_id):
        verifications.extend(runtime.list_verifications("task", task.task_id))
    if verifications:
        stages.append("verification")

    if artifact_refs:
        stages.append("artifact")

    if runtime.list_reflections(run_id):
        stages.append("reflection")

    ordered = []
    for stage in LIFECYCLE_STAGE_ORDER:
        if stage in stages and stage not in ordered:
            ordered.append(stage)
    return ordered


def _run_source_reference(store_path: Path, run_id: str) -> str:
    return f"runtime_store://{store_path.as_posix()}#run/{run_id}"


def _status_label(status: str) -> str:
    return {
        "pending": "Pending",
        "running": "Running",
        "completed": "Completed",
        "failed": "Failed",
        "cancelled": "Cancelled",
    }.get(status, status.title())


def _health_label(health: str) -> str:
    return {
        "healthy": "Healthy",
        "degraded": "Degraded",
        "unknown": "Unknown",
    }.get(health, health.title())
