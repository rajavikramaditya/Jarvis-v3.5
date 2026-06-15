Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (Stage 2H Roadmap Amendment).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | pending commit — STAGE_2H_ROADMAP_AMENDMENT |
| **Active stage** | **Stage 2H** — Normal Chat Memory Integration (planning) |
| **Latest completed checkpoint** | **POST-S2G-M0 / S2G-M7** — Stage 2G accepted |
| **Latest checkpoint** | **POST-S2G-M0** — Stage 2H Roadmap Amendment |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner Stage 2G acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed checkpoint** | **S2H-M0** — Normal Chat Entry Audit |
| **Next allowed action** | Execute **S2H-M0** — Normal Chat Entry Audit |
| **Stage 2G command surfaces** | **Accepted** — S2G-M1..M6 verified in S2G-M7 acceptance demo |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup** | **Phantom untracked paths non-blocking; not staged** |

---

## Current Checkpoint

**Checkpoint ID:** **S2F-M10** — Stage 2F Memory OS wiring baseline  
**Status:** COMPLETE AND ACCEPTED

---

## 2. Stage 2H Planning (POST-S2G-M0)

Owner governance decision: **continue next roadmap stage**; release/tag remain blocked separately.

**Stage 2H — Normal Chat Memory Integration:** use accepted Stage 2G command surfaces as safety baseline; introduce restricted normal-chat memory step by step so owner feels memory during normal JARVIS use.

Checkpoint order (roadmap amended; **S2H-M0 not started**):

| Checkpoint | Purpose |
|------------|---------|
| **S2H-M0** | Normal chat entry audit — no behavior change |
| **S2H-M1** | Memory intent detection preview only |
| **S2H-M2** | Normal chat retrieval preview |
| **S2H-M3** | Restricted normal chat memory answer (confirmed only + provenance) |
| **S2H-M4** | Memory correction feedback loop (candidate-only; explicit confirm) |
| **S2H-M5** | Safety refusal / UNKNOWN guard |
| **S2H-M6** | Human-visible normal chat acceptance demo |

**Blocked through Stage 2H:** release/tag, persistent bulk import, autonomous browsing/tool/provider learning, UI/menu browser, graph/vector/RAG production, LoRA/QLoRA, hidden auto-save/confirm, normal chat memory without evidence/provenance.

---

## 3. Stage 2G (accepted baseline)

S2G-M7 acceptance demo complete; owner **ACCEPTED_WITH_NOTES** (2026-06-15). Command surfaces: status, demo, candidates, candidate-details, review, retrieve-preview, answer, owner-report.

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3794 OK, 1 skipped** (prior baseline; not rerun) |
| Learning Brain eval | **19/19 PASS** (prior S2G-M7) |
| `tests.test_v4_project_memory_os_command_surface` | **106/106 PASS** (prior S2G-M7) |
| Targeted S2G-M7 validation | **All targeted suites PASS** (prior) |

---

## 5. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **Stage 2H implementation** | Per S2H-M0..M6 checkpoints |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2H default |

---

## 6. Stage 2F (accepted baseline)

In-memory S2F wiring proven; truth only after explicit owner confirm.

---

## 7. Owner-Visible Proof (S2G-M7 — prior)

```bash
python main.py v4 memory project-os status
python main.py v4 memory project-os demo
python main.py v4 memory project-os owner-report --text "Owner likes Hindi replies" --query "Hindi replies" --owner-note "owner confirms"
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
