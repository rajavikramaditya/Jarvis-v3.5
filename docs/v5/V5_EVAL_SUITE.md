# JARVIS v5 Eval Suite

Deterministic local evals for the Stage 2 daily assistant CLI.

## Purpose

Prove that the v5 CLI dashboard and inspection commands work reliably for daily use without network access, provider keys, or uncontrolled mutation.

## How to run

```bash
python scripts/v5_eval_suite.py
python -m unittest tests.test_v5_eval_suite
python -m unittest tests.test_v5_daily_use_readiness
```

Exit code is `0` only when all scenarios pass.

## Scenarios covered

Daily-use UAT (10):

1. Empty dashboard
2. Run history
3. Approval queue
4. Memory browser
5. Artifact browser
6. Owner preferences
7. Tasks and pending decisions
8. System status
9. Lifecycle cancel safety (proposal-only, no approval bypass)
10. JSON dashboard output

Behavior eval areas (15):

- dashboard, history, approvals, memory, artifacts, preferences, tasks, decisions, status visibility
- lifecycle proposal safety
- JSON output safety
- empty/missing store handling
- no internal object dumps
- v3.5/v4 CLI compatibility
- no uncontrolled mutation on view commands

## What it proves

- Practical CLI commands render readable summaries
- Missing/empty stores fail safely
- Task lifecycle defaults to propose-only
- JSON output is valid and does not leak internal objects
- v3.5 and v4 launcher paths still work

## What it does not prove

- v5 certification (Phase 11)
- Final visual dashboard UX
- Voice, web UI, or provider-backed reasoning
- Production deployment readiness

## Next step

Phase 11 — V5 Stabilization and Certification remains pending.
