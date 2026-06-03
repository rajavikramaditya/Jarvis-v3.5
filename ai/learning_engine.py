# =========================================================
# FILE: ai/learning_engine.py
# JARVIS v3.5 — STRUCTURED LEARNING ENGINE
# =========================================================
#
# CONTRACT:
# - Direct user I/O nahi
# - Final response nahi
# - API call nahi
# - Raw info ko structured knowledge packet me convert karega
# - knowledge_base me save kar sakta hai
# - Fake certainty nahi dega
# =========================================================

from datetime import datetime


class LearningEngine:
    VERSION = "3.5-learning-engine"

    def __init__(self, diagnostics=None, knowledge_base=None):
        self.diagnostics = diagnostics
        self.knowledge_base = knowledge_base
        print("\nLEARNING ENGINE READY")

    def learn(self, learning_packet):
        self._track("learn")

        if not isinstance(learning_packet, dict):
            return self._fail("invalid_learning_packet")

        topic = str(learning_packet.get("topic") or "").strip()
        content = str(learning_packet.get("content") or "").strip()
        domain = str(learning_packet.get("domain") or "general").strip()
        source = str(learning_packet.get("source") or "unknown").strip()
        confidence = self._confidence(learning_packet)
        category = str(learning_packet.get("category") or "factual_knowledge").strip()

        if not topic or not content:
            return self._fail("missing_topic_or_content")

        knowledge_item = {
            "topic": topic,
            "summary": self._summarize(content),
            "content": content,
            "domain": domain,
            "source": source,
            "category": category,
            "confidence": confidence,
            "tags": learning_packet.get("tags", []),
            "created_at": datetime.now().isoformat(),
        }

        if not self.knowledge_base:
            return {
                "type": "learning_result",
                "source": "learning_engine",
                "success": True,
                "saved": False,
                "reason": "knowledge_base_not_connected",
                "knowledge_item": knowledge_item,
                "created_at": datetime.now().isoformat(),
            }

        saved = self.knowledge_base.add_knowledge(
            topic=topic,
            content=content,
            domain=domain,
            source=source,
            category=category,
            metadata={
                "summary": knowledge_item["summary"],
                "confidence": confidence,
                "tags": knowledge_item["tags"],
                "learned_by": "learning_engine",
            },
            overwrite=bool(learning_packet.get("overwrite", False)),
        )

        return {
            "type": "learning_result",
            "source": "learning_engine",
            "success": bool(saved.get("success")),
            "saved": bool(saved.get("success")),
            "reason": saved.get("reason"),
            "knowledge_item": knowledge_item,
            "knowledge_base_result": saved,
            "created_at": datetime.now().isoformat(),
        }

    def recall_learning(self, query, domain=None, limit=5, category=None):
        self._track("recall_learning")

        if not self.knowledge_base:
            return self._fail("knowledge_base_not_connected")

        return self.knowledge_base.search(
            query=query,
            domain=domain,
            limit=limit,
            category=category,
        )

    def _summarize(self, content):
        text = " ".join(str(content or "").split())

        if len(text) <= 220:
            return text

        return text[:220].rstrip() + "..."

    def _confidence(self, packet):
        try:
            value = float(packet.get("confidence", 0.6))
        except Exception:
            value = 0.6

        return max(0.0, min(value, 1.0))

    def _fail(self, reason):
        return {
            "type": "learning_result",
            "source": "learning_engine",
            "success": False,
            "saved": False,
            "reason": reason,
            "created_at": datetime.now().isoformat(),
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="learning_engine",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
