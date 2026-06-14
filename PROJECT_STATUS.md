Evidence-based current truth for JARVIS. Last updated: 2026-06-14 (S2E-M3 — Evidence / Citation Memory Design).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `7fb964d` — `docs: design evidence citation memory` |
| **Working tree** | Clean after S2E-M3 commit |
| **Active stage** | **Stage 2E** — JARVIS Memory OS Completion |
| **Latest completed checkpoint** | **S2E-M3** — Evidence / Citation Memory Design |
| **Current checkpoint ID** | **S2E-M3** — complete |
| **Next allowed checkpoint** | **S2E-M4** — Memory Health and Self-Audit Plan |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2E-M4 — memory health/self-audit plan (docs only per roadmap).

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2E S2E-M0..M11) |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| `docs/audits/*` | Evidence/design (S2E-M3 design active) |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2E-M3** — Evidence / Citation Memory Design (docs only)

- **New file:** `docs/audits/EVIDENCE_CITATION_MEMORY_DESIGN.md`
- **Source/test changes:** 0
- **Designed:** source taxonomy, citation/provenance, quote/summary boundary, authority/freshness/uncertainty, candidate lifecycle, S2E-M2 mapping
- **Not implemented:** ingestion, persistence, retrieval, CLI, internet/tool learning
- **S2E-M4 not started**

**S2E-M2** — Project memory contracts (`0b87aed`)

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Learning Brain eval (S2E-M3) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` (sanity) | **17/17 PASS** |
| Full `unittest discover` (F6 baseline) | **3394 run; 0 FAIL; 0 ERROR; 1 SKIP** |

Full discover not re-run in S2E-M3.

---

## 5. Blocked Work

| Blocker | Detail |
|---------|--------|
| **Evidence ingestion** | Blocked until S2E-M7+ |
| **Citation memory runtime** | Blocked — design only complete |
| **Project Memory OS implementation** | Blocked |
| **S2E-M4** | Not started — next allowed |
| **Bulk import** | Blocked |
| **UI/menu** | Blocked |
| **Provider/vector/RAG/graph expansion** | Blocked |
| **Internet/tool learning** | Blocked |
| **LoRA/QLoRA** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** |
| **Owner release acceptance** | Pending |

---

## 6. Next Allowed Action

**S2E-M4 — Memory Health and Self-Audit Plan** — docs/plan only; no auto-fix, no ingestion.

**Forbidden now:** evidence ingestion, persistence, runtime wiring, bulk import, UI/menu, tag/release.

---

## 7. Owner-Visible Proof (S2E-M3)

**What changed:** one evidence/citation design doc; compact status update.

**Owner can verify:**

```bash
type docs\audits\EVIDENCE_CITATION_MEMORY_DESIGN.md
python scripts\learning_brain_eval_suite.py
python -m unittest tests.test_v4_project_memory_contracts
```

**Anti-hardcode review:** N/A — no Python changes.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
