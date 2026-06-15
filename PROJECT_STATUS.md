Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M6 — Knowledge Ingestion Dry-Run Pipeline).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `58413f1`) |
| **Start HEAD (S2F-M6)** | `58413f1` — `feat: add memory conflict dedupe preview runtime` |
| **Working tree** | S2F-M6 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M6** — Knowledge Ingestion Dry-Run Pipeline |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M7** — Owner Review Control Surface |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M7 — owner review control surface (blocked until owner directs).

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

**S2F-M6** — Knowledge Ingestion Dry-Run Pipeline

- **Start HEAD:** `58413f1`
- **Files changed:** 3 (`core/services/v4/knowledge_ingestion_dry_run.py`, `tests/test_v4_knowledge_ingestion_dry_run.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/knowledge_ingestion_dry_run.py`
- **Test file:** `tests/test_v4_knowledge_ingestion_dry_run.py`
- **API added:** `IngestionSourceType`, `IngestionStage`, `IngestionQualityState`, `RegisteredIngestionSource`, `SourceChunk`, `QualityGateFinding`, `IngestionDryRunReport`, `stable_ingestion_id`, `normalize_source_text`, `register_source_text`, `register_source_path`, `chunk_source_text`, `create_candidate_from_chunk`, `create_candidates_from_chunks`, `run_quality_gate`, `classify_quality_state`, `build_dry_run_store`, `run_ingestion_dry_run_from_text`, `run_ingestion_dry_run_from_path`, `owner_visible_ingestion_summary`, `assert_dry_run_read_only`
- **Pipeline:** source registration → chunking → citation-backed candidate creation → quality gate → in-memory dry-run store → health summary (S2F-M4) → conflict/dedupe preview (S2F-M5) → owner-visible dry-run report
- **Rules:** dry-run only; explicit single source text/path; `auto_persist=False`; `auto_confirm=False`; no bulk import; no directory scan; no repo scan; no hidden persistence; no auto-save/confirm/merge/resolve
- **Integrations:** S2F-M1 temporal; S2F-M2 store; S2F-M3 candidates/citations; S2F-M4 health; S2F-M5 conflict/dedupe preview
- **Not implemented:** owner review CLI/UI, confirm/reject, retrieval, bulk import, provider/tool/internet learning, persistence
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** conservative candidate values; no factual inference from arbitrary chunk text

**S2F-M5** — Conflict and Dedupe Preview Runtime

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_knowledge_ingestion_dry_run` | **40/40 PASS** |
| `tests.test_v4_memory_conflict_dedupe_preview` | **36/36 PASS** |
| `tests.test_v4_memory_health_audit` | **31/31 PASS** |
| `tests.test_v4_evidence_citation_runtime` | **30/30 PASS** |
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M6) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M8+** | Blocked until S2F-M7 complete |
| **Bulk import** | Blocked until owner review gate (S2F-M7) |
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
6. ~~**S2F-M6** Ingestion Dry-Run Pipeline~~ **COMPLETE**
7. **S2F-M7** Owner Review CLI Surface ← **next**
8. **S2F-M8** Retrieval Discipline Gate
9. **S2F-M9** Tool/Internet Safety Gate
10. **S2F-M10** Implementation Demo

---

## 7. Owner-Visible Proof (S2F-M6)

**What changed:** Dry-run ingestion from explicit source text/path; candidates and previews only; no persistence.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_knowledge_ingestion_dry_run
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.knowledge_ingestion_dry_run import run_ingestion_dry_run_from_text, owner_visible_ingestion_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); text='S2F-M6 dry run proof\nEvidence candidates must remain unconfirmed\nOwner review is required before truth'; report=run_ingestion_dry_run_from_text(text=text, source_type='owner_provided_document', source_name='owner-proof-note', clock=c); print(owner_visible_ingestion_summary(report)); print(report.auto_persist, report.auto_confirm); print([cand.can_be_truth_now() for cand in report.candidates])"
```

Expected smoke: `chunk_count > 0`, `candidate_count > 0`, `auto_persist=False`, `auto_confirm=False`, all `can_be_truth_now()` False, no raw source dump.

**Anti-hardcode review:** Candidates are conservative evidence placeholders; external sources marked candidate-only/needs_review.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
