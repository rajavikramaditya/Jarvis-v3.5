# =========================================================
# FILE: core/services/memory_cache.py
# JARVIS v3.5 - MEMORY RETRIEVAL CACHE
# =========================================================
#
# CONTRACT:
# - Optional in-memory retrieval cache only
# - No persistence, memory writes, semantic search, embeddings, LLM calls, or runtime integration
# =========================================================


class MemoryCache:
    def __init__(self):
        self._items = {}

    def get(self, key):
        return self._items.get(key)

    def put(self, key, value):
        self._items[key] = value
        return value

    def clear(self):
        self._items.clear()
