Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M3 — Evidence Citation Candidate Runtime).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `bf8d8fe`) |
| **Start HEAD (S2F-M3)** | `bf8d8fe` — `feat: add project memory store loader` |
| **Working tree** | S2F-M3 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M3** — Evidence Citation Candidate Runtime |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M4** — Memory Health Self-Audit Runtime |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M4 — memory health self-audit runtime (blocked until owner directs).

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

**S2F-M3** — Evidence Citation Candidate Runtime

- **Start HEAD:** `bf8d8fe`
- **Files changed:** 3 (`core/services/v4/evidence_citation_runtime.py`, `tests/test_v4_evidence_citation_runtime.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/evidence_citation_runtime.py`
- **Test file:** `tests/test_v4_evidence_citation_runtime.py`
- **API added:** `CitationSourceType`, `CitationBoundaryKind`, `CandidateValidationState`, `CitationEnvelope`, `EvidenceCandidate`, `CandidateValidationResult`, `stable_citation_id`, `stable_candidate_id`, `normalize_citation_text`, `create_citation`, `create_evidence_candidate`, `validate_citation`, `validate_evidence_candidate`, `candidate_to_project_memory_load_result`, `load_candidates_into_store`, `owner_visible_candidate_summary`, `owner_visible_batch_summary`
- **Rules:** citation mandatory; `can_be_truth_now()` always False; provider/tool/internet/API/webpage sources NEEDS_REVIEW + candidate_only; store bridge creates CANDIDATE/NEEDS_REVIEW records only
- **Temporal integration:** S2F-M1 `build_source_temporal_status` / `build_memory_temporal_status`
- **Store integration:** S2F-M2 `ProjectMemoryStore` / `ProjectMemoryLoadResult` bridge
- **Not implemented:** persistence, ingestion, retrieval, UI/CLI, health/self-audit, conflict/dedupe, provider/tool/internet learning
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** validation-only; no auto truth promotion; no hardcoded project answers

**S2F-M2** — Project Memory Store and Evidence Loader

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_evidence_citation_runtime` | **30/30 PASS** |
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M3) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M5+** | Blocked until S2F-M4 complete |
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
4. **S2F-M4** Health Self-Audit Runtime ← **next**
5. **S2F-M5** Conflict + Dedupe Preview
6. **S2F-M6** Ingestion Dry-Run Pipeline
7. **S2F-M7** Owner Review CLI Surface
8. **S2F-M8** Retrieval Discipline Gate
9. **S2F-M9** Tool/Internet Safety Gate
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M3)

**What changed:** Citation-backed evidence candidate runtime; candidates never auto-promote to truth.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_evidence_citation_runtime
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.project_memory_store import ProjectMemoryStore; from core.services.v4.evidence_citation_runtime import create_citation, create_evidence_candidate, load_candidates_into_store, owner_visible_batch_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); cite=create_citation(source_type='repo', source_ref='git:e0c5648', boundary_kind='quote', quote_text='feat: add project memory store loader', line_start=1, line_end=1, clock=c); cand=create_evidence_candidate(candidate_type='checkpoint_evidence', key='S2F-M2', value='Project memory store loader committed', citations=[cite], authority='repo', confidence=0.9, clock=c); s=ProjectMemoryStore(clock=c); print(load_candidates_into_store(s,[cand])); print(owner_visible_batch_summary([cand])); print([r.can_answer_as_truth() for r in s.list_records()])"
```

Expected smoke: computed counts, `valid_count=1`, all `can_answer_as_truth()` False.

**Anti-hardcode review:** Citation validation enforces boundaries; external sources stay candidate-only.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
