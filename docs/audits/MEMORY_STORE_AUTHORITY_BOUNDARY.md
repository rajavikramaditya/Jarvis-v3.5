# JARVIS Memory Store Authority Boundary

**Checkpoint:** S2D-M3 — Memory Store Authority Boundary Decision  
**Date:** 2026-06-13  
**Start HEAD:** `b299354` — `fix: require memory os path for teach command`  
**Type:** Docs/status only — no source/test changes, no migration, no unification  
**Evidence base:** S2D-M0 audit, S2D-M1 hardening plan, S2D-M2 teach-path enforcement, repository code

---

## 1. Executive Verdict

**JARVIS is one owner-facing product, but it currently uses parallel memory stores with distinct authority.** This is intentional and must remain explicit until a future owner-approved migration/adapter checkpoint.

| Store / surface | Authority role (today) |
|-----------------|------------------------|
| **v4 Memory OS JSONL** (`--memory-os-path`) | **Owner-confirmed Memory OS truth** |
| **v3.5 MemoryService JSON** (`--memory-path` / v5 default memory path) | **Kernel runtime learning, harness, preferences, v5 inspection** |
| **Working memory** (`WorkingMemoryService`) | **Temporary session context only — not truth** |
| **v5 show memory** | **v3.5 JSON view only — not Memory OS** |

**No hidden sync. No silent migration. Bulk import not authorized.** P0 hardening docs phase complete after this checkpoint; bulk import remains blocked until S2D-M7 re-demo and owner authorization.

---

## 2. Why This Boundary Matters

The owner concern is valid: if v3, v4, and v5 memory layers are not labeled and bounded now, future work (bulk knowledge injection, Project Memory OS, graph/RAG, v5 shell integration) will attach to the **wrong store**. Symptoms already observed in S2D-M0:

- Owner teaches to v4 JSONL but v5 `show memory` reads v3 JSON only
- `--memory-path` vs `--memory-os-path` naming collision
- Working memory session-only behavior confused with long-term memory

**Repository evidence wins over documentation.** This document reflects code as of `b299354`.

---

## 3. Current Memory Stores / Surfaces

### A. v4 Memory OS JSONL

- **Format:** JSONL unified file (observation, teaching_candidate, memory_record rows)
- **Flag:** `--memory-os-path <explicit_owner_path>`
- **Services:** `MemoryObservationStore`, `MemoryConfirmationService`, `MemoryManagementService`, `ConfirmedMemoryRetrievalIndex`, `text_cli._flush_memory_os_jsonl`
- **Entry:** `python main.py v4 memory …` and `python main.py v4 --memory-os-path <path> "<query>"`
- **Persistence:** Explicit path only; S2D-M2 blocks `memory teach` without path

### B. v3.5 MemoryService JSON

- **Format:** JSON document `{ "items": [ MemoryItem, … ] }`
- **Flag:** `--memory-path` (v4 execute), v5 `memory_path` / `V5CliPaths.memory_path`
- **Service:** `core/services/memory.py` — `MemoryService`
- **Entry:** `runtime_cli`, `runtime_outcome_harness`, v4 `learning_integration_service`, v5 `preference_manager`, v5 `MemoryBrowserViewService`
- **Persistence:** Configured path; separate from Memory OS JSONL

### C. Working Memory

- **Format:** In-process Python structures only
- **Flag:** none (CLI: `python main.py v4 working memory …`)
- **Service:** `WorkingMemoryService`
- **Persistence:** **None** — same-process only; separate CLI invocations do not share state

### D. v5 show memory / memory browser

- **Reads:** v3.5 JSON via `MemoryBrowserViewService(memory_path=paths.memory_path)`
- **Renders:** `cli_render.render_memory` → `"JARVIS v5 Memory Inspection"`
- **Does not read:** v4 Memory OS JSONL

### E. Normal v4 query recall

- **Uses:** v4 Memory OS only when `--memory-os-path` supplied on normal query
- **Gate:** `ConfirmedMemoryRetrievalIndex` + application gate + `render_normal_query_memory_recall`
- **No path:** blank-brain/reflex/planning only — no memory recall

### F. Future layers (not current truth stores)

| Layer | Role today | Truth authority |
|-------|------------|-----------------|
| Vector memory / embeddings | Learning Brain L7 mechanisms | **Not** owner Memory OS truth |
| Graph memory (`knowledge_graph.py`) | Dependency/evidence explanation | **Not** owner Memory OS truth |
| RAG / evidence index | Stale-aware evidence retrieval | **Evidence/candidate — not truth** |
| Project Memory OS | Not started | **Deferred** |
| Local model / LoRA dataset | Training export mechanisms | **Not** unverified memory truth |
| Pattern records | Built/tested; runtime unwired (S2D-M5 pending) | **Not** truth until owner-confirmed flow |

---

## 4. Authority Table

| Name | Format | Path / config | Owning service | Runtime entry | Owner commands/views | Authoritative for | NOT authoritative for | Answers normal queries? | Bulk import target? | Migration status | Misunderstanding risk |
|------|--------|---------------|----------------|---------------|----------------------|-------------------|-------------------------|-------------------------|---------------------|------------------|----------------------|
| **v4 Memory OS JSONL** | JSONL | `--memory-os-path` | `text_cli` + v4 memory services | `main.py v4` | teach/confirm/recall/correct/supersede/inspect/audit/export/archive; normal query + path | Owner-confirmed Memory OS truth (semantic, preference, etc. after confirm) | v3 runtime learning; working memory; v5 show memory; unconfirmed candidates | **Yes** — only with explicit path + gated recall | **Future candidate** (blocked until S2D-M7+) | Separate; no migration started | Owner thinks v5 shell saved memory here when it did not |
| **v3.5 MemoryService JSON** | JSON `{items:[]}` | `--memory-path`, v5 `memory_path` | `MemoryService` | `runtime_cli`, harnesses, v5 views, v4 learning adapter | v5 `show memory`; preferences; run-goal learning | Kernel runtime learning, episodic/procedural/working items in v3 model, harness experience, v4 learning writes with `--learn-approve` | Owner-confirmed v4 Memory OS truth; teach/confirm lifecycle | **No** — not wired to Memory OS recall | **Forbidden** — bulk must not land here | Legacy-active parallel; not dead | Owner thinks `show memory` is complete memory view |
| **Working memory** | In-memory | `working memory` CLI | `WorkingMemoryService` | `main.py v4 working memory …` | set/list/get/clear | Temporary session context | Long-term truth; persistence; bulk import | **No** | **Forbidden** | Session-only by design | Cross-process `list` shows 0 — owner thinks memory lost |
| **v5 memory browser** | View over v3 JSON | `paths.memory_path` | `MemoryBrowserViewService` | v5 chat/dashboard `show memory` | `show memory`, `memory` | Display v3.5 JSON memory items | v4 Memory OS JSONL contents | **No** | **Forbidden** | Not integrated with v4 | **High** — implies unified memory |
| **Normal v4 recall** | Read v4 JSONL | `--memory-os-path` on query | `text_cli` + retrieval index | `main.py v4 --memory-os-path …` | natural query with path flag | Gated recall of confirmed Memory OS records | v3 store; candidates; archived/superseded | **Yes** — gated, path required | N/A (read path) | Uses v4 only | Owner omits path and expects recall |
| **Vector/graph/RAG** | Various indexes | Internal/service config | L7–L9 services | Planning/evidence paths | Indirect via answers | Evidence/citation layers | Owner-confirmed truth without gate | Partial evidence routes | **Not authorized** | Deferred/evidence | Future layer bypasses confirmation |
| **Project Memory OS** | Not built | N/A | N/A | N/A | N/A | N/A | Everything until built | No | Deferred | Not started | Premature scope creep |

---

## 5. Owner-Facing Rules

1. **JARVIS is one product/system to the owner.**
2. **v3/v4/v5 are internal layers**, not separate owner products.
3. **v4 Memory OS JSONL is the current authority for owner-confirmed Memory OS truth.**
4. **v3.5 MemoryService JSON remains authority for kernel runtime learning/harness state** until a future migration/adapter checkpoint.
5. **v5 show memory must not imply it shows all Memory OS truth** — it reads v3 JSON only (labeling required in S2D-M4).
6. **Working memory is temporary** and must never be treated as long-term truth.
7. **No hidden sync between stores.**
8. **No silent migration between stores.**
9. **No bulk import until authority boundary is enforced and re-demoed (S2D-M7+).**
10. **No future vector/RAG/graph layer may bypass owner confirmation when creating truth.**
11. **Tool/internet/LLM outputs may create candidates/evidence, not permanent truth.**
12. **Response composer must not invent from store ambiguity** — render supplied facts/evidence/state only.
13. **If owner asks “what do you remember,”** the answer must state which memory surface is shown (v4 Memory OS vs v3 runtime vs none).
14. **If a surface cannot see a store, it must say so** (e.g., v5 show memory cannot see v4 JSONL today).
15. **Repository evidence beats documentation** if conflict appears.

---

## 6. v3.5 MemoryService JSON Boundary

**Authoritative for:**

- Runtime outcome / experience harness memory writes
- v4 `LearningIntegrationService` with `--learn-approve` and `--memory-path`
- v5 `PreferenceManager` durable preferences
- v5 `MemoryBrowserViewService` inspection source
- v3 memory kinds: working, episodic, procedural, semantic (v3 schema), profile

**NOT authoritative for:**

- Owner-confirmed v4 `MemoryRecord` lifecycle (teach/confirm/supersede/archive)
- Memory OS JSONL truth chain
- Bulk owner rule import (forbidden target)

**Evidence:** `core/services/memory.py`; imports in `runtime_cli.py`, `runtime_outcome_harness.py`, `v5/memory_browser_view.py`, `v4/learning_integration_service.py`

**Status:** **Legacy-active** — parallel to v4, not dead, not deprecated for kernel use.

---

## 7. v4 Memory OS JSONL Boundary

**Authoritative for:**

- Owner-confirmed memories after teach → confirm (or supersede chain)
- Observations and teaching candidates (non-truth until confirmed)
- Explicit recall, audit, export, archive lifecycle
- Gated normal-query memory recall when `--memory-os-path` set

**NOT authoritative for:**

- v3 runtime learning history
- v5 preference store
- Working memory
- Automatic truth from NL, provider, or local model

**Required path behavior (S2D-M2):**

- `memory teach` without `--memory-os-path` → `missing_required_flag:--memory-os-path`
- All memory management commands require explicit path (existing)

**Bulk import:** **Future authorized target only** — still **blocked** until S2D-M7 re-demo and owner checkpoint.

**Status:** **Primary owner Memory OS truth store** — not “final unified store.”

---

## 8. Working Memory Boundary

**Authoritative for:** Same-process temporary key/value session context only.

**NOT authoritative for:** Long-term memory, persistence, teach/confirm, bulk import, cross-process recall.

**Evidence:** `working_memory_service.py` — `CONTEXT_LABEL = temporary_session_only_not_confirmed_truth`; no file I/O.

**CLI:** `python main.py v4 working memory set/list/get/clear` — separate `main.py` invocations do not share state (by design).

---

## 9. v5 Shell / show-memory Boundary

**Current behavior:**

- `chat_shell.py` calls `process_v4_goal_text(line, memory_path=memory_path)` — **no `memory_os_path`**
- Memory commands as literal text work if owner types full v4 command with path
- `show memory` → `MemoryBrowserViewService` → v3 JSON at `paths.memory_path`
- Render title: `"JARVIS v5 Memory Inspection"` — **does not label v3-only scope today**

**Required until S2D-M4:**

- Owner-facing label: **v3.5 runtime memory store — not v4 Memory OS**
- Pointer: use `python main.py v4 memory recall --memory-os-path <path> --list` for Memory OS

**NOT authoritative for:** v4 Memory OS JSONL contents.

---

## 10. Normal Query Recall Boundary

**Path:** `v4_cli_main` → `_try_render_normal_query_memory_recall` → load JSONL → `ConfirmedMemoryRetrievalIndex` → application gate → renderer.

**Requires:** `--memory-os-path` on normal v4 query.

**Bypass:** identity/capability/status verified routes skip memory recall.

**Without path:** No memory recall; no hidden JSONL write for Memory OS.

---

## 11. Future Vector / Graph / RAG / Project Memory Boundary

These are **evidence, retrieval, or deferred product layers** — not current owner truth stores.

| Layer | May do | Must not do without owner checkpoint |
|-------|--------|--------------------------------------|
| Vector / embeddings | Similarity retrieval, lesson ranking | Write confirmed Memory OS truth silently |
| Graph memory | Dependency/citation explanation | Replace Memory OS confirmation |
| RAG / evidence index | Stale-aware evidence bundles | Auto-promote to MemoryRecord |
| Project Memory OS | (future) Scoped project facts | Start without authority doc + roadmap |
| Tool/internet learning | Create candidates with provenance | Skip confirmation gate |
| Local model / LoRA export | Export datasets with provenance | Train on unverified owner truth |

---

## 12. Future Unification Strategy

### Short-term (current — post S2D-M3)

- **Keep v3 and v4 stores separate**
- **Label all owner-facing surfaces** (S2D-M4 implements v5 labels + optional memory_os_path)
- **No hidden sync**
- **Teach-path enforcement enforced (S2D-M2 complete)**

### Medium-term option (not authorized yet)

**Read-only Memory Authority Facade** — one owner-facing view showing:

- v4 Memory OS truth (labeled)
- v3 runtime memories (labeled)
- Working memory snapshot if in same process (labeled, temporary)

Each section read-only with source path and authority disclaimer.

### Long-term option (not authorized yet)

**Migration / unified adapter** only after:

- Explicit owner decision
- Backup/restore proof
- Round-trip tests (no data loss)
- v5 shell/view integration proof
- Rollback plan documented and tested

---

## 13. Forbidden Shortcuts

| Shortcut | Verdict |
|----------|---------|
| Direct merge v3 ↔ v4 files | **Forbidden** |
| Auto-copy v3 → v4 | **Forbidden** |
| Auto-copy v4 → v3 | **Forbidden** |
| v5 show memory pretending unified | **Forbidden** (label until facade exists) |
| Bulk import into v3 runtime memory | **Forbidden** |
| Hidden default `--memory-os-path` | **Forbidden** |
| Training/fine-tuning from unverified memory | **Forbidden** |
| Pattern auto-answer from normal query | **Forbidden** |
| Provider/LLM output as MemoryRecord without confirm | **Forbidden** |

---

## 14. Risks If Ignored

| Risk | Consequence |
|------|-------------|
| Bulk import to wrong store | Irrecoverable mixed authority; confirmation UX useless |
| v5 shell implies unified memory | Owner distrust; data saved “in wrong place” |
| Silent v3↔v4 sync | Lineage loss; supersession/archive semantics break |
| Working memory promoted to long-term | Unconfirmed truth in answers |
| RAG/graph writes truth directly | Owner cannot audit or supersede |
| Migration without rollback | Data loss; replay/certification invalid |

---

## 15. Required Labels for Future Owner-Facing Surfaces

Every memory-related owner surface must include:

```
Source: <v4 Memory OS JSONL | v3.5 runtime JSON | working memory session | evidence index>
Path: <explicit path or "session-only" or "not persisted">
Authority: <owner-confirmed truth | runtime learning | temporary | evidence-only>
Scope: <what this view does NOT include>
```

**Minimum v5 label (S2D-M4 target):**

```
Memory view: v3.5 runtime memory (--memory-path)
Does not include v4 Memory OS. Use: python main.py v4 memory recall --memory-os-path <path> --list
```

---

## 16. Next Checkpoint Implications

| Checkpoint | Implication |
|------------|-------------|
| **S2D-M4** | v5 shell optional `memory_os_path`; label v5 show memory as v3-only |
| **S2D-M5** | Pattern runtime decision — patterns remain non-truth |
| **S2D-M6** | UX help must reference correct store per command |
| **S2D-M7** | Re-demo all boundaries; owner decision on bulk import roadmap |
| **Bulk import** | Target v4 JSONL only; candidate→confirm pipeline; **not authorized yet** |
| **Project Memory OS** | Requires separate scoped types; **not started** |
| **Tag/release** | **Blocked** — owner acceptance pending |

**Next allowed coding checkpoint:** **S2D-M4 — v5 Owner Shell Memory OS Path Surface**

---

## 17. Owner-Visible Conclusion

**JARVIS is one system, but memory is not one file yet.** When you want owner-confirmed rules and recall, use **v4 Memory OS** with an explicit `--memory-os-path`. When you use **v5 show memory**, you are viewing **v3.5 runtime learning memory** — not the Memory OS. Working memory is **temporary only**.

This boundary is locked so future bulk import, project memory, and shell work attach to the **correct authority** — not by silent merge, but by labeled, owner-visible design.

**Migration:** not started. **Bulk import:** not authorized. **Unification:** future owner decision only.

---

**OWNER_VISIBLE_PROOF:** Authority documented from repository evidence at `b299354`; no code behavior changed in S2D-M3; P0 docs hardening complete; bulk import remains blocked.
