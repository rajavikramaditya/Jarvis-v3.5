# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L13-HV — Training Dataset Owner-Visible Answer Repair).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `e651fd9` — `feat: add training dataset exporter` |
| **Final HEAD** | verify: `git log -1 --oneline` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L13 — Training Dataset and Fine-Tuning Prep |
| **Latest corrective patch** | L13-HV — Training Dataset Owner-Visible Answer Repair |
| **Next allowed checkpoint** | L14 — Local Model / Adapter Integration |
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
| **L8** | `ff8a763` | Complete — RAG Evidence System |
| **L9** | `9228074` | Complete — Graph Memory |
| **L10** | `57ad7c0` | Complete — Evidence Reranking |
| **L11** | `3c67baf` | Complete — Policy Engine Integration |
| **L12** | `927fee4` | Complete — Feedback Learner |
| **L12-HV** | `62c32e4` | Complete — owner-visible feedback repair |
| **L13** | `e651fd9` | **Complete** — Training Dataset Prep |

**L13 scope:** Export verified owner-confirmed lessons, accepted training candidates, and provider-teacher labels into dataset records with deterministic splits and validation. Training plan metadata is data-only. No model training, no LoRA/QLoRA scripts, no production routing.

## Current Checkpoint

**Checkpoint ID:** L13 — Training Dataset and Fine-Tuning Prep (Learning Brain L13)

**Status:** **L13 COMPLETE. No model training. Stage 3 not started. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

**Checkpoint ID:** L13-HV — Training Dataset Owner-Visible Answer Repair

**Result:** 2593 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L13-HV run 2026-06-12

**Status:** **L13-HV COMPLETE — next allowed: L14 — Local Model / Adapter Integration**

**Focused:**

```bash
python -m unittest tests.test_v4_training_dataset_exporter
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_identity_status_state
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L13-HV files changed:**

- `core/services/v4/semantic_intake.py`
- `core/services/v4/response_composer.py`
- `core/services/v4/status_aggregator.py`
- `core/services/v4/training_dataset_exporter.py`
- `tests/test_v4_training_dataset_exporter.py`
- `tests/test_v4_text_cli.py`
- `tests/test_v4_response_composer.py`
- `tests/test_v4_identity_status_state.py`
- `PROJECT_STATUS.md`

**New files:** 0

**L13-HV fix summary:** Route read-only dataset/training-prep questions to local `status_request` answers via `build_training_dataset_explanation_payload` and composer renderer. No provider required. No model training claim. Provider labels remain `teacher_labeled`, not owner-confirmed.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L14** | Next allowed — local model integration not started |
| **L14 local model / training** | Not implemented; dataset records remain candidates only |

---

## 6. Current Active Work Path

```
L14 → L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L13-HV — What changed

- Dataset/training-prep CLI questions route to local status answers without clarification
- Composer renders supplied training-dataset status only (`Training dataset prep` section)
- Exporter explanation payload reads PROJECT_STATUS + in-memory bundle preview; no dataset file write
- L14/local model/model training remain not started

### Owner smoke results

| Query | Before | After |
|-------|--------|-------|
| Feedback -> training dataset? | FAIL (clarification) | PASS |
| Provider-labeled owner-confirmed? | FAIL (clarification) | PASS |
| L13 model training started? | FAIL (clarification) | PASS |
| Unsafe/uncertain samples? | FAIL (clarification) | PASS |
| Next checkpoint after dataset prep? | PASS | PASS |

### How owner can verify

```bash
python main.py v4 "Kya feedback se training dataset ban sakta hai? evidence ke sath batao."
python main.py v4 "Provider-labeled example owner-confirmed hota hai kya?"
python main.py v4 "Kya L13 me model training start ho gayi hai?"
python -m unittest tests.test_v4_training_dataset_exporter tests.test_v4_text_cli
```

### Visible result

- CLI answers cite PROJECT_STATUS, bundle preview, and training-plan draft metadata
- `teacher_labeled=yes; owner_confirmed=no` for provider-labeled questions
- `Model training started: no` and `Local model adapter started: no`

### Limitation remaining

- No model training or L14 local model adapter
- Dataset records are candidates only; not runtime truth
- Exporter preview uses in-memory export; no automatic dataset artifact write

### ANTI_HARDCODE_REVIEW

Files reviewed: semantic_intake, response_composer, text_interface, status_aggregator, training_dataset_exporter, intelligence_policy. No hardcoded checkpoint/dataset answers; composer renderer-only; provider not authority; L14/model training remain blocked. PASS.

### SOURCE_OF_TRUTH_REVIEW

PROJECT_STATUS/repo evidence remain truth for checkpoint/next work order; dataset exporter is prep-only; provider labels are teacher input only. PASS.

### SCHEMA_PROVENANCE_CHECK

Explanation payload and training plan metadata include schema_version and provenance. PASS.

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L14 started without authorization.
