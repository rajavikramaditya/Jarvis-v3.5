Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (Stage 2G Owner Acceptance Record).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — STAGE_2G_OWNER_ACCEPTANCE |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration |
| **Latest completed checkpoint** | **S2G-M7** — Human-Visible Memory OS Acceptance Demo |
| **Latest checkpoint** | **S2G-M7** — Human-Visible Memory OS Acceptance Demo |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed action** | **OWNER_GOVERNANCE_DECISION_REQUIRED_FOR_NEXT_ROADMAP_STAGE_OR_RELEASE** |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2G-M7 Acceptance Demo (verify-only)

Human-visible acceptance demo executed for all Stage 2G Memory OS command surfaces. **No runtime code changes.**

Commands verified (in-memory only; no persistence, auto-confirm, provider/tool/internet, tag/release):

- `memory project-os status` — Stage 2F **COMPLETE AND ACCEPTED** / **ACCEPTED_WITH_NOTES** visible
- `memory project-os demo` — verdict **pass**; `auto_persist: False`, `auto_confirm: False`, `release_tag_created: False`
- `memory project-os candidates` — `candidate_only: True`; truth records **0**
- `memory project-os candidate-details` — citation/provenance visible
- `memory project-os review --action confirm-first` — explicit confirm creates in-memory truth (`Store truth record count: 1`)
- `memory project-os retrieve-preview` — selected memory + evidence refs; `provider_tool_internet: False`
- `memory project-os answer` — `answer_source: confirmed_memory_only`; `provider_tool_internet: False`
- `memory project-os owner-report` — health/safety pass; `persistence: False`, `auto_fix: False`

**Also available:** status (S2G-M1), demo (S2G-M2), candidate review (S2G-M3), retrieve-preview (S2G-M4), answer (S2G-M5), owner-report (S2G-M6)

---

## 3. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2G-M7) |
| Learning Brain eval | **19/19 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **106/106 PASS** |
| `tests.test_v4_text_cli` | **47/47 PASS** |
| `tests.test_v4_identity_status_state` | **21/21 PASS** |
| Targeted S2G-M7 validation | **All targeted suites PASS** |

---

## 4. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Next stage / roadmap amendment** | Owner governance decision (`OWNER_GOVERNANCE_DECISION_REQUIRED_FOR_NEXT_ROADMAP_STAGE_OR_RELEASE`) |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2G default |

---

## 5. Stage 2G Owner Acceptance

Owner decision recorded: **Stage 2G Human-Visible Memory OS Integration — ACCEPTED_WITH_NOTES** (2026-06-15).

- S2G-M7 acceptance demo proof complete; all 8 owner-visible commands verified
- Stage 2F **COMPLETE AND ACCEPTED** preserved
- Release/tag remain blocked; owner product release pending
- Next action requires owner governance for next roadmap stage or release

---

## 6. Stage 2F (accepted baseline)

In-memory S2F wiring proven; truth only after explicit owner confirm.

---

## 7. Owner-Visible Proof (S2G-M7)

```bash
python main.py v4 memory project-os status
python main.py v4 memory project-os demo
python main.py v4 memory project-os candidates --text "Owner likes Hindi replies"
python main.py v4 memory project-os candidate-details --text "Owner likes Hindi replies" --index 0
python main.py v4 memory project-os review --text "Owner likes Hindi replies" --action confirm-first --owner-note "owner confirms"
python main.py v4 memory project-os retrieve-preview --text "Owner likes Hindi replies" --query "Hindi replies" --owner-note "owner confirms"
python main.py v4 memory project-os answer --text "Owner likes Hindi replies" --query "What reply language does owner like?" --owner-note "owner confirms"
python main.py v4 memory project-os owner-report --text "Owner likes Hindi replies" --query "Hindi replies" --owner-note "owner confirms"
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
