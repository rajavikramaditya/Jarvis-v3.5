# JARVIS Project Memory OS Architecture Audit

**Checkpoint:** S2E-M1 — Project Memory OS Architecture Audit  
**Date:** 2026-06-14  
**Start HEAD:** `9ab0a48` — `test: clear pre-s2e full discover blockers`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Docs/audit only — no source, test, contract, or runtime implementation  
**Evidence base:** `PROJECT_STATUS.md`, Stage 2C/2D audits, repository code inspection, F6 full-discover green

---

## 1. Executive Verdict

**Project Memory OS is needed and is now authorized for contract design only (S2E-M2).** It is **not** authorized for implementation, runtime wiring, bulk import, UI, or release.

### What problem it solves

Stage 2C/2D delivered a **connected owner-confirmed Memory OS** for semantic/preference/correction memories via explicit `--memory-os-path` JSONL (teach → confirm → recall → correct → supersede → audit/export/archive). That stack answers *what the owner explicitly taught and confirmed*.

It does **not** yet answer *what the project actually is right now* in a durable, provenance-backed, conflict-aware way:

- Which checkpoint is active vs merely planned
- What git branch/HEAD/commits mean for current work
- What test evidence is current vs historical
- What owner decisions authorize or block stages, tags, bulk import, or release
- What forbidden actions remain in force
- When docs (`PROJECT_STATUS`, roadmap, audits) disagree with repository evidence

Today, partial answers exist through **`status_aggregator.py`** (reads `PROJECT_STATUS.md`, git status, capability registry) and **knowledge graph** (explanation-only dependency paths). These are **read-time aggregations**, not a governed project-memory store with lifecycle, staleness, conflict markers, and owner-decision linkage.

**Project Memory OS** closes that gap: a **project-fact layer** that records checkpoint timeline, repo/test evidence, owner governance decisions, negative rules, and stale/conflict state — **without** replacing owner-confirmed semantic memory or certifying provider output as truth.

### What must not be implemented yet

- Runtime Project Memory OS services, CLI wiring, or normal-query auto-use
- S2E-M2 contracts (next checkpoint only)
- Bulk import, UI/menu, conversational save
- Vector/RAG/graph/provider expansion for project truth
- Internet/tool learning, LoRA/QLoRA
- Tag `v5.0.0` or release acceptance claims
- Mixing repo-derived project facts into owner-confirmed v4 JSONL without distinct record types and gates

---

## 2. Current Authority Model

| Source | Role | Project Memory OS relationship |
|--------|------|----------------------------------|
| **Repository + test output** | Wins when docs conflict | Primary evidence for `RepoEvidenceRecord`, `TestEvidenceRecord`, conflict detection |
| **`PROJECT_STATUS.md`** | Current snapshot: branch, HEAD, checkpoint, blockers, compact test summary | **Live authority for current snapshot**; Project Memory OS must mirror/derive with provenance, not override silently |
| **`JARVIS_MASTER_ROADMAP.md`** | Checkpoint order, dependencies, exit criteria | **Order authority**; project memory records planned vs completed checkpoints; roadmap does not replace status facts |
| **`JARVIS_MASTER_BLUEPRINT.md`** | Long-term architecture (Stage 9 personal project memory direction) | **Design north star**; not implementation truth until roadmap checkpoints authorize |
| **`AGENTS.md`** | Agent behavior: allowed files, no hidden persistence, no fake claims | **Negative-rule source**; project memory must encode forbidden-action markers agents must respect |
| **`docs/audits/*`** | Historical evidence, maturity/hardening decisions | **Audit-only**; may inform design but do not override live repo/status |

**Integration rule:** Project Memory OS is an **extension layer**, not an isolated future block. It must connect to existing Stage 2C/2D mechanisms listed in §4 and reuse their provenance, confirmation, supersession, and path-discipline patterns.

---

## 3. Project Memory OS Scope

Project Memory OS must remember **project-level facts** with explicit authority, scope, and freshness. Required memory domains:

| Domain | Examples | Current partial coverage |
|--------|----------|--------------------------|
| **Roadmap state** | Stage 2E active; S2E-M1 complete; S2E-M2 next | Roadmap file + `PROJECT_STATUS` parsing |
| **Checkpoint state** | Completed/blocked/in-progress; exit criteria met | `status_aggregator` snapshot fields |
| **Commits** | HEAD hash, commit message, files changed per checkpoint | Git subprocess in `status_aggregator`; not durable memory |
| **Branch state** | Active branch, dirty/clean working tree | `git status --short` in aggregator |
| **Test history** | Full discover 3394/0/0/1; eval suite pass counts | `PROJECT_STATUS` compact summary only |
| **Owner decisions** | Release blocked; bulk import deferred; pattern runtime deferred | Scattered in audits/status; no unified decision records |
| **Forbidden actions** | No tag, no bulk import, no phrase-table, no hidden persistence | Roadmap + AGENTS + audits; not machine-readable negative memory |
| **Docs/repo conflicts** | Status says green but tree dirty; roadmap vs status checkpoint mismatch | Manual agent discipline only |
| **Stale project claims** | Old checkpoint marked complete while tests fail; outdated HEAD in status | No `stale_after` discipline on project facts |
| **Action outcomes** | F6 repair outcomes; teach-path enforcement; replay gate pass | Event-like evidence not linked to checkpoint timeline |

**Out of scope for Project Memory OS (remain in existing stores):**

- Owner-confirmed semantic/preference memories → **v4 Memory OS JSONL** (`MemoryRecord`)
- Kernel runtime learning items → **v3.5 MemoryService JSON**
- Session scratch context → **WorkingMemoryService** (non-truth)
- Graph/vector/RAG explanations → evidence layers only, not truth

---

## 4. Integration Continuity — Existing Stage 2C/2D Mechanisms

Project Memory OS must **reuse or extend** these connected mechanisms. It must not bypass them.

| Existing mechanism | Location | Reuse for Project Memory OS | Must remain blocked |
|--------------------|----------|----------------------------|---------------------|
| Teach / confirm / reject | `text_cli.execute_memory_*`, `MemoryConfirmationService` | **Owner decision promotion pattern** for project facts requiring owner confirmation | Auto-promoting repo-derived facts to `MemoryRecord` truth |
| Explicit memory path | `MEMORY_OS_PATH_FLAG`, S2D-M2 enforcement | **Path discipline pattern** for any future project-memory JSONL (`--project-memory-path` TBD in S2E-M2+) | Hidden default paths; teach without path |
| Confirmed memory records | `MemoryRecord` in `memory_organization.py` | **Provenance/lifecycle/supersession field patterns** | Using `MemoryRecord` type for raw git/test rows without gate |
| Recall / correction / supersession | `memory_retrieval_index`, confirm/supersede commands | **Supersession model** when project facts update (old checkpoint → new) | Normal-query auto-recall of unconfirmed project facts |
| Working memory | `WorkingMemoryService` (`scope=session`) | **Scope model precedent** (session ≠ project truth) | Persisting working memory as project memory |
| Memory audit/export/archive | `MemoryManagementService` | **Audit/export pattern** for project-memory store | Export as release proof without owner acceptance |
| v5 Memory OS path surface | `chat_shell.handle_memory_os_path_command` | **Session path config pattern**; label separation from v3 `show memory` | v5 `show memory` implying project memory visibility |
| PROJECT_STATUS authority | `status_aggregator.aggregate_status_facts` | **Primary read source** for current snapshot project facts | Graph or provider overriding status |
| Roadmap authority | Parsed indirectly via status/graph | **Checkpoint order reference** | Roadmap completion claims without status evidence |
| Knowledge graph | `knowledge_graph.py` | **Explanation-only** dependency/blocker context | Graph nodes as authority over PROJECT_STATUS |
| Full-discover test readiness | F6 green evidence in `PROJECT_STATUS` | **TestEvidenceRecord** source | Claiming green without command + date evidence |
| Pattern runtime (deferred) | S2D-M5 defer decision | **No project-memory shortcut through patterns** | Pattern builder wiring before project contracts |

### Inspected source fit (read-only)

| File | Relevant capability |
|------|---------------------|
| `core/contracts/v4/memory_organization.py` | `MemoryRecord`, `MemoryProvenance`, `InterpretationSource`, lifecycle enums — template for project record provenance |
| `core/services/v4/memory_confirmation_service.py` | confirm/reject/supersede — template for owner-gated project fact promotion |
| `core/services/v4/working_memory_service.py` | `scope=session`, non-persistent — boundary precedent |
| `core/services/v4/status_aggregator.py` | Reads `PROJECT_STATUS.md`, git status, builds `StatusFactBundle` — first project-fact ingestion surface |
| `core/services/v4/text_cli.py` | Unified JSONL flush/load, path enforcement, management commands — persistence orchestration pattern |

Note: `core/contracts/v4/memory.py` was listed for inspection; **no such file exists** in repository. Memory contracts live in `memory_organization.py`.

---

## 5. Mandatory Intelligence Layer Fit

| Layer | Project Memory OS requirement | S2E-M1 audit finding |
|-------|------------------------------|----------------------|
| **Temporal awareness** | All project facts carry timestamps; stale vs current truth explicit | See §6 — required fields |
| **Salience / importance** | `critical` (release/tag/blockers), `normal` (checkpoint progress), `low_value` (historical detail) | S2E-M2 field; ranking at retrieval in S2E-M9 |
| **Scope model** | `project` default; `global` for kernel rules; `session` excluded; `historical_only` for superseded checkpoints | Reuse `WorkingMemoryService` session boundary lesson |
| **Authority hierarchy** | Owner decision > repo/test evidence > PROJECT_STATUS > roadmap > blueprint > audits > provider/tool/internet | See §7 |
| **Uncertainty model** | confirmed / likely / inferred / needs_review / conflicting / stale / blocked / unknown | Repo-derived facts start `inferred` or `likely`; owner confirm → `confirmed` |
| **Relationship memory** | checkpoint↔commit, decision↔blocker, test↔checkpoint, supersession links | S2E-M2 link fields; no auto-inference without evidence refs |
| **Goal / task memory** | Current stage goal (2E), checkpoint goal (M2 contracts), blocked goals (bulk import, tag) | Distinct from owner semantic goals in v4 JSONL |
| **Episodic project timeline** | Ordered checkpoint episodes: what happened, when, outcome, repair | F6 episode is model case |
| **Memory health** | Detect orphan records, missing provenance, stale HEAD, status/repo drift | S2E-M4 plan scope |
| **Retrieval discipline** | Authority-aware, scope-filtered, staleness-checked retrieval | S2E-M9; no normal-query auto-use in S2E-M2 |
| **Explainability** | Every surfaced project fact cites source path/commit/test command | Reuse evidence_index citation discipline |
| **Negative memory** | Machine-readable don't-do rules (tag, release, bulk import, phrase-table, etc.) | See §10 |
| **Dry-run preview** | Candidate project facts preview before owner confirm | S2E-M7/M8 pattern from teach/confirm UX |

---

## 6. Temporal Model Requirement

Every durable Project Memory OS record (S2E-M2+) must support or derive:

| Field | Meaning |
|-------|---------|
| `created_at` | Record first ingested into project-memory store |
| `updated_at` | Last mutation (supersession, conflict resolution, refresh) |
| `observed_at` | When repo/status/test observation was captured |
| `source_timestamp` | Timestamp from upstream source if present (commit date, test run time) |
| `checkpoint_completed_at` | When checkpoint exit criteria evidenced complete |
| `owner_accepted_at` | When owner explicitly accepted a decision (release, stage, bulk import) |
| `superseded_at` | When fact replaced by newer record |
| `archived_at` | When moved to historical-only scope |
| `stale_after` | Optional freshness horizon; after this, record flagged stale pending refresh |
| `current_runtime_time` | ISO timestamp from ingestion service clock at observation time |
| **Age rules** | `project_age` = now − first Stage 2E project-memory record; `kernel_age` = v3.5 certified base age (documented constant + repo tag evidence); `memory_os_age` = now − first v4 Memory OS JSONL write at path (if configured); `memory_age` = now − record `created_at` |

**Clock source:** Ingestion service uses UTC runtime clock at observation. Git commit timestamps and file mtimes are `source_timestamp` only — never replace `observed_at`.

**Stale vs current:** A project fact is **current** only when: (1) `stale_after` not passed or refreshed, (2) no `ConflictMarker` open, (3) `current_truth=true`, (4) source evidence still matches repo re-check or owner re-confirmed.

---

## 7. Storage Authority Recommendation

### Options evaluated

| Option | Pros | Cons | Verdict |
|--------|------|------|---------|
| **A. Reuse v4 Memory OS JSONL** | One file; reuse flush/load in `text_cli` | Conflates owner semantic truth with repo-derived facts; breaks S2D-M3 authority boundary; recall gates become unsafe | **REJECT** for project facts |
| **B. Separate project-memory JSONL** | Clear authority boundary; reuse JSONL + provenance patterns; independent path flag | New path surface; migration discipline needed | **RECOMMENDED** for durable store (post-S2E-M2 contracts) |
| **C. Docs/status-derived first** | Lowest risk; `status_aggregator` already reads PROJECT_STATUS + git; no new persistence in M2 | Not durable across edits; no supersession history; relies on status hygiene | **RECOMMENDED** for **read-only ingestion phase** (S2E-M3 evidence freshness) |

### Recommendation (phased)

1. **S2E-M2 (contracts only):** Define record types and fields; **no persistence implementation**.
2. **S2E-M3 (evidence freshness):** Ingest project facts **read-only** from `PROJECT_STATUS.md`, roadmap sections, `git` commands, and recorded test commands — emit **candidates** with provenance, not owner truth.
3. **S2E-M4+ (when authorized):** Persist to **separate project-memory JSONL** at explicit owner path (pattern: `--project-memory-path`), reusing `text_cli` orchestration patterns but **not** mixing record types into `--memory-os-path` file.

**Owner-confirmed v4 Memory OS JSONL remains authoritative for semantic memory only.** Project-memory JSONL is authoritative for **project facts** after evidence + optional owner confirmation gates.

---

## 8. Evidence and Provenance Model

Every project-memory record must carry:

| Dimension | Requirement |
|-----------|-------------|
| **Source** | `repo_path`, `commit_hash`, `test_command`, `test_run_id`, `status_file_path`, `roadmap_section_ref` |
| **Authority level** | Ranked type: `owner_decision`, `repo_evidence`, `test_output`, `project_status`, `roadmap`, `blueprint`, `agents_rule`, `audit_historical`, `tool_output`, `provider_output`, `internet_source`, `inferred` |
| **Confidence** | Maps to uncertainty model; repo parse = `likely`; owner signed decision = `confirmed` |
| **Lifecycle** | `created`, `candidate`, `confirmed`, `superseded`, `archived`, `expired`, `rejected` |
| **Current vs historical** | `current_truth: bool`; superseded records → `historical_only` scope |
| **Owner-confirmed vs repo-derived** | Explicit `derivation: owner_confirmed | repo_derived | test_derived | doc_derived | inferred` |

**Reuse:** `MemoryProvenance` + `InterpretationSource` patterns from `memory_organization.py`. **Do not** reuse `MemoryRecord` directly for repo-derived rows.

---

## 9. Conflict and Stale-State Model

| Conflict type | Detection | Resolution behavior |
|---------------|-----------|---------------------|
| **Docs vs repo** | `PROJECT_STATUS` HEAD ≠ `git rev-parse HEAD`; dirty tree vs "clean" claim | Emit `ConflictMarker`; surface both values; repo wins for live facts; status updated by next checkpoint |
| **Roadmap vs PROJECT_STATUS** | Roadmap says next M2 but status says M1 active | `ConflictMarker` + `needs_review`; roadmap orders work, status reports reality |
| **Old checkpoint vs new** | Two `CheckpointMemoryRecord` same ID, different completion state | Newer `observed_at` supersedes; link `supersedes` |
| **Old test result vs fresh** | Status says discover green; test command fails on re-run | `TestEvidenceRecord` supersession; mark old `stale` |
| **Stale owner decision vs latest** | Owner blocked tag at F2; later owner accepts release | New `OwnerDecisionRecord` supersedes; negative-rule markers updated |

**Stale markers:** `StaleMarker` attached when `stale_after` passed, source file mtime changed, or git HEAD moved since `observed_at`. Stale records may inform but **must not** authorize release, tag, or bulk import.

---

## 10. S2E-M2 Contract Implications

S2E-M2 defines **contracts only** (optional `core/contracts/v4/project_memory.py` + contract tests). No runtime wiring.

### Future record categories

| Contract | Purpose | Reuses / extends | Blocked until |
|----------|---------|------------------|---------------|
| `ProjectMemoryRecord` | Base envelope: schema_version, provenance, scope, authority, lifecycle | `memory_organization` dataclass patterns | S2E-M3+ ingestion |
| `CheckpointMemoryRecord` | Checkpoint ID, stage, status, exit criteria refs | `status_aggregator` parsed fields; graph explanation links only | Runtime wiring |
| `OwnerDecisionRecord` | Release, bulk import, defer, accept/reject checkpoints | `MemoryConfirmationService` confirm/reject semantics | Auto from provider |
| `RepoEvidenceRecord` | File path, commit, branch, diff stat | `status_aggregator` git subprocess; `LocalEvidenceIndex` | Tool output as repo truth |
| `TestEvidenceRecord` | Command, counts, pass/fail/error, date | F6 discover evidence template | Fake claims without command |
| `ConflictMarker` | Open conflict type, sides, detected_at | `memory_conflict` assessment style | Silent auto-resolve |
| `StaleMarker` | Reason, stale_after, last_verified_at | `evidence_index` stale awareness | Using stale as current truth |

### Required field categories (S2E-M2)

- **Temporal:** §6 fields
- **Authority/source:** `authority_source`, `derivation`, `evidence_refs[]`
- **Scope/salience/uncertainty:** `scope`, `salience`, `uncertainty_state`, `confidence`
- **Relationship links:** `supersedes`, `related_checkpoint`, `related_commit`, `related_test`, `related_decision`, `blocks_action`
- **Negative-rule markers:** `no_tag`, `no_release`, `no_bulk_import`, `no_phrase_table`, `no_checkpoint_skip`, `no_hidden_persistence`, `no_provider_truth`, `no_fake_test_claim`

### Per-contract blocked behaviors

| Contract | Must remain blocked in S2E-M2 |
|----------|------------------------------|
| All | Normal-query auto-use; hidden persistence; runtime CLI wiring |
| `RepoEvidenceRecord` | Promotion to `MemoryRecord` without gate |
| `TestEvidenceRecord` | Claims without `test_command` + output ref |
| `OwnerDecisionRecord` | Provider/LLM as decision author |
| `ConflictMarker` | Auto-resolution without owner or checkpoint update |
| Negative markers | Removal without owner decision record |

---

## 11. Forbidden Shortcuts

Project Memory OS design and all future implementation must **explicitly forbid:**

| Shortcut | Why forbidden |
|----------|---------------|
| Hardcoded status answers | Violates AGENTS §13–14; phrase-table intelligence |
| Phrase-table intelligence | Deterministic routing ≠ owner-ready project truth |
| Fake test claims | F2/F6 proved discover debt; records must cite commands |
| Hidden persistence | S2D-M2 teach-path lesson; explicit path only |
| Auto truth from provider/tool/internet | Authority hierarchy; candidates only |
| Release/tag without owner acceptance | Owner decision gate |
| Old docs overriding repo evidence | Blueprint §11 priority order |
| Graph as checkpoint authority | Knowledge graph is explanation-only |
| v3 `show memory` as project memory view | S2D-M3 boundary |
| Mixing project facts into v4 semantic JSONL | Store authority collision |
| Pattern runtime as project memory source | S2D-M5 defer |
| Bulk import before contracts + hardening | Roadmap Stage 2E gates |

---

## 12. Cursor Handling Strategy

Agents implementing Stage 2E must follow:

| Rule | Application |
|------|-------------|
| **Exact checkpoint only** | S2E-M2 does contracts; no M3 ingestion |
| **Small file set** | Roadmap lists allowed files per checkpoint |
| **New-file budget** | S2E-M1: 1 audit doc; S2E-M2: 0–2 files per roadmap |
| **Strict tests** | Contract tests only in M2; no full-discover loops unless checkpoint requires |
| **Owner-visible proof** | Every checkpoint updates `PROJECT_STATUS.md` compactly |
| **Stop on doc/repo conflict** | Report conflict before code changes (AGENTS §23) |
| **No broad full-repo tasks** | No "fix all tests" or architecture rewrites |

---

## 13. What Not to Implement Yet

Remain **blocked** after S2E-M1:

- Project Memory OS runtime services and CLI wiring
- S2E-M2 contracts (next checkpoint — not started by this audit)
- Bulk import pipeline
- UI/menu for project memory
- Conversational save of project facts
- Vector/RAG/graph/provider expansion for project truth
- Internet/tool learning ingestion
- LoRA/QLoRA or fine-tuning hooks
- `v5.0.0` tag or release packaging
- Normal-query auto-recall of project-memory records
- Unified v3/v4/project memory browser

---

## 14. Owner-Visible Conclusion

### What is ready

- **Stage 2C/2D Memory OS** is connected: teach/confirm/recall/correct/supersede/audit with explicit `--memory-os-path`
- **Store authority boundary** documented (S2D-M3); v5 path surface wired (S2D-M4)
- **Full discover green** (3394 tests, 0 failures, 0 errors) — project memory work does not start from hidden test debt
- **`status_aggregator`** already aggregates PROJECT_STATUS + git + capabilities — natural first ingestion read path
- **This audit** defines scope, authority, temporal/conflict models, and S2E-M2 contract categories

### What is missing

- Durable **project-fact records** with provenance, supersession, and conflict/stale markers
- **Machine-readable negative memory** for forbidden actions
- **Owner decision records** linked to checkpoint authorization
- **Test evidence records** tied to commands and dates (not status prose alone)
- **Separate storage path** for project memory (not mixed with semantic JSONL)

### What S2E-M2 must do next

1. Define minimal **project memory contracts** (`ProjectMemoryRecord` envelope + specialized record types + markers)
2. Include all mandatory field categories from roadmap §S2E-M2.1
3. Map each contract to existing service patterns (§4, §10)
4. Add contract validation tests if authorized — **no runtime wiring**
5. Set next gate: **S2E-M3 — Evidence Freshness / Read-Only Ingestion Design**

---

## Appendix A — Evidence Citations

| Claim | Evidence |
|-------|----------|
| Full discover green | `PROJECT_STATUS.md` §4 — 3394 run, 0 FAIL, 0 ERROR, 1 SKIP |
| F6 HEAD | `9ab0a48` |
| v4 Memory OS connected | `docs/audits/JARVIS_MEMORY_OS_MASTER_MATURITY_AUDIT.md` |
| Store authority | `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md` |
| Teach path enforcement | `text_cli.execute_memory_teach_command` → `missing_required_flag:--memory-os-path` |
| Status aggregation | `status_aggregator.aggregate_status_facts` |
| Pattern deferred | `docs/audits/MEMORY_PATTERN_RUNTIME_DECISION.md` |
| S2E-M2 field requirements | `docs/master/JARVIS_MASTER_ROADMAP.md` §S2E-M2 |

---

*End of S2E-M1 audit. No source or test files modified.*
