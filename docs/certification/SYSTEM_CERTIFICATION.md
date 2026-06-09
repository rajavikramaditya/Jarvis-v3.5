# SYSTEM_CERTIFICATION.md

JARVIS v3.5 — Base Kernel System Certification

---

## Status

| Label | Value |
|-------|-------|
| **Base kernel** | **BASE KERNEL COMPLETE** |
| **Operator readiness** | **OPERATOR READY** |
| **Repository freeze** | **v3.5.0 FROZEN** |

**Certification date:** 2026-06-09

**Certifying evidence:** Full unittest discover, CI replay gate, operator CLI smoke, hygiene and organization audits, UAT Round 1 (+ fix retest).

---

## Authoritative Runtime

```
main.py → core.services.runtime_cli → run_goal_outcome()
```

| Property | Value |
|----------|-------|
| Entry launcher | `main.py` |
| CLI module | `core.services.runtime_cli` |
| Authoritative callable | `core.services.runtime_outcome_harness.run_goal_outcome()` |
| Default goals | `read_file`, `list_folder` (read-only, `--base-dir` sandbox) |
| Dependencies | Python 3 stdlib only (`requirements-core.txt`) |
| API keys | Not required |

Legacy chatbot path (`main.py --legacy`) is **retired** (exit 1).

---

## Full Test Results

**Command:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

**Result (certification run, 2026-06-09):**

| Suite | Result |
|-------|--------|
| Unittest discover | **1822 passed**, 0 failed, **1 skipped** (symlink environment guard) |
| Replay regression gate | **passed** — 4/4 cases, 0 regressions, exit 0 |
| GitHub Actions CI | `.github/workflows/ci.yml` — same commands |

**Skipped test:** `tests/test_read_only_fs_provider.py` — conditional skip when symlink creation is not permitted.

---

## UAT Status

| Item | Status |
|------|--------|
| Plan | `docs/certification/USER_ACCEPTANCE_TEST_PLAN.md` |
| Round 1 execution | `docs/certification/UAT_ROUND1_REPORT.md` |
| Round 1 classification | **UAT MOSTLY READY** (15/18 scenarios pass; FL-02 blocked manual) |
| CR-03 / CR-04 fix | `docs/certification/UAT_ROUND1_FIX_REPORT.md` — UTF-8 JSON stdout fix; **retest PASS** |
| Operator path | Core goal-to-outcome, memory, recall, learning, autonomy, backup/restore verified |

Post-fix, `inspect-run --json` passes on default Windows console with BOM-bearing artifact content.

---

## Audit Status

| Audit | Location | Verdict |
|-------|----------|---------|
| Repository hygiene | `docs/audits/REPOSITORY_HYGIENE_AUDIT.md` | Minor cleanup completed (`05731e7`) |
| User run readiness | `docs/audits/USER_RUN_READINESS_REPORT.md` | **OPERATOR READY (documented)** |
| Repository organization | `PROJECT_STATUS.md` | Root focused; docs under `docs/` (`80135ed`) |
| Blueprint compliance | Phases 01–18 | Implemented; partials documented below |

---

## Known Limitations

| Limitation | Notes |
|------------|-------|
| **Not a chatbot** | No open-ended conversational interface on default path |
| **Not LLM-powered** | Deterministic planning/execution; no cloud/local LLM on operator CLI |
| **Structured goals only** | `read_file` / `list_folder` — not free-text goals |
| **Read-only execution** | No shell, write, or delete on default safe path |
| **PostgreSQL deferred** | JSON storage adapter + event log only; pgvector seam not implemented |
| **Real voice pipeline deferred** | Voice bridge + null/fake adapters; no mic/wake/VAD hardware path |
| **HTTP / chat UI deferred** | CLI-only operator interface |

These are **documented scope boundaries**, not certification failures for the v3.5 base kernel.

---

## Repository State at Certification

**Root (operator/dev essentials):**

- `README.md`, `AGENTS.md`, `PROJECT_STATUS.md`, `ARCHITECTURE_EXECUTION_ORDER.md`
- `main.py`, `requirements*.txt`, `.env.example`, `.gitignore`
- `core/`, `tests/`, `scripts/`, `docs/`, `.github/`

**Active scripts:**

- `scripts/ci_replay_gate.py` — CI and local replay gate

**Documentation layout:**

| Path | Contents |
|------|----------|
| `docs/architecture/` | Architecture and implementation blueprints |
| `docs/certification/` | UAT, certification, release notes (this file) |
| `docs/audits/` | Hygiene and readiness audit reports |

**Removed legacy surface (pre-freeze):**

- Chatbot module tree (`ai/`, `modules/`, `plugins/`, legacy orchestrator)
- Dead utilities (`service/`, root `config.py`, `modelfile`, stale `tools/`, `projects/` fixtures)
- Dev-only context watcher (final cleanup)

**Retained boundaries:**

- `core/adapters/legacy.py` — tool adapter boundary
- `core/services/legacy_runtime_retirement.py` — retirement gates

---

## Certification Statement

JARVIS **v3.5.0 Base Kernel** is certified as:

1. A complete, test-verified assistant runtime kernel (Phases 01–18).
2. Operator-ready via documented CLI with no API key requirement.
3. Free of competing legacy runtime entrypoints.
4. Repository-frozen for v3.5 — future feature work belongs to **v4 evolution**.

**No new features, architecture changes, or runtime behavior changes** are authorized on the v3.5 freeze line without a new major version.

---

## Document Control

| File | Role |
|------|------|
| `docs/certification/SYSTEM_CERTIFICATION.md` | This certification record |
| `docs/certification/RELEASE_NOTES_v3.5.0.md` | Release notes |
| `PROJECT_STATUS.md` | Live repository status |
