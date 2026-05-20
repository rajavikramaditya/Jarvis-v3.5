# =========================================================
# FILE: core/memory_validator.py
# JARVIS v3.5 — MEMORY FIREWALL
# =========================================================

import re


class MemoryValidator:
    VERSION = "3.5-memory-firewall"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        print("\nMEMORY VALIDATOR READY")

    # =====================================================
    # SAVE DECISION
    # =====================================================
    def detect_subject(self, text):
        q = self._normalize(text)

        if any(
            x in q
            for x in [
                "mujhe",
                "me",
                "mera",
                "mere",
                "hame",
                "hamko",
                "hamari",
                "hamare",
                "hamara",
                "ham",
                "meri",
                "main ",
                "i ",
                "my ",
            ]
        ):
            return "user"

        if any(
            x in q
            for x in [
                "tum",
                "tumhara",
                "your",
                "tumko",
                "jarvish",
                "tumse",
                "tumhare",
                "aapke",
                "aap",
                "jarvis",
                "you ",
            ]
        ):
            return "assistant_or_external"

        return "unknown"

    def should_save(self, text, packet=None):
        self._track("should_save")

        q = self._normalize(text)

        if not q:
            return False

        if not self.is_valid_content(q):
            return False

        if self._is_question(q):
            return False

        if self._is_command(q):
            return False

        if self._is_garbage(q):
            return False

        subject = self.detect_subject(q)

        if subject == "assistant_or_external":
            if self._is_assistant_profile_fact(q):
                return True
            return False

        if self._is_preference(q):
            return True

        if self._is_goal(q):
            return True

        if self._is_identity_fact(q):
            return True

        if self._is_project_fact(q):
            return True

        if self._explicit_memory_request(q):
            return True

        return False

    def _is_assistant_profile_fact(self, q):
        patterns = [
            r"\bjarvis\b.+\bpasand\b",
            r"\bjarvis\b.+\bdesigned\b",
            r"\bjarvis\b.+\bbuilt\b",
            r"\bjarvis\b.+\barchitecture\b",
            r"\btumko\b.+\bpasand\b",
            r"\btumhe\b.+\bpasand\b",
            r"\byou\b.+\blike\b",
            r"\byour role\b.+",
            r"\btumhara kaam\b.+",
            r"\btumhen\b.+\bpasand\b",
        ]

        if self._is_question(q):
            return False

        return self._match(q, patterns)

    # =====================================================
    # MEMORY TYPE
    # =====================================================

    def detect_memory_type(self, text):
        self._track("detect_memory_type")

        q = self._normalize(text)

        if self._is_preference(q):
            return "preference"

        if self._is_goal(q):
            return "goal"

        if self._is_identity_fact(q):
            return "identity"

        if self._is_project_fact(q):
            return "project"

        if self._is_skill(q):
            return "skill"

        if self._is_assistant_profile_fact(q):
            return "assistant_profile"

        return "long_term"

    def importance_for(self, text, memory_type=None):
        self._track("importance_for")

        memory_type = memory_type or self.detect_memory_type(text)

        scores = {
            "goal": 95,
            "identity": 90,
            "project": 88,
            "preference": 75,
            "skill": 70,
            "long_term": 60,
            "general": 45,
        }

        return scores.get(memory_type, 50)

    # =====================================================
    # FILTER FOR RECALL
    # =====================================================

    def filter_memories(self, memories):
        self._track("filter_memories")

        clean = []

        for memory in memories or []:
            if not isinstance(memory, dict):
                continue

            content = memory.get("content", "")
            memory_type = str(memory.get("memory_type", "general")).lower()

            if not self.is_valid_content(content):
                continue

            if memory_type in {
                "assistant_response",
                "raw_user_input",
                "diagnostic",
                "system_test",
                "reflection",
                "error_log",
                "temporary",
            }:
                continue

            if self._is_question(content):
                continue

            if self._is_garbage(content):
                continue

            clean.append(memory)

        return clean

    # =====================================================
    # CONTENT VALIDITY
    # =====================================================

    def is_valid_content(self, text):
        self._track("is_valid_content")

        q = self._normalize(text)

        if not q:
            return False

        if len(q) < 3:
            return False

        if len(q.split()) == 1 and q not in {"jarvis", "python"}:
            return False

        bad_exact = {
            "hello",
            "hi",
            "hey",
            "good morning",
            "good evening",
            "ok",
            "okay",
            "haan",
            "ha",
            "yes",
            "no",
            "thanks",
            "thank you",
            "listening",
        }

        if q in bad_exact:
            return False

        return True

    # =====================================================
    # PATTERNS
    # =====================================================

    def _is_preference(self, q):
        patterns = [
            r"\bmujhe\b.+\bpasand\b",
            r"\bi like\b.+",
            r"\bmy favorite\b.+",
            r"\bmy favourite\b.+",
            r"\bmeri pasand\b.+",
        ]
        return self._match(q, patterns)

    def _is_goal(self, q):
        patterns = [
            r"\bmera goal\b.+",
            r"\bmera gol\b.+",
            r"\bmy goal\b.+",
            r"\bi want to build\b.+",
            r"\bi want to make\b.+",
            r"\bmain\b.+\bbanana chahta\b",
            r"\bbanana mera goal\b",
            r"\bbanana mera gol\b",
        ]
        return self._match(q, patterns)

    def _is_identity_fact(self, q):
        patterns = [
            r"\bmera naam\b.+",
            r"\bmy name is\b.+",
            r"\bmain\b.+\bhoon\b",
            r"\bi am\b.+",
        ]

        if self._is_question(q):
            return False

        return self._match(q, patterns)

    def _is_project_fact(self, q):
        patterns = [
            r"\bjarvis\b.+\bproject\b",
            r"\bproject\b.+\bjarvis\b",
            r"\bjarvis\b.+\bbanana\b",
            r"\bjarvis\b.+\bbuild\b",
            r"\barchitecture\b",
            r"\bmodule\b",
        ]
        return self._match(q, patterns)

    def _is_skill(self, q):
        patterns = [
            r"\bmujhe\b.+\baata hai\b",
            r"\bi can\b.+",
            r"\bmeri skill\b.+",
            r"\bmy skill\b.+",
        ]
        return self._match(q, patterns)

    def _explicit_memory_request(self, q):
        patterns = [
            r"\bremember that\b.+",
            r"\byaad rakh\b.+",
            r"\byad rakh\b.+",
            r"\bsave this\b.+",
            r"\bmemory me save\b.+",
        ]
        return self._match(q, patterns)

    def _is_question(self, q):
        words = set(q.split())
        question_words = {
            "kya",
            "kaise",
            "kyu",
            "kab",
            "where",
            "what",
            "who",
            "why",
            "how",
            "when",
        }
        return bool(words & question_words) or "?" in q

    def _is_command(self, q):
        patterns = [
            r"\bkholo\b",
            r"\bband karo\b",
            r"\bvolume\b",
            r"\bshutdown\b",
            r"\brestart\b",
            r"\byoutube\b.+\bchalao\b",
            r"\bsearch\b",
            r"\bgoogle\b",
        ]
        return self._match(q, patterns)

    def _is_garbage(self, q):
        if len(q.split()) <= 1:
            return True

        repeated = len(set(q.split())) <= 1 and len(q.split()) > 2
        if repeated:
            return True

        incomplete_endings = {
            "mera",
            "meri",
            "mujhe",
            "my",
            "i want",
            "what",
            "kaise",
            "kya",
        }

        return q in incomplete_endings

    # =====================================================
    # UTILS
    # =====================================================

    def _normalize(self, text):
        text = str(text or "").lower().strip()
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def _match(self, text, patterns):
        return any(re.search(pattern, text) for pattern in patterns)

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return
        try:
            self.diagnostics.track_function(
                module="memory_validator",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
