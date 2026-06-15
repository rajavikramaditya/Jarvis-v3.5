# Stage 2G Runtime Entry Audit

**Checkpoint:** S2G-M0 — Stage 2G Governance and Runtime Entry Audit  
**Date:** 2026-06-15  
**Start HEAD:** `70c6eec` — `docs: authorize stage 2g human visible memory os integration`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Audit/docs/status only — no runtime command behavior change

---

## 1. Purpose

Identify the safest runtime entry seam for **human-visible Stage 2G Memory OS commands** after accepted Stage 2F wiring. Owner goal: JARVIS should feel improved during normal use (status, demo, review, retrieval preview, provenance) without hidden persistence, auto-confirm, bulk import, or autonomous learning.

---

## 2. Current Repo State

| Field | Evidence |
|-------|----------|
| Stage 2F | S2F-M1..M10 complete; demo **ACCEPTED_WITH_NOTES** |
| Stage 2G | Authorized in master roadmap (S2G-M0..M7) |
| S2F substrate | In-memory modules + demo harness; no production CLI wiring yet |
| Full discover | **3733 OK, 1 skipped** (`ac4c64e`) |
| Learning Brain eval | **19/19 PASS** |
| Release/tag | **Blocked** — v5.0.0 absent |
| Stage 2C JSONL path | `--memory-os-path` explicit; teach/confirm/recall intact |

---

## 3. Stage 2G Target

Expose S2F runtime modules through **approved command surfaces** so the owner can:

- See Memory OS status and acceptance state
- Run the S2F demo without unit tests
- Preview/review candidates with explicit owner decisions
- Preview retrieval selections with `why_selected` and evidence refs
- Later (S2G-M5+): restricted memory-augmented answers with provenance
- Run health/conflict/safety owner reports (preview-only)

Default: **in-memory Project Memory OS session** for S2G commands unless a checkpoint explicitly authorizes durable writes.

---

## 4. Runtime Entrypoints Found

| Entry | Path | Role |
|-------|------|------|
| **Default launcher** | `main.py` | No args → v5 `chat_shell`; routes `v4`, `v5`, `chat`, else `runtime_cli` |
| **v4 CLI** | `main.py v4 …` → `core/services/v4/text_cli.py::v4_cli_main` | Structured memory subcommands + natural-language goals |
| **v5 shell** | `main.py chat` → `core/services/v5/chat_shell.py` | Delegates natural goals to `process_v4_goal_text`; v3 memory views |
| **Status facts** | `core/services/v4/status_aggregator.py` | Reads `PROJECT_STATUS.md`; powers status answers |
| **Stage 2C memory** | `text_cli.py` `MEMORY_SUBCOMMANDS` | teach/confirm/recall/inspect/candidates/audit/… (JSONL + `--memory-os-path`) |
| **S2F harness** | `memory_os_implementation_demo.py` | In-memory end-to-end proof (not CLI-wired) |

**Primary S2G integration seam:** `text_cli.py` — same pattern as existing `python main.py v4 memory <subcommand>` argv routing and natural-goal dispatch in `v4_cli_main`.

**Secondary seam (later checkpoint):** v5 `chat_shell` may forward `memory project-os …` only after S2G-M1..M3 prove safe in v4 CLI.

---

## 5. Current Normal-Use Command Path

```text
Owner
  → main.py [no args]     → v5 chat_shell (default)
  → main.py v4 "<goal>"   → v4_cli_main → process_v4_goal_text / memory commands
  → main.py v4 memory …   → structured Stage 2C JSONL memory commands
  → main.py run-goal …    → runtime_cli (kernel execution, separate memory world)
```

Natural-language status questions already route through v4 intake → `response_composer` + `status_aggregator` (see `tests/test_v4_text_cli.py` checkpoint queries). **Structured Memory OS visibility is missing** — help text still says "Project Memory OS" and "Not available yet."

---

## 6. Safe Integration Seams

| Future capability | Safest add point | S2F modules to call |
|-------------------|------------------|---------------------|
| Status (S2G-M1) | `v4_cli_main` new subcommand + optional natural-goal alias | `status_aggregator`, `PROJECT_STATUS`, import smoke for S2F modules |
| Demo (S2G-M2) | Same + thin command renderer | `memory_os_implementation_demo` |
| Review (S2G-M3) | Same; in-memory `ProjectMemoryStore` session | `knowledge_ingestion_dry_run`, `owner_review_control_surface` |
| Retrieval preview (S2G-M4) | Same | `memory_retrieval_gate` |
| Restricted answer (S2G-M5) | `process_v4_goal_text` / composer hook (separate checkpoint) | `memory_retrieval_gate` + composer boundary |
| Health/conflict/safety (S2G-M6) | Same as status/demo | `memory_health_audit`, `memory_conflict_dedupe_preview`, `tool_internet_candidate_safety_gate` |

**Recommended namespace:** `memory project-os <subcommand>` to avoid collision with Stage 2C `memory candidates`, `memory audit`, `memory recall`.

Example: `python main.py v4 memory project-os status`

Alternative internal prefix: extend `MEMORY_SUBCOMMANDS` only after naming collision analysis per checkpoint.

---

## 7. Proposed S2G Command Naming Map

| Owner-facing intent | Proposed command | Maps to checkpoint | Notes |
|--------------------|------------------|-------------------|-------|
| Memory OS status | `memory project-os status` | S2G-M1 | Acceptance, module availability, tag blocked |
| Run wiring demo | `memory project-os demo` | S2G-M2 | Wraps S2F-M10 harness |
| List dry-run candidates | `memory project-os candidates` | S2G-M3 | S2F dry-run cards; not Stage 2C JSONL candidates |
| Owner review action | `memory project-os review` | S2G-M3 | confirm/reject/defer explicit flags |
| Retrieval preview | `memory project-os retrieve-preview` | S2G-M4 | why_selected, budget; no answer text |
| Health report | `memory project-os health` | S2G-M6 | Read-only preview |
| Conflict/dedupe preview | `memory project-os conflict-preview` | S2G-M6 | Preview-only |
| External safety summary | `memory project-os safety` | S2G-M6 | Supplied candidates only |

Natural-language aliases (optional, S2G-M1+): route only when intake classifies as status/demo — **never** auto-persist.

---

## 8. Files Likely Needed for S2G-M1

| File | Role |
|------|------|
| `core/services/v4/project_memory_os_command_surface.py` (new) | Read-only status renderer; no mutation |
| `core/services/v4/text_cli.py` | Wire `memory project-os status` argv branch |
| `tests/test_v4_project_memory_os_command_surface.py` (new) | Command output + no side effects |
| `PROJECT_STATUS.md` | Checkpoint record |

Reuse without modification: `status_aggregator.py`, all S2F-M1..M10 modules (import/call only).

---

## 9. Files Explicitly Forbidden for S2G-M1

- All S2F runtime modules (unless blocker fix authorized separately)
- `response_composer.py` answer-path changes
- `memory_confirmation_service.py` / JSONL persistence paths
- `chat_shell.py` wiring (defer to post-M1)
- Roadmap, blueprint, AGENTS, contracts
- Persistence, bulk import, provider/tool/internet adapters

---

## 10. Risk Analysis

| Risk | Mitigation |
|------|------------|
| Collision with Stage 2C `memory *` commands | Use `project-os` sub-namespace; document in help |
| Owner confuses JSONL Memory OS vs Project Memory OS | Status output must label store type and `--memory-os-path` requirement for JSONL |
| Hidden JSONL writes | S2G-M1 read-only; no `MemoryConfirmationService` in status path |
| Phrase-table / hardcoded answers | Render PROJECT_STATUS + module availability facts only |
| v5 shell bypass | Do not wire v5 until v4 commands proven |
| Import-time side effects | S2F modules declare no import-time mutation; verify in tests |

---

## 11. Parser / Status Compatibility (pre S2G-M1)

`status_aggregator.load_project_status_snapshot` already reads:

- `Next allowed checkpoint` / `Next allowed action`
- `Latest checkpoint`, `Stage 2F wiring`, release acceptance fields

**S2G-M1 should:** emit status text consistent with these fields; update PROJECT_STATUS checkpoint id after each S2G milestone. No parser change required for M1 unless new snapshot fields added.

---

## 12. S2F Module Import Verification

All S2F modules exist and are importable without network/persistence:

- `temporal_awareness`, `project_memory_store`, `evidence_citation_runtime`
- `memory_health_audit`, `memory_conflict_dedupe_preview`
- `knowledge_ingestion_dry_run`, `owner_review_control_surface`
- `memory_retrieval_gate`, `tool_internet_candidate_safety_gate`
- `memory_os_implementation_demo`

Contracts unchanged. Future command surface calls public APIs only.

---

## 13. Blocked Items (unchanged)

- v5.0.0 tag / product release acceptance
- Persistent bulk import / directory scan
- Autonomous browsing / internet fetch / tool execution / provider calls
- UI/menu graphical browser
- Embeddings/RAG/vector/graph production
- LoRA/QLoRA
- Hidden auto-save / auto-confirm
- Global inject-all-memory in answers

---

## 14. Recommended S2G-M1 Scope

**In scope:**

- `python main.py v4 memory project-os status` (and `memory project-os help` stub listing planned commands)
- Output: Stage 2F acceptance, S2G progress, S2F module import availability, PROJECT_STATUS snapshot, release/tag blocked, next checkpoint
- Unit tests: output contains required fields; no file writes; no JSONL mutation

**Out of scope for M1:**

- Demo/review/retrieval/answer wiring (M2–M5)
- v5 chat integration
- Persistence flags
- Help text rewrite for full Stage 2G (minimal addition only)

---

## 15. Stop Conditions for Future Implementation

Stop and report `OWNER_DECISION_REQUIRED_FOR_SCOPE_EXPANSION` if a checkpoint requires:

- Modifying S2F module contracts or behavior
- Writing JSONL/disk without explicit checkpoint authorization
- Wiring provider/tool/internet execution
- Changing roadmap/blueprint/AGENTS/contracts
- v5 default shell behavior change without owner approval
- Weakening retrieval gate or safety gate tests

---

## 16. Owner-Visible Proof Plan

**After S2G-M1 (future):**

```bash
python main.py v4 memory project-os status
```

**Baseline (now — Stage 2F):**

```bash
python -m unittest tests.test_v4_memory_os_implementation_demo
python scripts/learning_brain_eval_suite.py
```

**After S2G-M7:** owner interaction script covering status → demo → review → retrieve-preview → restricted answer → health/safety report.

---

## 17. Audit Metadata

| Field | Value |
|-------|-------|
| Runtime files modified | 0 |
| New audit doc | this file |
| Temp JSONL cleanup | 0 deleted (paths in git status referred to non-repo/missing files; basename rule applied) |
| Next allowed checkpoint | **S2G-M1 — Memory OS Status Command Surface** |

**OWNER_VISIBLE_PROOF:** Entry seam documented; Stage 2C vs Project Memory OS namespace separated; S2G-M1 file budget identified; release/tag remain blocked.
