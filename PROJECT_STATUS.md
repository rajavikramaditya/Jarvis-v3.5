# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L10 — Evidence Reranking).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `ac9734f` — `fix: surface graph dependency answers` |
| **Final HEAD** | `feat: add evidence reranking` (verify: `git log -1`) |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L10 — Evidence Reranking |
| **Next allowed checkpoint** | L11 — Policy Engine Integration |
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
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order |

---

## 3. Current Checkpoint State

| Checkpoint | Commit | Status |
|------------|--------|--------|
| **L9** | `9228074` | Complete — Graph Memory |
| **L9-HV** | `ac9734f` | Complete — graph dependency answers |
| **L10** | see `git log -1` | **Complete** — Evidence Reranking |
| **L11** | — | **Next** — Policy Engine Integration |

**L10 scope:** Deterministic evidence reranking from keyword, semantic-style, and graph signals. No provider/model reranker. PROJECT_STATUS current evidence outranks stale historical docs.

## Current Checkpoint

**Checkpoint ID:** L10 — Evidence Reranking

**Status:** **L10 COMPLETE. Owner-ready intelligence blocked. Stage 3 not started. Do not start L11 until authorized. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

**Checkpoint ID:** L10 — Evidence Reranking

**Result:** 2525 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L10 run 2026-06-12

**Status:** **L10 COMPLETE — next allowed: L11 — Policy Engine Integration**

**Hash note:** L9-HV recorded as `ac9734f` per repository evidence at L10 start.

**Focused:**

```bash
python -m unittest tests.test_v4_evidence_reranker
python -m unittest tests.test_v4_evidence_index
python -m unittest tests.test_v4_research_workflow
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_knowledge_graph
python -m unittest tests.test_v4_identity_status_state
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L10 files changed:**

- `core/contracts/v4/evidence.py`
- `core/services/v4/evidence_reranker.py` (new)
- `core/services/v4/evidence_index.py`
- `core/services/v4/knowledge_graph.py`
- `core/services/v4/research_workflow.py`
- `core/services/v4/response_composer.py`
- `tests/test_v4_evidence_reranker.py` (new)
- `PROJECT_STATUS.md`

**New files:** 2

**Reranker summary:** `rerank_evidence()` scores keyword, semantic-style, and graph-hint candidates deterministically; returns ranked items, ranking reasons, conflicts, and limitations with `formula_version` 1.0.

**Scoring factors:** source_priority, relevance, recency, verification_status, owner_confirmed_status, exact_current_status_bonus, graph_dependency_bonus (signal only), conflict_penalty, stale_penalty.

**Integration:** evidence_index builds bundles via reranker; knowledge_graph supplies graph relevance hints; research_workflow surfaces ranked local evidence; response_composer renders ranking reasons from supplied bundle only.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L11** | Next allowed — not started |

---

## 6. Current Active Work Path

```
L11 → L12 → L13 → L14 → L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L10 — What changed

- Evidence bundles now include deterministic reranking with visible score reasons
- PROJECT_STATUS current chunks outrank stale/historical docs and vector-only similarity
- Disagreement/priority questions render ranked evidence without provider reranker
- Graph bonus is ranking signal only; conflicts and limitations stay visible

### Owner smoke results

| Query | Result |
|-------|--------|
| Next checkpoint + best evidence | PASS — PROJECT_STATUS ranked first with reasons |
| PROJECT_STATUS vs purana doc priority | PASS — status answer + ranking (no clarification-only block) |
| v5.0.0 tag + reliable evidence | PASS — tag status + ranked PROJECT_STATUS evidence |
| Graph memory + L10/L11 order + ranking | PASS — ranked evidence from PROJECT_STATUS |

### How owner can verify

```bash
python -m unittest tests.test_v4_evidence_reranker
python main.py v4 "Agar PROJECT_STATUS aur purana doc disagree kare to kisko priority milegi?"
python main.py v4 "v5.0.0 tag ka status kya hai aur sabse reliable evidence kya hai?"
```

### Visible result

- Answers include `Evidence ranking (deterministic):` with `#1 chunk score=... reason`
- Line `Ranking formula: 1.0 (no provider/model reranker)`
- Top source is `PROJECT_STATUS.md` for checkpoint/tag/disagreement queries

### Limitation remaining

- Semantic-style candidates use deterministic token overlap, not external vector DB
- Graph ranking bonus does not certify truth; conflicts may still require owner review
- L11 policy engine not implemented

### ANTI_HARDCODE_REVIEW

Files reviewed: evidence_reranker, evidence_index, knowledge_graph, research_workflow, response_composer. No fixed checkpoint/tag/status strings in reranker; ranking from chunk metadata and query; composer renderer-only. PASS.

### SOURCE_OF_TRUTH_REVIEW

PROJECT_STATUS/repo evidence remains current truth; roadmap work-order authority unchanged; graph is ranking signal only; provider not authority; conflicts surfaced. PASS.

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L11 started without authorization.
