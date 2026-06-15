Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M5 — Conflict and Dedupe Preview Runtime).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `3dabbe1`) |
| **Start HEAD (S2F-M5)** | `3dabbe1` — `feat: add memory health self audit runtime` |
| **Working tree** | S2F-M5 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M5** — Conflict and Dedupe Preview Runtime |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M6** — Knowledge Ingestion Dry-Run Pipeline |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M6 — ingestion dry-run pipeline (blocked until owner directs).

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

**S2F-M5** — Conflict and Dedupe Preview Runtime

- **Start HEAD:** `3dabbe1`
- **Files changed:** 3 (`core/services/v4/memory_conflict_dedupe_preview.py`, `tests/test_v4_memory_conflict_dedupe_preview.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/memory_conflict_dedupe_preview.py`
- **Test file:** `tests/test_v4_memory_conflict_dedupe_preview.py`
- **API added:** `ConflictPreview`, `DedupeGroupPreview`, `ConflictDedupePreviewReport`, `detect_record_value_conflicts`, `detect_candidate_record_conflicts`, `detect_authority_conflicts`, `detect_temporal_conflicts`, `detect_lifecycle_conflicts`, `detect_record_dedupe_groups`, `detect_candidate_dedupe_groups`, `detect_evidence_dedupe_groups`, `build_conflict_dedupe_preview_report`, `owner_visible_conflict_dedupe_summary`, `assert_preview_read_only`
- **Rules:** preview-only; no mutation/auto-merge/auto-resolve/delete/archive/supersede
- **Integrations:** S2F-M1 temporal; S2F-M2 store; S2F-M3 candidates; S2F-M4 read-only handoff
- **Not implemented:** conflict resolution, dedupe merge, ingestion, retrieval, UI/CLI, provider/tool/internet learning, persistence
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** previews derived from supplied store/candidates only

**S2F-M4** — Memory Health Self-Audit Runtime

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_memory_conflict_dedupe_preview` | **36/36 PASS** |
| `tests.test_v4_memory_health_audit` | **31/31 PASS** |
| `tests.test_v4_evidence_citation_runtime` | **30/30 PASS** |
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M5) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M7+** | Blocked until S2F-M6 complete |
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
3. ~~**S2F-M3** Evidence Citation Candidate Runtime~~ **COMPLETE**
4. ~~**S2F-M4** Health Self-Audit Runtime~~ **COMPLETE**
5. ~~**S2F-M5** Conflict + Dedupe Preview~~ **COMPLETE**
6. **S2F-M6** Ingestion Dry-Run Pipeline ← **next**
7. **S2F-M7** Owner Review CLI Surface
8. **S2F-M8** Retrieval Discipline Gate
9. **S2F-M9** Tool/Internet Safety Gate
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M5)

**What changed:** Read-only conflict and dedupe preview over in-memory store/candidates; no mutation.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_memory_conflict_dedupe_preview
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.project_memory_store import ProjectMemoryStore, ProjectMemoryRecordEnvelope, ProjectMemoryAuthority, ProjectMemoryLifecycle; from core.services.v4.memory_conflict_dedupe_preview import build_conflict_dedupe_preview_report, owner_visible_conflict_dedupe_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); s=ProjectMemoryStore(clock=c); r1=ProjectMemoryRecordEnvelope(record_id='r1', record_type='checkpoint_state', key='next', value='S2F-M5', authority=ProjectMemoryAuthority.REPO, lifecycle=ProjectMemoryLifecycle.CONFIRMED, confidence=0.9, scope='project', evidence_ids=['e1'], created_at=c.now(), updated_at=c.now(), temporal_status={'state':'current'}, metadata={}); r2=ProjectMemoryRecordEnvelope(record_id='r2', record_type='checkpoint_state', key='next', value='S2F-M6', authority=ProjectMemoryAuthority.TEST, lifecycle=ProjectMemoryLifecycle.CONFIRMED, confidence=0.9, scope='project', evidence_ids=['e2'], created_at=c.now(), updated_at=c.now(), temporal_status={'state':'current'}, metadata={}); s.add_record(r1); s.add_record(r2); report=build_conflict_dedupe_preview_report(store=s, candidates=[], clock=c); print(owner_visible_conflict_dedupe_summary(report)); print([r.value for r in s.list_records()])"
```

Expected smoke: `conflict_count > 0`, `blocker_count > 0`, `status=blocked`, record values unchanged.

**Anti-hardcode review:** Preview IDs/counts computed from supplied records; no auto-fix.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
