# =========================================================
# FILE: core/services/runtime_experience_index.py
# JARVIS v3.5 - RUNTIME EXPERIENCE INDEX (CP178)
# =========================================================
#
# CONTRACT:
# - Index completed verified runs from existing episodic memory only.
# - Expose deterministic lookup by goal (same goal_key as ArtifactRecallService).
# - Read-only; no new persistence engines; no RuntimeStore/AgentRuntime changes.
# - No LLM, embeddings, vector search, or pgvector.
# =========================================================

from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService


class RuntimeExperienceIndex:
    SERVICE_NAME = "runtime_experience_index"
    SUCCESS_OUTCOME = "success"

    def __init__(
        self,
        memory_service: MemoryService,
        recall_service: ArtifactRecallService | None = None,
    ):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if recall_service is not None and not isinstance(
            recall_service,
            ArtifactRecallService,
        ):
            raise ValueError("recall_service_must_be_artifact_recall_service")

        self.memory_service = memory_service
        self.recall_service = recall_service or ArtifactRecallService(memory_service)

    def lookup(self, goal_input) -> dict:
        recall = self.recall_service.recall(goal_input)
        entries = list(recall["episodes"])

        return {
            "service": self.SERVICE_NAME,
            "goal_key": recall["goal_key"],
            "count": len(entries),
            "matched_runs": list(recall["matched_runs"]),
            "matched_artifacts": list(recall["matched_artifacts"]),
            "entries": entries,
            "recall_bundle": recall["recall_bundle"],
        }

    def index_all(self) -> dict:
        grouped = {}
        for item in self.memory_service.list_by_kind("episodic"):
            if item.episode_outcome != self.SUCCESS_OUTCOME:
                continue
            goal_key = self._normalize_key(item.content_text)
            if not goal_key:
                continue
            grouped.setdefault(goal_key, []).append(self._entry_from_item(item))

        total = sum(len(entries) for entries in grouped.values())
        return {
            "service": self.SERVICE_NAME,
            "goal_count": len(grouped),
            "entry_count": total,
            "by_goal": grouped,
        }

    def _entries_for_goal(self, goal_key: str) -> list:
        needle = goal_key.strip().lower()
        entries = []
        for item in self.memory_service.list_by_kind("episodic"):
            if item.episode_outcome != self.SUCCESS_OUTCOME:
                continue
            haystack = " ".join(
                [item.title, item.content_text, item.summary_text],
            ).lower()
            if needle not in haystack:
                continue
            entries.append(self._entry_from_item(item))
        return entries

    def _entry_from_item(self, item) -> dict:
        return {
            "memory_id": item.memory_id,
            "run_id": item.run_id,
            "artifact_id": item.artifact_id,
            "verification_id": item.verification_id,
            "episode_title": item.episode_title,
            "episode_summary": item.episode_summary,
            "episode_outcome": item.episode_outcome,
            "goal_key": self._normalize_key(item.content_text),
            "provenance": {
                "memory_id": item.memory_id,
                "run_id": item.run_id,
                "task_id": item.task_id,
                "action_id": item.action_id,
                "artifact_id": item.artifact_id,
                "verification_id": item.verification_id,
                "source": item.source,
                "confidence": item.confidence,
            },
        }

    def _normalize_key(self, value) -> str | None:
        if not isinstance(value, str):
            return None
        text = value.strip()
        return text or None
