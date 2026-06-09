# V4_SYSTEM_CERTIFICATION.md

JARVIS v4.0 — Intelligent User-Ready Assistant Layer Certification

---

## Status

| Label | Value |
|-------|-------|
| **v4 layer** | **v4.0 CERTIFIED** |
| **Baseline** | JARVIS v3.5.0 frozen base kernel |
| **Certification date** | 2026-06-09 |

**Certifying evidence:** Full unittest discover, CI replay gate, v4 eval suite (28/28), v4 CLI smoke scenarios, certification docs.

---

## 1. v4 Purpose

JARVIS v4.0 turns the certified v3.5 kernel into a **user-ready intelligent assistant layer**. Users can give natural-language goals; v4 interprets intent, plans, selects tools with risk awareness, runs research and coding workflows with evidence discipline, integrates bounded learning/corrections, and bridges to the authoritative v3.5 runtime when execution is approved.

Core principle: **models for judgment; code for facts, state, permissions, and verification.**

Reference: `docs/v4/V4_VISION.md`

---

## 2. Baseline: v3.5 Certified Kernel

| Property | Value |
|----------|-------|
| Status | **v3.5.0 FROZEN — CERTIFIED** |
| Authoritative path | `main.py` → `core.services.runtime_cli` → `run_goal_outcome()` |
| Certification | `docs/certification/SYSTEM_CERTIFICATION.md` |
| Default goals | `read_file`, `list_folder` (read-only, `--base-dir` sandbox) |
| v4 rule | Extends v3.5; does not replace lifecycle, memory, verification, or replay foundations |

v4 does not modify v3.5 runtime behavior except through the bounded bridge and documented approval gates.

---

## 3. Completed Phase 1–15 Summary

| Phase | Deliverable |
|-------|-------------|
| 1 | v4 contracts and structured decision schemas |
| 2 | Reasoning provider abstraction |
| 3 | Real provider configuration and safe fallback |
| 4 | Natural language goal intake |
| 5 | Intent interpretation and clarification |
| 6 | Memory-aware reasoning |
| 7 | Planning intelligence |
| 8 | v3.5 runtime bridge for natural goals |
| 9 | User-facing v4 text interface (`python main.py v4 ...`) |
| 10 | Tool selection and risk intelligence |
| 11 | Research workflow (evidence + citations) |
| 12 | Coding workflow (inspect-only; approval-bounded edits) |
| 13 | Learning and correction integration (bounded v3.5 memory adapter) |
| 14 | v4 eval suite and user-readiness tests (28 evals) |
| 15 | Stabilization, documentation, and certification (this report) |

Execution order: `docs/v4/V4_EXECUTION_ORDER.md`

---

## 4. User-Facing Command Examples

```bash
# Natural-language v4 assistant
python main.py v4 "Jarvis, mere project ka next best step batao."

# Risky action — clarification + approval required
python main.py v4 "Delete old files from the repo."

# Research with evidence discipline
python main.py v4 "Research karke batao best model provider strategy kya hogi."

# Coding inspect-only proposal (no edit without --approve)
python main.py v4 "Code me issue dhundo aur fix proposal do."

# User correction — bounded learning candidate
python main.py v4 "Correction: next checkpoint is Phase 15, not Phase 14."

# Optional flags
python main.py v4 "<goal>" --execute --base-dir <dir>
python main.py v4 "<goal>" --approve          # coding write approval
python main.py v4 "<goal>" --learn-approve    # store learning candidate
python main.py v4 "<goal>" --json --debug
```

v3.5 operator path remains:

```bash
python main.py run-goal read_file sample.txt --base-dir <dir> --json
```

---

## 5. Provider Configuration Status

| Topic | Status |
|-------|--------|
| v3.5 runtime | No provider calls on `run_goal_outcome` |
| v4 reasoning | Optional OpenAI-compatible HTTP seam |
| Tests / default CLI | No API key or network required |
| Unconfigured provider | Structured fallback; no fake success claims |
| Setup reference | `docs/v4/PROVIDER_SETUP.md` |

Environment variables: `JARVIS_V4_REASONING_ENABLED`, `JARVIS_V4_REASONING_BASE_URL`, `JARVIS_V4_REASONING_API_KEY`, `JARVIS_V4_REASONING_MODEL`, plus optional timeout/fallback settings documented in provider setup.

---

## 6. Memory Behavior

- v4 reads v3.5 memory through bounded adapters for reasoning, research context, and learning integration.
- Memory influences planning and recall summaries; repository evidence (`PROJECT_STATUS.md`, execution order docs) wins over conflicting correction claims.
- Learning writes require explicit `--learn-approve`; candidates are inspectable before storage.
- No uncontrolled memory overwrite of repository evidence.

---

## 7. Research Workflow Behavior

- Triggered for research-class goals.
- Produces scoped subquestions, evidence items, citations, synthesis, uncertainty, and recommendation.
- Uses fixture/local evidence sources in tests; does not invent unknown citations when evidence is insufficient.
- Keeps verification and approval gates visible in output.

Smoke result (2026-06-09): research goal returned 3 evidence items with fixture and doc citations; synthesis referenced evidence IDs; recommendation favored local-first strategy with optional configured HTTP provider.

---

## 8. Coding Workflow Behavior

- Default mode: **inspect_only** — reads rule files and repo evidence, proposes minimal fix steps.
- File modifications require explicit `--approve` on the v4 command.
- Whitelisted minimal edit applier only; no architecture rewrite.
- Verification status tracked; tests listed before any approved change.
- Does not edit without approval.

Smoke result (2026-06-09): coding goal returned inspect-only proposal, `Approved change applied: no`, `Approval required: yes`.

---

## 9. Learning / Correction Behavior

- Corrections classified as `user_correction`; approval required for storage.
- Repository evidence checked against correction claims; conflicts surface inspectable summaries.
- Failure lessons and skill candidates remain bounded and inspectable via v3.5 memory adapter.
- `--learn-approve` required to persist approved learning.

Smoke result (2026-06-09): correction goal returned `Learning status: pending_approval`, `Stored: no`, repository-evidence summary.

---

## 10. Approval / Risk Boundaries

| Risk class | Behavior |
|------------|----------|
| Destructive file operations | Blocked/clarification; approval required |
| Coding writes | Inspect-only until `--approve` |
| Learning storage | Candidate only until `--learn-approve` |
| Runtime execution | Bridge prepares plan; v3.5 path requires explicit `--execute --base-dir` |
| High-risk tool decisions | Blocked with reason codes (e.g. `destructive_file_operation`) |

Risky-action smoke: delete-files goal returned `Approval required: yes`, `Blocked reason: destructive_file_operation`.

---

## 11. Verification Discipline

- Plans declare verification needs (e.g. `PROJECT_STATUS.md`, citations, diff evidence, tests).
- Coding workflow lists tests to run before claiming success.
- Research workflow declares uncertainty when evidence is limited.
- v4 does not claim runtime execution without bridge readiness and explicit execute path.
- Regression replay gate and full unit suite guard v3.5 behavior.

---

## 12. v4 Eval Suite Result

**Command:**

```bash
python scripts/v4_eval_suite.py
```

**Result (2026-06-09):**

| Metric | Value |
|--------|-------|
| Scenarios | 28 |
| Pass | 28 |
| Fail | 0 |
| Error | 0 |
| Exit code | 0 |

Covers user-readiness scenarios (planning, research, coding, memory, risk, clarification, provider safety, verification, learning) and behavior eval areas (tool selection, planning quality, approval boundary, etc.).

---

## 13. Full Unit Test Result

**Command:**

```bash
python -m unittest discover -s tests -p "test_*.py"
```

**Result (2026-06-09):**

| Metric | Value |
|--------|-------|
| Total | 2125 |
| Passed | 2124 |
| Skipped | 1 |
| Failed | 0 |
| Exit code | 0 |

**Note:** `test_repository_evidence_wins_over_conflicting_memory_claim` expects `Phase 15` from `PROJECT_STATUS.md` last-verified evidence when the user claims a conflicting phase. After certification, `Next checkpoint` is `None active`; learning integration falls back to the **Last Verified Checkpoint** section for repository evidence.

**Skipped:** `tests/test_read_only_fs_provider.py` — conditional symlink environment guard.

---

## 14. Replay Gate Result

**Command:**

```bash
python scripts/ci_replay_gate.py
```

**Result (2026-06-09):**

| Metric | Value |
|--------|-------|
| Total | 4 |
| Pass | 4 |
| Fail | 0 |
| Regressions | 0 |
| Exit code | 0 |

Suites: golden (2/2), stored_replay (2/2).

---

## 15. Known Limitations

| Limitation | Notes |
|------------|-------|
| v3.5 default path | Structured read-only goals only; not free-text execution |
| LLM on v3.5 path | No cloud reasoning on `run_goal_outcome` |
| Provider | Optional; deterministic fallback in tests/offline |
| Coding edits | Whitelisted minimal fixes only with `--approve` |
| Research | Fixture/local evidence in default test path; not live web crawl |
| Voice / GUI / HTTP UI | Not part of v4.0 certification scope |
| PostgreSQL | JSON storage only; pgvector seam deferred |
| Broad tool execution | No shell/delete/write on default v3.5 safe path |
| Autonomy | Approval-first; read risk on default autonomy path |

---

## 16. Not-Yet-Built Future Stages

Per `docs/master/JARVIS_MASTER_ROADMAP.md` (post-v4):

- Stage 2+ expanded capabilities (voice productization, expanded tool autonomy, personal AI OS, sensors/robotics, long-term autonomy)
- PostgreSQL / pgvector storage
- Real voice hardware pipeline
- HTTP API, WebSocket, chat UI
- MCP-first rewrite, multi-agent swarm, plugin marketplace, full computer control

Prototypes may exist later only when dependency stages are ready. v4 certification does not certify those stages.

---

## 17. Final Certification Verdict

**JARVIS v4.0 is CERTIFIED** as the intelligent user-ready assistant layer above the frozen v3.5.0 base kernel.

All required gates passed on 2026-06-09:

- [x] Full suite: 2125 tests OK (1 skipped)
- [x] Replay gate: 4/4 pass
- [x] v4 eval suite: 28/28 pass
- [x] v4 CLI smoke scenarios pass
- [x] Risky actions require approval
- [x] Research keeps evidence/citation discipline
- [x] Coding workflow does not edit without approval
- [x] Learning/correction bounded and inspectable
- [x] v3.5 runtime remains authoritative
- [x] Known limitations documented
- [x] Release notes published

**Release notes:** `docs/v4/certification/RELEASE_NOTES_v4.0.md`

**Next direction:** Post-v4 planning from master roadmap; no new active implementation checkpoint until explicitly chosen by owner.
