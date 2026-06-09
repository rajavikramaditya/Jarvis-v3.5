# RELEASE_NOTES_v3.5.0.md

JARVIS v3.5.0 — Base Kernel Release Notes

**Release date:** 2026-06-09  
**Status:** Frozen base kernel  
**Certification:** `docs/certification/SYSTEM_CERTIFICATION.md`

---

## 1. What v3.5 Delivers

JARVIS v3.5 is a **local-first assistant runtime kernel** — not a chatbot.

The default operator path runs the full lifecycle:

```
goal → run → plan → task → action → verification → artifact → memory → reflection
```

**Operator capabilities:**

- Submit structured read-only goals (`read_file`, `list_folder`) inside a `--base-dir` sandbox
- Inspect runs, artifacts, memory, and reflections
- Health checks, diagnostics, backup/restore
- Regression replay gate (`replay-eval`)
- Approval-first controlled autonomy proposals
- Durable JSON stores with append-only event log seam

**Requirements:** Python 3.10+ recommended; **stdlib only** for default runtime.

---

## 2. Major Architecture Milestones

| Phase | Deliverable |
|-------|-------------|
| 01–05 | Contracts, lifecycle, read-only tools, artifacts, verification |
| 06–08 | Layered memory, provenance recall, recall-informed planning |
| 09 | Unified `run_goal_outcome()` authoritative entry |
| 10 | `runtime_cli` + `main.py` launcher |
| 11–13 | Learning loop, skill candidates, replay regression harness |
| 14 | JSON storage adapter + event log (PostgreSQL seam deferred) |
| 15 | Deterministic embedding fallback + model router seam |
| 16 | Voice runtime bridge (hardware pipeline deferred) |
| 17 | Controlled autonomy (approval-first) |
| 18 | Health, backup, diagnostics, observability |

---

## 3. Removed Legacy Systems

| Removed | Notes |
|---------|-------|
| Legacy chatbot stack | `main.py --legacy` blocked; modules under `ai/`, `modules/`, `plugins/` removed |
| Competing runtime entrypoints | Retirement gates in `legacy_runtime_retirement.py` |
| Dead operator config | Root `config.py`, `service/`, `modelfile`, semantic eval tooling |
| Stale fixtures and bytecode | Hygiene cleanup before freeze |
| Dev-only context watcher | Final certification cleanup |

**Retained:** `core/adapters/legacy.py` (tool adapter boundary only).

---

## 4. Testing Summary

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

| Metric | v3.5.0 certification |
|--------|------------------------|
| Unit/integration tests | **1822 passed**, 1 skipped |
| Replay gate | **4/4 passed**, 0 regressions |
| CI | GitHub Actions — same commands |

Boundary tests cover contracts, lifecycle, memory, voice bridge, autonomy, retirement gates, and CLI behavior.

---

## 5. UAT Summary

- **Plan:** `docs/certification/USER_ACCEPTANCE_TEST_PLAN.md`
- **Round 1:** 15/18 scenarios pass; FL-02 (manual sandbox traversal) not executed
- **Fix bundle:** Windows UTF-8 `inspect-run --json` (CR-03/CR-04) — fixed and retested
- **Classification:** UAT mostly ready; operator path certified post-fix

See `docs/certification/UAT_ROUND1_REPORT.md` and `UAT_ROUND1_FIX_REPORT.md`.

---

## 6. User Readiness Summary

| Criterion | Status |
|-----------|--------|
| README quick start | Yes |
| No API key required | Yes |
| Help forwarding via `main.py` | Yes |
| Requirements split documented | Yes (`requirements-core.txt` stdlib-only) |
| Capability limits documented | Yes — not a chatbot, not LLM-powered |

**Verdict:** **OPERATOR READY (documented)** — see `docs/audits/USER_RUN_READINESS_REPORT.md`.

---

## 7. Deferred Items (v4+ Evolution)

| Item | Reason deferred |
|------|-----------------|
| PostgreSQL / pgvector storage | JSON adapter sufficient for v3.5 kernel |
| Real voice hardware (wake/VAD/STT/TTS) | Bridge + fake adapters only |
| LLM reasoning on operator path | Architecture seams exist; not enabled |
| HTTP API, WebSocket, chat UI | CLI-first v3.5 scope |
| Broad tool execution (write/shell/delete) | Safety boundary on default path |

---

## 8. Recommended Upgrade Path

**From pre-v3.5 legacy checkout:**

1. Do **not** use `python main.py --legacy` — it is retired.
2. Use `python main.py run-goal read_file sample.txt --base-dir <sandbox> --json`.
3. Do **not** `pip install -r requirements-legacy.txt` for default CLI — use stdlib-only path.
4. Ignore orphaned `.env` files from old checkouts — runtime does not load them.
5. Read `README.md` and `docs/certification/SYSTEM_CERTIFICATION.md` for scope.

**For contributors after v3.5 freeze:**

- v3.5 is **frozen** — no new features on this line.
- Evolution work (LLM, PostgreSQL, voice hardware, UI) belongs to **v4**.
- Read `PROJECT_STATUS.md` and `AGENTS.md` before any changes.

---

## Quick Start

```bash
mkdir -p sandbox && echo hello > sandbox/sample.txt
python main.py run-goal read_file sample.txt --base-dir sandbox --json
python main.py inspect-run <run_id> --json
```

---

## Related Documents

| Document | Purpose |
|----------|---------|
| `README.md` | Operator guide |
| `docs/certification/SYSTEM_CERTIFICATION.md` | Formal certification |
| `PROJECT_STATUS.md` | Repository reality |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Build order reference |
