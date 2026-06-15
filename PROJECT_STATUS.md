Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M2 — Project Memory Store and Evidence Loader).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `e0c5648`) |
| **Start HEAD (S2F-M2)** | `e0c5648` — `feat: add temporal awareness runtime foundation` |
| **Working tree** | S2F-M2 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M2** — Project Memory Store and Evidence Loader |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M3** — Evidence Citation Candidate Runtime |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M3 — evidence citation candidate runtime (blocked until owner directs).

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Stage 2F S2F-M1..M10 implementation order |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2F-M2** — Project Memory Store and Evidence Loader

- **Start HEAD:** `e0c5648`
- **Files changed:** 3 (`core/services/v4/project_memory_store.py`, `tests/test_v4_project_memory_store.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/project_memory_store.py`
- **Test file:** `tests/test_v4_project_memory_store.py`
- **API added:** `ProjectMemoryAuthority`, `ProjectMemoryLifecycle`, `ProjectMemoryEvidence`, `ProjectMemoryRecordEnvelope`, `ProjectMemoryLoadResult`, `ProjectMemoryStore`, `stable_project_memory_id`, `checksum_text`, `load_project_status_text`, `load_project_status_path`, `load_git_metadata`, `load_test_evidence`, `merge_load_results`, `build_store_from_results`, `owner_visible_project_memory_summary`
- **Explicit evidence sources:** PROJECT_STATUS text/path, caller-supplied git metadata, caller-supplied test evidence summaries
- **Temporal integration:** S2F-M1 `build_source_temporal_status` on all evidence/records
- **Not implemented:** persistence, repo scanning, subprocess, project answer wiring, ingestion, retrieval, UI/CLI, provider/tool/internet learning
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** store/loader mechanism-only; `can_answer_as_truth` gated; PROJECT_STATUS records default NEEDS_REVIEW

**S2F-M1** — Temporal Awareness Runtime Foundation

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M2) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — 3 known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M4+** | Blocked until S2F-M3 complete |
| **Bulk import** | S2F-M6+ dry-run only |
| **UI/menu** | Blocked — S2F-M7 CLI only when reached |
| **Internet/tool autonomous learning** | Blocked until S2F-M9 safety gate |
| **Embeddings/RAG/vector/graph** | Blocked |
| **LoRA/QLoRA** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** until S2F-M10 owner accepts demo |

---

## 6. Stage 2F Implementation Order

1. ~~**S2F-M1** Temporal Awareness~~ **COMPLETE**
2. ~~**S2F-M2** Project Memory Store + Loader~~ **COMPLETE**
3. **S2F-M3** Evidence Citation Candidate Runtime ← **next**
4. **S2F-M4** Health Self-Audit Runtime
5. **S2F-M5** Conflict + Dedupe Preview
6. **S2F-M6** Ingestion Dry-Run Pipeline
7. **S2F-M7** Owner Review CLI Surface
8. **S2F-M8** Retrieval Discipline Gate
9. **S2F-M9** Tool/Internet Safety Gate
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M2)

**What changed:** In-memory project memory store + explicit evidence loaders; no persistence or query wiring.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_project_memory_store
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.project_memory_store import load_git_metadata, load_test_evidence, build_store_from_results, owner_visible_project_memory_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); r1=load_git_metadata(branch='checkpoint-01-semantic-memory-foundation', head='e0c5648', status_short='', tags_text='', clock=c); r2=load_test_evidence(command='python scripts/learning_brain_eval_suite.py', output_summary='19/19 PASS', passed=True, total=19, failures=0, skipped=0, clock=c); s=build_store_from_results(r1,r2,clock=c); print(owner_visible_project_memory_summary(s))"
```

Expected smoke: computed evidence/record counts with `repo` and `test` authorities from loaded explicit evidence.

**Anti-hardcode review:** Loaders parse explicit fields only; missing fields produce warnings, not guesses.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
