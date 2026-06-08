# USER_RUN_READINESS_REPORT.md

JARVIS v3.5 — User Run Readiness Audit

**Date:** 2026-06-08  
**Scope:** Audit only (no feature work)  
**Sources:** repository inspection, live CLI commands, import scan, `PROJECT_STATUS.md`, `AGENTS.md`

---

## Environment Findings

### Env files discovered (on disk)

| Path | In git | Loaded by authoritative runtime? |
|------|--------|----------------------------------|
| `.env` (repo root) | No (`.gitignore`) | **No** — no `load_dotenv` / env reads in `core/` |
| `ai/.env` | No (`.gitignore`) | **No** — `ai/` package removed; file is orphaned |

Both files may contain legacy keys (e.g. cloud LLM provider variables). **They are not used** by `main.py` → `runtime_cli` → `run_goal_outcome()`.

### Legacy configuration

| File | Role today |
|------|------------|
| `config.py` | Legacy operator config (app paths, empty API key placeholders). **Not imported** by `core/` services on the authoritative path. |
| `core/contracts/config.py` | Foundation **contract only** (validation shape); no `.env` reads per file contract. |

### Duplicate / conflicting setup

- **Three parallel config stories:** gitignored `.env` files, legacy `config.py`, and runtime CLI defaults (`data/runtime/*.json`).
- **requirements.txt** targets deleted legacy stack (voice/automation), not the current runtime kernel.
- **No README** or operator quick-start in repository root.
- **`python main.py run-goal --help`** shows `jarvis` top-level help, not `run-goal` subcommand help (argparse consumes `--help` in `main.py` before delegating to `runtime_cli`).

---

## Dependency Findings

### Declared dependencies

**`requirements.txt`** (only dependency manifest):

```text
pyttsx3
SpeechRecognition
pyaudio
pyautogui
sentence-transformers
```

No `pyproject.toml`, no `setup.py`, no pinned versions.

### Import scan (authoritative `core/` path)

- Runtime kernel uses **Python standard library only** (plus internal `core.*` modules).
- No imports of `openai`, `anthropic`, `groq`, `ollama`, `httpx`, `requests`, `sentence_transformers`, `pyttsx3`, etc. in `core/`.
- Third-party imports elsewhere: `webbrowser` (stdlib) in scripts/tests only.

### Missing / stale relative to declared requirements

| Issue | Detail |
|-------|--------|
| **Stale requirements** | Listed packages are for removed legacy/voice paths; **not required** to run `run-goal`. |
| **Misleading install** | `pip install -r requirements.txt` pulls heavy optional deps unrelated to default CLI. |
| **Undeclared** | Nothing missing for default `read_file` / `list_folder` path — stdlib suffices. |
| **Fresh clone** | Needs **Python 3 only** for authoritative runtime; no documented venv/setup steps. |

---

## main.py Result

| Command | Exit | Result |
|---------|------|--------|
| `python main.py --help` | 0 | Works; shows jarvis launcher help. |
| `python main.py run-goal --help` | 0 | **Misleading** — shows jarvis help, not `run-goal` options. |
| `python main.py` (no args) | 2 | `runtime_cli: error: the following arguments are required: command` |
| `python main.py run-goal read_file sample.txt --base-dir <temp> --store-path <s> --memory-path <m> --json` | 0 | **Success** — full lifecycle, verified artifact |

**Conclusion:** `main.py` **does run** when given a valid subcommand and **`--base-dir`**. Failures reported by users likely stem from missing `--base-dir`, expecting chatbot/LLM behavior, or confusing help output.

---

## Runtime CLI Result

| Command | Exit | Result |
|---------|------|--------|
| `python -m core.services.runtime_cli --help` | 0 | Lists all subcommands (`run-goal`, `inspect-run`, `health`, `export`, `restore`, `diagnose`, `replay-eval`, `autonomy`). |
| `python -m core.services.runtime_cli run-goal --help` | 0 | Correct subcommand help with required `--base-dir`. |

**Recommended entry for developers:**

```bash
python -m core.services.runtime_cli run-goal read_file sample.txt --base-dir <sandbox_dir> --json
```

Equivalent via launcher:

```bash
python main.py run-goal read_file sample.txt --base-dir <sandbox_dir> --json
```

Default store paths (if omitted): `data/runtime/lifecycle_store.json`, `data/runtime/memory_store.json`.

---

## Reasoning Backend Reality

| Question | Answer |
|----------|--------|
| **Real LLM call on default path?** | **No** |
| **API provider wired?** | **No** — no OpenAI/Groq/Anthropic client imports in `core/` |
| **Local LLM adapter?** | **No** — legacy `ai/` removed; no active LLM adapter on authoritative path |
| **Reasoning deterministic only?** | **Yes** — `ReadActionPlanner`, `PlanDraftService`, `TaskDraftService`, `ActionDraftService` are rule-based |
| **Embeddings?** | **Deterministic SHA256 fallback** by default (`DeterministicFallbackEmbeddingAdapter`); optional provider seam exists but not required |
| **`.env` / API keys required?** | **No** for default `run-goal read_file` / `list_folder` |

### Commands that need an LLM

**None** on the current authoritative CLI path.

### Commands that do **not** need an LLM

All default runtime CLI commands, including:

- `run-goal` (read-only goals)
- `inspect-run`, `health`, `diagnose`
- `export`, `restore`
- `replay-eval`
- `autonomy` (proposal workflow)

Voice services use **fake/null adapters** in tests and default wiring (`FakeSpeechToTextAdapter`, `FakeTextToSpeechAdapter`, `NullSpeechToTextAdapter`) — no Whisper/Piper/mic pipeline on operator CLI.

---

## What Works

| Capability | How | Notes |
|------------|-----|-------|
| **read_file** | `run-goal read_file <path> --base-dir <dir>` | Read-only sandbox within base_dir |
| **list_folder** | `run-goal list_folder <path> --base-dir <dir>` | Same sandbox |
| **Full lifecycle** | goal → run → plan → task → action → verification → artifact → memory → reflection | Via `run_goal_outcome` |
| **Memory** | JSON episodic + working memory | Persists under `--memory-path` |
| **Recall** | Lexical recall + optional deterministic embedding rerank | Auto-wired on default path |
| **Learning** | Reflection, replay cases, corrections | After terminal runs |
| **Autonomy** | Proposal → approve/reject → execute-approved | Read-risk only on default path |
| **Replay** | `replay-eval` regression gate | No LLM |
| **Backup/restore** | `export` / `restore` | JSON stores + event log |
| **Voice (integration)** | Bridge + fake adapters | Programmatic/tests; not default mic CLI |

---

## What Does Not Work

| Expectation | Reality |
|-------------|---------|
| **Chat like ChatGPT** | Not supported; legacy chatbot removed |
| **Open-ended natural language goals** | Goals must be structured operations (`read_file`, `list_folder`) |
| **LLM / API-key reasoning** | Not implemented on authoritative path |
| **Code generation / broad tools** | Read-only FS tools only; no shell/write/delete on default path |
| **Real voice (mic, wake word, Whisper, Piper)** | Fake/null adapters only; no operator voice CLI |
| **`pip install -r requirements.txt` as setup** | ~~Installs legacy deps~~ → `requirements-core.txt` is stdlib-only; legacy moved to `requirements-legacy.txt` |
| **`.env` drives runtime** | Documented in README / `.env.example` — not loaded by `core/` |
| **`python main.py` alone** | ~~Error~~ → shows `runtime_cli --help` with launcher hint (exit 0) |
| **User onboarding docs** | ~~No README~~ → **`README.md`** quick start added |

---

## User Readiness Verdict

### **B. OPERATOR READY (documented)** — post-fix 2026-06-08

Prior audit: **DEVELOPER READY ONLY** (undocumented). Fix bundle applied:

| Fix | Status |
|-----|--------|
| `README.md` quick start | Done |
| `requirements-core.txt` / `requirements-legacy.txt` split | Done |
| `main.py` help forwarding | Done |
| `.env.example` + env/config docs | Done |

**Evidence (post-fix):**

| Criterion | Met? |
|-----------|------|
| `main.py` runs with correct args | Yes |
| Dependencies documented for actual runtime | Yes — stdlib-only `requirements-core.txt` |
| Sample command succeeds | Yes (verified) |
| Reasoning/model limits documented | Yes — README + this report |
| Operator can discover usage via help/README | Yes |

Still **not A (USER READY)** as a consumer chat product: no LLM, structured goals only, no conversational UI.

**Not C (NOT RUNNABLE):** authoritative path executes with Python 3 + documented flags.

---

## Fix Bundle Applied (2026-06-08)

See commit `user-readiness: add quickstart and clean operator setup`.

Verification:

```bash
python main.py --help
python main.py run-goal --help
python -m core.services.runtime_cli --help
python main.py run-goal read_file sample.txt --base-dir <temp> --json
python -m unittest discover -s tests -p "test_*.py"  # 1822 OK
```

---

## Files Changed

| File | Action |
|------|--------|
| `USER_RUN_READINESS_REPORT.md` | Created; updated post-fix |
| `PROJECT_STATUS.md` | Readiness wording |
| `README.md` | Created |
| `main.py` | Help forwarding |
| `requirements*.txt` | Split core / legacy / dev |
| `.env.example` | Created |
| `tests/test_main_launcher.py` | Help forwarding tests |

---

## Tests/Commands Run

```bash
python main.py --help
python main.py run-goal --help
python -m core.services.runtime_cli --help
python -m core.services.runtime_cli run-goal --help
python main.py run-goal read_file sample.txt --base-dir <temp> --store-path <temp>/store.json --memory-path <temp>/mem.json --json
python main.py
python main.py run-goal
python -c "import core.services.runtime_cli; import core.services.runtime_outcome_harness"
```

AST import scan: `core/`, `tests/`, `scripts/` vs `requirements.txt`.

---

## Recommended Next Fix Bundle

1. **Add `README.md` quick-start** — Python version, no API key needed, sample `run-goal` command, explicit “not a chatbot” scope.
2. **Fix `main.py` help forwarding** — pass `--help` to `runtime_cli` when subcommand present (tiny UX fix).
3. **Replace or split `requirements.txt`** — e.g. `requirements-dev.txt` for legacy/voice tests vs empty/minimal runtime requirements.
4. **Remove or document orphaned `.env` / `config.py`** — mark legacy; point to CLI defaults.
5. **Optional:** `USER_QUICKSTART.md` linking to `USER_ACCEPTANCE_TEST_PLAN.md` scenarios CR-01/CR-03.

Do **not** claim user-ready until README + honest capability statement + help forwarding are in place.

---

## Final Report Summary

| Section | Summary |
|---------|---------|
| **Environment** | Orphaned `.env` files; legacy `config.py`; no runtime env loading |
| **Dependencies** | `requirements.txt` stale; stdlib sufficient for default path |
| **main.py** | Works with `--base-dir`; help UX misleading |
| **Runtime CLI** | Full subcommand surface works via `-m core.services.runtime_cli` |
| **Reasoning** | Deterministic only; no LLM/API on default path |
| **Verdict** | **B — DEVELOPER READY ONLY** |
