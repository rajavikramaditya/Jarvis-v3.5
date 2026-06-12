# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L5 — Semantic Lesson Store).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | *(pending L5 commit)* |
| **Working tree** | Dirty during L5 edit; clean after commit |
| **Latest verified checkpoint** | L5 complete (this commit) |
| **Next allowed checkpoint** | L6 — Provider as Teacher |
| **Owner acceptance** | **Not accepted** |
| **v5.0.0 tag** | **Blocked** |

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED** — not created, not pushed.

**Owner manual acceptance:** **Pending**

---

## 2. Active Authority

| File | Role |
|------|------|
| `AGENTS.md` | Agent execution rules |
| `PROJECT_STATUS.md` | Current checkpoint, blockers, last verified state |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture reference |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order |

---

## 3. Current Checkpoint State

| Checkpoint | Commit | Status |
|------------|--------|--------|
| **A0–A2** | `9df32f1` … `760852a` | Complete |
| **L5** | *(this commit)* | **Complete** |
| **L6** | — | **Next** — Provider as Teacher |

**L5 scope:** Semantic lesson store for owner corrections; optional lesson lookup in semantic intake; A2-deferred doc wording fixed in learning integration. No provider teacher, vector DB, RAG, graph, or local model.

### Runtime parser fields (status aggregator)

## Current Checkpoint

**Checkpoint ID:** L5 — Semantic Lesson Store (Learning Brain)

**Status:** **L5 COMPLETE — semantic lesson store and correction integration active. Owner-ready intelligence blocked. Stage 3 not started. Do not start L6 until owner authorizes. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

## Last Verified Checkpoint

**Checkpoint ID:** L5 — Semantic Lesson Store

**Result:** 2446 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L5 run 2026-06-12

**Status:** **L5 COMPLETE — next allowed: L6 — Provider as Teacher**

**Focused:**

```bash
python -m unittest tests.test_v4_semantic_lesson_store
python -m unittest tests.test_v4_learning_integration
python -m unittest tests.test_v4_semantic_intake
python -m unittest tests.test_v4_response_composer
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L5 files changed:**

- `core/contracts/v4/learning.py` (SemanticLesson, LessonMatch contracts)
- `core/services/v4/semantic_lesson_store.py` **(new)**
- `core/services/v4/semantic_intake.py` (optional lesson lookup hook)
- `core/services/v4/learning_integration_service.py` (correction → lesson store; A2 doc fix)
- `core/services/v4/v35_learning_adapter.py` (semantic lesson candidate builder)
- `tests/test_v4_semantic_lesson_store.py` **(new)**
- `PROJECT_STATUS.md`

**New files:** exactly 2. **embedding_adapter.py:** unchanged (existing deterministic seam sufficient).

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner-ready intelligence** | Blocked — lessons inform intake; do not certify as owner-ready |
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L6** | Next allowed — not started |
| **User-visible learning** | Lesson records exist behind pipeline; dramatic UX change deferred to L6–L15/O1 |

---

## 6. Current Active Work Path

```
L6 → L7 → L8 → L9 → L10 → L11 → L12 → L13 → L14 → L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L5 — What changed

- Semantic lessons store owner corrections with provenance and `schema_version`
- Similar-meaning retrieval (lexical + optional deterministic embedding); superseded/rejected excluded
- Approved corrections create both v3.5 procedural memory and semantic lesson records
- Semantic intake can apply strong owner-confirmed lesson influence; weak matches require verification
- A2-deferred `learning_integration_service` skill prompt now cites master authority docs

### How owner can verify

```bash
python -m unittest tests.test_v4_semantic_lesson_store
python -m unittest tests.test_v4_learning_integration
python -m unittest discover -s tests -p "test_*.py"
```

**Visible results:** 10 lesson-store tests pass; learning integration still stores corrections; full suite 2446 OK.

### Limitation remaining

- Owner-facing behavior may not look dramatically different until L6–L15/O1
- No provider teacher, vector DB, or RAG yet
- Owner acceptance and v5.0.0 tag still blocked

### SEMANTIC_LESSON_STORE summary

In-memory default; optional JSONL via injected path. Thresholds: strong ≥0.78, weak 0.55–0.78. Vector seam via optional `embedding_vector` and embedding adapter; `vector_match_used` always false in L5.

### OWNER_CORRECTION_INTEGRATION summary

`LearningIntegrationService._learn_correction` creates semantic lesson after v3.5 procedural store. Supersession when correction contradicts prior lesson. `semantic_lesson_id` on integration result.

### ANTI_HARDCODE_REVIEW

**Reviewed:** response_composer, semantic_intake, baseline_intent_resolver, capability_registry, status_aggregator, planning_builder, tool_selection_service, runtime_bridge, learning_integration_service, semantic_lesson_store

**Fixed:** A2-deferred active-doc wording in learning integration skill fixture

**No new hardcoded intelligence:** lesson influence uses stored meaning + evidence-check wording; weak matches force clarification; composer unchanged (renderer-only)

### SCHEMA_VERSION_CHECK

`SemanticLesson.schema_version` = `1.0`; `LessonMatch.schema_version` = `1.0`; JSONL records include `schema_version`; all lessons carry `provenance` dict.

---

## 9. Status File Rules

Stay concise; replace per checkpoint; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L6 started without authorization.
