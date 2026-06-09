# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** BASE SYSTEM AUDIT — Repository Organization Cleanup

**Checkpoint Name:** Repository Organization Before v3.5 Freeze

**Status:** VERIFIED

**Reason:**

Organized repository layout per freeze prep: root limited to operator/dev essentials; historical docs moved under `docs/architecture/`, `docs/certification/`, and `docs/audits/`; `jarvis_context_watcher.py` archived under `scripts/archive/`. Full discover and replay gate pass after reorganization (2026-06-08).

---

## Last Verified Checkpoint

**Checkpoint ID:** Repository Organization Before v3.5 Freeze

**Verification Evidence:**

- Moved architecture blueprints → `docs/architecture/`
- Moved audit/readiness reports → `docs/audits/`
- Moved UAT plan and fix report → `docs/certification/` (with existing UAT Round 1 report)
- Archived `scripts/jarvis_context_watcher.py` → `scripts/archive/` (dev-only; not operator/CI path)
- Updated `README.md`, `AGENTS.md`, `ARCHITECTURE_EXECUTION_ORDER.md` paths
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

Phases 01–18 modules exist with focused test evidence. Repository organization cleanup verified; v3.5 freeze candidate.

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
| Pre-freeze hygiene cleanup | `05731e7` | Dead files removed; docs synced; tests pass |
| Repository organization cleanup | (this commit) | Docs under `docs/`; watcher archived |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

None — repository organization cleanup verified.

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
| **Repository hygiene** | VERIFIED | Pre-freeze cleanup complete |
| **Repository organization** | VERIFIED | Root focused; docs under `docs/` |

---

## Blockers

None for repository organization checkpoint.

---

## Remaining Audit Gaps (Post Gap-Closure)

1. PostgreSQL / pgvector storage seam not implemented (optional future Phase 14)

**Retired (no longer audit gaps):**

- User onboarding — README + requirements split + help forwarding
- Legacy chatbot module tree — removed after scan
- `main.py --legacy` operator entry — blocked with clear message
- Dead tracked legacy files — removed in hygiene cleanup
- Stale local artifacts — removed in hygiene cleanup
- Root documentation clutter — organized under `docs/`

---

## Required Next Checkpoint

**Checkpoint ID:** TBD — user-directed v3.5 tag/freeze or evolution work

**Reason it is next:** Base system MOSTLY COMPLETE; organization cleanup verified; PostgreSQL remains optional future work.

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
| `ARCHITECTURE_EXECUTION_ORDER.md` | Required build order (root) |
| `docs/architecture/` | Architecture and implementation blueprints |
| `docs/certification/` | UAT plan and execution records |
| `docs/audits/` | Hygiene, readiness, and audit reports |
