Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2G-M6 — Memory OS Owner Report Command).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2G-M6 |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration |
| **Latest completed checkpoint** | **S2G-M6** — Memory OS Owner Report Command |
| **Latest checkpoint** | **S2G-M6** — Memory OS Owner Report Command |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed action** | Execute **S2G-M7** — Human-Visible Memory OS Acceptance Demo |
| **Next allowed checkpoint** | **S2G-M7** — Human-Visible Memory OS Acceptance Demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2G-M6 Runtime Change

**In-memory health/conflict/safety owner report command** (read-only, no auto-fix, no persistence, no provider/tool/internet):

- `python main.py v4 memory project-os owner-report --text "<text>" --query "<query>" --owner-note "<note>"`

Module: `core/services/v4/project_memory_os_command_surface.py`

- Dry-run + explicit first-candidate owner confirm into fresh in-memory `ProjectMemoryStore`
- S2F-M4 health audit, S2F-M5 conflict/dedupe preview, S2F-M9 safety gate (supplied candidate/evidence only)
- Optional retrieval gate summary when `--query` provided
- **No** auto-fix, file persistence, answer generation, tag/release, or cross-invocation state
- **ANTI_HARDCODE review:** renders health/conflict/safety/retrieval summary facts only

**Also available:** status (S2G-M1), demo (S2G-M2), candidate review (S2G-M3), retrieve-preview (S2G-M4), answer (S2G-M5)

---

## 3. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2G-M6) |
| Learning Brain eval | **19/19 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **106/106 PASS** |
| Targeted S2G-M6 validation | **text_cli 47/47, identity 21/21, health 31/31, conflict 36/36, safety 33/33, retrieval 35/35, review 40/40 PASS** |

---

## 4. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **S2G-M7** | Per roadmap checkpoint |
| **Acceptance demo / global memory answer** | S2G-M7+ |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2G default |

---

## 5. Stage 2F (accepted baseline)

In-memory S2F wiring proven; truth only after explicit owner confirm.

---

## 6. Owner-Visible Proof (S2G-M6)

```bash
python main.py v4 memory project-os owner-report --text "Owner likes Hindi replies" --query "Hindi replies" --owner-note "owner confirms"
python -m unittest tests.test_v4_project_memory_os_command_surface
```

---

## 7. Status File Rules

- Max **250 lines**; current truth only
