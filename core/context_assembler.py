# =========================================================
# FILE: core/context_assembler.py
# JARVIS v3.5 — CONTEXT ASSEMBLER
# =========================================================
#
# CONTRACT:
# - User se direct input/output nahi
# - Final response nahi
# - Action execute nahi
# - Sirf reasoning ke liye compact context packet banayega
# =========================================================


class ContextAssembler:
    VERSION = "3.5-context-assembler"

    def __init__(
        self,
        diagnostics=None,
        memory=None,
        memory_retriever=None,
        knowledge_base=None,
        conversation_state=None,
        max_items=5,
    ):
        self.diagnostics = diagnostics
        self.memory_retriever = memory_retriever
        self.memory = memory
        self.knowledge_base = knowledge_base
        self.conversation_state = conversation_state
        self.max_items = max_items
        print("\nCONTEXT ASSEMBLER READY")

    def assemble(self, raw_text, normalized_text=None, fast_intent="unknown"):
        self._track("assemble")

        text = str(normalized_text or raw_text or "").strip()

        return {
            "type": "reasoning_context",
            "source": "context_assembler",
            "raw_text": raw_text,
            "normalized_text": text,
            "fast_intent": fast_intent,
            "conversation_state": self._state_snapshot(),
            "memory_context": self._memory_context(text),
            "knowledge_context": self._knowledge_context(text),
            "constraints": [
                "Use only available context.",
                "Do not invent memory.",
                "If information is missing, mark needs_clarification.",
                "Return structured meaning, not final user response.",
            ],
        }

    def _memory_context(self, text):
        if not self.memory_retriever:
            return []

        try:
            result = self.memory_retriever.retrieve(text)

            if isinstance(result, dict):
                return result.get("memories", [])[: self.max_items]

            return []

        except Exception as e:
            self._track("_memory_context", success=False, error=str(e))
            return []

    def _knowledge_context(self, text):
        if not self.knowledge_base:
            return []

        try:
            if hasattr(self.knowledge_base, "search"):
                result = self.knowledge_base.search(text, limit=self.max_items)
            elif hasattr(self.knowledge_base, "query"):
                result = self.knowledge_base.query(text, limit=self.max_items)
            else:
                return []

            if isinstance(result, list):
                return result[: self.max_items]

            if isinstance(result, dict):
                if isinstance(result.get("results"), list):
                    return result["results"][: self.max_items]

                data = result.get("data")
                if isinstance(data, dict) and isinstance(data.get("results"), list):
                    return data["results"][: self.max_items]

                if isinstance(data, list):
                    return data[: self.max_items]

            return []

        except Exception as e:
            self._track("_knowledge_context", success=False, error=str(e))
            return []

    def _state_snapshot(self):
        if not self.conversation_state:
            return {}

        try:
            if hasattr(self.conversation_state, "snapshot"):
                return self.conversation_state.snapshot()

            if hasattr(self.conversation_state, "get_state"):
                return self.conversation_state.get_state()

            return dict(self.conversation_state.__dict__)

        except Exception:
            return {}

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="context_assembler",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
