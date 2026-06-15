Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2H-M5 — Normal Chat Safety Refusal / UNKNOWN Guard).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2H-M5 |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M5** — Normal Chat Safety Refusal / UNKNOWN Guard |
| **Latest checkpoint** | **S2H-M5** — Normal Chat Safety Refusal / UNKNOWN Guard |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | **S2H-M6** — Human-Visible Normal Chat Acceptance Demo |
| **Next allowed action** | Execute **S2H-M6** — Human-Visible Normal Chat Acceptance Demo |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2H-M5** — Normal Chat Safety Refusal / UNKNOWN Guard  
**Status:** COMPLETE (pending owner commit acceptance)

---

## 2. S2H-M5 Runtime Change

Flag-gated normal chat memory safety guard with `--memory-answer`:

- `python main.py v4 "<query> --memory-answer --memory-text '<text>' [--owner-note '<note>'] [--memory-safety-guard]"`

Module: `core/services/v4/text_cli.py`

- **Flag:** `--memory-safety-guard` (optional; appends safety block)
- **UNKNOWN guard:** missing/unselected/unconfirmed/unsupported memory → `UNKNOWN`, `answer_source: none`, honest reason, no invented facts
- **Safety block fields:** `memory_selected`, `confirmed_memory_only`, `conflict_detected`, `safe_to_answer`, `unknown_guard_triggered`, `reason`
- **Topic guard:** substantive query tokens must overlap supplied memory text; prevents loose retrieval-only answers (e.g. favorite color vs language memory)
- Reuses S2G-M5 answer handler via import only; no retrieval gate or command surface changes
- **No** persistence, provider/tool/internet, or default/global memory answering
- **ANTI_HARDCODE review:** renders handler summary + deterministic token overlap guard only; no owner-facing fixed truths

Also available: `--memory-intent-preview`, `--memory-retrieval-preview`, `--memory-correction-preview`, `--memory-correction-confirm`

---

## 3. Stage 2H Progress

| Checkpoint | Status |
|------------|--------|
| **S2H-M0** | Complete — normal chat entry audit |
| **S2H-M1** | Complete — memory intent preview |
| **S2H-M2** | Complete — normal chat retrieval preview |
| **S2H-M3** | Complete — restricted normal chat memory answer |
| **S2H-M4** | Complete — memory correction feedback loop |
| **S2H-M5** | Complete — normal chat safety refusal / UNKNOWN guard |
| **S2H-M6** | Not started |

---

## 4. Stage 2G (accepted baseline)

S2G-M7 demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15).

---

## 5. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2H-M5) |
| `tests.test_v4_text_cli` | **94/94 PASS** |
| `tests.test_v4_identity_status_state` | **21/21 PASS** |
| Learning Brain eval | **19/19 PASS** (S2H-M5 targeted) |

---

## 6. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H M6 acceptance demo** | Per S2H-M6 checkpoint |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 7. Owner-Visible Proof (S2H-M5)

```bash
python main.py v4 "What is owner's favorite color? --memory-answer --memory-text 'Owner reply language preference is Hindi/Hinglish.' --owner-note 'owner confirms' --memory-safety-guard"
python main.py v4 "What reply language should you use for owner? --memory-answer --memory-text 'Owner reply language preference is Hindi/Hinglish.' --owner-note 'owner confirms' --memory-safety-guard"
python -m unittest tests.test_v4_text_cli
```

Unsupported query → `UNKNOWN`, `answer_source: none`, `safe_to_answer: false`. Supported query → restricted answer, `safe_to_answer: true`.

---

## 8. Status File Rules

- Max **250 lines**; current truth only
