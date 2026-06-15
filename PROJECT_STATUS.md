Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2H-M1 — Memory Intent Detection Preview).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2H-M1 |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M1** — Memory Intent Detection Preview |
| **Latest checkpoint** | **S2H-M1** — Memory Intent Detection Preview |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | **S2H-M2** — Normal Chat Retrieval Preview |
| **Next allowed action** | Execute **S2H-M2** — Normal Chat Retrieval Preview |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2H-M1 Runtime Change

Read-only normal-chat memory intent preview (flag-gated; answer unchanged; no retrieval; no persistence):

- `python main.py v4 "<goal> --memory-intent-preview"`

Module: `core/services/v4/text_cli.py`

- Preview uses existing `goal_intake_summary` + `memory_decision_summary` only
- Trigger flag: `--memory-intent-preview` (not shown by default)
- **No** retrieval, confirm, persistence, provider/tool/internet, or answer mutation
- **ANTI_HARDCODE review:** preview renders pipeline summary fields only; no invented memory facts

---

## 3. Stage 2H Progress

| Checkpoint | Status |
|------------|--------|
| **S2H-M0** | Complete — normal chat entry audit |
| **S2H-M1** | Complete — memory intent preview (flag-gated) |
| **S2H-M2..M6** | Not started |

---

## 4. Stage 2G (accepted baseline)

S2G-M7 demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15).

---

## 5. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2H-M1) |
| `tests.test_v4_text_cli` | **51/51 PASS** |
| `tests.test_v4_identity_status_state` | **21/21 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **106/106 PASS** |
| Learning Brain eval | **19/19 PASS** (S2H-M1 targeted) |

---

## 6. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H M2+ implementation** | Per S2H-M2..M6 checkpoints |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 7. Owner-Visible Proof (S2H-M1)

```bash
python main.py v4 "What language should you reply to me in? --memory-intent-preview"
python main.py v4 memory project-os status
python -m unittest tests.test_v4_text_cli
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
