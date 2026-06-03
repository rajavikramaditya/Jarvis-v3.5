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
        print("DEBUG LOCAL LLM EXTRACT CALLED:", text, fast_intent)
        print("DEBUG LOCAL LLM AVAILABLE:", self.available())

        prompt = f"""
You are the internal cognition layer of an AI assistant.

Your task is to infer the user's likely intention from natural language.

The input may be:
- incomplete
- casual
- vague
- topic-only
- conversational
- emotional
- action-oriented

Do NOT answer the user.
Do NOT explain.
Return ONLY valid JSON.

Interpret meaning naturally.

Examples of reasoning:
- a topic may imply learning/discussion
- a desire may imply recommendation/help
- an action phrase may imply system control
- a project phrase may imply planning/building

Return this exact JSON structure:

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

User input:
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
                return {
                    "type": "meaning_result",
                    "source": "local_llm",
                    "success": False,
                    "reason": f"http_{r.status_code}",
                }
                return None

            raw = r.json().get("response", "").strip()
            print("DEBUG LOCAL LLM RAW:", raw[:1000])
            start = raw.find("{")
            end = raw.rfind("}")

            if start == -1 or end == -1:
                return {
                    "type": "meaning_result",
                    "source": "local_llm",
                    "success": False,
                    "reason": "json_not_found",
                    "raw": raw[:300],
                }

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
        self.api_key = (api_key or os.getenv("GROQ_API_KEY") or "").strip()
        self.base_url = (base_url or os.getenv(
            "JARVIS_LLM_BASE_URL",
            "https://api.groq.com/openai/v1/chat/completions",
        )).strip()
        self.model = (model or os.getenv("JARVIS_LLM_MODEL", "llama-3.1-8b-instant")).strip()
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
You are the semantic understanding layer of JARVIS.

Infer the user's likely meaning.
Do not answer the user.
Return ONLY valid JSON.
semantic_intent must be one of:
greeting, presence_check, social_status, assistant_identity,
runtime_health, system_test, memory_save, memory_query,
action_request, website_build_request, app_build_request,
code_debug_request, learning_request, general_question, unknown
If user wants to build/create website → website_build_request.
If user gives bare topic/concept → learning_request.

Required JSON:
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

    def generate(self, request):
        if not self.available():
            return {
                "success": False,
                "source": self.provider_name,
                "reason": "cloud_llm_not_configured",
            }

        if isinstance(request, dict):
            text = request.get("text") or request.get("topic") or ""
            meaning = request.get("meaning") or {}
        else:
            text = str(request)
            meaning = {}

        prompt = f"""
Answer the user's request concisely.

Rules:
- Do not claim system actions.
- Do not invent personal facts.
- Keep answer reusable as local knowledge.
- Return plain text only.

User request:
{text}

Meaning:
{meaning}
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
                        {
                            "role": "system",
                            "content": "Answer concisely in plain text.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.2,
                    "max_tokens": 500,
                },
                timeout=self.timeout,
            )

            if r.status_code != 200:
                return {
                    "success": False,
                    "source": self.provider_name,
                    "reason": f"http_{r.status_code}",
                    "error": r.text[:500],
                }

            answer = r.json()["choices"][0]["message"]["content"].strip()

            return {
                "success": True,
                "source": self.provider_name,
                "content": answer,
            }

        except Exception as e:
            return {
                "success": False,
                "source": self.provider_name,
                "reason": str(e),
            }
