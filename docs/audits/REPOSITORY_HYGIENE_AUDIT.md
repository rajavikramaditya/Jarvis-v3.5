# REPOSITORY_HYGIENE_AUDIT.md

JARVIS v3.5 — Final Repository Hygiene & Blueprint Compliance Audit

**Date:** 2026-06-08  
**Scope:** Audit only (no deletions, moves, or fixes applied)  
**Sources:** `PROJECT_STATUS.md`, `ARCHITECTURE_EXECUTION_ORDER.md`, `AGENTS.md`, `README.md`, live repository inspection, git status, import scans, test execution

---

## Audit Findings

### 1. Blueprint Compliance

Evidence: module tree under `core/`, `ARCHITECTURE_EXECUTION_ORDER.md` phases 01–18, `PROJECT_STATUS.md` repository reality table, import scan, `python -m unittest discover -s tests -p "test_*.py"` (1822 OK, 1 skipped — verified this audit run).

#### Expected architecture components (base system, phases 01–18)

| Phase | Expected component | Classification |
|-------|-------------------|----------------|
| 01 | Contracts, packet envelope, config/telemetry skeleton | REQUIRED |
| 02 | Runtime lifecycle (goal→run→plan→task→action→verification→artifact→reflection) | REQUIRED |
| 03 | Tool registry, read-only tools, approval gates, sandbox | REQUIRED |
| 04 | Artifact ownership, manifest, provenance | REQUIRED |
| 05 | Verification ownership, evidence, completion gate | REQUIRED |
| 06 | Layered memory (working, episodic, semantic, profile, procedural) | REQUIRED |
| 07 | Retrieval/recall bundles with provenance | REQUIRED |
| 08 | Recall-informed planning | REQUIRED |
| 09 | Unified `run_goal_outcome()` entry | REQUIRED |
| 10 | CLI + inspection interfaces | REQUIRED |
| 11 | Learning loop (reflection, lessons, replay cases, corrections) | REQUIRED |
| 12 | Skill candidates (no auto-promotion) | REQUIRED |
| 13 | Replay harness + regression gate | REQUIRED |
| 14 | Storage upgrade path (JSON adapter, event log; PostgreSQL optional) | REQUIRED (partial) |
| 15 | Local embedding adapter + model router + fallback | REQUIRED |
| 16 | Voice runtime bridge (same lifecycle) | REQUIRED (partial) |
| 17 | Controlled autonomy (approval-first) | REQUIRED |
| 18 | Production hardening (health, backup, diagnostics, metrics/traces) | REQUIRED |
| — | HTTP API / WebSocket / chat UI (Phase 10 “Later”) | OPTIONAL (not built) |
| — | PostgreSQL / pgvector backend (Phase 14 future) | OPTIONAL (documented gap) |

#### Existing components (implemented)

| Area | Location / evidence | Status |
|------|---------------------|--------|
| Foundation contracts | `core/contracts/`, `core/foundation/` | Present |
| Runtime lifecycle | `core/services/runtime*.py`, `runtime_lifecycle_orchestrator.py`, `runtime_store.py` | Present |
| Tools + approvals | `tool_registry.py`, `tool_invoker.py`, `sandbox*.py`, `approval*.py` | Present |
| Artifacts | `artifact_service.py`, `tool_result_artifacts.py` | Present |
| Verification | `verification*.py`, `completion_gate.py`, `evidence_validator.py` | Present |
| Memory + recall | `memory.py`, `memory_pipeline.py`, `*_recall*.py`, `embedding_recall_service.py` | Present |
| Planning | `plan_draft.py`, `task_draft.py`, `recall_planning_context.py`, read-only execution bridges | Present (partial: deterministic/read-only) |
| Authoritative entry | `runtime_outcome_harness.run_goal_outcome()`, `runtime_cli.py`, `main.py` | Present |
| Learning + skills + replay | `runtime_learning_harness.py`, `runtime_skill_candidate_service.py`, `runtime_replay_harness.py`, `scripts/ci_replay_gate.py` | Present |
| Storage seam | `core/storage/runtime_storage_adapter.py`, `runtime_event_log.py`, migrations | Present (JSON only) |
| Embeddings | `embedding_adapter.py`, `model_router.py` | Present |
| Voice | `voice_runtime_service.py`, `voice_runtime_bridge.py`, null wake/VAD adapters | Present (bridge only; no hardware path) |
| Autonomy | `controlled_autonomy_service.py`, `autonomy_runtime_harness.py`, CLI subcommands | Present |
| Hardening | `runtime_health_service.py`, `runtime_backup_service.py`, `runtime_diagnostics_service.py`, observability/metrics | Present |
| Legacy retirement gate | `legacy_runtime_retirement.py` | Present (REQUIRED) |
| Tool adapter boundary | `core/adapters/legacy.py` | Present (REQUIRED — not chatbot runtime) |

#### Missing components (expected but not implemented)

| Component | Classification | Notes |
|-----------|----------------|-------|
| PostgreSQL schema, migrations, pgvector | OPTIONAL (future Phase 14) | Documented in `PROJECT_STATUS.md` remaining gaps; JSON adapter is intentional default |
| Real wake word / VAD hardware integration | OPTIONAL (Phase 16 completion) | Contracts + `NullWakeDetector` / null VAD only |
| HTTP API, WebSocket, chat UI | OPTIONAL (Phase 10 “Later”) | Not in scope for v3.5 kernel freeze |

#### Extra components (present but not in active architecture)

| Component | Classification | Evidence |
|-----------|----------------|----------|
| `service/google_service.py`, `weather.py`, `youtube_service.py` | DEAD | Tracked in git; zero imports from `core/`, `tests/`, `scripts/` |
| `config.py` (root) | STALE | Tracked; zero `import config` / `from config` in `.py` tree; legacy app paths / API placeholders |
| `modelfile` | STALE | Tracked; Ollama model prompt; zero references in codebase |
| `ai/`, `modules/`, `plugins/`, `agents/` directories | STALE | Source modules removed per `PROJECT_STATUS.md`; only `__pycache__/*.pyc`, `desktop.ini`, `ai/.env` remain on disk |
| `projects/system_test_*` | STALE | Tracked fixtures; zero references in `core/` or `tests/` |
| `tools/contract_audit_phase1.py` | STALE | References removed cognition stack (`ai_understanding`, legacy packet keys) |
| `tools/SEMANTIC_EVAL_README.md` | STALE | Documents `tools/semantic_eval.py` which **does not exist** |
| `data/semantic_tests.json` | STALE | Dataset for removed semantic/chatbot pipeline |
| `scripts/jarvis_context_watcher.py` | OPTIONAL | Dev/audit utility; not on operator path |
| `.env` (repo root), `ai/.env` | STALE | Gitignored; no `load_dotenv` in `core/`; orphaned from old checkout |
| `uat_round1/` (untracked) | STALE (generated) | UAT execution artifacts; not part of runtime |

#### Blueprint compliance summary

Repository **matches implemented base-kernel architecture** for phases 01–18 with documented partials (storage, voice hardware, deterministic planning). Remaining gap (PostgreSQL) is **documented and intentional**. Extra legacy surface area remains on disk and in tracked files but is **not wired into the authoritative path**.

---

### 2. Environment Hygiene

| File | Verdict | Evidence |
|------|---------|----------|
| `requirements.txt` | **ACTIVE** | Pointer to `requirements-core.txt`; README-aligned |
| `requirements-core.txt` | **ACTIVE** | Stdlib-only authoritative runtime |
| `requirements-dev.txt` | **ACTIVE** | Dev/CI pointer; unittest stdlib only |
| `requirements-legacy.txt` | **ACTIVE (optional)** | Explicitly marked not used by `main.py`; documents old voice/automation packages |
| `.env.example` | **ACTIVE** | Reference placeholders; states not required |
| `.env` | **OBSOLETE** | Present on disk, gitignored; not loaded by runtime |
| `ai/.env` | **OBSOLETE** | Gitignored; `ai/` package removed; orphaned |
| `config.py` | **MISLEADING / delete candidate** | Tracked legacy config; contradicts README “not imported by core/” |
| `core/contracts/config.py` | **ACTIVE** | Foundation contract (distinct from root `config.py`) |

No duplicate requirement manifests — the four-file split is intentional and documented in `README.md`.

---

### 3. Documentation Hygiene

#### Required docs (keep)

| Document | Status | Notes |
|----------|--------|-------|
| `README.md` | **ACTIVE** | Operator quick start, requirements split, CLI table |
| `PROJECT_STATUS.md` | **ACTIVE** | Current checkpoint reality |
| `ARCHITECTURE_EXECUTION_ORDER.md` | **ACTIVE** | Build order |
| `AGENTS.md` | **ACTIVE locally / NOT IN GIT** | Required by workflow; listed in `.git/info/exclude` — not committed |
| `USER_ACCEPTANCE_TEST_PLAN.md` | **ACTIVE / UNTRACKED** | Referenced by README; not in git index |
| `ARCHITECTURE_BLUEPRINT.md` | **ACTIVE** | Architecture destination (large; not re-read in full for this audit) |
| `IMPLEMENTATION_BLUEPRINT.md` | **ACTIVE with unstaged drift** | `git diff`: +31 lines unstaged |

#### Stale docs

| Document | Issue |
|----------|-------|
| `USER_RUN_READINESS_REPORT.md` | Partially outdated: claims “No README”, old `requirements.txt` content (legacy packages only), `python main.py` exit 2 — **current** `main.py` with no args shows help and exits 0 |
| `tools/SEMANTIC_EVAL_README.md` | References deleted `semantic_eval.py` and removed AI pipeline |
| `UAT_ROUND1_FIX_REPORT.md` | Historical fix record; fix already in tree — retain as certification evidence |

#### Duplicate / overlapping docs

| Pair | Assessment |
|------|------------|
| `USER_RUN_READINESS_REPORT.md` vs `README.md` | Overlap on env/setup; README is current, readiness report needs refresh |
| `UAT_ROUND1_REPORT.md` vs `UAT_ROUND1_FIX_REPORT.md` | Complementary (execution vs fix); not duplicates |
| Blueprint trio (`ARCHITECTURE_*`, `IMPLEMENTATION_*`, `PROJECT_STATUS`) | Intentional separation — not duplicates |

#### Archive candidates

| Item | Reason |
|------|--------|
| `uat_round1/` (41 untracked files) | Generated UAT stores/metrics/traces |
| Stale sections of `USER_RUN_READINESS_REPORT.md` | Superseded by README + current requirements layout |

---

### 4. Test Hygiene

**Live result (this audit):** `Ran 1822 tests in ~37s` — `OK (skipped=1)`

| Item | Verdict | Evidence |
|------|---------|----------|
| Skipped test (`test_read_only_fs_provider.py`) | **REQUIRED** | Conditional `skipTest` when symlink creation not permitted |
| `tests/_deprecated_runtime_test_support.py` | **REQUIRED** | Used by 7 harness tests to enable `JARVIS_ALLOW_DEPRECATED_RUNTIME=1` for historical path coverage |
| `tests/support/read_only_file_tool.py` | **REQUIRED** | Replaces deleted `plugins/file_plugin` for adapter tests |
| `tests/test_legacy_*`, retirement tests | **REQUIRED** | Boundary/retirement contract tests |
| `tests/test_runtime_cli.py` `LEGACY_MODULES` set | **REQUIRED** | Guards against legacy import regression |
| `tools/contract_audit_phase1.py` | **REMOVABLE / archive** | One-off Phase 1 audit script; not in CI |
| `projects/system_test_*` | **ARCHIVE candidate** | No test references found |

Deprecated-path test support is **intentional** for harness coverage, not dead code.

---

### 5. Git Hygiene

#### Working tree (2026-06-08)

| State | Paths |
|-------|-------|
| Modified (unstaged) | `IMPLEMENTATION_BLUEPRINT.md` (+31 lines) |
| Untracked | `UAT_ROUND1_REPORT.md`, `USER_ACCEPTANCE_TEST_PLAN.md`, `uat_round1/**` (41 files) |
| Tracked file count | 298 (`git ls-files`) |

#### Ignored but present on disk

| Path | Assessment |
|------|------------|
| `.env` | **Safe delete** (local); not used by runtime |
| `__pycache__/` (throughout) | **Safe delete**; regenerate on test run |
| `ai/`, `modules/`, `plugins/`, `agents/` `__pycache__/*.pyc` | **Safe delete**; stale bytecode from removed modules |
| `data/cache/`, `data/*.db`, `data/embedding_cache.json` | **Safe delete** (local generated); gitignored |
| `desktop.ini` | **Safe delete** |
| `.jarvis_context/` (if present) | **Investigate** — created by `jarvis_context_watcher.py` |
| `AGENTS.md` | **Keep** — excluded via `.git/info/exclude`, not `.gitignore`; should be tracked for certification |

#### Generated / temporary reports

| Path | Assessment |
|------|------------|
| `uat_round1/**` | Temporary UAT artifacts — archive or gitignore |
| `UAT_ROUND1_REPORT.md` | Certification evidence — **keep** (commit or archive) |

---

## Safe Delete Candidates

Local-only / regenerable (do not affect authoritative runtime):

1. `ai/__pycache__/`, `modules/__pycache__/`, `plugins/__pycache__/`, `agents/__pycache__/` — stale `.pyc` from removed modules
2. All repo `__pycache__/` directories
3. `desktop.ini` files under `ai/`, `modules/`, `plugins/`, `data/`
4. Gitignored `.env`, `ai/.env` (after operator confirms no local secrets needed)
5. Gitignored `data/cache/`, `data/*.db`, `data/embedding_cache.json` (local runtime artifacts)
6. Empty legacy directory shells (`ai/`, `modules/`, `plugins/`, `agents/`) **after** pyc removal — optional directory removal

Tracked files with zero runtime callers (delete only after explicit cleanup approval):

7. `service/` (3 files)
8. `config.py` (root)
9. `modelfile`
10. `projects/system_test_file_plugin/`, `projects/system_test_site/`
11. `data/semantic_tests.json`
12. `tools/contract_audit_phase1.py`, `tools/SEMANTIC_EVAL_README.md`

---

## Archive Candidates

1. `uat_round1/` — full UAT Round 1 artifact tree (stores, metrics, traces, export bundles)
2. `UAT_ROUND1_REPORT.md` — commit to `docs/certification/` or similar, or keep untracked in archive bundle
3. Stale `USER_RUN_READINESS_REPORT.md` sections (or replace with short “superseded by README” note)
4. Legacy bytecode evidence in removed module trees (before delete, optional tarball for history)

---

## Required Retentions

### Runtime kernel (REQUIRED)

- `core/` (contracts, foundation, ports, adapters, services, storage)
- `main.py`, `scripts/ci_replay_gate.py`, `.github/workflows/ci.yml`
- `tests/` (full suite — 1822 tests)
- `requirements.txt`, `requirements-core.txt`, `requirements-dev.txt`, `requirements-legacy.txt`
- `.env.example`, `.gitignore`

### Documentation (REQUIRED)

- `README.md`, `PROJECT_STATUS.md`, `ARCHITECTURE_EXECUTION_ORDER.md`
- `AGENTS.md` (should be **tracked**, not exclude-only)
- `USER_ACCEPTANCE_TEST_PLAN.md` (should be **tracked** — referenced by README)
- `ARCHITECTURE_BLUEPRINT.md`, `IMPLEMENTATION_BLUEPRINT.md` (resolve unstaged drift before freeze)
- Certification: `UAT_ROUND1_FIX_REPORT.md`, `USER_RUN_READINESS_REPORT.md` (after refresh), `UAT_ROUND1_REPORT.md`

### Test support (REQUIRED)

- `tests/_deprecated_runtime_test_support.py`
- `tests/support/read_only_file_tool.py`
- `core/adapters/legacy.py`, `core/services/legacy_runtime_retirement.py`

### Intentional partials (KEEP — not gaps for freeze)

- JSON storage adapter (Phase 14 partial)
- Null voice adapters (Phase 16 partial)
- Deterministic read-only planner/executor

---

## Freeze Readiness Verdict

### **B. MINOR CLEANUP REQUIRED**

**Rationale:**

| Criterion | Result |
|-----------|--------|
| Base kernel implemented | Yes — phases 01–18 modules present with test evidence |
| Authoritative path clean | Yes — `main.py` → `runtime_cli` → `run_goal_outcome()`; legacy chatbot tree removed from source |
| Full discover passing | Yes — **1822 OK, 1 skipped** (verified this audit) |
| Legacy runtime removed | Yes — retirement gates + import guards; stale **bytecode dirs** remain on disk only |
| Repository cleanliness | No — dead tracked files, stale pyc trees, untracked certification docs, `AGENTS.md` not committed |
| Documentation alignment | Partial — `USER_RUN_READINESS_REPORT.md` stale vs current README/requirements/`main.py` behavior |

Not **A (READY FOR FREEZE)** because certification artifacts and agent docs are inconsistently tracked and legacy surface area remains visible in the tree.

Not **C (SIGNIFICANT CLEANUP)** because architecture matches blueprint, tests pass, no competing runtime, and no production import of removed modules.

---

## Recommended Cleanup Bundle

Execute as a **single hygiene PR** before v3.5 tag (no feature work):

1. **Remove stale disk artifacts:** delete `ai/`, `modules/`, `plugins/`, `agents/` `__pycache__` and optional empty dirs; run `git clean` policy for ignored caches
2. **Remove or relocate dead tracked files:** `service/`, root `config.py`, `modelfile`, `projects/system_test_*`, `data/semantic_tests.json`, `tools/*`
3. **Git hygiene:** track `AGENTS.md`, `USER_ACCEPTANCE_TEST_PLAN.md`, `UAT_ROUND1_REPORT.md`; add `uat_round1/` to `.gitignore` or move to `docs/certification/uat_round1/`
4. **Documentation sync:** refresh `USER_RUN_READINESS_REPORT.md` to match README/requirements/`main.py` behavior (or mark superseded)
5. **Resolve `IMPLEMENTATION_BLUEPRINT.md` unstaged +31 lines** — commit or revert before freeze
6. **Optional:** add `.gitignore` entries for legacy directory names if kept as empty placeholders to prevent pyc reaccumulation

**Post-cleanup re-verify:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
python main.py run-goal read_file sample.txt --base-dir <sandbox> --json
```

---

## Document Control

| Field | Value |
|-------|-------|
| Audit type | Read-only hygiene & blueprint compliance |
| Tests run | `python -m unittest discover -s tests -p "test_*.py"` → 1822 OK, 1 skipped |
| Git snapshot | 298 tracked files; 3 untracked doc/artifact groups; 1 modified blueprint |
| Next action | User-approved cleanup bundle (no code feature work) |
