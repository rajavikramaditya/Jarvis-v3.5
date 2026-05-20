class RequestRouter:
    VERSION = "3.5-request-router"

    FAST_INTENTS = {
        "greeting",
        "farewell",
        "system_test",
        "shutdown",
        "ask_status",
        "ask_social_status",
        "self_identity",
        "ask_preferences",
    }

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        print("\nREQUEST ROUTER READY")

    def pre_route(self, fast_intent=None):
        if fast_intent in self.FAST_INTENTS:
            return {
                "type": "routing_decision",
                "route": "fast_execution",
                "reason": "fast_intent_match",
                "fast_intent": fast_intent,
            }

        return {
            "type": "routing_decision",
            "route": "deep_reasoning",
            "reason": "no_fast_match",
            "fast_intent": fast_intent,
        }

    def route(self, fast_intent=None, semantic_packet=None):
        semantic_packet = semantic_packet or {}

        if fast_intent in self.FAST_INTENTS:
            return self.pre_route(fast_intent)

        semantic_intent = semantic_packet.get("semantic_intent", "unknown")
        confidence = semantic_packet.get("confidence", 0.0)
        needs_planning = semantic_packet.get("needs_planning", False)
        needs_tools = semantic_packet.get("needs_tools", False)

        try:
            confidence = float(confidence)
        except Exception:
            confidence = 0.0

        if (
            semantic_intent in self.FAST_INTENTS
            and confidence >= 0.70
            and not needs_planning
            and not needs_tools
        ):
            return {
                "type": "routing_decision",
                "route": "fast_execution",
                "reason": "semantic_fast_match",
                "fast_intent": fast_intent,
                "semantic_intent": semantic_intent,
            }

        return {
            "type": "routing_decision",
            "route": "deep_reasoning",
            "reason": "requires_deep_reasoning",
            "fast_intent": fast_intent,
            "semantic_intent": semantic_intent,
        }
