# USER_RUN_READINESS_REPORT.md

JARVIS v3.5 — User Run Readiness Audit

**Date:** 2026-06-08 (refreshed post-hygiene cleanup)  
**Scope:** Audit + hygiene verification (no feature work)  
**Sources:** repository inspection, live CLI commands, import scan, `PROJECT_STATUS.md`, `README.md`, `docs/audits/REPOSITORY_HYGIENE_AUDIT.md`

---

## Environment Findings

### Env files

| Path | In git | Loaded by authoritative runtime? |
|------|--------|----------------------------------|
| `.env.example` | Yes | **No** — reference placeholders only |
| `.env` (repo root) | No (`.gitignore`) | **No** — not loaded; removed during hygiene cleanup if present |

Legacy `ai/.env`, root `config.py`, and removed module trees (`ai/`, `modules/`, `plugins/`, `agents/`) were **deleted** during pre-freeze hygiene (2026-06-08). Runtime config uses CLI flags and default JSON store paths under `data/runtime/`.

### Active configuration

| File | Role |
|------|------|
| `core/contracts/config.py` | Foundation contract (validation shape); no `.env` reads |
| CLI defaults | `data/runtime/lifecycle_store.json`, `data/runtime/memory_store.json` |

---

## Dependency Findings

### Requirements split (current)

| File | Purpose |
|------|---------|
| `requirements.txt` | Pointer to `requirements-core.txt` |
| `requirements-core.txt` | Authoritative runtime — **stdlib only** |
| `requirements-dev.txt` | Developer/CI pointer (unittest stdlib) |
| `requirements-legacy.txt` | Optional legacy voice/automation packages — **not used by `main.py`** |

### Import scan (`core/`)

- Runtime kernel uses **Python standard library only** (plus internal `core.*`).
- No third-party provider imports on the authoritative path.
- Fresh clone needs **Python 3.10+** only for default CLI; no pip install required.

---

## main.py Result

| Command | Exit | Result |
|---------|------|--------|
| `python main.py --help` | 0 | Shows `runtime_cli` help with launcher summary |
| `python main.py run-goal --help` | 0 | Shows `run-goal` subcommand help (forwarded to `runtime_cli`) |
| `python main.py` (no args) | 0 | Shows `runtime_cli --help` with launcher hint |
| `python main.py run-goal read_file sample.txt --base-dir <dir> --json` | 0 | Full lifecycle success |

**Conclusion:** `main.py` is the documented operator launcher. Valid goals require `--base-dir` and structured operations (`read_file`, `list_folder`).

---

## Runtime CLI Result

| Command | Exit | Result |
|---------|------|--------|
| `python -m core.services.runtime_cli --help` | 0 | Lists all subcommands |
| `python -m core.services.runtime_cli run-goal --help` | 0 | Correct subcommand help |

**Recommended entry:**

```bash
python main.py run-goal read_file sample.txt --base-dir <sandbox_dir> --json
```

---

## Reasoning Backend Reality

| Question | Answer |
|----------|--------|
| Real LLM on default path? | **No** |
| API keys required? | **No** |
| Planning / execution | Deterministic, read-only |
| Embeddings | Deterministic SHA256 fallback by default |
| Voice on operator CLI | Fake/null adapters only |

---

## What Works

| Capability | Entry |
|------------|-------|
| Read-only goals | `run-goal read_file` / `list_folder` with `--base-dir` |
| Full lifecycle | goal → run → plan → task → action → verification → artifact → memory → reflection |
| Inspection | `inspect-run`, `health`, `diagnose` |
| Backup/restore | `export`, `restore` |
| Regression | `replay-eval` + `scripts/ci_replay_gate.py` |
| Autonomy | `autonomy` subcommands (approval-first) |

See `README.md` and `docs/certification/USER_ACCEPTANCE_TEST_PLAN.md` for operator scenarios.

---

## What Does Not Work (by design)

| Expectation | Reality |
|-------------|---------|
| ChatGPT-style chat | Not supported |
| Free-text goals | Structured operations only |
| LLM / API reasoning | Not on authoritative path |
| Broad tool execution | Read-only FS tools in sandbox |
| Real voice hardware | Bridge + fake adapters only |

---

## User Readiness Verdict

### **B. OPERATOR READY (documented)**

| Criterion | Met? |
|-----------|------|
| `main.py` runs with correct args | Yes |
| Dependencies documented | Yes — `requirements-core.txt` stdlib-only |
| Sample command succeeds | Yes |
| Capability limits documented | Yes — README + this report |
| Operator onboarding | Yes — README quick start + help forwarding |

Not **A (USER READY)** as a consumer chat product (no LLM, no conversational UI).

---

## Hygiene Cleanup (2026-06-08)

Per `docs/audits/REPOSITORY_HYGIENE_AUDIT.md`:

- Removed dead tracked files (`service/`, root `config.py`, `modelfile`, stale `projects/` fixtures, `tools/*`, `data/semantic_tests.json`)
- Removed stale local artifacts (legacy dir bytecode, `desktop.ini`, orphaned `.env`)
- Tracked `AGENTS.md`; organized docs under `docs/architecture/`, `docs/certification/`, `docs/audits/`
- Added `uat_round1/` to `.gitignore`

---

## Verification Commands

```bash
python main.py --help
python main.py run-goal --help
python main.py run-goal read_file sample.txt --base-dir <temp> --json
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

---

## Document References

| Document | Role |
|----------|------|
| `README.md` | Operator quick start |
| `docs/certification/USER_ACCEPTANCE_TEST_PLAN.md` | Acceptance scenarios |
| `docs/certification/UAT_ROUND1_REPORT.md` | UAT Round 1 execution record |
| `docs/certification/UAT_ROUND1_FIX_REPORT.md` | UAT fix record (CR-03 UTF-8) |
| `docs/audits/REPOSITORY_HYGIENE_AUDIT.md` | Pre-freeze hygiene audit |
