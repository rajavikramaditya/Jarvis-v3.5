Evidence-based current truth for JARVIS. Last updated: 2026-06-14 (S2E-M7 — Knowledge Ingestion Candidate Pipeline Design).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `6165aa1` — `docs: design knowledge ingestion candidate pipeline` |
| **Working tree** | Clean after S2E-M7 commit |
| **Active stage** | **Stage 2E** — JARVIS Memory OS Completion |
| **Latest completed checkpoint** | **S2E-M7** — Knowledge Ingestion Candidate Pipeline Design |
| **Current checkpoint ID** | **S2E-M7** — complete |
| **Next allowed checkpoint** | **S2E-M8** — Owner Control UX Roadmap |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2E-M8 — owner control UX roadmap (docs only per roadmap).

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2E S2E-M0..M11) |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| `docs/audits/*` | Evidence/design/plans (S2E-M7 design active) |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2E-M7** — Knowledge Ingestion Candidate Pipeline Design (docs only)

- **New file:** `docs/audits/KNOWLEDGE_INGESTION_CANDIDATE_PIPELINE_DESIGN.md`
- **Source/test/contract changes:** 0
- **Designed:** source taxonomy, pipeline stages, chunking, candidate records, quality gate, dedupe/conflict integration, dry-run preview, owner review model
- **Not implemented:** ingestion runtime, bulk import, parsers, persistence, retrieval, CLI, tool/internet learning
- **S2E-M8 not started**

**S2E-M6** — Conflict Detection Design (`8a68a45`)

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Learning Brain eval (S2E-M7) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` (sanity) | **17/17 PASS** |
| Full `unittest discover` (F6 baseline) | **3394 run; 0 FAIL; 0 ERROR; 1 SKIP** |

Full discover not re-run in S2E-M7.

---

## 5. Blocked Work

| Blocker | Detail |
|---------|--------|
| **Ingestion runtime / bulk import** | Blocked — design only complete |
| **Conflict detection runtime** | Blocked |
| **Consolidation/dedup runtime** | Blocked |
| **Project Memory OS implementation** | Blocked |
| **S2E-M8** | Not started — next allowed |
| **UI/menu** | Blocked |
| **Provider/vector/RAG/graph expansion** | Blocked |
| **Internet/tool learning** | Blocked |
| **LoRA/QLoRA** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** |
| **Owner release acceptance** | Pending |

---

## 6. Next Allowed Action

**S2E-M8 — Owner Control UX Roadmap** — docs only; no UI/menu implementation.

**Forbidden now:** ingestion runtime, bulk import, persistence, retrieval, UI/menu, tag/release.

---

## 7. Owner-Visible Proof (S2E-M7)

**What changed:** one ingestion candidate pipeline design doc; compact status update.

**Owner can verify:**

```bash
type docs\audits\KNOWLEDGE_INGESTION_CANDIDATE_PIPELINE_DESIGN.md
python scripts\learning_brain_eval_suite.py
python -m unittest tests.test_v4_project_memory_contracts
```

**Anti-hardcode review:** N/A — no Python changes.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
