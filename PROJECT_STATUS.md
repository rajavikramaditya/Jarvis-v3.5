Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2G-M1 — Memory OS Status Command Surface).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `eb52494` — `docs: audit stage 2g runtime entrypoints` |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration |
| **Latest completed checkpoint** | **S2F-M10** — Memory OS Implementation Demo (ACCEPTED_WITH_NOTES) |
| **Latest checkpoint** | **S2G-M1** — Memory OS Status Command Surface |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed action** | Execute **S2G-M2** — Memory OS Demo Command Surface |
| **Next allowed checkpoint** | **S2G-M2** — Memory OS Demo Command Surface |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup (S2G-M1)** | **0 deleted** — phantom paths only |

---

## 2. S2G-M1 Runtime Change

**Read-only command:** `python main.py v4 memory project-os status`

- Module: `core/services/v4/project_memory_os_command_surface.py`
- Shows Stage 2F acceptance, S2G progress, S2F module/test availability, PROJECT_STATUS snapshot, discover/LB evidence, release/tag blocked
- **No** persistence, auto-confirm, demo auto-run, or memory mutation
- **ANTI_HARDCODE review:** status renders PROJECT_STATUS + module availability facts only

---

## 3. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3758 OK, 1 skipped** |
| Learning Brain eval | **19/19 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **25/25 PASS** |
| Targeted S2F + demo | **339/339 + 31/31 PASS** |

---

## 4. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **S2G-M2..M7** | Per roadmap checkpoints |
| **Demo/review/retrieval/answer commands** | S2G-M2+ |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2G default |

---

## 5. Stage 2F (accepted baseline)

In-memory S2F wiring proven; truth only after explicit owner confirm.

---

## 6. Owner-Visible Proof (S2G-M1)

```bash
python main.py v4 memory project-os status
python -m unittest tests.test_v4_project_memory_os_command_surface
```

---

## 7. Status File Rules

- Max **250 lines**; current truth only
