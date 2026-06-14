Evidence-based current truth for JARVIS. Last updated: 2026-06-14 (S2E-M2 — Project Memory OS Minimal Contracts).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `0886c87` — `feat: add project memory contracts` |
| **Working tree** | Clean after S2E-M2 commit |
| **Active stage** | **Stage 2E** — JARVIS Memory OS Completion |
| **Latest completed checkpoint** | **S2E-M2** — Project Memory OS Minimal Contracts |
| **Current checkpoint ID** | **S2E-M2** — complete |
| **Next allowed checkpoint** | **S2E-M3** — Evidence / Citation Memory Design |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2E-M3 — evidence/citation memory design (docs/design only per roadmap).

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2E S2E-M0..M11) |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| `docs/audits/*` | Evidence/history (S2E-M1 audit informs contracts) |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2E-M2** — Project Memory OS Minimal Contracts

- **New files:** `core/contracts/v4/project_memory.py`, `tests/test_v4_project_memory_contracts.py`
- **Contract types:** ProjectMemoryRecord, CheckpointMemoryRecord, OwnerDecisionRecord, RepoEvidenceRecord, TestEvidenceRecord, ConflictMarker, StaleMarker
- **Runtime wiring:** none | **Persistence:** none | **CLI/shell:** none
- **Integration:** extends `memory_organization` provenance/lifecycle; separate from owner-confirmed MemoryRecord truth
- **S2E-M3 not started**

**S2E-M1** — Architecture audit (`9e4e004`)

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Learning Brain eval (S2E-M2) | **19/19 PASS** |
| Full `unittest discover` (F6 baseline) | **3394 run; 0 FAIL; 0 ERROR; 1 SKIP** |

Full discover not re-run in S2E-M2 (targeted contract tests only).

---

## 5. Blocked Work

| Blocker | Detail |
|---------|--------|
| **Project Memory OS implementation** | Blocked until S2E-M3+ design and later checkpoints |
| **S2E-M3** | Not started — next allowed |
| **Bulk import** | Blocked |
| **UI/menu** | Blocked |
| **Conversational memory save** | Blocked |
| **Provider/vector/RAG/graph expansion** | Blocked for project truth |
| **Internet/tool learning** | Blocked |
| **LoRA/QLoRA** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** |
| **Owner release acceptance** | Pending |

---

## 6. Next Allowed Action

**S2E-M3 — Evidence / Citation Memory Design** (design/docs per roadmap; no runtime wiring).

**Forbidden now:** Project Memory OS runtime, persistence, bulk import, UI/menu, tag/release.

---

## 7. Owner-Visible Proof (S2E-M2)

**What changed:** project memory contract dataclasses/enums + 17 contract tests; no services.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_project_memory_contracts
python scripts\learning_brain_eval_suite.py
```

**Anti-hardcode review:** Contracts only; no phrase-table, hidden paths, or runtime truth promotion.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
