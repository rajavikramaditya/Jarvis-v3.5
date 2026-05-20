# =========================================================
# FILE: core/knowledge_base.py
# JARVIS v3.5 — STRUCTURED KNOWLEDGE BASE
# =========================================================
#
# CONTRACT:
# - Direct user I/O nahi
# - Personal memory duplicate nahi
# - Structured reusable knowledge store
# - Learning engine / planner / agents use karenge
# - Generic domain support
# =========================================================

import json
import os
import sqlite3
from datetime import datetime


class KnowledgeBase:
    VERSION = "3.5-knowledge-base"

    def __init__(self, diagnostics=None, db_path="data/knowledge.db"):
        self.diagnostics = diagnostics
        self.db_path = db_path

        parent = os.path.dirname(db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

        self._init_db()
        print("\nKNOWLEDGE BASE READY")

    # =====================================================
    # PUBLIC API
    # =====================================================

    def add_knowledge(
        self,
        topic,
        content,
        domain="general",
        source="internal",
        metadata=None,
        overwrite=False,
    ):
        self._track("add_knowledge")

        if not topic or not content:
            return self._packet(False, "missing_topic_or_content")

        existing = self.get(topic)

        if existing.get("success") and not overwrite:
            return self._packet(
                False,
                "knowledge_already_exists",
                data={"topic": topic},
            )

        payload = json.dumps(metadata or {})

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            if existing.get("success"):
                cursor.execute(
                    """
                    UPDATE knowledge
                    SET content=?, domain=?, source=?, metadata=?, updated_at=?
                    WHERE topic=?
                    """,
                    (
                        content,
                        domain,
                        source,
                        payload,
                        self._now(),
                        topic,
                    ),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO knowledge
                    (topic, content, domain, source, metadata, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        topic,
                        content,
                        domain,
                        source,
                        payload,
                        self._now(),
                        self._now(),
                    ),
                )

            conn.commit()

        return self._packet(
            True,
            data={
                "topic": topic,
                "domain": domain,
            },
        )

    def get(self, topic):
        self._track("get")

        if not topic:
            return self._packet(False, "missing_topic")

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT topic, content, domain, source, metadata, created_at, updated_at
                FROM knowledge
                WHERE topic=?
                """,
                (topic,),
            )
            row = cursor.fetchone()

        if not row:
            return self._packet(False, "not_found")

        return self._packet(
            True,
            data={
                "topic": row[0],
                "content": row[1],
                "domain": row[2],
                "source": row[3],
                "metadata": self._safe_json(row[4]),
                "created_at": row[5],
                "updated_at": row[6],
            },
        )

    def search(self, query="", domain=None, limit=10):
        self._track("search")

        sql = """
            SELECT topic, content, domain, source
            FROM knowledge
            WHERE 1=1
        """
        params = []

        if query:
            sql += " AND (topic LIKE ? OR content LIKE ?)"
            params.extend([f"%{query}%", f"%{query}%"])

        if domain:
            sql += " AND domain=?"
            params.append(domain)

        sql += " LIMIT ?"
        params.append(int(limit))

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()

        return self._packet(
            True,
            data={
                "results": [
                    {
                        "topic": row[0],
                        "content": row[1],
                        "domain": row[2],
                        "source": row[3],
                    }
                    for row in rows
                ]
            },
        )

    def exists(self, topic):
        self._track("exists")
        result = self.get(topic)

        return self._packet(
            True,
            data={"exists": bool(result.get("success"))},
        )

    def delete(self, topic):
        self._track("delete")

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM knowledge WHERE topic=?", (topic,))
            deleted = cursor.rowcount
            conn.commit()

        return self._packet(
            bool(deleted),
            None if deleted else "not_found",
            data={"deleted": bool(deleted)},
        )

    def stats(self):
        self._track("stats")

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM knowledge")
            total = cursor.fetchone()[0]

            cursor.execute("SELECT domain, COUNT(*) FROM knowledge GROUP BY domain")
            domains = cursor.fetchall()

        return self._packet(
            True,
            data={
                "total": total,
                "domains": {d[0]: d[1] for d in domains},
            },
        )

    # =====================================================
    # INTERNAL
    # =====================================================

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT UNIQUE,
                    content TEXT NOT NULL,
                    domain TEXT,
                    source TEXT,
                    metadata TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )
                """)

            conn.commit()

    def _packet(self, success, reason=None, data=None):
        return {
            "type": "knowledge_packet",
            "source": "knowledge_base",
            "success": bool(success),
            "reason": reason,
            "data": data or {},
            "created_at": self._now(),
        }

    def _safe_json(self, raw):
        try:
            return json.loads(raw or "{}")
        except Exception:
            return {}

    def _now(self):
        return datetime.now().isoformat()

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="knowledge_base",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
