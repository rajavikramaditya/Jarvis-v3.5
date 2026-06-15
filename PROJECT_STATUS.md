Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2F-M9 — Tool/Internet Candidate Safety Gate).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit (start `1482fbc`) |
| **Start HEAD (S2F-M9)** | `1482fbc` — `feat: add memory retrieval discipline gate` |
| **Working tree** | S2F-M9 files staged after commit |
| **Active stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **S2F-M9** — Tool/Internet Candidate Safety Gate |
| **Owner decision** | `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` |
| **Next allowed checkpoint** | **S2F-M10** — Memory OS Implementation Demo |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** S2F-M10 — Memory OS implementation demo (blocked until owner directs).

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

**S2F-M9** — Tool/Internet Candidate Safety Gate

- **Start HEAD:** `1482fbc`
- **Files changed:** 5 (`core/services/v4/tool_internet_candidate_safety_gate.py`, `tests/test_v4_tool_internet_candidate_safety_gate.py`, `core/services/v4/owner_review_control_surface.py`, `tests/test_v4_owner_review_control_surface.py`, `PROJECT_STATUS.md`)
- **New files count:** 2
- **Runtime module:** `core/services/v4/tool_internet_candidate_safety_gate.py`
- **Test file:** `tests/test_v4_tool_internet_candidate_safety_gate.py`
- **Owner review integration:** `core/services/v4/owner_review_control_surface.py` (minimal S2F-M9 safety gate consult on confirm)
- **API added:** `ExternalSourceKind`, `SafetyGateState`, `SafetyRiskLevel`, `SafetyBlockReason`, `ExternalSourceSafetyFinding`, `CandidateSafetyGateResult`, `SafetyGateBatchReport`, `stable_safety_id`, `classify_external_source_kind`, `is_external_source_kind`, `is_provider_like_source_kind`, `evaluate_citation_safety`, `evaluate_candidate_safety`, `evaluate_candidate_batch_safety`, `owner_visible_safety_summary`, `external_candidate_confirmation_allowed`, `assert_safety_gate_read_only`
- **Rules:** no browsing/tool/provider execution; external evidence candidate-only until explicit owner confirmation; provider/LLM summary cannot own truth; tool/internet/API/webpage needs citation, timestamp/freshness, permission/safety pass, no health/conflict blockers
- **Integrations:** S2F-M7 owner review confirm path; S2F-M8 retrieval remains read-only; S2F-M1..M6 store/candidate/health/conflict/temporal
- **Not implemented:** autonomous learning, browsing, tool execution, provider calls, UI/menu, persistence, S2F-M10 demo
- **Untracked temp JSON/JSONL:** ignored, not loaded as truth, not committed
- **Anti-hardcode review:** safety evaluation from supplied citations/candidates only

**S2F-M8** — Retrieval Discipline Gate

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `tests.test_v4_tool_internet_candidate_safety_gate` | **33/33 PASS** |
| `tests.test_v4_owner_review_control_surface` | **40/40 PASS** |
| `tests.test_v4_memory_retrieval_gate` | **35/35 PASS** |
| `tests.test_v4_knowledge_ingestion_dry_run` | **40/40 PASS** |
| `tests.test_v4_memory_conflict_dedupe_preview` | **36/36 PASS** |
| `tests.test_v4_memory_health_audit` | **31/31 PASS** |
| `tests.test_v4_evidence_citation_runtime` | **30/30 PASS** |
| `tests.test_v4_project_memory_store` | **26/26 PASS** |
| `tests.test_v4_temporal_awareness` | **20/20 PASS** |
| Learning Brain eval (S2F-M9) | **19/19 PASS** |
| `tests.test_v4_project_memory_contracts` | **17/17 PASS** |
| Full `unittest discover` | **Not re-run** — known unrelated failures after Stage 2F authorization |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **S2F-M10 demo** | Blocked until owner directs |
| **Bulk import** | Blocked until owner review gate explicitly used by future implementation |
| **UI/menu** | Blocked — no global CLI wiring |
| **Autonomous internet/tool learning** | Blocked — safety gate evaluates supplied candidates only |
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
9. ~~**S2F-M9** Tool/Internet Safety Gate~~ **COMPLETE**
10. **S2F-M10** Implementation Demo ← **next**

---

## 7. Owner-Visible Proof (S2F-M9)

**What changed:** External/tool/internet candidate safety evaluation; owner review confirm consults safety gate; provider/LLM blocked from truth.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_tool_internet_candidate_safety_gate
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.project_memory_store import ProjectMemoryStore; from core.services.v4.evidence_citation_runtime import create_citation, create_evidence_candidate; from core.services.v4.tool_internet_candidate_safety_gate import evaluate_candidate_safety, owner_visible_safety_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); cite=create_citation(source_type='internet_source', source_url='https://example.com/evidence', source_ref='web:example', boundary_kind='quote', quote_text='External evidence requires owner confirmation', line_start=1, line_end=1, captured_at='2026-06-15T00:00:00Z', observed_at='2026-06-15T00:00:00Z', source_timestamp='2026-06-15T00:00:00Z', clock=c); cand=create_evidence_candidate(candidate_type='external_evidence', key='external_rule', value='External evidence requires owner confirmation', citations=[cite], authority='internet', confidence=0.8, clock=c); s=ProjectMemoryStore(clock=c); r1=evaluate_candidate_safety(cand,store=s,clock=c,owner_confirmation_present=False); r2=evaluate_candidate_safety(cand,store=s,clock=c,owner_confirmation_present=True); print(owner_visible_safety_summary(r1)); print(owner_visible_safety_summary(r2)); print(r1.can_owner_confirm, r2.can_owner_confirm)"
```

Expected smoke: without owner confirmation → reviewable/not confirmable; with owner confirmation → confirmable when citation/freshness pass; `False True`; no web call/persistence.

**Anti-hardcode review:** Provider/LLM permanently blocked from truth; safe internet confirm requires explicit owner decision.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
