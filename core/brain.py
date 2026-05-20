# =========================================================
# FILE: core/brain.py
# JARVIS v3.5 — STABLE MEMORY COORDINATOR
# =========================================================
#
# PERMANENT CONTRACT:
# INPUT  = structured cognition packet only
# WORK   = memory fetch + validation + semantic ranking
# OUTPUT = memory_candidate packet OR None
#
# Brain does NOT:
# - read raw user input directly
# - detect intent
# - decide final reply
# - execute actions
# - use API/world knowledge
# - create fake intelligence
#
# Brain is input-source independent:
# text / voice / vision / screen / file / API all must be
# converted into structured packets before reaching Brain.
# =========================================================

from typing import Any, Dict, List, Optional


class Brain:
    """
    Brain is a memory coordinator only.

    It receives a structured packet from orchestrator/ai_understanding,
    searches memory if the packet asks for memory reasoning,
    validates memories,
    ranks memories,
    and returns a structured candidate packet.

    It never writes final user-facing text.
    """

    VERSION = "3.5-stable-memory-coordinator"

    def __init__(
        self,
        memory,
        diagnostics=None,
        semantic_engine=None,
        memory_validator=None,
    ):
        self.memory = memory
        self.diagnostics = diagnostics

        if semantic_engine is not None:
            self.semantic_engine = semantic_engine
        else:
            from core.semantic_engine import SemanticEngine

            self.semantic_engine = SemanticEngine(diagnostics=diagnostics)

        if memory_validator is not None:
            self.memory_validator = memory_validator
        else:
            from core.memory_validator import MemoryValidator

            self.memory_validator = MemoryValidator(diagnostics=diagnostics)

        self.allowed_memory_types = {
            "preference",
            "goal",
            "skill",
            "long_term",
            "conversation",
            "technical",
            "project",
            "behavior",
            "identity",
            "general",
        }

        self.blocked_memory_types = {
            "assistant_response",
            "raw_user_input",
            "diagnostic",
            "system_test",
            "reflection",
            "temporary",
            "error_log",
        }

    # =====================================================
    # PUBLIC API
    # =====================================================

    def think(self, packet: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Main Brain API.

        Expected input:
        {
            "raw_text": "...",
            "input_source": "text|voice|vision|screen|api|file",
            "intent": "...",
            "query_type": "...",
            "needs_memory": True/False,
            "target_memory_type": "preference|goal|...",
            "confidence": 0.0-1.0,
            "state": {...},
            "context": {...}
        }
        """

        self._track("think")

        try:
            if not isinstance(packet, dict):
                return self._reject("invalid_packet", "Brain received non-dict packet.")

            if not packet.get("needs_memory", False):
                return None

            query = self._get_query(packet)
            if not query:
                return self._reject("empty_query", "No usable query found in packet.")

            target_type = self._get_target_memory_type(packet)
            if target_type and target_type not in self.allowed_memory_types:
                return self._reject(
                    "unsupported_memory_type",
                    f"Unsupported memory type: {target_type}",
                )

            memories = self._fetch_memories(
                query=query,
                target_memory_type=target_type,
                packet=packet,
            )

            if not memories:
                return self._no_candidate(packet, reason="no_memory_found")

            memories = self._filter_memories(memories, packet)

            if not memories:
                return self._no_candidate(packet, reason="no_valid_memory")

            ranked = self._rank_memories(query=query, memories=memories)

            if not ranked:
                return self._no_candidate(packet, reason="no_ranked_memory")

            selected = self._select_best_memory(
                ranked_memories=ranked,
                packet=packet,
            )

            if not selected:
                return self._no_candidate(packet, reason="low_confidence")

            return self._candidate_packet(
                memory=selected,
                packet=packet,
            )

        except Exception as e:
            self._track("think", success=False, error=str(e))
            return self._reject("brain_error", str(e))

    # =====================================================
    # MEMORY FETCH
    # =====================================================

    def _fetch_memories(
        self,
        query: str,
        target_memory_type: Optional[str],
        packet: Dict[str, Any],
    ) -> List[Dict[str, Any]]:

        self._track("_fetch_memories")

        memories = []

        if target_memory_type:
            memories.extend(
                self._safe_contextual_recall(
                    query=query,
                    limit=30,
                    memory_type=target_memory_type,
                )
            )

        if packet.get("allow_general_memory_search", False):
            memories.extend(
                self._safe_weighted_reasoning(
                    query=query,
                    limit=30,
                )
            )

        if not target_memory_type:
            memories.extend(
                self._safe_weighted_reasoning(
                    query=query,
                    limit=25,
                )
            )

        return self._dedupe_memories(memories)

    def _safe_contextual_recall(
        self,
        query: str,
        limit: int = 25,
        memory_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:

        try:
            if memory_type:
                return self.memory.contextual_recall(
                    text=query,
                    limit=limit,
                    memory_type=memory_type,
                )
            return self.memory.contextual_recall(
                text=query,
                limit=limit,
            )
        except TypeError:
            return self.memory.contextual_recall(
                text=query,
                limit=limit,
            )
        except Exception as e:
            self._track("_safe_contextual_recall", success=False, error=str(e))
            return []

    def _safe_weighted_reasoning(
        self,
        query: str,
        limit: int = 25,
    ) -> List[Dict[str, Any]]:

        try:
            return self.memory.weighted_reasoning(
                text=query,
                limit=limit,
            )
        except Exception as e:
            self._track("_safe_weighted_reasoning", success=False, error=str(e))
            return []

    # =====================================================
    # VALIDATION / RANKING
    # =====================================================

    def _filter_memories(
        self,
        memories: List[Dict[str, Any]],
        packet: Dict[str, Any],
    ) -> List[Dict[str, Any]]:

        self._track("_filter_memories")

        filtered = []

        for memory in memories:
            if not isinstance(memory, dict):
                continue

            content = str(memory.get("content", "")).strip()
            memory_type = str(memory.get("memory_type", "general")).lower().strip()

            if not content:
                continue

            if memory_type in self.blocked_memory_types:
                continue

            if memory_type not in self.allowed_memory_types:
                continue

            target_type = self._get_target_memory_type(packet)
            if target_type and memory_type != target_type:
                continue

            if not self.memory_validator.is_valid_content(content):
                continue

            filtered.append(memory)

        try:
            filtered = self.memory_validator.filter_memories(filtered)
        except Exception:
            pass

        return filtered

    def _rank_memories(
        self,
        query: str,
        memories: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:

        self._track("_rank_memories")

        try:
            return self.semantic_engine.rank_memories(
                query=query,
                memories=memories,
                limit=15,
            )
        except Exception as e:
            self._track("_rank_memories", success=False, error=str(e))
            return memories[:15]

    def _select_best_memory(
        self,
        ranked_memories: List[Dict[str, Any]],
        packet: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:

        self._track("_select_best_memory")

        min_confidence = self._required_confidence(packet)

        for memory in ranked_memories:
            confidence = self._memory_confidence(memory)

            if confidence < min_confidence:
                continue

            if self._looks_like_echo(memory, packet):
                continue

            memory["brain_confidence"] = confidence
            return memory

        return None

    # =====================================================
    # PACKET HELPERS
    # =====================================================

    def _get_query(self, packet: Dict[str, Any]) -> str:
        query = (
            packet.get("memory_query")
            or packet.get("normalized_text")
            or packet.get("raw_text")
            or packet.get("text")
            or ""
        )
        return str(query).strip()

    def _get_target_memory_type(self, packet: Dict[str, Any]) -> Optional[str]:
        value = packet.get("target_memory_type") or packet.get("memory_type")
        if not value:
            return None
        return str(value).lower().strip()

    def _required_confidence(self, packet: Dict[str, Any]) -> int:
        """
        Confidence is selected by packet type, not by raw user text.
        """

        query_type = str(packet.get("query_type", "")).lower()
        intent = str(packet.get("intent", "")).lower()

        if query_type in {
            "preference_question",
            "goal_question",
            "skill_question",
            "identity_question",
            "memory_question",
        }:
            return 35

        if intent in {
            "ask_memory",
            "ask_preferences",
            "ask_goal",
            "ask_identity_memory",
        }:
            return 35

        return 65

    def _memory_confidence(self, memory: Dict[str, Any]) -> int:
        values = [
            memory.get("brain_confidence", 0),
            memory.get("semantic_score", 0),
            memory.get("local_semantic_score", 0),
            memory.get("confidence", 0),
        ]

        final_score = memory.get("final_score", 0)

        best = 0
        for value in values:
            try:
                best = max(best, int(float(value)))
            except Exception:
                continue

        try:
            if int(float(final_score)) >= 120:
                best = max(best, 40)
            if int(float(final_score)) >= 180:
                best = max(best, 65)
        except Exception:
            pass

        return best

    def _looks_like_echo(
        self,
        memory: Dict[str, Any],
        packet: Dict[str, Any],
    ) -> bool:

        query = self._normalize(self._get_query(packet))
        content = self._normalize(memory.get("content", ""))

        if not query or not content:
            return True

        if query == content:
            return True

        query_words = query.split()
        content_words = content.split()

        if len(query_words) <= 4:
            if query in content or content in query:
                return True

        if query_words and content_words:
            overlap = len(set(query_words) & set(content_words))
            ratio = overlap / max(len(set(query_words)), 1)

            if ratio >= 0.9 and abs(len(query_words) - len(content_words)) <= 2:
                return True

        return False

    # =====================================================
    # OUTPUT PACKETS
    # =====================================================

    def _candidate_packet(
        self,
        memory: Dict[str, Any],
        packet: Dict[str, Any],
    ) -> Dict[str, Any]:

        return {
            "type": "memory_candidate",
            "source": "brain",
            "success": True,
            "candidate": memory.get("content"),
            "memory": memory,
            "memory_type": memory.get("memory_type", "general"),
            "confidence": memory.get(
                "brain_confidence", self._memory_confidence(memory)
            ),
            "query_type": packet.get("query_type"),
            "intent": packet.get("intent"),
            "input_source": packet.get("input_source", "unknown"),
            "raw_text": packet.get("raw_text"),
            "needs_final_selection": True,
        }

    def _no_candidate(
        self,
        packet: Dict[str, Any],
        reason: str,
    ) -> Dict[str, Any]:

        return {
            "type": "memory_candidate",
            "source": "brain",
            "success": False,
            "candidate": None,
            "reason": reason,
            "confidence": 0,
            "query_type": packet.get("query_type"),
            "intent": packet.get("intent"),
            "input_source": packet.get("input_source", "unknown"),
            "raw_text": packet.get("raw_text"),
            "needs_final_selection": True,
        }

    def _reject(
        self,
        reason: str,
        detail: str = "",
    ) -> Dict[str, Any]:

        return {
            "type": "memory_candidate",
            "source": "brain",
            "success": False,
            "candidate": None,
            "reason": reason,
            "detail": detail,
            "confidence": 0,
            "needs_final_selection": True,
        }

    # =====================================================
    # UTILITIES
    # =====================================================

    def _dedupe_memories(
        self,
        memories: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:

        final = []
        seen = set()

        for memory in memories or []:
            if not isinstance(memory, dict):
                continue

            content = self._normalize(memory.get("content", ""))

            if not content or content in seen:
                continue

            seen.add(content)
            final.append(memory)

        return final

    def _normalize(self, text: Any) -> str:
        return " ".join(str(text or "").lower().strip().split())

    def _track(
        self,
        function: str,
        success: bool = True,
        error: Optional[str] = None,
    ) -> None:

        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="brain",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
