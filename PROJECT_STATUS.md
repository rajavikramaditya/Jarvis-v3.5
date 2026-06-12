# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L12 — Feedback Learner).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `3c67baf` — `feat: add intelligence policy gate` |
| **Final HEAD** | verify: `git log -1 --oneline` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L12 — Feedback Learner |
| **Next allowed checkpoint** | L13 — Training Dataset and Fine-Tuning Prep |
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
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order |

---

## 3. Current Checkpoint State

| Checkpoint | Commit | Status |
|------------|--------|--------|
| **L8** | historical | Complete — prior Learning Brain stage |
| **L9** | `9228074` | Complete — Graph Memory |
| **L9-HV** | `ac9734f` | Complete — graph dependency answers |
| **L10** | `57ad7c0` | Complete — Evidence Reranking |
| **L11** | `3c67baf` | Complete — Policy Engine Integration |
| **L12** | see `git log -1` | **Complete** — Feedback Learner |

**L12 scope:** Convert owner corrections, verified failures, weak smoke results, and rejected outputs into structured feedback records, semantic lesson updates (owner-confirmed), supersession links, regression candidates, and training dataset candidates. No automatic code/test file creation; no L13 export; no provider authority.

## Current Checkpoint

**Checkpoint ID:** L12 — Feedback Learner (Learning Brain L12)

**Status:** **L12 COMPLETE. Owner-ready intelligence blocked. Stage 3 not started. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

**Checkpoint ID:** L12 — Feedback Learner (Learning Brain L12)

**Result:** 2555 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L12 run 2026-06-12

**Status:** **L12 COMPLETE — next allowed: L13 — Training Dataset and Fine-Tuning Prep**

**Focused:**

```bash
python -m unittest tests.test_v4_feedback_learner
python -m unittest tests.test_v4_semantic_lesson_store
python -m unittest tests.test_v4_learning_integration
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_intelligence_policy
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L12 files changed:**

- `core/services/v4/feedback_learner.py` (new)
- `tests/test_v4_feedback_learner.py` (new)
- `core/contracts/v4/learning.py`
- `core/services/v4/learning_integration_service.py`
- `core/services/v4/semantic_lesson_store.py`
- `core/services/v4/response_composer.py`
- `PROJECT_STATUS.md`

**New files:** 2

**Feedback learner summary:** `FeedbackLearner` ingests owner corrections and verified failures; creates `FeedbackRecord`, optional semantic lesson (owner-confirmed), regression candidate, and training candidate. In-memory by default; optional JSONL when path injected. Does not call provider/network; does not auto-create tests or source changes.

**Feedback types supported:** owner_correction, wrong_intent, wrong_status_claim, wrong_capability_claim, bad_plan, unsafe_tool_suggestion, missing_clarification, unsupported_factual_answer, provider_output_rejected, memory_conflict

**Lesson/supersession:** Owner-confirmed accepted feedback can create semantic lesson via `create_from_feedback_record()`; linked wrong lessons superseded; rejected/superseded lessons excluded from retrieval.

**Regression/training candidates:** Created for each feedback ingest; `should_become_test` flag only — no real test file written. Training candidates hold target interpretation/policy for future L13 export only.

**Carry-forward WEAK smoke:** Audit item (`PROJECT_STATUS vs purana doc priority` footer mismatch) captured as `missing_clarification` feedback/regression candidate via `carry_forward_priority_footer_weak_smoke()`. Runtime footer fix deferred — requires `semantic_intake.py` / `text_interface.py` (not in L12 allowed files).

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L13** | Next allowed — not started |
| **CLI smoke: feedback learner query** | L11 policy `UNIMPLEMENTED_MARKERS` still lists `"feedback learner"` — queries containing that phrase may policy-block until a future checkpoint updates policy markers |
| **WEAK footer mismatch** | Deferred — captured as regression candidate; fix needs semantic_intake/text_interface |

---

## 6. Current Active Work Path

```
L13 → L14 → L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L12 — What changed

- Feedback learner service converts corrections/failures into structured feedback records with schema_version and provenance
- Owner-confirmed corrections can create/supersede semantic lessons; unconfirmed feedback stays pending
- Regression and training candidates prepared for review; no automatic code or test file creation
- Response composer renders feedback accepted/pending status only from supplied `feedback_result` payload
- Carry-forward audit WEAK item represented as feedback/regression candidate

### Owner smoke results

| Query | Result |
|-------|--------|
| Galat answer + correction | WEAK — clarification path; learning pending_approval triggered (v3.5 gate) |
| Wrong intent → lesson/regression | WEAK — clarification + learning pending; unit tests prove full path |
| Auto code/test file? | WEAK — clarification only; status/evidence answers via PROJECT_STATUS after update |
| Weak result → feedback candidate? | PARTIAL — status body from PROJECT_STATUS; footer still intent_unclear (known deferred issue) |
| Next checkpoint after feedback learner | BLOCKED — L11 policy marker `"feedback learner"` triggers policy_blocked; L13 is next per PROJECT_STATUS |

### How owner can verify

```bash
python -m unittest tests.test_v4_feedback_learner
python main.py v4 "Agar JARVIS galat answer de aur main correction du to kya seekhega?"
python main.py v4 "Kya feedback automatic code change ya test file bana dega?"
```

### Visible result

- Unit tests prove feedback record, lesson supersession, regression/training candidates, schema/provenance, no auto test files
- CLI correction queries surface learning pending_approval when `--learn` path triggers
- Status queries cite PROJECT_STATUS for L12 complete and L13 next

### Limitation remaining

- Feedback learner not wired to all CLI answer paths; composer feedback block needs supplied `feedback_result` in debug payload
- L11 policy blocks queries containing `"feedback learner"` until policy markers updated (outside L12 file list)
- WEAK footer mismatch fix deferred to future checkpoint
- L13 dataset export not implemented; candidates are in-memory/optional JSONL only

### ANTI_HARDCODE_REVIEW

Files reviewed: feedback_learner, learning contracts, learning_integration_service, semantic_lesson_store, response_composer, intelligence_policy, evidence_reranker, evidence_index, knowledge_graph, provider_teacher. No fixed owner-facing knowledge added; composer renderer-only; feedback not truth without owner confirmation; no auto source/test modification. PASS.

### SOURCE_OF_TRUTH_REVIEW

Owner-confirmed feedback can influence lessons; unconfirmed feedback pending only; PROJECT_STATUS/repo evidence remain current truth; L11 policy remains decision gate; feedback learner is learning input processor not fact source. PASS.

### SCHEMA_PROVENANCE_CHECK

All durable feedback/regression/training records include schema_version and provenance. JSONL persistence preserves both when path injected. PASS.

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L13 started without authorization.
