# JARVIS Memory OS Master Maturity + Runtime Integration Audit

**Checkpoint:** S2D-M0  
**Date:** 2026-06-13  
**Start HEAD:** `100464b` — `docs: record owner-style memory os validation`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Audit type:** Evidence-based read-only audit (no source/test changes)  
**Owner constraints honored:** no tag/release, no bulk import, no Project Memory OS, no UI/menu implementation

---

## 1. Executive Verdict

**Stage 2C Memory OS core mechanisms are connected, exercised, and usable through the v4 CLI when the owner supplies an explicit `--memory-os-path`.** The teach → confirm → recall → normal-query recall → correct → supersede → audit/export/archive chain is runtime-wired in `main.py` → `v4_cli_main` → service layer, not test-only fiction. The S2C-M9-F1 JSONL preservation repair is verified by this audit's sanity runs.

**The system is not a pile of disconnected dead modules at the Memory OS core.** Observation store, confirmation service, retrieval index, management service, working memory service, and text CLI command surfaces import and call each other on live paths. Unified JSONL flush/load is centralized in `text_cli._flush_memory_os_jsonl` / `_load_memory_os_jsonl`.

**However, the stack is not yet a unified JARVIS-level Memory OS.** Parallel memory systems coexist (v3.5 `MemoryService` JSON store vs v4 Memory OS JSONL). Pattern generalization (`MemoryPatternBuilder` + pattern application gate) is built and tested but **not runtime-wired** to CLI or normal queries. v5 owner shell delegates to `process_v4_goal_text` **without** `memory_os_path`. Owner UX remains command-heavy with known asymmetries (teach without path silently uses in-memory store).

**Recommendation:** Accept that Stage 2C **technical mechanisms** are substantively connected; defer daily-use/release acceptance to owner; **do not** start bulk import or Project Memory until S2D-M1 hardening addresses P0/P1 smells documented below.

---

## 2. Current Accepted / Non-Accepted Status

| Status | Value | Evidence |
|--------|-------|----------|
| Stage 2A Memory OS substrate | **Technically accepted** (owner 2026-06-13) | `PROJECT_STATUS.md` §4 |
| Stage 2B daily assistant repair | **Technically complete** | `PROJECT_STATUS.md` §3 |
| Stage 2C mechanisms S2C-M1..M8 | **Complete (mechanism)** | Roadmap + code + tests |
| S2C-M9-F1 JSONL repair | **Complete / re-demo PASS** | `ad39372`, `test_v4_memory_os_jsonl_preservation` 20/20 |
| Owner-style validation | **Complete (core flows PASS)** | `100464b`, `PROJECT_STATUS.md` §8 |
| Daily-use memory acceptance | **WAITING_FOR_OWNER_DECISION** | Not release-tagged |
| Owner release acceptance | **Pending** | `PROJECT_STATUS.md` |
| v5.0.0 tag | **Blocked / not created** | `git tag -l v5.0.0` empty |
| Bulk import | **Not started (deferred)** | Owner directive |
| Project Memory OS | **Not started (deferred)** | Owner directive |
| UI/menu | **Not started (deferred)** | Owner directive |

---

## 3. Repo Evidence Map

### 3.1 Core Memory OS (v4) — Runtime-Active

| Component | Path | Purpose (code) | Imported by | Calls | Runtime reachable | Tests | Persistence | Memory OS role |
|-----------|------|----------------|-------------|-------|-------------------|-------|-------------|----------------|
| Memory observation store | `core/services/v4/memory_observation_store.py` | Record observations + teaching candidates; optional JSONL | `text_cli.py`, `memory_confirmation_service.py`, tests | S2-M1 contracts | **yes** — pipeline + CLI teach/correct | `test_v4_memory_observation_store` (30) | yes (optional JSONL) | observation, candidate |
| Memory confirmation service | `core/services/v4/memory_confirmation_service.py` | Promote/reject/supersede candidates → MemoryRecord | `text_cli.py`, `memory_management_service.py`, `memory_pattern_builder.py`, tests | `MemoryObservationStore` | **yes** — confirm/reject/supersede CLI | `test_v4_memory_confirmation_service` (35), surface tests | yes (unified JSONL via text_cli flush) | confirmation, supersession |
| Confirmed memory retrieval index | `core/services/v4/memory_retrieval_index.py` | Deterministic ranking over confirmed MemoryRecord | `semantic_intake.py`, `text_cli.py`, `memory_management_service.py`, tests | caller-supplied records | **yes** — normal-query recall path | `test_v4_memory_retrieval_index` (40) | no (read-only index) | retrieval, recall |
| Memory management service | `core/services/v4/memory_management_service.py` | Inspect/audit/export/archive | `text_cli.py` only (+ tests) | observation + confirmation stores | **yes** — management CLI | `test_v4_memory_management_commands` (57) | yes (via store flush) | management/audit |
| Working memory service | `core/services/v4/working_memory_service.py` | Session-scoped temporary context | `text_cli.py`, tests | none (isolated) | **yes** — `working memory` CLI; **partial** — not in v5 shell | `test_v4_working_memory_service` (48) | **no** (by design) | working memory |
| Memory organization contracts | `core/contracts/v4/memory_organization.py` | Taxonomy, validators, lifecycle | All v4 memory modules | — | **yes** | `test_v4_memory_organization_contracts` (25) | schema only | all layers |
| Semantic intake gates | `core/services/v4/semantic_intake.py` | Application gates, normal-query recall context builder | `text_cli.py`, `response_composer.py`, tests | retrieval index, contracts | **yes** — normal-query recall | `test_v4_normal_query_memory_recall` (44), pattern/confirmed app tests | no | recall, retrieval, pattern gate (service) |
| Response composer | `core/services/v4/response_composer.py` | Render recall/application payloads | `text_cli.py`, tests | semantic_intake contexts | **yes** — normal-query recall render | multiple v4 tests | no | recall rendering |
| v4 text CLI | `core/services/v4/text_cli.py` | CLI + pipeline orchestration | `main.py`, `v5/chat_shell.py`, tests | all above | **yes** — primary runtime entry | `test_v4_text_cli` (40) + memory command tests | unified JSONL helpers | all CLI roles |
| Main launcher | `main.py` | Routes `v4` → `v4_cli_main` | — | `text_cli.v4_cli_main` | **yes** | indirect via text_cli tests | — | launcher |

### 3.2 Built but Not Runtime-Wired to Owner Paths

| Component | Path | Purpose | Imported by | Runtime reachable | Tests | Classification |
|-----------|------|---------|-------------|-------------------|-------|----------------|
| Memory pattern builder | `core/services/v4/memory_pattern_builder.py` | Build PatternRecord from confirmed memory | **tests only** (+ reflex purity import check) | **no** — no CLI, no pipeline call | `test_v4_memory_pattern_builder` | **service exists, runtime integration not wired** |
| Pattern application gate | `semantic_intake.build_pattern_application` | Gate PatternRecord for suggest/route | **tests + response_composer render only** | **no** — not called from `_run_v4_pipeline` or goal intake | `test_v4_pattern_application_gate` | **service exists, runtime integration not wired** |
| Confirmed memory application render | `response_composer.render_confirmed_memory_application` | Render explicit application payload | tests + internal via normal-query path uses `build_confirmed_memory_application` internally | **partial** — used inside recall context builder, not standalone owner command | `test_v4_confirmed_memory_application` | wired internally for S2C-M4 |

### 3.3 Planning / Bridge Layer (Active, Separate from Memory OS CLI)

| Component | Path | Purpose | Runtime | Memory OS role |
|-----------|------|---------|---------|----------------|
| Memory reasoning | `core/services/v4/memory_reasoning.py` | Plan memory need for v4 bridge | **yes** via `planning_service.py` | planning signal only; uses v3 memory fixtures in tests |
| Memory need classifier | `core/services/v4/memory_need_classifier.py` | Classify memory need | via memory_reasoning | planning |
| Memory conflict | `core/services/v4/memory_conflict.py` | Conflict assessment | via memory_reasoning | conflict signal (planning) |
| Baseline intent resolver | `core/services/v4/baseline_intent_resolver.py` | Structural reflex/routing | **yes** — semantic_intake, response_composer, text_cli | identity/status routing guard |
| Goal intake analyzer | `core/services/v4/goal_intake_analyzer.py` | Normalize/analyze goals | **yes** — goal_intake, semantic_intake | intake |

### 3.4 v3.5 Kernel Memory Stack (Legacy-Active, Parallel)

| Component | Path | Purpose | Imported by | Runtime | Relation to Memory OS |
|-----------|------|---------|-------------|---------|----------------------|
| MemoryService | `core/services/memory.py` | v3.5 JSON memory store | `runtime_cli`, `runtime_outcome_harness`, v4 learning adapter, v5 preference/browser, many harnesses | **yes** — default `run-goal` / v5 views | **Separate store**; not Memory OS JSONL |
| Memory pipeline/query/context | `core/services/memory_*.py` | Retrieval pipeline for v3 memory | runtime services, recall services | **yes** | Parallel to v4 Memory OS |
| Semantic recall | `core/services/semantic_recall.py` | v3 semantic recall boundary | tests + project_state_recall path | **partial** — not v4 Memory OS | legacy-active |

### 3.5 v5 Integration (Partial)

| Component | Path | Purpose | Memory OS integration |
|-----------|------|---------|----------------------|
| Chat shell | `core/services/v5/chat_shell.py` | Owner NL shell | Calls `process_v4_goal_text` **without** `memory_os_path`; no Memory OS path config |
| Memory browser view | `core/services/v5/memory_browser_view.py` | v5 memory inspection | Reads **v3.5 MemoryService JSON**, not v4 Memory OS JSONL |
| CLI render memory | `core/services/v5/cli_render.py` | `show memory` view | v3.5 memory path only |

---

## 4. Runtime Wiring Map

### 4.1 Entry Points

```
main.py
├── (default) → v5 chat_shell OR runtime_cli
├── v4 → text_cli.v4_cli_main
└── v5 → v5 cli_surface (dashboard views; separate from Memory OS JSONL)
```

### 4.2 Memory Command Paths (Fully Wired)

| Path | Files / Functions | Status |
|------|-------------------|--------|
| `main.py v4 memory teach` | `main.py` → `v4_cli_main` → `execute_memory_teach_command` → `MemoryObservationStore.record_teaching_candidate` → `_maybe_persist_memory_os` | **Fully wired** |
| `memory confirm/reject` | `v4_cli_main` → `execute_memory_confirm/reject_command` → `MemoryConfirmationService` → `_flush_memory_os_jsonl` | **Fully wired** |
| `memory recall` | `execute_memory_recall_command` → `_resolve_confirmation_service` → `_load_memory_os_jsonl` → list/get MemoryRecord | **Fully wired** |
| `memory correct` | `execute_memory_correct_command` → observation store → pending candidate | **Fully wired** |
| `memory supersede` | `execute_memory_supersede_command` → `MemoryConfirmationService.supersede_memory` | **Fully wired** |
| `memory inspect/candidates/audit/export/archive` | `execute_memory_*` → `MemoryManagementService` | **Fully wired** |
| `working memory set/list/get/clear` | `execute_working_memory_command` → `WorkingMemoryService` | **Fully wired (same-process only)** |

### 4.3 Normal Query Path

```
v4_cli_main (goal + --memory-os-path)
  → _run_v4_pipeline
      → V4RuntimeBridgeService.bridge (planning)
      → _try_render_normal_query_memory_recall (if path set)
          → _load_confirmed_memories_for_normal_query
          → build_normal_query_memory_recall_context (semantic_intake)
              → ConfirmedMemoryRetrievalIndex.search
              → build_confirmed_memory_application
          → render_normal_query_memory_recall (response_composer)
      → record_pipeline_observation
          → _flush_memory_os_jsonl (when memory_os_path active)  [S2C-M9-F1 fix]
```

**Verified route bypass:** identity/capability/status goal types skip memory recall (`VERIFIED_ROUTE_GOAL_TYPES_FOR_MEMORY_RECALL`).

### 4.4 Observation Recording Path

```
_run_v4_pipeline (record_observation=True)
  → _resolve_observation_store(memory_os_path=...)
  → record_pipeline_observation
  → unified _flush_memory_os_jsonl OR observation_store.flush (no path)
```

### 4.5 Not Wired / Service-Only / Test-Only

| Path | Status |
|------|--------|
| Pattern build from confirmed memory at runtime | **Test-only** — no CLI command |
| Pattern application in normal query | **Test-only** — gate exists, not invoked from pipeline |
| v5 shell + Memory OS persistence | **Not wired** — no `memory_os_path` parameter |
| v5 `show memory` | **v3.5 store only** — not Memory OS JSONL |
| NL "remember X" → teach | **Not wired** — reflex/clarification only |
| Bulk import | **Deferred** — not implemented |
| Project Memory OS | **Deferred** — not implemented |

### 4.6 v3 / v4 / v5 Bridge Assessment

| Bridge | Evidence | Verdict |
|--------|----------|---------|
| v3.5 kernel ↔ v4 Memory OS | Separate stores; v4 `--memory-path` on execute goes to v3 learning adapter, not Memory OS JSONL | **Parallel, not unified** |
| v4 CLI ↔ v5 chat shell | `process_v4_goal_text` shared; memory commands work as literal text; no path config in shell | **Partial** |
| v4 planning ↔ Memory OS recall | Normal-query recall bypasses planning memory_reasoning; uses explicit index | **Clean boundary** |
| v5 memory browser ↔ Memory OS | Different file format and service | **Not integrated** |

---

## 5. Memory OS Flow Map

```mermaid
flowchart TD
    Owner[Owner CLI / Shell] --> Main[main.py]
    Main --> V4[v4_cli_main]
    V4 --> Teach[memory teach]
    V4 --> Confirm[memory confirm]
    V4 --> Recall[memory recall]
    V4 --> NQ[normal query + memory-os-path]
    V4 --> Correct[memory correct]
    V4 --> Super[memory supersede]
    V4 --> Mgmt[inspect audit export archive]
    V4 --> WM[working memory CLI]

    Teach --> ObsStore[MemoryObservationStore]
    Confirm --> ConfSvc[MemoryConfirmationService]
    Correct --> ObsStore
    Super --> ConfSvc
    Recall --> ConfSvc
    Mgmt --> MgmtSvc[MemoryManagementService]

    NQ --> Pipeline[_run_v4_pipeline]
    Pipeline --> Index[ConfirmedMemoryRetrievalIndex]
    Index --> Gate[build_confirmed_memory_application]
    Gate --> Render[render_normal_query_memory_recall]
    Pipeline --> ObsRec[record_pipeline_observation]
    ObsRec --> Flush[_flush_memory_os_jsonl]

    ObsStore --> JSONL[(Unified JSONL)]
    ConfSvc --> JSONL
    Flush --> JSONL

    WM --> WMMem[(In-memory session only)]

    PatternBuilder[MemoryPatternBuilder] -.->|not wired| JSONL
    V3Mem[(v3.5 MemoryService JSON)] -.->|parallel| RuntimeCLI[runtime_cli / v5 views]
```

---

## 6. Dead / Orphan / Smell Inventory

### 6.1 Dead Files

**None found by this audit** among Stage 2 Memory OS core modules. All listed v4 memory services are imported by runtime (`text_cli`) and/or tests.

**Legacy-active parallel modules** (v3 `memory.py`, pipeline, semantic_recall) are imported by runtime_cli and harnesses — not dead, but **not Memory OS JSONL**.

### 6.2 Orphan Services

| Item | Evidence | Severity | Action |
|------|----------|----------|--------|
| `MemoryPatternBuilder` | Only tests import for build; no `text_cli` / pipeline call | **P1** | Document + roadmap wire or explicit defer |
| `build_pattern_application` | Defined in semantic_intake; only tests call directly | **P1** | Same |
| `render_confirmed_memory_application` | Standalone render unused in CLI; internal use via recall context | **P2** | Document |
| v3 `SemanticRecallService` | Used in tests + project_state_recall; not Memory OS | **P2** | Document parallel system |

### 6.3 Duplicate Systems

| Duplication | Evidence | Severity | Action |
|-------------|----------|----------|--------|
| v3.5 JSON memory vs v4 Memory OS JSONL | `MemoryService` vs unified JSONL; v5 browser reads v3 only | **P0** | Owner decision + hardening plan before bulk import |
| `--memory-path` vs `--memory-os-path` | Different flags, different stores in `v4_cli_main` | **P1** | Document + UX simplification |
| Observation store flush vs unified flush | Fixed for memory_os_path path; no-path still uses observation-only flush | **P2** | Document asymmetry |

### 6.4 Boundary Leaks

| Smell | Evidence | Severity | Action |
|-------|----------|----------|--------|
| Teach without path creates in-memory candidate | Owner validation step 1 PARTIAL; no error unlike recall/management | **P0** | Repair: require path or explicit warn+exit |
| Working memory session-only not obvious cross-process | Owner validation step 7; separate `main.py` invocations show count 0 | **P1** | UX documentation / shell hint |
| v5 `show memory` implies all memory | Reads v3 store only | **P1** | Owner decision on unification |
| Pattern gate could answer if wired without care | Gate blocks answer mode by default; not wired yet | **Deferred** | Keep deferred until wired |

**No evidence found** of: candidate treated as confirmed in recall path, provider as truth, reflex as learned memory in Memory OS recall, or management mutating without owner command.

### 6.5 Data Corruption Risks

| Risk | Status | Evidence |
|------|--------|----------|
| JSONL writer drops memory_record rows | **Repaired** | S2C-M9-F1; `test_v4_memory_os_jsonl_preservation` 20/20 |
| Store load/flush asymmetry | **Partial risk** | Unified flush on memory_os_path; teach without path uses in-memory only |
| Lifecycle state preservation | **OK** | Supersession/archive tests pass |
| Lineage loss | **OK** | `supersedes_memory_id` / provenance in tests |
| Hidden default persistence | **OK** | No path = in-memory; explicit path required for cross-process |

### 6.6 UX Smells

| Smell | Severity | Action |
|-------|----------|--------|
| Hex ID copy-paste for teach/confirm/correct/supersede | **P1** | UX simplification roadmap |
| 2 commands per memory save; 3+ for correction chain | **P1** | UX / batch confirm (not bulk import) |
| No memory command help from top-level v4 help | **P1** | Owner UX checkpoint |
| NL remember does not map to teach | **P1** | Deferred by design; document |
| Command-heavy CLI | **P1** | Owner UX simplification |
| Working memory cross-process confusion | **P1** | Document + optional shell persistence hint |

### 6.7 Test Smells

| Smell | Evidence | Severity |
|-------|----------|----------|
| Pattern pipeline tested but not integration-tested at CLI | pattern tests isolated | **P1** |
| v5 shell Memory OS path not tested | no test for chat_shell + memory_os_path | **P2** |
| Core sanity tests strong | 221/221 targeted memory sanity PASS | — |
| Learning Brain eval PROJECT_STATUS anti-hardcode marker | 18/19 PASS; `missing_anti_hardcode_review` | **P2** (docs hygiene) |

### 6.8 Future Scalability Risks

| Risk | Status |
|------|--------|
| Bulk import would overload confirmation UX | **Confirmed** — owner deferred |
| Project memory needs structured types | **Missing** — deferred |
| Internet/tool learning needs citation gate | **Partial** — evidence index exists; not Memory OS wired |
| Consolidation/dedup | **Missing** |
| Stale memory detection | **Missing** |
| Memory health self-audit | **Partial** — audit command counts only |

---

## 7. JSONL / Persistence Health Assessment

**Healthy for explicit-path owner workflows after S2C-M9-F1.**

| Check | Result | Evidence |
|-------|--------|----------|
| Unified write path | **PASS** | `_flush_memory_os_jsonl` writes observation + candidate + memory_record rows |
| Normal query does not corrupt JSONL | **PASS** | `test_v4_memory_os_jsonl_preservation` 20/20 |
| Cross-process reload | **PASS** | `test_v4_memory_persistence_config` (35 tests) |
| Archive excludes from recall | **PASS** | management + supersession tests |
| No-path behavior | **In-memory only** | By design; teach asymmetry remains |

**Residual concern:** Owner can teach without `--memory-os-path` and believe memory was saved; candidate exists only in-process.

---

## 8. Test Coverage Assessment

### 8.1 Required Sanity Runs (this audit)

| Module | Result |
|--------|--------|
| `test_v4_memory_os_jsonl_preservation` | **20/20 PASS** |
| `test_v4_memory_management_commands` | **57/57 PASS** |
| `test_v4_normal_query_memory_recall` | **44/44 PASS** |
| `test_v4_memory_supersession_flow` | **51/51 PASS** |
| `test_v4_memory_correction_candidate` | **49/49 PASS** |
| **Combined core sanity** | **221/221 PASS** |
| `test_v4_working_memory_service` | **48/48 PASS** |
| `test_v4_text_cli` | **40/40 PASS** |
| `test_v4_identity_status_state` | **21/21 PASS** |
| `test_v4_knowledge_graph` | **18/18 PASS** |
| **All required modules combined** | **348/348 PASS** |

### 8.2 Optional Runs

| Module | Result |
|--------|--------|
| `test_v4_memory_retrieval_index` | **40/40 PASS** |
| `test_v4_memory_recall_command` | **40/40 PASS** |
| `test_v4_memory_persistence_config` | **35/35 PASS** |
| `test_v4_memory_confirmation_service` | **35/35 PASS** |
| `test_v4_memory_observation_store` | **30/30 PASS** |
| `test_v4_memory_organization_contracts` | **25/25 PASS** |

### 8.3 Learning Brain Eval

| Result | Detail |
|--------|--------|
| **18/19 PASS, 1 FAIL** | FAIL: `owner_visible_proof_present` — `missing_anti_hardcode_review` in `PROJECT_STATUS.md` |
| Memory regression | **None detected** — failure is PROJECT_STATUS documentation marker, not runtime |

**Not run:** full unittest discover, v4/v5 full eval, replay gate, tag/release gate (per audit scope).

---

## 9. Owner UX Assessment

| Area | Rating (1–5) | Audit note |
|------|--------------|------------|
| Save one memory | 3 | Works with path; teach-without-path confusing |
| Recall memory | 4 | Explicit recall list readable |
| Normal-query memory use | 4 | Gated recall with provenance when path + policy allow |
| Correct / supersede | 3 | Multi-step ID chains |
| Audit / export / archive | 4 | Explicit paths; lifecycle preserved |
| Practical without developer help | 2 | Command-heavy; no menu |
| Ready for bulk import | 2 | Correctly deferred |
| Ready for tag/release | 2 | Owner blocked tag; mechanisms not UX-ready |

---

## 10. JARVIS-Level Maturity Model

| Layer | Status | Evidence | Risk | Before bulk import | Before tag/release |
|-------|--------|----------|------|--------------------|--------------------|
| 1 Working Memory | **partial** | Service + CLI wired; session-only | Cross-process confusion | Nice-to-have | No |
| 2 Short-term Episodic | **weak** | v3 episodic; not Memory OS JSONL | Parallel stores | Yes — clarify scope | No |
| 3 Long-term Semantic | **partial** | Memory OS teach/confirm/recall works | UX friction | Yes | Yes |
| 4 Procedural Memory | **missing** | v3 procedural kind; not Memory OS | — | Deferred | No |
| 5 Project Memory | **missing** | Deferred | — | Yes | Yes |
| 6 Evidence / Citation Memory | **partial** | RAG/evidence index L8; separate from Memory OS | Integration gap | Yes | Partial |
| 7 Knowledge Ingestion | **missing** | Bulk import deferred | — | Yes | Yes |
| 8 Validation / Confirmation | **complete (mechanism)** | teach→confirm gate enforced | teach-without-path | Yes | Yes |
| 9 Conflict / Supersession | **complete (mechanism)** | supersede CLI + lineage tests | — | Yes | Yes |
| 10 Consolidation / Dedup | **missing** | Not built | Stale duplicates at scale | Yes | No |
| 11 Retrieval / Context Selection | **partial** | Lexical index; no embeddings in 2C | Scale limits | Yes | Partial |
| 12 Forgetting / Archive / Decay | **partial** | Archive command; no decay | — | Partial | No |
| 13 Memory Health / Self-Audit | **weak** | audit counts; no health scoring | — | Yes | Partial |
| 14 Owner Control UX | **weak** | CLI works; not casual-friendly | Owner abandonment | Yes | Yes |
| 15 Tool / Internet Learning Pipeline | **missing (Memory OS)** | Learning brain separate | Citation gate needed | Yes | Yes |
| 16 Runtime Integration Cleanliness | **partial** | v4 core clean; v3/v5 parallel | Dual-store confusion | Yes | Yes |
| 17 Test/Demo Coverage | **partial-strong** | 221+ sanity PASS; pattern CLI gap | — | Partial | Partial |

### Approximate Maturity Scores (strict, /10)

| Dimension | Score | Rationale |
|-----------|-------|-----------|
| Stage 2C Core Memory Technical | **7.5** | End-to-end wired; JSONL fix verified; asymmetries remain |
| Owner Daily Practical UX | **3.0** | Owner validation ratings; command/ID friction |
| JARVIS-level Memory OS | **4.0** | Core exists; not unified with v3/v5; pattern unwired |
| Bulk Knowledge Injection Readiness | **2.0** | No batch path; confirm UX cannot scale |
| Project Memory Readiness | **1.0** | Not started |
| Tool/Internet Learning Readiness | **2.0** | Mechanisms elsewhere; not Memory OS integrated |

---

## 11. Missing Capabilities Before Advanced Memory

1. Unified memory store strategy (v3 JSON vs v4 JSONL vs v5 views)
2. Teach-path enforcement parity with recall/management commands
3. Pattern builder runtime wiring decision (wire or explicit defer document)
4. Owner-facing command help / reduced ID friction
5. Bulk import with batch confirmation (deferred — do not build yet)
6. Project Memory types and scoping (deferred)
7. Consolidation/dedup and stale detection
8. NL-safe memory save UX (owner decision)
9. v5 shell Memory OS path configuration

---

## 12. P0 / P1 / P2 Action List

### P0 — Fix before advanced memory work

| # | Item | Evidence | Recommended action |
|---|------|----------|-------------------|
| P0-1 | Dual memory stores (v3 JSON vs v4 JSONL) | v5 browser + runtime_cli vs Memory OS | **Owner decision** + hardening plan |
| P0-2 | Teach without `--memory-os-path` silent in-memory | Owner validation step 1 | **Repair** — require path or hard error |

### P1 — Fix before bulk / project memory

| # | Item | Action |
|---|------|--------|
| P1-1 | MemoryPatternBuilder not runtime wired | Document defer or wire with owner command |
| P1-2 | Pattern application not in pipeline | Same |
| P1-3 | v5 shell lacks memory_os_path | Roadmap UX / config seam |
| P1-4 | v5 `show memory` ≠ Memory OS | Unification plan |
| P1-5 | Hex ID / multi-command friction | UX simplification roadmap |
| P1-6 | No v4 memory command help | UX roadmap |
| P1-7 | Working memory cross-process confusion | Document + optional hint |

### P2 — Acceptable debt / document

| # | Item | Action |
|---|------|--------|
| P2-1 | `--memory-path` vs `--memory-os-path` naming | Document |
| P2-2 | Learning Brain eval PROJECT_STATUS anti-hardcode marker | Add marker on next docs checkpoint |
| P2-3 | Pattern render exists but no CLI | Document as S2B substrate |

### Deferred (intentional)

- Bulk import
- Project Memory OS
- UI/menu
- v5.0.0 tag / release acceptance
- Embeddings/RAG in Memory OS recall (roadmap forbidden in 2C)

---

## 13. What Not to Build Yet

- v5.0.0 tag or release claim
- Bulk knowledge injection
- Project Memory OS
- UI/menu for memory
- NL phrase-table memory save
- Pattern auto-application in normal queries without owner checkpoint
- Unification merges without owner decision on v3 vs v4 authority

---

## 14. Recommended Next Checkpoint Options

1. **S2D-M1 — Memory OS Hardening / Smell Repair Plan** *(recommended)* — address P0 dual-store clarity, teach-path enforcement, pattern wiring decision, document v3/v4/v5 boundaries before any import work.
2. **S2D-M1 — Owner UX Simplification Roadmap** — if owner prioritizes daily friction over store unification (still needs P0-2 minimum).
3. **REQUEST_OWNER_DECISION_REQUIRED** — for Stage 2C daily-use technical acceptance (`ACCEPT_STAGE2C_DAILY_MEMORY_TECHNICAL_WITH_DEFERRED_ADVANCED_IMPORT` vs fix request).

**This audit recommends:** proceed to **S2D-M1 — Memory OS Hardening / Smell Repair Plan** while owner daily-use decision remains pending.

---

## 15. Owner-Visible Conclusion

**Good news:** The Stage 2C Memory OS is **real, connected, and test-proven** — not abandoned scaffolding. You can teach, confirm, recall, use memory in normal queries (with path), correct, supersede, audit, export, and archive through `python main.py v4 ...` today.

**Caution:** The repo still carries **two memory worlds** (v3.5 runtime memory and v4 Memory OS JSONL), pattern generalization is **built but not plugged in**, and the owner shell (v5 chat) does not yet expose Memory OS persistence. Teach-without-path is the sharpest technical smell.

**Do not tag/release or start bulk import yet.** Accept the technical substrate if you choose, then pick hardening vs UX simplification as the next gated step.

---

## 16. Audit Metadata

| Field | Value |
|-------|-------|
| Working tree at start | Clean |
| Source files modified | 0 |
| Test files modified | 0 |
| New files | 1 (this document) |
| Docs conflicts found | Roadmap S2C-M0 table describes pre-S2C-M1 gaps — **historical**; current code supersedes for wired items |
| Full suite | Not run (by design) |

**OWNER_VISIBLE_PROOF:** Sanity tests 221/221 PASS on core memory modules; JSONL preservation 20/20; required extended modules 348/348 PASS; no v5.0.0 tag; daily-use acceptance remains owner-controlled.
