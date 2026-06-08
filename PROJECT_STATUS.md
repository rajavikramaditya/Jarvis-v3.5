# PROJECT_STATUS

Evidence-based repository audit. Last updated: 2026-06-08.

Sources: git history, committed files, test modules, service inspection. No assumptions beyond observable evidence.

---

## Current Checkpoint

**Checkpoint ID:** Phase 17 — Controlled Autonomy

**Checkpoint Name:** Controlled Autonomy (ARCHITECTURE_EXECUTION_ORDER.md §Phase 17)

**Status:** NOT_STARTED

**Reason:**

Phase 16 exit criteria verified (2026-06-08). Per sequential execution order, Phase 17 is next.

---

## Last Verified Checkpoint

**Checkpoint ID:** Phase 16 — Voice Runtime

**Verification Evidence:**

- `VoiceRuntimeService` — STT -> goal parse -> `run_goal_outcome()` -> TTS summary
- `FakeSpeechToTextAdapter` / `FakeTextToSpeechAdapter` — deterministic test adapters (no mic/cloud)
- `VoiceRuntimeBridge` — wired mode delegates to authoritative runtime; unwired remains fail-closed
- `VoiceSessionService` — session/turn state tracked through voice processing
- Approval visibility exposed in voice runtime responses (`approvals.visible`)

**Tests:**

```
python -m unittest tests.test_voice_runtime_service tests.test_voice_runtime_bridge tests.test_voice_adapters tests.test_runtime_outcome_harness tests.test_runtime_cli
```

**Result:** 79 tests, OK (run 2026-06-08)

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
| Phase 15 | `f826b02` | Local embedding adapters + model routing |
| Phase 16 | Uncommitted 2026-06-08 | Voice runtime bridge to authoritative path |
| Execution order doc | `a58eda4` | ARCHITECTURE_EXECUTION_ORDER.md |
| CP157–181 | Prior commits | Delivery batches |

---

## Current Active Work

None — Phase 16 ready to commit (2026-06-08).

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
| **Voice** | COMPLETE | STT/TTS adapters + session + runtime bridge |
| **Unified entry** | COMPLETE | `run_goal_outcome()` |
| **Interfaces** | COMPLETE | `runtime_cli` + optional `voice_cli` |

---

## Blockers

1. `main.py` still legacy (intentional; not current phase scope)

---

## Required Next Checkpoint

**Checkpoint ID:** Phase 17 — Controlled Autonomy

**Reason it is next:** Phase 16 COMPLETE. Add approval-first proactive suggestions when ready.

---

## Last Known Test State

```
python -m unittest tests.test_voice_runtime_service tests.test_voice_runtime_bridge tests.test_voice_adapters tests.test_runtime_outcome_harness tests.test_runtime_cli
```

| Category | Count |
|----------|-------|
| **Pass** | 79 |
| **Fail** | 0 |
| **Unknown** | Full discover — not run (TEST BUDGET RULE) |

---

## Document Control

| File | Role |
|------|------|
| `PROJECT_STATUS.md` | Current repository reality (this file) |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Required build order |
