Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (Owner Stage 2H acceptance recorded).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — Stage 2H owner acceptance |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M6** — Human-Visible Normal Chat Acceptance Demo |
| **Latest checkpoint** | **S2H-M6** — Human-Visible Normal Chat Acceptance Demo |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2H acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | None until owner governance decision |
| **Next allowed action** | **OWNER_GOVERNANCE_DECISION_REQUIRED_FOR_NEXT_ROADMAP_STAGE_OR_RELEASE** |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2H-M6** — Stage 2H Normal Chat / Memory OS Acceptance Demo  
**Status:** COMPLETE AND ACCEPTED WITH NOTES — Stage 2F Memory OS baseline preserved; Stage 2H memory integration **ACCEPTED_WITH_NOTES** (2026-06-15)

---

## 2. Owner Stage 2H Acceptance (2026-06-15)

**Stage 2H Normal Chat Memory Integration:** **ACCEPTED_WITH_NOTES**

**Accepted:** memory functionality — intent preview, retrieval preview, restricted confirmed-memory answer, correction feedback, UNKNOWN safety guard (S2H-M0..M6 evidence).

**Not accepted yet:** clean normal chat UX (flag-heavy / technical output in owner-facing replies).

**Next work focus:** **Clean Normal Chat Response Layer** (requires owner governance / roadmap decision before implementation).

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

**Stage 2H memory integration:** **ACCEPTED_WITH_NOTES** — pending Clean Normal Chat Response Layer.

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
| **Next roadmap stage / Clean Normal Chat Response Layer** | **OWNER_GOVERNANCE_DECISION_REQUIRED_FOR_NEXT_ROADMAP_STAGE_OR_RELEASE** |
| **Persistent bulk import / UI / autonomous learning** | Not in current accepted scope |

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
