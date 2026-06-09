# JARVIS v4 — Planning Intelligence (Phase 7)

Creates structured plans from Phase 4 goal intake, Phase 5 intent/clarification, and Phase 6 memory reasoning output.

This phase does **not** execute tools, perform research, write memory, or call the v3.5 runtime.

---

## Developer Demo

```bash
python scripts/v4_planning_demo.py "Jarvis, mere project ka next best step batao."
```

---

## Service Entry Point

```python
from core.services.v4.planning_service import PlanningService, format_planning_summary

result = PlanningService().plan("Jarvis, mere project ka next best step batao.")
print(format_planning_summary(result))
```

Plans include goal summary, assumptions, success criteria, task breakdown, dependencies, tool/memory needs, risk level, approval needs, verification approach, and expected output.

When clarification is required, the service returns a **blocked** pre-plan with blocker, required clarification, and safe default — not a fake execution plan.

---

## Boundaries

- No tool execution
- No memory writes
- No v3.5 runtime bridge
- No repository inspection at planning time
- v3.5 authority preserved; model confidence is not completion evidence
