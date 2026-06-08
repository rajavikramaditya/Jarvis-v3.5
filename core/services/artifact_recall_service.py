# =========================================================
# FILE: core/services/artifact_recall_service.py
# JARVIS v3.5 - ARTIFACT RECALL SERVICE (DETERMINISTIC)
# =========================================================
#
# CONTRACT:
# - Given a goal, find related prior successful runs + their artifacts.
# - Returns provenance-preserving recall bundle (planner-safe summaries only).
# - Simple deterministic matching over existing MemoryService only.
# - No LLM, embeddings, semantic search, or vector work.
# - Read-only; fail closed on malformed input.
# - Superseded/non-active memory excluded via MemoryService.search() default.
# =========================================================

from core.contracts.memory import MemoryQuery
from core.services.memory import MemoryService


class ArtifactRecallService:
    SERVICE_NAME = "artifact_recall_service"
    DEFAULT_LIMIT = 100
    MAX_BUNDLE_ITEMS = 10
    SUCCESS_OUTCOME = "success"

    def __init__(self, memory_service: MemoryService):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        self.memory_service = memory_service

    def recall(self, goal_input) -> dict:
        goal_key = self._goal_key(goal_input)

        query = MemoryQuery(
            query_text=goal_key,
            memory_kinds=["episodic"],
            scopes=["run"],
            limit=self.DEFAULT_LIMIT,
        )
        bundle = self.memory_service.search(query)

        ranked = self._rank_items(
            [
                item
                for item in bundle.items
                if item.episode_outcome == self.SUCCESS_OUTCOME
                and self._matches_goal(item, goal_key)
            ],
        )

        episodes = []
        artifact_ids = []
        run_ids = []
        bundle_items = []
        for rank, item in enumerate(ranked[: self.MAX_BUNDLE_ITEMS], start=1):
            provenance = self._provenance(item)
            episode = {
                "memory_id": item.memory_id,
                "run_id": item.run_id,
                "artifact_id": item.artifact_id,
                "verification_id": item.verification_id,
                "episode_title": item.episode_title,
                "episode_summary": item.episode_summary,
                "episode_outcome": item.episode_outcome,
                "provenance": provenance,
                "rank": rank,
            }
            episodes.append(episode)
            bundle_items.append(
                {
                    "memory_kind": item.memory_kind,
                    "memory_id": item.memory_id,
                    "summary": item.episode_summary or item.summary_text,
                    "provenance": provenance,
                    "run_id": item.run_id,
                    "artifact_id": item.artifact_id,
                    "rank": rank,
                },
            )
            if item.run_id is not None:
                run_ids.append(item.run_id)
            if item.artifact_id is not None:
                artifact_ids.append(item.artifact_id)

        recall_bundle = self._recall_bundle(goal_key, bundle_items)

        return {
            "service": self.SERVICE_NAME,
            "goal_key": goal_key,
            "count": len(episodes),
            "matched_artifacts": self._dedupe(artifact_ids),
            "matched_runs": self._dedupe(run_ids),
            "episodes": episodes,
            "recall_bundle": recall_bundle,
        }

    def _recall_bundle(self, goal_key: str, items: list) -> dict:
        memory_ids = []
        run_ids = []
        artifact_ids = []
        sources = []
        for item in items:
            provenance = item.get("provenance") or {}
            memory_id = provenance.get("memory_id")
            if memory_id:
                memory_ids.append(memory_id)
            run_id = provenance.get("run_id")
            if run_id:
                run_ids.append(run_id)
            artifact_id = provenance.get("artifact_id")
            if artifact_id:
                artifact_ids.append(artifact_id)
            source = provenance.get("source")
            if source:
                sources.append(source)

        return {
            "goal_key": goal_key,
            "memory_kind": "episodic",
            "count": len(items),
            "items": items,
            "provenance_summary": {
                "memory_ids": self._dedupe(memory_ids),
                "run_ids": self._dedupe(run_ids),
                "artifact_ids": self._dedupe(artifact_ids),
                "sources": self._dedupe(sources),
            },
        }

    def _provenance(self, item) -> dict:
        return {
            "memory_id": item.memory_id,
            "run_id": item.run_id,
            "task_id": item.task_id,
            "action_id": item.action_id,
            "artifact_id": item.artifact_id,
            "verification_id": item.verification_id,
            "source": item.source,
            "confidence": item.confidence,
        }

    def _matches_goal(self, item, goal_key: str) -> bool:
        content = self._normalize_key(item.content_text)
        target = self._normalize_key(goal_key)
        if content and target:
            return content == target
        needle = target or ""
        haystack = " ".join(
            [item.title, item.content_text, item.summary_text],
        ).lower()
        return needle in haystack

    def _rank_items(self, items: list) -> list:
        return sorted(
            items,
            key=lambda item: (
                self._reverse_text(getattr(item, "created_at", "")),
                -float(getattr(item, "confidence", 0.0)),
                getattr(item, "memory_id", ""),
            ),
        )

    def _reverse_text(self, value: str) -> tuple:
        if not isinstance(value, str):
            value = ""
        return tuple(-ord(character) for character in value)

    def _normalize_key(self, value) -> str | None:
        if not isinstance(value, str):
            return None
        text = value.strip().lower()
        return text or None

    def _goal_key(self, goal_input) -> str:
        if not isinstance(goal_input, dict):
            raise ValueError("goal_input_must_be_dict")

        goal = goal_input.get("goal")
        if goal is None or not str(goal).strip():
            raise ValueError("goal_required")

        path = goal_input.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("path_must_be_text")

        operation = str(goal).strip()
        return f"{operation} {path.strip()}".strip()

    def _dedupe(self, values) -> list:
        seen = set()
        ordered = []
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            ordered.append(value)
        return ordered
