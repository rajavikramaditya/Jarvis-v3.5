Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2H-M0 — Normal Chat Entry Audit).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — S2H-M0 |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration |
| **Latest completed checkpoint** | **S2H-M0** — Normal Chat Entry Audit |
| **Latest checkpoint** | **S2H-M0** — Normal Chat Entry Audit |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | **S2H-M1** — Memory Intent Detection Preview |
| **Next allowed action** | Execute **S2H-M1** — Memory Intent Detection Preview |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. S2H-M0 Audit (complete)

Read-only audit of normal chat entry paths. **No runtime behavior change.**

- **Default normal chat:** `python main.py` → v5 `chat_shell` → `process_v4_goal_text` (`input_channel="v4_shell"`)
- **v4 NL goal:** `python main.py v4 "<goal>"` → `_run_v4_pipeline` (`input_channel="v4_cli"`)
- **Safe S2H-M1 seam:** post-pipeline hook in `process_v4_goal_text` before recall/answer render (preview only)
- **Stage 2G baseline:** `memory project-os *` in `text_cli.py` → `project_memory_os_command_surface.py` (unchanged)
- **Audit doc:** `docs/audits/STAGE_2H_NORMAL_CHAT_ENTRY_AUDIT.md`

---

## 3. Stage 2H Roadmap (authorized)

S2H-M1..M6: intent preview → retrieval preview → restricted answer → correction loop → UNKNOWN guard → acceptance demo. Release/tag blocked.

---

## 4. Stage 2G (accepted baseline)

S2G-M7 demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15).

---

## 5. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun in S2H-M0) |
| Targeted S2G-M7 validation | **All targeted suites PASS** (prior) |

---

## 6. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H M1+ implementation** | Per S2H-M1..M6 checkpoints |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 7. Owner-Visible Proof (S2H-M0)

Audit evidence in `docs/audits/STAGE_2H_NORMAL_CHAT_ENTRY_AUDIT.md`. S2G regression commands unchanged:

```bash
python main.py v4 memory project-os status
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
