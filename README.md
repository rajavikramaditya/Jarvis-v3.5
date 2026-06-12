# JARVIS v3.5

Local-first **assistant runtime kernel** — not a chatbot.

Default path: `goal → run → plan → task → action → verification → artifact → memory → reflection`

---

## What JARVIS v3.5 Is

- A **deterministic, read-only runtime** you drive with explicit CLI goals
- Durable runs, artifacts, memory, recall, learning, replay, backup/restore
- Safe filesystem tools inside a `--base-dir` sandbox: `read_file`, `list_folder`
- **No API key required** for the current authoritative operator path

## What It Is Not

- **Not ChatGPT** — no open-ended chat or natural-language reasoning on the default path
- **Not an LLM product yet** — cloud/local LLM integration is **not active** on `run_goal_outcome`
- **Not a voice assistant out of the box** — voice uses fake/test adapters unless wired separately
- **Not broad tool execution** — no shell, file write, or delete on the default safe path

Planning and execution on the default path are **rule-based / read-only**. Embeddings use a deterministic offline fallback unless you add optional provider wiring later.

---

## Requirements

- **Python 3** (3.10+ recommended)
- **No pip install required** for the default runtime (`requirements-core.txt` is stdlib-only)

Optional (do **not** install for normal CLI use):

| File | Purpose |
|------|---------|
| `requirements-core.txt` | Authoritative runtime (stdlib only) |
| `requirements-dev.txt` | Developer pointer (tests use stdlib `unittest`) |

### Environment files

| File | Required? |
|------|-----------|
| `.env` | **No** — not loaded by authoritative runtime (gitignored) |
| `.env.example` | Reference only — placeholders for future optional integrations |

---

## Quick Start

From the repository root:

```bash
# 0. Friendly owner home + dashboard preview (no subcommand)
python main.py

# 1. Daily assistant dashboard
python main.py v5 dashboard

On Windows PowerShell:

```powershell
python main.py
python main.py v5 dashboard
New-Item -ItemType Directory -Force sandbox | Out-Null
Set-Content sandbox\sample.txt "hello"
python main.py run-goal read_file sample.txt --base-dir sandbox --json
python main.py inspect-run <run_id> --json
```

### v3.5 runtime quick start

```bash
mkdir -p sandbox
echo hello > sandbox/sample.txt
python main.py run-goal read_file sample.txt --base-dir sandbox --json
python main.py inspect-run <run_id> --json
```

---

## Supported CLI Commands

Entry points (equivalent):

```bash
python main.py <subcommand> ...
python -m core.services.runtime_cli <subcommand> ...
```

| Subcommand | Purpose |
|------------|---------|
| `v4` | Natural-language v4 assistant — planning, research, coding, learning (`python main.py v4 "..."`) |
| `v5` | Daily assistant CLI dashboard — runs, approvals, memory, artifacts, tasks, status (`python main.py v5 dashboard`) |
| `run-goal` | Full goal-to-outcome lifecycle |
| `inspect-run` | Read-only run / artifact / memory / reflection inspection |
| `health` | Runtime health check |
| `export` / `restore` | Backup and restore JSON stores |
| `diagnose` | Run diagnostics |
| `replay-eval` | Regression replay gate |
| `autonomy` | Approval-first autonomy proposals |

Help:

```bash
python main.py --help
python main.py run-goal --help
python main.py v4 "Jarvis, mere project ka next best step batao."
python -m core.services.runtime_cli --help
```

---

## JARVIS v4 Quick Start

Natural-language assistant layer (certified v4.0) above the frozen v3.5 kernel:

```bash
python main.py v4 "Jarvis, mere project ka next best step batao."
python main.py v4 "Research karke batao best model provider strategy kya hogi."
python main.py v4 "Code me issue dhundo aur fix proposal do."
```

Safety flags:

```bash
python main.py v4 "<goal>" --execute --base-dir <dir>   # continue to v3.5 runtime when approved
python main.py v4 "<coding goal>" --approve             # bounded coding edit approval
python main.py v4 "<correction>" --learn-approve        # store approved learning candidate
```

Risky actions (e.g. delete files) require clarification and approval — JARVIS does not auto-execute destructive operations.

Optional reasoning provider: `docs/v4/PROVIDER_SETUP.md` (not required for tests or default offline use).

Certification: `docs/v4/certification/V4_SYSTEM_CERTIFICATION.md` · Release notes: `docs/v4/certification/RELEASE_NOTES_v4.0.md`

---

## JARVIS v5 Quick Start

Practical daily assistant CLI (certified v5.0) above v3.5 + v4:

```bash
python main.py v5 dashboard
python main.py v5 history
python main.py v5 approvals
python main.py v5 memory
python main.py v5 tasks
python main.py v5 status
python main.py v5 dashboard --json
```

Task lifecycle is **proposal-first** (no mutation without `--execute`):

```bash
python main.py v5 task cancel <task_id> --reason "..."
python main.py v5 task cancel <task_id> --reason "..." --execute --approval-id <id>
```

View commands are read-only. Default stores live under `data/runtime/` (override with `--store-path`, `--memory-path`, etc.).

**Note:** Final visual dashboard UX is not decided yet; this CLI proves data and workflows first.

Certification: `docs/v5/certification/V5_SYSTEM_CERTIFICATION.md` · Release notes: `docs/v5/certification/RELEASE_NOTES_v5.0.md` · Eval: `python scripts/v5_eval_suite.py`

---

Replace `<dir>` with your sandbox directory (must exist; targets must be inside it).

```bash
# Read a file
python main.py run-goal read_file sample.txt --base-dir <dir> --json

# List a folder
python main.py run-goal list_folder . --base-dir <dir> --json

# Inspect a completed run
python main.py inspect-run <run_id> --json

# Replay regression eval
python main.py replay-eval --base-dir <dir> --json
```

Optional isolated store paths (default: `data/runtime/lifecycle_store.json` and `data/runtime/memory_store.json`):

```bash
python main.py run-goal read_file sample.txt \
  --base-dir <dir> \
  --store-path /tmp/jarvis_store.json \
  --memory-path /tmp/jarvis_memory.json \
  --json
```

---

## Reasoning and LLM Status

| Topic | Current behavior |
|-------|------------------|
| LLM / API calls | **None** on default v3.5 path |
| API keys | **Not required** for v3.5 operator CLI |
| v4 reasoning provider | Optional OpenAI-compatible HTTP seam — see `docs/v4/PROVIDER_SETUP.md` |
| Planning | Deterministic draft planners |
| Goals | Structured operations (`read_file`, `list_folder`) — not free text |
| Future LLM | Architecture seams exist; **not enabled** in operator CLI today |

---

## Tests

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
python scripts/v4_eval_suite.py
python scripts/learning_brain_eval_suite.py
```

---

## Documentation

### Active authority (read these first)

Agents and contributors must use **only** these four live authority documents:

| Document | Role |
|----------|------|
| `AGENTS.md` | Agent execution rules |
| `PROJECT_STATUS.md` | Current checkpoint, blockers, last verified state |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term north-star architecture |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Dependency-aware checkpoint order |

Repository evidence wins over docs. All other documentation below is historical or reference unless the master roadmap marks it active for the current checkpoint.

Current v4 implementation follows `docs/v4/V4_EXECUTION_ORDER.md`.

| Document | Role |
|----------|------|
| `ARCHITECTURE_EXECUTION_ORDER.md` | Build order |
| `docs/architecture/` | Architecture and implementation blueprints |
| `docs/certification/` | UAT plan, certification, and release notes |
| `docs/certification/SYSTEM_CERTIFICATION.md` | v3.5.0 base kernel certification |
| `docs/certification/RELEASE_NOTES_v3.5.0.md` | v3.5.0 release notes |
| `docs/audits/` | Hygiene, readiness, and audit reports |
| `docs/v4/V4_VISION.md` | v4.0 vision (planning; extends frozen v3.5 kernel) |
| `docs/v4/V4_ARCHITECTURE_BLUEPRINT.md` | v4.0 architecture (planning only) |
| `docs/v4/V4_EXECUTION_ORDER.md` | v4.0 implementation order (Phases 1–15 complete) |
| `docs/v4/certification/V4_SYSTEM_CERTIFICATION.md` | v4.0 system certification |
| `docs/v4/certification/RELEASE_NOTES_v4.0.md` | v4.0 release notes |
| `docs/v4/PROVIDER_SETUP.md` | v4 optional reasoning provider configuration |
| `docs/v4/GOAL_INTAKE.md` | v4 natural language goal intake (developer demo) |
| `docs/v4/INTENT_CLARIFICATION.md` | v4 intent interpretation and clarification (developer demo) |
| `docs/v4/MEMORY_REASONING.md` | v4 memory-aware reasoning (developer demo) |
| `docs/v4/TEXT_INTERFACE.md` | v4 natural-language CLI (`python main.py v4 ...`) |
| `docs/v4/TOOL_SELECTION.md` | v4 tool selection and risk intelligence (Phase 10) |

---

## Legacy

`python main.py --legacy` is **retired** (exit 1). Use `run-goal` and other `runtime_cli` subcommands instead.
