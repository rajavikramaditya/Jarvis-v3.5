# JARVIS v4 — Memory-Aware Reasoning (Phase 6)

Decides whether memory is needed, which memory types matter, what recall query to use, and how conflicts with repository evidence are handled.

This phase does **not** perform full recall, memory writes, planning, or tool execution.

---

## Developer Demo

```bash
python scripts/v4_memory_reasoning_demo.py "Humne v3.5 ko freeze kyun kiya tha?"
```

---

## Service Entry Point

```python
from core.services.v4.memory_reasoning import MemoryReasoningService

result = MemoryReasoningService().evaluate("Jarvis, mere project ka next best step batao.")
print(result.decision.memory_needed, result.decision.recall_query)
```

Optional fixtures:

- `MemoryContextFixture` — available/ignored/stale memory types for tests
- `MemoryEvidenceSnapshot` — memory vs repository evidence conflict modeling

---

## Conflict Rule

If memory conflicts with current repository evidence, **repository evidence wins**.

---

## Boundaries

- No memory writes
- No v3.5 runtime bridge
- No direct memory service imports in v4 reasoning layer
