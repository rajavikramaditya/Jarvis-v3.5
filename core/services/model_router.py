# =========================================================
# FILE: core/services/model_router.py
# JARVIS v3.5 - MODEL ROUTER (Phase 15)
# =========================================================
#
# CONTRACT:
# - Route recall/embedding tasks between lexical-only and embedding paths.
# - Default to lexical recall; embedding optional via explicit request.
# - Deterministic fallback when no local model provider is wired.
# =========================================================

from core.services.embedding_adapter import (
    DeterministicFallbackEmbeddingAdapter,
    EmbeddingAdapter,
)


class ModelRouter:
    SERVICE_NAME = "model_router"
    ROUTE_LEXICAL = "lexical"
    ROUTE_EMBEDDING = "embedding"
    ROUTE_FALLBACK = "fallback"

    def __init__(
        self,
        embedding_adapter: EmbeddingAdapter | None = None,
        *,
        prefer_embedding: bool = False,
    ):
        if embedding_adapter is not None and not isinstance(
            embedding_adapter,
            EmbeddingAdapter,
        ):
            raise ValueError("embedding_adapter_must_be_embedding_adapter")
        self.embedding_adapter = (
            embedding_adapter or DeterministicFallbackEmbeddingAdapter()
        )
        self.prefer_embedding = prefer_embedding

    def route_recall(self, *, embedding_enabled: bool = False) -> dict:
        if not embedding_enabled and not self.prefer_embedding:
            return {
                "route": self.ROUTE_LEXICAL,
                "backend": "none",
                "embedding_enabled": False,
            }

        backend = self.embedding_adapter.backend_name()
        if backend == DeterministicFallbackEmbeddingAdapter.backend:
            route = self.ROUTE_FALLBACK
        else:
            route = self.ROUTE_EMBEDDING

        return {
            "route": route,
            "backend": backend,
            "embedding_enabled": True,
        }

    def embed_text(self, text: str, *, embedding_enabled: bool = True) -> dict:
        if not isinstance(text, str):
            raise ValueError("text_must_be_str")

        route = self.route_recall(embedding_enabled=embedding_enabled)
        if route["route"] == self.ROUTE_LEXICAL:
            return {
                **route,
                "vector": [],
                "dimensions": 0,
            }

        vector = self.embedding_adapter.embed(text)
        return {
            **route,
            "vector": vector,
            "dimensions": len(vector),
        }
