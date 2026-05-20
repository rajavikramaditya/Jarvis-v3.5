# =========================================================
# FILE: ai/embedding_provider.py
# JARVIS v3.5 — LOCAL EMBEDDING PROVIDER
# =========================================================
#
# CONTRACT:
# - Direct user I/O nahi
# - Final response nahi
# - Intent/routing decide nahi karega
# - Sirf text -> vector embeddings dega
# - Offline-first
# - Model missing ho to system crash nahi karega
# - Future me multiple embedding backends support karega
# =========================================================

import os
import json
import hashlib
from datetime import datetime


class EmbeddingProvider:
    VERSION = "3.5-local-embedding-provider"

    def __init__(
        self,
        diagnostics=None,
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        cache_path="data/embedding_cache.json",
        auto_load=True,
    ):
        self.diagnostics = diagnostics
        self.model_name = model_name
        self.cache_path = cache_path
        self.model = None
        self.backend = None
        self.available = False

        self.cache = {}
        self._load_cache()

        if auto_load:
            self.load_model()

        print("\nEMBEDDING PROVIDER READY")

    # =====================================================
    # PUBLIC API
    # =====================================================

    def load_model(self):
        self._track("load_model")

        try:
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer(self.model_name)
            self.backend = "sentence_transformers"
            self.available = True

            return self._packet(
                success=True,
                operation="load_model",
                data={
                    "backend": self.backend,
                    "model_name": self.model_name,
                },
            )

        except Exception as e:
            self.model = None
            self.backend = None
            self.available = False
            self._track("load_model", success=False, error=str(e))

            return self._packet(
                success=False,
                operation="load_model",
                reason=str(e),
                data={
                    "model_name": self.model_name,
                    "install_hint": "pip install sentence-transformers",
                },
            )

    def encode(self, text):
        self._track("encode")

        text = str(text or "").strip()

        if not text:
            return None

        cache_key = self._cache_key(text)

        if cache_key in self.cache:
            return self.cache[cache_key]

        if not self.available or not self.model:
            return None

        try:
            vector = self.model.encode(text, normalize_embeddings=True)
            vector = [float(x) for x in vector]

            self.cache[cache_key] = vector
            self._save_cache()

            return vector

        except Exception as e:
            self._track("encode", success=False, error=str(e))
            return None

    def encode_batch(self, texts):
        self._track("encode_batch")

        if not isinstance(texts, list):
            return []

        results = []

        for text in texts:
            results.append(self.encode(text))

        return results

    def similarity(self, text_a, text_b):
        self._track("similarity")

        a = self.encode(text_a)
        b = self.encode(text_b)

        if not a or not b:
            return 0.0

        return self.cosine_similarity(a, b)

    def cosine_similarity(self, vector_a, vector_b):
        if not vector_a or not vector_b:
            return 0.0

        if len(vector_a) != len(vector_b):
            return 0.0

        try:
            dot = sum(a * b for a, b in zip(vector_a, vector_b))
            norm_a = sum(a * a for a in vector_a) ** 0.5
            norm_b = sum(b * b for b in vector_b) ** 0.5

            if norm_a == 0 or norm_b == 0:
                return 0.0

            return dot / (norm_a * norm_b)

        except Exception:
            return 0.0

    def health(self):
        self._track("health")

        return {
            "type": "embedding_provider_health",
            "source": "embedding_provider",
            "success": True,
            "available": bool(self.available),
            "backend": self.backend,
            "model_name": self.model_name,
            "cache_items": len(self.cache),
            "cache_path": self.cache_path,
            "created_at": self._now(),
        }

    # =====================================================
    # CACHE
    # =====================================================

    def _load_cache(self):
        try:
            parent = os.path.dirname(self.cache_path)
            if parent:
                os.makedirs(parent, exist_ok=True)

            if not os.path.exists(self.cache_path):
                self.cache = {}
                return

            with open(self.cache_path, "r", encoding="utf-8") as f:
                raw = json.load(f)

            if isinstance(raw, dict):
                self.cache = raw
            else:
                self.cache = {}

        except Exception:
            self.cache = {}

    def _save_cache(self):
        try:
            parent = os.path.dirname(self.cache_path)
            if parent:
                os.makedirs(parent, exist_ok=True)

            with open(self.cache_path, "w", encoding="utf-8") as f:
                json.dump(self.cache, f)

        except Exception as e:
            self._track("_save_cache", success=False, error=str(e))

    def _cache_key(self, text):
        raw = f"{self.model_name}:{text}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    # =====================================================
    # PACKETS / DIAGNOSTICS
    # =====================================================

    def _packet(self, success, operation, reason=None, data=None):
        return {
            "type": "embedding_provider_packet",
            "source": "embedding_provider",
            "success": bool(success),
            "operation": operation,
            "reason": reason,
            "data": data or {},
            "created_at": self._now(),
        }

    def _now(self):
        return datetime.now().isoformat()

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="embedding_provider",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
