Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (S2-M1 — Memory Taxonomy and Blank-Brain Contracts).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `c037a59` — `docs: add memory organization stage roadmap` |
| **Final HEAD** | verify: `git log -1 --oneline` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | S2-M1 — Memory Taxonomy and Blank-Brain Contracts |
| **Next allowed checkpoint** | S2-M2 — Observation and Teaching Candidate Store |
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
| **S2-M1** | verify after commit | **Complete** — Memory Taxonomy and Blank-Brain Contracts |

## Current Checkpoint

**Checkpoint ID:** S2-M1 — Memory Taxonomy and Blank-Brain Contracts

**Status:** **S2-M1 COMPLETE. Memory organization contracts added (schema_version, provenance, lifecycle, use policy, interpretation authority). Blank-brain rules enforced in contract validators only. Learning Brain L15 certification evidence intact. O1 — Owner-Visible Acceptance Demo technical path reviewed; owner release acceptance pending. No runtime behavior change. Stage 3 not started. Owner manual acceptance pending. v5.0.0 tag blocked. Next allowed: S2-M2 — Observation and Teaching Candidate Store only.**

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

**Checkpoint ID:** S2-M1 — Memory Taxonomy and Blank-Brain Contracts

**Result:** 2660 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29; Learning Brain eval 19/19; memory organization contracts 25/25 — S2-M1 run 2026-06-12

**S2-M1 files changed:**

- `core/contracts/v4/memory_organization.py` (new)
- `tests/test_v4_memory_organization_contracts.py` (new)
- `PROJECT_STATUS.md`

**New files:** 2

**Memory organization contract summary:**

- Enums: MemoryType, MemoryLifecycleState, MemorySourceType, InterpretationAuthority, MemoryUsePolicy, ConfidenceLabel
- Records: MemoryProvenance, InterpretationSource, MemoryRecord, ObservationRecord, TeachingCandidate, PatternRecord
- Helpers: `new_memory_id`, `classify_blank_brain_source`, `is_authoritative_source`, `can_memory_answer`, validators

**Blank-brain rules enforced (contracts only):**

- `baseline_reflex` → `reflex_only`, never authoritative
- `provider_teacher` / `local_model_suggestion` → advisory only
- Unconfirmed / rejected / superseded / reflex-only memory cannot `may_answer`
- Observations and teaching candidates are not active truth
- Patterns require confirmed source memories; no baseline_reflex pattern evidence
- Social norms require owner confirmation + context-bound sensitivity/limitations

**No runtime behavior change:** semantic_intake, baseline_intent_resolver, goal_intake_analyzer, response_composer untouched.

**Known remaining gaps (deferred):**

- Greeting/casual_answer preloads remain until **S2-M5**
- Observation store not implemented until **S2-M2**
- Confirmation service not implemented until **S2-M3**
- Pattern builder not implemented until **S2-M4**

**ANTI_HARDCODE_REVIEW:** contracts/tests only; no NL phrase tables, greeting examples, or owner-facing answer templates. PASS.

**BLANK_BRAIN_REVIEW:** contract validators encode blank-brain policy; runtime demotion deferred to S2-M5. PASS.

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
S2-M2 (next) → S2-M3 → S2-M4 → S2-M5 → S2-M6 → Stage 2B (blocked)
```

---

## 8. Owner-Visible Proof

### S2-M1 — What changed

- Owner can inspect [`core/contracts/v4/memory_organization.py`](core/contracts/v4/memory_organization.py)
- Proves `baseline_reflex` is `reflex_only`, not authoritative
- Proves unconfirmed memory cannot answer (`can_memory_answer` / validators)
- Proves patterns cannot form from unconfirmed or baseline-reflex-only sources
- **No runtime behavior changed yet**

### Limitation remaining

- Contract layer only; observation store begins in **S2-M2**
- Greeting/casual preload routing unchanged until **S2-M5**

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or Stage 2A complete without authorization.
