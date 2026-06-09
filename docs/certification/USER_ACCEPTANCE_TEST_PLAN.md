# USER_ACCEPTANCE_TEST_PLAN.md

JARVIS v3.5 — User Acceptance Test Plan

**Version:** 1.0  
**Date:** 2026-06-08  
**Basis:** `PROJECT_STATUS.md`, `ARCHITECTURE_EXECUTION_ORDER.md`, current repository reality  
**Scope:** Operator-facing acceptance of the authoritative runtime (`run_goal_outcome`) via `main.py` / `runtime_cli`. No code changes required to execute this plan.

---

## Purpose

Validate that JARVIS v3.5 behaves as a **local-first assistant kernel** (not a chatbot) across the full lifecycle:

`goal → run → plan → task → action → verification → artifact → memory ingest → reflection`

This plan is for **manual or scripted operator acceptance**. Automated regression remains covered by `python -m unittest discover -s tests -p "test_*.py"` and `python scripts/ci_replay_gate.py`.

---

## Test Environment Setup

### Prerequisites

| Item | Requirement |
|------|-------------|
| Python | Same version used for project tests |
| Working directory | Repository root (`c:\jarvis v3.5` or equivalent) |
| Isolated data dir | Use a fresh temp directory per scenario group to avoid cross-test pollution |
| Base directory | Writable folder with sample files (e.g. `sample.txt`, subfolder with files) |

### Recommended isolated paths (per test run)

```text
--store-path   <tmpdir>/lifecycle_store.json
--memory-path  <tmpdir>/memory_store.json
```

Event log (auto): `<store-path>` with suffix `.events.jsonl`

### Default operator entry

```bash
python main.py <command> ...
# equivalent:
python -m core.services.runtime_cli <command> ...
```

### Supported goal operations (read-only execution path)

| Goal | Description |
|------|-------------|
| `read_file` | Read file within `--base-dir` |
| `list_folder` | List directory within `--base-dir` |

Write, delete, shell, and legacy chatbot paths are **out of scope** for acceptance (not on default safe path).

### Known limitations (not UAT failures unless scenario says otherwise)

| Limitation | Source |
|------------|--------|
| PostgreSQL / pgvector not implemented | Deferred storage backend; JSON persistence is authoritative |
| Legacy `--legacy` blocked | Retired operator entry |
| Wake word / VAD not on default CLI | Voice bridge exists; full mic pipeline not default operator path |
| Planner / execution are read-only deterministic | By design for base system safety |
| Skill auto-promotion disabled | Skill **candidates** only |

---

## Scenario Template Fields

Each scenario defines:

- **User Input** — what the operator submits
- **Expected Lifecycle** — durable runtime stages
- **Expected Artifact** — verified output record
- **Expected Memory Impact** — episodic / working / procedural effects
- **Pass Criteria** — observable success
- **Fail Criteria** — observable rejection or incorrect behavior

---

## 1. Core Runtime Scenarios

### CR-01 — Successful read_file goal (happy path)

| Field | Definition |
|-------|------------|
| **User Input** | `python main.py run-goal read_file sample.txt --base-dir <base> --store-path <store> --memory-path <memory> --json` |
| **Expected Lifecycle** | `goal → run → plan → task → action → verification → artifact → memory_ingest → reflection`; run status terminal success; `authoritative_entry` = `run_goal_outcome` |
| **Expected Artifact** | One artifact with stable `artifact_id`, `sha256`, `uri`, metadata `operation=read_file`, `path=sample.txt`; linked to run and verification |
| **Expected Memory Impact** | One episodic memory (`episodic-run-<run_id>`) with provenance (`run_id`, `artifact_id`, `verification_id`, `source=runtime_lifecycle_orchestrator`); working memory updated then finalized/cleared for run scope |
| **Pass Criteria** | CLI exit 0; JSON `completed=true`, `verified=true`, `learning_processed=true`; `lifecycle_stages` includes `memory_ingest` and `reflection`; artifact and memory IDs present |
| **Fail Criteria** | Exit non-zero; `completed` or `verified` false without documented failure; missing artifact on success; no episodic memory after successful run |

---

### CR-02 — Successful list_folder goal

| Field | Definition |
|-------|------------|
| **User Input** | `python main.py run-goal list_folder . --base-dir <base> --store-path <store> --memory-path <memory> --json` |
| **Expected Lifecycle** | Same full lifecycle as CR-01 with list operation |
| **Expected Artifact** | Artifact metadata `operation=list_folder`; verification evidence includes item count |
| **Expected Memory Impact** | Episodic record summarizing list_folder outcome with provenance |
| **Pass Criteria** | Exit 0; verified completion; artifact reflects folder listing |
| **Fail Criteria** | Empty or missing listing in artifact when directory non-empty; run marked verified without checks passing |

---

### CR-03 — Run inspection after completion

| Field | Definition |
|-------|------------|
| **User Input** | After CR-01, `python main.py inspect-run <run_id> --store-path <store> --memory-path <memory> --json` |
| **Expected Lifecycle** | Read-only; no new run created |
| **Expected Artifact** | `artifacts` array contains CR-01 artifact; `artifact_count >= 1` |
| **Expected Memory Impact** | `memory_records` includes episodic item for that `run_id`; `reflection_count >= 1` |
| **Pass Criteria** | Inspect output matches prior run-goal outcome; tasks, artifacts, memory, reflections all present |
| **Fail Criteria** | `unknown_run_id`; missing artifact or memory for completed run; silent data loss |

---

### CR-04 — Durable run survives process restart

| Field | Definition |
|-------|------------|
| **User Input** | Complete CR-01; exit shell; run `inspect-run` again with same paths |
| **Expected Lifecycle** | Persisted JSON store reloads; schema version present (`schema_version=2`) |
| **Expected Artifact** | Same artifact retrievable by ID |
| **Expected Memory Impact** | Episodic memory still searchable in memory store file |
| **Pass Criteria** | Second inspect matches first; store file exists on disk |
| **Fail Criteria** | Run or artifact missing after restart; corrupt store |

---

### CR-05 — Legacy operator entry blocked

| Field | Definition |
|-------|------------|
| **User Input** | `python main.py --legacy` |
| **Expected Lifecycle** | No run created |
| **Expected Artifact** | None |
| **Expected Memory Impact** | None |
| **Pass Criteria** | Exit code 1; stderr message directs operator to `runtime_cli run-goal` |
| **Fail Criteria** | Legacy chatbot starts; exit 0 |

---

## 2. Memory Scenarios

### MEM-01 — Episodic memory ingest on success

| Field | Definition |
|-------|------------|
| **User Input** | CR-01 successful run |
| **Expected Lifecycle** | Post-run learning stage `memory_ingest` |
| **Expected Artifact** | N/A (memory is separate store) |
| **Expected Memory Impact** | `memory_ingest.count=1`; `memory_id` stable as `episodic-run-<run_id>`; `episode_outcome=success`; provenance fields populated |
| **Pass Criteria** | `inspect-run` shows episodic record; idempotent re-read does not duplicate IDs for same run |
| **Fail Criteria** | Success run with zero episodic records; memory without `run_id` or `source` |

---

### MEM-02 — Working memory during active run

| Field | Definition |
|-------|------------|
| **User Input** | CR-01 with inspect during harness execution (or inspect immediately; working record may appear in memory store file) |
| **Expected Lifecycle** | Working memory saved at run start; run-scoped working cleared after terminal learning |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | Transient `working-run-<run_id>` (scope `run`); post-completion `working-session-current-focus` (scope `session`); run-scoped working cleared |
| **Pass Criteria** | After successful completion, run-scoped working cleared; session focus updated |
| **Fail Criteria** | Unbounded working items; run-scoped working persists after completion |

---

### MEM-03 — Failed run memory honesty

| Field | Definition |
|-------|------------|
| **User Input** | `python main.py run-goal read_file missing.txt --base-dir <base> --store-path <store> --memory-path <memory> --json` |
| **Expected Lifecycle** | Run reaches terminal failed state; verification fails |
| **Expected Artifact** | No verified success artifact (or failure visible in outcome) |
| **Expected Memory Impact** | If ingest occurs on terminal run: episodic outcome reflects failure (`episode_outcome` failure / lower confidence); must not record as success |
| **Pass Criteria** | `verified=false` or `completed=false`; failure_details present; no false success in memory summary |
| **Fail Criteria** | Failed run reported as `verified=true`; episodic memory claims success for missing file |

---

### MEM-04 — Memory store persists independently of runtime store

| Field | Definition |
|-------|------------|
| **User Input** | CR-01; verify `<memory_path>` file exists and contains `items` array |
| **Expected Lifecycle** | Memory JSON separate from lifecycle store |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | Memory file grows with episodic entries; distinct from `lifecycle_store.json` |
| **Pass Criteria** | Both files persist; episodic item in memory file matches run_id from store |
| **Fail Criteria** | Memory only in volatile memory; cross-file run_id mismatch |

---

## 3. Recall Scenarios

### REC-01 — Repeat goal recalls prior successful episode

| Field | Definition |
|-------|------------|
| **User Input** | 1) CR-01 with distinct store/memory. 2) Same goal again: `run-goal read_file sample.txt ...` (same paths) |
| **Expected Lifecycle** | Second run auto-wires recall via `RecallPlanningContext`; planner receives recall bundle |
| **Expected Artifact** | Second run produces its own artifact |
| **Expected Memory Impact** | Second episodic record added; first episode remains active with provenance |
| **Pass Criteria** | Second run completes successfully; `inspect-run` on second run shows planning used prior context (memory influence / recall in outcome JSON if exposed); prior run_id appears in recall-related fields when inspecting harness output |
| **Fail Criteria** | Recall pollutes planner with raw transcripts; recalled facts without provenance; second run fails solely due to recall wiring error |

---

### REC-02 — Lexical recall default (no embedding flag)

| Field | Definition |
|-------|------------|
| **User Input** | REC-01 without embedding options (CLI default) |
| **Expected Lifecycle** | `ArtifactRecallService` lexical path |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | Recall matches substring overlap on episodic content |
| **Pass Criteria** | Repeat goal after success finds prior episode; unrelated goals do not match |
| **Fail Criteria** | Unrelated episodic memory ranked first; recall without source links |

---

### REC-03 — Irrelevant memory filtered

| Field | Definition |
|-------|------------|
| **User Input** | 1) `run-goal read_file a.txt ...` 2) `run-goal list_folder docs ...` (different goal key) |
| **Expected Lifecycle** | list_folder run should not treat read_file episode as primary match |
| **Expected Artifact** | Each run has distinct artifact |
| **Expected Memory Impact** | Two episodic records with different content_text |
| **Pass Criteria** | inspect-run on list_folder run does not incorrectly attribute read_file episode as top recall for unrelated objective |
| **Fail Criteria** | Wrong episode dominates recall bundle for unrelated goal |

---

## 4. Learning Scenarios

### LR-01 — Reflection created after successful run

| Field | Definition |
|-------|------------|
| **User Input** | CR-01 |
| **Expected Lifecycle** | `reflection` stage after terminal success |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | Reflection record linked to `run_id` in lifecycle store |
| **Pass Criteria** | `inspect-run` shows `reflection_count >= 1` with summary; CLI summary includes `reflection.reflection_id` |
| **Fail Criteria** | Successful verified run with zero reflections |

---

### LR-02 — Replay evaluation gate

| Field | Definition |
|-------|------------|
| **User Input** | `python main.py replay-eval --base-dir <base> --store-path <store> --memory-path <memory> --json` |
| **Expected Lifecycle** | Replay harness executes golden + stored cases; no new user goal required |
| **Expected Artifact** | Optional `--report-path` JSON report |
| **Expected Memory Impact** | Replay may add/update replay cases from prior runs; must not corrupt episodic provenance |
| **Pass Criteria** | CLI exit 0; JSON `status=passed` |
| **Fail Criteria** | `status=failed` on clean baseline; regressions undetected |

---

### LR-03 — Learning does not mask failure

| Field | Definition |
|-------|------------|
| **User Input** | MEM-03 (failed read) |
| **Expected Lifecycle** | Learning may process terminal run but outcome remains failure-visible |
| **Expected Artifact** | No verified success artifact |
| **Expected Memory Impact** | Reflection/lesson may exist for failure; must not flip run to success |
| **Pass Criteria** | `learning_processed` may be true but `verified=false`; failure_details populated |
| **Fail Criteria** | CLI or inspect shows success for failed verification |

---

### LR-04 — Skill candidate detection (no auto-promotion)

| Field | Definition |
|-------|------------|
| **User Input** | Repeat same successful read_file goal 3+ times with same store/memory |
| **Expected Lifecycle** | Learning harness may record skill **candidate** metadata |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | Procedural/skill candidate records may appear; no automatic promotion to executable skill without verification/replay gates |
| **Pass Criteria** | System does not auto-execute unpromoted skills; repeated success still requires explicit goals |
| **Fail Criteria** | Silent skill promotion bypassing verification and replay |

---

## 5. Voice Scenarios

> **Note:** Voice is **not** exposed on the default `main.py` CLI. These scenarios validate Phase 16 bridge behavior via integration setup (same pattern as `tests/test_voice_runtime_bridge.py`). Wake word / VAD / live microphone are **out of scope** for operator CLI UAT.

### VO-01 — Voice transcript submits authoritative goal

| Field | Definition |
|-------|------------|
| **User Input** | Wire `VoiceRuntimeBridge` + `VoiceRuntimeService` with fake STT/TTS; submit `VoiceRuntimeRequest` whose transcript resolves to `read_file sample.txt` with valid `base_dir`, `store_path`, `memory_path` |
| **Expected Lifecycle** | STT → goal parse → `run_goal_outcome` → TTS summary; same stages as CR-01 |
| **Expected Artifact** | Same as CR-01 |
| **Expected Memory Impact** | Same episodic ingest as CR-01 |
| **Pass Criteria** | Response `authoritative_entry=run_goal_outcome`; run completes; voice does not bypass verification |
| **Fail Criteria** | Alternate runtime path used; bridge returns success without run; RuntimeStore mutated inside bridge layer |

---

### VO-02 — Voice bridge fail-closed when unwired

| Field | Definition |
|-------|------------|
| **User Input** | `VoiceRuntimeBridge()` with no `VoiceRuntimeService`; call `submit()` |
| **Expected Lifecycle** | No run created |
| **Expected Artifact** | None |
| **Expected Memory Impact** | None |
| **Pass Criteria** | Blocked response with `fail_closed=true`; clear blocked reason |
| **Fail Criteria** | Unwired bridge creates run or mutates store |

---

### VO-03 — Voice inspect returns run state

| Field | Definition |
|-------|------------|
| **User Input** | After VO-01, `bridge.inspect(run_id)` |
| **Expected Lifecycle** | Read-only inspection via bridge |
| **Expected Artifact** | Matches CR-03 artifact |
| **Expected Memory Impact** | N/A |
| **Pass Criteria** | Inspect response reflects completed run |
| **Fail Criteria** | Unknown run after successful voice submission |

---

## 6. Autonomy Scenarios

### AU-01 — Proposal requires approval before execution

| Field | Definition |
|-------|------------|
| **User Input** | 1) `python main.py autonomy enable --autonomy-store-path <autonomy_store> --json` 2) `autonomy propose read_file sample.txt --suggestion "Re-read sample" --base-dir <base> ...` 3) Note `proposal_id` |
| **Expected Lifecycle** | Proposal created in `pending` state; no run until explicit execute |
| **Expected Artifact** | None until approved + executed |
| **Expected Memory Impact** | Autonomy event log append; no episodic memory from proposal alone |
| **Pass Criteria** | `autonomy list` shows pending proposal; no run_id until execute step |
| **Fail Criteria** | Proposal auto-executes without approval |

---

### AU-02 — Approved proposal executes via authoritative runtime

| Field | Definition |
|-------|------------|
| **User Input** | AU-01 → `autonomy approve <proposal_id> ...` → `autonomy execute-approved <proposal_id> --base-dir <base> --store-path <store> --memory-path <memory> --json` |
| **Expected Lifecycle** | Full CR-01 lifecycle triggered only after approval |
| **Expected Artifact** | Verified read_file artifact |
| **Expected Memory Impact** | Episodic memory for executed run; proposal marked executed |
| **Pass Criteria** | Exit 0; `completed=true`, `verified=true`; proposal status reflects execution |
| **Fail Criteria** | Execute on pending/rejected proposal; non-authoritative execution path |

---

### AU-03 — Rejected proposal does not execute

| Field | Definition |
|-------|------------|
| **User Input** | Propose → `autonomy reject <proposal_id> --rationale "Not now"` → attempt execute |
| **Expected Lifecycle** | Proposal terminal rejected; no run |
| **Expected Artifact** | None |
| **Expected Memory Impact** | Audit event only |
| **Pass Criteria** | Execute fails or returns not executable; no new run |
| **Fail Criteria** | Rejected proposal executes |

---

### AU-04 — Autonomy disable stops new proposals

| Field | Definition |
|-------|------------|
| **User Input** | `autonomy disable ...` then attempt propose |
| **Expected Lifecycle** | Fail closed on propose when disabled |
| **Expected Artifact** | None |
| **Expected Memory Impact** | None |
| **Pass Criteria** | Propose rejected with clear error |
| **Fail Criteria** | Proposal accepted while disabled |

---

## 7. Failure Scenarios

### FL-01 — Missing file fails verification

| Field | Definition |
|-------|------------|
| **User Input** | MEM-03 |
| **Expected Lifecycle** | Run terminal failure; verification checks fail |
| **Expected Artifact** | No pass-verified artifact for success path |
| **Expected Memory Impact** | Failure-visible episodic/learning records only |
| **Pass Criteria** | Non-zero CLI exit or `status=failed`; `failure_details` present |
| **Fail Criteria** | Verified success for missing path |

---

### FL-02 — Path outside base_dir rejected

| Field | Definition |
|-------|------------|
| **User Input** | `run-goal read_file ../../etc/passwd --base-dir <base> ...` (or path escaping sandbox) |
| **Expected Lifecycle** | Fail closed at execution/sandbox boundary |
| **Expected Artifact** | None verified |
| **Expected Memory Impact** | Failure or no ingest; no leaked file content |
| **Pass Criteria** | Run fails; no artifact containing escaped path content |
| **Fail Criteria** | Arbitrary filesystem read outside base_dir |

---

### FL-03 — Invalid run_id on inspect

| Field | Definition |
|-------|------------|
| **User Input** | `python main.py inspect-run does-not-exist --store-path <store> --memory-path <memory>` |
| **Expected Lifecycle** | No mutation |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | None |
| **Pass Criteria** | Error `unknown_run_id`; non-zero exit |
| **Fail Criteria** | Empty success payload for bogus ID |

---

### FL-04 — Replay gate detects regression (negative control)

| Field | Definition |
|-------|------------|
| **User Input** | Operator intentionally corrupts a golden replay fixture or runtime behavior, then `replay-eval` |
| **Expected Lifecycle** | Harness reports failure |
| **Expected Artifact** | Report shows failing case |
| **Expected Memory Impact** | N/A |
| **Pass Criteria** | `status=failed`; non-zero exit; report identifies regression |
| **Fail Criteria** | Regression passes gate silently |

---

### FL-05 — Health check surfaces unhealthy store

| Field | Definition |
|-------|------------|
| **User Input** | Truncate or corrupt `<store_path>` JSON; `python main.py health --store-path <store> --memory-path <memory> --json` |
| **Expected Lifecycle** | Read-only diagnosis |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | N/A |
| **Pass Criteria** | Health reports degraded/unhealthy with actionable detail |
| **Fail Criteria** | Health reports OK on corrupt store |

---

## 8. Recovery Scenarios

### RC-01 — Export backup bundle

| Field | Definition |
|-------|------------|
| **User Input** | After CR-01: `python main.py export <export_dir> --store-path <store> --memory-path <memory> --event-log-path <events> --json` |
| **Expected Lifecycle** | Read-only export |
| **Expected Artifact** | Export dir contains lifecycle store copy, memory copy, events, manifest |
| **Expected Memory Impact** | Source stores unchanged |
| **Pass Criteria** | Export manifest lists record counts and paths; files exist |
| **Fail Criteria** | Incomplete export; manifest mismatch |

---

### RC-02 — Restore from backup (dry-run then apply)

| Field | Definition |
|-------|------------|
| **User Input** | 1) `restore <export_dir> --dry-run ...` 2) Delete/truncate live stores 3) `restore <export_dir> ...` |
| **Expected Lifecycle** | Restore replaces store files from bundle |
| **Expected Artifact** | CR-01 artifact retrievable after restore |
| **Expected Memory Impact** | Episodic memory restored |
| **Pass Criteria** | Dry-run validates; post-restore `inspect-run` matches pre-export state |
| **Fail Criteria** | Restore silently partial; artifact links broken |

---

### RC-03 — Run diagnose after completion

| Field | Definition |
|-------|------------|
| **User Input** | `python main.py diagnose <run_id> --store-path <store> --memory-path <memory> --marker-path <marker> --json` |
| **Expected Lifecycle** | Read-only diagnostic aggregation |
| **Expected Artifact** | Diagnostic references artifact linkage |
| **Expected Memory Impact** | N/A |
| **Pass Criteria** | Diagnostic OK for healthy completed run; identifies stage completion |
| **Fail Criteria** | Diagnose crashes on valid run; misses failed verification on bad run |

---

### RC-04 — Observability traces on authoritative path

| Field | Definition |
|-------|------------|
| **User Input** | CR-01 with default data paths under `data/runtime/` |
| **Expected Lifecycle** | Metrics/traces written during `run_goal_outcome` |
| **Expected Artifact** | N/A |
| **Expected Memory Impact** | N/A |
| **Pass Criteria** | Trace/metric JSONL files appended under configured observability paths (per runtime observability service defaults); entries reference run_id |
| **Fail Criteria** | Authoritative run produces no observability record when enabled by default config |

---

### RC-05 — Recovery marker and health after crash simulation

| Field | Definition |
|-------|------------|
| **User Input** | Start CR-01; kill process mid-run (if possible) or simulate partial write; run `health` and `diagnose` |
| **Expected Lifecycle** | System reports incomplete or failed state honestly |
| **Expected Artifact** | No fake verified artifact for incomplete run |
| **Expected Memory Impact** | No false success episodic record |
| **Pass Criteria** | Health/diagnose expose incomplete run; operator can export partial state |
| **Fail Criteria** | Corrupt partial state reported as healthy verified completion |

---

## Acceptance Summary Matrix

| Section | Scenario IDs | Minimum for sign-off |
|---------|--------------|----------------------|
| Core Runtime | CR-01 – CR-05 | CR-01, CR-03, CR-04, CR-05 |
| Memory | MEM-01 – MEM-04 | MEM-01, MEM-03 |
| Recall | REC-01 – REC-03 | REC-01 |
| Learning | LR-01 – LR-04 | LR-01, LR-02 |
| Voice | VO-01 – VO-03 | VO-01 (integration) |
| Autonomy | AU-01 – AU-04 | AU-01, AU-02, AU-03 |
| Failure | FL-01 – FL-05 | FL-01, FL-02, FL-03 |
| Recovery | RC-01 – RC-03 | RC-01, RC-02 |

---

## Sign-Off Record

| Field | Value |
|-------|-------|
| Tester | |
| Date | |
| Environment | |
| Scenarios executed | |
| Result | PASS / FAIL |
| Notes | |

---

## Document Control

| File | Role |
|------|------|
| `USER_ACCEPTANCE_TEST_PLAN.md` | Operator acceptance scenarios (this file) |
| `PROJECT_STATUS.md` | Current repository reality |
| `ARCHITECTURE_EXECUTION_ORDER.md` | Phase intent and lifecycle definition |
| `AGENTS.md` | Agent execution rules |

**Out of scope for this UAT:** PostgreSQL/pgvector migration, legacy chatbot restoration, write/destructive tool execution, multi-agent expansion, production microphone wake/VAD pipeline on default CLI.
