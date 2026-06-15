Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2H-M6 — Human-Visible Normal Chat Acceptance Demo).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2H-M6 |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M6** — Human-Visible Normal Chat Acceptance Demo |
| **Latest checkpoint** | **S2H-M6** — Human-Visible Normal Chat Acceptance Demo |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2H acceptance** | **OWNER_REVIEW_REQUIRED_FOR_STAGE_2H_ACCEPTANCE** |
| **Next allowed checkpoint** | None until owner Stage 2H acceptance review |
| **Next allowed action** | **OWNER_ACCEPTANCE_REVIEW_REQUIRED_FOR_STAGE_2H** |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2H-M6** — Stage 2H Normal Chat / Memory OS Acceptance Demo  
**Status:** COMPLETE — Stage 2F Memory OS baseline preserved; demo proof recorded; **OWNER_REVIEW_REQUIRED_FOR_STAGE_2H_ACCEPTANCE**

---

## 2. S2H-M6 Acceptance Demo (verify-only)

Owner-visible normal chat memory demo executed on branch `checkpoint-01-semantic-memory-foundation` at HEAD `855b954` (pre-S2H-M6 docs commit). **No runtime code changes.**

| Demo | Proof |
|------|-------|
| Intent preview (`--memory-intent-preview`) | `answer_changed: False`, `retrieval_run: False`, `persistence: False` |
| Retrieval preview (`--memory-retrieval-preview`) | `answer_generation: False`, `selected_count: 1`, no answer body |
| Restricted answer (`--memory-answer`) | `answer_source: confirmed_memory_only`, `persistence: False` |
| Safety guard (`--memory-safety-guard`) | Unsupported query → `UNKNOWN`, `answer_source: none`, `safe_to_answer: false` |
| Correction preview (`--memory-correction-preview`) | `candidate_only: True`, `confirmed_count: 0` |
| Correction confirm (`--memory-correction-confirm`) | `in_memory_only: True`, `persistence: False` |
| Stage 2G regression (`memory project-os status`) | S2F wiring accepted; release tag blocked |

All demos: `provider_tool_internet: False`. No persistence. No tag/release.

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
| **S2H-M6** | Complete — human-visible normal chat acceptance demo |

**Stage 2H implementation:** complete pending owner acceptance review.

---

## 4. Stage 2G (accepted baseline)

S2G-M7 demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15).

---

## 5. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2H-M6) |
| `tests.test_v4_text_cli` | **94/94 PASS** (S2H-M6 targeted) |
| `tests.test_v4_identity_status_state` | **21/21 PASS** (S2H-M6 targeted) |
| Learning Brain eval | **19/19 PASS** (S2H-M6 targeted) |

---

## 6. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H owner acceptance** | **OWNER_ACCEPTANCE_REVIEW_REQUIRED_FOR_STAGE_2H** |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 7. Owner-Visible Proof (S2H-M6)

```bash
python main.py v4 "What language should you reply to me in? --memory-intent-preview"
python main.py v4 "What reply language should you use for owner? --memory-retrieval-preview --memory-text 'Owner reply language preference is Hindi/Hinglish.' --owner-note 'owner confirms'"
python main.py v4 "What reply language should you use for owner? --memory-answer --memory-text 'Owner reply language preference is Hindi/Hinglish.' --owner-note 'owner confirms'"
python main.py v4 "What is owner's favorite color? --memory-answer --memory-text 'Owner reply language preference is Hindi/Hinglish.' --owner-note 'owner confirms' --memory-safety-guard"
python main.py v4 "Correction: owner prefers Hindi/Hinglish replies --memory-correction-preview"
python main.py v4 "Correction: owner prefers Hindi/Hinglish replies --memory-correction-confirm --owner-note 'owner confirms correction candidate'"
python main.py v4 memory project-os status
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
