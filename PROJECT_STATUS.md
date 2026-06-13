Evidence-based current truth for JARVIS. Last updated: 2026-06-13 (S2-M2 — Observation and Teaching Candidate Store).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `f52e591` — `feat: add memory organization contracts` |
| **Final HEAD** | verify: `git log -1 --oneline` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | S2-M2 — Observation and Teaching Candidate Store |
| **Next allowed checkpoint** | S2-M3 — Memory Confirmation and Promotion Gate |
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
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2A Memory OS) |
| `core/contracts/v4/memory_organization.py` | Memory OS blank-brain contracts (S2-M1) |
| `core/services/v4/memory_observation_store.py` | Observation and teaching-candidate store (S2-M2) |

---

## 3. Current Checkpoint State

| Checkpoint | Commit | Status |
|------------|--------|--------|
| **L8** | `ff8a763` | Complete — RAG Evidence System |
| **L8-HV** | `e210abd` | Complete — owner-visible evidence answers |
| **L9** | `9228074` | Complete — Graph Memory |
| **L9-HV** | `ac9734f` | Complete — graph dependency answers |
| **L14** | `9223866` | Complete — Local Model / Adapter Integration |
| **L15** | `8eaa817` | Complete — Eval and Certification Hardening |
| **PRE-O1-FIX** | `baeeb3f` | Complete — status graph seed and smoke routing |
| **S2-M0** | `c037a59` | Complete — Memory OS roadmap amendment |
| **S2-M1** | `f52e591` | Complete — Memory Taxonomy and Blank-Brain Contracts |
| **S2-M2** | verify after commit | **Complete** — Observation and Teaching Candidate Store |

## Current Checkpoint

**Checkpoint ID:** S2-M2 — Observation and Teaching Candidate Store

**Status:** **S2-M2 COMPLETE. Memory observation store records raw observations and owner teaching candidates using S2-M1 contracts. Observations and candidates are not truth; accepted candidates remain inactive until S2-M3 confirmation service. Optional JSONL persistence only when path injected. Blank-brain rules enforced in store validators. No runtime behavior change. Owner manual acceptance pending. v5.0.0 tag blocked. Next allowed: S2-M3 — Memory Confirmation and Promotion Gate only.**

---

## 4. Owner Decision (Stage 2A)

| Decision | Detail |
|----------|--------|
| O1 — Owner-Visible Acceptance Demo | Technical Learning Brain evidence path reviewed as close/acceptable; **not** owner release acceptance |
| Daily-use / shell UX | **Rejected** — chatbot-style phrase-table understanding deferred to S2-M5 demotion |
| Stage 2 direction | **Memory Organization System / Blank-Brain Learning Substrate** before daily-use or release |
| Owner release acceptance | **Pending** |
| v5.0.0 tag | **Blocked** |

---

## 5. Last Verified Test Evidence

**Checkpoint ID:** S2-M2 — Observation and Teaching Candidate Store

**Result:** 2690 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29; Learning Brain eval PASS (19/19); memory observation store 30/30; memory organization contracts 25/25 — S2-M2 run 2026-06-13

**S2-M2 files changed:**

- `core/services/v4/memory_observation_store.py` (new)
- `tests/test_v4_memory_observation_store.py` (new)
- `PROJECT_STATUS.md`

**New files:** 2

**Observation store summary:**

- `MemoryObservationStore`: in-memory observations and teaching candidates by default
- `record_observation`, `create_teaching_candidate`, get/list/query, `mark_candidate_status`, `validate_all`
- Optional JSONL `flush`/`load` only when constructor path supplied; no file writes without path
- Uses S2-M1 validators; preserves schema_version, record_version, provenance, source links
- Deterministic IDs via `new_memory_id`; no NL inference or classification

**Teaching candidate store summary:**

- Candidates created `pending` by default; lifecycle: pending, accepted, rejected, needs_clarification
- Accepted/rejected candidates remain inactive (`teaching_candidate_is_active_memory` → False)
- `source_observation_id` links preserved; list filters by status, proposed_memory_type, source_observation_id
- No promotion to `MemoryRecord` or active truth in S2-M2

**Blank-brain rules enforced (store):**

- Observations cannot answer; not truth
- Teaching candidates not active memory; accepted still awaits S2-M3
- Caller-supplied interpretation sources preserved; baseline_reflex reflex_only; provider/local advisory
- Owner statement preserved as source, not auto-truth
- No phrase tables, regex meaning, or runtime shell imports

**No runtime behavior change:** semantic_intake, baseline_intent_resolver, goal_intake_analyzer, response_composer, text_interface untouched.

**Known remaining gaps (deferred):**

- Greeting/casual_answer preloads remain until **S2-M5**
- Confirmation service not implemented until **S2-M3**
- Pattern builder not implemented until **S2-M4**
- Reflex demotion not implemented until **S2-M5**

**ANTI_HARDCODE_REVIEW:** store/tests only; no NL phrase tables, greeting examples, or owner-facing answer templates. PASS.

**BLANK_BRAIN_REVIEW:** store records observations/candidates without inferring meaning; no promotion/confirmation in S2-M2. PASS.

---

## 6. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **Daily-use acceptance** | Deferred until Stage 2A complete |
| **Reflex purity runtime** | Greeting/casual_answer tables remain until S2-M5 |
| **Real local model / production routing** | Not enabled |

---

## 7. Current Active Work Path

```
S2-M3 (next) → S2-M4 → S2-M5 → S2-M6 → Stage 2B (blocked)
```

---

## 8. Owner-Visible Proof

### S2-M2 — What changed

- Owner can inspect [`core/services/v4/memory_observation_store.py`](core/services/v4/memory_observation_store.py)
- Proves observations are recorded with provenance but `observation_can_answer` → False
- Proves teaching candidates start pending and remain inactive (`teaching_candidate_is_active_memory` → False)
- Proves accepted candidate is not active memory until S2-M3 confirmation service
- **No runtime behavior changed yet**

### Limitation remaining

- Store is standalone service; not wired into runtime shell until future checkpoints
- Greeting/casual preload routing unchanged until **S2-M5**

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or Stage 2A complete without authorization.
