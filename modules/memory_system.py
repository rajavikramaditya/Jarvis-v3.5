# =========================================================
# FILE: modules/memory_system.py
# JARVIS v3.5 — DURABLE MEMORY SYSTEM
# =========================================================
#
# CONTRACT:
# - Storage + retrieval only
# - Final response nahi
# - Intent detection nahi
# - Fake knowledge nahi
# - Memory ko samajhne ka decision validator/brain karega
#
# PURPOSE:
# - SQLite durable memory
# - metadata
# - importance
# - recency
# - semantic embedding hooks
# - future vector-store ready
# =========================================================

import os
import json
import sqlite3
import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional


class MemorySystem:
    VERSION = "3.5-durable-memory-core"

    def __init__(
        self,
        db_path="data/memory/jarvis_memory.db",
        diagnostics=None,
        embedding_model=None,
    ):
        self.db_path = db_path
        self.diagnostics = diagnostics
        self.embedding_model = embedding_model

        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

        self._create_tables()

        print("\nCOGNITIVE MEMORY SYSTEM READY")

    # =====================================================
    # SETUP
    # =====================================================

    def _create_tables(self):
        self._track("_create_tables")

        cur = self.conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                content_hash TEXT UNIQUE NOT NULL,

                memory_type TEXT DEFAULT 'long_term',
                importance INTEGER DEFAULT 50,
                confidence INTEGER DEFAULT 70,

                source TEXT DEFAULT 'user',
                input_source TEXT DEFAULT 'text',

                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_accessed TEXT,
                access_count INTEGER DEFAULT 0,

                embedding TEXT,
                metadata TEXT
            )
        """)

        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_memory_type
            ON memories(memory_type)
        """)

        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_importance
            ON memories(importance)
        """)

        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_created_at
            ON memories(created_at)
        """)

        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_created_at
            ON memories(created_at)
        """)

        self.conn.commit()
        self._migrate_schema()

    # =====================================================
    # migration to new schema with content_hash and embedding
    # =====================================================

    def _migrate_schema(self):
        self._track("_migrate_schema")

        try:
            cur = self.conn.cursor()
            cur.execute("PRAGMA table_info(memories)")
            existing_columns = {row[1] for row in cur.fetchall()}

            required_columns = {
                "content_hash": "TEXT",
                "confidence": "INTEGER DEFAULT 70",
                "source": "TEXT DEFAULT 'user'",
                "input_source": "TEXT DEFAULT 'text'",
                "updated_at": "TEXT",
                "last_accessed": "TEXT",
                "access_count": "INTEGER DEFAULT 0",
                "embedding": "TEXT",
                "metadata": "TEXT",
            }

            for column, definition in required_columns.items():
                if column not in existing_columns:
                    cur.execute(
                        f"ALTER TABLE memories ADD COLUMN {column} {definition}"
                    )

            self.conn.commit()

            # Fill missing hashes for old rows.
            cur.execute(
                "SELECT id, content FROM memories WHERE content_hash IS NULL OR content_hash = ''"
            )
            rows = cur.fetchall()

            for row in rows:
                memory_id = row[0]
                content = row[1] or ""
                content_hash = self._hash(content)

                try:
                    cur.execute(
                        "UPDATE memories SET content_hash = ? WHERE id = ?",
                        (content_hash, memory_id),
                    )
                except Exception:
                    pass

            # Fill updated_at if old rows don't have it.
            now = self._now()
            cur.execute(
                "UPDATE memories SET updated_at = ? WHERE updated_at IS NULL OR updated_at = ''",
                (now,),
            )

            self.conn.commit()

        except Exception as e:
            print("MEMORY MIGRATION ERROR:", e)
            self._track("_migrate_schema", success=False, error=str(e))

        # =====================================================

    # SAVE MEMORY
    # =====================================================

    def canonicalize_memory(self, content, memory_type="long_term"):
        text = str(content or "").strip()
        q = text.lower()

        if memory_type == "preference":
            if "mujhe" in q and "pasand" in q:
                item = (
                    text.lower()
                    .replace("mujhe", "")
                    .replace("pasand hai", "")
                    .replace("pasand", "")
                    .strip()
                )
                if item:
                    return f"user likes {item}"

            if q.startswith("i like "):
                item = text[7:].strip()
                if item:
                    return f"user likes {item}"

        return text

    def remember(
        self,
        content: str,
        memory_type: str = "long_term",
        importance: int = 50,
        confidence: int = 70,
        source: str = "user",
        input_source: str = "text",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        self._track("remember")

        text = self.canonicalize_memory(content, memory_type)

        if not text:
            return False

        now = self._now()
        content_hash = self._hash(text)
        embedding = self._embed(text)

        metadata = metadata or {}

        try:
            cur = self.conn.cursor()

            cur.execute(
                """
                INSERT INTO memories (
                    content,
                    content_hash,
                    memory_type,
                    importance,
                    confidence,
                    source,
                    input_source,
                    created_at,
                    updated_at,
                    embedding,
                    metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    text,
                    content_hash,
                    memory_type,
                    int(importance),
                    int(confidence),
                    source,
                    input_source,
                    now,
                    now,
                    self._json(embedding),
                    self._json(metadata),
                ),
            )

            self.conn.commit()
            return True

        except sqlite3.IntegrityError as e:
            print("MEMORY DUPLICATE/INTEGRITY:", e)
            return self._update_existing(
                content_hash=content_hash,
                content=text,
                memory_type=memory_type,
                importance=importance,
                confidence=confidence,
                metadata=metadata,
            )

        except Exception as e:
            print("MEMORY REMEMBER ERROR:", e)
            self._track("remember", success=False, error=str(e))
            return False

    def _update_existing(
        self,
        content_hash,
        content,
        memory_type,
        importance,
        confidence,
        metadata,
    ):
        try:
            now = self._now()
            cur = self.conn.cursor()

            cur.execute(
                """
                UPDATE memories
                SET
                    updated_at = ?,
                    importance = MAX(importance, ?),
                    confidence = MAX(confidence, ?),
                    memory_type = ?,
                    metadata = ?
                WHERE content_hash = ?
            """,
                (
                    now,
                    int(importance),
                    int(confidence),
                    memory_type,
                    self._json(metadata or {}),
                    content_hash,
                ),
            )

            self.conn.commit()
            return True

        except Exception as e:
            self._track("_update_existing", success=False, error=str(e))
            return False

    # =====================================================
    # RECALL
    # =====================================================

    def recall(
        self,
        limit: int = 20,
        memory_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        self._track("recall")

        try:
            cur = self.conn.cursor()

            if memory_type:
                cur.execute(
                    """
                    SELECT * FROM memories
                    WHERE memory_type = ?
                    ORDER BY importance DESC, updated_at DESC
                    LIMIT ?
                """,
                    (memory_type, int(limit)),
                )
            else:
                cur.execute(
                    """
                    SELECT * FROM memories
                    ORDER BY importance DESC, updated_at DESC
                    LIMIT ?
                """,
                    (int(limit),),
                )

            rows = cur.fetchall()
            return [self._row_to_memory(row) for row in rows]

        except Exception as e:
            self._track("recall", success=False, error=str(e))
            return []

    def contextual_recall(
        self,
        text: str,
        limit: int = 20,
        memory_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        self._track("contextual_recall")

        query = str(text or "").strip()

        if not query:
            return []

        memories = self.recall(limit=300, memory_type=memory_type)

        ranked = self._rank_locally(
            query=query,
            memories=memories,
        )

        return ranked[:limit]

    def weighted_reasoning(
        self,
        text: str,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        self._track("weighted_reasoning")

        query = str(text or "").strip()

        if not query:
            return []

        memories = self.recall(limit=300)

        ranked = self._rank_locally(
            query=query,
            memories=memories,
        )

        return ranked[:limit]

    # =====================================================
    # LOCAL RANKING
    # =====================================================

    def _rank_locally(
        self,
        query: str,
        memories: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:

        query_embedding = self._embed(query)

        ranked = []

        for memory in memories:
            content = memory.get("content", "")

            keyword_score = self._keyword_score(query, content)

            semantic_score = 0
            memory_embedding = memory.get("embedding")

            if query_embedding and memory_embedding:
                semantic_score = self._cosine_similarity(
                    query_embedding,
                    memory_embedding,
                )

            importance = int(memory.get("importance", 50) or 50)
            confidence = int(memory.get("confidence", 70) or 70)
            recency = self._recency_score(memory.get("updated_at"))

            final_score = (
                keyword_score * 35
                + semantic_score * 45
                + importance * 0.12
                + confidence * 0.08
                + recency * 0.10
            )

            memory["keyword_score"] = int(keyword_score * 100)
            memory["semantic_score"] = int(semantic_score * 100)
            memory["final_score"] = int(final_score)

            ranked.append(memory)

        ranked.sort(key=lambda m: m.get("final_score", 0), reverse=True)
        return ranked

    def _keyword_score(self, query: str, content: str) -> float:
        q_words = set(self._normalize(query).split())
        c_words = set(self._normalize(content).split())

        if not q_words or not c_words:
            return 0.0

        overlap = q_words & c_words
        return len(overlap) / max(len(q_words), 1)

    def _cosine_similarity(self, a, b) -> float:
        try:
            if not a or not b or len(a) != len(b):
                return 0.0

            dot = sum(x * y for x, y in zip(a, b))
            norm_a = sum(x * x for x in a) ** 0.5
            norm_b = sum(y * y for y in b) ** 0.5

            if norm_a == 0 or norm_b == 0:
                return 0.0

            return dot / (norm_a * norm_b)

        except Exception:
            return 0.0

    def _recency_score(self, updated_at: Optional[str]) -> int:
        if not updated_at:
            return 0

        try:
            dt = datetime.fromisoformat(updated_at)
            days = max((datetime.now() - dt).days, 0)

            if days == 0:
                return 100
            if days <= 7:
                return 80
            if days <= 30:
                return 60
            if days <= 90:
                return 40
            return 20

        except Exception:
            return 0

    # =====================================================
    # ACCESS TRACKING
    # =====================================================

    def mark_accessed(self, memory_id: int):
        self._track("mark_accessed")

        try:
            cur = self.conn.cursor()
            cur.execute(
                """
                UPDATE memories
                SET
                    last_accessed = ?,
                    access_count = access_count + 1
                WHERE id = ?
            """,
                (self._now(), int(memory_id)),
            )

            self.conn.commit()
            return True

        except Exception as e:
            self._track("mark_accessed", success=False, error=str(e))
            return False

    # =====================================================
    # FUTURE MAINTENANCE HOOKS
    # =====================================================

    def find_conflicts(self, memory_type: Optional[str] = None):
        self._track("find_conflicts")
        return []

    def consolidate(self):
        self._track("consolidate")
        return {
            "success": False,
            "reason": "consolidation_engine_not_enabled_yet",
        }

    def forget(self, content: str = None, memory_id: int = None):
        self._track("forget")

        try:
            cur = self.conn.cursor()

            if memory_id is not None:
                cur.execute("DELETE FROM memories WHERE id = ?", (int(memory_id),))
            elif content:
                cur.execute(
                    "DELETE FROM memories WHERE content_hash = ?",
                    (self._hash(content),),
                )
            else:
                return False

            self.conn.commit()
            return True

        except Exception as e:
            self._track("forget", success=False, error=str(e))
            return False

    # =====================================================
    # EMBEDDINGS
    # =====================================================

    def _embed(self, text: str):
        """
        Future-stable embedding hook.

        Current:
        - If embedding_model injected hai, use it.
        - Agar nahi hai, None return.

        Later:
        - MiniLM / BGE / E5 / FAISS / sqlite-vec yahin integrate hoga
        - public API change nahi hoga
        """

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
    # ROW CONVERSION
    # =====================================================

    def _row_to_memory(self, row) -> Dict[str, Any]:
        memory = dict(row)

        memory["embedding"] = self._from_json(memory.get("embedding"))
        memory["metadata"] = self._from_json(memory.get("metadata")) or {}

        return memory

    # =====================================================
    # UTILS
    # =====================================================

    def _hash(self, text: str) -> str:
        return hashlib.sha256(self._normalize(text).encode("utf-8")).hexdigest()

    def _normalize(self, text: str) -> str:
        return " ".join(str(text or "").lower().strip().split())

    def _now(self) -> str:
        return datetime.now().isoformat()

    def _json(self, value: Any) -> str:
        try:
            return json.dumps(value, ensure_ascii=False)
        except Exception:
            return "{}"

    def _from_json(self, value: Any):
        try:
            if not value:
                return None
            return json.loads(value)
        except Exception:
            return None

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="memory_system",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
