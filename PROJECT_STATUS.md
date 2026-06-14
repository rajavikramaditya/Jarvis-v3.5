Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M1 — Temporal Awareness Runtime Foundation).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `4c6f461`) |
| **Start HEAD (S2F-M1)** | `4c6f461` — `docs: authorize memory os implementation stage` |
| **Working tree** | S2F-M1 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M1** — Temporal Awareness Runtime Foundation |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M2** — Project Memory Store and Evidence Loader |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M2 — project memory store + evidence loader (blocked until owner directs).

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

**S2F-M1** — Temporal Awareness Runtime Foundation

- **Start HEAD:** `4c6f461`
- **Files changed:** 3 (`core/services/v4/temporal_awareness.py`, `tests/test_v4_temporal_awareness.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/temporal_awareness.py`
- **Test file:** `tests/test_v4_temporal_awareness.py`
- **API added:** `TemporalState`, `TemporalAge`, `TemporalStatus`, `TemporalClock`, `SystemTemporalClock`, `FixedTemporalClock`, `parse_temporal_value`, `calculate_age`, `classify_temporal_status`, `build_runtime_temporal_snapshot`, `build_memory_temporal_status`, `build_checkpoint_temporal_status`, `build_source_temporal_status`, `owner_visible_age_summary`
- **Temporal proof:** `runtime_now`, `project_age`, `kernel_age`, `memory_os_age`, `memory_age`, `checkpoint_age`, `source_age` computed from clock + timestamps; no hardcoded ages
- **Not implemented:** persistence, project memory store, ingestion, retrieval, UI/CLI, provider/tool/internet learning
- **Anti-hardcode review:** temporal module is mechanism-only; no owner-facing fixed truth

**POST-S2E-M0** — Owner Authorization + Stage 2F Roadmap Amendment (docs only)

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M1) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **3431 run; 3 FAIL; 1 SKIP** — failures outside S2F-M1 scope (see blockers) |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M3+** | Blocked until S2F-M2 complete |
| **Bulk import** | S2F-M6+ dry-run only |
| **UI/menu** | Blocked — S2F-M7 CLI only when reached |
| **Internet/tool autonomous learning** | Blocked until S2F-M9 safety gate |
| **Embeddings/RAG/vector/graph** | Blocked |
| **LoRA/QLoRA** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** until S2F-M10 owner accepts demo |

---

## 6. Stage 2F Implementation Order

1. ~~**S2F-M1** Temporal Awareness~~ **COMPLETE**
2. **S2F-M2** Project Memory Store + Loader ← **next**
3. **S2F-M3** Evidence Citation Candidate Runtime
4. **S2F-M4** Health Self-Audit Runtime
5. **S2F-M5** Conflict + Dedupe Preview
6. **S2F-M6** Ingestion Dry-Run Pipeline
7. **S2F-M7** Owner Review CLI Surface
8. **S2F-M8** Retrieval Discipline Gate
9. **S2F-M9** Tool/Internet Safety Gate
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M1)

**What changed:** Isolated temporal-awareness runtime helpers; all ages/status from injected clock + timestamps.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_temporal_awareness
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock, build_runtime_temporal_snapshot; c=FixedTemporalClock('2026-06-15T00:00:00Z'); print(build_runtime_temporal_snapshot(project_started_at='2026-06-01T00:00:00Z', kernel_started_at='2026-06-05T00:00:00Z', memory_os_started_at='2026-06-10T00:00:00Z', clock=c))"
```

Expected smoke output: `project_age` 14 days, `kernel_age` 10 days, `memory_os_age` 5 days (computed, not hardcoded).

**Anti-hardcode review:** No owner-facing intelligence strings; `owner_visible_age_summary` derives from `TemporalAge` fields only.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
