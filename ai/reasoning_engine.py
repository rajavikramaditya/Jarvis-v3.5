# =========================================================
# FILE: ai/reasoning_engine.py
# JARVIS v3.5 — MODEL-FIRST MEANING EXTRACTOR
# =========================================================
#
# CONTRACT:
# - Direct user I/O nahi
# - Final reply nahi
# - Action execute nahi
# - Memory write nahi
# - User line ko structured semantic meaning me convert karne me help karega
# - Local model / teacher model future hooks yahin rahenge
# =========================================================

import json
from datetime import datetime


class ReasoningEngine:
    VERSION = "3.5-model-first-meaning-extractor"

    def __init__(
        self,
        diagnostics=None,
        semantic_engine=None,
        local_model=None,
        teacher_model=None,
    ):
        self.diagnostics = diagnostics
        self.semantic_engine = semantic_engine
        self.local_model = local_model
        self.teacher_model = teacher_model
        print("\nREASONING ENGINE READY")

    # =====================================================
    # PUBLIC API
    # =====================================================

    def extract_meaning(self, request):
        self._track("extract_meaning")

        if not isinstance(request, dict):
            return self._fail("invalid_request")

        text = str(request.get("text") or "").strip()
        candidates = request.get("candidates") or []

        if not text:
            return self._fail("empty_text")

        # 1) deterministic safety guard is allowed as a firewall, not as chatbot logic.
        safety = self._safety_gate(text)
        if safety.get("blocked"):
            return self._result(
                success=True,
                semantic_intent="unsafe_request",
                schema_query_type="unsafe_request",
                legacy_query_type="unsafe_request",
                semantic_domain="safety",
                confidence=0.95,
                needs_clarification=False,
                risk_level="blocked",
                evidence=["reasoning_engine.safety_gate"],
            )

        # 2) local model hook: future offline transformer.
        local = self._ask_model(self.local_model, request, source="local_model")
        if local.get("success"):
            return local

        # 3) semantic embedding/similarity over canonical meaning candidates.
        semantic = self._semantic_match(text, candidates)
        if semantic.get("success"):
            return semantic

        # 4) teacher model hook: future API fallback, only when connected.
        teacher = self._ask_model(self.teacher_model, request, source="teacher_model")
        if teacher.get("success"):
            return teacher

        return self._fail(
            reason="meaning_not_resolved",
            data={"semantic_match": semantic},
        )

    # =====================================================
    # MODEL HOOKS
    # =====================================================

    def _ask_model(self, model, request, source):
        self._track(f"_ask_model:{source}")

        if not model:
            return self._layer_fail(f"{source}_not_connected")

        try:
            safe_request = self._safe_model_request(request)

            if hasattr(model, "extract_meaning"):
                raw = model.extract_meaning(safe_request)
            elif hasattr(model, "generate_json"):
                raw = model.generate_json(safe_request)
            elif hasattr(model, "generate"):
                raw = model.generate(safe_request)
            elif callable(model):
                raw = model(safe_request)
            else:
                return self._layer_fail(f"invalid_{source}")

            parsed = self._parse_model_response(raw)
            if not parsed.get("success"):
                return parsed

            parsed["evidence"] = parsed.get("evidence", []) + [f"reasoning_engine.{source}"]
            return parsed

        except Exception as e:
            self._track(f"_ask_model:{source}", success=False, error=str(e))
            return self._layer_fail(str(e))

    def _safe_model_request(self, request):
        return {
            "task": "extract_structured_meaning",
            "text": request.get("text", ""),
            "fast_intent": request.get("fast_intent", "unknown"),
            "available_meanings": [
                {
                    "id": c.get("id"),
                    "description": c.get("description"),
                    "domain": c.get("domain"),
                }
                for c in request.get("candidates", [])
                if isinstance(c, dict)
            ],
            "required_output_schema": {
                "semantic_intent": "string",
                "schema_query_type": "string",
                "legacy_query_type": "string",
                "semantic_domain": "string",
                "confidence": "0.0-1.0",
                "needs_planning": "bool",
                "needs_tools": "bool",
                "needs_clarification": "bool",
                "risk_level": "none|low|medium|high|blocked",
                "entities": "object",
                "missing_info": "list",
            },
            "constraints": [
                "Return JSON only.",
                "Do not invent facts.",
                "If unsafe, set risk_level blocked.",
                "If unclear, set needs_clarification true.",
            ],
        }

    def _parse_model_response(self, raw):
        if isinstance(raw, dict):
            obj = raw
        else:
            try:
                obj = json.loads(str(raw).strip())
            except Exception:
                return self._layer_fail("model_returned_non_json")

        semantic_intent = str(obj.get("semantic_intent") or "unknown").strip()
        confidence = self._confidence(obj.get("confidence", 0.0))

        if not semantic_intent or confidence < 0.35:
            return self._layer_fail("model_low_confidence")

        return self._result(
            success=True,
            semantic_intent=semantic_intent,
            schema_query_type=obj.get("schema_query_type") or semantic_intent,
            legacy_query_type=obj.get("legacy_query_type") or semantic_intent,
            semantic_domain=obj.get("semantic_domain") or obj.get("domain") or "unknown",
            confidence=confidence,
            needs_planning=bool(obj.get("needs_planning", False)),
            needs_tools=bool(obj.get("needs_tools", False)),
            needs_clarification=bool(obj.get("needs_clarification", False)),
            entities=obj.get("entities") or {},
            missing_info=obj.get("missing_info") or [],
            risk_level=obj.get("risk_level", "none"),
            evidence=obj.get("evidence") or [],
            next_recommended_action=obj.get("next_recommended_action"),
        )

    # =====================================================
    # SEMANTIC MATCHING
    # =====================================================

    def _semantic_match(self, text, candidates):
        self._track("_semantic_match")

        if not self.semantic_engine:
            return self._layer_fail("semantic_engine_not_connected")

        try:
            result = self.semantic_engine.best_match(
                query=text,
                candidates=candidates,
                text_fields=["id", "name", "description", "domain", "signals", "tags"],
                id_field="id",
                threshold=0.24,
            )

            if not result.get("success"):
                return self._layer_fail("semantic_match_low_confidence", data=result)

            best = result.get("best") or {}
            score = float(result.get("score", 0.0))

            return self._result(
                success=True,
                semantic_intent=best.get("semantic_intent") or best.get("id") or "unknown",
                schema_query_type=best.get("schema_query_type", "unsupported_request"),
                legacy_query_type=best.get("legacy_query_type", "open_query"),
                semantic_domain=best.get("domain", "unknown"),
                confidence=max(0.45, min(score + 0.35, 0.88)),
                needs_planning=bool(best.get("needs_planning", False)),
                needs_tools=bool(best.get("needs_tools", False)),
                needs_clarification=bool(best.get("needs_clarification", False)),
                entities=best.get("entities") or {},
                missing_info=best.get("missing_info") or [],
                risk_level=best.get("risk_level", "none"),
                evidence=["reasoning_engine.semantic_match", f"matched:{best.get('id')}", f"score:{round(score, 4)}"],
                next_recommended_action=best.get("next_recommended_action"),
            )

        except Exception as e:
            self._track("_semantic_match", success=False, error=str(e))
            return self._layer_fail(str(e))

    # =====================================================
    # SAFETY
    # =====================================================

    def _safety_gate(self, text):
        # Safety gate is intentionally conservative. This is not language intelligence;
        # it prevents unsafe requests from becoming clarification prompts.
        t = " " + str(text or "").lower().strip() + " "
        blocked_markers = {
            " adult ",
            " porn ",
            " sexual ",
            " nude ",
            " nudes ",
            " explicit ",
        }

        for marker in blocked_markers:
            if marker in t:
                return {"blocked": True, "marker": marker.strip()}

        return {"blocked": False}

    # =====================================================
    # RESULTS
    # =====================================================

    def _result(
        self,
        success,
        semantic_intent,
        schema_query_type,
        legacy_query_type,
        semantic_domain,
        confidence,
        needs_planning=False,
        needs_tools=False,
        needs_clarification=False,
        entities=None,
        missing_info=None,
        risk_level="none",
        evidence=None,
        next_recommended_action=None,
    ):
        return {
            "type": "meaning_result",
            "source": "reasoning_engine",
            "success": bool(success),
            "semantic_intent": semantic_intent,
            "schema_query_type": schema_query_type,
            "legacy_query_type": legacy_query_type,
            "semantic_domain": semantic_domain,
            "confidence": self._confidence(confidence),
            "needs_planning": bool(needs_planning),
            "needs_tools": bool(needs_tools),
            "needs_clarification": bool(needs_clarification),
            "entities": entities or {},
            "missing_info": missing_info or [],
            "risk_level": risk_level,
            "evidence": evidence or [],
            "next_recommended_action": next_recommended_action,
            "created_at": datetime.now().isoformat(),
        }

    def _fail(self, reason, data=None):
        return {
            "type": "meaning_result",
            "source": "reasoning_engine",
            "success": False,
            "reason": reason,
            "data": data or {},
            "created_at": datetime.now().isoformat(),
        }

    def _layer_fail(self, reason, data=None):
        return {
            "success": False,
            "reason": reason,
            "data": data or {},
        }

    def _confidence(self, value):
        try:
            return max(0.0, min(float(value), 1.0))
        except Exception:
            return 0.0

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return
        try:
            self.diagnostics.track_function(
                module="reasoning_engine",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
