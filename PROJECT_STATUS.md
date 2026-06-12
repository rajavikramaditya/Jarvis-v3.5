Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (PRE-O1-FIX — restore status graph seed and smoke routing).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `8eaa817` — `test: add learning brain certification gates` |
| **Final HEAD** | verify: `git log -1 --oneline` |
| **Working tree** | Clean after commit |
| **Latest verified checkpoint** | L15 — Eval and Certification Hardening (+ PRE-O1-FIX) |
| **Next allowed checkpoint** | O1 — Owner-Visible Acceptance Demo |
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
| **L8** | `ff8a763` | Complete — RAG Evidence System |
| **L8-HV** | `e210abd` | Complete — owner-visible evidence answers |
| **L9** | `9228074` | Complete — Graph Memory |
| **L9-HV** | `ac9734f` | Complete — graph dependency answers |
| **L14** | `9223866` | Complete — Local Model / Adapter Integration |
| **L15** | `8eaa817` | **Complete** — Eval and Certification Hardening |

**L15 scope:** Learning Brain eval suite (19 cases), certification guard tests (24), CLI certification renderer. Weak semantic lesson match requires clarification; does not force answer. No owner acceptance, no v5.0.0 tag, no O1 UI, no model training, no real local model enablement.

## Current Checkpoint

**Checkpoint ID:** L15 — Eval and Certification Hardening (Learning Brain L15)

**Status:** **L15 COMPLETE. Technical Learning Brain certification gates pass. Weak semantic lesson match requires clarification; does not force answer. Stage 3 not started. Owner manual acceptance pending. v5.0.0 tag blocked. Next allowed: O1 owner-visible acceptance demo only.**

---

## 4. Last Verified Test Evidence

**Checkpoint ID:** PRE-O1-FIX — restore status graph seed and smoke routing

**Result:** 2635 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29; Learning Brain eval 19/19 — PRE-O1-FIX run 2026-06-12

**Status:** **PRE-O1-FIX complete — next allowed: O1 — Owner-Visible Acceptance Demo**

**PRE-O1-FIX files changed:**

- `PROJECT_STATUS.md`
- `tests/test_v4_text_cli.py`
- `core/services/v4/semantic_intake.py`

**New files:** 0

**O1 smoke before fix:** weak-lesson and graph-L9 queries clarified or lacked dependency lines; full unittest 6 failures.

**O1 smoke after fix:** weak-lesson shows status/certification + weak-match policy from PROJECT_STATUS; graph L9 shows `depends_on: L9 -> L8`; next step O1; acceptance Pending; tag BLOCKED.

**ANTI_HARDCODE_REVIEW:** semantic_intake routing only; PROJECT_STATUS evidence restoration; no Python hardcoded answers. PASS.

**SOURCE_OF_TRUTH_REVIEW:** PROJECT_STATUS/graph/status paths unchanged in authority model; weak match still non-forcing at runtime. PASS.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **Real local model / TinyLlama** | Disabled until all enablement gates pass |
| **O1** | Next allowed — owner-visible acceptance demo not started |
| **Production model routing** | Not enabled |

---

## 6. Current Active Work Path

```
O1 (next)
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### PRE-O1-FIX — What changed

- Restored L8/L9 checkpoint table rows for graph seeding
- Restored Stage 3 not started phrasing for status parser
- Routed weak-lesson and graph-dependency read-only queries to status/evidence paths
- Updated stale CLI next-checkpoint test expectation to O1

### Limitation remaining

- O1 owner-visible acceptance demo not started
- Owner manual acceptance pending; v5.0.0 tag blocked
- Real local model/TinyLlama disabled

### ANTI_HARDCODE_REVIEW

PRE-O1-FIX: semantic_intake routing only; PROJECT_STATUS evidence restoration; no hardcoded owner-facing answers. PASS.

---

## 9. Status File Rules

Stay concise; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or O1 complete without authorization.
