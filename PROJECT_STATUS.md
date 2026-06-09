# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** BASE SYSTEM AUDIT — Pre-Freeze Hygiene Cleanup

**Checkpoint Name:** Repository Hygiene Cleanup Before v3.5 Freeze

**Status:** VERIFIED

**Reason:**

Executed cleanup per `REPOSITORY_HYGIENE_AUDIT.md`: removed dead tracked files and stale local artifacts; synced documentation; tracked certification/agent docs; added `uat_round1/` to `.gitignore`. Full discover and replay gate pass after cleanup (2026-06-08).

---

## Last Verified Checkpoint

**Checkpoint ID:** Repository Hygiene Cleanup Before v3.5 Freeze

**Verification Evidence:**

- Removed: `service/`, root `config.py`, `modelfile`, `projects/system_test_*`, `tools/*`, `data/semantic_tests.json`
- Removed stale local artifacts: legacy dir bytecode (`ai/`, `modules/`, `plugins/`, `agents/`), `__pycache__`, `desktop.ini`, orphaned `.env`
- Tracked: `AGENTS.md`, `USER_ACCEPTANCE_TEST_PLAN.md`, `REPOSITORY_HYGIENE_AUDIT.md`
- Moved: `UAT_ROUND1_REPORT.md` → `docs/certification/UAT_ROUND1_REPORT.md`
- Retained: `core/adapters/legacy.py`, `legacy_runtime_retirement.py`
- `python -m unittest discover -s tests -p "test_*.py"` → 1822 OK (1 skipped)
- `python scripts/ci_replay_gate.py` → pass

**Tests:**

```
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

**Result:** 1822 tests OK (1 skipped); replay gate pass — run 2026-06-08

**Date:** 2026-06-08

---

## Base System Execution Order

**Status:** MOSTLY COMPLETE (Phases 01–18 implemented; PostgreSQL seam optional/future)

Phases 01–18 modules exist with focused test evidence. Repository hygiene cleanup verified; v3.5 freeze candidate pending user tag decision.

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
| Pre-freeze hygiene cleanup | (this commit) | Dead files removed; docs synced; tests pass |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

None — hygiene cleanup verified.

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
| **Repository hygiene** | VERIFIED | Pre-freeze cleanup complete; see `REPOSITORY_HYGIENE_AUDIT.md` |

---

## Blockers

None for hygiene cleanup checkpoint.

---

## Remaining Audit Gaps (Post Gap-Closure)

1. PostgreSQL / pgvector storage seam not implemented (optional future Phase 14)

**Retired (no longer audit gaps):**

- User onboarding — README + requirements split + help forwarding
- Legacy chatbot module tree — removed after scan
- `main.py --legacy` operator entry — blocked with clear message
- Dead tracked legacy files — removed in hygiene cleanup (`service/`, root `config.py`, etc.)
- Stale local artifacts — removed in hygiene cleanup

---

## Required Next Checkpoint

**Checkpoint ID:** TBD — user-directed v3.5 tag/freeze or evolution work

**Reason it is next:** Base system MOSTLY COMPLETE; hygiene cleanup verified; PostgreSQL remains optional future work.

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
| `REPOSITORY_HYGIENE_AUDIT.md` | Pre-freeze hygiene audit record |
| `docs/certification/UAT_ROUND1_REPORT.md` | UAT Round 1 execution record |
