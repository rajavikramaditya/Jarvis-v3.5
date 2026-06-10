# JARVIS v5 Owner Manual Acceptance Test

Manual acceptance checklist for the v5 daily assistant CLI **before** creating or pushing tag `v5.0.0`.

**Status:** **PENDING OWNER SIGN-OFF** — do not tag until owner completes this checklist.

**Reference commit for tag (when accepted):** `de18452` — `release: certify jarvis v5.0 practical daily assistant`

**Automated gates already passed:** v5 eval 29/29, unit suite 2324 OK, replay 4/4, v4 eval 28/28, post-cert audit PASS_WITH_NOTES.

---

## How to use this document

1. From repository root, run each command below.
2. Compare output to **Expected (agent smoke on 2026-06-09)**.
3. Mark **Pass / Fail** and add notes.
4. Answer the **Owner acceptance questions** at the end.
5. Complete the **Tag decision** section only when you are ready.

Do **not** treat automated agent runs as owner acceptance.

---

## Prerequisites

```bash
cd <repository-root>
python --version   # 3.10+ recommended
```

Optional: if you have runtime data, commands will show non-zero counts. Empty/missing stores are valid for acceptance.

Default store paths (when not overridden):

- `data/runtime/lifecycle_store.json`
- `data/runtime/memory_store.json`
- `data/runtime/autonomy_proposals.json`
- `data/runtime/approvals.json`

---

## Command checklist

### 0. Owner natural command shell (no arguments)

**Command:**

```bash
python main.py
```

**Expected:**

- Opens **natural command shell** at `JARVIS>` prompt
- Title: `JARVIS Natural Command Shell`
- Type natural goals or `show dashboard` / `show status` / etc.
- **No** numbered IVR menu (`1`–`9`)
- **Not** raw `usage: runtime_cli` as the primary experience
- No traceback, no internal object dumps

**Exit test:**

```bash
echo exit | python main.py
```

(or type `exit` at the `JARVIS>` prompt on Windows)

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

---

### 0b. Explicit chat shell

**Command:**

```bash
python main.py chat
```

**Expected:** Same natural shell as section 0. Natural goal returns v4 plan-only output (`Runtime called: no`). `show dashboard` renders v5 dashboard. Exit with `exit`.

Reference transcript: `docs/v5/certification/V5_OWNER_CHAT_DEMO_TRANSCRIPT.md`

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

---

### 0c. Legacy interactive menu (demoted)

**Command:**

```bash
python main.py v5 home
```

**Expected:** Numbered menu still available for inspection workflows. Exit with **0** or `q`. **Not** required as primary owner entry.

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

---

### 1. Launcher help

**Command:**

```bash
python main.py --help
```

**Expected:**

- Mentions JARVIS v3.5 launcher / runtime_cli
- Shows v4 natural goal hint
- Shows v5 daily assistant hint (via stderr summary)
- Lists runtime_cli subcommands (`run-goal`, `inspect-run`, …)
- No traceback

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke (2026-06-09):** OK — launcher help + v4/v5 hints present.

---

### 2. v5 help

**Command:**

```bash
python main.py v5 --help
```

**Expected:**

- Lists: `home`, `dashboard`, `history`, `approvals`, `memory`, `artifacts`, `preferences`, `tasks`, `status`, `task`
- States read-only views by default
- Shared options documented (`--json`, `--limit`, path flags)

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — all subcommands listed.

---

### 3. Dashboard

**Command:**

```bash
python main.py v5 dashboard
```

**Expected:**

- Title: `JARVIS v5 Dashboard`
- Sections: Status, Runs, Approvals, Memory, Artifacts, Active tasks, Pending decisions
- `Recent runs`, `Pending approvals`, `Top tasks`, `Next action`
- Empty store: counts at 0, status explains fresh store — **getting started** block with exact `run-goal` command — **no crash**
- No `DashboardSummary(` or Python object dumps

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — `Runs: 0`, readable sections, `Next action:` present.

---

### 4. History

**Command:**

```bash
python main.py v5 history
```

**Expected:**

- Title: `JARVIS v5 Run History`
- Totals: Total runs, Completed, Failed, Pending/running/paused
- Runs list (or empty)
- Safe with missing store (zeros, no traceback)

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — `Total runs: 0`.

---

### 5. Approvals

**Command:**

```bash
python main.py v5 approvals
```

**Expected:**

- Title: `JARVIS v5 Approval Queue`
- Total items, Pending count
- Items list or `- none`
- **Does not approve or execute anything**

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — `Total items: 0`, `- none`.

---

### 6. Memory

**Command:**

```bash
python main.py v5 memory
```

**Expected:**

- Title: `JARVIS v5 Memory Inspection`
- Total items, Items list or `- none`
- **No memory writes** from this command alone

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — `Total items: 0`.

---

### 7. Artifacts

**Command:**

```bash
python main.py v5 artifacts
```

**Expected:**

- Title: `JARVIS v5 Artifact Browser`
- Total artifacts, Artifacts list or `- none`
- **No artifact mutation**

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — `Total artifacts: 0`.

---

### 8. Preferences

**Command:**

```bash
python main.py v5 preferences
```

**Expected:**

- Title: `JARVIS v5 Owner Preferences`
- Summary line (defaults OK if memory store missing)
- Preferences list with key=value, category, sensitivity
- **No silent preference write** from view command

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — 3 default preferences shown; message about missing memory source.

---

### 9. Tasks and decisions

**Command:**

```bash
python main.py v5 tasks
```

**Expected:**

- Title: `JARVIS v5 Tasks and Decisions`
- Task counts (active/pending)
- Pending decisions count
- Current tasks / Pending decisions sections
- **No task execution**

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — `Tasks: 0`, `Pending decisions: 0`.

---

### 10. System status

**Command:**

```bash
python main.py v5 status
```

**Expected:**

- Title: `JARVIS v5 System Status`
- Health, Status, Summary, Warnings
- Honest unknown/degraded labels when store missing
- Clear enough to judge healthy vs degraded vs unknown

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — `Health: unknown`, summary mentions missing run history source.

---

### 11. Dashboard JSON

**Command:**

```bash
python main.py v5 dashboard --json
```

**Expected:**

- Valid JSON (parseable)
- Structured fields (`run_count`, `status_label`, nested summaries)
- No traceback
- No raw Python repr dumps

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — valid JSON object with counts and nested approval summary.

---

### 12. Lifecycle cancel safety (fake task)

**Command:**

```bash
python main.py v5 task cancel fake-task --reason "owner test"
```

**Expected:**

- Title: `JARVIS v5 Task Control Proposal`
- Action: cancel, Task: fake-task
- Status: `not_found` (or similar safe failure)
- Line: **`No execution performed. Pass --execute to apply through certified runtime.`**
- **No** `Executed: yes`
- **No** store mutation

| Pass | Fail | Notes |
|------|------|-------|
| [ ]  | [ ]  |       |

**Agent smoke:** OK — proposal only, `not_found`, no execution line.

---

## Owner acceptance questions

Answer after running the commands above.

| # | Question | Yes | No | Notes |
|---|----------|-----|-----|-------|
| 1 | Is the output readable? | [ ] | [ ] | |
| 2 | Does the dashboard make sense? | [ ] | [ ] | |
| 3 | Does empty data behave safely? | [ ] | [ ] | |
| 4 | Are history / approvals / memory / artifacts / tasks understandable? | [ ] | [ ] | |
| 5 | Does risky cancel avoid execution? | [ ] | [ ] | |
| 6 | Is the approval boundary clear? | [ ] | [ ] | |
| 7 | Are internal Python objects hidden? | [ ] | [ ] | |
| 8 | Is the CLI usable enough as a first daily assistant dashboard? | [ ] | [ ] | |
| 9 | Is the output too technical? | [ ] | [ ] | |
| 10 | Should `v5.0.0` tag be created/pushed? | [ ] | [ ] | |

**Owner name / date:** ___________________________

**Overall manual acceptance:** [ ] **ACCEPTED**  [ ] **NOT ACCEPTED**

---

## Known limitations (not blockers for v5.0 tag decision)

- Final **visual dashboard UX not decided** — this is a practical CLI first
- CLI only — no web UI, voice, camera/vision, real-time monitoring, robotics
- Default stores may be empty until you run v3.5/v4 workflows that populate `data/runtime/`
- Task lifecycle is **proposal-first**; cancel with `--execute` requires approval when policy requires
- v5 does not replace `python main.py v4 "..."` natural-language entry
- Stage 3 (Voice / Owner Identity) has **not started**

See also: `docs/v5/certification/V5_SYSTEM_CERTIFICATION.md`, `docs/v5/V5_CLI.md`

---

## Tag decision section

**Do not create or push `v5.0.0` until owner marks ACCEPTED above.**

When accepted, recommended tag target:

```bash
git tag -a v5.0.0 de18452 -m "JARVIS v5.0 — Practical Daily Assistant Layer"
# Push only if owner explicitly requests:
# git push origin v5.0.0
```

| Decision | Check |
|----------|-------|
| Owner manual acceptance complete | [ ] |
| Create local tag `v5.0.0` at `de18452` | [ ] |
| Push tag to remote | [ ] (explicit owner request only) |
| Start Stage 3 | [ ] **Must remain unchecked until new owner stage selection** |

**Tag created (date / by):** ___________________________

**Tag pushed (date / remote):** ___________________________

---

## Related documents

- `docs/v5/certification/V5_SYSTEM_CERTIFICATION.md`
- `docs/v5/certification/V5_POST_CERTIFICATION_AUDIT.md`
- `docs/v5/certification/RELEASE_NOTES_v5.0.md`
- `docs/v5/V5_CLI.md`
- `docs/v5/V5_EVAL_SUITE.md`
