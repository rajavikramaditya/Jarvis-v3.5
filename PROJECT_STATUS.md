# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** BASE SYSTEM AUDIT — Gap Closure (Default Storage Adapter + Event Log)

**Checkpoint Name:** Audit Gap Closure — Default Storage Adapter and Event Log

**Status:** VERIFIED

**Reason:**

Authoritative runtime path now uses `RuntimeStorageAdapter` + append-only `RuntimeEventLog` by default via `open_authoritative_runtime_store()` (2026-06-08). Full discover passes.

---

## Last Verified Checkpoint

**Checkpoint ID:** Audit Gap Closure — Default Storage Adapter + Event Log

**Verification Evidence:**

- `open_authoritative_runtime_store()` in `runtime_storage_adapter.py` — adapter + `ensure_migrated()` + event log
- `run_goal_outcome()` — uses adapter factory (not bare `RuntimeStore`)
- `runtime_cli` inspect/replay paths — use same factory for store access
- Event log default: `{store_path}.events.jsonl` (append-only)

**Tests:**

```
python -m unittest tests.test_runtime_storage_upgrade tests.test_runtime_outcome_harness tests.test_production_hardening tests.test_runtime_replay_harness tests.test_runtime_cli
python -m unittest discover -s tests -p "test_*.py"
```

**Result:** 1793 tests, OK (1 skipped) — run 2026-06-08

**Date:** 2026-06-08

---

## Base System Execution Order

**Status:** MOSTLY COMPLETE (Phases 01–18 implemented; audit gaps partially closed 2026-06-08)

Phases 01–18 modules exist with focused test evidence. Full base-system completion criteria not fully met (see Remaining Audit Gaps).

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
| Phase 15 | `f826b02` | Local embedding adapters + model routing |
| Phase 16 | `ada7052` | Voice runtime bridge to authoritative path |
| Phase 17 | `142c406` | Controlled autonomy proposals + execute harness |
| Phase 18 | `03774c6` | Health, backup/restore, diagnostics, recovery |
| Audit gap closure (legacy path) | `cb93265` | Legacy default retired; recall auto-wire |
| Audit gap closure (replay CLI) | `4f3ae6e` | `replay-eval` CLI gate exposed |
| Audit gap closure (storage adapter) | pending commit | Default adapter + event log on authoritative path |
| Execution order doc | `a58eda4` | ARCHITECTURE_EXECUTION_ORDER.md |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

None — storage adapter gap closure verified pending commit.

---

## Repository Reality Summary

| Area | Status | Evidence |
|------|--------|----------|
| **Runtime lifecycle** | COMPLETE | Orchestrator + outcome harness |
| **Planning** | PARTIAL | Auto recall context on default path; read-only deterministic planner |
| **Execution** | PARTIAL | Read-only blueprint path |
| **Verification** | COMPLETE | Verifier-owned completion |
| **Artifacts** | COMPLETE | Persisted with provenance |
| **Memory** | PARTIAL | Episodic + procedural skill candidates; working layer missing |
| **Retrieval** | COMPLETE | Provenance recall bundle + optional embedding rerank |
| **Embeddings** | COMPLETE | Deterministic fallback + provider seam + router |
| **Learning** | COMPLETE | Reflection, lessons, replay, corrections |
| **Skills** | COMPLETE | Candidate records; no auto-promotion |
| **Regression evals** | PARTIAL | CLI `replay-eval` exposed; CI wiring not in repo |
| **Storage upgrade** | PARTIAL | JSON adapter + event log on default path; no PostgreSQL |
| **Voice** | PARTIAL | Authoritative bridge; wake/VAD not in runtime path |
| **Autonomy** | PARTIAL | Service exists; not wired to CLI |
| **Production hardening** | PARTIAL | Health/backup/diagnostics; metrics/traces absent |
| **Unified entry** | COMPLETE | `run_goal_outcome()` |
| **Interfaces** | COMPLETE | `runtime_cli` default via `main.py`; legacy `--legacy` only |
| **Default app path** | COMPLETE | `main.py` → `runtime_cli` (not legacy orchestrator) |

---

## Blockers

None for storage adapter gap-closure checkpoint.

---

## Remaining Audit Gaps (Post Gap-Closure)

1. Working memory layer not implemented in `MemoryService`
2. PostgreSQL / pgvector storage seam not implemented
3. CI pipeline does not invoke `replay-eval` gate (operator CLI only)
4. Controlled autonomy not wired to CLI
5. Metrics/traces not integrated in production hardening path
6. Legacy chatbot stack remains quarantined behind `--legacy` (not removed)
7. Deprecated `run_goal_to_artifact()` still callable (non-authoritative)

---

## Required Next Checkpoint

**Checkpoint ID:** TBD — user-directed evolution or next audit follow-up

**Reason it is next:** Base system is MOSTLY COMPLETE; remaining gaps are documented above.

---

## Last Known Test State

```
python -m unittest discover -s tests -p "test_*.py"
```

| Category | Count |
|----------|-------|
| **Pass** | 1793 |
| **Fail** | 0 |
| **Skipped** | 1 |

Focused batch (storage adapter gap closure):

```
python -m unittest tests.test_runtime_storage_upgrade tests.test_runtime_outcome_harness tests.test_production_hardening tests.test_runtime_replay_harness tests.test_runtime_cli
```

---

## Document Control

| File | Role |
|------|------|
| `PROJECT_STATUS.md` | Current repository reality (this file) |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Required build order |
