# JARVIS Memory OS Hardening Plan

**Checkpoint:** S2D-M1 — Memory OS Hardening / Smell Repair Plan  
**Date:** 2026-06-13  
**Start HEAD:** `cecca44` — `docs: audit memory os maturity and runtime integration`  
**Authority:** `docs/audits/JARVIS_MEMORY_OS_MASTER_MATURITY_AUDIT.md` (S2D-M0)  
**Type:** Planning only — no source/test implementation in S2D-M1

---

## 1. Executive Summary

Stage 2C Memory OS **core is connected and usable** via `python main.py v4` with explicit `--memory-os-path`. Before bulk import, Project Memory OS, internet/tool learning, or UI/menu work, the repo must harden **store authority clarity**, **teach-path enforcement**, **v5 shell Memory OS visibility**, and **pattern runtime decision**.

This plan authorizes **S2D-M2..S2D-M7** in strict order. No advanced memory features until **P0 hardening (S2D-M2 + S2D-M3)** is complete.

---

## 2. Why Tag/Release Remains Blocked

| Reason | Evidence |
|--------|----------|
| Daily-use memory not owner-accepted | `PROJECT_STATUS.md` — `WAITING_FOR_OWNER_DECISION` |
| Owner explicitly blocked v5.0.0 tag | POST-S2C-M9-F1 owner position |
| P0 smells unresolved | teach-without-path; dual-store ambiguity |
| Hardening sequence not executed | S2D-M2..M7 pending |
| UX not casual-owner ready | S2D-M0 audit ratings 2–3/5 for practical use |

**Rule:** No tag/release until owner explicitly accepts after S2D-M7 re-demo (if requested).

---

## 3. Why Bulk Import Remains Blocked

| Reason | Detail |
|--------|--------|
| P0 not complete | Teach path + store authority undefined for owner |
| Confirmation UX cannot scale | 2 commands per memory today |
| Wrong-store risk | v3 JSON vs v4 JSONL could ingest to wrong surface |
| No batch confirm | Bulk would create thousands of pending candidates |
| Pattern unwired | No safe generalization path for imported rules |

**Rule:** Bulk knowledge injection forbidden until **S2D-M2 + S2D-M3 + S2D-M7** complete and owner authorizes next stage.

---

## 4. P0 Issues

| ID | Issue | Checkpoint | Action |
|----|-------|------------|--------|
| P0-1 | Dual memory stores (v3 JSON vs v4 JSONL) | **S2D-M3** | Document authority; label v5 views; no silent merge |
| P0-2 | Teach without `--memory-os-path` silent in-memory | **S2D-M2** | Hard error `missing_required_flag:--memory-os-path` |

---

## 5. P1 Issues

| ID | Issue | Checkpoint | Action |
|----|-------|------------|--------|
| P1-1 | v5 shell lacks Memory OS path | **S2D-M4** | Optional explicit config; pass to `process_v4_goal_text` |
| P1-2 | v5 `show memory` = v3 only | **S2D-M3 + S2D-M4** | Label; defer unified browser |
| P1-3 | Pattern builder not runtime-wired | **S2D-M5** | Defer (default) or explicit owner command |
| P1-4 | UX friction (IDs, help, chains) | **S2D-M6** | memory help, last-id display |
| P1-5 | Working memory cross-process confusion | **S2D-M6** | Document + shell hint |

---

## 6. Store Authority Boundary Recommendation

### Decision Table — Risk 1: Dual Memory Stores

| Option | Verdict |
|--------|---------|
| Keep separate with clear boundary | **RECOMMENDED (short-term)** |
| Bridge read-only | Future — after S2D-M3 doc |
| Migrate v3 → v4 | **FORBIDDEN** until owner decision + proof checkpoint |
| Unified adapter | Future — post-S2D-M7; requires owner approval |
| Postpone unification | **YES** — document now in S2D-M3 |

### Recommended Short-Term Decision

| Store | Authority | Owner-facing role |
|-------|-----------|-------------------|
| **v4 Memory OS JSONL** (`--memory-os-path`) | **Authoritative for owner-confirmed Memory OS truth** | teach/confirm/recall/correct/supersede/audit |
| **v3.5 MemoryService JSON** (`--memory-path`, runtime_cli) | **Authoritative for v3.5 kernel runtime learning, harnesses, replay** | run-goal learning, v5 preferences, experience index |
| **Working memory** | **Session-only, non-truth** | temporary context |

### Forbidden Shortcuts

- Treating v3 `show memory` as complete owner memory view
- Writing Memory OS records into v3 JSON without owner migration checkpoint
- Hidden default paths for either store
- Auto-sync between stores

### Future Checkpoint

**S2D-M3** — `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md` (docs only)  
Later: unified read-only adapter checkpoint (not authorized until post-S2D-M7 owner decision)

### Owner-Visible Risk If Ignored

Owner saves to v4 JSONL, checks v5 `show memory`, sees empty/wrong data, loses trust; bulk import lands in wrong store; later unification becomes a breaking migration.

---

## 7. Teach Path Enforcement Recommendation

### Decision Table — Risk 2

| Option | Verdict |
|--------|---------|
| Hard error by default | **RECOMMENDED** |
| `--session-only` explicit opt-in | **OPTIONAL** in S2D-M2 if tests need dev path |
| Warning only | **REJECTED** — owner validation proved confusion |

### Exact Behavior (S2D-M2)

```
memory teach without --memory-os-path
  → Memory teach command error.
  → missing_required_flag:--memory-os-path
  → (no candidate created)

memory teach --memory-os-path <path> ...
  → unchanged (works)

optional: memory teach --session-only ...
  → in-memory candidate ONLY if explicitly implemented and documented
  → default remains blocked
```

### Tests Required

- `test_v4_memory_persistence_config.py` — update expectations
- `test_v4_teaching_candidate_surface.py` — teach-without-path blocked
- Optional: `tests/test_v4_memory_teach_path_enforcement.py`
- NL `remember ...` remains reflex/blank-brain (no mutation)

---

## 8. Pattern Runtime Decision Options

### Decision Table — Risk 3

| Option | Verdict |
|--------|---------|
| Intentionally defer | **RECOMMENDED default for S2D-M5** |
| Owner command `memory pattern build` | **Optional** — only if owner chooses during S2D-M5 |
| Auto pattern from repeated memories | **FORBIDDEN** |
| Pattern answers by default | **FORBIDDEN** |

### Recommended S2D-M5 Outcome

**Option A (default):** Document deferral — pattern builder remains test/substrate only until store authority + teach enforcement proven in S2D-M7 re-demo. No CLI wiring.

**Option B (owner opt-in):** Strict command:

```bash
python main.py v4 memory pattern build --memory-os-path <path> --from <memory_id> [--from <memory_id>...]
```

Output: PatternRecord as **suggestion/route only**; `application_mode` never `answer` by default; provenance + source memory IDs required.

### Safety Gates

- No auto pattern from casual input or normal query
- No answer mode by default (`PATTERN_ANSWER_BLOCKED_REASON` enforced)
- Pattern is not truth; not confirmed memory
- Tests: `test_v4_memory_pattern_builder`, `test_v4_pattern_application_gate`

---

## 9. v5 Shell Memory OS Path Recommendation

### Decision Table — Risk 4

| Option | Verdict |
|--------|---------|
| Add v5 `memory_os_path` config | **RECOMMENDED (S2D-M4)** — explicit only |
| Show explicit owner command in help | **RECOMMENDED** |
| Keep v4 CLI as technical surface | **YES** — v4 remains fully capable |

### Short-Term Decision

- v5 chat shell: optional `--memory-os-path` or shell init command `memory os path set <path>` (S2D-M4 design)
- **No default hidden path**
- v4 CLI remains authoritative for full memory command surface
- Normal queries in v5 shell pass path only when owner configured

### Future Checkpoint

**S2D-M4** — v5 Owner Shell Memory OS Path Surface

---

## 10. v5 Show Memory Recommendation

### Decision Table — Risk 5

| Option | Verdict |
|--------|---------|
| Label clearly (v3 runtime memory) | **RECOMMENDED (S2D-M4)** |
| Add Memory OS browser | **Defer** — post-S2D-M7 or pre-bulk if owner requests |
| Unify later | **YES** — requires S2D-M3 authority doc + owner decision |

### Exact Label (proposed)

```
Memory view: v3.5 runtime memory store (--memory-path)
Memory OS (v4 JSONL): use "python main.py v4 memory recall --memory-os-path <path> --list"
```

---

## 11. UX Simplification Roadmap

### Minimum Before Bulk Import (S2D-M6)

| Item | Priority |
|------|----------|
| `memory help` command | Required |
| Clear `--memory-os-path` examples in help | Required |
| Display last candidate_id / memory_id after teach/confirm | Required |
| Owner-readable output mode (less checkpoint jargon) | Recommended |
| Working memory session-only banner in shell help | Required |

### Can Wait (post-hardening / separate stage)

- Full UI/menu
- NL memory save
- Batch confirm-all
- Bulk import UX
- Unified memory browser

---

## 12. Learning Brain Eval Docs Hygiene — Risk 7

**Issue:** 18/19 PASS — `owner_visible_proof_present` fails on missing `ANTI_HARDCODE` marker in PROJECT_STATUS.

**Action:** Include `ANTI_HARDCODE_REVIEW` in S2D-M1 PROJECT_STATUS (docs-only checkpoint; no Python changed → result: **not applicable / N/A**).

**Future:** Every Python-editing checkpoint must record anti-hardcode review per AGENTS.md rule 21.

---

## 13. Exact Checkpoint List S2D-M2..M7

See `docs/master/JARVIS_MASTER_ROADMAP.md` — Stage 2D section for full file budgets and exit criteria.

| Checkpoint | Type | Purpose |
|------------|------|---------|
| **S2D-M1** | docs | This plan (current) |
| **S2D-M2** | code | Teach path persistence enforcement |
| **S2D-M3** | docs | Memory store authority boundary |
| **S2D-M4** | code | v5 shell Memory OS path + labels |
| **S2D-M5** | code or docs | Pattern runtime decision |
| **S2D-M6** | code or docs | UX help + ID friction |
| **S2D-M7** | docs | Hardening re-demo |

---

## 14. File Budgets Summary

| Checkpoint | New source | Edit source | New test | Edit test | New doc |
|------------|------------|-------------|----------|-----------|---------|
| S2D-M1 | 0 | 0 | 0 | 0 | 0–1 |
| S2D-M2 | 0 | 1 (`text_cli.py`) | 0–1 | 2 | 0 |
| S2D-M3 | 0 | 0 | 0 | 0 | 1 |
| S2D-M4 | 0 | 2–3 | 0–1 | 1 | 0 |
| S2D-M5 | 0 | 0–3 | 0–1 | 2 | 0 |
| S2D-M6 | 0 | 1–2 | 0–1 | 0–1 | 0 |
| S2D-M7 | 0 | 0 | 0 | 0 | 0 |

---

## 15. Tests Required (By Checkpoint)

| Checkpoint | Tests |
|------------|-------|
| S2D-M2 | persistence_config, teaching_candidate_surface, optional teach_path_enforcement |
| S2D-M4 | test_v5_chat_shell, optional test_v5_memory_os_path_surface |
| S2D-M5 | pattern_builder, pattern_application_gate, optional pattern_runtime_surface |
| S2D-M7 | core sanity 221 + targeted hardening smokes; Learning Brain eval |

---

## 16. Owner Decisions Needed

| Decision | When | Options |
|----------|------|---------|
| Stage 2C daily-use technical acceptance | Parallel to hardening | ACCEPT / REQUEST_FIX |
| Pattern runtime wiring | S2D-M5 | Defer (default) / Wire explicit command |
| Unified memory adapter timeline | Post-S2D-M7 | Defer / Plan migration checkpoint |
| Bulk import authorization | After S2D-M7 | Blocked until then |

---

## 17. What Not to Build Yet

- v5.0.0 tag or release claim
- Bulk knowledge injection
- Project Memory OS
- UI/menu for memory
- NL phrase-table memory save
- Pattern auto-application in normal queries
- v3 ↔ v4 store migration or unified adapter (without owner checkpoint)
- Embeddings/RAG in Memory OS recall

---

## 18. Hardening Decision Summary Table

| Risk | Recommended decision | Checkpoint |
|------|---------------------|------------|
| Dual stores | Keep separate; document authority; label surfaces | S2D-M3, S2D-M4 |
| Teach without path | Hard error; optional `--session-only` | S2D-M2 |
| Pattern unwired | Defer default; optional explicit command | S2D-M5 |
| v5 no memory_os_path | Explicit config seam | S2D-M4 |
| v5 show memory v3-only | Label clearly | S2D-M3, S2D-M4 |
| UX friction | Help + last-id before bulk | S2D-M6 |
| Anti-hardcode marker | PROJECT_STATUS hygiene | S2D-M1 |

**Next allowed coding checkpoint:** **S2D-M2 — Teach Path Persistence Enforcement**
