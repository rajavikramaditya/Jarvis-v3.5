# JARVIS v5 - MEMORY BROWSER / INSPECTION VIEW (Phase 4)

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.memory import MemoryItem
from core.contracts.v5.memory_view import MemoryInspectionItem, MemoryInspectionSummary

V35_TO_V5_KIND = {
    "working": "working",
    "episodic": "episodic",
    "procedural": "procedural",
    "semantic": "unknown",
    "profile": "unknown",
}

V4_SOURCE_SKILL_CANDIDATE = "v4_skill_candidate"
V4_SOURCE_CORRECTION = "v4_user_correction"
V4_SOURCE_FAILURE_LESSON = "v4_failure_lesson"
V4_SOURCE_SUCCESS_LESSON = "v4_success_lesson"
V4_SOURCE_REPLAY_CASE = "v4_replay_case_candidate"


class MemoryBrowserViewService:
    SERVICE_NAME = "v5_memory_browser_view"

    def __init__(self, *, memory_path: str | Path):
        self.memory_path = Path(memory_path)

    def build_inspection_summary(
        self,
        *,
        kind_filter: str | None = None,
        sort_newest_first: bool = True,
        limit: int | None = None,
    ) -> MemoryInspectionSummary:
        records, _ = self._load_memory_records()
        items: list[MemoryInspectionItem] = []
        skipped_malformed = 0

        for record in records:
            item, skipped = self._build_inspection_item(record)
            if skipped:
                skipped_malformed += 1
                continue
            if kind_filter is not None and item.memory_kind != kind_filter:
                continue
            items.append(item)

        items = self._sort_items(items, newest_first=sort_newest_first)
        if limit is not None:
            items = items[: max(limit, 0)]

        return MemoryInspectionSummary(total_items=len(items), items=items)

    def list_by_kind(self, memory_kind: str) -> list[MemoryInspectionItem]:
        return self.build_inspection_summary(kind_filter=memory_kind).items

    def _load_memory_records(self) -> tuple[list[dict], dict]:
        notes = {"warnings": []}
        if not self.memory_path.exists():
            notes["source_missing"] = True
            return [], notes

        try:
            payload = json.loads(self.memory_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return [], notes

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            notes["warnings"].append("memory_store_payload_not_dict")
            return [], notes

        items = payload.get("items", [])
        if not isinstance(items, list):
            notes["warnings"].append("memory_store_items_not_list")
            return [], notes

        return [dict(record) for record in items if isinstance(record, dict)], notes

    def _build_inspection_item(self, record: dict) -> tuple[MemoryInspectionItem | None, bool]:
        try:
            memory = MemoryItem.from_dict(record)
        except ValueError:
            return None, True

        memory_kind = _map_memory_kind(memory)
        tags = _build_tags(memory)
        summary = _build_summary(memory, tags)

        try:
            item = MemoryInspectionItem(
                memory_id=memory.memory_id,
                memory_kind=memory_kind,
                summary=summary,
                provenance_source=memory.source or "memory_service",
                created_at=memory.created_at,
                provenance_reference=_memory_source_reference(
                    self.memory_path,
                    memory.memory_id,
                ),
                recall_bundle_ref=memory.packet_id,
                tags=tags,
            )
        except ValueError:
            return None, True
        return item, False

    @staticmethod
    def _sort_items(
        items: list[MemoryInspectionItem],
        *,
        newest_first: bool,
    ) -> list[MemoryInspectionItem]:
        return sorted(
            items,
            key=lambda item: (item.created_at, item.memory_id),
            reverse=newest_first,
        )


def _map_memory_kind(memory: MemoryItem) -> str:
    source = (memory.source or "").strip()
    if source == V4_SOURCE_SKILL_CANDIDATE:
        return "skill_candidate"
    return V35_TO_V5_KIND.get(memory.memory_kind, "unknown")


def _build_tags(memory: MemoryItem) -> list[str]:
    tags = [
        f"confidence:{memory.confidence:.2f}",
        f"relevance:{memory.confidence:.2f}",
        f"scope:{memory.scope}",
        f"status:{memory.status}",
        f"category:{memory.memory_kind}",
    ]

    if memory.updated_at:
        tags.append(f"updated_at:{memory.updated_at}")

    if memory.contradiction_group:
        tags.append(f"conflict:{memory.contradiction_group}")
        tags.append("conflict_indicator:present")

    if memory.supersedes_id or memory.superseded_by_id:
        tags.append("conflict_indicator:supersession")

    source = memory.source or ""
    if source == V4_SOURCE_CORRECTION:
        tags.append(f"correction_ref:{memory.memory_id}")
        tags.append("lesson_link:correction")
    elif source in {V4_SOURCE_FAILURE_LESSON, V4_SOURCE_SUCCESS_LESSON}:
        tags.append(f"lesson_ref:{memory.memory_id}")
        tags.append("lesson_link:stored")
    elif source == V4_SOURCE_REPLAY_CASE:
        tags.append(f"replay_case_ref:{memory.memory_id}")
    elif source == V4_SOURCE_SKILL_CANDIDATE:
        tags.append("skill_candidate:true")

    if memory.episode_outcome:
        tags.append(f"episode_outcome:{memory.episode_outcome}")

    if _approval_needed(memory):
        tags.append("approval_needed:true")
    else:
        tags.append("approval_needed:false")

    if _sensitivity_flag(memory):
        tags.append(f"sensitivity:{_sensitivity_flag(memory)}")

    return tags


def _build_summary(memory: MemoryItem, tags: list[str]) -> str:
    parts = [memory.summary_text.strip() or memory.title.strip()]
    if memory.title and memory.title not in parts[0]:
        parts.append(f"title={memory.title}")
    if memory.run_id:
        parts.append(f"run_id={memory.run_id}")
    if any(tag.startswith("conflict:") for tag in tags):
        parts.append("conflict_indicator=present")
    if "approval_needed:true" in tags:
        parts.append("approval_needed=true")
    return "; ".join(part for part in parts if part)


def _approval_needed(memory: MemoryItem) -> bool:
    source = memory.source or ""
    if source in {
        V4_SOURCE_CORRECTION,
        V4_SOURCE_SKILL_CANDIDATE,
        V4_SOURCE_REPLAY_CASE,
    }:
        return True
    if memory.status == "rejected":
        return False
    if memory.contradiction_group and memory.status == "active":
        return True
    return False


def _sensitivity_flag(memory: MemoryItem) -> str | None:
    if memory.status == "rejected":
        return "rejected"
    if memory.status == "superseded":
        return "superseded"
    if memory.contradiction_group:
        return "conflicting"
    return None


def _memory_source_reference(memory_path: Path, memory_id: str) -> str:
    return f"memory_store://{memory_path.as_posix()}#memory/{memory_id}"
