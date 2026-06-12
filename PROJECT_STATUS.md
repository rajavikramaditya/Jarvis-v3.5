# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (A2 — runtime reference realignment + early anti-hardcode baseline).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS (one project; v3.5 / v4 / v5 are internal layer names) |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | *(pending A2 commit)* |
| **Working tree** | Dirty during A2 edit; clean after commit |
| **Latest verified checkpoint** | A2 complete (this commit) |
| **Next allowed checkpoint** | L5 — Semantic Lesson Store |
| **Owner acceptance** | **Not accepted** — manual acceptance pending |
| **v5.0.0 tag** | **Blocked** — not created, not pushed |

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED** — not created, not pushed.

**Owner manual acceptance:** **Pending** — see `docs/v5/certification/V5_OWNER_EXPERIENCE_GAP_AUDIT.md`

---

## 2. Active Authority

| File | Role |
|------|------|
| `AGENTS.md` | Agent execution rules |
| `PROJECT_STATUS.md` | Current checkpoint, blockers, last verified state |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term north-star architecture |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Dependency-aware checkpoint order |

Routine coding agents prefer `PROJECT_STATUS.md`, `AGENTS.md`, and master roadmap. Blueprint is architecture reference only. `docs/v4/PROVIDER_SETUP.md` remains optional technical setup reference when configuring provider env vars — not active roadmap authority.

---

## 3. Current Checkpoint State

| Checkpoint | Commit | Status |
|------------|--------|--------|
| **A0** | `9df32f1` | Complete |
| **A1** | `a48dfef` | Complete |
| **A1-C** | `9c7d7c0` / snapshot `6150e61` | Complete |
| **A2** | *(this commit)* | **Complete** |
| **L5** | — | **Next** — Semantic Lesson Store |

**A2 scope:** Realign runtime/coding workflow doc references from historical `docs/v4/V4_EXECUTION_ORDER.md` to active master authority docs. First early anti-hardcode baseline review. No new files. No L5 work.

### Runtime parser fields (status aggregator)

## Current Checkpoint

**Checkpoint ID:** A2 — Runtime Reference Realignment + Early Anti-Hardcode Baseline (Learning Brain pre-L5)

**Status:** **A2 COMPLETE — runtime authority references realigned; early anti-hardcode baseline recorded. Owner-ready intelligence blocked. Stage 3 not started. Do not start L5 until owner authorizes L5 checkpoint. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

## Last Verified Checkpoint

**Checkpoint ID:** A2 — Runtime Reference Realignment + Early Anti-Hardcode Baseline

**Result:** 2436 tests OK (1 skipped); replay gate 4/4 pass; v4 eval suite 47/47; v5 eval suite 29/29 — A2 run 2026-06-12

**Status:** **A2 COMPLETE — next allowed: L5 — Semantic Lesson Store**

**Focused tests:**

```bash
python -m unittest tests.test_v4_coding_workflow
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v5_chat_shell
```

**Global gates:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**A2 files changed (7 source/test + this file; 0 new files):**

- `core/services/v4/coding_repo_inspector.py`
- `core/services/v4/coding_workflow.py`
- `core/services/v4/planning_builder.py`
- `core/services/v4/response_composer.py`
- `core/services/v4/tool_metadata.py`
- `tests/test_v4_coding_workflow.py`
- `tests/test_v4_text_cli.py` (related doc-reference expectation)
- `tests/test_v5_chat_shell.py` (related doc-reference expectation)

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner-ready intelligence** | Blocked — deterministic fallback must not be certified as owner-ready |
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L5** | Next allowed checkpoint — not started until explicitly authorized |
| **A2 deferred** | `core/services/v4/learning_integration_service.py` still mentions "active execution order" in prompt text — outside A2 allowed edit set; fix deferred to L5 or later |

---

## 6. Current Active Work Path

```
L5 → L6 → L7 → L8 → L9 → L10 → L11 → L12 → L13 → L14 → L15 → O1
```

A2 complete. L5 is next.

---

## 7. Frozen / Historical Summary

| Layer | Status |
|-------|--------|
| **v3.5** | Certified, frozen |
| **v4.0** | Certified, historical (`docs/v4/V4_EXECUTION_ORDER.md` is historical, not active authority) |
| **v5.0** | Certified, owner acceptance blocked |

---

## 8. Owner-Visible Proof

### A2 — What changed

- Coding workflow, planning, tool metadata, and response composer now cite `PROJECT_STATUS.md`, `AGENTS.md`, and `docs/master/JARVIS_MASTER_ROADMAP.md` instead of `docs/v4/V4_EXECUTION_ORDER.md` as active authority
- Blueprint listed as long-term architecture reference only in coding workflow guidance
- Project planning verification line now shows `master roadmap` instead of `active execution order`

### How owner can verify

```bash
python main.py v4 "Jarvis, mere project ka next best step batao."
python main.py v4 "Code me issue dhundo aur fix proposal do."
python -m unittest tests.test_v4_coding_workflow
python -m unittest discover -s tests -p "test_*.py"
```

**Visible results:**

- Project planning output includes `Verification needed: PROJECT_STATUS.md + master roadmap + memory provenance`
- Coding workflow inspects `PROJECT_STATUS.md`, `AGENTS.md`, `docs/master/JARVIS_MASTER_ROADMAP.md`, `docs/master/JARVIS_MASTER_BLUEPRINT.md`
- Proposed change plan cites master roadmap, not v4 execution order

### Limitation remaining

- Owner manual acceptance pending; v5.0.0 tag blocked
- L5 not started
- `learning_integration_service.py` doc-reference deferral remains

### ANTI_HARDCODE_BASELINE

**Files reviewed:** `response_composer.py`, `semantic_intake.py`, `baseline_intent_resolver.py`, `capability_registry.py`, `status_aggregator.py`, `planning_builder.py`, `tool_selection_service.py`, `runtime_bridge.py`

**Issues fixed:** None required in allowed edit files — doc-reference realignment only in `planning_builder.py` and `response_composer.py`

**Issues deferred:** `learning_integration_service.py` prompt still references "active execution order" (not in A2 edit set). `baseline_intent_resolver.py` marker tables remain degraded routing heuristics only — acceptable per roadmap.

**Baseline resolver:** Confirmed degraded fallback routing only; not owner-ready intelligence

**Response composer:** Confirmed renderer-only — renders identity/status/capability from supplied bundles; degraded limitation paths when facts unavailable

---

## 9. Status File Rules

1. Stay concise (150–250 lines).
2. Replace sections per checkpoint; do not append long history.
3. Record tests, blockers, next checkpoint, and `OWNER_VISIBLE_PROOF` each checkpoint.
4. Never mark owner accepted, tagged, or L5 started without explicit authorization.
