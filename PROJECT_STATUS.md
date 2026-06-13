Evidence-based current truth for JARVIS. Last updated: 2026-06-13 (S2B-M2 — Explicit Teaching Candidate Command Surface).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `cf97ac5` — `feat: add runtime observation capture bridge` |
| **Final HEAD** | verify: `git log -1 --oneline` (S2B-M2 commit) |
| **Working tree** | Clean after commit |
| **Stage 2A (Memory OS / Blank-Brain)** | **Technically accepted by owner** |
| **Latest verified checkpoint** | **S2B-M2** — Explicit Teaching Candidate Command Surface |
| **Next allowed checkpoint** | **S2B-M3** — Owner Confirmation / Rejection Command Surface |
| **Stage 2B coding** | **In progress** — observation capture + explicit teaching command wired; confirmation/memory application not wired |
| **Daily-use assistant readiness** | **Not accepted** |
| **Owner release acceptance** | **Pending** |
| **Owner acceptance** | **Pending** |
| **v5.0.0 tag** | **Blocked** |

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED** — not created, not pushed.

**Owner manual release acceptance:** **Pending** (Stage 2A technical scope only is accepted; not daily-use or release)

**Owner manual acceptance:** **Pending**

---

## 2. Active Authority

| File | Role |
|------|------|
| `AGENTS.md` | Agent execution rules |
| `PROJECT_STATUS.md` | Current checkpoint, blockers, owner acceptance record |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order; Stage 2B checkpoints S2B-M3..S2B-M6 authorized with exact file budgets |
| `core/services/v4/text_cli.py` | v4 shell pipeline + S2B-M1 observation capture + S2B-M2 `memory teach` command |
| `core/contracts/v4/memory_organization.py` | Memory OS blank-brain contracts (S2-M1) |
| `core/services/v4/memory_observation_store.py` | Observation and teaching-candidate store (S2-M2) |
| `core/services/v4/memory_confirmation_service.py` | Confirmation and promotion gate (S2-M3) |
| `core/services/v4/memory_pattern_builder.py` | Pattern builder from confirmed memory (S2-M4) |
| `core/services/v4/baseline_intent_resolver.py` | Structural reflex detection (demoted, S2-M5) |
| `core/services/v4/semantic_intake.py` | Blank-brain reflex demotion intake (S2-M5) |
| `core/services/v4/response_composer.py` | Unlearned reflex limitation rendering (S2-M5) |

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
| **S2-M2** | `cbc4216` | Complete — Observation and Teaching Candidate Store |
| **S2-M3** | `94dd623` | Complete — Memory Confirmation and Promotion Gate |
| **S2-M3A** | `0e822d1` | Complete — Text CLI checkpoint expectation alignment |
| **S2-M4** | `41fd451` | Complete — Pattern Builder / Generalization Engine |
| **S2-M5** | `86dfd44` | Complete — Reflex Purity and Semantic Intake Demotion |
| **S2-M6** | `b758bcd` | Complete — Memory OS Owner-Visible Demo |
| **Stage 2A** | `a58f573` / owner decision 2026-06-13 | **Technically accepted** — Memory OS / Blank-Brain substrate |
| **S2B-M0** | `f23ef0d` | Complete — Stage 2B roadmap amendment + wiring readiness audit |
| **S2B-M1** | `cf97ac5` | Complete — Runtime Observation Capture Bridge |
| **S2B-M2** | verify: `git log -1 --oneline` | Complete — Explicit Teaching Candidate Command Surface |

## Current Checkpoint

**Checkpoint ID:** S2B-M2 — Explicit Teaching Candidate Command Surface

**Status:** **S2B-M2 COMPLETE.** Strict explicit command `memory teach --type <memory_type> --summary "<summary>" --statement "<owner statement>"` creates pending `TeachingCandidate` only via existing `MemoryObservationStore.create_teaching_candidate()`. Command parsed with `shlex` + `argparse` (no NL phrase tables, no regex semantic understanding). Observation recorded first on same store; candidate links to `source_observation_id`. Default `proposed_use_policy=needs_confirmation`; optional `--policy may_suggest|may_route`; `may_answer` rejected. No MemoryRecord, PatternRecord, confirmation, or memory-influenced answers. Non-command inputs unchanged. In-memory by default; `flush()` only with explicit `jsonl_path`. Learning Brain L15 certification evidence intact. Stage 3 not started. Daily-use assistant readiness NOT accepted. Owner acceptance pending. Owner-ready intelligence blocked. v5.0.0 tag blocked. Next allowed checkpoint: **S2B-M3 — Owner Confirmation / Rejection Command Surface**.

---

## 4. Owner Decision (Stage 2A)

| Decision | Detail |
|----------|--------|
| **Owner decision** | **ACCEPT_STAGE2A_MEMORY_OS_TECHNICAL** (2026-06-13) |
| **Accepted** | Memory OS contracts, observation store, confirmation gate, pattern builder, reflex purity demotion, owner-visible demo |
| **Accepted** | Blank-brain discipline: reflex_only / learned:false for unlearned input |
| **Accepted** | Verified identity/capability/status routes citing state/registry/status evidence |
| **Not accepted** | Daily-use assistant readiness |
| **Wired (S2B-M1)** | Runtime observation capture into v4 pipeline (in-memory by default) |
| **Wired (S2B-M2)** | Explicit `memory teach` command creates pending TeachingCandidate linked to observation |
| **Not wired / deferred** | Owner confirmation/rejection surface (S2B-M3); confirmed memory application (S2B-M4); pattern gate (S2B-M5); daily-use demo (S2B-M6) |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **Blocked** |

---

## 5. Last Verified Test Evidence

**Checkpoint ID:** S2B-M2 — Explicit Teaching Candidate Command Surface

**Result (targeted only, per Stage 2B test policy):** teaching_candidate_surface 37/37; runtime_observation_capture 26/26; text_cli 40/40; reflex_purity 23/23; semantic_intake (module) pass; response_composer (module) pass; memory_observation_store 30/30; memory_organization_contracts 25/25; memory_confirmation_service 35/35; memory_pattern_builder 35/35; identity_status_state 25/25; knowledge_graph 19/19; combined targeted 325/325; Learning Brain eval PASS (19/19) — S2B-M2 run 2026-06-13

**Full suite:** **NOT RUN by design** (Stage 2B owner speed policy)

**ANTI_HARDCODE_REVIEW:** required yes — pass. `text_cli.py` adds strict `memory teach` command parser only; no greeting/name/knowledge phrase tables; no regex NL understanding; non-command remember/name/hello inputs do not create candidates; no owner NL answer templates; no confirmation/promotion.

**Files changed:**

- `core/services/v4/text_cli.py`
- `tests/test_v4_teaching_candidate_surface.py` (new)
- `PROJECT_STATUS.md`

**New files:** 1

---

## 6. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner release acceptance** | Pending — not daily-use or v5 release |
| **v5.0.0 tag** | Blocked |
| **Daily-use acceptance** | Not accepted |
| **Confirmation/memory application** | Deferred to S2B-M3..S2B-M5 |
| **Real local model / production routing** | Not enabled |

---

## 7. Current Active Work Path

```
Stage 2A: TECHNICALLY ACCEPTED
    -> S2B-M0: COMPLETE
    -> S2B-M1: COMPLETE (runtime observation capture)
    -> S2B-M2: COMPLETE (explicit teaching candidate command)
    -> S2B-M3: Owner Confirmation / Rejection Command Surface (next allowed)
    -> no phrase-table intelligence
    -> no daily-use/release claim until S2B-M6 owner demo passes
```

**Known remaining gaps after S2B-M2:**

- Owner confirmation/rejection command surface — S2B-M3
- Confirmed memory retrieval/application — S2B-M4
- Pattern suggestion gate — S2B-M5
- Daily assistant owner demo — S2B-M6

---

## 8. Owner-Visible Proof

### S2B-M2 — what changed

**Runtime behavior changed:** non-command shell output unchanged; new strict teaching command surface only

**Strict command syntax:**

```text
memory teach --type <memory_type> --summary "<summary>" --statement "<owner statement>"
Optional: --policy needs_confirmation|may_suggest|may_route
```

**Example (owner smoke):**

```bash
python main.py v4 "memory teach --type semantic --summary \"memory summary A\" --statement \"owner statement A\""
```

**Output shows:** `Teaching candidate created`, `candidate_id`, `status: pending`, `Active memory: no`, `Confirmation required: yes (S2B-M3)`

**Non-command inputs do NOT create candidates:**

```bash
python main.py v4 "remember you are a artificial inteligent model"
python main.py v4 "mera nam vikram hai"
python main.py v4 "hello jarvis"
```

**Verified routes still work:**

```bash
python main.py v4 "tum kya kar sakte ho"
python main.py v4 "what is your status"
```

**Limitation remains:**

- Candidates are pending/inactive only; confirmation in S2B-M3; no memory-influenced answers

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark full owner release accepted or tagged without explicit authorization.
