# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** BASE SYSTEM AUDIT — Gap Closure (Working Memory Layer)

**Checkpoint Name:** Audit Gap Closure — Working Memory Layer

**Status:** VERIFIED

**Reason:**

`MemoryService` now supports bounded working memory (`save_working`, `update_working`, `recall_working`, `clear_working`, `expire_working`) with run/session scoping and provenance. `RecallPlanningContext` and `RuntimeOutcomeHarness` integrate working memory without merging into episodic storage. Full discover passes (2026-06-08).

---

## Last Verified Checkpoint

**Checkpoint ID:** Audit Gap Closure — Working Memory Layer

**Verification Evidence:**

- `core/services/memory.py` — working memory save/recall/clear/expire APIs
- `core/services/recall_planning_context.py` — bounded `working` recall bundle
- `core/services/runtime_outcome_harness.py` — session/run working lifecycle hooks
- `tests/test_working_memory.py` — focused working memory contract tests

**Tests:**

```
python -m unittest tests.test_memory_service tests.test_memory_query_service tests.test_recall_planning_loop tests.test_runtime_outcome_harness tests.test_working_memory
python -m unittest discover -s tests -p "test_*.py"
```

**Result:** 1824 tests, OK (1 skipped) — run 2026-06-08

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
| Audit gap closure (storage adapter) | `ebe0b81` | Default adapter + event log |
| Audit gap closure (CI replay gate) | `fdb53b7` | GitHub Actions + local script |
| Audit gap closure (controlled autonomy CLI) | `e192f8f` | `runtime_cli autonomy` subcommands |
| Audit gap closure (legacy runtime retirement) | `d66d90f` | Block obsolete operator/runtime entrypoints |
| Audit gap closure (metrics/traces) | `2fd5d42` | Local observability on authoritative path |
| Audit gap closure (working memory) | pending commit | Bounded working memory in MemoryService |
| Execution order doc | `a58eda4` | ARCHITECTURE_EXECUTION_ORDER.md |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

None — working memory layer verified pending commit.

---

## Repository Reality Summary

| Area | Status | Evidence |
|------|--------|----------|
| **Runtime lifecycle** | COMPLETE | Orchestrator + outcome harness |
| **Planning** | PARTIAL | Auto recall context on default path; read-only deterministic planner |
| **Execution** | PARTIAL | Read-only blueprint path |
| **Verification** | COMPLETE | Verifier-owned completion |
| **Artifacts** | COMPLETE | Persisted with provenance |
| **Memory** | COMPLETE | Episodic + procedural + bounded working memory (run/session scoped) |
| **Retrieval** | COMPLETE | Provenance recall bundle + optional embedding rerank |
| **Embeddings** | COMPLETE | Deterministic fallback + provider seam + router |
| **Learning** | COMPLETE | Reflection, lessons, replay, corrections |
| **Skills** | COMPLETE | Candidate records; no auto-promotion |
| **Regression evals** | COMPLETE | CLI `replay-eval` + CI gate via `scripts/ci_replay_gate.py` |
| **Storage upgrade** | PARTIAL | JSON adapter + event log on default path; no PostgreSQL |
| **Voice** | PARTIAL | Authoritative bridge; wake/VAD not in runtime path |
| **Autonomy** | COMPLETE | Approval-first service + `runtime_cli autonomy`; read risk only; explicit execute |
| **Production hardening** | COMPLETE | Health/backup/diagnostics + local traces/metrics on authoritative path |
| **Unified entry** | COMPLETE | `run_goal_outcome()` |
| **Interfaces** | COMPLETE | `runtime_cli` default via `main.py`; `--legacy` retired (exit 1) |
| **Default app path** | COMPLETE | `main.py` → `runtime_cli` → `run_goal_outcome()` |

---

## Blockers

None for working memory layer checkpoint.

---

## Remaining Audit Gaps (Post Gap-Closure)

1. PostgreSQL / pgvector storage seam not implemented
2. Legacy chatbot module tree still present in repository (operator entry retired; code not deleted — required for boundary tests and incremental removal)

**Retired (no longer audit gaps):**

- `main.py --legacy` operator entry — blocked with clear message
- `run_goal_to_artifact()` / goal artifact harness paths — blocked unless `JARVIS_ALLOW_DEPRECATED_RUNTIME=1` or `allow_deprecated=True` (historical tests only)

---

## Required Next Checkpoint

**Checkpoint ID:** TBD — user-directed evolution or next audit follow-up

**Reason it is next:** Base system is MOSTLY COMPLETE; remaining gaps are documented above.

---

## Last Known Test State

```
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

| Category | Count |
|----------|-------|
| **Pass** | 1824 |
| **Fail** | 0 |
| **Skipped** | 1 |

---

## Document Control

| File | Role |
|------|------|
| `PROJECT_STATUS.md` | Current repository reality (this file) |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Required build order |
