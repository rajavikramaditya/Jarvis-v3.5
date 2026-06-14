Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2E-M8 — Owner Control UX Roadmap).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `a34705e` — `docs: roadmap owner memory control ux` |
| **Start HEAD (S2E-M8)** | `9ed4cf0` — `docs: design knowledge ingestion candidate pipeline` |
| **Working tree** | Clean after S2E-M8 commit |
| **Active stage** | **Stage 2E** — JARVIS Memory OS Completion |
| **Latest completed checkpoint** | **S2E-M8** — Owner Control UX Roadmap |
| **Current checkpoint ID** | **S2E-M8** — complete |
| **Next allowed checkpoint** | **S2E-M9** — Memory Retrieval Maturity Plan |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2E-M9 — memory retrieval maturity plan (docs only per roadmap).

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2E S2E-M0..M11) |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| `docs/audits/*` | Evidence/design/plans (S2E-M8 design active) |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2E-M8** — Owner Control UX Roadmap (docs only)

- **Start HEAD:** `9ed4cf0`
- **New file:** `docs/audits/OWNER_CONTROL_UX_ROADMAP.md`
- **Files changed:** 2 (`OWNER_CONTROL_UX_ROADMAP.md`, `PROJECT_STATUS.md`)
- **New files count:** 1
- **Source/test/contract changes:** 0
- **Designed:** owner UX principles, candidate review flow, details view, dry-run/merge/conflict/health preview UX, evidence/citation display, permission/safety display, future command roadmap, owner decision model
- **Not implemented:** UI/menu, CLI/shell wiring, owner review runtime, candidate review service, persistence, retrieval, indexing, bulk import
- **S2E-M9 not started**

**S2E-M7** — Knowledge Ingestion Candidate Pipeline Design (`9ed4cf0`)

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Learning Brain eval (S2E-M8) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` (sanity) | **17/17 PASS** |
| Full `unittest discover` (F6 baseline) | **3394 run; 0 FAIL; 0 ERROR; 1 SKIP** |

Full discover not re-run in S2E-M8.

---

## 5. Blocked Work

| Blocker | Detail |
|---------|--------|
| **Owner UX implementation** | Blocked — design only complete |
| **UI/menu** | Blocked |
| **Ingestion runtime / bulk import** | Blocked |
| **Project Memory OS implementation** | Blocked |
| **Conflict/consolidation/health runtime** | Blocked |
| **Persistence / retrieval / indexing** | Blocked |
| **Provider/vector/RAG/graph expansion** | Blocked |
| **Internet/tool learning** | Blocked |
| **LoRA/QLoRA** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** |
| **Owner release acceptance** | Pending |

---

## 6. Next Allowed Action

**S2E-M9 — Memory Retrieval Maturity Plan** — docs only; no embeddings/RAG implementation.

**Forbidden now:** UI/menu, owner review runtime, CLI wiring, ingestion runtime, bulk import, persistence, retrieval implementation, tag/release.

---

## 7. Owner-Visible Proof (S2E-M8)

**What changed:** one owner control UX roadmap doc; compact status update.

**Owner can verify:**

```bash
type docs\audits\OWNER_CONTROL_UX_ROADMAP.md
python scripts\learning_brain_eval_suite.py
python -m unittest tests.test_v4_project_memory_contracts
```

**Anti-hardcode review:** N/A — no Python changes.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
