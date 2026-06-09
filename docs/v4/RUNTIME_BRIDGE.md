# JARVIS v4 — v3.5 Runtime Bridge (Phase 8)

Connects v4 structured decisions to the certified v3.5 `run_goal_outcome()` path.

v4 decides and prepares; v3.5 remains authoritative for execution lifecycle.

---

## Developer Demo

```bash
python scripts/v4_runtime_bridge_demo.py "Jarvis, mere project ka next best step batao."
python scripts/v4_runtime_bridge_demo.py "Delete old files from the repo."
```

---

## Service Entry Point

```python
from core.services.v4.runtime_bridge import V4RuntimeBridgeService

bridge = V4RuntimeBridgeService(outcome_runner=run_goal_outcome)
result = bridge.bridge(
    "Jarvis, mere project ka next best step batao.",
    base_dir=".",
    execute_runtime=True,
)
```

---

## Boundary Rules

- No parallel runtime or competing orchestration
- No direct tool execution from v4
- No direct memory writes from v4
- Blocked or invalid plans do not reach runtime
- Approval and verification requirements stay visible in payload metadata
- Goal completion is not claimed unless v3.5 runtime executes and verifies

---

## What Phase 8 Does Not Do

- Full user-facing chat UI (Phase 9)
- Research or coding workflows (Phases 11–12)
- Tool selection intelligence (Phase 10)
