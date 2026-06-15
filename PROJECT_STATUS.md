Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2H-M4 — Memory Correction Feedback Loop).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2H-M4 |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M4** — Memory Correction Feedback Loop |
| **Latest checkpoint** | **S2H-M4** — Memory Correction Feedback Loop |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | **S2H-M5** — Normal Chat Safety Refusal / UNKNOWN Guard |
| **Next allowed action** | Execute **S2H-M5** — Normal Chat Safety Refusal / UNKNOWN Guard |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2H-M4 Runtime Change

Flag-gated normal chat correction feedback (candidate-only by default; explicit in-memory confirm only):

- `python main.py v4 "<correction text> --memory-correction-preview"`
- `python main.py v4 "<correction text> --memory-correction-confirm --owner-note '<note>'"`

Module: `core/services/v4/text_cli.py`

- Preview: dry-run candidate + candidate cards; `confirmed_count: 0`; `candidate_only: True`
- Confirm: explicit first-candidate confirm in fresh in-memory store only (requires `--owner-note`)
- Reuses S2G-M3 candidates/review handlers via import only
- **No** persistence, provider/tool/internet, or default auto-confirm
- **ANTI_HARDCODE review:** renders candidate/review summary facts only

Also available: `--memory-intent-preview`, `--memory-retrieval-preview`, `--memory-answer`

---

## 3. Stage 2H Progress

| Checkpoint | Status |
|------------|--------|
| **S2H-M0** | Complete — normal chat entry audit |
| **S2H-M1** | Complete — memory intent preview |
| **S2H-M2** | Complete — normal chat retrieval preview |
| **S2H-M3** | Complete — restricted normal chat memory answer |
| **S2H-M4** | Complete — memory correction feedback loop |
| **S2H-M5..M6** | Not started |

---

## 4. Stage 2G (accepted baseline)

S2G-M7 demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15).

---

## 5. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2H-M4) |
| `tests.test_v4_text_cli` | **82/82 PASS** |
| `tests.test_v4_identity_status_state` | **21/21 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **106/106 PASS** |
| `tests.test_v4_owner_review_control_surface` | **40/40 PASS** |
| `tests.test_v4_knowledge_ingestion_dry_run` | **40/40 PASS** |
| Learning Brain eval | **19/19 PASS** (S2H-M4 targeted) |

---

## 6. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H M5+ implementation** | Per S2H-M5..M6 checkpoints |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 7. Owner-Visible Proof (S2H-M4)

```bash
python main.py v4 "Correction: owner prefers Hindi/Hinglish replies --memory-correction-preview"
python main.py v4 "Correction: owner prefers Hindi/Hinglish replies --memory-correction-confirm --owner-note 'owner confirms correction candidate'"
python main.py v4 "What reply language should you use for owner? --memory-answer --memory-text 'Owner reply language preference is Hindi/Hinglish.' --owner-note 'owner confirms'"
python -m unittest tests.test_v4_text_cli
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
