Evidence-based current truth for JARVIS. Last updated: 2026-06-14 (S2E-M0A — Mandatory Memory Intelligence Layers Roadmap Amendment).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `75ea121` — `docs: authorize jarvis memory os completion roadmap` |
| **Final HEAD** | verify: `git log -1 --oneline` after S2E-M0A commit |
| **Working tree** | Clean after commit |
| **Stage 2A (Memory OS / Blank-Brain)** | **Technically accepted by owner** |
| **Stage 2B (Daily Assistant Repair)** | **Technically complete** |
| **Stage 2D (Memory OS Hardening)** | **Technically accepted by owner** (2026-06-14) — `ACCEPT_S2D_HARDENING_TECHNICAL_WITH_NO_RELEASE_TAG` |
| **Stage 2E (JARVIS Memory OS Completion)** | **Roadmap authorized** — `AUTHORIZE_MEMORY_OS_COMPLETION_ROADMAP_AMENDMENT` + `AUTHORIZE_MANDATORY_MEMORY_INTELLIGENCE_LAYERS_ROADMAP_AMENDMENT` (2026-06-14) |
| **Latest verified checkpoint** | **S2E-M0A** — Mandatory Memory Intelligence Layers Roadmap Amendment |
| **Next allowed checkpoint** | **S2E-M1** — Project Memory OS Architecture Audit (must include temporal awareness and mandatory layer audit) |
| **Next required action** | **S2E-M1 — Project Memory OS Architecture Audit** — docs/audit only; bulk import / Project Memory OS implementation / UI / tag **blocked** |
| **Stage 2C coding** | **Mechanisms complete (S2C-M1..M8)** — S2C-M9-F1 repair PASS; owner-style validation PASS (core flows) |
| **Stage 2C technical demo** | **PASS** — unified JSONL + owner-style end-to-end flows verified |
| **Stage 2C owner usability validation** | **COMPLETE** — core flows usable; command-heavy UX; bulk import/UI deferred |
| **Daily-use assistant readiness** | **Not accepted** |
| **Daily-use memory acceptance** | **WAITING_FOR_OWNER_DECISION** — validation recommends technical accept with deferred import; owner must explicitly decide |
| **Owner release acceptance** | **Pending** |
| **Owner acceptance** | **Pending** |
| **v5.0.0 tag** | **Blocked** |

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED** — not created, not pushed.

**Owner manual release acceptance:** **Pending** (Stage 2A/2B technical scope only; not daily-use or release)

**Owner manual acceptance:** **Pending**

---

## MEMORY_OS_COMPLETION_GAP_LEDGER

Mapped to Stage 2C checkpoints (authorized in S2C-M0). **NOT completed.** Coding not started.

| # | Gap | Stage 2C checkpoint | Status |
|---|-----|---------------------|--------|
| 1 | Safe persistent memory store config | **S2C-M1** | **COMPLETE (mechanism)** — owner CLI `--memory-os-path`; not daily-use accepted |
| 2 | Explicit memory recall command | **S2C-M2** | **COMPLETE (mechanism)** — owner CLI `memory recall`; explicit path only; not daily-use accepted |
| 3 | Confirmed memory retrieval index | **S2C-M3** | **COMPLETE (mechanism)** — `ConfirmedMemoryRetrievalIndex`; not daily-use accepted |
| 4 | Normal query → gated memory recall | **S2C-M4** | **COMPLETE (mechanism)** — `--memory-os-path` on normal v4 query; not daily-use accepted |
| 5 | Correction learning loop | **S2C-M5** | **COMPLETE (mechanism)** — owner CLI `memory correct`; pending TeachingCandidate only; not daily-use accepted |
| 6 | Conflict and supersession flow | **S2C-M6** | **COMPLETE (mechanism)** — owner CLI `memory supersede`; lineage preserved; not daily-use accepted |
| 7 | Working memory / active session state | **S2C-M7** | **COMPLETE (mechanism)** — `WorkingMemoryService` + strict CLI; in-memory session-only; not daily-use accepted |
| 8 | Memory management commands | **S2C-M8** | **COMPLETE (mechanism)** — inspect/candidates/audit/export/archive; not daily-use accepted |
| 9 | Full daily memory owner demo | **S2C-M9** | **COMPLETE (demo recorded)** — initial demo **FAIL**; **S2C-M9-F1 repair PASS**; owner decision pending |

---

## 2. Active Authority

| File | Role |
|------|------|
| `AGENTS.md` | Agent execution rules |
| `PROJECT_STATUS.md` | Current checkpoint, blockers, owner acceptance record |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order; Stage 2C S2C-M1..S2C-M9; Stage 2D S2D-M1..S2D-M7; Stage 2E S2E-M0..S2E-M0A..S2E-M11 |
| `core/services/v4/memory_retrieval_index.py` | Deterministic confirmed-memory retrieval index (S2C-M3) |
| `core/services/v4/working_memory_service.py` | Session-scoped temporary working memory (S2C-M7) |
| `core/services/v4/memory_management_service.py` | Memory inspect/audit/export/archive management (S2C-M8) |
| `core/services/v4/text_cli.py` | v4 shell + memory commands + S2C-M1..M8 + strict `working memory` CLI |
| `core/services/v4/semantic_intake.py` | Blank-brain intake + memory/pattern gates + S2C-M4 recall + S2C-M7 inert snapshot helper |
| `core/services/v4/response_composer.py` | Evidence/status rendering + S2C-M4 normal-query memory recall renderer |
| `core/contracts/v4/memory_organization.py` | Memory OS blank-brain contracts (S2-M1) |
| `core/services/v4/memory_observation_store.py` | Observation and teaching-candidate store (S2-M2) |
| `core/services/v4/memory_confirmation_service.py` | Confirmation and promotion gate (S2-M3) |
| `core/services/v4/memory_pattern_builder.py` | Pattern builder from confirmed memory (S2-M4) |
| `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md` | v3/v4/v5 memory store authority boundary (S2D-M3) |
| `docs/audits/MEMORY_PATTERN_RUNTIME_DECISION.md` | Pattern builder runtime defer decision (S2D-M5) |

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
| **S2B-M2** | `299e47c` | Complete — Explicit Teaching Candidate Command Surface |
| **S2B-M3** | `6a8649b` | Complete — Owner Confirmation / Rejection Command Surface |
| **S2B-M4** | `6ce81dc` | Complete — Confirmed Memory Retrieval and Application Gate |
| **S2B-M5** | `541da7f` | Complete — Learned Pattern Suggestion Gate |
| **S2B-M6** | `e06768b` | Complete — Daily Assistant Owner-Visible Demo + Gap Ledger |
| **S2C-M0** | `72500ff` | Complete — Stage 2C Roadmap Amendment + Architecture Audit |
| **S2C-M1** | `b81b1e6` | Complete — Safe Persistent Memory Store Config |
| **S2C-M2** | `c868e24` | Complete — Explicit Memory Recall Command Surface |
| **S2C-M3** | `79a4ad8` | Complete — Confirmed Memory Retrieval Index |
| **S2C-M4** | `3103b43` | Complete — Normal Query to Gated Memory Recall |
| **S2C-M5** | `8057d3f` | Complete — Correction to Candidate Loop |
| **S2C-M6** | `2efb398` | Complete — Conflict and Supersession Owner Flow |
| **S2C-M7** | `5d77744` | Complete — Working Memory / Active Session State |
| **S2C-M8** | `43c024a` | Complete — Memory Management and Audit Commands |
| **S2C-M9** | `6df1ec3` | Complete — Daily Memory Owner-Visible Demo (initial technical demo **FAIL**) |
| **S2C-M9-F1** | `ad39372` | Complete — Unified Memory JSONL Preservation Repair (re-demo **PASS**) |
| **POST-S2C-M9-F1** | `100464b` | Complete — Owner-Style Memory OS Usability Validation |
| **S2D-M0** | `cecca44` | Complete — Memory OS Master Maturity + Runtime Integration Audit |
| **S2D-M1** | `02fb61c` | Complete — Memory OS Hardening / Smell Repair Plan |
| **S2D-M2** | `b299354` | Complete — Teach Path Persistence Enforcement |
| **S2D-M3** | `253f4f6` | Complete — Memory Store Authority Boundary Decision |
| **S2D-M4** | `bbc72db` | Complete — v5 Owner Shell Memory OS Path Surface |
| **S2D-M5** | `dafe7f2` | Complete — Pattern Builder Runtime Decision (DEFER) |
| **S2D-M6** | `deeb218` | Complete — Owner Memory UX Command Help + ID Friction Reduction |
| **S2D-M7** | `0dbd2f6` | Complete — Memory OS Hardening Re-demo (**PASS**) |
| **S2E-M0** | `75ea121` | Complete — JARVIS Memory OS Completion Roadmap Amendment |
| **S2E-M0A** | verify: `git log -1 --oneline` after commit | Complete — Mandatory Memory Intelligence Layers Roadmap Amendment |

## Current Checkpoint

**Checkpoint ID:** S2E-M0A — Mandatory Memory Intelligence Layers Roadmap Amendment (MEMORY-OS-NEXT-M0A)

**Status:** **S2E-M0A COMPLETE.** Docs-only from HEAD `75ea121`. **Owner authorization:** `AUTHORIZE_MANDATORY_MEMORY_INTELLIGENCE_LAYERS_ROADMAP_AMENDMENT`. Stage 2E amended with Stage 2E.4A Mandatory Memory Intelligence Layers (20 layers) and S2E-M1..M11 layer mapping. **Owner correction:** Memory OS roadmap must proactively include mandatory smart-memory layers, not only user-mentioned examples. **No source/test changes.** Daily-use memory **WAITING_FOR_OWNER_DECISION** (separate). Release/tag **BLOCKED**. **Next allowed:** S2E-M1 only (must include temporal awareness and mandatory layer audit).

### S2E-M0 — JARVIS Memory OS Completion Roadmap Amendment (prior)

### S2D-M7 — Memory OS Hardening Re-demo (prior)

### POST-S2C-M9-F1 — Owner-Style Memory OS Usability Validation (prior)

**Status:** **COMPLETE.** Owner requested practical user-style validation before tag/release/bulk import. Validation started from HEAD `ad39372`. Ran owner-style flows on `%TEMP%\jarvis_owner_style_memory_test.jsonl` / `%TEMP%\jarvis_owner_style_memory_export.json`. **Core flows PASS:** teach→confirm (3 memories), recall list, normal-query recall (alpha/beta/gamma), correct→supersede (beta), audit/export, archive (gamma), post-archive recall exclusion. **NL safety PASS:** no hidden memory mutation from casual phrases. **Recommendation:** `ACCEPT_STAGE2C_DAILY_MEMORY_TECHNICAL_WITH_DEFERRED_ADVANCED_IMPORT` — not tag/release. Owner explicitly requested no v5.0.0 tag. Daily-use memory **WAITING_FOR_OWNER_DECISION**.

---

## 4. Owner Decision (Stage 2A / 2B / 2C / 2D)

| Decision | Detail |
|----------|--------|
| **Stage 2A** | **ACCEPT_STAGE2A_MEMORY_OS_TECHNICAL** (2026-06-13) |
| **Stage 2B** | **Technically complete** — teach/confirm/reject + application gates verified in S2B-M6 |
| **Stage 2C** | **POST-S2C-M9-F1 validation complete** — owner-style flows PASS; UX friction recorded; technical accept-with-deferred-import recommended |
| **Stage 2D** | **ACCEPT_S2D_HARDENING_TECHNICAL_WITH_NO_RELEASE_TAG** (2026-06-14) — S2D-M7 re-demo PASS; evidence HEAD `0dbd2f6`; **no release tag** |
| **Stage 2E roadmap** | **AUTHORIZE_MEMORY_OS_COMPLETION_ROADMAP_AMENDMENT** + **AUTHORIZE_MANDATORY_MEMORY_INTELLIGENCE_LAYERS_ROADMAP_AMENDMENT** (2026-06-14) — S2E-M0/M0A committed; design path S2E-M1..M11 with 20 mandatory intelligence layers |
| **Not accepted** | Daily-use assistant readiness |
| **Not accepted (pending owner)** | Daily-use memory acceptance — **WAITING_FOR_OWNER_DECISION** |
| **Not accepted** | Owner release acceptance |
| **Not accepted** | v5.0.0 tag creation / push |
| **Blocked until next owner-approved roadmap checkpoint** | Bulk import; Project Memory OS; UI/menu; pattern runtime wiring |

---

## 5. Last Verified Test Evidence

**Checkpoint ID:** S2E-M0A — Mandatory Memory Intelligence Layers Roadmap Amendment

**Result:** docs-only — Learning Brain **19/19 PASS**; optional sanity tests test_v4_memory_help_ux 15/15 + test_v5_memory_os_path_surface 16/16 = **31/31 PASS** — S2E-M0A run 2026-06-14

**Learning Brain eval:** **19/19 PASS** — S2E-M0A run 2026-06-14

**Full suite:** **NOT RUN by design**

**Files changed:** `docs/master/JARVIS_MASTER_ROADMAP.md`, `PROJECT_STATUS.md`

**New files:** 0

**Source/test changes:** **None**

**ANTI_HARDCODE_REVIEW:** docs-only — no Python behavior changed

---

**Prior checkpoint (S2D-M7):** combined targeted **266/266 PASS**; Learning Brain eval **19/19 PASS**; owner accept `7df69af`

---

## 6. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner release acceptance** | Pending — not accepted with Stage 2D decision |
| **v5.0.0 tag** | Blocked — owner explicitly declined tag with Stage 2D acceptance |
| **Daily-use memory acceptance** | **WAITING_FOR_OWNER_DECISION** — separate from Stage 2D hardening technical accept |
| **Bulk import** | **Blocked** — S2E-M7 design only; implementation requires later authorized checkpoint |
| **Project Memory OS implementation** | **Blocked** until S2E-M1 audit + S2E-M2 contracts |
| **UI/menu** | **Blocked** until S2E-M8 and later authorized implementation |
| **Conversational memory save** | **Blocked** unless later roadmap checkpoint explicitly authorizes |
| **Pattern runtime wiring** | **Blocked** — S2D-M5 DEFER |
| **Internet/tool learning** | **Blocked** — S2E-M10 plan only |
| **LoRA/QLoRA / fine-tuning** | **Blocked** |
| **Memory migration/unification** | **Blocked** without owner decision |
| **Phrase-table intelligence** | **Blocked** |
| **Stage 2C demo blocker** | **Cleared by S2C-M9-F1** — normal-query observation flush now uses unified `_flush_memory_os_jsonl` |
| **Persistence** | **Wired (S2C-M1)** — explicit `--memory-os-path` only |
| **Memory recall command** | **Wired (S2C-M2)** — explicit `memory recall` only; requires path |
| **Retrieval index** | **Wired (S2C-M3)** — `ConfirmedMemoryRetrievalIndex`; caller-supplied records only |
| **Normal query memory retrieval** | **Wired (S2C-M4)** — gated recall with explicit `--memory-os-path` on normal v4 query |
| **Correction candidate command** | **Wired (S2C-M5)** — explicit `memory correct`; pending TeachingCandidate only; requires path |
| **Supersession command** | **Wired (S2C-M6)** — explicit `memory supersede`; old superseded + new confirmed; requires path |
| **Working memory service** | **Wired (S2C-M7)** — in-memory session context; strict `working memory` CLI; no persistence |
| **Memory management commands** | **Wired (S2C-M8)** — inspect/candidates/audit/export/archive; explicit path; no deletion |
| **Shell auto-application from casual input** | Not wired |

---

## 7. Current Active Work Path

```
Stage 2A: TECHNICALLY ACCEPTED
Stage 2B: TECHNICALLY COMPLETE (S2B-M1..M6)
    -> S2C-M0: COMPLETE
    -> S2C-M1: COMPLETE (explicit memory persistence config)
    -> S2C-M2: COMPLETE (explicit memory recall command surface)
    -> S2C-M3: COMPLETE (confirmed memory retrieval index)
    -> S2C-M4: COMPLETE (gated normal-query memory recall)
    -> S2C-M5: COMPLETE (correction to candidate loop)
    -> S2C-M6: COMPLETE (conflict and supersession owner flow)
    -> S2C-M7: COMPLETE (working memory / active session state)
    -> S2C-M8: COMPLETE (memory management and audit commands)
    -> S2C-M9: COMPLETE (daily memory owner demo recorded — initial technical demo FAIL)
    -> S2C-M9-F1: COMPLETE (unified JSONL preservation repair — re-demo PASS)
    -> POST-S2C-M9-F1: COMPLETE (owner-style usability validation — core flows PASS)
    -> S2D-M0: COMPLETE (memory os maturity + runtime integration audit)
    -> S2D-M1: COMPLETE (hardening / smell repair plan)
    -> S2D-M2: COMPLETE (teach path persistence enforcement)
    -> S2D-M3: COMPLETE (memory store authority boundary decision)
    -> S2D-M4: COMPLETE (v5 owner shell memory os path surface)
    -> S2D-M5: COMPLETE (pattern builder runtime decision — DEFER)
    -> S2D-M6: COMPLETE (owner memory UX command help + ID friction reduction)
    -> S2D-M7: COMPLETE (memory os hardening re-demo — PASS)
    -> OWNER_DECISION: ACCEPT_S2D_HARDENING_TECHNICAL_WITH_NO_RELEASE_TAG (2026-06-14)
    -> Stage 2D: TECHNICALLY ACCEPTED (hardening only; no tag/release)
    -> S2E-M0: COMPLETE (jarvis memory os completion roadmap amendment)
    -> S2E-M0A: COMPLETE (mandatory memory intelligence layers roadmap amendment)
    -> Stage 2E: ROADMAP AUTHORIZED (S2E-M1..M11 design/audit path; 20 mandatory intelligence layers)
    -> S2E-M1: NEXT (project memory os architecture audit + mandatory layer audit)
    -> no phrase-table intelligence
    -> no daily-use/release claim until owner explicitly accepts
    -> no bulk import / Project Memory OS / UI until authorized
```

---

## 8. Owner-Visible Proof

### S2E-M0A — Mandatory Memory Intelligence Layers Roadmap Amendment

**Start HEAD:** `75ea121` — docs: authorize jarvis memory os completion roadmap

**Owner authorization:** `AUTHORIZE_MANDATORY_MEMORY_INTELLIGENCE_LAYERS_ROADMAP_AMENDMENT` (2026-06-14)

**Owner correction:** Memory OS roadmap must proactively include mandatory smart-memory layers, not only user-mentioned examples (bulk import, conversational UX, project memory in isolation).

**Roadmap amendment:** Stage 2E.4A added with 20 Mandatory Memory Intelligence Layers (temporal awareness, salience, scope, authority, uncertainty, intent, consolidation, relationships, goals, episodic timeline, health, retrieval discipline, compression, self-model, permission/safety, quality gate, action outcome, negative memory, explainability, dry-run). S2E-M1..M11 checkpoint descriptions updated with layer mapping.

**Blocked:** v5.0.0 tag; release; bulk import implementation; Project Memory OS implementation (until S2E-M1/M2); UI/menu; conversational memory save; pattern runtime; internet/tool learning; LoRA/QLoRA; memory migration/unification; phrase-table intelligence.

**Next allowed:** **S2E-M1 — Project Memory OS Architecture Audit** (must include temporal awareness and mandatory layer audit)

**ANTI_HARDCODE_REVIEW:** docs-only — no behavior changed

**OWNER_VISIBLE_PROOF:**

- JARVIS-level Memory OS now explicitly requires 20 intelligence layers, not only feature checkpoints
- Each layer mapped to S2E checkpoint sequence with forbidden shortcuts
- Implementation remains blocked until each checkpoint authorizes its scope

### S2E-M0 — JARVIS Memory OS Completion Roadmap Amendment

**Start HEAD:** `7df69af` — docs: record owner accept s2d hardening technical

**Owner authorization:** `AUTHORIZE_MEMORY_OS_COMPLETION_ROADMAP_AMENDMENT` (2026-06-14)

**Why:** Stage 2D ended at S2D-M7 with no next checkpoint; owner authorized Memory OS completion roadmap toward JARVIS-level memory without jumping to bulk import or UI.

**Roadmap amendment:** Stage 2E added with S2E-M1..S2E-M11 sequence covering project memory audit, contracts, evidence/citation design, health/self-audit, consolidation, conflict detection, ingestion candidate pipeline design, owner UX roadmap, retrieval maturity, tool/internet safety, and completion demo plan.

**Blocked:** bulk import implementation; Project Memory OS implementation (until S2E-M1/M2); UI/menu; pattern runtime; internet/tool learning; LoRA/QLoRA; tag/release.

**Learning Brain eval:** 19/19 PASS — S2E-M0 run 2026-06-14

**Next allowed:** **S2E-M1 — Project Memory OS Architecture Audit**

**ANTI_HARDCODE_REVIEW:** docs-only — no behavior changed

**OWNER_VISIBLE_PROOF:**

- Post–Stage 2D Memory OS path is now defined in master roadmap
- JARVIS-level memory capabilities mapped to ordered checkpoints
- Implementation remains blocked until each checkpoint authorizes its scope

### S2D-M7 — Memory OS Hardening Re-demo

**Start HEAD:** `deeb218` — feat: improve memory os owner command help

**Demo paths:** `%TEMP%\jarvis_s2d_m7_hardening_demo.jsonl`, `%TEMP%\jarvis_s2d_m7_hardening_export.json`

**Result:** **S2D hardening technical demo PASS**

| Step | Result | Evidence |
|------|--------|----------|
| 1 Help/UX | **PASS** | `memory help`, bare `memory`, unknown subcommand — readable help; `--memory-os-path`; teach/confirm/recall examples; working memory session-only; NL remember not supported; bulk/Project Memory OS/UI not available |
| 2 Teach path enforcement | **PASS** | teach without path → `missing_required_flag:--memory-os-path`; no candidate_id; no JSONL created |
| 3 Explicit path flow | **PASS** | teach → COPY_CANDIDATE_ID + NEXT_STEP; confirm → COPY_MEMORY_ID; recall list + normal query `alpha` with provenance |
| 4 Correct/supersede | **PASS** | correct → COPY_CANDIDATE_ID; supersede → COPY_MEMORY_ID + old superseded not deleted; query uses corrected memory |
| 5 Management/archive | **PASS** | audit/export OK; archive excludes from active recall; post-archive normal query does not use archived memory |
| 6 Working memory | **PASS** | session-only / not Memory OS JSONL / not MemoryRecord warnings visible |
| 7 v5 shell path | **PASS** | path show (unset) → set → query `beta` recalls → clear → query reflex-only; show memory v3-labeled; help mentions explicit path (beta memory confirmed after archive step; v5 demo order recorded) |
| 8 Pattern defer | **PASS** | code evidence: no pattern CLI in `text_cli.py`; pattern builder/gate tests 76/76 PASS; answer mode blocked |
| 9 NL safety | **PASS** | remember/learn/forget/delete phrases — no candidate/MemoryRecord created |

**Tests:** 266/266 targeted PASS; Learning Brain 19/19 PASS.

**Recommended owner decision:** `ACCEPT_S2D_HARDENING_TECHNICAL_WITH_NO_RELEASE_TAG`

**Owner decision (2026-06-14):** **ACCEPTED** — Stage 2D hardening technical only; no v5.0.0 tag; no release acceptance; advanced memory blocked until next owner-approved roadmap checkpoint.

**Not started / blocked:** release acceptance; v5.0.0 tag; bulk import; Project Memory OS; UI/menu; pattern runtime wiring; NL memory save

**ANTI_HARDCODE_REVIEW:** no behavior changed — demo/status only

**OWNER_VISIBLE_PROOF:**

- Stage 2D hardening (S2D-M2..M6) verified end-to-end without breaking core memory behavior
- Authority boundary, path enforcement, v5 path surface, and UX help all demonstrated
- Pattern runtime remains deferred; NL phrases do not mutate memory

### S2D-M6 — Owner Memory UX Command Help + ID Friction Reduction

**Start HEAD:** `dafe7f2` — docs: defer memory pattern runtime wiring

**Behavior change:**

- `python main.py v4 memory help` — owner-readable Memory OS command help
- `python main.py v4 memory` (bare) and unknown subcommands show help
- teach/confirm/correct/supersede success outputs include `NEXT_STEP` + `COPY_CANDIDATE_ID` / `COPY_MEMORY_ID`
- working memory set/list/get outputs include session-only / not Memory OS JSONL / not MemoryRecord warnings
- v5 shell help notes explicit Memory OS path + v3-only show memory label

**Owner smoke (temp):** `%TEMP%\jarvis_s2d_m6_memory_help.jsonl` — memory help readable; teach shows COPY_CANDIDATE_ID; confirm shows COPY_MEMORY_ID; recall list + normal query `alpha` PASS after confirm; working memory set shows session-only warning; v5 help/labels clear.

**Tests:** 230/230 targeted PASS; Learning Brain 19/19 PASS.

**Next allowed:** **S2D-M7 — Hardening Re-demo**

**Not started:** bulk import; Project Memory OS; UI/menu; NL memory save; pattern runtime wiring; v5.0.0 tag; release acceptance

**ANTI_HARDCODE_REVIEW:** help + copy-ID UX only; no owner-facing fixed-truth answers added.

**OWNER_VISIBLE_PROOF:**

- Memory help documents --memory-os-path, teach/confirm/recall flow, working memory session-only, NL remember safety
- ID copy hints after teach/confirm without removing existing fields
- Working memory clearly not permanent owner memory
- v5 show memory remains v3-labeled

### S2D-M5 — Pattern Builder Runtime Decision

**Start HEAD:** `bbc72db` — feat: add explicit memory os path surface to v5 shell

**Decision:** **DEFER** MemoryPatternBuilder runtime wiring.

**Audit evidence:**

- `MemoryPatternBuilder` in `core/services/v4/memory_pattern_builder.py` — builds `PatternRecord` from confirmed `MemoryRecord` only
- `build_pattern_application` in `core/services/v4/semantic_intake.py` — gates suggest/route; blocks answer mode (`pattern_answer_mode_blocked_by_default`)
- **Not imported** by `text_cli.py`; **not called** by `_run_v4_pipeline`; **not wired** to v5 shell
- Pattern records are **not** MemoryRecord truth per S2D-M3 authority boundary

**Why deferred:** Pattern generalization before bulk/project memory and stronger UX gates risks fake intelligence; owner truth stays MemoryRecord-based.

**Future optional path:** explicit owner command only — `python main.py v4 memory pattern build --memory-os-path <path> --from <memory_id>...` in a separate authorized checkpoint (Option B).

**Forbidden shortcuts:** no auto pattern; no answer mode; no pattern as truth; no normal-query pattern application; no bulk-import dependency yet.

**Tests:** 176/176 targeted PASS; Learning Brain 19/19 PASS. Substrate tests prove builder/gate safe; runtime remains inactive.

**Next allowed:** **S2D-M6 — Owner Memory UX Command Help + ID Friction Reduction Plan**

**Not started:** pattern runtime wiring; bulk import; Project Memory OS; UI/menu; v5.0.0 tag; release acceptance

**ANTI_HARDCODE_REVIEW:** docs-only — no behavior changed

**OWNER_VISIBLE_PROOF:**

- Pattern builder exists as tested code only
- Owner runtime uses MemoryRecord recall (v4 CLI + v5 path config), not patterns
- Defer decision documented with future strict command requirements

### S2D-M4 — v5 Owner Shell Memory OS Path Surface

**Start HEAD:** `253f4f6` — `docs: define memory store authority boundary`

**Behavior change:**

- v5 shell session commands: `memory os path set <path>`, `memory os path show`, `memory os path clear`
- Session-only Memory OS path — not persisted globally; no hidden default path
- `process_v4_goal_text(..., memory_os_path=...)` only when owner configured path in session
- v5 `show memory` labeled: **Memory view: v3.5 runtime memory store.** — not v4 Memory OS JSONL
- When Memory OS path configured in session, show-memory includes hint with configured path
- No store migration; no sync; no unified browser; v4 CLI unchanged

**Owner smoke (temp):** `%TEMP%\jarvis_s2d_m4_v5_memory_os.jsonl` — v4 teach+confirm; v5 harness: path show (not configured) → set → normal query `alpha` (Confirmed memory suggestion + memory_id) → clear → normal query `alpha` (reflex-only, no recall) → show memory (v3.5 label); direct `python main.py v4 --memory-os-path ... alpha` still PASS; no hidden file created by path set alone.

**Tests:** 215/215 targeted PASS; Learning Brain 19/19 PASS.

**Next allowed:** **S2D-M5 — Pattern Builder Runtime Decision**

**Not started:** bulk import; Project Memory OS; UI/menu; store migration; v5.0.0 tag; release acceptance

**ANTI_HARDCODE_REVIEW:** path surface + labeling only; no owner-facing fixed-truth answers added.

**OWNER_VISIBLE_PROOF:**

- Default v5 shell has no Memory OS path
- Explicit set/show/clear session commands work
- Normal query recall uses v4 Memory OS only when path configured
- show memory clearly states v3.5 runtime store only
- v4 direct CLI unchanged

### S2D-M3 — Memory Store Authority Boundary Decision

**Start HEAD:** `b299354` — `fix: require memory os path for teach command`

**Scope:** Docs-only — no source/test changes; no migration; no unification; no bulk import.

**Authority decision:**

| Store / surface | Authority |
|-----------------|-----------|
| v4 Memory OS JSONL (`--memory-os-path`) | Owner-confirmed Memory OS truth |
| v3.5 MemoryService JSON (`--memory-path`) | Kernel runtime learning / harness / v5 preferences |
| Working memory | Temporary session-only — not truth |
| v5 show memory | v3 JSON only — must be labeled (S2D-M4) |

**Rules locked:** no hidden sync; no silent migration; bulk import blocked; vector/graph/RAG are evidence layers not truth stores.

**Doc:** `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md`

**P0 docs hardening:** **COMPLETE** (S2D-M2 code + S2D-M3 boundary doc)

**Next allowed:** **S2D-M4 — v5 Owner Shell Memory OS Path Surface**

**ANTI_HARDCODE_REVIEW:** not applicable — docs-only

**OWNER_VISIBLE_PROOF:**

- Parallel stores documented with explicit authority
- v3 legacy-active; v4 primary Memory OS truth; not unified
- Migration not started; bulk import not authorized

### S2D-M2 — Teach Path Persistence Enforcement

**Start HEAD:** `02fb61c` — `docs: plan memory os hardening before advanced ingestion`

**Behavior change:** `memory teach` without `--memory-os-path` → `Memory teach command error.` + `missing_required_flag:--memory-os-path`; no `candidate_id`; no observation/candidate; no file write.

**Explicit-path unchanged:** teach → confirm → recall list → normal-query gated recall with provenance.

**NL safety:** `Jarvis remember this rule` → clarification/reflex; no memory mutation.

**Owner smoke (temp):** `%TEMP%\jarvis_s2d_m2_teach_path.jsonl` — no-path blocked; with-path teach+confirm+recall+normal query PASS.

**Tests:** 248/248 targeted PASS; Learning Brain 19/19 PASS.

**Next allowed:** **S2D-M3 — Memory Store Authority Boundary Decision**

**ANTI_HARDCODE_REVIEW:** path gate only in `text_cli.py`; no phrase-table intelligence added.

**OWNER_VISIBLE_PROOF:**

- No-path teach fails before candidate creation
- With-path teach/confirm/recall/normal-query recall still work
- No hidden default persistence
- Bulk import / tag / release not started

### S2D-M1 — Memory OS Hardening / Smell Repair Plan

**Start HEAD:** `cecca44` — `docs: audit memory os maturity and runtime integration`

**Scope:** Planning only — no source/test changes; no tag/release; no bulk import; no Project Memory OS; no UI/menu.

**Hardening verdict:** Do not build advanced memory until P0 hardening (S2D-M2 + S2D-M3) complete.

**P0 plan:**

| Item | Checkpoint | Decision |
|------|------------|----------|
| Dual memory stores | S2D-M3 | Keep separate; document authority; label v5 surfaces |
| Teach without path | S2D-M2 | Hard error `missing_required_flag:--memory-os-path` |

**P1 plan:**

| Item | Checkpoint | Decision |
|------|------------|----------|
| v5 shell Memory OS path | S2D-M4 | Explicit config only; no hidden default |
| v5 show memory v3-only | S2D-M3 + S2D-M4 | Label clearly; defer unified browser |
| Pattern builder unwired | S2D-M5 | Defer (default) or explicit owner command |
| UX friction | S2D-M6 | memory help, last-id display before bulk |

**Roadmap:** Stage 2D S2D-M2..S2D-M7 in `docs/master/JARVIS_MASTER_ROADMAP.md`

**Hardening plan:** `docs/audits/JARVIS_MEMORY_OS_HARDENING_PLAN.md`

**Next allowed checkpoint:** **S2D-M2 — Teach Path Persistence Enforcement**

**Daily-use memory acceptance:** **WAITING_FOR_OWNER_DECISION**

**Release/tag:** **Blocked**

**ANTI_HARDCODE_REVIEW:** not applicable — docs-only checkpoint; no owner-facing Python intelligence files changed

**OWNER_VISIBLE_PROOF:**

- Stage 2D hardening sequence authorized with exact file budgets
- Bulk import blocked until P0 hardening + S2D-M7
- No v5.0.0 tag
- Targeted sanity tests recorded in §5

### S2D-M0 — Memory OS Master Maturity + Runtime Integration Audit

**Start HEAD:** `100464b` — `docs: record owner-style memory os validation`

**Scope:** Audit only — no source/test changes; no tag/release; no bulk import; no Project Memory OS; no UI/menu.

**Executive verdict:** Stage 2C Memory OS **core is connected and usable** through `python main.py v4` with explicit `--memory-os-path`. S2C-M9-F1 JSONL preservation repair holds (20/20). Not abandoned dead modules at the Memory OS core.

**P0 summary:**

| Risk | Detail |
|------|--------|
| Dual memory stores | v3.5 `MemoryService` JSON (runtime_cli, v5 views) parallel to v4 Memory OS JSONL — not unified |
| Teach without path | Creates in-memory candidate; no error unlike recall/management commands |

**P1 summary:** Pattern builder + pattern application gate exist but not runtime-wired; v5 chat shell has no `memory_os_path`; v5 `show memory` ≠ Memory OS; hex ID / multi-command UX friction; working memory cross-process confusion.

**Tests (S2D-M0 run):** core sanity 221/221; required extended 348/348; optional memory modules 205/205; Learning Brain eval 18/19 (1 docs-marker fail).

**Audit document:** `docs/audits/JARVIS_MEMORY_OS_MASTER_MATURITY_AUDIT.md`

**Recommended next:** **S2D-M1 — Memory OS Hardening / Smell Repair Plan**

**Daily-use memory acceptance:** **WAITING_FOR_OWNER_DECISION**

**Release/tag:** **Blocked**

**OWNER_VISIBLE_PROOF:**

- Runtime path verified: main.py → v4_cli_main → memory commands + normal-query recall + unified JSONL flush
- Core sanity 221/221 PASS; JSONL preservation 20/20 PASS
- No v5.0.0 tag created
- Bulk import not started

### POST-S2C-M9-F1 — Owner-Style Memory OS Usability Validation

**Start HEAD:** `ad39372` — `fix: preserve unified memory jsonl records during recall`

**Owner position:** no v5.0.0 tag; no release acceptance; no bulk import; no Project Memory OS; no UI/menu; practical user-style validation first.

**Validation paths (temp, outside repo):** `%TEMP%\jarvis_owner_style_memory_test.jsonl`, `%TEMP%\jarvis_owner_style_memory_export.json`

| Step | Flow | Result | Owner-style notes |
|------|------|--------|-------------------|
| 1 | Teach without `--memory-os-path` | **PARTIAL** | No path-required error; in-memory candidate created (`cand-919a59d212add19e`); not persisted to file — confusing vs recall/confirm path requirement |
| 2 | Save one memory (teach+confirm) | **PASS** | `mem-0792fa1929f9092f`; clear pending→confirmed messaging |
| 3 | Save 3 memories manually | **PASS** | 6 commands total; hex ID copy-paste required each time |
| 4 | Recall + normal query | **PASS** | List count 3; alpha/beta/gamma each matched correct memory with memory_id, confidence, use_policy, provenance |
| 5 | Correct + supersede beta | **PASS** | `mem-f9e51b0f1bf5041e` replaces `mem-c514a2e0bdb8cd6e`; old superseded |
| 6 | Audit / export / archive gamma | **PASS** | audit: 2 confirmed, 1 superseded, 1 archived; export to explicit path; recall count 2 after archive |
| 7 | Working memory | **PASS (mechanism) / UX gap** | Python API same-process OK; CLI `set`/`list` in separate invocations shows count 0 — session-only not obvious cross-process |
| 8 | NL safety phrases | **PASS** | No memory mutation; remember→clarification; delete→file-delete guard; forget/replace/learn→reflex_only |

**Ratings (1=poor, 5=excellent):**

| Area | Rating |
|------|--------|
| Save one memory | 3 |
| Recall memory | 4 |
| Normal-query memory use | 4 |
| Correct memory | 3 |
| Supersede memory | 3 |
| Audit / export / archive | 4 |
| Practical without developer help | 2 |
| Ready for bulk import | 2 |
| Ready for tag/release | 2 |

**What works well:** explicit-path persistence; teach→confirm safety gate; recall list readability; normal-query gated recall with provenance; correction/supersession/archive lifecycle; audit counts; export to explicit path; NL does not silently mutate memory.

**Painful / unclear:** `--memory-os-path` not enforced on teach (unlike management commands); hex `candidate_id`/`memory_id` copy-paste; 2 commands per memory save; 3 commands for correction (correct→supersede→verify); verbose developer fields (`S2B-M3`, `retrieval_score`, lifecycle jargon); no memory command help from top-level `v4` help; working memory CLI session boundary unclear; NL cannot save memory naturally.

**Must improve before bulk knowledge injection:** batch/bulk import (S2D); confirm-all or friendlier ID handling; owner-facing command help/menu; clearer path-required error on teach; optional UX simplification checkpoint before S2D-M0.

**Practical verdict:** Core Stage 2C Memory OS is **functionally usable** for disciplined owner CLI use. It is **not yet casual-owner friendly**. Bulk import and UI/menu correctly deferred.

**Recommendation:** **`ACCEPT_STAGE2C_DAILY_MEMORY_TECHNICAL_WITH_DEFERRED_ADVANCED_IMPORT`** — do **not** tag/release yet.

**Daily-use memory acceptance:** **WAITING_FOR_OWNER_DECISION**

**Sanity tests:** memory_os_jsonl_preservation 20/20; memory_management_commands 57/57; normal_query_memory_recall 44/44; memory_supersession_flow 51/51; memory_correction_candidate 49/49; combined **221/221 PASS**; Learning Brain eval **19/19 PASS**

**Files changed:** `PROJECT_STATUS.md` only | **New files:** 0

### S2C-M9-F1 — Unified Memory JSONL Preservation Repair

**Start HEAD:** `6df1ec3` — `docs: record stage 2c daily memory demo`

**Root cause:** `_run_v4_pipeline` loads Memory OS via `_try_render_normal_query_memory_recall`, then `record_pipeline_observation` → `MemoryObservationStore.flush()` wrote observations/candidates only, **overwriting unified JSONL without `memory_record` rows**.

**Fix summary:** `record_pipeline_observation` now calls existing `_flush_memory_os_jsonl` (observations + candidates + memory records) when a Memory OS path is active; `_run_v4_pipeline` passes `memory_os_path` into observation-store resolution.

**JSONL preservation proof:** after normal query with `--memory-os-path`, JSONL retains `memory_record` rows (`MEMORY_ROWS_AFTER_NQ1=1` in re-demo); observation and teaching_candidate rows also preserved.

**Re-demo paths (temp, outside repo):** `%TEMP%\jarvis_memory_os_s2c_m9_fix_demo.jsonl`, `%TEMP%\jarvis_memory_os_s2c_m9_fix_export.json`

| Step | Flow | Result | Evidence |
|------|------|--------|----------|
| 1 | Teach + confirm | **PASS** | `mem-ce1948c3c4122e7c` confirmed |
| 2 | Normal query gated recall | **PASS** | recall rendered; JSONL retains `memory_record` row |
| 3 | Correction after normal query | **PASS** | correction candidate created; no `memory_not_found` |
| 4 | Supersession after normal query | **PASS** | `mem-b565341a2a0ed628` confirmed; old superseded |
| 5 | Recall list | **PASS** | count 1; corrected summary |
| 6 | Normal query before archive | **PASS** | uses new memory |
| 7 | Audit / export | **PASS** | counts + explicit export path |
| 8 | Archive | **PASS** | lifecycle archived; not deleted |
| 9 | Normal query after archive | **PASS** | no archived memory recall |
| 10 | No-path `alpha` | **PASS** | reflex_only; no memory recall |

**Stage 2C technical demo (post-repair):** **PASS**

**Daily-use memory acceptance:** **WAITING_FOR_OWNER_DECISION**

**Next required action:** **OWNER_DECISION_REQUIRED** — `ACCEPT_STAGE2C_DAILY_MEMORY_TECHNICAL` or `REQUEST_STAGE2C_FIX_REQUIRED`

**OWNER_VISIBLE_PROOF:**

- Normal query recall no longer drops `memory_record` rows
- Correction after normal query succeeds
- Supersession after normal query succeeds
- Management inspect/audit/export/archive after normal query succeeds
- No-path behavior unchanged
- Source/test changes limited to repair scope

**Known future deferred work:** bulk memory/rule import; project memory OS; UI/menu; release/tag blocked until owner accepts

### S2C-M9 — Daily Memory Owner-Visible Demo (initial run — FAIL)

**Demo paths (temp, outside repo):** `%TEMP%\jarvis_memory_os_s2c_m9_demo.jsonl`, `%TEMP%\jarvis_memory_os_s2c_m9_export.json`

**Note:** teach used `--policy may_suggest` so gated normal-query recall can surface suggestion-level evidence (default `needs_confirmation` correctly blocks answer-mode recall).

| Step | Flow | Result | Evidence |
|------|------|--------|----------|
| 1 | No-path `demo alpha` | **PASS** | Learned: false; reflex_only; no memory recall |
| 2 | Teach + explicit path | **PASS** | `cand-438dc531441ce1c4`; pending; no MemoryRecord |
| 3 | Confirm | **PASS** | `mem-ce1948c3c4122e7c`; lifecycle confirmed |
| 4 | Cross-process recall | **PASS** | list count 1; detail shows provenance; raw_content withheld |
| 5 | Normal query gated recall | **PASS (functional) / FAIL (persistence)** | recall rendered with memory_id/score; **JSONL lost memory_record rows after observation flush** |
| 6 | Correction candidate | **FAIL** | `memory_not_found` after step 5 corruption |
| 7 | Supersession | **FAIL** | cascade; no correction candidate |
| 8 | Working memory | **PASS** | service snapshot 1→0; NL session phrase reflex_only |
| 9 | Management inspect/audit/export/archive | **PARTIAL/FAIL** | audit/export OK; inspect/archive failed (no active memory after corruption) |
| 10 | Verified routes | **PASS** | hello reflex_only; capability registry; status PROJECT_STATUS-backed |
| 11 | NL safety phrases | **PASS** | no memory teach/correct/supersede/archive/delete from casual input |

**Stage 2C technical demo:** **FAIL**

**Daily-use memory acceptance:** **NOT ACCEPTED**

**Recommended owner decision:** **`REQUEST_STAGE2C_FIX_REQUIRED`**

**Root cause (repository evidence):** `_run_v4_pipeline` calls `_try_render_normal_query_memory_recall` (loads Memory OS path into pipeline globals), then `record_pipeline_observation` → `MemoryObservationStore.flush()` writes observations/candidates only via `_flush` in observation store, **overwriting unified JSONL without memory rows**.

**OWNER_VISIBLE_PROOF (partial — demo failed mid-chain):**

- Explicit path teach/confirm/recall works before normal query
- Gated normal-query recall renders confirmed memory with provenance when `--policy may_suggest`
- Normal query **breaks subsequent persisted memory commands** (demo blocker)
- Working memory temporary/non-persistent; NL session phrases do not auto-capture
- Verified routes unchanged; NL forget/delete do not manage memory

**Known future deferred work:** bulk memory/rule import; project memory OS; UI/menu; release/tag blocked until owner accepts after fix

### S2C-M8 — Memory Management and Audit Commands

**CLI syntax (strict, explicit path required):**

```bash
python main.py v4 memory inspect --memory-os-path <path> --id <memory_id>
python main.py v4 memory candidates --memory-os-path <path> --list
python main.py v4 memory candidates --memory-os-path <path> --id <candidate_id>
python main.py v4 memory audit --memory-os-path <path>
python main.py v4 memory export --memory-os-path <path> --output-path <explicit_export_path>
python main.py v4 memory archive --memory-os-path <path> --id <memory_id> --reason "owner archive reason"
```

**Boundary:** read commands do not create truth; archive marks inactive/archived (not deleted); raw_content withheld; no NL management.

**Known remaining gap:** daily memory demo pending **S2C-M9**

**OWNER_VISIBLE_PROOF:**

- memory inspect shows lifecycle/provenance/use_policy/confidence
- candidates list shows pending candidates without treating them as truth
- audit shows counts/lifecycle summary
- export writes only explicit output path
- archive marks memory inactive without deletion
- archived memory excluded from recall/retrieval/normal-query recall
- natural-language forget/delete does not manage memory

### S2C-M7 — Working Memory / Active Session State

**Service:** `WorkingMemoryService` in `core/services/v4/working_memory_service.py`

**CLI syntax (strict, same-process only):**

```bash
python main.py v4 working memory set --key active_task --value "active task alpha"
python main.py v4 working memory list
python main.py v4 working memory get --key active_task
python main.py v4 working memory clear --key active_task
python main.py v4 working memory clear --all
```

**Optional:** `--turns <N>` on set for session turn TTL.

**Boundary:** temporary/session-only; not persisted; not confirmed long-term memory; no teach/confirm/supersede; no NL capture.

**Known remaining gaps:**

- Memory management commands not implemented until **S2C-M8**
- Daily memory demo pending **S2C-M9**

**OWNER_VISIBLE_PROOF:**

- Working memory stores temporary session context
- Working memory can be listed/snapshotted/cleared
- Working memory is not persisted
- Working memory does not create confirmed memory
- Existing confirmed-memory recall still works
- Natural-language session phrases do not auto-capture

**Owner smokes (2026-06-13):**

| Smoke | Result |
|-------|--------|
| `working memory set` (separate process) | PASS — item stored; `temporary/session-only: yes`; `Persisted: no` |
| `working memory list` (separate process) | PASS — count 0 (proves no cross-process persistence) |
| Service inline smoke | PASS — `wm-…` item_id; snapshot 1→0 after clear_all |
| `remember this for this session` | PASS — reflex_only; Learned: false; no working memory capture |
| `hello jarvis` | PASS — Learned: false; reflex_only |
| `what is your status` | PASS — status facts route unchanged |
| Memory OS chain (M1–M6) | PASS — covered by targeted regression 748/748 |

**Note:** CLI working memory is same-process only; separate `python main.py` invocations do not share in-memory state (by design).

### S2C-M6 — Conflict and Supersession Owner Flow

**CLI syntax (exact):**

```bash
python main.py v4 memory supersede --memory-os-path <explicit_owner_path> --old <old_memory_id> --candidate <candidate_id> --note "owner approved supersession alpha"
```

**Alternative:** `--reason` instead of `--note`.

**Full chain:**

```bash
python main.py v4 memory teach --memory-os-path <path> --type semantic --summary "original summary alpha" --statement "owner statement alpha"
python main.py v4 memory confirm --memory-os-path <path> --candidate <teach_candidate_id> --note "owner confirmed alpha"
python main.py v4 memory correct --memory-os-path <path> --memory <old_memory_id> --summary "corrected summary alpha" --statement "owner correction alpha" --policy may_suggest
python main.py v4 memory supersede --memory-os-path <path> --old <old_memory_id> --candidate <correction_candidate_id> --note "owner approved supersession alpha"
python main.py v4 memory recall --memory-os-path <path> --list
python main.py v4 --memory-os-path <path> "alpha"
```

**Behavior:** old memory → `superseded` (not deleted); new memory → `confirmed`; lineage via `supersedes_memory_id` / `superseded_by_memory_id`; recall list excludes old; retrieval index excludes old; normal query uses new memory when application gate allows (e.g. `may_suggest` on correction candidate).

**Recall --id on superseded memory:** blocked as inactive (`memory_not_found`).

**Known remaining gaps:**

- Working memory not implemented until **S2C-M7**
- Memory management commands not implemented until **S2C-M8**
- Daily memory demo pending **S2C-M9**

**OWNER_VISIBLE_PROOF:**

- Explicit `memory supersede` marks old memory superseded
- New memory becomes confirmed through MemoryConfirmationService
- Old memory excluded from active recall/retrieval
- Normal query uses new memory after supersession (when use_policy passes gate)
- Non-command replacement-like text does not supersede
- No deletion; lineage preserved

**Owner smokes (2026-06-13):**

```bash
set MEMORY_OS_TEST_PATH=%TEMP%\jarvis_memory_os_supersession_test.jsonl
python main.py v4 memory teach --memory-os-path %MEMORY_OS_TEST_PATH% --type semantic --summary "original summary alpha" --statement "owner statement alpha" --policy may_suggest
python main.py v4 memory confirm --memory-os-path %MEMORY_OS_TEST_PATH% --candidate <id> --note "owner confirmed alpha"
python main.py v4 memory correct --memory-os-path %MEMORY_OS_TEST_PATH% --memory <old_id> --summary "corrected summary alpha" --statement "owner correction alpha" --policy may_suggest
python main.py v4 memory supersede --memory-os-path %MEMORY_OS_TEST_PATH% --old <old_id> --candidate <correction_id> --note "owner approved supersession alpha"
python main.py v4 memory recall --memory-os-path %MEMORY_OS_TEST_PATH% --list
python main.py v4 --memory-os-path %MEMORY_OS_TEST_PATH% "alpha"
python main.py v4 "replace this"
python main.py v4 "yes correct it"
python main.py v4 "haan isko badal do"
python main.py v4 "hello jarvis"
python main.py v4 "tum kya kar sakte ho"
python main.py v4 "what is your status"
```

### S2C-M5 — Correction to Candidate Loop

**CLI syntax (exact):**

```bash
python main.py v4 memory correct --memory-os-path <explicit_owner_path> --memory <memory_id> --summary "corrected summary alpha" --statement "owner correction alpha"
python main.py v4 memory correct --memory-os-path <explicit_owner_path> --summary "corrected summary" --statement "owner correction"
```

**Optional:** `--policy needs_confirmation|may_suggest|may_route` (default `needs_confirmation`; `may_answer` rejected)

**Behavior:** creates pending `TeachingCandidate` only; target memory unchanged; no `MemoryRecord` creation; no supersession (S2C-M6); normal query recall still uses old memory until supersession.

**Target linkage:** stored in candidate `limitations` as `correction_target_memory_id:<id>` (schema has no linked_memory_ids on TeachingCandidate).

**Not changed:** informal correction phrases; normal query behavior; verified identity/capability/status routes.

**Known remaining gaps:**

- Supersession wired in **S2C-M6**
- Working memory not implemented until **S2C-M7**
- Memory management commands not implemented until **S2C-M8**
- Daily memory demo pending **S2C-M9**

**OWNER_VISIBLE_PROOF:**

- Explicit `memory correct` creates pending correction candidate
- Old memory remains unchanged (`content_summary` unchanged on recall)
- Correction does not answer; supersession deferred to S2C-M6
- Normal query still uses old confirmed memory until supersession
- Non-command correction-like text does not create candidate

**Owner smokes (2026-06-13):**

```bash
set MEMORY_OS_TEST_PATH=%TEMP%\jarvis_memory_os_correction_test.jsonl
python main.py v4 memory teach --memory-os-path %MEMORY_OS_TEST_PATH% --type semantic --summary "original summary alpha" --statement "owner statement alpha" --policy may_suggest
python main.py v4 memory confirm --memory-os-path %MEMORY_OS_TEST_PATH% --candidate <id> --note "owner confirmed alpha"
python main.py v4 memory correct --memory-os-path %MEMORY_OS_TEST_PATH% --memory <memory_id> --summary "corrected summary alpha" --statement "owner correction alpha"
python main.py v4 memory recall --memory-os-path %MEMORY_OS_TEST_PATH% --id <memory_id>
python main.py v4 --memory-os-path %MEMORY_OS_TEST_PATH% "alpha"
python main.py v4 "that is wrong"
python main.py v4 "actually corrected summary alpha"
python main.py v4 "remember you are a artificial inteligent model"
python main.py v4 "hello jarvis"
python main.py v4 "tum kya kar sakte ho"
python main.py v4 "what is your status"
```

### S2C-M4 — Normal Query to Gated Memory Recall

**CLI syntax (exact):**

```bash
python main.py v4 --memory-os-path <explicit_owner_path> "alpha"
python main.py v4 --memory-os-path <explicit_owner_path> "what do you know about alpha"
```

**No path:** normal query behavior unchanged — no memory recall.

**Pipeline:** explicit path load → confirmed memories → retrieval index → application gate → renderer.

**Output fields:** memory_id, memory_type, content_summary, confidence, use_policy, provenance source_type, application_mode, retrieval_score, retrieval_rank, retrieval_reasons; owner-confirmed; provider/local model authority: no; raw_content not exposed.

**Route priority:** identity/capability/status queries remain registry/state/PROJECT_STATUS-backed.

**Known remaining gaps:**

- Supersession wired in **S2C-M6**
- Working memory not implemented until **S2C-M7**
- Memory management commands not implemented until **S2C-M8**
- Daily memory demo pending **S2C-M9**

**OWNER_VISIBLE_PROOF:**

- Without `--memory-os-path`, normal query does not recall memory
- With `--memory-os-path`, normal query can recall confirmed memory through retrieval + application gate
- Output cites memory_id/provenance/confidence/use_policy
- Candidates/observations/rejected/superseded blocked
- Verified capability/status/identity still work

**Owner smokes (2026-06-13):**

```bash
set MEMORY_OS_TEST_PATH=%TEMP%\jarvis_memory_os_normal_recall_test.jsonl
python main.py v4 memory teach --memory-os-path %MEMORY_OS_TEST_PATH% --type semantic --summary "memory summary alpha" --statement "owner statement alpha" --policy may_suggest
python main.py v4 memory confirm --memory-os-path %MEMORY_OS_TEST_PATH% --candidate <id> --note "owner confirmed alpha"
python main.py v4 "alpha"
python main.py v4 --memory-os-path %MEMORY_OS_TEST_PATH% "alpha"
python main.py v4 "remember you are a artificial inteligent model"
python main.py v4 "hello jarvis"
python main.py v4 "tum kya kar sakte ho"
python main.py v4 "what is your status"
```

### S2C-M3 — Confirmed Memory Retrieval Index

**Service:** `ConfirmedMemoryRetrievalIndex` in `core/services/v4/memory_retrieval_index.py`

**Ranking signals (deterministic):** memory_type match boost; content_summary lexical token overlap; confidence rank; provenance recency; owner_confirmation source boost; stable tie-breaker by memory_id.

**Excluded:** observations; teaching candidates; unconfirmed; rejected/superseded/archived/expired; blocked/approval_required use_policy; baseline_reflex-only; provider_teacher-only; local_model_suggestion-only advisory records.

**Result fields:** memory_id, score, rank, memory_type, use_policy, confidence, lifecycle_state, content_summary, provenance_source_type, reasons (includes `retrieval_candidate_not_answer`).

**Not changed:** normal-query recall; shell wiring; answer generation; hidden persistence.

**Known remaining gaps (historical S2C-M3 checkpoint; see current checkpoint for live gaps):**

- Supersession owner flow not implemented until **S2C-M6**
- Working memory not implemented until **S2C-M7**
- Memory management commands not implemented until **S2C-M8**
- Daily memory demo pending **S2C-M9**

**OWNER_VISIBLE_PROOF:**

- Confirmed memories can be retrieved/ranked as candidates with memory_id/provenance/confidence/use_policy
- Unconfirmed/rejected/superseded/reflex/advisory-only records excluded
- Index does not answer; normal shell behavior unchanged

**Owner smokes (2026-06-13):**

```bash
python main.py v4 "hello jarvis"                                   # Learned: false; no retrieval
python main.py v4 "remember you are a artificial inteligent model" # reflex-only; no retrieval
python main.py v4 "tum kya kar sakte ho"                           # capability registry
python main.py v4 "what is your status"                            # PROJECT_STATUS facts
```

### S2C-M2 — Explicit Memory Recall Command Surface

**CLI syntax (exact):**

```bash
python main.py v4 memory recall --memory-os-path <explicit_owner_path> --list
python main.py v4 memory recall --memory-os-path <explicit_owner_path> --id <memory_id>
python main.py v4 memory recall --memory-os-path <explicit_owner_path> --type <memory_type>
```

**No path:** recall blocked with `missing_required_flag:--memory-os-path` — no default path; no semantic pipeline fallback.

**Output fields:** `memory_id`, `memory_type`, `lifecycle_state`, `use_policy`, `confidence`, `content_summary`, `provenance_source_type`, `provenance_created_by` (detail view), `source_candidate_id` / `source_observation_id` when lineage available; `raw_content: withheld`.

**Excluded from active recall:** teaching candidates, observations, rejected, superseded, archived, expired memories.

**Not changed:** normal-query recall; retrieval index; memory answer behavior; blank-brain shell; verified capability/status/identity routes.

**Owner smokes (2026-06-13):**

```bash
set MEMORY_OS_TEST_PATH=%TEMP%\jarvis_memory_os_recall_test.jsonl
python main.py v4 memory teach --memory-os-path %MEMORY_OS_TEST_PATH% --type semantic --summary "memory summary A" --statement "owner statement A"
python main.py v4 memory confirm --memory-os-path %MEMORY_OS_TEST_PATH% --candidate <candidate_id> --note "owner confirmed"
python main.py v4 memory recall --memory-os-path %MEMORY_OS_TEST_PATH% --list
python main.py v4 memory recall --memory-os-path %MEMORY_OS_TEST_PATH% --id <memory_id>

# No-path recall blocked
python main.py v4 memory recall --list   # -> missing_required_flag:--memory-os-path

# Safety unchanged — no recall from casual input
python main.py v4 "what did I teach you?"
python main.py v4 "remember you are a artificial inteligent model"
python main.py v4 "hello jarvis"
python main.py v4 "tum kya kar sakte ho"
python main.py v4 "what is your status"
```

**Known remaining gaps (historical S2C-M2 checkpoint; see current checkpoint for live gaps):**

- Supersession owner flow not implemented until **S2C-M6**
- Working memory not implemented until **S2C-M7**
- Memory management commands not implemented until **S2C-M8**
- Daily memory demo pending **S2C-M9**

**OWNER_VISIBLE_PROOF:**

- Owner can run `memory recall --list` with explicit path and see confirmed memories with provenance/confidence/use_policy
- Owner can run `memory recall --id` with explicit path for one confirmed memory
- Candidates/observations are not recalled as confirmed truth
- Normal casual query does not trigger recall

### S2C-M1 — Safe Persistent Memory Store Config

**CLI syntax (exact):**

```bash
python main.py v4 memory teach --memory-os-path <explicit_owner_path> --type semantic --summary "memory summary A" --statement "owner statement A"
python main.py v4 memory confirm --memory-os-path <explicit_owner_path> --candidate <candidate_id> --note "owner confirmed"
python main.py v4 memory reject --memory-os-path <explicit_owner_path> --candidate <candidate_id> --reason "not now"
```

**No path (default):** in-memory only; separate process confirm → `candidate_not_found`.

**With explicit path:** teach persists observation + candidate; later process confirm/reject reloads from same path; confirmed MemoryRecord reloads via unified JSONL.

**Not changed:** blank-brain shell; no memory answer/recall; verified capability/status/identity routes.

**Owner smokes (2026-06-13):**

```bash
# No path — cross-process confirm fails as expected
python main.py v4 memory teach --type semantic --summary "memory summary A" --statement "owner statement A"
python main.py v4 memory confirm --candidate <id>   # -> candidate_not_found

# Explicit path — cross-process confirm succeeds
python main.py v4 memory teach --memory-os-path %TEMP%\jarvis_memory_os_test.jsonl --type semantic --summary "memory summary A" --statement "owner statement A"
python main.py v4 memory confirm --memory-os-path %TEMP%\jarvis_memory_os_test.jsonl --candidate <id> --note "owner confirmed"

# Safety unchanged
python main.py v4 "remember you are a artificial inteligent model"  # reflex-only
python main.py v4 "hello jarvis"                                   # Learned: false
python main.py v4 "tum kya kar sakte ho"                           # capability registry
python main.py v4 "what is your status"                            # PROJECT_STATUS facts
```

**Runtime behavior changed:** **No** — docs/status only.

**What changed:**

- `docs/master/JARVIS_MASTER_ROADMAP.md` now authorizes Stage 2C — Daily Memory Use Wiring
- Nine gap-ledger items mapped to S2C-M1..S2C-M9 with exact file budgets
- Stage 2C test policy recorded
- Architecture audit recorded below

**Owner smokes unchanged (2026-06-13):**

```bash
python main.py v4 "hello jarvis"
# -> Unlearned reflex-only; Learned: false

python main.py v4 "tum kya kar sakte ho"
# -> Capability summary from registry records

python main.py v4 "what is your status"
# -> Status summary from PROJECT_STATUS.md (UTF-8 console on Windows)
```

### S2C-M0 — Memory OS Completion Architecture Audit

| Gap | Existing repo evidence | Missing capability | Checkpoint | Likely files | Risks |
|-----|----------------------|-------------------|------------|--------------|-------|
| 1 Safe persistent store | `MemoryObservationStore` / `MemoryConfirmationService` optional `jsonl_path`, `flush()`, `load()`; teach/confirm flush when path injected; `configure_pipeline_observation_store()` | No owner CLI seam for Memory OS path; `load()` not on init; separate observation vs confirmation paths; no cross-process reload | S2C-M1 | `text_cli.py`, stores (if needed), `test_v4_memory_persistence_config.py` | Accidental default persistence; split-store inconsistency |
| 2 Explicit recall | `memory recall --memory-os-path`; list/read confirmed MemoryRecord | No normal-query recall | S2C-M4 | `semantic_intake.py`, `response_composer.py`, `test_v4_normal_query_memory_recall.py` | Unconfirmed memory answering; phrase-table matching |
| 3 Retrieval index | `ConfirmedMemoryRetrievalIndex`; deterministic ranking over caller-supplied confirmed records | No normal-query shell wiring | S2C-M4 | `semantic_intake.py`, `response_composer.py`, `text_cli.py`, `test_v4_normal_query_memory_recall.py` | Slipping into embeddings/RAG/phrase tables |
| 4 Normal query recall | `python main.py v4 --memory-os-path <path> "<query>"`; retrieval index + application gate | Supersession/working-memory not wired | S2C-M6..M8 | `text_cli.py`, `semantic_intake.py`, tests | Unconfirmed memory answering; phrase-table matching |
| 5 Correction loop | `python main.py v4 memory correct --memory-os-path <path> ...` | Supersession wired in S2C-M6 | S2C-M6 | `text_cli.py`, `test_v4_memory_correction_candidate.py` | Auto-correction from casual input |
| 6 Supersession | `python main.py v4 memory supersede --memory-os-path <path> --old <id> --candidate <id> --note ...` | Working memory/management not wired | S2C-M7..M8 | `text_cli.py`, `test_v4_memory_supersession_flow.py` | Silent supersession; lineage loss |
| 7 Working memory | `python main.py v4 working memory set/list/get/clear ...` | Management/audit not wired | S2C-M8 | `working_memory_service.py`, `test_v4_working_memory_service.py` | Temp context promoted to long-term truth |
| 8 Management commands | `python main.py v4 memory inspect/candidates/audit/export/archive ...` | Daily demo not wired | S2C-M9 | `memory_management_service.py`, `test_v4_memory_management_commands.py` | Silent deletion; unapproved export |
| 9 Daily memory demo | End-to-end demo recorded 2026-06-13 | **Technical demo FAIL** — normal-query flush drops memory rows | Owner fix + re-demo | `PROJECT_STATUS.md` only | Premature daily-use acceptance claim |

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark full owner release accepted or tagged without explicit authorization.
