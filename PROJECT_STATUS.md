# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L8 — RAG Evidence System).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `5749759` — `feat: add semantic vector memory` |
| **Final HEAD** | `7d8efee` — `feat: add local evidence index` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L8 complete (this commit) |
| **Next allowed checkpoint** | L9 — Graph Memory |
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
| **L7** | `5749759` | Complete |
| **L8** | `7d8efee` | **Complete** |
| **L9** | — | **Next** — Graph Memory |

**L8 scope:** Local evidence contracts and approved-source evidence index. Evidence bundles ground project/status/capability/research answers. No web retrieval, whole-repo indexing, vector DB, graph memory, or provider authority.

### Runtime parser fields (status aggregator)

## Current Checkpoint

**Checkpoint ID:** L8 — RAG Evidence System (Learning Brain)

**Status:** **L8 COMPLETE — local evidence index integrated. Owner-ready intelligence blocked. Stage 3 not started. Do not start L9 until authorized. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

## Last Verified Checkpoint

**Checkpoint ID:** L8 — RAG Evidence System

**Result:** 2482 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L8 run 2026-06-12

**Status:** **L8 COMPLETE — next allowed: L9 — Graph Memory**

**Focused:**

```bash
python -m unittest tests.test_v4_evidence_index
python -m unittest tests.test_v4_research_workflow
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_identity_status_state
python -m unittest tests.test_v4_capability_registry
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L8 files changed:**

- `core/contracts/v4/evidence.py` **(new)**
- `core/services/v4/evidence_index.py` **(new)**
- `core/services/v4/research_evidence_source.py`
- `core/services/v4/research_workflow.py`
- `core/services/v4/status_aggregator.py`
- `core/services/v4/capability_registry.py`
- `core/services/v4/response_composer.py`
- `tests/test_v4_evidence_index.py` **(new)**
- `PROJECT_STATUS.md`

**New files:** exactly 3.

**Stray test command:** `tests.test_v4_status_aggregator` does not exist — incorrect ad-hoc command, not a blocker.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner-ready intelligence** | Blocked — evidence supports claims, not truth by itself |
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L9** | Next allowed — not started |
| **User-visible UX** | Evidence index behind workflows; dramatic UX change deferred to L9–L15/O1 |

---

## 6. Current Active Work Path

```
L9 → L10 → L11 → L12 → L13 → L14 → L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L8 — What changed

- `EvidenceChunk` / `EvidenceBundle` contracts with schema_version, provenance, permission_level
- `LocalEvidenceIndex` indexes approved local sources only (no whole-repo, no web)
- Research workflow merges local evidence for project/checkpoint queries
- Status aggregator and capability registry attach evidence references
- Response composer renders evidence summaries only when supplied

### How owner can verify

```bash
python -m unittest tests.test_v4_evidence_index
python -m unittest tests.test_v4_research_workflow
python -m unittest discover -s tests -p "test_*.py"
```

**Visible results:** 13 evidence-index tests pass; full suite 2482 OK.

### Limitation remaining

- No live web retrieval or whole-repo indexing
- User-facing UX may not look dramatically different until L9–L15/O1
- Owner acceptance and v5.0.0 tag still blocked

### EVIDENCE_INDEX summary

Deterministic markdown/JSON chunking; token-overlap search; priority ranking (PROJECT_STATUS highest); conflicts and limitations surfaced in bundles.

### APPROVED_SOURCES

`PROJECT_STATUS.md`, `AGENTS.md`, `docs/master/JARVIS_MASTER_ROADMAP.md`, `docs/master/JARVIS_MASTER_BLUEPRINT.md`, `core/storage/default_capabilities.json`, `core/storage/default_identity_state.json`

### ANTI_HARDCODE_REVIEW

**Reviewed:** evidence.py, evidence_index, research_evidence_source, research_workflow, status_aggregator, capability_registry, response_composer, provider_teacher, semantic_intake, semantic_lesson_store

**Fixed:** None required

**Confirmation:** No new hardcoded intelligence; composer renderer-only

### SOURCE_OF_TRUTH_REVIEW

PROJECT_STATUS current sections outrank historical docs; provider output not authority; evidence supports claims only

### SCHEMA_PERMISSION_PROVENANCE_CHECK

`EvidenceChunk`/`EvidenceBundle` schema_version 1.0; permission_level required; provenance on all chunks/bundles

---

## 9. Status File Rules

Stay concise; replace per checkpoint; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L9 started without authorization.
