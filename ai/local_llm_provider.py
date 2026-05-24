import json
import requests
import os


class LocalLLMProvider:
    def __init__(
        self,
        model="gemma3:1b",
        endpoint="http://localhost:11434/api/generate",
        timeout=60,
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
                    "options": {
                        "temperature": 0,
                        "num_predict": 160,
                    },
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
        except Exception as e:
            return {
                "type": "meaning_result",
                "source": "local_llm",
                "success": False,
                "reason": str(e),
            }


class CloudLLMProvider:
    def __init__(
        self,
        api_key=None,
        base_url=None,
        model=None,
        provider_name="cloud_llm",
        timeout=25,
        enabled=True,
    ):
        self.api_key = api_key or os.getenv("JARVIS_LLM_API_KEY")
        self.base_url = base_url or os.getenv(
            "JARVIS_LLM_BASE_URL",
            "https://api.groq.com/openai/v1/chat/completions",
        )
        self.model = model or os.getenv("JARVIS_LLM_MODEL", "llama-3.1-8b-instant")
        self.provider_name = provider_name
        self.timeout = timeout
        self.enabled = (
            enabled and os.getenv("JARVIS_OFFLINE_ONLY", "false").lower() != "true"
        )

    def available(self):
        return bool(self.enabled and self.api_key and self.base_url and self.model)

    def extract_meaning(self, text, fast_intent="unknown"):
        if isinstance(text, dict):
            fast_intent = text.get("fast_intent", fast_intent)
            text = text.get("text", "")

        if not self.available():
            return {
                "type": "meaning_result",
                "source": self.provider_name,
                "success": False,
                "reason": "cloud_llm_not_configured",
            }

        prompt = f"""
You are the reasoning core of JARVIS.

Return ONLY valid JSON. No markdown. No explanation.

Output schema:
{{
  "semantic_intent": "",
  "schema_query_type": "",
  "legacy_query_type": "",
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
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": "Return only valid JSON."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0,
                    "max_tokens": 300,
                },
                timeout=self.timeout,
            )

            if r.status_code != 200:
                return {
                    "type": "meaning_result",
                    "source": self.provider_name,
                    "success": False,
                    "reason": f"http_{r.status_code}",
                    "error": r.text[:500],
                }

            raw = r.json()["choices"][0]["message"]["content"].strip()
            start = raw.find("{")
            end = raw.rfind("}")

            if start == -1 or end == -1:
                return {
                    "type": "meaning_result",
                    "source": self.provider_name,
                    "success": False,
                    "reason": "json_not_found",
                    "raw": raw[:500],
                }

            parsed = json.loads(raw[start : end + 1])

            return {
                "type": "meaning_result",
                "source": self.provider_name,
                "success": True,
                **parsed,
            }

        except Exception as e:
            return {
                "type": "meaning_result",
                "source": self.provider_name,
                "success": False,
                "reason": str(e),
            }
