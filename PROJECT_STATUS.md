# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** BASE SYSTEM AUDIT — Gap Closure (Legacy Module Tree Removal)

**Checkpoint Name:** Audit Gap Closure — Legacy Module Tree Removal

**Status:** VERIFIED

**Reason:**

Import/reference scan showed legacy chatbot modules had zero production callers after operator retirement. Removed 40+ legacy chatbot files; retained foundation `core/adapters/legacy.py` (tool adapter boundary, not chatbot runtime). Full discover passes (2026-06-08).

---

## Last Verified Checkpoint

**Checkpoint ID:** Audit Gap Closure — Legacy Module Tree Removal

**Verification Evidence:**

- Import scan: no production imports of `core.orchestrator`, `ai.reasoning_engine`, `modules.memory_system`, etc.
- `main.py` slim launcher only (dead `_build_legacy_system` removed)
- `tests/support/read_only_file_tool.py` replaces deleted `plugins/file_plugin` for adapter tests
- `python -m unittest discover -s tests -p "test_*.py"` → 1818 OK

**Tests:**

```
python -m unittest discover -s tests -p "test_*.py"
```

**Result:** 1818 tests, OK (1 skipped) — run 2026-06-08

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
| Audit gap closure (working memory) | `5b10871` | Bounded working memory in MemoryService |
| Audit gap closure (legacy module tree) | `c5fa98b` | Removed legacy chatbot modules after import scan |
| Execution order doc | `a58eda4` | ARCHITECTURE_EXECUTION_ORDER.md |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

None — legacy module tree removal verified (`c5fa98b`).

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
| **Interfaces** | COMPLETE | `runtime_cli` via `main.py`; README quick start |
| **Default app path** | COMPLETE | `main.py` → `runtime_cli` → `run_goal_outcome()` |
| **User run readiness** | OPERATOR READY (documented) | README, help forwarding, requirements split; no LLM chat |

---

## Blockers

None for legacy module tree removal checkpoint.

---

## Remaining Audit Gaps (Post Gap-Closure)

1. PostgreSQL / pgvector storage seam not implemented

**Retired (no longer audit gaps):**

- User onboarding — README + requirements split + help forwarding (`user-readiness` fix bundle)

- Legacy chatbot module tree — removed after scan (`core/orchestrator`, `ai/*`, `modules/*`, `plugins/*`, legacy `core/*` helpers)
- `main.py --legacy` operator entry — blocked with clear message
- `run_goal_to_artifact()` / goal artifact harness paths — blocked unless test override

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
| **Pass** | 1822 |
| **Fail** | 0 |
| **Skipped** | 1 |

---

## Document Control

| File | Role |
|------|------|
| `PROJECT_STATUS.md` | Current repository reality (this file) |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Required build order |
