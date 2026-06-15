Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2G-M3 — Memory Candidate Review Command Surface).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | 891cb3d — feat: add memory candidate review command surface |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration |
| **Latest completed checkpoint** | **S2G-M3** — Memory Candidate Review Command Surface |
| **Latest checkpoint** | **S2G-M3** — Memory Candidate Review Command Surface |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed action** | Execute **S2G-M4** — Confirmed Memory Retrieval Preview Command |
| **Next allowed checkpoint** | **S2G-M4** — Confirmed Memory Retrieval Preview Command |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## 2. S2G-M3 Runtime Change

**In-memory candidate review command surface** (no persistence, no auto-confirm, no provider/tool/internet calls):

- `python main.py v4 memory project-os candidates --text "<text>"`
- `python main.py v4 memory project-os candidate-details --text "<text>" --index 0`
- `python main.py v4 memory project-os review --text "<text>" --action confirm-first --owner-note "<note>"`

Module: `core/services/v4/project_memory_os_command_surface.py`

- Dry-run ingestion via S2F-M6 `run_ingestion_dry_run_from_text` from explicit `--text` only
- Review session/cards/details via S2F-M7 APIs
- Explicit owner review actions: `confirm-first`, `reject-first`, `defer-first`, `details-only`
- Fresh in-memory `ProjectMemoryStore` for review proof only
- **No** file persistence, default accept-all, tag/release, or cross-invocation candidate queues
- **ANTI_HARDCODE review:** renders dry-run/review/store summary facts only

**Also available:** `memory project-os status` (S2G-M1), `memory project-os demo` (S2G-M2)

---

## 3. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** |
| Learning Brain eval | **19/19 PASS** |
| `tests.test_v4_project_memory_os_command_surface` | **57/57 PASS** |
| Targeted S2F + review CLI | **339/339 + 34/34 PASS** |

---

## 4. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **S2G-M4..M7** | Per roadmap checkpoints |
| **Retrieval preview / answer path / health report commands** | S2G-M4+ |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2G default |

---

## 5. Stage 2F (accepted baseline)

In-memory S2F wiring proven; truth only after explicit owner confirm.

---

## 6. Owner-Visible Proof (S2G-M3)

```bash
python main.py v4 memory project-os candidates --text "Owner review proof memory candidate"
python main.py v4 memory project-os candidate-details --text "Owner review proof memory candidate" --index 0
python main.py v4 memory project-os review --text "Owner review proof memory candidate" --action confirm-first --owner-note "owner confirms demo candidate"
python -m unittest tests.test_v4_project_memory_os_command_surface
```

---

## 7. Status File Rules

- Max **250 lines**; current truth only
