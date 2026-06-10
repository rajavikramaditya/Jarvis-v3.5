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
    json_summary = _summary_from_json_payload(memory.summary_text)
    if json_summary is not None:
        return json_summary

    label = _owner_summary_label(memory)
    subject = _memory_subject(memory)
    run_ref = _short_run_id(memory.run_id)
    line = f"{label} — {subject}"
    if run_ref:
        line = f"{line} (run {run_ref})"
    if any(tag.startswith("conflict:") for tag in tags):
        line = f"{line} [conflict]"
    if "approval_needed:true" in tags:
        line = f"{line} [approval needed]"
    return line


def _summary_from_json_payload(summary_text: str) -> str | None:
    text = (summary_text or "").strip()
    if not text.startswith("{"):
        return None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return _summary_from_json_fragment(text)
    if not isinstance(payload, dict):
        return None

    goal_key = payload.get("goal_key") or payload.get("workflow") or payload.get("path")
    if goal_key:
        return f"Skill candidate — {goal_key}"
    return "Structured memory record"


def _summary_from_json_fragment(text: str) -> str | None:
    if '"goal_key"' not in text:
        return None
    marker = '"goal_key":'
    start = text.find(marker)
    if start < 0:
        return None
    fragment = text[start + len(marker) :].strip()
    if not fragment.startswith('"'):
        return None
    end = fragment.find('"', 1)
    if end < 0:
        return None
    goal_key = fragment[1:end].strip()
    if goal_key:
        return f"Skill candidate — {goal_key}"
    return "Structured memory record"


def _owner_summary_label(memory: MemoryItem) -> str:
    source = (memory.source or "").strip()
    if source == V4_SOURCE_SKILL_CANDIDATE:
        return "Skill candidate"
    if source == V4_SOURCE_REPLAY_CASE or (memory.title or "").startswith("replay:"):
        return "Replay success"
    if source == V4_SOURCE_CORRECTION or (memory.title or "").startswith("correction:"):
        return "Correction"
    if memory.memory_kind == "working":
        return "Current session focus"
    if memory.memory_kind == "episodic":
        if memory.episode_outcome == "success":
            return "Goal succeeded"
        return "Episodic memory"
    if memory.memory_kind == "procedural":
        return "Procedural memory"
    return memory.memory_kind.replace("_", " ").title()


def _memory_subject(memory: MemoryItem) -> str:
    source = (memory.source or "").strip()
    title = (memory.title or "").strip()
    field_order = (memory.summary_text, memory.content_text, memory.title)
    if source in {V4_SOURCE_CORRECTION, V4_SOURCE_REPLAY_CASE} or title.startswith(
        ("correction:", "replay:"),
    ):
        field_order = (memory.title, memory.summary_text, memory.content_text)

    candidates: list[str] = []
    for raw in field_order:
        cleaned = _strip_memory_prefixes(str(raw or "").strip())
        if not cleaned or cleaned.startswith("{"):
            continue
        if cleaned not in candidates:
            candidates.append(cleaned)

    if not candidates:
        return "memory item"

    generic_labels = {"current session focus", "run focus", "memory item"}
    if len(candidates) > 1 and candidates[0].lower() in generic_labels:
        return candidates[1]
    return candidates[0]


def _strip_memory_prefixes(text: str) -> str:
    cleaned = text.strip()
    for prefix in (
        "Goal: ",
        "Run focus: ",
        "Current session focus: ",
        "replay:success:",
        "replay:",
        "correction:",
        "success: ",
    ):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
    return cleaned


def _short_run_id(run_id: str | None) -> str | None:
    if not run_id:
        return None
    run_id = str(run_id).strip()
    if not run_id:
        return None
    return run_id[:8]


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
