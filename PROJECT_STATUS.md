# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L14 — Local Model / Adapter Integration).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `33b8d6e` — `fix: surface training dataset answers` |
| **Final HEAD** | verify: `git log -1 --oneline` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L14 — Local Model / Adapter Integration |
| **Next allowed checkpoint** | L15 — Eval and Certification Hardening |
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
| **L13** | `e651fd9` | Complete — Training Dataset Prep |
| **L13-HV** | `33b8d6e` | Complete — dataset CLI repair |
| **L14** | see `git log -1` | **Complete** — Local Model / Adapter Integration |

**L14 scope:** Replaceable local semantic model adapter seam (fake deterministic adapter for tests), semantic model router, model evaluation metadata, provider/local comparison advisory path. Real local model/TinyLlama disabled until enablement gates pass. No model training, download, or production routing.

## Current Checkpoint

**Checkpoint ID:** L14 — Local Model / Adapter Integration (Learning Brain L14)

**Status:** **L14 COMPLETE. Real local model disabled. Fake adapter for tests only. No production model routing. Stage 3 not started. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

**Checkpoint ID:** L14 — Local Model / Adapter Integration

**Result:** 2611 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L14 run 2026-06-12

**Status:** **L14 COMPLETE — next allowed: L15 — Eval and Certification Hardening**

**Focused:**

```bash
python -m unittest tests.test_v4_semantic_model_router
python -m unittest tests.test_v4_provider_teacher
python -m unittest tests.test_v4_semantic_intake
python -m unittest tests.test_v4_intelligence_policy
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L14 files changed:**

- `core/services/v4/local_semantic_model.py` (new)
- `core/services/v4/semantic_model_router.py` (new)
- `tests/test_v4_semantic_model_router.py` (new)
- `core/contracts/v4/training_data.py`
- `core/services/v4/provider_teacher.py`
- `core/services/v4/semantic_intake.py`
- `core/services/v4/intelligence_policy.py`
- `PROJECT_STATUS.md`

**New files:** 3

**Routing order:** owner-confirmed lesson → eval-approved high-confidence local model suggestion → provider teacher → clarification/limitation → degraded deterministic fallback (routing only).

**Real model enablement gates (all required):** dataset version, eval suite + holdout split, model registry record, rollback plan, owner approval, passing baseline comparison. Missing any gate keeps real model disabled/fake-only.

**Provider/local rule:** provider compares with local model advisory only; provider cannot approve local model authority; local model cannot override lesson/PROJECT_STATUS/evidence.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **Real local model / TinyLlama** | Disabled until all enablement gates pass |
| **L15** | Next allowed — eval/certification hardening not started |
| **Production model routing** | Not enabled |

---

## 6. Current Active Work Path

```
L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L14 — What changed

- Local semantic model adapter seam with fake deterministic implementation for tests
- Semantic model router with confidence/eval-gated routing order
- Model evaluation reference metadata (draft/blocked without owner approval)
- Provider/local comparison remains advisory; policy gate unchanged

### Owner smoke results

| Query | Result |
|-------|--------|
| Local model final authority? | PASS — Intelligence policy: suggestion only, not final authority |
| Local model unavailable fallback? | PASS — status answer; provider/clarification/degraded path (no fake certainty) |
| Semantic routing order? | PASS — status + roadmap evidence cites lesson → local model → provider → clarification |
| TinyLlama/real model enabled? | PASS — status/evidence; real model disabled |
| Override PROJECT_STATUS/lesson? | PASS — status/evidence; no override claim |
| Next checkpoint after L14 seam? | PASS — cites L15 next after PROJECT_STATUS update |

### How owner can verify

```bash
python -m unittest tests.test_v4_semantic_model_router
python main.py v4 "Kya local model ab final authority hai?"
python main.py v4 "Kya TinyLlama ya real local model ab enable ho gaya hai?"
```

### Visible result

- Router tests prove lesson precedence, eval gate, provider fallback, policy blocks
- CLI policy answer states local model is suggestion only
- Real model enablement blockers reported when gates missing

### Limitation remaining

- Real local model/TinyLlama disabled; fake adapter only
- No production model routing or model training
- Some local-model status queries rely on status/evidence + unit tests rather than full router renderer in CLI

### ANTI_HARDCODE_REVIEW

Files reviewed: local_semantic_model, semantic_model_router, training_data, provider_teacher, semantic_intake, intelligence_policy, semantic_lesson_store, evidence_index, knowledge_graph, response_composer, status_aggregator. No fixed owner answers; model output not truth/authority; composer renderer-only unchanged. PASS.

### SOURCE_OF_TRUTH_REVIEW

Owner-confirmed lesson > local model suggestion; PROJECT_STATUS/repo evidence remain truth; provider teacher only; policy gate only; v3.5 approval/verification unchanged. PASS.

### SCHEMA_PROVENANCE_CHECK

Local model results, routing decisions, and model evaluation metadata include schema_version and provenance. PASS.

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L15 started without authorization.
