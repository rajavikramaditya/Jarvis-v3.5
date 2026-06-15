Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M7 — Owner Review Control Surface).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `2b10431`) |
| **Start HEAD (S2F-M7)** | `2b10431` — `feat: add knowledge ingestion dry run pipeline` |
| **Working tree** | S2F-M7 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M7** — Owner Review Control Surface |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M8** — Retrieval Discipline Gate |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M8 — retrieval discipline gate (blocked until owner directs).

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

**S2F-M7** — Owner Review Control Surface

- **Start HEAD:** `2b10431`
- **Files changed:** 3 (`core/services/v4/owner_review_control_surface.py`, `tests/test_v4_owner_review_control_surface.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/owner_review_control_surface.py`
- **Test file:** `tests/test_v4_owner_review_control_surface.py`
- **API added:** `OwnerReviewAction`, `OwnerReviewState`, `OwnerDecisionStatus`, `ReviewCandidateCard`, `ReviewCandidateDetails`, `OwnerReviewDecision`, `OwnerReviewDecisionResult`, `OwnerReviewSession`, `stable_review_id`, `create_review_session_from_dry_run`, `create_review_session_from_candidates`, `list_review_candidate_cards`, `get_review_candidate_details`, `build_owner_review_decision`, `apply_owner_review_decision`, `apply_owner_review_batch`, `owner_visible_review_session_summary`, `owner_visible_decision_summary`, `assert_review_read_only_until_decision`, `assert_no_file_persistence_created`
- **Rules:** explicit owner decision required for mutation; no default accept-all; no hidden persistence; external provider/tool/internet/API/webpage candidates blocked from truth until S2F-M9
- **Integrations:** S2F-M6 dry-run; S2F-M1 temporal; S2F-M2 store; S2F-M3 candidates/citations; S2F-M4 health; S2F-M5 conflict/dedupe preview
- **Not implemented:** UI/menu, global CLI wiring, persistence, retrieval, bulk import, provider/tool/internet learning
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** confirm/reject/defer actions only via explicit decision objects; no phrase-table intelligence

**S2F-M6** — Knowledge Ingestion Dry-Run Pipeline

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_owner_review_control_surface` | **37/37 PASS** |
| `tests.test_v4_knowledge_ingestion_dry_run` | **40/40 PASS** |
| `tests.test_v4_memory_conflict_dedupe_preview` | **36/36 PASS** |
| `tests.test_v4_memory_health_audit` | **31/31 PASS** |
| `tests.test_v4_evidence_citation_runtime` | **30/30 PASS** |
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M7) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M9+** | Blocked until S2F-M8 complete |
| **Bulk import** | Blocked until owner review gate explicitly used by future implementation |
| **UI/menu** | Blocked — no global CLI wiring in S2F-M7 |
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
8. **S2F-M8** Retrieval Discipline Gate ← **next**
9. **S2F-M9** Tool/Internet Safety Gate
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M7)

**What changed:** In-memory owner review over dry-run candidates; explicit confirm/reject/defer/etc. decisions only; no UI/CLI/persistence.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_owner_review_control_surface
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.project_memory_store import ProjectMemoryStore; from core.services.v4.knowledge_ingestion_dry_run import run_ingestion_dry_run_from_text; from core.services.v4.owner_review_control_surface import create_review_session_from_dry_run, list_review_candidate_cards, build_owner_review_decision, apply_owner_review_decision, owner_visible_review_session_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); dry=run_ingestion_dry_run_from_text(text='Owner review proof\nThis candidate requires explicit confirmation', source_type='owner_provided_document', source_name='owner-review-proof', clock=c); s=ProjectMemoryStore(clock=c); session=create_review_session_from_dry_run(dry, clock=c); print(list_review_candidate_cards(session)); d=build_owner_review_decision(action='confirm', candidate_ids=[session.candidates[0].candidate_id], owner_note='owner confirms for test', clock=c); print(apply_owner_review_decision(session,s,d,clock=c)); print(owner_visible_review_session_summary(session)); print([r.can_answer_as_truth() for r in s.list_records()])"
```

Expected smoke: cards shown, explicit confirm required, store record added only after decision, `confirmed_count=1`, `can_answer_as_truth()` True for owner-confirmed safe candidate, no persistence.

**Anti-hardcode review:** External candidates blocked from truth; confirm only when `can_confirm` passes all blockers.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
