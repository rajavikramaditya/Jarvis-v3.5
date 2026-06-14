Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2E-M9 — Memory Retrieval Maturity Plan).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `ee50eb3` — `docs: plan memory retrieval maturity` |
| **Start HEAD (S2E-M9)** | `ad08bf2` — `docs: roadmap owner memory control ux` |
| **Working tree** | Clean after S2E-M9 commit |
| **Active stage** | **Stage 2E** — JARVIS Memory OS Completion |
| **Latest completed checkpoint** | **S2E-M9** — Memory Retrieval Maturity Plan |
| **Current checkpoint ID** | **S2E-M9** — complete |
| **Next allowed checkpoint** | **S2E-M10** — Tool / Internet Learning Candidate Safety Plan |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2E-M10 — tool/internet learning candidate safety plan (docs only per roadmap).

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2E S2E-M0..M11) |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| `docs/audits/*` | Evidence/design/plans (S2E-M9 plan active) |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2E-M9** — Memory Retrieval Maturity Plan (docs only)

- **Start HEAD:** `ad08bf2`
- **New file:** `docs/audits/MEMORY_RETRIEVAL_MATURITY_PLAN.md`
- **Files changed:** 2 (`MEMORY_RETRIEVAL_MATURITY_PLAN.md`, `PROJECT_STATUS.md`)
- **New files count:** 1
- **Source/test/contract changes:** 0
- **Planned:** scope filtering, salience/authority/time/uncertainty ranking, context budget, attention control, irrelevant-memory exclusion, scoring dimensions, explainability, health/dedupe/conflict/evidence integration
- **Not implemented:** retrieval runtime, embeddings, RAG, vector/graph retrieval, CLI wiring, persistence, indexing, bulk import
- **S2E-M10 not started**

**S2E-M8** — Owner Control UX Roadmap (`ad08bf2`)

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Learning Brain eval (S2E-M9) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` (sanity) | **17/17 PASS** |
| Full `unittest discover` (F6 baseline) | **3394 run; 0 FAIL; 0 ERROR; 1 SKIP** |

Full discover not re-run in S2E-M9.

---

## 5. Blocked Work

| Blocker | Detail |
|---------|--------|
| **Retrieval runtime** | Blocked — plan only complete |
| **Embeddings / RAG / vector / graph** | Blocked |
| **UI/menu** | Blocked |
| **Ingestion runtime / bulk import** | Blocked |
| **Project Memory OS implementation** | Blocked |
| **Conflict/consolidation/health runtime** | Blocked |
| **Persistence / indexing** | Blocked |
| **Internet/tool learning** | Blocked |
| **LoRA/QLoRA** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** |
| **Owner release acceptance** | Pending |

---

## 6. Next Allowed Action

**S2E-M10 — Tool / Internet Learning Candidate Safety Plan** — docs only; no web/tool implementation.

**Forbidden now:** retrieval runtime, embeddings/RAG, UI/menu, ingestion runtime, bulk import, persistence, tag/release.

---

## 7. Owner-Visible Proof (S2E-M9)

**What changed:** one memory retrieval maturity plan doc; compact status update.

**Owner can verify:**

```bash
type docs\audits\MEMORY_RETRIEVAL_MATURITY_PLAN.md
python scripts\learning_brain_eval_suite.py
python -m unittest tests.test_v4_project_memory_contracts
```

**Anti-hardcode review:** N/A — no Python changes.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
