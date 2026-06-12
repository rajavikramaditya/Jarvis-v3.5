# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L13 — Training Dataset and Fine-Tuning Prep).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `62c32e4` — `fix: surface feedback learner answers` |
| **Final HEAD** | verify: `git log -1 --oneline` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L13 — Training Dataset and Fine-Tuning Prep |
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
| **L10** | `57ad7c0` | Complete — Evidence Reranking |
| **L11** | `3c67baf` | Complete — Policy Engine Integration |
| **L12** | `927fee4` | Complete — Feedback Learner |
| **L12-HV** | `62c32e4` | Complete — owner-visible feedback repair |
| **L13** | see `git log -1` | **Complete** — Training Dataset Prep |

**L13 scope:** Export verified owner-confirmed lessons, accepted training candidates, and provider-teacher labels into dataset records with deterministic splits and validation. Training plan metadata is data-only. No model training, no LoRA/QLoRA scripts, no production routing.

## Current Checkpoint

**Checkpoint ID:** L13 — Training Dataset and Fine-Tuning Prep (Learning Brain L13)

**Status:** **L13 COMPLETE. No model training. Stage 3 not started. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

**Checkpoint ID:** L13 — Training Dataset and Fine-Tuning Prep

**Result:** 2579 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L13 run 2026-06-12

**Status:** **L13 COMPLETE — next allowed: L14 — Local Model / Adapter Integration**

**Focused:**

```bash
python -m unittest tests.test_v4_training_dataset_exporter
python -m unittest tests.test_v4_feedback_learner
python -m unittest tests.test_v4_provider_teacher
python -m unittest tests.test_v4_semantic_lesson_store
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L13 files changed:**

- `core/contracts/v4/training_data.py` (new)
- `core/services/v4/training_dataset_exporter.py` (new)
- `tests/test_v4_training_dataset_exporter.py` (new)
- `core/services/v4/feedback_learner.py`
- `core/services/v4/provider_teacher.py`
- `core/services/v4/semantic_lesson_store.py`
- `PROJECT_STATUS.md`

**New files:** 3

**Dataset exporter summary:** `TrainingDatasetExporter` builds `TrainingDatasetBundle` from owner-confirmed active lessons, accepted training candidates, and provider-teacher labels. Validates records/splits; optional JSON write only when path supplied. No training invoked.

**Schema/splits:** `DatasetRecord` with train/dev/eval/holdout via deterministic hash of source_id; bundle includes split_counts, excluded_count, validation report.

**Provider vs owner rule:** Provider labels export as `teacher_labeled=true`, `owner_confirmed=false`. Owner-confirmed lessons/candidates require both confirmation flags and accepted status.

**Exclusion behavior:** Rejected/superseded lessons, unsafe feedback types, unconfirmed/pending candidates, and forbidden teacher truth claims are excluded with `excluded_reason`.

**Training plan metadata:** `TrainingPlanMetadata` status `draft`, `owner_approval_required=true`, `training_method_candidate=none` — data-only, not executable.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L14** | Next allowed — local model integration not started |
| **CLI dataset smoke** | L13 dataset exporter not wired to all CLI answer paths; unit tests are primary proof |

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

### L13 — What changed

- Training data contracts: `DatasetRecord`, `TrainingDatasetBundle`, `DatasetValidationReport`, `TrainingPlanMetadata`
- Dataset exporter converts lessons/feedback/provider labels to export records with provenance
- Deterministic split assignment and validation report
- No model training, no file write unless explicit path, no production routing

### Owner smoke results

| Query | Result |
|-------|--------|
| Feedback → training dataset? | PARTIAL — CLI clarification/status path; exporter proven in unit tests |
| Provider-labeled owner-confirmed? | PARTIAL — CLI clarification; unit tests prove teacher_labeled ≠ owner_confirmed |
| L13 model training started? | PARTIAL — PROJECT_STATUS shows prep only; no training in L13 |
| Unsafe/uncertain samples? | PASS via unit tests — excluded with reason |
| Next checkpoint after dataset prep? | PARTIAL — status queries cite L14 next per PROJECT_STATUS |

### How owner can verify

```bash
python -m unittest tests.test_v4_training_dataset_exporter
python main.py v4 "Kya L13 me model training start ho gayi hai?"
python main.py v4 "Provider-labeled example owner-confirmed hota hai kya?"
```

### Visible result

- Unit tests prove export, exclusion, splits, validation, draft training plan, no auto file write
- PROJECT_STATUS cites L13 complete and L14 next

### Limitation remaining

- No model training or L14 local model adapter
- CLI does not invoke exporter directly on all dataset questions
- Dataset records are candidates only; not runtime truth

### ANTI_HARDCODE_REVIEW

Files reviewed: training_data, training_dataset_exporter, feedback_learner, provider_teacher, semantic_lesson_store, intelligence_policy, evidence_reranker, evidence_index, knowledge_graph, response_composer. No hardcoded answers; dataset not runtime truth; no training scripts. PASS.

### SOURCE_OF_TRUTH_REVIEW

Dataset is future training/eval material only; owner-confirmed > provider labels; PROJECT_STATUS/repo evidence remain truth; policy remains decision gate; provider teacher only. PASS.

### SCHEMA_PROVENANCE_CHECK

All dataset/training plan records include schema_version and provenance. PASS.

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L14 started without authorization.
