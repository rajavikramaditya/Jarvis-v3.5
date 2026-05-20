import json
import requests


class LocalLLMProvider:
    def __init__(
        self,
        model="gemma3:1b",
        endpoint="http://localhost:11434/api/generate",
        timeout=25,
    ):
        self.model = model
        self.endpoint = endpoint
        self.timeout = timeout

    def available(self):
        try:
            r = requests.get("http://localhost:11434/api/tags", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    def extract_meaning(self, text, fast_intent="unknown"):
        prompt = f"""
You are the reasoning core of JARVIS.

Task:
Understand the user's command and return ONLY valid JSON.

Rules:
- no explanation
- no markdown
- no extra text
- JSON only

Output schema:
{{
  "semantic_intent": "",
  "query_type": "",
  "semantic_domain": "",
  "confidence": 0.0,
  "needs_planning": false,
  "needs_tools": false,
  "needs_clarification": false,
  "risk_level": "none",
  "entities": {{}},
  "missing_info": []
}}

Fast intent hint:
{fast_intent}

User:
{text}
"""

        try:
            r = requests.post(
                self.endpoint,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=self.timeout,
            )

            if r.status_code != 200:
                return None

            raw = r.json().get("response", "").strip()

            start = raw.find("{")
            end = raw.rfind("}")

            if start == -1 or end == -1:
                return None

            parsed = json.loads(raw[start : end + 1])

            return {
                "type": "meaning_result",
                "source": "local_llm",
                "success": True,
                **parsed,
            }

        except Exception:
            return None
