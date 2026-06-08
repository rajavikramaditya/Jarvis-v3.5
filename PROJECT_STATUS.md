# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** Phase 14 — Storage Upgrade Path

**Checkpoint Name:** Storage Upgrade Path (ARCHITECTURE_EXECUTION_ORDER.md §Phase 14)

**Status:** NOT_STARTED

**Reason:**

Phase 13 exit criteria verified (2026-06-08). Per sequential execution order, Phase 14 is next.

---

## Last Verified Checkpoint

**Checkpoint ID:** Phase 13 — Replay and Regression Evals

**Verification Evidence:**

- `RuntimeReplayHarness` — replays golden tasks and stored replay cases via `RuntimeOutcomeHarness`
- `runtime_golden_tasks.py` — protected golden task set with explicit expected baselines
- `RuntimeReplayCaseService.list_all()` / `get()` — load stored replay cases with `goal_input`
- `compare_result()` — deterministic pass / fail / regression detection with structured deltas
- `run_regression_eval()` — combined golden + stored replay report with failure list

**Tests:**

```
python -m unittest tests.test_runtime_replay_harness tests.test_runtime_learning_harness tests.test_runtime_outcome_harness tests.test_runtime_skill_candidate_service tests.test_runtime_experience_harness
```

**Result:** 46 tests, OK (run 2026-06-08)

**Date:** 2026-06-08

---

## Completed Checkpoints

| Checkpoint | Commit / Evidence | Notes |
|------------|-------------------|-------|
| Phases 01–05 | Foundation modules + boundary tests | Runtime, tools, artifacts, verification |
| Phase 06–08 | `63e778d` | Memory, recall, memory influence |
| Phase 09 | `518698a` | Authoritative `run_goal_outcome` |
| Phase 10 | `aedf566` | CLI run-goal + inspect-run |
| Phase 11 | `8dbc3a5` | Learning loop: lessons, replay, corrections |
| Phase 12 | `3891c5f` | Skill candidate procedural memory |
| Phase 13 | Uncommitted 2026-06-08 | Replay harness + regression evals |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

**Uncommitted (Phase 13, 2026-06-08):**

| Path | Change |
|------|--------|
| `core/services/runtime_replay_harness.py` | **New** — replay + regression harness |
| `core/services/runtime_golden_tasks.py` | **New** — protected golden task set |
| `core/services/runtime_replay_case_service.py` | `list_all`, `get`, `goal_input` on cases |
| `tests/test_runtime_replay_harness.py` | **New** — Phase 13 focused tests |
| `PROJECT_STATUS.md` | This update |

**Untracked (excluded):**

- `ARCHITECTURE_EXECUTION_ORDER.md`
- `IMPLEMENTATION_BLUEPRINT.md` (modified)
- `runtime_goal_artifact_harness.py` + test

---

## Repository Reality Summary

| Area | Status | Evidence |
|------|--------|----------|
| **Runtime lifecycle** | COMPLETE | Orchestrator + outcome harness |
| **Planning** | PARTIAL | Memory + correction + skill candidate influence |
| **Execution** | PARTIAL | Read-only blueprint path |
| **Verification** | COMPLETE | Verifier-owned completion |
| **Artifacts** | COMPLETE | Persisted with provenance |
| **Memory** | PARTIAL | Episodic + procedural skill candidates |
| **Retrieval** | COMPLETE | Provenance recall bundle |
| **Learning** | COMPLETE | Reflection, lessons, replay, corrections |
| **Skills** | COMPLETE | Candidate records; no auto-promotion |
| **Regression evals** | COMPLETE | Golden tasks + replay comparison |
| **Unified entry** | COMPLETE | `run_goal_outcome()` |
| **Interfaces** | COMPLETE | `runtime_cli` run-goal + inspect-run |

---

## Blockers

1. `main.py` still legacy (intentional; not current phase scope)
2. Phase 13 changes uncommitted
3. `ARCHITECTURE_EXECUTION_ORDER.md` untracked

---

## Required Next Checkpoint

**Checkpoint ID:** Phase 14 — Storage Upgrade Path

**Reason it is next:** Phase 13 COMPLETE. Move to durable PostgreSQL storage when runtime behavior is stable enough.

---

## Last Known Test State

```
python -m unittest tests.test_runtime_replay_harness tests.test_runtime_learning_harness tests.test_runtime_outcome_harness tests.test_runtime_skill_candidate_service tests.test_runtime_experience_harness
```

| Category | Count |
|----------|-------|
| **Pass** | 46 |
| **Fail** | 0 |
| **Unknown** | Full discover — not run (TEST BUDGET RULE) |

---

## Document Control

| File | Role |
|------|------|
| `PROJECT_STATUS.md` | Current repository reality (this file) |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Required build order |
