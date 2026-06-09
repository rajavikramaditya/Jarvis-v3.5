# ARCHITECTURE_EXECUTION_ORDER.md

## Purpose

This document defines the fixed execution order for building JARVIS v3.5.

Its job is to remove confusion about what to do next.

This file does not replace:

* `docs/architecture/ARCHITECTURE_BLUEPRINT.md`
* `docs/architecture/IMPLEMENTATION_BLUEPRINT.md`
* PROJECT_STATUS.md

This file only answers:

> What should be built first, next, and last?

---

# Source Documents

This execution order is derived from:

1. `docs/architecture/ARCHITECTURE_BLUEPRINT.md`
2. `docs/architecture/IMPLEMENTATION_BLUEPRINT.md`

No evolution roadmap is included in this version.

Evolution, multi-agent expansion, advanced autonomy, and future experimental upgrades are intentionally excluded until the base JARVIS runtime is stable.

---

# Golden Rule

Build one strong assistant kernel first.

Do not build:

* unnecessary multi-agent systems
* random feature expansions
* hardcoded chatbot behavior
* voice-first distractions
* autonomy before verification
* learning before durable runtime
* memory without provenance
* execution without approvals

---

# AI Startup Rule

Every AI assistant must read files in this order:

1. `docs/architecture/ARCHITECTURE_BLUEPRINT.md`
2. `docs/architecture/IMPLEMENTATION_BLUEPRINT.md`
3. PROJECT_STATUS.md
4. ARCHITECTURE_EXECUTION_ORDER.md

Then it must:

1. Find the first incomplete checkpoint.
2. Work only on that checkpoint.
3. Avoid suggesting unrelated work.
4. Avoid reordering checkpoints.
5. Avoid creating new architecture.
6. Avoid changing features unless explicitly approved.

---

# Document Roles

## ARCHITECTURE_BLUEPRINT.md

Location: `docs/architecture/ARCHITECTURE_BLUEPRINT.md`

Defines what JARVIS is.

## IMPLEMENTATION_BLUEPRINT.md

Location: `docs/architecture/IMPLEMENTATION_BLUEPRINT.md`

Defines how JARVIS should be built.

## PROJECT_STATUS.md

Defines current repository reality.

## ARCHITECTURE_EXECUTION_ORDER.md

Defines the required execution order.

---

# Execution Phases

## Phase 01 — Foundation Contracts

Goal:

Create stable contracts before adding behavior.

Build:

* packet envelope
* runtime contracts
* memory contracts
* artifact contracts
* approval contracts
* config loading
* telemetry skeleton
* structured state format

Do not build:

* full autonomy
* voice
* multi-agent system
* procedural learning
* broad tool execution

Exit criteria:

* contracts validate
* packets serialize and deserialize
* malformed packets fail
* existing legacy behavior remains protected

---

## Phase 02 — Runtime Lifecycle

Goal:

Create durable lifecycle state.

Build:

* goal intake
* run record
* plan record
* task record
* action record
* verification record
* artifact record
* reflection record
* legal status transitions
* pause/resume/cancel support

Required lifecycle:

goal
→ run
→ plan
→ task
→ action
→ verification
→ artifact
→ reflection

Do not build:

* memory-driven planning yet
* broad execution tools
* voice interface
* autonomous background work

Exit criteria:

* run can be created
* plan can be attached to run
* tasks can be attached to plan
* actions can be attached to tasks
* statuses are valid
* invalid transitions fail
* run survives restart

---

## Phase 03 — Tool Registry and Approval Gates

Goal:

Allow controlled execution.

Build:

* tool registry
* tool contracts
* read-only tool execution
* risk classification
* approval request model
* approval decision model
* audit log
* idempotency keys
* sandbox validation

Allowed first tools:

* read file
* list folder
* check file exists
* safe metadata inspection

Do not build yet:

* shell write execution
* file deletion
* external API side effects
* browser control
* autonomous write actions

Exit criteria:

* read-only action can execute
* unsafe action pauses
* approval gate blocks risky work
* repeated action does not duplicate side effects

---

## Phase 04 — Artifact Ownership

Goal:

Every useful output must become an artifact.

Build:

* artifact registration
* artifact hash
* artifact URI
* artifact metadata
* artifact links to run/task/action/verification
* artifact manifest

Do not allow:

* fake completion without artifact
* unlinked output
* artifact without provenance

Exit criteria:

* verified action produces artifact
* artifact links back to source run
* artifact hash is stable
* manifest can be inspected

---

## Phase 05 — Verification Ownership

Goal:

Completion must be controlled by verifier, not by model confidence.

Build:

* task verification
* run verification
* artifact verification
* check aggregation
* pass/fail/inconclusive states
* evidence records
* failure visibility

Rules:

* task cannot become done if required checks fail
* run cannot become done if verification fails
* artifact must include evidence

Do not allow:

* “looks good” completion
* model-only success claims
* hidden failed checks

Exit criteria:

* failed verification blocks completion
* passed verification allows completion
* verifier evidence is persisted

---

## Phase 06 — Memory Foundation

Goal:

Create layered memory without mixing memory types.

Build memory layers:

* working memory
* episodic memory
* semantic memory
* profile memory
* procedural memory

Rules:

* memory must keep provenance
* memory must keep confidence
* memory must keep source links
* memory must support supersession
* memory types must stay separate

Do not build:

* one giant vector database as memory
* transcript-only memory
* personal memory mixed with semantic memory
* procedural memory without verified success

Exit criteria:

* memory item can be saved
* memory item can be recalled
* memory item has source evidence
* expired/superseded memory is handled correctly

---

## Phase 07 — Retrieval and Recall

Goal:

Make memory useful during work.

Build:

* memory recall query
* artifact recall
* hybrid lexical retrieval
* semantic retrieval
* provenance-preserving recall bundle
* recall ranking
* recall filtering by memory type

Do not allow:

* unsupported recalled facts
* recall without source
* flooding planner with raw transcripts

Exit criteria:

* prior relevant run can be recalled
* recalled memory includes provenance
* irrelevant memory is filtered
* planner can receive context bundle

---

## Phase 08 — Recall-Informed Planning

Goal:

Close the first real learning loop.

Build:

* planner receives recall bundle
* planner uses prior episodes
* planner uses semantic facts
* planner uses procedural hints only when verified
* planner records which memory influenced the plan

Do not allow:

* hidden memory influence
* unverified procedural shortcuts
* memory rewriting planner behavior without trace

Exit criteria:

* previous successful run can improve future plan
* planner output cites memory IDs used
* bad memory can be ignored or superseded

---

## Phase 09 — Unified Goal-to-Outcome Entry

Goal:

Create one authoritative runtime path.

Build one entry that runs:

goal
→ run
→ plan
→ task
→ action
→ verification
→ artifact
→ memory ingest
→ reflection

Do not keep multiple competing verticals.

Do not wire legacy chatbot as the primary runtime.

Exit criteria:

* one command can run the full lifecycle
* memory ingest happens after completion
* reflection happens after run
* failures remain visible

---

## Phase 10 — Interface Layer

Goal:

Expose the runtime to the user.

Build:

* CLI entry
* run inspection
* task inspection
* artifact inspection
* memory inspection
* reflection inspection

Later:

* HTTP API
* WebSocket events
* chat UI
* voice UI

Do not build voice before CLI/runtime inspection is stable.

Exit criteria:

* user can submit goal from CLI
* user can inspect run state
* user can inspect artifact
* user can inspect memory and reflection

---

## Phase 11 — Learning Loop

Goal:

Make JARVIS improve from completed work.

Build:

* per-run reflection
* failure reflection
* correction history
* replay case generation
* skill candidate detection
* learning records

Do not build:

* model fine-tuning
* autonomous self-modification
* automatic skill promotion without verification

Exit criteria:

* completed run creates reflection
* failed run creates lesson
* replay case can be generated
* correction can affect future behavior

---

## Phase 12 — Procedural Memory and Skills

Goal:

Promote repeated verified success into reusable procedures.

Build:

* skill candidate records
* skill promotion rules
* skill metadata
* skill provenance
* skill tests
* skill recall

Rules:

* one success is not enough for skill promotion
* skill must have verification evidence
* skill must be replay-tested

Exit criteria:

* verified repeated workflow becomes candidate skill
* skill has tests
* skill can be recalled by planner
* bad skill can be rejected

---

## Phase 13 — Replay and Regression Evals

Goal:

Prevent JARVIS from getting worse.

Build:

* replay harness
* golden task set
* regression tests
* behavior comparison
* protected cases
* failure reports

Do not allow:

* prompt changes without replay
* skill promotion without replay
* memory policy changes without replay

Exit criteria:

* old tasks can be replayed
* regressions are detected
* improvements are measurable

---

## Phase 14 — Storage Upgrade Path

Goal:

Move from temporary local storage to long-term source of truth.

Build when needed:

* PostgreSQL schema
* migrations
* event log
* artifact store
* pgvector embeddings
* outbox table

Do not rush this before runtime behavior is stable.

Exit criteria:

* data persists across restart
* migrations work
* event log is append-only
* artifacts remain linked

---

## Phase 15 — Local Model and Embedding Stack

Goal:

Reduce cost and improve privacy.

Build:

* local embedding adapter
* local reranker adapter
* optional local LLM adapter
* model router
* fallback behavior

Do not replace cloud reasoning before quality is proven.

Exit criteria:

* embeddings can be generated locally
* recall uses embeddings
* model routing works
* fallback path is tested

---

## Phase 16 — Voice Runtime

Goal:

Add natural voice interface after core runtime is stable.

Build:

* wake word
* VAD
* STT
* TTS
* voice session state
* voice-to-goal flow
* spoken summary

Do not let voice bypass runtime.

Voice must submit goals into the same runtime lifecycle.

Exit criteria:

* spoken input creates run
* runtime processes run
* spoken summary returns result
* approvals remain visible

---

## Phase 17 — Controlled Autonomy

Goal:

Allow limited proactive behavior only after verification, memory, and approvals are stable.

Build:

* scheduled checks
* suggestion engine
* approval-first proactive tasks
* autonomy risk levels
* notification rules

Do not allow:

* unsupervised external side effects
* destructive actions
* hidden background execution

Exit criteria:

* proactive suggestion can be created
* user approval is required
* actions are logged
* autonomy can be disabled

---

## Phase 18 — Production Hardening

Goal:

Make JARVIS reliable enough for daily use.

Build:

* structured logging
* metrics
* traces
* backup/restore
* export/import
* data deletion
* failure recovery
* safe shutdown
* health checks

Exit criteria:

* failures are diagnosable
* backups work
* restore works
* user can delete data
* runtime can recover after crash

---

# Final Base-System Completion Criteria

JARVIS base system is complete when:

1. A user can submit a goal.
2. JARVIS creates a durable run.
3. JARVIS plans work.
4. JARVIS executes approved safe actions.
5. JARVIS verifies completion.
6. JARVIS produces artifacts.
7. JARVIS stores memory with provenance.
8. JARVIS recalls useful memory in future planning.
9. JARVIS reflects on outcomes.
10. JARVIS promotes verified procedures into skills.
11. JARVIS runs replay tests to prevent regression.
12. JARVIS exposes a usable CLI/interface.
13. JARVIS supports voice without bypassing runtime.
14. JARVIS logs and audits important actions.
15. JARVIS can recover from restart or crash.

Only after this base system is stable should evolution work begin.

---

# Forbidden Shortcut List

Do not:

* expand chatbot prompts as architecture
* add regex-heavy intent patches
* mix memory layers
* skip verification
* claim completion without evidence
* build multi-agent system early
* add voice before runtime is stable
* add autonomy before approvals
* add tool execution before sandboxing
* fine-tune before memory/tools/evals are mature
* rewrite the whole project without approval
* create fake success states
* let lower modules return user-facing final responses

---

# Cursor / Coding Agent Rule

When using Cursor or another coding agent:

The prompt must always specify:

1. Current checkpoint
2. Allowed files
3. Forbidden files
4. Required tests
5. Expected output
6. Verification command
7. No unrelated work

Cursor must not decide the next checkpoint by itself.

---

# Next Work Selection Rule

To decide next work:

1. Read PROJECT_STATUS.md.
2. Find current incomplete checkpoint.
3. Locate that checkpoint in this file.
4. Perform only that checkpoint.
5. Update PROJECT_STATUS.md after verification.

If no PROJECT_STATUS.md exists yet:

1. Create PROJECT_STATUS.md.
2. Audit current repo state.
3. Map current repo to nearest checkpoint.
4. Mark previous checkpoints as COMPLETE only with evidence.
5. Mark current checkpoint as IN_PROGRESS.

---

# Change Control

This file can change only when:

* architecture changes
* implementation blueprint changes
* base-system scope changes
* user explicitly approves execution-order update

Every change must be recorded in PROJECT_STATUS.md.

---

# Final Rule

Architecture defines destination.

Implementation blueprint defines method.

Project status defines current reality.

This document defines execution order.

No AI assistant may replace execution order with personal opinion.
