# JARVIS v5 Owner Experience Gap Audit

**Date:** 2026-06-10  
**Scope:** Forensic audit after failed owner manual acceptance (post interactive-home fix pack `f3a368d`)  
**Rule:** Audit only — no implementation, no tag, no owner acceptance claim

---

## Verdict

```text
FAIL_OWNER_ACCEPTANCE_BLOCKER
```

Automated gates pass. Owner manual acceptance fails on **product experience**, not on command routing or data-layer correctness.

---

## Expected vs Actual

| Dimension | Owner expected | Actual (2026-06-10 evidence) |
|-----------|----------------|------------------------------|
| Entry | JARVIS-style usable assistant / dashboard | Numbered terminal menu (IVR/banking pattern) via `python main.py` and `python main.py v5 home` |
| Interaction | Assistant-like, not menu-driven CLI | Hardcoded choices `1`–`9`, `0` Exit; `Select option (0 exit):` prompt |
| Dashboard | Usable first interface with meaningful state | Text summary blocks; zeros on fresh clone; populated only after runtime data exists |
| Feel | Better than a simple chatbot | Owner reports **worse** than chatbot — menu adds friction without assistant personality |
| Persistence | Stays open as a workspace | Interactive loop exists, but content is still one-shot text views behind numeric picks |
| Natural language | JARVIS understands goals | v5 has **no** NL home; v4 NL remains separate (`python main.py v4 "..."`) |

---

## Required Questions (Evidence-Based Answers)

### 1. Did v5 execution order require a JARVIS-style dashboard, or only a CLI surface?

**Only a CLI surface.**

`docs/v5/V5_EXECUTION_ORDER.md` Phase 9 goal: *"Add simple user-facing commands for dashboard, history, approval, memory, artifacts, and status."* Section 5 explicitly lists **GUI/web dashboard out of scope** (*"CLI-first Stage 2; richer UI may follow later stages"*). Phase 11 acceptance: *"owner can inspect runs, approvals, memory, artifacts, tasks, and status via v5 CLI"* — not a visual or assistant-style UI.

Master roadmap Stage 2 lists *"task dashboard"* and *"approval dashboard"* as concepts, but the **binding execution order** scoped implementation to read-only CLI composition.

### 2. Did certification docs overclaim owner/user readiness?

**Partially yes — wording gap, not technical falsehood.**

`V5_SYSTEM_CERTIFICATION.md` correctly states:

- *"CLI dashboard only; not a web/GUI product"*
- *"Final visual dashboard UX | Not decided yet"*
- *"v4 natural-language entry | Unchanged; v5 does not replace main.py v4"*

But certification also titles the layer *"Practical Daily Assistant"* and claims the owner can use JARVIS daily without reading raw JSON. That language aligns with roadmap *"daily usable assistant"* and blueprint *"Tony Stark JARVIS-like"* north star — **higher experiential expectation than CLI commands deliver**.

Post-cert fix pack (`466a682`, `2ca796e`, `f3a368d`) shifted bare `main.py` toward owner entry, implying owner-ready UX without changing execution-order scope.

### 3. Did tests validate actual owner experience, or only command success?

**Command success only.**

Tests prove: exit code 0, required string tokens, no tracebacks, no `DashboardSummary(` dumps, read-only guarantees, v3.5/v4 routing, empty-store safety.

Tests do **not** prove: subjective JARVIS feel, non-menu interaction, dashboard layout quality, owner satisfaction, or that bare `main.py` is the right primary entry.

### 4. Why did the fix pack produce a numeric menu instead of an assistant-style interface?

The fix pack requirements explicitly mandated:

- interactive terminal dashboard/menu (not web UI)
- numbered menu items 1–9 + 0 Exit
- stay open until owner exits

Implementation in `core/services/v5/cli_home.py` follows that spec literally: `render_home_menu()` + `input_fn("Select option (0 exit):")` + `_view_builders()` keyed by `"1"`…`"9"`.

No v5 module implements assistant-style NL loop, TUI panels, or conversational home. The fix addressed **one-shot exit** and **empty-state text**, not **product identity**.

### 5. Is there any natural-language home/dashboard interaction in v5?

**No.**

- v5 menu item `9` renders static `render_v4_quick_help()` text only.
- Natural-language goals remain on v4: `python main.py v4 "<goal>"` (`core/services/v4/text_cli.py`).
- v5 `dashboard`, `home`, etc. are structured text views over persisted state.

### 6. Is there any TUI/GUI/web dashboard implementation?

**No.**

Repository search finds no Textual, Rich live layout, curses, Flask/FastAPI server, Streamlit, or Gradio in v5 runtime code. `docs/v5/V5_CLI.md` states: *"Terminal UI only; no persistent web dashboard in v5.0."*

All v5 UI is `print()`-based formatting in `cli_render.py`.

### 7. Why does dashboard still feel empty after fresh setup?

On a fresh clone, default stores under `data/runtime/` are missing until first runtime activity (`cli_paths.py` defaults). `RunHistoryIndexService` reports missing source → zeros, `Health: unknown`, getting-started guidance.

This is **honest empty-state behavior** by design (execution order Rule 6: safe fallback). It feels broken to owners expecting a pre-populated assistant workspace, even when technically correct.

**Audit note:** After prior runs exist, dashboard is **not** empty. On 2026-06-10 audit machine, `python main.py v5 dashboard` showed `Runs: 2`, recent run lines, artifacts — store was already populated under `data/runtime/`.

### 8. After `run-goal`, does dashboard correctly show the new run if reopened?

**Yes — when both use the same default store paths.**

Evidence (2026-06-10):

```text
python main.py run-goal read_file README.md --base-dir . --json
→ run_id 90e58ed5-a037-4c17-846b-923947fe2e70 completed

python main.py v5 dashboard
→ Runs: 2 (was 1 before this run)
→ Recent runs includes 90e58ed5-a037-4c17-846b-923947fe2e70 [completed] ...
```

Unit test `test_populated_dashboard_reflects_seeded_run` in `tests/test_v5_daily_use_readiness.py` also seeds a run and asserts `Runs: 1`.

Empty-feel on fresh setup is an **onboarding/UX** issue, not a dashboard indexing bug.

### 9. What does owner acceptance require that current implementation does not satisfy?

Owner acceptance checklist (`V5_OWNER_ACCEPTANCE_TEST.md`) question 8: *"Is the CLI usable enough as a first daily assistant dashboard?"*

Owner verdict: **No** — wants JARVIS-style assistant/dashboard interface, not numeric menu CLI.

Gap list:

- No assistant persona or conversational entry at `python main.py`
- No visual/panel dashboard (only labeled text sections)
- Menu interaction feels like IVR, not JARVIS
- Blueprint/roadmap language ("dashboard", "daily assistant") exceeds delivered CLI UX
- Fix pack optimized for **interactive persistence**, not **product feel**

### 10. Is v5.0.0 tag blocked?

**Yes.**

- Owner manual acceptance: **FAILED** (second attempt, post fix pack)
- `PROJECT_STATUS.md` policy: tag only after owner marks manual acceptance
- Automated certification at `de18452` does not override failed owner sign-off

### 11. What is the minimum correct next step?

**Product decision before any further UI coding.**

Owner must choose one target for `v5.0.0` tag:

1. **Accept CLI-only scope** — retarget owner entry away from IVR menu (e.g. v4 NL + one-shot `v5 dashboard`), update acceptance criteria to match execution order; or  
2. **Require real dashboard UX** — define acceptance bar (TUI panels vs local web), implement as scoped follow-on (likely v5.1), keep tag blocked until owner retest passes.

Do not apply another blind menu/text polish pass.

---

## Evidence From Docs

| Document | Relevant claims |
|----------|-----------------|
| `V5_EXECUTION_ORDER.md` | CLI-first; GUI/web explicitly out of scope; Phase 9 = user-facing CLI commands |
| `V5_SYSTEM_CERTIFICATION.md` | Certified CLI dashboard; visual UX undecided; web out of scope |
| `V5_CLI.md` | Interactive home = numbered menu; terminal only |
| `V5_OWNER_ACCEPTANCE_TEST.md` | Interactive menu expected after fix pack; Q8 asks if CLI is enough as first dashboard |
| `JARVIS_MASTER_ROADMAP.md` Stage 2 | "task dashboard", "daily usable assistant" — conceptual, not CLI-vs-TUI specified |
| `JARVIS_MASTER_BLUEPRINT.md` | Long-term JARVIS OS vision — sets owner mental model far above v5.0 CLI |

**Tension:** Execution order + certification = CLI inspection layer. Blueprint + owner expectation = assistant/dashboard product.

---

## Evidence From Code

### Main launcher routing (`main.py`)

```python
if not argv:
    from core.services.v5.cli_home import run_interactive_home
    return run_interactive_home()
```

Bare `python main.py` **always** enters interactive numeric menu — not runtime help, not v4 NL, not one-shot dashboard.

### v5 home (`cli_home.py`)

- Infinite loop printing banner + `render_dashboard()` + `render_home_menu()`
- Input: single digit → dispatches to pre-bound render functions
- No NL parsing, no command bar, no panel layout

### Dashboard rendering (`cli_render.py`)

- `render_dashboard()`: flat text sections (Status, Runs, counts, Recent runs list)
- Empty: `Status: Ready — fresh store (no runs yet)` + `render_fresh_store_guidance()`
- Populated: run lines with UUIDs and technical summaries

### Store defaults (`cli_paths.py`)

- Defaults: `data/runtime/lifecycle_store.json`, etc.
- Missing files → empty summaries, not errors

---

## Evidence From Tests

| Test module | What it proves | What it misses |
|-------------|----------------|----------------|
| `test_v5_cli_home.py` | Menu renders, exit on `0`/`q`, no traceback, subprocess clean exit | Menu UX quality, JARVIS feel, owner acceptance |
| `test_v5_cli_surface.py` | Each v5 subcommand smoke, JSON mode, empty data, no dumps, routing | Dashboard layout, interactive workflow beyond exit |
| `test_v5_daily_use_readiness.py` | Daily scenarios, populated dashboard after seed, v4/v3.5 compat | Owner subjective usability; bare `main.py` as primary entry |
| `scripts/v5_eval_suite.py` | 29/29 automated scenarios (visibility, safety, compat) | Experience design; NL home |

All targeted tests **OK** on 2026-06-10 audit run (40 tests in home/surface/daily-use; v5 eval 29/29).

---

## Root Cause

All that apply:

```text
A. Missing real dashboard/TUI/GUI design
B. Numeric menu is not acceptable owner UX
C. Empty-store onboarding gap (secondary — fixed partially; still feels empty on fresh clone)
D. Tests validated command success, not owner usability
E. Certification wording overclaimed readiness (relative to owner JARVIS expectation)
F. Product requirements were not explicit enough (CLI scope vs assistant/dashboard vision)
G. Fix pack misdiagnosed failure mode — solved "exits immediately" not "not JARVIS-like"
```

---

## Minimum Fix Options

### Option 1 — Minimal CLI Polish

Improve copy, soften menu labels, add pseudo-conversational prompt (e.g. *"What should we inspect?"*), route typed commands to existing v5 views, keep print-based output.

**Enough for owner acceptance?** **No** — owner already rejected numbered IVR-style menu; copy changes do not deliver JARVIS-style dashboard or assistant feel.

**Effort:** Low | **Risk:** Repeats failed fix-pack pattern

### Option 2 — Real TUI Dashboard

Terminal dashboard with panels/tables (e.g. Textual or Rich Live): status strip, run table, approval/memory side panels, keyboard navigation (`j/k`, `/` search), optional command line — **no banking-style numeric menu**.

**Likely files:** new `core/services/v5/tui_dashboard.py` (or similar), extend `cli_render.py` or replace for TUI, `main.py` routing, `tests/test_v5_tui_dashboard.py`, update `V5_CLI.md` and owner acceptance test.

**Enough for owner acceptance?** **Possibly** — if owner accepts terminal-but-visual dashboard; requires owner sign-off on mockup/wireframe first.

**Risks:** New dependency; Windows terminal compatibility; scope creep vs frozen v3.5/v4; still not NL assistant unless combined with v4 entry.

### Option 3 — Local Web Dashboard

Local browser UI (read-only views over same v5 services): HTTP server on localhost, HTML/JS panels for runs/approvals/memory/status.

**Likely files:** new `core/services/v5/web/` or `apps/owner_dashboard/`, static assets, route handlers, tests, security review (localhost bind only).

**Enough for owner acceptance?** **Most likely** for "dashboard" mental model — but exceeds v5.0 execution-order scope.

**Risks:** Largest scope; security surface; should be **v5.1+** or explicit amendment to execution order; tag `v5.0.0` should remain blocked until owner approves scope.

---

## Recommendation

**Block `v5.0.0` tag. Hold implementation. Obtain owner product decision.**

1. **Revert bare `main.py` IVR menu as primary entry** (or demote to `v5 home` only) until a real dashboard UX exists — the fix pack actively harmed acceptance.  
2. **Interim owner entry:** `python main.py v4 "..."` for assistant interaction + `python main.py v5 dashboard` for inspection (documented, honest).  
3. **If owner requires JARVIS-style dashboard before tag:** pursue **Option 2 (TUI)** for terminal-first alignment, or **Option 3 (local web)** if visual browser dashboard is mandatory — as a **new scoped checkpoint** with updated acceptance criteria, not another menu polish pass.  
4. **Update owner acceptance test** to match chosen scope before any re-test.

Do **not** mark owner accepted. Do **not** start Stage 3. Do **not** push tag.

---

## Audit Commands Run (2026-06-10)

| Command | Result |
|---------|--------|
| `git status` | Untracked `data/` only (runtime artifacts from runs); tracked tree clean |
| `git log --oneline -12` | Latest: `f3a368d` interactive home fix |
| `python main.py v5 dashboard` | Populated: Runs 2, healthy status |
| `python main.py run-goal read_file README.md --base-dir . --json` | Success; new run_id created |
| `python main.py v5 dashboard` (after) | Runs incremented; new run visible |
| `python main.py v5 dashboard --json` | Structured JSON; 2 artifacts, 2 runs |
| `python main.py v5 status` | Health healthy; 2 indexed runs |
| `echo 0 \| python main.py v5 home` | Menu + dashboard preview + clean exit |
| `python scripts/v5_eval_suite.py` | 29/29 pass |
| `unittest` home/surface/daily-use | 40 OK |

---

## Related Commits

| Commit | Note |
|--------|------|
| `de18452` | v5.0 certification (CLI scope) |
| `466a682` / `2ca796e` | First owner entry hotfixes |
| `f3a368d` | Interactive numeric menu — owner rejected |
