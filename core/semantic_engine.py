# =========================================================
# FILE: core/semantic_engine.py
# JARVIS v3.5 — GENERIC SEMANTIC MATCHING ENGINE
# =========================================================
#
# CONTRACT:
# - Final response nahi
# - Memory save nahi
# - Intent execute nahi
# - Action execute nahi
# - Generic semantic ranking/matching only
#
# PURPOSE:
# - Memories rank karna
# - Semantic candidates rank karna
# - Capabilities / knowledge / plan strategies match karna
# - Future embeddings/local transformer yahin plug hoga
# =========================================================

import re
import math
import json


class SemanticEngine:
    VERSION = "3.5-generic-semantic-engine"

    def __init__(self, diagnostics=None, embedding_model=None):
        self.diagnostics = diagnostics
        self.embedding_model = embedding_model
        print("\nSEMANTIC ENGINE READY")

    # =====================================================
    # GENERIC CANDIDATE MATCHING
    # =====================================================

    def rank_candidates(
        self,
        query,
        candidates,
        text_fields=None,
        id_field="id",
        limit=10,
    ):
        self._track("rank_candidates")

        q = self.clean_text(query)

        if not q:
            return []

        text_fields = text_fields or [
            "name",
            "title",
            "description",
            "summary",
            "content",
            "domain",
            "tags",
            "examples",
            "signals",
        ]

        ranked = []
        query_embedding = self._embed(q)

        for index, candidate in enumerate(candidates or []):
            if not isinstance(candidate, dict):
                continue

            candidate_text = self._candidate_text(candidate, text_fields)

            if not candidate_text:
                continue

            keyword_score = self.keyword_similarity(q, candidate_text)

            candidate_embedding = candidate.get("embedding")

            if not candidate_embedding:
                candidate_embedding = self._embed(candidate_text)

            semantic_score = self.embedding_similarity(
                query_embedding,
                candidate_embedding,
            )

            metadata_score = self._metadata_score(candidate)

            final_score = (
                keyword_score * 0.55 + semantic_score * 0.35 + metadata_score * 0.10
            )

            item = dict(candidate)
            item["_match_id"] = candidate.get(id_field, candidate.get("name", index))
            item["_keyword_score"] = round(keyword_score, 4)
            item["_semantic_score"] = round(semantic_score, 4)
            item["_metadata_score"] = round(metadata_score, 4)
            item["_final_score"] = round(final_score, 4)
            item["_matched_text"] = candidate_text[:500]

            ranked.append(item)

        ranked.sort(key=lambda x: x.get("_final_score", 0.0), reverse=True)

        return ranked[: int(limit)]

    def best_match(
        self,
        query,
        candidates,
        text_fields=None,
        id_field="id",
        threshold=0.35,
    ):
        self._track("best_match")

        ranked = self.rank_candidates(
            query=query,
            candidates=candidates,
            text_fields=text_fields,
            id_field=id_field,
            limit=5,
        )

        if not ranked:
            return {
                "type": "semantic_match",
                "source": "semantic_engine",
                "success": False,
                "best": None,
                "score": 0.0,
                "reason": "no_candidates",
                "candidates": [],
            }

        best = ranked[0]
        score = float(best.get("_final_score", 0.0))

        return {
            "type": "semantic_match",
            "source": "semantic_engine",
            "success": score >= float(threshold),
            "best": best if score >= float(threshold) else None,
            "score": score,
            "reason": None if score >= float(threshold) else "below_threshold",
            "candidates": ranked,
        }

    # =====================================================
    # BACKWARD COMPATIBILITY: MEMORY RANKING
    # =====================================================

    def rank_memories(self, query, memories, limit=10):
        self._track("rank_memories")

        ranked = self.rank_candidates(
            query=query,
            candidates=memories or [],
            text_fields=["content", "memory_type", "metadata"],
            id_field="id",
            limit=limit,
        )

        final = []

        for item in ranked:
            memory = dict(item)
            score = int(float(memory.get("_final_score", 0.0)) * 100)

            memory["local_semantic_score"] = int(
                float(memory.get("_keyword_score", 0.0)) * 100
            )
            memory["semantic_score"] = int(
                float(memory.get("_semantic_score", 0.0)) * 100
            )
            memory["semantic_final_score"] = score
            memory["final_score"] = max(
                int(memory.get("final_score", 0) or 0),
                score,
            )

            final.append(memory)

        return final

    # =====================================================
    # SIMILARITY
    # =====================================================

    def similarity(self, text_a, text_b):
        self._track("similarity")

        a = self.clean_text(text_a)
        b = self.clean_text(text_b)

        if not a or not b:
            return 0

        return int(self.keyword_similarity(a, b) * 100)

    def keyword_similarity(self, text_a, text_b):
        a_words = self.keywords(text_a)
        b_words = self.keywords(text_b)

        if not a_words or not b_words:
            return 0.0

        overlap = a_words & b_words
        union = a_words | b_words

        jaccard = len(overlap) / max(len(union), 1)
        query_coverage = len(overlap) / max(len(a_words), 1)
        candidate_coverage = len(overlap) / max(len(b_words), 1)

        return max(
            jaccard,
            query_coverage * 0.85,
            candidate_coverage * 0.65,
        )

    def embedding_similarity(self, query_embedding, candidate_embedding):
        if not query_embedding or not candidate_embedding:
            return 0.0

        try:
            if isinstance(candidate_embedding, str):
                candidate_embedding = json.loads(candidate_embedding)

            if len(query_embedding) != len(candidate_embedding):
                return 0.0

            dot = sum(a * b for a, b in zip(query_embedding, candidate_embedding))
            norm_a = math.sqrt(sum(a * a for a in query_embedding))
            norm_b = math.sqrt(sum(b * b for b in candidate_embedding))

            if norm_a == 0 or norm_b == 0:
                return 0.0

            return dot / (norm_a * norm_b)

        except Exception:
            return 0.0

    # =====================================================
    # TEXT PROCESSING
    # =====================================================

    def clean_text(self, text):
        self._track("clean_text")

        text = str(text or "").lower().strip()
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def keywords(self, text):
        self._track("keywords")

        text = self.clean_text(text)

        stopwords = {
            "hai",
            "h",
            "ho",
            "hu",
            "hun",
            "ka",
            "ki",
            "ke",
            "ko",
            "me",
            "mein",
            "main",
            "mujhe",
            "mera",
            "meri",
            "mere",
            "tum",
            "tumhe",
            "tumko",
            "tumhara",
            "kya",
            "kaise",
            "kyu",
            "what",
            "is",
            "are",
            "the",
            "a",
            "an",
            "i",
            "my",
            "you",
            "your",
            "to",
            "of",
            "in",
            "on",
            "for",
            "and",
            "or",
            "do",
            "does",
            "batao",
            "tell",
            "about",
            "please",
            "kar",
            "karo",
            "banao",
            "create",
        }

        words = set()

        for word in text.split():
            if len(word) <= 1:
                continue
            if word in stopwords:
                continue
            words.add(word)

        return words

    def _candidate_text(self, candidate, text_fields):
        chunks = []

        for field in text_fields:
            value = candidate.get(field)

            if value is None:
                continue

            if isinstance(value, (list, tuple, set)):
                chunks.append(" ".join(str(x) for x in value))
            elif isinstance(value, dict):
                chunks.append(" ".join(f"{k} {v}" for k, v in value.items()))
            else:
                chunks.append(str(value))

        return self.clean_text(" ".join(chunks))

    # =====================================================
    # FUTURE EMBEDDING HOOK
    # =====================================================

    def _embed(self, text):
        if not self.embedding_model:
            return None

        try:
            if hasattr(self.embedding_model, "encode"):
                vector = self.embedding_model.encode(str(text))
                return [float(x) for x in vector]

            if callable(self.embedding_model):
                vector = self.embedding_model(str(text))
                return [float(x) for x in vector]

            return None

        except Exception as e:
            self._track("_embed", success=False, error=str(e))
            return None

    # =====================================================
    # SCORE HELPERS
    # =====================================================

    def _metadata_score(self, candidate):
        try:
            importance = float(candidate.get("importance", 50) or 50)
            confidence = float(candidate.get("confidence", 70) or 70)

            importance = max(0.0, min(importance / 100.0, 1.0))
            confidence = max(0.0, min(confidence / 100.0, 1.0))

            return (importance + confidence) / 2
        except Exception:
            return 0.5

    # =====================================================
    # DIAGNOSTICS
    # =====================================================

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="semantic_engine",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
