Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (S2G-M0 — Stage 2G Runtime Entry Audit).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `70c6eec` — `docs: authorize stage 2g human visible memory os integration` |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration |
| **Latest completed checkpoint** | **S2F-M10** — Memory OS Implementation Demo (ACCEPTED_WITH_NOTES) |
| **Latest checkpoint** | **S2G-M0** — Stage 2G Governance and Runtime Entry Audit |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Next allowed action** | Execute **S2G-M1** — Memory OS Status Command Surface |
| **Next allowed checkpoint** | **S2G-M1** — Memory OS Status Command Surface |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |
| **Temp JSONL cleanup (S2G-M0)** | **0 deleted** — untracked `memory_os_confirmation.jsonl` paths absent on disk |

---

## 2. S2G-M0 Audit Summary

- **Primary seam:** `main.py v4` → `text_cli.v4_cli_main` → new `memory project-os` subcommands
- **Audit doc:** `docs/audits/STAGE_2G_RUNTIME_ENTRY_AUDIT.md`
- **Namespace:** `memory project-os *` avoids Stage 2C JSONL command collision
- **S2G-M1 scope:** read-only status command + tests; no persistence
- **ANTI_HARDCODE review:** S2G audit/docs only; command surface must render PROJECT_STATUS and module facts only; no phrase-table truth

---

## 3. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3733 OK, 1 skipped** |
| Learning Brain eval | **19/19 PASS** |
| `tests.test_v4_identity_status_state` + `tests.test_v4_text_cli` | **PASS** (S2G-M0 validation) |
| Targeted S2F + demo | **339/339 + 31/31 PASS** |

---

## 4. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **S2G-M1..M7 implementation** | Per roadmap checkpoints |
| **Persistent bulk import / UI / autonomous learning** | Not in Stage 2G default |

---

## 5. Stage 2F (accepted baseline)

In-memory S2F wiring proven; truth only after explicit owner confirm. Owner-visible proof via demo harness (see audit doc §16).

---

## 6. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Stage 2G order |
| `docs/audits/STAGE_2G_RUNTIME_ENTRY_AUDIT.md` | S2G-M0 entry seam audit |

---

## 7. Owner-Visible Proof (S2G-M0)

Read audit: `docs/audits/STAGE_2G_RUNTIME_ENTRY_AUDIT.md`

```bash
python -m unittest tests.test_v4_identity_status_state tests.test_v4_text_cli
python -m unittest tests.test_v4_memory_os_implementation_demo
python scripts/learning_brain_eval_suite.py
```

---

## 8. Status File Rules

- Max **250 lines**; current truth only
