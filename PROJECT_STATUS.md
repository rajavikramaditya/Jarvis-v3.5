Evidence-based current truth for JARVIS. Last updated: 2026-06-14 (S2E-M0B-R1-F1 — Minimal v4 Eval and Tag Status Repair).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `d1b1c44` — `docs: restore memory os stage2e authority` |
| **Working tree** | Clean |
| **Active stage** | **Stage 2E** — JARVIS Memory OS Completion (roadmap authorized) |
| **Latest completed checkpoint** | **S2E-M0A** — Mandatory Memory Intelligence Layers Roadmap Amendment |
| **Current checkpoint ID** | **S2E-M0B-R1-F1** — Minimal v4 Eval and Tag Status Repair |
| **Next allowed checkpoint** | **S2E-M0B-R1-F2** — Full Discover Single Run Gate |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** **S2E-M0B-R1-F2** — Full Discover Single Run Gate (after S2E-M0B-R1-F1 commit). **S2E-M1 blocked** until full discover passes once.

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2E S2E-M0..M11) |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| `docs/audits/*` | Historical evidence only — not live status |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2E-M0B-R1-F1** — Minimal v4 Eval and Tag Status Repair (in progress at status write)

- Ambiguous short imperative intake → clarification (not greeting reflex)
- v5.0.0 tag status reads BLOCKED from snapshot table
- Stale `python kya hai` eval expectation reconciled to blank-brain reflex-only contract
- **S2E-M1 not started**

**Prior substrate (summary):** Stage 2A–2D accepted/complete; S2E-M0A roadmap amendment (`19ebb08`); AUTH-RECOVERY-M1 restored Stage 2E line at `d1b1c44`.

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Learning Brain eval | **19/19 PASS** (fresh, 2026-06-14) |
| v4 eval suite | **47/47 PASS** (S2E-M0B-R1-F1 targeted) |
| v5 eval suite | **29/29 PASS** |
| Replay gate | **4/4 PASS** |
| Full `unittest discover` | **NOT RUN** — next gate S2E-M0B-R1-F2 |

**Prior S2D-M7 targeted regression:** 266/266 PASS (historical; git history).

---

## 5. Blocked Work

| Blocker | Detail |
|---------|--------|
| **S2E-M1** | Blocked until S2E-M0B-R1-F2 full discover passes once |
| **L7 / vector memory** | Blocked — owner did not reauthorize L6/L7 line |
| **Provider/vector/RAG/graph as truth** | Blocked |
| **Project Memory OS implementation** | Blocked until S2E-M1 audit + later authorized checkpoints |
| **Bulk import / UI/menu** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** — not created, not pushed |
| **Owner release acceptance** | Pending |

---

## 6. Next Allowed Action

**S2E-M0B-R1-F2 — Full Discover Single Run Gate**

Run full `unittest discover` once after S2E-M0B-R1-F1 commit. Do not start S2E-M1 until green.

**Forbidden now:** L7, S2E-M1, bulk import, Project Memory OS implementation, UI, tag/release, provider/vector/RAG expansion.

---

## 7. Owner-Visible Proof (S2E-M0B-R1-F1)

**What changed:** clarification routing for ambiguous short imperatives; tag status from PROJECT_STATUS snapshot; eval test reconciliation.

**Owner can verify:**

```bash
python main.py v4 "kuch karo"
python main.py v4 "python kya hai"
python main.py v4 "Kya v5.0.0 tag create ho chuka hai? source ke sath jawab do."
python main.py v4 memory teach --type semantic --summary "x" --statement "Owner says x."
python scripts/v4_eval_suite.py
```

**Anti-hardcode review:** Changed intake analyzer structural imperative detection and status snapshot parsing only; no canned factual answers, phrase-table intelligence, or hardcoded v5.0.0-only renderer truth added.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- No long historical checkpoint logs, demo transcripts, or prompt dumps
- Historical detail lives in git history and `docs/audits/*`
