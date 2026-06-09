# JARVIS v5 - ARTIFACT BROWSER / INSPECTION VIEW (Phase 5)

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.artifacts import ArtifactRecord
from core.contracts.v5.artifacts import ArtifactSummary, ArtifactSummaryPage
from core.storage.runtime_store_migrations import migrate_state

V35_TO_V5_VERIFICATION_STATUS = {
    "pending": "pending",
    "passed": "passed",
    "failed": "failed",
    "warning": "inconclusive",
    "skipped": "unknown",
}


class ArtifactBrowserViewService:
    SERVICE_NAME = "v5_artifact_browser_view"

    def __init__(self, *, runtime_store_path: str | Path):
        self.runtime_store_path = Path(runtime_store_path)

    def build_summary_page(
        self,
        *,
        kind_filter: str | None = None,
        verification_filter: str | None = None,
        sort_newest_first: bool = True,
        limit: int | None = None,
        include_missing_links: bool = True,
    ) -> ArtifactSummaryPage:
        state, _ = self._load_state()
        artifacts = _index_records(state.get("artifacts", []), "artifact_id")
        tasks = _index_records(state.get("tasks", []), "task_id")
        actions = _index_records(state.get("actions", []), "action_id")
        runs = _index_records(state.get("runs", []), "run_id")
        verifications = state.get("verifications", [])
        links = state.get("artifact_links", [])

        items: list[ArtifactSummary] = []
        skipped_malformed = 0

        for record in state.get("artifacts", []):
            item, skipped = self._build_artifact_summary(
                record,
                artifacts=artifacts,
                tasks=tasks,
                actions=actions,
                runs=runs,
                verifications=verifications,
                links=links,
            )
            if skipped:
                skipped_malformed += 1
                continue
            if kind_filter is not None and not _matches_kind(item, kind_filter, record):
                continue
            if verification_filter is not None and item.verification_status != verification_filter:
                continue
            items.append(item)

        if include_missing_links:
            for link in links:
                if not isinstance(link, dict):
                    continue
                child_id = link.get("child_id")
                parent_id = link.get("parent_id")
                if not isinstance(child_id, str) or child_id in artifacts:
                    continue
                item, skipped = _build_missing_reference_item(
                    child_id,
                    parent_id=parent_id if isinstance(parent_id, str) else "unknown",
                    store_path=self.runtime_store_path,
                )
                if skipped:
                    skipped_malformed += 1
                    continue
                if verification_filter is not None and item.verification_status != verification_filter:
                    continue
                items.append(item)

        items = _sort_items(items, newest_first=sort_newest_first)
        if limit is not None:
            items = items[: max(limit, 0)]

        return ArtifactSummaryPage(total_artifacts=len(items), items=items)

    def _load_state(self) -> tuple[dict, dict]:
        notes = {"warnings": []}
        if not self.runtime_store_path.exists():
            notes["source_missing"] = True
            return _empty_runtime_state(), notes

        try:
            payload = json.loads(self.runtime_store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return _empty_runtime_state(), notes

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            notes["warnings"].append("runtime_store_payload_not_dict")
            return _empty_runtime_state(), notes

        try:
            state, _ = migrate_state(payload)
        except ValueError:
            notes["source_unreadable"] = True
            notes["warnings"].append("runtime_store_migration_failed")
            return _empty_runtime_state(), notes

        return state, notes

    def _build_artifact_summary(
        self,
        record,
        *,
        artifacts,
        tasks,
        actions,
        runs,
        verifications,
        links,
    ) -> tuple[ArtifactSummary | None, bool]:
        if not isinstance(record, dict):
            return None, True

        try:
            artifact = ArtifactRecord.from_dict(record)
        except ValueError:
            return None, True

        run_id, task_id, action_id = _resolve_provenance_ids(
            artifact,
            tasks=tasks,
            actions=actions,
            runs=runs,
            links=links,
        )
        verification_status, verified = _resolve_verification_for_artifact(
            artifact.artifact_id,
            producer_kind=artifact.producer_kind,
            producer_id=artifact.producer_id,
            verifications=verifications,
        )
        metadata = artifact.metadata if isinstance(artifact.metadata, dict) else {}
        operation = str(metadata.get("operation") or artifact.kind)
        path = metadata.get("path")
        path_text = path if isinstance(path, str) and path.strip() else None
        name = path_text or metadata.get("name") or artifact.uri

        summary = _build_summary_text(
            artifact,
            name=name,
            run_id=run_id,
            task_id=task_id,
            action_id=action_id,
        )

        try:
            item = ArtifactSummary(
                artifact_id=artifact.artifact_id,
                operation=operation,
                summary=summary,
                verification_status=verification_status,
                verified=verified,
                run_id=run_id,
                path=path_text,
                uri=artifact.uri,
                provenance_reference=_artifact_source_reference(
                    self.runtime_store_path,
                    artifact.artifact_id,
                ),
            )
        except ValueError:
            return None, True
        return item, False


def _empty_runtime_state() -> dict:
    return {
        "runs": [],
        "plans": [],
        "tasks": [],
        "actions": [],
        "verifications": [],
        "artifacts": [],
        "artifact_links": [],
        "artifact_manifests": [],
        "reflections": [],
    }


def _index_records(records, id_field: str) -> dict[str, dict]:
    indexed = {}
    if not isinstance(records, list):
        return indexed
    for record in records:
        if isinstance(record, dict) and isinstance(record.get(id_field), str):
            indexed[record[id_field]] = record
    return indexed


def _resolve_provenance_ids(
    artifact: ArtifactRecord,
    *,
    tasks,
    actions,
    runs,
    links,
) -> tuple[str | None, str | None, str | None]:
    run_id = None
    task_id = None
    action_id = None

    if artifact.producer_kind == "run":
        run_id = artifact.producer_id
    elif artifact.producer_kind == "task":
        task_id = artifact.producer_id
        task = tasks.get(task_id)
        if isinstance(task, dict):
            run_id = task.get("run_id")
        for action_record in actions.values():
            if action_record.get("task_id") == task_id:
                action_id = action_record.get("action_id")
                break
    elif artifact.producer_kind == "action":
        action_id = artifact.producer_id
        action = actions.get(action_id)
        if isinstance(action, dict):
            task_id = action.get("task_id")
            task = tasks.get(task_id) if isinstance(task_id, str) else None
            if isinstance(task, dict):
                run_id = task.get("run_id")
    elif artifact.producer_kind == "verification":
        pass

    for link in links if isinstance(links, list) else []:
        if not isinstance(link, dict):
            continue
        if link.get("child_id") != artifact.artifact_id:
            continue
        parent_id = link.get("parent_id")
        if not isinstance(parent_id, str):
            continue
        if parent_id in runs:
            run_id = run_id or parent_id
        elif parent_id in tasks:
            task_id = task_id or parent_id
            run_id = run_id or tasks[parent_id].get("run_id")
        elif parent_id in actions:
            action_id = action_id or parent_id
            action = actions[parent_id]
            task_id = task_id or action.get("task_id")
            if isinstance(task_id, str) and task_id in tasks:
                run_id = run_id or tasks[task_id].get("run_id")

    return _optional_text(run_id), _optional_text(task_id), _optional_text(action_id)


def _resolve_verification_for_artifact(
    artifact_id: str,
    *,
    producer_kind: str,
    producer_id: str,
    verifications,
) -> tuple[str, bool]:
    statuses: list[str] = []
    if not isinstance(verifications, list):
        return "unknown", False

    for record in verifications:
        if not isinstance(record, dict):
            continue
        artifact_ids = record.get("artifact_ids") or []
        subject_kind = record.get("subject_kind")
        subject_id = record.get("subject_id")
        matches = artifact_id in artifact_ids
        if not matches and subject_kind == producer_kind and subject_id == producer_id:
            matches = True
        if not matches:
            continue
        mapped = V35_TO_V5_VERIFICATION_STATUS.get(
            record.get("overall_status"),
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


def _build_summary_text(
    artifact: ArtifactRecord,
    *,
    name: str,
    run_id: str | None,
    task_id: str | None,
    action_id: str | None,
) -> str:
    parts = [
        f"kind={artifact.kind}",
        f"name={name}",
        f"type={artifact.mime_type}",
        f"reference={artifact.uri}",
    ]
    if run_id:
        parts.append(f"run_id={run_id}")
    if task_id:
        parts.append(f"task_id={task_id}")
    if action_id:
        parts.append(f"action_id={action_id}")
    parts.append(f"created_at={artifact.created_at}")
    return "; ".join(parts)


def _build_missing_reference_item(
    child_id: str,
    *,
    parent_id: str,
    store_path: Path,
) -> tuple[ArtifactSummary | None, bool]:
    try:
        item = ArtifactSummary(
            artifact_id=child_id,
            operation="missing_reference",
            summary=f"missing artifact target; linked_from={parent_id}",
            verification_status="unknown",
            verified=False,
            provenance_reference=_artifact_source_reference(store_path, child_id),
        )
    except ValueError:
        return None, True
    return item, False


def _matches_kind(item: ArtifactSummary, kind_filter: str, record: dict) -> bool:
    if record.get("kind") == kind_filter:
        return True
    return item.operation == kind_filter or f"kind={kind_filter}" in item.summary


def _sort_items(items: list[ArtifactSummary], *, newest_first: bool) -> list[ArtifactSummary]:
    def sort_key(item: ArtifactSummary):
        created_at = "1970-01-01T00:00:00+00:00"
        for part in item.summary.split(";"):
            part = part.strip()
            if part.startswith("created_at="):
                created_at = part.split("=", 1)[1]
                break
        return (created_at, item.artifact_id)

    return sorted(items, key=sort_key, reverse=newest_first)


def _artifact_source_reference(store_path: Path, artifact_id: str) -> str:
    return f"runtime_store://{store_path.as_posix()}#artifact/{artifact_id}"


def _optional_text(value) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None
