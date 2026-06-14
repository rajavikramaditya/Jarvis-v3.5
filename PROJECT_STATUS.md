Evidence-based current truth for JARVIS. Last updated: 2026-06-14 (S2E-M0B-R1-F3/F4 — Memory Path Contract Test Repair).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **HEAD** | `6cbc6ea` — `docs: record full discover gate blocker` (pre-F3/F4 commit) |
| **Working tree** | Clean after F3/F4 commit |
| **Active stage** | **Stage 2E** — JARVIS Memory OS Completion (roadmap authorized) |
| **Latest completed checkpoint** | **S2E-M0B-R1-F3/F4** — Memory Path Contract Test Repair |
| **Current checkpoint ID** | **S2E-M0B-R1-F4** — Working Memory Path Contract Test Repair |
| **Next allowed checkpoint** | **S2E-M0B-R1-F5** — Secondary Full-Discover Failure Isolation |
| **Owner release acceptance** | **Pending** |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

**Next allowed action:** **S2E-M0B-R1-F5** — isolate/repair remaining full-discover clusters. **S2E-M1 blocked** until full discover passes once.

---

## 2. Active Authority

| Source | Role |
|--------|------|
| `PROJECT_STATUS.md` | Current snapshot, blockers, next action |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order (Stage 2E S2E-M0..M11) |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture |
| `AGENTS.md` | Agent execution rules |
| `docs/audits/*` | Historical evidence only — not live status |
| Repository + test output | Wins over docs when they disagree |

---

## 3. Latest Completed Work

**S2E-M0B-R1-F3/F4** — Memory Path Contract Test Repair (combined test-only)

- Root cause: stale Stage 2B/2C tests omitted required `--memory-os-path` for persistent Memory OS teach
- Fixed: `test_v4_memory_confirmation_surface.py` (40 tests) + `test_v4_working_memory_service.py` (`test_previous_teach_command_still_works`)
- **No source changes**
- **S2E-M1 not started**

**S2E-M0B-R1-F2** — Full Discover Single Run Gate (**BLOCKED** at `6cbc6ea`)

- Full discover once: **3394 tests — 33 failures, 4 errors, 1 skipped** (not re-run post-F3/F4)

---

## 4. Test Evidence Summary

| Suite | Result |
|-------|--------|
| `test_v4_memory_confirmation_surface` | **40/40 PASS** |
| `test_v4_working_memory_service` | **48/48 PASS** |
| `test_v4_memory_teach_path_enforcement` | **14/14 PASS** |
| v4 eval suite | **47/47 PASS** |
| Learning Brain eval | **19/19 PASS** |
| Full `unittest discover` | **NOT RE-RUN** — F2 baseline still blocked |

**Remaining full-discover clusters:** `test_v4_knowledge_graph` (4), `test_v5_memory_os_path_surface` (2), `test_v4_learning_brain_certification` (1), `test_v4_reflex_purity` (1 error), `test_v4_runtime_observation_capture` (1 error).

---

## 5. Blocked Work

| Blocker | Detail |
|---------|--------|
| **Full discover** | Not green — do not re-run until remaining clusters repaired |
| **S2E-M1** | Blocked until full discover passes once |
| **Project Memory OS implementation** | Blocked until S2E-M1 + later checkpoints |
| **Bulk import / UI/menu** | Blocked |
| **v5.0.0 tag / release** | **BLOCKED** |
| **Owner release acceptance** | Pending |

---

## 6. Next Allowed Action

**S2E-M0B-R1-F5 — Secondary Full-Discover Failure Isolation** — repair remaining clusters (`knowledge_graph`, `v5_memory_os_path_surface`, `learning_brain_certification`, `reflex_purity`, `runtime_observation_capture`).

**Forbidden now:** S2E-M1, bulk import, Project Memory OS implementation, UI, tag/release, full-discover loops.

---

## 7. Owner-Visible Proof (S2E-M0B-R1-F3/F4)

**What changed:** test-only explicit temp `--memory-os-path` on persistent teach flows; no source edits.

**Owner can verify:**

```bash
python -m unittest tests.test_v4_memory_confirmation_surface
python -m unittest tests.test_v4_working_memory_service
python -m unittest tests.test_v4_memory_teach_path_enforcement
python scripts/v4_eval_suite.py
python scripts/learning_brain_eval_suite.py
```

**Anti-hardcode review:** Test harness only — explicit temp path wiring; no phrase-table intelligence, canned answers, or hidden default persistence paths added.

---

## 8. Status File Rules

- Max target **250 lines**; current truth only
- No long historical checkpoint logs, demo transcripts, or prompt dumps
- Historical detail lives in git history and `docs/audits/*`
