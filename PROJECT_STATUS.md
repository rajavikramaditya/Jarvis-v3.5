Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M8 — Retrieval Discipline Gate).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `a0045fc`) |
| **Start HEAD (S2F-M8)** | `a0045fc` — `feat: add owner review control surface` |
| **Working tree** | S2F-M8 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M8** — Retrieval Discipline Gate |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M9** — Tool/Internet Candidate Safety Gate |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M9 — tool/internet candidate safety gate (blocked until owner directs).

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

**S2F-M8** — Retrieval Discipline Gate

- **Start HEAD:** `a0045fc`
- **Files changed:** 3 (`core/services/v4/memory_retrieval_gate.py`, `tests/test_v4_memory_retrieval_gate.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/memory_retrieval_gate.py`
- **Test file:** `tests/test_v4_memory_retrieval_gate.py`
- **API added:** `RetrievalMode`, `RetrievalScope`, `RetrievalDecisionState`, `RetrievalExclusionReason`, `RetrievalQuery`, `RetrievalCandidateDecision`, `RetrievalResult`, `stable_retrieval_id`, `tokenize_query`, `record_relevance_score`, `authority_rank`, `temporal_rank`, `is_truth_eligible_record`, `build_conflict_blocker_index`, `retrieve_project_memory`, `owner_visible_retrieval_summary`, `explain_selected_record`, `assert_retrieval_read_only`, `assert_no_file_persistence_created`
- **Rules:** read-only; no answer generation; no inject-all-memory; deterministic lexical scoring; context budget enforced; candidates/unconfirmed/provider/tool/internet/inferred records cannot be selected as truth
- **Integrations:** S2F-M7 owner-confirmed records; S2F-M6 dry-run candidates (needs_review); S2F-M1 temporal; S2F-M2 store; S2F-M3 candidates/citations; S2F-M4 health context; S2F-M5 conflict blockers
- **Not implemented:** final answer generation, UI/menu, global CLI wiring, persistence, bulk import, provider/tool/internet learning (S2F-M9)
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** lexical token scoring only; no phrase-table mappings

**S2F-M7** — Owner Review Control Surface

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_memory_retrieval_gate` | **35/35 PASS** |
| `tests.test_v4_owner_review_control_surface` | **37/37 PASS** |
| `tests.test_v4_knowledge_ingestion_dry_run` | **40/40 PASS** |
| `tests.test_v4_memory_conflict_dedupe_preview` | **36/36 PASS** |
| `tests.test_v4_memory_health_audit` | **31/31 PASS** |
| `tests.test_v4_evidence_citation_runtime` | **30/30 PASS** |
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M8) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M10** | Blocked until S2F-M9 complete |
| **Bulk import** | Blocked until owner review gate explicitly used by future implementation |
| **UI/menu** | Blocked — no global CLI wiring in S2F-M8 |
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
6. ~~**S2F-M6** Ingestion Dry-Run Pipeline~~ **COMPLETE**
7. ~~**S2F-M7** Owner Review Control Surface~~ **COMPLETE**
8. ~~**S2F-M8** Retrieval Discipline Gate~~ **COMPLETE**
9. **S2F-M9** Tool/Internet Safety Gate ← **next**
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M8)

**What changed:** Read-only retrieval gate selects eligible confirmed memory with explanations; no answer generation or store mutation.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_memory_retrieval_gate
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.project_memory_store import ProjectMemoryStore, ProjectMemoryRecordEnvelope, ProjectMemoryAuthority, ProjectMemoryLifecycle; from core.services.v4.memory_retrieval_gate import RetrievalQuery, retrieve_project_memory, owner_visible_retrieval_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); s=ProjectMemoryStore(clock=c); r=ProjectMemoryRecordEnvelope(record_id='r-proof', record_type='checkpoint_evidence', key='S2F-M7', value='Owner review control surface completed', authority=ProjectMemoryAuthority.REPO, lifecycle=ProjectMemoryLifecycle.CONFIRMED, confidence=0.95, scope='project', evidence_ids=['e-proof'], created_at=c.now(), updated_at=c.now(), temporal_status={'state':'current'}, metadata={'salience':'critical'}); s.add_record(r); q=RetrievalQuery(query_text='owner review control surface', scope='project', mode='truth', max_records=3, max_evidence_refs=5, relevance_threshold=0.1, include_historical=False, include_candidates=False, require_evidence=True, metadata={}); result=retrieve_project_memory(s,q,clock=c); print(owner_visible_retrieval_summary(result)); print(result.selected_record_ids())"
```

Expected smoke: `selected_count=1`, `r-proof` selected, `why_selected` + evidence refs present, no mutation.

**Anti-hardcode review:** Selection from lexical overlap + eligibility rules only; provider/internet never truth-selected.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
