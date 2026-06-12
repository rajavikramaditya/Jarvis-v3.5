# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L8-HV — Owner-Visible Evidence Answer Repair).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `ff8a763` — `feat: add local evidence index` |
| **Final HEAD** | `6959860` — `fix: surface evidence in v4 owner answers` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L8 complete + L8-HV patch |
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
| **L8** | `ff8a763` | Complete |
| **L8-HV** | `6959860` | **Complete** — owner-visible evidence answers |
| **L9** | — | **Next** — Graph Memory |

**L8-HV scope:** Route project/status/capability terminal questions to local evidence/status/registry answers. No provider required. No new files.

### Runtime parser fields (status aggregator)

## Current Checkpoint

**Checkpoint ID:** L8 — RAG Evidence System (Learning Brain)

**Status:** **L8 COMPLETE + L8-HV owner-visible repair. Owner-ready intelligence blocked. Stage 3 not started. Do not start L9 until authorized. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

## Last Verified Checkpoint

**Checkpoint ID:** L8-HV — Owner-Visible Evidence Answer Repair

**Result:** 2487 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L8-HV run 2026-06-12

**Status:** **L8-HV COMPLETE — next allowed: L9 — Graph Memory**

**Owner smoke (after fix):** 5/5 PASS — checkpoint, next checkpoint+evidence, v5 tag, graph memory status, capability (no research noise)

**Focused:**

```bash
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_research_workflow
python -m unittest tests.test_v4_identity_status_state
python -m unittest tests.test_v4_evidence_index
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L8-HV files changed:**

- `core/services/v4/semantic_intake.py` (evidence/status/capability routing)
- `core/services/v4/research_workflow.py` (skip irrelevant research)
- `core/services/v4/status_aggregator.py` (snapshot/focus parsing)
- `core/services/v4/response_composer.py` (focused status + evidence render)
- `core/services/v4/text_interface.py` (suppress research noise)
- `tests/test_v4_text_cli.py`
- `PROJECT_STATUS.md`

**New files:** 0.

**Stray test command:** `tests.test_v4_status_aggregator` does not exist — incorrect ad-hoc command, not a blocker.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L9** | Next allowed — not started |
| **User-visible UX** | Status/capability answers improved; broader UX still deferred to L9–L15/O1 |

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

### L8-HV — What changed

- Project/status/capability CLI questions route to `status_request`/`capabilities` with local evidence
- Answers read from `PROJECT_STATUS.md` + evidence index (no hardcoded checkpoint/tag values)
- Research workflow skipped for status/capability answers (no provider-strategy noise)
- Composer renders focused status lines + evidence bundle summary

### How owner can verify

```bash
python main.py v4 "Next allowed checkpoint kya hai aur kis evidence par based hai?"
python main.py v4 "Kya v5.0.0 tag create ho chuka hai? source ke sath jawab do."
python main.py v4 "Kya graph memory implement ho chuki hai?"
python -m unittest tests.test_v4_text_cli
```

### Limitation remaining

- Ambiguous planning-style checkpoint questions may still use casual/plan path
- Dramatic UX polish still deferred to L9–L15/O1

### ANTI_HARDCODE_REVIEW

No hardcoded checkpoint/tag/graph answers; values from PROJECT_STATUS/evidence/registry; composer renderer-only

### SOURCE_OF_TRUTH_REVIEW

PROJECT_STATUS current truth preserved; provider not authority; historical docs lower priority than current status

---

## 9. Status File Rules

Stay concise; replace per checkpoint; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L9 started without authorization.
