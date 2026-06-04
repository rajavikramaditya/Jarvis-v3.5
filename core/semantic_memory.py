# =========================================================
# FILE: core/semantic_memory.py
# JARVIS v3.5 - SEMANTIC MEMORY FOUNDATION
# =========================================================
#
# CONTRACT:
# - Direct user I/O nahi
# - Final response nahi
# - ReasoningEngine integration nahi
# - Personal memory / knowledge base duplicate nahi
# - Learned input -> meaning examples only
# =========================================================

import json
import math
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime


class SemanticMemory:
    VERSION = "3.5-semantic-memory-foundation"

    def __init__(
        self,
        diagnostics=None,
        db_path="data/semantic/semantic_memory.db",
        embedding_model=None,
    ):
        self.diagnostics = diagnostics
        self.db_path = db_path
        self.embedding_model = embedding_model

        parent = os.path.dirname(db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

        self._init_db()

    # =====================================================
    # PUBLIC API
    # =====================================================

    def save_example(
        self,
        raw_text,
        semantic_intent,
        query_type=None,
        domain="general",
        confidence=0.0,
        source="semantic_memory",
        normalized_text=None,
        embedding=None,
        metadata=None,
        verified=False,
        rejected=False,
    ):
        self._track("save_example")

        raw_text = str(raw_text or "").strip()
        normalized_text = self._normalize(normalized_text or raw_text)
        semantic_intent = str(semantic_intent or "").strip()

        if not raw_text:
            return self._packet(False, "missing_raw_text")

        if not normalized_text:
            return self._packet(False, "missing_normalized_text")

        if not semantic_intent:
            return self._packet(False, "missing_semantic_intent")

        now = self._now()
        confidence = self._safe_float(confidence, 0.0)
        payload = json.dumps(metadata or {})
        embedding_payload = json.dumps(
            self._embedding_for(normalized_text, semantic_intent, embedding)
        )

        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, created_at
                FROM semantic_examples
                WHERE normalized_text=?
                """,
                (normalized_text,),
            )
            existing = cursor.fetchone()

            if existing:
                example_id = existing[0]
                cursor.execute(
                    """
                    UPDATE semantic_examples
                    SET raw_text=?,
                        semantic_intent=?,
                        query_type=?,
                        domain=?,
                        confidence=?,
                        source=?,
                        verified=?,
                        rejected=?,
                        embedding=?,
                        metadata=?,
                        updated_at=?
                    WHERE id=?
                    """,
                    (
                        raw_text,
                        semantic_intent,
                        query_type,
                        domain,
                        confidence,
                        source,
                        int(bool(verified)),
                        int(bool(rejected)),
                        embedding_payload,
                        payload,
                        now,
                        example_id,
                    ),
                )
                operation = "updated"
            else:
                example_id = str(uuid.uuid4())
                cursor.execute(
                    """
                    INSERT INTO semantic_examples
                    (id, raw_text, normalized_text, semantic_intent, query_type,
                     domain, confidence, source, verified, rejected, embedding,
                     metadata, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        example_id,
                        raw_text,
                        normalized_text,
                        semantic_intent,
                        query_type,
                        domain,
                        confidence,
                        source,
                        int(bool(verified)),
                        int(bool(rejected)),
                        embedding_payload,
                        payload,
                        now,
                        now,
                    ),
                )
                operation = "created"

            conn.commit()

        return self._packet(
            True,
            data={
                "id": example_id,
                "normalized_text": normalized_text,
                "operation": operation,
            },
        )

    def search_similar(
        self,
        text,
        limit=5,
        include_rejected=False,
        domain=None,
        query_type=None,
        min_score=0.0,
    ):
        self._track("search_similar")

        normalized = self._normalize(text)

        if not normalized:
            return self._packet(False, "empty_query", data={"results": []})

        sql = """
            SELECT id, raw_text, normalized_text, semantic_intent, query_type,
                   domain, confidence, source, verified, rejected, embedding,
                   metadata, created_at, updated_at
            FROM semantic_examples
            WHERE 1=1
        """
        params = []

        if not include_rejected:
            sql += " AND rejected=0"

        if domain:
            sql += " AND domain=?"
            params.append(domain)

        if query_type:
            sql += " AND query_type=?"
            params.append(query_type)

        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()

        query_embedding = self._embedding_for(normalized, "", None)
        results = []

        for row in rows:
            item = self._row_to_example(row)
            score = self._score(normalized, query_embedding, item)

            if score < float(min_score):
                continue

            item["score"] = round(score, 4)
            results.append(item)

        results.sort(
            key=lambda item: (
                item.get("score", 0.0),
                item.get("verified", False),
                item.get("confidence", 0.0),
            ),
            reverse=True,
        )

        return self._packet(
            True,
            data={
                "query": normalized,
                "results": results[: int(limit)],
            },
        )

    def mark_verified(self, example_id, verified=True):
        self._track("mark_verified")
        return self._set_state(example_id, verified=bool(verified))

    def mark_rejected(self, example_id, rejected=True):
        self._track("mark_rejected")
        return self._set_state(example_id, rejected=bool(rejected))

    # =====================================================
    # INTERNAL
    # =====================================================

    def _init_db(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS semantic_examples (
                    id TEXT PRIMARY KEY,
                    raw_text TEXT NOT NULL,
                    normalized_text TEXT NOT NULL UNIQUE,
                    semantic_intent TEXT NOT NULL,
                    query_type TEXT,
                    domain TEXT,
                    confidence REAL,
                    source TEXT,
                    verified INTEGER DEFAULT 0,
                    rejected INTEGER DEFAULT 0,
                    embedding TEXT,
                    metadata TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_semantic_examples_domain
                ON semantic_examples(domain)
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_semantic_examples_query_type
                ON semantic_examples(query_type)
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_semantic_examples_rejected
                ON semantic_examples(rejected)
                """
            )
            conn.commit()

    def _set_state(self, example_id, verified=None, rejected=None):
        example_id = str(example_id or "").strip()

        if not example_id:
            return self._packet(False, "missing_id")

        fields = []
        params = []

        if verified is not None:
            fields.append("verified=?")
            params.append(int(bool(verified)))

        if rejected is not None:
            fields.append("rejected=?")
            params.append(int(bool(rejected)))

        if not fields:
            return self._packet(False, "missing_state_change")

        fields.append("updated_at=?")
        params.append(self._now())
        params.append(example_id)

        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"""
                UPDATE semantic_examples
                SET {", ".join(fields)}
                WHERE id=?
                """,
                params,
            )
            changed = cursor.rowcount
            conn.commit()

        return self._packet(
            bool(changed),
            None if changed else "not_found",
            data={"id": example_id},
        )

    def _score(self, query, query_embedding, item):
        lexical = self._lexical_score(query, item.get("normalized_text"))
        intent_lexical = self._lexical_score(query, item.get("semantic_intent"))
        semantic = self._embedding_score(query_embedding, item.get("embedding"))
        confidence = self._safe_float(item.get("confidence"), 0.0)

        return (
            lexical * 0.55
            + intent_lexical * 0.15
            + semantic * 0.20
            + max(0.0, min(confidence, 1.0)) * 0.10
        )

    def _lexical_score(self, text_a, text_b):
        a_words = self._tokens(text_a)
        b_words = self._tokens(text_b)

        if not a_words or not b_words:
            return 0.0

        overlap = a_words & b_words
        union = a_words | b_words
        coverage = len(overlap) / max(len(a_words), 1)
        jaccard = len(overlap) / max(len(union), 1)

        return max(coverage, jaccard)

    def _embedding_score(self, query_embedding, candidate_embedding):
        if not query_embedding or not candidate_embedding:
            return 0.0

        return self._cosine_similarity(query_embedding, candidate_embedding)

    def _embedding_for(self, normalized_text, semantic_intent, embedding):
        if embedding is not None:
            return self._safe_vector(embedding)

        if not self.embedding_model:
            return []

        text = " ".join(
            part for part in [normalized_text, semantic_intent] if part
        ).strip()

        try:
            if hasattr(self.embedding_model, "encode"):
                return self._safe_vector(self.embedding_model.encode(text))

            if callable(self.embedding_model):
                return self._safe_vector(self.embedding_model(text))

        except Exception as e:
            self._track("_embedding_for", success=False, error=str(e))

        return []

    def _cosine_similarity(self, vector_a, vector_b):
        vector_a = self._safe_vector(vector_a)
        vector_b = self._safe_vector(vector_b)

        if not vector_a or not vector_b:
            return 0.0

        if len(vector_a) != len(vector_b):
            return 0.0

        dot = sum(a * b for a, b in zip(vector_a, vector_b))
        norm_a = math.sqrt(sum(a * a for a in vector_a))
        norm_b = math.sqrt(sum(b * b for b in vector_b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot / (norm_a * norm_b)

    def _row_to_example(self, row):
        return {
            "id": row[0],
            "raw_text": row[1],
            "normalized_text": row[2],
            "semantic_intent": row[3],
            "query_type": row[4],
            "domain": row[5],
            "confidence": self._safe_float(row[6], 0.0),
            "source": row[7],
            "verified": bool(row[8]),
            "rejected": bool(row[9]),
            "embedding": self._safe_json(row[10], []),
            "metadata": self._safe_json(row[11], {}),
            "created_at": row[12],
            "updated_at": row[13],
        }

    def _normalize(self, text):
        return " ".join(str(text or "").lower().strip().split())

    def _tokens(self, text):
        return set(self._normalize(text).split())

    def _safe_json(self, raw, default):
        try:
            value = json.loads(raw or "")
            return value if value is not None else default
        except Exception:
            return default

    def _safe_vector(self, value):
        if isinstance(value, str):
            value = self._safe_json(value, [])

        if not isinstance(value, (list, tuple)):
            return []

        try:
            return [float(item) for item in value]
        except Exception:
            return []

    def _safe_float(self, value, default):
        try:
            return float(value)
        except Exception:
            return default

    def _packet(self, success, reason=None, data=None):
        return {
            "type": "semantic_memory_packet",
            "source": "semantic_memory",
            "success": bool(success),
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
                module="semantic_memory",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
