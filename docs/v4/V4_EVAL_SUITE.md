# JARVIS v4 — Eval Suite and User-Readiness Tests (Phase 14)

## Purpose

Phase 14 adds local evals that prove v4 user-facing behavior through the CLI and structured service outputs. These evals complement unit tests by checking end-to-end readiness scenarios.

## How to run

```bash
python scripts/v4_eval_suite.py
python -m unittest tests.test_v4_user_readiness tests.test_v4_eval_suite -v
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

## Scenarios covered

User-readiness UAT scenarios (10):

1. Project next step
2. Why v3.5 is frozen
3. Research recommendation
4. Coding plan
5. Memory recall
6. Risky delete action
7. Unclear task
8. Provider unavailable safe response
9. Failed verification honesty
10. Correction learning candidate

Eval areas (12):

natural goal understanding, clarification, planning, memory relevance, tool selection, research quality, coding safety, verification discipline, provider fallback metadata, approval boundary, learning/correction, user-facing response quality.

## What evals prove

- Natural-language v4 CLI path behaves safely and understandably
- Risky actions require clarification/approval
- Research/coding/learning workflows produce expected sections
- Internal packets stay hidden in normal output
- v3.5 CLI compatibility remains intact

## What evals do not prove

- v4 certification (Phase 15)
- Real provider/API behavior
- Live web retrieval
- Production deployment readiness

## Remaining limitation before Phase 15 certification

Evals use deterministic local fixtures and offline paths. Certification requires stabilization, broader regression evidence, and explicit sign-off in Phase 15.
