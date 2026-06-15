Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2H-M2 — Normal Chat Retrieval Preview).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2H-M2 |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M2** — Normal Chat Retrieval Preview |
| **Latest checkpoint** | **S2H-M2** — Normal Chat Retrieval Preview |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | **S2H-M3** — Restricted Normal Chat Memory Answer |
| **Next allowed action** | Execute **S2H-M3** — Restricted Normal Chat Memory Answer |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2H-M2 Runtime Change

Flag-gated normal chat retrieval preview (answer unchanged; no final memory answer; no persistence):

- `python main.py v4 "<question> --memory-retrieval-preview --memory-text '<text>' --owner-note '<note>'"`

Module: `core/services/v4/text_cli.py`

- Requires `--memory-retrieval-preview` + `--memory-text`; optional `--owner-note`
- Uses cleaned user question as retrieval query; in-memory confirm-first + S2F retrieval gate
- **No** answer mutation, answer generation, persistence, provider/tool/internet
- **ANTI_HARDCODE review:** preview renders retrieval gate summary facts only; honest zero-selection when query does not match

Also available: `--memory-intent-preview` (S2H-M1)

---

## 3. Stage 2H Progress

| Checkpoint | Status |
|------------|--------|
| **S2H-M0** | Complete — normal chat entry audit |
| **S2H-M1** | Complete — memory intent preview |
| **S2H-M2** | Complete — normal chat retrieval preview |
| **S2H-M3..M6** | Not started |

---

## 4. Stage 2G (accepted baseline)

S2G-M7 demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15).

---

## 5. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2H-M2) |
| `tests.test_v4_text_cli` | **58/58 PASS** |
| `tests.test_v4_identity_status_state` | **21/21 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **106/106 PASS** |
| `tests.test_v4_memory_retrieval_gate` | **35/35 PASS** |
| Learning Brain eval | **19/19 PASS** (S2H-M2 targeted) |

---

## 6. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H M3+ implementation** | Per S2H-M3..M6 checkpoints |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 7. Owner-Visible Proof (S2H-M2)

```bash
python main.py v4 "What language should you reply to me in? --memory-retrieval-preview --memory-text 'Owner likes Hindi replies' --owner-note 'owner confirms'"
python main.py v4 memory project-os retrieve-preview --text "Owner likes Hindi replies" --query "Hindi replies" --owner-note "owner confirms"
python -m unittest tests.test_v4_text_cli
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
