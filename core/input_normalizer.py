# =========================================================
# FILE: core/input_normalizer.py
# JARVIS v3.5 — INPUT NORMALIZATION INTERFACE
# =========================================================
#
# CONTRACT:
# - Raw input ko standard input packet me convert karega.
# - Intent decide nahi karega.
# - Meaning/semantic reasoning nahi karega.
# - Final response nahi banayega.
# - Memory/action/self-awareness me interfere nahi karega.
# - Future transformer / embedding / semantic model ke liye stable entry point.
# =========================================================

import re
from datetime import datetime


class InputNormalizer:
    VERSION = "3.5-input-normalization-interface"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        print("\nINPUT NORMALIZER READY")

    def normalize(self, raw_text, input_source="text", context=None):
        self._track("normalize")

        raw = str(raw_text or "")
        clean = self._basic_cleanup(raw)

        return {
            "type": "input_packet",
            "success": bool(clean),
            "raw_text": raw.strip(),
            "normalized_text": clean,
            "input_source": input_source,
            "language_hint": self._language_hint(clean),
            "semantic_ready": bool(clean),
            "confidence": None,
            "transformations": {
                "basic_cleanup": clean != raw.strip(),
            },
            "context": context or {},
            "created_at": datetime.now().isoformat(),
        }

    def clean_text(self, raw_text):
        packet = self.normalize(raw_text)
        return packet.get("normalized_text", "")

    def _basic_cleanup(self, text):
        text = str(text or "").strip().lower()
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        phrase_map = {
            "by": "bye",
            "hu r u": "how are you",
            "how r u": "how are you",
            "how are u": "how are you",
            "helth test": "health test",
            "health tast": "health test",
            "shut down": "shutdown",
        }

        word_map = {
            "jarvish": "jarvis",
            "jar": "jarvis",
            "helth": "health",
            "tast": "test",
        }

        speech_artifacts = {
            "question mark",
            "comma",
            "full stop",
            "dot",
            "exclamation mark",
        }

        for source, target in phrase_map.items():
            text = re.sub(r"\b" + re.escape(source) + r"\b", target, text)

        words = [word_map.get(w, w) for w in text.split()]
        text = " ".join(words)

        for artifact in speech_artifacts:
            text = re.sub(r"\b" + re.escape(artifact) + r"\b", " ", text)

        # Wake word sirf addressing position par remove karo.
        # Sentence ke subject "jarvis ko..." ko preserve karo.
        words = text.split()

        if words and words[0] in {"jarvis", "jarv"}:
            if len(words) > 1 and words[1] not in {"ko", "ka", "ki", "ke"}:
                words = words[1:]

        if words and words[-1] in {"jarvis", "jarv"}:
            words = words[:-1]

        text = " ".join(words)

        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _language_hint(self, text):
        q = str(text or "").lower()

        hindi_markers = {
            "mujhe",
            "tum",
            "kya",
            "kaise",
            "pasand",
            "naam",
            "batao",
            "mera",
            "meri",
            "hai",
            "ho",
        }

        english_markers = {
            "what",
            "who",
            "how",
            "why",
            "when",
            "you",
            "my",
            "like",
            "name",
            "are",
            "is",
        }

        words = set(q.split())

        has_hi = bool(words & hindi_markers)
        has_en = bool(words & english_markers)

        if has_hi and has_en:
            return "hi-en"

        if has_hi:
            return "hi"

        if has_en:
            return "en"

        return "unknown"

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="input_normalizer",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
