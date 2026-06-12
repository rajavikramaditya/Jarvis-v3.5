# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L9 — Graph Memory).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `e210abd` — `fix: surface evidence in v4 owner answers` |
| **Final HEAD** | `ccf3822` — `feat: add local knowledge graph` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L9 — Graph Memory |
| **Next allowed checkpoint** | L10 — Evidence Reranking |
| **Owner acceptance** | **Not accepted** |
| **v5.0.0 tag** | **Blocked** |

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED** — not created, not pushed.

**Owner manual acceptance:** **Pending**

---

## 2. Active Authority

| File | Role |
|------|------|
| `AGENTS.md` | Agent execution rules |
| `PROJECT_STATUS.md` | Current checkpoint, blockers, last verified state |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture reference |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order |

---

## 3. Current Checkpoint State

| Checkpoint | Commit | Status |
|------------|--------|--------|
| **L8** | `ff8a763` | Complete |
| **L8-HV** | `e210abd` | Complete — owner-visible evidence answers |
| **L9** | `ccf3822` | **Complete** — Graph Memory (local knowledge graph) |
| **L10** | — | **Next** — Evidence Reranking |

**L9 scope:** In-memory knowledge graph for dependency/blocker/conflict explanation. No graph DB. No provider. Graph does not override PROJECT_STATUS.

## Current Checkpoint

**Checkpoint ID:** L9 — Graph Memory (Learning Brain)

**Status:** **L9 COMPLETE. Owner-ready intelligence blocked. Stage 3 not started. Do not start L10 until authorized. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

## Last Verified Checkpoint

**Checkpoint ID:** L9 — Graph Memory

**Result:** 2502 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L9 run 2026-06-12

**Status:** **L9 COMPLETE — next allowed: L10 — Evidence Reranking**

**Hash conflict resolved:** PROJECT_STATUS previously cited L8-HV as `6959860`; repository HEAD was `e210abd`. Repository evidence wins.

**Focused:**

```bash
python -m unittest tests.test_v4_knowledge_graph
python -m unittest tests.test_v4_evidence_index
python -m unittest tests.test_v4_planning
python -m unittest tests.test_v4_identity_status_state
python -m unittest tests.test_v4_semantic_lesson_store
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L9 files changed:**

- `core/contracts/v4/knowledge_graph.py` (new)
- `core/services/v4/knowledge_graph.py` (new)
- `tests/test_v4_knowledge_graph.py` (new)
- `core/services/v4/evidence_index.py`
- `core/services/v4/semantic_lesson_store.py`
- `core/services/v4/planning_service.py`
- `core/services/v4/status_aggregator.py`
- `PROJECT_STATUS.md`

**New files:** 3.

**Graph memory summary:** Local in-memory graph with optional JSONL persistence (`data/runtime/v4_knowledge_graph.jsonl`). Seeds from PROJECT_STATUS, roadmap order, evidence index, and lessons. Queries dependency chains, blocker chains, conflicts, and evidence relationships. Historical records deprioritized.

**Node types:** document, checkpoint, file, service, contract, test, capability, blocker, lesson, evidence_source, provider, owner_decision

**Edge types:** depends_on, implemented_by, tested_by, blocked_by, supersedes, source_of_truth_for, historical_reference_to, uses_provider, uses_embedding, requires_approval, verified_by

**Integration:** evidence index emits source/test nodes; lesson store links lessons; planning service adds graph explanation to plans (not roadmap authority); status aggregator surfaces graph limitations/conflicts.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L10** | Next allowed — not started |
| **Ambiguous dependency phrasing** | Some Hindi dependency-only queries may hit clarification path instead of planning graph context |

---

## 6. Current Active Work Path

```
L10 → L11 → L12 → L13 → L14 → L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L9 — What changed

- Added local knowledge graph contracts and in-memory store (no graph DB, no provider)
- Graph explains dependencies, blockers, conflicts, and evidence links from PROJECT_STATUS/roadmap/evidence/lessons
- Status answers include graph authority limitation line; planning can append graph context without choosing roadmap order

### How owner can verify

```bash
python -m unittest tests.test_v4_knowledge_graph
python main.py v4 "Graph memory implement ho chuki hai? evidence ke sath batao."
python main.py v4 "Mere project me L9 kis cheez par depend karta hai?"
```

### Visible result

- Graph memory status reads from PROJECT_STATUS checkpoint table + evidence bundle (not hardcoded)
- Status output includes `Knowledge graph is explanation support only` limitation
- `core/services/v4/knowledge_graph.py` appears in status source paths when graph context is attached

### Limitation remaining

- Graph does not certify completion by itself; PROJECT_STATUS/repo evidence required
- Ambiguous dependency-only queries may require clarification before planning graph context appears
- L10 reranking not implemented

### ANTI_HARDCODE_REVIEW

Files reviewed: knowledge_graph contract/service, evidence_index, semantic_lesson_store, planning_service, status_aggregator, response_composer, semantic_intake, provider_teacher. No fixed checkpoint answers in graph code; graph nodes seeded from PROJECT_STATUS/approved sources; composer renderer-only; provider teacher not authority. Issues fixed: module-reload isinstance guard via to_dict coercion. No new hardcoded owner intelligence.

### SOURCE_OF_TRUTH_REVIEW

PROJECT_STATUS remains current truth; roadmap remains work-order authority; evidence index remains grounding; graph is explanation support only; conflicts surfaced via detect_conflicts; provider not authority.

---

## 9. Status File Rules

Stay concise; replace per checkpoint; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L10 started without authorization.
