# =========================================================
# FILE: core/services/episodic_recall.py
# JARVIS v3.5 - EPISODIC RECALL FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic episodic memory recall over memory context boundary only
# - No memory writes, summary generation, extraction, semantic retrieval, or runtime integration
# =========================================================

from core.services.memory_context import MemoryContextService


class EpisodicRecallService:
    def __init__(self, context_service: MemoryContextService):
        if not isinstance(context_service, MemoryContextService):
            raise ValueError("context_service_must_be_memory_context_service")
        self.context_service = context_service

    def recall_episodes(self) -> dict:
        items = self._retrieve_episodic_items()
        episodes = [self._episode_from_item(item) for item in items]

        return {
            "episodes": episodes,
            "count": len(episodes),
            "memory_ids": [episode["memory_id"] for episode in episodes],
        }

    def recall_episode(self, episode_id: str) -> dict | None:
        if not isinstance(episode_id, str) or not episode_id.strip():
            raise ValueError("missing_episode_id")

        normalized_episode_id = episode_id.strip()
        for episode in self.recall_episodes()["episodes"]:
            if episode["episode_id"] == normalized_episode_id:
                return episode

        return None

    def _retrieve_episodic_items(self):
        return self.context_service.pipeline.memory_service.list_by_kind("episodic")

    def _episode_from_item(self, item):
        return {
            "memory_id": item.memory_id,
            "episode_id": item.episode_id,
            "episode_title": item.episode_title,
            "episode_summary": item.episode_summary,
            "episode_outcome": item.episode_outcome,
        }
