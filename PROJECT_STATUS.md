Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2G-M4 — Memory OS Retrieval Preview Command).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2G-M4 |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration |
| **Latest completed checkpoint** | **S2G-M4** — Memory OS Retrieval Preview Command |
| **Latest checkpoint** | **S2G-M4** — Memory OS Retrieval Preview Command |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed action** | Execute **S2G-M5** — Restricted Memory-Augmented Answer Path |
| **Next allowed checkpoint** | **S2G-M5** — Restricted Memory-Augmented Answer Path |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2G-M4 Runtime Change

**In-memory confirmed memory retrieval preview command** (no answer generation, no persistence, no provider/tool/internet calls):

- `python main.py v4 memory project-os retrieve-preview --text "<text>" --query "<query>" --owner-note "<note>"`

Module: `core/services/v4/project_memory_os_command_surface.py`

- Dry-run + explicit first-candidate owner confirm into fresh in-memory `ProjectMemoryStore`
- Retrieval preview via S2F-M8 `retrieve_project_memory` + `owner_visible_retrieval_summary`
- Shows selected/excluded memory, why selected, evidence/provenance refs, gate metadata
- **No** final answer generation, file persistence, tag/release, or cross-invocation state
- **ANTI_HARDCODE review:** renders dry-run/review/retrieval summary facts only

**Also available:** `memory project-os status` (S2G-M1), `demo` (S2G-M2), candidate review commands (S2G-M3)

---

## 3. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior S2G-M3 baseline; not rerun in S2G-M4) |
| Learning Brain eval | **19/19 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **73/73 PASS** |
| Targeted S2G-M4 validation | **identity 21/21, retrieval gate 35/35, review 40/40, dry-run 40/40, text_cli 45/45 PASS** |

---

## 4. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **S2G-M5..M7** | Per roadmap checkpoints |
| **Memory-augmented answer path / health report commands** | S2G-M5+ |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2G default |

---

## 5. Stage 2F (accepted baseline)

In-memory S2F wiring proven; truth only after explicit owner confirm.

---

## 6. Owner-Visible Proof (S2G-M4)

```bash
python main.py v4 memory project-os retrieve-preview --text "Owner likes Hindi replies" --query "Hindi replies" --owner-note "owner confirms"
python -m unittest tests.test_v4_project_memory_os_command_surface
```

---

## 7. Status File Rules

- Max **250 lines**; current truth only
