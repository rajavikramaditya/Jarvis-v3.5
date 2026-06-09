# JARVIS v4 — Goal Intake (Phase 4)

Natural language goal intake converts user text into structured `GoalIntakeResult` contracts.

This is **intake/routing only** — not planning, tools, memory recall, or user-facing assistant behavior.

---

## Developer Demo

```bash
python scripts/v4_goal_intake_demo.py "Jarvis, mere project ka next best step batao."
```

Example output shape:

```text
goal_type: project_planning
tool_need: likely
memory_need: likely
risk_hint: read
clarification_required: false
provider_status: unconfigured
used_fallback: true
```

---

## Service Entry Point

```python
from core.services.v4.goal_intake import GoalIntakeService

result = GoalIntakeService().intake("Research karke batao best model provider strategy kya hogi.")
print(result.intake.goal_type)  # research
```

Optional provider wiring uses the Phase 2/3 abstraction. When provider config is missing, deterministic intake is used safely.

---

## Supported Languages (examples)

Hindi, Hinglish, and English phrase signals are handled by the deterministic analyzer. Provider-backed intake remains optional.

---

## Boundaries

- No tool execution
- No repository inspection during intake
- No memory recall
- No v3.5 runtime bridge
