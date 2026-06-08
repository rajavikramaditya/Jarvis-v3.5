# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** Phase 16 — Voice Runtime

**Checkpoint Name:** Voice Runtime (ARCHITECTURE_EXECUTION_ORDER.md §Phase 16)

**Status:** NOT_STARTED

**Reason:**

Phase 15 exit criteria verified (2026-06-08). Per sequential execution order, Phase 16 is next.

---

## Last Verified Checkpoint

**Checkpoint ID:** Phase 15 — Local Model and Embedding Stack

**Verification Evidence:**

- `DeterministicFallbackEmbeddingAdapter` — hash-based local embeddings (no external binaries)
- `LocalEmbeddingAdapter` — provider seam with automatic fallback
- `ModelRouter` — lexical / embedding / fallback route selection
- `EmbeddingRecallService` — optional embedding rerank over lexical recall
- `RecallPlanningContext.build(..., embedding_enabled=True)` — embedding route without breaking default lexical path

**Tests:**

```
python -m unittest tests.test_local_embedding_stack tests.test_artifact_recall_service tests.test_recall_planning_loop tests.test_runtime_outcome_harness
```

**Result:** 28 tests, OK (run 2026-06-08)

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
| Phase 13 | `0bf4514` | Replay harness + regression evals |
| Phase 14 | `9128afc` | Storage upgrade path + event log seam |
| Phase 15 | Uncommitted 2026-06-08 | Local embedding adapters + model routing |
| Execution order doc | `a58eda4` | ARCHITECTURE_EXECUTION_ORDER.md |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

None — Phase 15 ready to commit (2026-06-08).

**Untracked (excluded):**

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
| **Retrieval** | COMPLETE | Provenance recall bundle + optional embedding rerank |
| **Embeddings** | COMPLETE | Deterministic fallback + provider seam + router |
| **Learning** | COMPLETE | Reflection, lessons, replay, corrections |
| **Skills** | COMPLETE | Candidate records; no auto-promotion |
| **Regression evals** | COMPLETE | Golden tasks + replay comparison |
| **Storage upgrade** | COMPLETE | Schema migration + append-only event log |
| **Unified entry** | COMPLETE | `run_goal_outcome()` |
| **Interfaces** | COMPLETE | `runtime_cli` run-goal + inspect-run |

---

## Blockers

1. `main.py` still legacy (intentional; not current phase scope)

---

## Required Next Checkpoint

**Checkpoint ID:** Phase 16 — Voice Runtime

**Reason it is next:** Phase 15 COMPLETE. Voice must submit goals into the same runtime lifecycle.

---

## Last Known Test State

```
python -m unittest tests.test_local_embedding_stack tests.test_artifact_recall_service tests.test_recall_planning_loop tests.test_runtime_outcome_harness
```

| Category | Count |
|----------|-------|
| **Pass** | 28 |
| **Fail** | 0 |
| **Unknown** | Full discover — not run (TEST BUDGET RULE) |

---

## Document Control

| File | Role |
|------|------|
| `PROJECT_STATUS.md` | Current repository reality (this file) |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Required build order |
