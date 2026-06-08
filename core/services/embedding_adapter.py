# =========================================================
# FILE: core/services/embedding_adapter.py
# JARVIS v3.5 - EMBEDDING ADAPTER SEAM (Phase 15)
# =========================================================
#
# CONTRACT:
# - Text -> vector embedding protocol for local/offline recall enhancement.
# - Deterministic fallback requires no external model binaries.
# - No network calls, LLM reasoning, or runtime store integration.
# =========================================================

import hashlib
import math
import struct


DEFAULT_DIMENSIONS = 32
BACKEND_DETERMINISTIC = "deterministic_fallback"
BACKEND_LOCAL = "local"


class EmbeddingAdapter:
    backend = "abstract"

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError("embed_must_be_implemented")

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not isinstance(texts, list):
            raise ValueError("texts_must_be_list")
        return [self.embed(text) for text in texts]

    def is_available(self) -> bool:
        return True

    def backend_name(self) -> str:
        return self.backend

    @staticmethod
    def cosine_similarity(left: list[float], right: list[float]) -> float:
        if not left or not right or len(left) != len(right):
            return 0.0
        dot = sum(a * b for a, b in zip(left, right))
        norm_left = math.sqrt(sum(a * a for a in left))
        norm_right = math.sqrt(sum(b * b for b in right))
        if norm_left == 0.0 or norm_right == 0.0:
            return 0.0
        return dot / (norm_left * norm_right)


class DeterministicFallbackEmbeddingAdapter(EmbeddingAdapter):
    backend = BACKEND_DETERMINISTIC

    def __init__(self, *, dimensions=DEFAULT_DIMENSIONS):
        if not isinstance(dimensions, int) or dimensions < 4:
            raise ValueError("dimensions_must_be_positive_int")
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        if not isinstance(text, str):
            raise ValueError("text_must_be_str")
        normalized = text.strip().lower()
        digest = hashlib.sha256(normalized.encode("utf-8")).digest()
        values = []
        for index in range(self.dimensions):
            start = (index * 4) % len(digest)
            chunk = digest[start : start + 4]
            if len(chunk) < 4:
                chunk = (chunk + digest)[:4]
            number = struct.unpack(">I", chunk)[0]
            values.append((number / (2**31)) - 1.0)
        return values


class LocalEmbeddingAdapter(EmbeddingAdapter):
    """Local model seam; delegates to deterministic fallback until wired."""

    backend = BACKEND_LOCAL

    def __init__(
        self,
        *,
        provider=None,
        fallback: EmbeddingAdapter | None = None,
    ):
        self.provider = provider
        self.fallback = fallback or DeterministicFallbackEmbeddingAdapter()
        self._active_backend = BACKEND_DETERMINISTIC

    def embed(self, text: str) -> list[float]:
        if self.provider is not None:
            if hasattr(self.provider, "encode"):
                vector = self.provider.encode(text)
            elif hasattr(self.provider, "embed"):
                vector = self.provider.embed(text)
            else:
                vector = None
            if isinstance(vector, list) and vector:
                self._active_backend = "provider"
                return [float(value) for value in vector]
        self._active_backend = self.fallback.backend_name()
        return self.fallback.embed(text)

    def backend_name(self) -> str:
        if self.provider is not None and (
            hasattr(self.provider, "encode") or hasattr(self.provider, "embed")
        ):
            return "provider"
        return self.fallback.backend_name()

    def is_available(self) -> bool:
        return True
