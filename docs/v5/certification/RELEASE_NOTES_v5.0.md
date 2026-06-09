# RELEASE_NOTES_v5.0.md

JARVIS v5.0 — Practical Daily Assistant Layer

**Version:** v5.0  
**Headline:** Practical Daily Assistant Layer  
**Release date:** 2026-06-09  
**Certification:** `docs/v5/certification/V5_SYSTEM_CERTIFICATION.md`  
**Baseline:** JARVIS v3.5.0 certified kernel + v4.0 certified intelligence layer

---

## What Changed from v4.0

v4.0 delivers natural-language planning, research, coding, and learning workflows.

v5 adds a **daily assistant inspection layer** on top without replacing v4 or the v3.5 kernel:

| v4.0 | v5.0 |
|------|------|
| Natural-language goals via `python main.py v4 "..."` | CLI dashboard views via `python main.py v5 ...` |
| Workflow outputs in v4 text interface | Aggregated run/approval/memory/artifact/task/status summaries |
| No unified daily dashboard | Practical CLI dashboard with counts + top items |
| Task control via runtime/v4 paths | Bounded pause/resume/cancel proposals with explicit `--execute` |
| Preferences in scattered stores | Owner preference inspection page (approval-bounded writes) |

v3.5 `run-goal`, v4 `v4`, replay gate, memory, and verification paths are unchanged.

---

## Main CLI Commands

```bash
python main.py v5 dashboard
python main.py v5 history
python main.py v5 approvals
python main.py v5 memory
python main.py v5 artifacts
python main.py v5 preferences
python main.py v5 tasks
python main.py v5 status
python main.py v5 dashboard --json
python main.py v5 --help
```

Task lifecycle (proposal-first):

```bash
python main.py v5 task pause <task_id> --reason "..."
python main.py v5 task resume <task_id> --reason "..."
python main.py v5 task cancel <task_id> --reason "..."
python main.py v5 task cancel <task_id> --reason "..." --execute --approval-id <id>
```

---

## Read-Only Dashboard Behavior

- View commands compose v5 read services over persisted runtime/autonomy/approval/memory stores.
- Missing or empty stores fail safely with honest zero/unknown counts.
- Human output hides internal packets/objects; `--json` emits validated structured summaries.
- Default store paths under `data/runtime/` (override with `--store-path`, `--memory-path`, etc.).

See `docs/v5/V5_CLI.md`.

---

## Lifecycle Control Safety

- Propose by default — no hidden mutation.
- `--execute` required for pause/resume/cancel through certified runtime.
- Cancel execution requires approval when policy requires `--approval-id`.
- Unsupported actions report honestly (`unsupported`, `not_found`, `approval_required`).

---

## Approval Boundaries

- v5 view commands do not approve or execute autonomy proposals.
- Preference changes remain approval-bounded in the service layer.
- v4/v3.5 approval paths unchanged.

---

## Regression Gates

```bash
python scripts/v5_eval_suite.py
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
python scripts/v4_eval_suite.py
```

Certification run (2026-06-09): v5 29/29, unit 2324 OK (1 skipped), replay 4/4, v4 eval 28/28.

---

## Known Limitations

- **Final visual dashboard UX not decided yet** — current interface is a practical CLI; owner-facing look/UX pending discussion
- No web UI, voice, camera/vision, real-time monitoring, or robotics
- No unrestricted autonomy or background mutation from dashboard views
- Lifecycle controls remain approval/boundary gated
- Default stores may be empty until runtime data exists

Full list: certification report section 17.

---

## Next Direction (Master Roadmap)

v5.0 completes Stage 2 — Practical Daily Assistant Layer (`docs/v5/V5_EXECUTION_ORDER.md` Phases 1–11).

Post-v5 work follows `docs/master/JARVIS_MASTER_ROADMAP.md`:

- **Stage 3 — Voice and Owner Identity Layer** is the next roadmap stage, but only after explicit owner approval
- Do not skip dependency order or restart architecture from scratch

No active implementation checkpoint is set until the owner selects the next stage.
