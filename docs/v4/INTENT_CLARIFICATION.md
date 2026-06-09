# JARVIS v4 — Intent Interpretation and Clarification (Phase 5)

Builds on Phase 4 goal intake to decide whether JARVIS can proceed or must ask a targeted clarification question.

Not planning, memory recall, tool execution, or user-facing chat.

---

## Developer Demo

```bash
python scripts/v4_intent_clarification_demo.py "Delete old files from the repo."
```

---

## Service Entry Point

```python
from core.services.v4.intent_clarification import IntentClarificationService

result = IntentClarificationService().evaluate("Code me issue dhundo aur fix proposal do.")
print(result.clarification.question)
```

Returns structured `IntentInterpretation`, `ClarificationDecision`, recommendation, risk level, and approval hint.

---

## Boundaries

- Targeted questions only (no generic "what do you want?" prompts)
- Hindi, Hinglish, and English clarification examples supported
- Provider optional; deterministic fallback when unavailable
