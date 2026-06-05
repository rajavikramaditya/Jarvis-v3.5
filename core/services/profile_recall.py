# =========================================================
# FILE: core/services/profile_recall.py
# JARVIS v3.5 - PROFILE RECALL FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic profile/preference recall over memory context boundary only
# - No memory writes, extraction, inference, semantic retrieval, or runtime integration
# =========================================================

from core.contracts.memory import MemoryQuery
from core.services.memory_context import MemoryContextService


class ProfileRecallService:
    def __init__(self, context_service: MemoryContextService):
        if not isinstance(context_service, MemoryContextService):
            raise ValueError("context_service_must_be_memory_context_service")
        self.context_service = context_service

    def recall_preferences(self, category: str | None = None) -> dict:
        if category is not None and (
            not isinstance(category, str) or not category.strip()
        ):
            raise ValueError("invalid_preference_category")

        normalized_category = category.strip() if category is not None else None
        query = MemoryQuery(
            query_text="preference",
            memory_kinds=["profile"],
            scopes=[],
            limit=1000,
        )
        bundle = self.context_service.pipeline.retrieve(query)
        preferences = {}
        memory_ids = []

        for item in bundle.items:
            if normalized_category is not None:
                if item.preference_category != normalized_category:
                    continue

            if item.preference_key is None:
                continue

            preferences[item.preference_key] = item.preference_value
            memory_ids.append(item.memory_id)

        return {
            "preferences": preferences,
            "count": len(preferences),
            "category": normalized_category,
            "memory_ids": memory_ids,
        }
