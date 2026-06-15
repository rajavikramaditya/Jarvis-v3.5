# Stage 2H Normal Chat Entry Audit

**Checkpoint:** S2H-M0 — Normal Chat Entry Audit  
**Date:** 2026-06-15  
**Start HEAD:** `21baf99` — `docs: authorize stage 2h normal chat memory integration`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Audit/docs/status only — no runtime behavior change

---

## 1. Purpose

Audit the actual **normal chat / normal user input path** before Stage 2H implementation. Identify where owner text enters JARVIS, where memory intent detection can safely attach in **S2H-M1** (preview only), where accepted Stage 2G `memory project-os` command surfaces live, and what must remain untouched. **No runtime behavior change in S2H-M0.**

---

## 2. Current Repo State

| Field | Evidence |
|-------|----------|
| Stage 2F | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| Stage 2G | **ACCEPTED_WITH_NOTES** — S2G-M1..M7 command surfaces verified |
| Stage 2H | Authorized in master roadmap (S2H-M0..M6) |
| S2G command surface | `core/services/v4/project_memory_os_command_surface.py` + `text_cli.py` `memory project-os` routes |
| Full discover | **3794 OK, 1 skipped** (prior baseline; not rerun) |
| Release/tag | **Blocked** — v5.0.0 absent |
| Product release | **Not accepted** |

---

## 3. Normal Chat Entrypoints Found

| Entry | Invocation | Handler | Normal user text? |
|-------|--------------|---------|-------------------|
| **Default launcher** | `python main.py` (no args) | `main.py` → `core/services/v5/chat_shell.py::run_chat_shell` | **Yes** — interactive `JARVIS>` loop |
| **Owner chat alias** | `python main.py chat` / `python main.py jarvis` | Same `run_chat_shell` | **Yes** |
| **v4 natural goal** | `python main.py v4 "<goal>"` | `text_cli.py::v4_cli_main` → `_run_v4_pipeline` | **Yes** — one-shot NL goal |
| **v5 inspection CLI** | `python main.py v5 dashboard` … | `v5/cli_surface.py::v5_cli_main` | **No** — structured views only |
| **Kernel runtime** | `python main.py run-goal …` | `runtime_cli.py::cli_main` | **No** — deterministic execution path |
| **Structured v4 memory** | `python main.py v4 memory …` | `text_cli.py::v4_cli_main` memory branches | **No** — explicit subcommands, not free chat |
| **Stage 2G Project Memory OS** | `python main.py v4 memory project-os …` | `project_memory_os_command_surface.py` handlers | **No** — explicit proof commands |

**Owner “normal use” default:** `python main.py` → v5 chat shell → plain-language lines at `JARVIS>` prompt.

---

## 4. Actual Input Flow

### 4.1 Default normal chat (v5 shell)

```text
Owner types at JARVIS>
  → chat_shell.run_chat_shell (input_fn reads line)
  → handle_memory_os_path_command (session-only JSONL path; optional)
  → V5_VIEW_ALIASES (dashboard/status/tasks/… — not NL memory)
  → process_v4_goal_text(line, input_channel="v4_shell", execute_runtime=False)
      → Stage 2C NL memory commands (teach/confirm/recall/reject) if matched
      → _run_v4_pipeline(goal, execute_runtime=False, memory_os_path=session path)
          → V4RuntimeBridgeService.bridge → PlanningService.plan
              → MemoryReasoningService.evaluate (includes memory_need_classifier)
          → tool/research/coding/learning side paths (no auto execute in shell)
      → _try_render_normal_query_memory_recall (only if memory_os_path set — Stage 2C JSONL)
      → else render_user_response (composer)
```

### 4.2 v4 one-shot natural goal

```text
python main.py v4 "<goal>"
  → v4_cli_main → argparse goal
  → _run_v4_pipeline(goal, input_channel="v4_cli", optional --memory-os-path)
  → same post-pipeline recall hook + render_user_response
```

### 4.3 Existing memory signals already computed (not yet owner-visible in chat)

Inside `_run_v4_pipeline`, `PlanningService` → `MemoryReasoningService` → `memory_need_classifier.classify_memory_need` produces memory need signals stored on `V4RuntimeBridgeResult`:

- `goal_intake_summary` (goal_type, interpreted_goal, memory_need flag)
- `memory_decision_summary` (recall intent, relevance, preferred_source)

These are **already computed** for normal chat but are **not rendered as a dedicated owner-visible memory-intent preview** today.

### 4.4 Stage 2C vs Stage 2G vs Stage 2H (namespace separation)

| Layer | Mechanism | Store | Normal chat today |
|-------|-----------|-------|-------------------|
| **Stage 2C** | NL teach/confirm/recall + `--memory-os-path` / `memory os path set` | JSONL via `MemoryConfirmationService` | Optional recall via `_try_render_normal_query_memory_recall` |
| **Stage 2G** | `memory project-os *` commands | In-memory `ProjectMemoryStore` session | **Not wired into free chat** — command-only |
| **Stage 2H target** | Normal chat hooks at `process_v4_goal_text` seam | Start from S2G in-memory patterns; no hidden persistence | **Not implemented yet** |

Stage 2H must **not** conflate Stage 2C JSONL recall with Stage 2G Project Memory OS truth rules.

---

## 5. Safe S2H-M1 Integration Seam

**Recommended primary seam:** `core/services/v4/text_cli.py::process_v4_goal_text` immediately after `_run_v4_pipeline` returns and **before** `_try_render_normal_query_memory_recall` / `render_user_response`.

**Why this seam:**

1. Covers **both** default v5 chat shell and v4 one-shot NL goals with one hook.
2. `V4RuntimeBridgeResult` already contains intake + memory decision summaries — S2H-M1 can render **preview-only** facts without mutating answers.
3. Avoids changing `main.py` routing or v5 shell loop structure in M1.
4. Keeps Stage 2G `memory project-os` command surface unchanged as regression baseline.

**S2H-M1 preview content (planned, not implemented here):**

- Detected `goal_type`, `memory_need` signal, classifier reason
- Whether Project Memory OS would be consulted later (boolean preview flag only)
- Explicit `preview_only: True`, `answer_changed: False`

**Secondary seam (defer):** v4_cli_main duplicate hook only if `process_v4_goal_text` is bypassed — currently chat shell already delegates there; v4 CLI natural path calls `_run_v4_pipeline` directly and would need parallel preview append in M1 checkpoint scope.

**Not safe for S2H-M1:**

- `response_composer.py` answer mutation
- `_try_render_normal_query_memory_recall` behavior change (Stage 2C JSONL)
- `project_memory_os_command_surface.py` command handlers
- Any S2F runtime module contract change

---

## 6. Stage 2G Command Surface Location (unchanged baseline)

**Router:** `text_cli.py::v4_cli_main` when `argv[0] == "memory"` and `argv[1] == "project-os"`.

**Handlers:** `core/services/v4/project_memory_os_command_surface.py`

| Subcommand | Handler |
|------------|---------|
| `status` | `handle_project_memory_os_status_command` |
| `demo` | `handle_project_memory_os_demo_command` |
| `candidates` | `handle_project_memory_os_candidates_command` |
| `candidate-details` | `handle_project_memory_os_candidate_details_command` |
| `review` | `handle_project_memory_os_review_command` |
| `retrieve-preview` | `handle_project_memory_os_retrieve_preview_command` |
| `answer` | `handle_project_memory_os_answer_command` |
| `owner-report` | `handle_project_memory_os_owner_report_command` |

These remain the **safety reference** for S2H-M2..M6 behavior (confirmed-only, provenance, no provider/tool/internet).

---

## 7. Files Likely Needed for S2H-M1

| File | Role |
|------|------|
| `core/services/v4/normal_chat_memory_intent_preview.py` (new, name finalize at M1 start) | Read-only preview renderer from bridge intake/memory summaries |
| `core/services/v4/text_cli.py` | Narrow hook after `_run_v4_pipeline` in `process_v4_goal_text` (+ v4_cli_main path if required) |
| `tests/test_v4_normal_chat_memory_intent_preview.py` (new) | Preview fields present; no answer mutation; no file writes |
| `PROJECT_STATUS.md` | Checkpoint record |

**Reuse without modification (call/read only):**

- `memory_need_classifier.py`
- `runtime_bridge.py` / `planning_service.py` / `memory_reasoning.py` (existing pipeline)
- `project_memory_os_command_surface.py` (reference only in M1)

---

## 8. Files Forbidden for S2H-M1

- All **S2F runtime modules** (unless separate blocker fix authorized)
- `project_memory_os_command_surface.py` behavior changes
- `response_composer.py` answer-path changes
- `memory_confirmation_service.py` / JSONL persistence paths
- `main.py` launcher routing
- `chat_shell.py` loop changes (prefer hook via `process_v4_goal_text`)
- Roadmap, blueprint, AGENTS, contracts (except M1-listed new preview module if authorized)
- Provider/tool/internet adapters
- Persistence, bulk import, hidden auto-confirm

---

## 9. Risks

| Risk | Mitigation |
|------|------------|
| Owner confuses Stage 2C JSONL recall vs Stage 2G/2H Project Memory OS | Label preview store type; do not enable JSONL recall by default in Stage 2H |
| Preview leaks into certified answer text | M1 must append/separate preview block; `answer_changed: False` tests |
| Duplicate hooks in v4_cli_main and process_v4_goal_text | Prefer single hook in `process_v4_goal_text`; document v4 CLI gap if any |
| v5 shell bypass | Shell already calls `process_v4_goal_text` — single hook covers default chat |
| Hardcoded owner-facing intelligence | Preview renders pipeline summaries/classifier reason only |
| Weakening S2G command safety | Keep `memory project-os` commands as regression baseline; no auto-confirm |

---

## 10. Stop Conditions

Stop and report `OWNER_DECISION_REQUIRED_FOR_SCOPE_EXPANSION` if a Stage 2H checkpoint requires:

- Modifying S2F module contracts or behavior
- Writing JSONL/disk without explicit checkpoint authorization
- Wiring provider/tool/internet execution for memory truth
- Changing roadmap/blueprint/AGENTS/contracts outside allowed checkpoint files
- Default v5 shell behavior beyond documented preview/answer checkpoints
- Normal chat memory answers without evidence/provenance (before S2H-M3)
- Weakening retrieval gate, safety gate, or S2G command surface tests

**S2H-M0 confirmation:** No behavior change required for this audit checkpoint.

---

## 11. Owner-Visible Proof Plan

**S2H-M0 (this checkpoint — docs only):**

- Audit doc committed; PROJECT_STATUS marks S2H-M0 complete
- No runtime commands required to change

**S2H-M1 (future):**

```bash
python main.py
# At JARVIS> type a normal question that may need memory, e.g.:
# What reply language does owner like?
# Expect: memory intent preview block visible; main answer unchanged
```

```bash
python main.py v4 "What reply language does owner like?"
# Expect: same preview-only behavior on v4 NL path
```

**Regression baseline (unchanged):**

```bash
python main.py v4 memory project-os status
python main.py v4 memory project-os owner-report --text "Owner likes Hindi replies" --query "Hindi replies" --owner-note "owner confirms"
```

---

## 12. Audit Metadata

| Field | Value |
|-------|-------|
| Runtime files modified | **0** |
| New audit doc | this file |
| Next allowed checkpoint | **S2H-M1 — Memory Intent Detection Preview** |

**OWNER_VISIBLE_PROOF:** Normal chat entry paths documented; safe M1 seam = `process_v4_goal_text` post-pipeline hook; Stage 2G command surface location preserved; release/tag remain blocked.
