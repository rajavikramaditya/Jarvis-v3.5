Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2H-M3 — Restricted Normal Chat Memory Answer).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2H-M3 |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M3** — Restricted Normal Chat Memory Answer |
| **Latest checkpoint** | **S2H-M3** — Restricted Normal Chat Memory Answer |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | **S2H-M4** — Memory Correction Feedback Loop |
| **Next allowed action** | Execute **S2H-M4** — Memory Correction Feedback Loop |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2H-M3 Runtime Change

Flag-gated restricted normal chat memory answer (confirmed-memory-only; not default global behavior):

- `python main.py v4 "<question> --memory-answer --memory-text '<text>' --owner-note '<note>'"`

Module: `core/services/v4/text_cli.py`

- Requires `--memory-answer` + `--memory-text`; optional `--owner-note`
- Reuses S2G-M5 `handle_project_memory_os_answer_command` (in-memory confirm-first + retrieval gate)
- **No** default/global memory answer, persistence, provider/tool/internet
- Returns **UNKNOWN** when no confirmed memory selected
- **ANTI_HARDCODE review:** answer from confirmed record + evidence refs only via existing command surface

Also available: `--memory-intent-preview` (S2H-M1), `--memory-retrieval-preview` (S2H-M2)

---

## 3. Stage 2H Progress

| Checkpoint | Status |
|------------|--------|
| **S2H-M0** | Complete — normal chat entry audit |
| **S2H-M1** | Complete — memory intent preview |
| **S2H-M2** | Complete — normal chat retrieval preview |
| **S2H-M3** | Complete — restricted normal chat memory answer |
| **S2H-M4..M6** | Not started |

---

## 4. Stage 2G (accepted baseline)

S2G-M7 demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15).

---

## 5. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2H-M3) |
| `tests.test_v4_text_cli` | **68/68 PASS** |
| `tests.test_v4_identity_status_state` | **21/21 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **106/106 PASS** |
| Learning Brain eval | **19/19 PASS** (S2H-M3 targeted) |

---

## 6. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H M4+ implementation** | Per S2H-M4..M6 checkpoints |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 7. Owner-Visible Proof (S2H-M3)

```bash
python main.py v4 "What reply language should you use for owner? --memory-answer --memory-text 'Owner reply language preference is Hindi/Hinglish.' --owner-note 'owner confirms'"
python main.py v4 "What language should you reply to me in? --memory-retrieval-preview --memory-text 'Owner likes Hindi replies' --owner-note 'owner confirms'"
python -m unittest tests.test_v4_text_cli
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
