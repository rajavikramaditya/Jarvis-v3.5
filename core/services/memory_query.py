# =========================================================
# FILE: core/services/memory_query.py
# JARVIS v3.5 - MEMORY QUERY SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Read-only deterministic retrieval layer over MemoryService
# - No embeddings, semantic search, LLM calls, runtime integration, or legacy memory imports
# =========================================================

from core.contracts.memory import MemoryBundle, MemoryQuery
from core.services.memory import MemoryService


class MemoryQueryService:
    def __init__(self, memory_service: MemoryService):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        self.memory_service = memory_service

    def retrieve(self, query: MemoryQuery) -> MemoryBundle:
        if not isinstance(query, MemoryQuery):
            raise ValueError("query_must_be_memory_query")

        bundle = self.memory_service.search(query)
        items = self._filter_by_status(bundle.items, query)
        ordered = sorted(items, key=self._sort_key)
        limit = self._limit(query)

        return MemoryBundle(
            query=bundle.query,
            items=ordered[:limit],
            total_found=bundle.total_found,
        )

    def _filter_by_status(self, items, query):
        if self._include_non_active(query):
            return list(items)

        return [
            item
            for item in items
            if getattr(item, "status", "active") == "active"
        ]

    def _include_non_active(self, query):
        return bool(getattr(query, "include_non_active", False))

    def _sort_key(self, item):
        return (
            0 if bool(getattr(item, "verified", False)) else 1,
            -float(getattr(item, "confidence", 0.0)),
            self._reverse_text(getattr(item, "created_at", "")),
            getattr(item, "memory_id", ""),
        )

    def _limit(self, query):
        value = getattr(query, "limit", None)
        if value is None:
            value = getattr(query, "max_results", None)
        if isinstance(value, int) and value > 0:
            return value
        return len(query.memory_kinds) + len(query.scopes) + 1000000

    def _reverse_text(self, value):
        if not isinstance(value, str):
            value = ""
        return tuple(-ord(character) for character in value)
