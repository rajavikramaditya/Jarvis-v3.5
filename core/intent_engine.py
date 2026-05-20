# =========================================================
# FILE: core/intent_engine.py
# JARVIS v3.5 — FAST INTENT LABEL ENGINE
# =========================================================
#
# CONTRACT:
# - Fast intent detection only
# - Deep understanding nahi
# - Memory reasoning nahi
# - Final response nahi
# - Action execute nahi
#
# intent_engine + ai_understanding milkar structured packet banate hain.
# =========================================================

import re


class IntentEngine:
    VERSION = "3.5-fast-intent-labeler"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        print("\nFAST INTENT ENGINE READY")
        print("INTENT ENGINE FILE:", __file__)

    def detect(self, text):
        self._track("detect")

        raw = str(text or "").strip()
        q = self._normalize(raw)

        #

        if not q:

            return "empty"

        checks = [
            ("system_test", self._is_system_test),
            ("greeting", self._is_greeting),
            ("self_identity", self._is_self_identity),
            ("ask_social_status", self._is_social_status),
            ("ask_status", self._is_status),
            ("capabilities", self._is_capabilities),
            ("ask_preferences", self._is_preference_question),
            ("ask_goal", self._is_goal_question),
            ("ask_memory", self._is_memory_question),
            ("remember_fact", self._is_memory_statement),
            ("volume_up", self._is_volume_up),
            ("volume_down", self._is_volume_down),
            ("mute", self._is_mute),
            ("unmute", self._is_unmute),
            ("open_app", self._is_open_app),
            ("close_app", self._is_close_app),
            ("shutdown", self._is_shutdown),
            ("restart", self._is_restart),
            ("sleep", self._is_sleep),
            ("play_youtube", self._is_youtube),
            ("weather", self._is_weather),
            ("google_search", self._is_search),
        ]

        for intent, checker in checks:
            try:
                if checker(q):

                    self._observe(f"Intent detected: {intent}")
                    return intent
            except Exception as e:
                self._track("detect", success=False, error=str(e))

        self._observe("Intent detected: unknown")
        return "unknown"

    # =====================================================
    # BASIC INTENTS
    # =====================================================

    def _is_greeting(self, q):
        return q in {
            "hello",
            "hi",
            "hey",
            "jarvis",
            "hello jarvis",
            "hi jarvis",
            "good morning",
            "good evening",
            "good night",
            "namaste",
            "suno",
        }

    def _is_self_identity(self, q):
        patterns = [
            r"\btum kaun ho\b",
            r"\bkaun ho\b",
            r"\bwho are you\b",
            r"\bhu are you\b",
            r"\bwhat are you\b",
            r"\btumhara naam\b",
            r"\btumhara kya naam\b",
            r"\btumhara naam kya\b",
            r"\bwhat is your name\b",
            r"\bwhats your name\b",
            r"\bkya naam hai\b",
            r"\bapna parichay\b",
            r"\bintroduce yourself\b",
        ]
        return self._match(q, patterns)

    def _is_social_status(self, q):
        patterns = [
            r"\bkaise ho\b",
            r"\btum kaise ho\b",
            r"\bhow are you\b",
            r"\bhow r u\b",
            r"\bhow are u\b",
            r"\bhu r u\b",
        ]
        return self._match(q, patterns)

    def _is_status(self, q):
        patterns = [
            r"\bcheck your health\b",
            r"\bhealth test\b",
            r"\bhealth test karo\b",
            r"\bsystem health\b",
            r"\bhealth report\b",
            r"\bdiagnostics\b",
            r"\brun diagnostics\b",
            r"\bself diagnose\b",
            r"\bcheck yourself\b",
            r"\bkya problem hai\b",
        ]
        return self._match(q, patterns)

    def _is_capabilities(self, q):
        patterns = [
            r"\btum kya kar sakte ho\b",
            r"\btumhari capabilities\b",
            r"\bcapabilities kya\b",
            r"\bactive systems\b",
            r"\bkaun si capability\b",
        ]
        return self._match(q, patterns)

    def _is_system_test(self, q):
        patterns = [
            r"\bsystem test\b",
            r"\brun system test\b",
            r"\btest system\b",
            r"\bjarvis test\b",
            r"\bsystem test karo\b",
            r"\brun diagnostics\b",
            r"\bself test\b",
            r"\bdiagnostic test\b",
        ]
        return self._match(q, patterns)

    # =====================================================
    # MEMORY INTENTS
    # =====================================================

    def _is_memory_statement(self, q):
        patterns = [
            r"\bmujhe\b.+\bpasand\b",
            r"\bi like\b.+",
            r"\bmy favorite\b.+",
            r"\bmy favourite\b.+",
            r"\bmera goal\b.+",
            r"\bmera gol\b.+",
            r"\bmy goal\b.+",
            r"\bi want to build\b.+",
            r"\bi want to make\b.+",
            r"\bbanana mera goal\b",
            r"\bbanana mera gol\b",
            r"\bremember that\b.+",
            r"\byad rakh\b.+",
            r"\byaad rakh\b.+",
            r"\bjarvis\b.+\bpasand\b",
            r"\btumhe\b.+\bpasand\b",
            r"\btumhen\b.+\bpasand\b",
            r"\btumko\b.+\bpasand\b",
            r"\byou like\b.+",
        ]
        return self._match(q, patterns)

    def _is_preference_question(self, q):
        patterns = [
            r"\bmujhe kya pasand\b",
            r"\bbatao mujhe kya pasand\b",
            r"\bmeri pasand\b",
            r"\bwhat do i like\b",
            r"\bmy preferences\b",
            r"\bmy preference\b",
        ]
        return self._match(q, patterns)

    def _is_goal_question(self, q):
        patterns = [
            r"\bmera goal kya\b",
            r"\bmera gol kya\b",
            r"\bwhat is my goal\b",
            r"\bwhat do i want\b",
            r"\bmain kya banana chahta\b",
        ]
        return self._match(q, patterns)

    def _is_memory_question(self, q):
        patterns = [
            r"\btumhe kya yaad\b",
            r"\bwhat do you remember\b",
            r"\bmere bare me kya\b",
            r"\bmere bare mein kya\b",
            r"\bwhat do you know about me\b",
        ]
        return self._match(q, patterns)

    # =====================================================
    # ACTION INTENTS
    # =====================================================

    def _is_volume_up(self, q):
        patterns = [
            r"\bvolume up\b",
            r"\bvolume badhao\b",
            r"\bawaz badhao\b",
            r"\bawaaz badhao\b",
            r"\bsound badhao\b",
        ]
        return self._match(q, patterns)

    def _is_volume_down(self, q):
        patterns = [
            r"\bvolume down\b",
            r"\bvolume kam\b",
            r"\bawaz kam\b",
            r"\bawaaz kam\b",
            r"\bsound kam\b",
        ]
        return self._match(q, patterns)

    def _is_mute(self, q):
        return q in {
            "mute",
            "mute kar do",
            "volume mute",
            "volume mute kar do",
            "awaaz mute kar do",
            "awaz mute kar do",
            "sound mute kar do",
            "sound band",
            "awaz band",
            "awaaz band",
            "volume mute",
        }

    def _is_unmute(self, q):
        return q in {
            "unmute karo",
            "unmute kar do",
            "volume mute hatao",
            "volume unmute kar do",
            "awaaz khol do",
            "awaz unmute kar do",
            "sound unmute kar do",
            "sound chalu karo",
            "awaz kholo",
            "awaaz gayab hai",
            "volume unmute",
        }

    def _is_open_app(self, q):
        patterns = [
            r"\b.+ kholo\b",
            r"\bopen .+",
            r"\bstart .+",
            r"\b.+ open karo\b",
        ]
        return self._match(q, patterns)

    def _is_close_app(self, q):
        patterns = [
            r"\b.+ band karo\b",
            r"\bclose .+",
            r"\bclose it\b",
            r"\bit band karo\b",
            r"\byoutube band karo\b",
            r"\bnotepad band karo\b",
        ]
        return self._match(q, patterns)

    def _is_shutdown(self, q):
        return q in {
            "shutdown",
            "shut down",
            "jarvis shutdown",
            "jarvis shut down",
            "close jarvis",
            "exit",
            "quit",
            "band ho jao",
            "band ho ja",
            "jarvis band ho jao",
            "shutdown ho jao",
            "shutdown karo",
            "exit karo",
            "band kar do",
            "chalo exit karo",
        }

    def _is_restart(self, q):
        return q in {"restart", "restart karo", "reboot"}

    def _is_sleep(self, q):
        return q in {"sleep", "sleep mode", "so jao"}

    def _is_youtube(self, q):
        if "band karo" in q or "close" in q:
            return False

        patterns = [
            r"\byoutube\b.+",
            r"\byoutube par\b.+",
            r"\byoutube pe\b.+",
            r"\bplay song\b",
            r"\bgana chalao\b",
            r"\bgaana chalao\b",
            r"\bsong chalao\b",
        ]

        return self._match(q, patterns)

    def _is_weather(self, q):
        patterns = [
            r"\bmausam\b",
            r"\bweather\b",
            r"\baaj mausam\b",
        ]
        return self._match(q, patterns)

    def _is_search(self, q):
        patterns = [
            r"\bgoogle\b.+",
            r"\bsearch\b.+",
            r"\bdhundho\b.+",
            r"\bfind\b.+",
        ]
        return self._match(q, patterns)

    # =====================================================
    # HELPERS
    # =====================================================

    def _normalize(self, text):
        text = str(text or "").lower().strip()
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        # Assistant name / wake word cleanup.
        # Ye command ka part nahi, addressing word hai.
        wake_words = {
            "jarvis",
            "jarvish",
            "jarv",
            "jar",
            "hey jarvis",
            "hello jarvis",
        }

        words = text.split()
        words = [w for w in words if w not in {"jarvis", "jarv", "jarvish", "jar"}]
        text = " ".join(words).strip()

        return text

    def _match(self, text, patterns):
        return any(re.search(pattern, text) for pattern in patterns)

    def _observe(self, text):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.observe(text)
        except Exception:
            pass

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="intent_engine",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
