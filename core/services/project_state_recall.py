# =========================================================
# FILE: core/services/project_state_recall.py
# JARVIS v3.5 - PROJECT STATE RECALL FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic project-scoped memory recall over memory retrieval boundary only
# - No memory writes, embeddings, vector search, LLM calls, extraction, or runtime integration
# =========================================================

from core.contracts.memory import MemoryBundle, MemoryQuery
from core.services.memory_pipeline import MemoryRetrievalPipeline


class ProjectStateRecallService:
    def __init__(self, pipeline: MemoryRetrievalPipeline):
        if not isinstance(pipeline, MemoryRetrievalPipeline):
            raise ValueError("pipeline_must_be_memory_retrieval_pipeline")
        self.pipeline = pipeline

    def recall_project_state(self, project_id: str | None = None) -> dict:
        if project_id is not None and (
            not isinstance(project_id, str) or not project_id.strip()
        ):
            raise ValueError("invalid_project_id")

        normalized_project_id = project_id.strip() if project_id is not None else None
        items = [
            item
            for item in self._project_items()
            if self._matches_project_id(item, normalized_project_id)
        ]
        bundle = MemoryBundle(
            query=MemoryQuery(
                query_text="project state",
                memory_kinds=["semantic", "episodic", "profile"],
                scopes=["project"],
                limit=1000,
            ),
            items=items,
            total_found=len(items),
        )

        return {
            "project_id": normalized_project_id,
            "memory_ids": [item.memory_id for item in bundle.items],
            "memory_count": len(bundle.items),
            "facts": [
                self._fact_from_item(item)
                for item in bundle.items
                if item.memory_kind == "semantic"
            ],
            "episodes": [
                self._episode_from_item(item)
                for item in bundle.items
                if item.memory_kind == "episodic"
            ],
            "preferences": self._preferences_from_items(bundle.items),
            "provenance_summary": dict(bundle.provenance_summary),
        }

    def _project_items(self):
        items = []
        for memory_kind in ["semantic", "episodic", "profile"]:
            items.extend(self.pipeline.memory_service.list_by_kind(memory_kind))

        return [
            item
            for item in items
            if item.scope == "project"
        ]

    def _matches_project_id(self, item, project_id):
        if project_id is None:
            return True

        return self._project_id_for_item(item) == project_id

    def _project_id_for_item(self, item):
        value = getattr(item, "project_id", None)
        if value is not None:
            return value

        metadata = getattr(item, "metadata", None)
        if isinstance(metadata, dict):
            value = metadata.get("project_id")
            if value is not None:
                return value

        return None

    def _fact_from_item(self, item):
        return {
            "memory_id": item.memory_id,
            "title": item.title,
            "content_text": item.content_text,
            "summary_text": item.summary_text,
            "confidence": item.confidence,
        }

    def _episode_from_item(self, item):
        return {
            "memory_id": item.memory_id,
            "episode_id": item.episode_id,
            "episode_title": item.episode_title,
            "episode_summary": item.episode_summary,
            "episode_outcome": item.episode_outcome,
        }

    def _preferences_from_items(self, items):
        preferences = {}

        for item in items:
            if item.memory_kind != "profile":
                continue
            if item.preference_key is None:
                continue

            preferences[item.preference_key] = item.preference_value

        return preferences
