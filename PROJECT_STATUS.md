# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L12-HV — Feedback Learner Owner-Visible Policy Repair).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `927fee4` — `feat: add feedback learner` |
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

**Checkpoint ID:** L12 — Feedback Learner (Learning Brain L12) + L12-HV owner-visible repair

**Status:** **L12 COMPLETE (L12-HV repair applied). Owner-ready intelligence blocked. Stage 3 not started. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

**Checkpoint ID:** L12-HV — Feedback Learner Owner-Visible Policy Repair

**Result:** 2564 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L12-HV run 2026-06-12

**Status:** **L12 COMPLETE — next allowed: L13 — Training Dataset and Fine-Tuning Prep**

**L12-HV fixes:** Removed stale `"feedback learner"` unimplemented policy marker; routed feedback/status/evidence-priority queries locally; composer builds feedback explanation from PROJECT_STATUS when debug payload absent; priority/disagreement footer no longer contradicts evidence answer body.

**L12-HV files changed (0 new):** intelligence_policy.py, semantic_intake.py, response_composer.py, text_interface.py, status_aggregator.py, feedback_learner.py, test_v4_intelligence_policy.py, test_v4_text_cli.py, test_v4_feedback_learner.py, PROJECT_STATUS.md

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

**Carry-forward WEAK smoke:** Fixed at runtime — priority/disagreement query routes as evidence/status answer with aligned footer; also captured as feedback/regression candidate in L12 backend.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L13** | Next allowed — not started |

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

### L12-HV — What changed

- Stale L11 `"feedback learner"` unimplemented marker removed; L13 export/local model/UI/O1 remain blocked
- Feedback learner questions answer locally from PROJECT_STATUS + feedback explanation payload (no debug required)
- Priority/disagreement query body and footer aligned (no contradictory intent_unclear block)

### Owner smoke results (after L12-HV)

| Query | Result |
|-------|--------|
| Galat answer + correction | PASS — status + Feedback learner block; learning pending_approval (v3.5 gate) |
| Wrong intent → lesson/regression | PASS — status + feedback/regression/training candidate explanation |
| Auto code/test file? | PASS — denies auto mutation; auto_test_file_created=no |
| Weak result → feedback candidate? | PASS — status + feedback learner block |
| Next checkpoint after feedback learner | PASS — status answer with Why next; no policy_blocked |
| PROJECT_STATUS vs purana doc priority | PASS — evidence priority rule; no intent_unclear footer |

### How owner can verify

```bash
python -m unittest tests.test_v4_intelligence_policy tests.test_v4_feedback_learner tests.test_v4_text_cli
python main.py v4 "Next checkpoint kya hai aur feedback learner ke baad kyun?"
python main.py v4 "Agar PROJECT_STATUS aur purana doc disagree kare to kisko priority milegi?"
python main.py v4 "Kya feedback automatic code change ya test file bana dega?"
```

### Visible result

- Feedback learner block in status answers with pending/accepted status, regression/training candidates, L13 export not started
- Priority/disagreement answers cite PROJECT_STATUS evidence priority rule without blocked footer
- No provider required for feedback/status answers

### Limitation remaining

- L13 dataset export not implemented; training candidates remain in-memory/optional JSONL only
- Owner manual acceptance pending; v5.0.0 tag blocked

### ANTI_HARDCODE_REVIEW

Files reviewed: intelligence_policy, semantic_intake, response_composer, text_interface, status_aggregator, feedback_learner. No hardcoded checkpoint/feedback answers; values from PROJECT_STATUS/status metadata; composer renderer-only. PASS.

### SOURCE_OF_TRUTH_REVIEW

Owner-confirmed feedback can influence lessons; unconfirmed feedback pending only; PROJECT_STATUS/repo evidence remain current truth; L11 policy remains decision gate; feedback learner is learning input processor not fact source. PASS.

### SCHEMA_PROVENANCE_CHECK

All durable feedback/regression/training records include schema_version and provenance. JSONL persistence preserves both when path injected. PASS.

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L13 started without authorization.
