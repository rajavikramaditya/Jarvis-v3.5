Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M4 — Memory Health Self-Audit Runtime).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `36d46e5`) |
| **Start HEAD (S2F-M4)** | `36d46e5` — `feat: add evidence citation candidate runtime` |
| **Working tree** | S2F-M4 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M4** — Memory Health Self-Audit Runtime |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M5** — Conflict and Dedupe Preview Runtime |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M5 — conflict and dedupe preview runtime (blocked until owner directs).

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

**S2F-M4** — Memory Health Self-Audit Runtime

- **Start HEAD:** `36d46e5`
- **Files changed:** 3 (`core/services/v4/memory_health_audit.py`, `tests/test_v4_memory_health_audit.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/memory_health_audit.py`
- **Test file:** `tests/test_v4_memory_health_audit.py`
- **API added:** `HealthSeverity`, `HealthCategory`, `HealthFinding`, `MemoryHealthReport`, `stable_health_finding_id`, `classify_report_status`, `audit_project_memory_store`, `audit_evidence_candidates`, `detect_duplicate_record_groups`, `detect_basic_candidate_duplicate_groups`, `build_memory_health_report`, `owner_visible_health_summary`, `assert_read_only_audit`
- **Rules:** read-only audit; no auto-fix/mutation/merge/delete; duplicate/conflict preview only
- **Integrations:** S2F-M1 temporal findings; S2F-M2 store audit; S2F-M3 candidate/citation audit
- **Not implemented:** conflict/dedupe resolution, ingestion, retrieval, UI/CLI, provider/tool/internet learning, persistence
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** findings derived from supplied store/candidates only

**S2F-M3** — Evidence Citation Candidate Runtime

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_memory_health_audit` | **31/31 PASS** |
| `tests.test_v4_evidence_citation_runtime` | **30/30 PASS** |
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M4) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M6+** | Blocked until S2F-M5 complete |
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
5. **S2F-M5** Conflict + Dedupe Preview ← **next**
6. **S2F-M6** Ingestion Dry-Run Pipeline
7. **S2F-M7** Owner Review CLI Surface
8. **S2F-M8** Retrieval Discipline Gate
9. **S2F-M9** Tool/Internet Safety Gate
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M4)

**What changed:** Read-only memory health self-audit over in-memory store and candidates; reports findings only.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_memory_health_audit
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.project_memory_store import ProjectMemoryStore; from core.services.v4.evidence_citation_runtime import create_citation, create_evidence_candidate; from core.services.v4.memory_health_audit import build_memory_health_report, owner_visible_health_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); cite=create_citation(source_type='repo', source_ref='git:36d46e5', boundary_kind='quote', quote_text='feat: add evidence citation candidate runtime', line_start=1, line_end=1, clock=c); cand=create_evidence_candidate(candidate_type='checkpoint_evidence', key='S2F-M3', value='Evidence citation candidate runtime committed', citations=[cite], authority='repo', confidence=0.9, clock=c); s=ProjectMemoryStore(clock=c); report=build_memory_health_report(store=s,candidates=[cand],clock=c); print(owner_visible_health_summary(report))"
```

Expected smoke: deterministic summary with `candidate_count=1`, computed finding counts, no raw quote dump, no mutation.

**Anti-hardcode review:** Audit inspects supplied records/candidates; no repair actions.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
