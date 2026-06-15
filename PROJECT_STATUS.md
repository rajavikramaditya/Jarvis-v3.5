Evidence-based current truth for JARVIS. Last updated: 2026-06-15 (POST-S2F-M0 — Stage 2G Roadmap Amendment).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `ac4c64e` — `fix: align status snapshot parsing with Stage 2F acceptance` |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration (planning) |
| **Latest completed stage** | **Stage 2F** — Memory OS Implementation Wiring |
| **Latest checkpoint** | **POST-S2F-M0** — Stage 2G Roadmap Amendment |
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Owner decision** | `AUTHORIZE_STAGE_2G_HUMAN_VISIBLE_MEMORY_OS_INTEGRATION` |
| **Next allowed action** | Execute **S2G-M0** — Stage 2G Governance and Runtime Entry Audit |
| **Next allowed checkpoint** | **S2G-M0** — Stage 2G Governance and Runtime Entry Audit |
| **Owner release acceptance** | **Pending** — demo accepted; product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

---

## 2. Stage 2G Goal (authorized, not yet implemented)

Make accepted Stage 2F Memory OS **visible in normal JARVIS use**: status, demo, candidate review, retrieval preview, restricted memory-augmented answers with provenance, health/conflict/safety reports — without hidden persistence or autonomous learning.

**Checkpoint order:** S2G-M0 → M1 status → M2 demo → M3 review → M4 retrieval preview → M5 restricted answer → M6 health/conflict/safety report → M7 human-visible acceptance demo.

---

## 3. Test Evidence Summary

| Suite | Result |
|-------|--------|
| Full `unittest discover` | **3733 OK, 1 skipped** (post STATUS_CLI_DRIFT_CLEANUP `ac4c64e`) |
| Learning Brain eval | **19/19 PASS** |
| Targeted S2F suites (M1..M10 + contracts) | **339/339 PASS** |
| `tests.test_v4_memory_os_implementation_demo` | **31/31 PASS** |

---

## 4. Blocked Work

| Blocker | Until |
|---------|-------|
| **v5.0.0 tag / push** | Separate owner release authorization |
| **Product release acceptance** | Owner release decision |
| **S2G runtime integration** | S2G-M0..M7 checkpoints per roadmap |
| **Persistent bulk import** | Not in Stage 2G |
| **UI/menu / graphical browser** | Not in Stage 2G — command surface only |
| **Autonomous internet/tool/provider learning** | Blocked |
| **Embeddings/RAG/vector/graph production** | Blocked |
| **LoRA/QLoRA** | Blocked |

---

## 5. Stage 2F (accepted)

S2F-M1..M10 complete and owner-accepted. In-memory wiring proven via demo harness; truth only after explicit owner confirm; no auto-persist/auto-confirm/tag/release in S2F scope.

---

## 6. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Stage 2F + **Stage 2G** checkpoint order |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |

---

## 7. Owner-Visible Proof (Stage 2F baseline)

```bash
python -m unittest tests.test_v4_memory_os_implementation_demo
python scripts\learning_brain_eval_suite.py
python -c "from core.services.v4.temporal_awareness import FixedTemporalClock; from core.services.v4.memory_os_implementation_demo import run_memory_os_implementation_demo, owner_visible_memory_os_demo_summary; c=FixedTemporalClock('2026-06-15T00:00:00Z'); report=run_memory_os_implementation_demo(clock=c); print(owner_visible_memory_os_demo_summary(report))"
```

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- Historical detail in git history and `docs/audits/*`
