# =========================================================
# FILE: core/memory_retriever.py
# JARVIS v3.5 — MEMORY RETRIEVER
# =========================================================
#
# CONTRACT:
# - Direct user response nahi
# - Memory save nahi
# - Sirf relevant memory retrieve/rank karega
# - Reasoning/context ke liye memory packet dega
# =========================================================


class MemoryRetriever:
    VERSION = "3.5-memory-retriever"

    def __init__(
        self,
        memory=None,
        semantic_engine=None,
        diagnostics=None,
        max_results=5,
        min_score=0.25,
    ):
        self.memory = memory
        self.semantic_engine = semantic_engine
        self.diagnostics = diagnostics
        self.max_results = max_results
        self.min_score = min_score
        print("\nMEMORY RETRIEVER READY")

    def retrieve(self, query, memory_type=None, context=None):
        self._track("retrieve")

        query = str(query or "").strip()

        if not query:
            return self._packet(
                success=False,
                reason="empty_query",
                memories=[],
            )

        raw_items = self._fetch_raw_memories(query, memory_type=memory_type)
        ranked = self._rank(query, raw_items)

        filtered = [
            item for item in ranked if item.get("score", 0.0) >= self.min_score
        ][: self.max_results]

        return self._packet(
            success=bool(filtered),
            reason=None if filtered else "no_relevant_memory",
            memories=filtered,
        )

    def _fetch_raw_memories(self, query, memory_type=None):
        if not self.memory:
            return []

        try:
            if hasattr(self.memory, "recall"):
                try:
                    result = self.memory.recall(
                        query,
                        memory_type=memory_type,
                        limit=self.max_results * 3,
                    )
                except TypeError:
                    result = self.memory.recall(query)

            elif hasattr(self.memory, "search"):
                try:
                    result = self.memory.search(
                        query,
                        memory_type=memory_type,
                        limit=self.max_results * 3,
                    )
                except TypeError:
                    result = self.memory.search(query)

            elif hasattr(self.memory, "all"):
                result = self.memory.all()

            else:
                return []

            return self._normalize_items(result)

        except Exception as e:
            self._track("_fetch_raw_memories", success=False, error=str(e))
            return []

    def _normalize_items(self, result):
        if not result:
            return []

        if isinstance(result, list):
            return result

        if isinstance(result, dict):
            for key in ["results", "memories", "items", "data"]:
                value = result.get(key)
                if isinstance(value, list):
                    return value

            if result.get("content") or result.get("text"):
                return [result]

        return []

    def _rank(self, query, items):
        ranked = []

        for item in items:
            text = self._item_text(item)
            score = self._score(query, text, item)

            normalized = {
                "content": text,
                "score": score,
                "memory_type": self._item_get(item, "memory_type"),
                "source": self._item_get(item, "source") or "memory_system",
                "raw": item,
            }

            ranked.append(normalized)

        ranked.sort(key=lambda x: x.get("score", 0.0), reverse=True)
        return ranked

    def _score(self, query, text, item):
        if not text:
            return 0.0

        lexical = self._lexical_score(query, text)
        semantic = 0.0

        if self.semantic_engine and hasattr(self.semantic_engine, "similarity"):
            try:
                semantic = float(self.semantic_engine.similarity(query, text))
            except Exception:
                semantic = 0.0

        if (
            semantic <= 0
            and self.semantic_engine
            and hasattr(self.semantic_engine, "embedding_similarity")
        ):
            try:
                qv = self.semantic_engine._embed(query)
                tv = self.semantic_engine._embed(text)
                semantic = float(self.semantic_engine.embedding_similarity(qv, tv))
            except Exception:
                semantic = 0.0

        importance = self._safe_float(self._item_get(item, "importance"), 0.5)
        confidence = self._safe_float(self._item_get(item, "confidence"), 0.5)

        return round(
            (lexical * 0.30)
            + (semantic * 0.45)
            + (importance * 0.15)
            + (confidence * 0.10),
            4,
        )

    def _lexical_score(self, query, text):
        q = set(str(query or "").lower().split())
        t = set(str(text or "").lower().split())

        if not q or not t:
            return 0.0

        return len(q & t) / max(len(q), 1)

    def _item_text(self, item):
        if isinstance(item, str):
            return item

        if isinstance(item, dict):
            for key in ["content", "text", "value", "memory", "summary"]:
                value = item.get(key)
                if value:
                    return str(value)

        return str(item or "")

    def _item_get(self, item, key):
        if isinstance(item, dict):
            return item.get(key)
        return None

    def _safe_float(self, value, default):
        try:
            return float(value)
        except Exception:
            return default

    def _packet(self, success, reason=None, memories=None):
        return {
            "type": "memory_retrieval",
            "source": "memory_retriever",
            "success": bool(success),
            "reason": reason,
            "memories": memories or [],
            "count": len(memories or []),
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="memory_retriever",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
