# JARVIS v5.0 Execution Order — Stage 2 Practical Daily Assistant Layer

**Status:** Draft 1 — owner selected; no implementation started
**Stage:** Stage 2 — Practical Daily Assistant Layer
**Depends on:** certified v3.5 kernel + certified v4.0 intelligent assistant layer
**Purpose:** Define exact implementation order for v5 Stage 2 only
**Rule:** No v5 coding outside this execution order.

---

## 1. Purpose

This document defines the implementation order for **Stage 2 — Practical Daily Assistant Layer**.

It turns certified v4 from a capable command interface into a **daily usable assistant** for repeated project work: visibility into runs, approvals, memory, artifacts, tasks, and status — without manual inspection of internal files.

This is **not** a new master vision, master architecture, or replacement of v3.5/v4.

---

## 2. Governance and Reference Documents

v5 Stage 2 implementation is governed by:

* `AGENTS.md`
* `PROJECT_STATUS.md`
* `docs/v5/V5_EXECUTION_ORDER.md` (this document)

North-star and dependency context (read-only references; do not replace):

* `docs/master/JARVIS_MASTER_BLUEPRINT.md` — long-term JARVIS direction
* `docs/master/JARVIS_MASTER_ROADMAP.md` — Stage 2 scope and completion gate
* `docs/v4/certification/V4_SYSTEM_CERTIFICATION.md` — certified v4.0 baseline

v4 planning and certification docs remain authoritative for the intelligence layer. Do not replace v4 docs.

Do not create a separate `V5_PROJECT_RULES.md`.

---

## 3. Non-Negotiable Baseline

### v3.5 — certified frozen kernel

JARVIS v3.5.0 is certified and frozen.

v5 must not rebuild or replace:

* runtime lifecycle
* goal/run foundation
* memory foundation
* recall foundation
* artifact system
* verification foundation
* replay harness
* storage/event log foundation
* controlled autonomy base
* diagnostics/hardening foundation

### v4.0 — certified intelligent assistant layer

JARVIS v4.0 is certified and frozen as the intelligence layer.

v5 must not rebuild or replace:

* goal intake
* intent/clarification
* memory-aware reasoning
* planning intelligence
* v3.5 runtime bridge
* user-facing v4 text interface
* tool selection and risk intelligence
* research workflow
* coding workflow
* learning/correction integration
* v4 eval suite behavior

v5 **extends** certified v4 by adding **read-first daily assistant surfaces** over existing persisted state and certified runtime boundaries.

---

## 4. Stage 2 Scope

v5 Stage 2 focuses on making certified v4 usable in **daily repeated work**.

Primary foundations:

1. project/dashboard view
2. run history browser
3. approval queue/dashboard
4. memory browser / memory inspection
5. artifact browser
6. owner preference manager
7. current task list
8. pending decisions list
9. task pause/resume/cancel model
10. richer status reporting

Stage 2 completion gate (from master roadmap): the owner can use JARVIS daily for project/task tracking **without manually inspecting internal files**.

---

## 5. Explicitly Out of Scope for This Execution Order

Do **not** implement these under v5 Stage 2:

* voice (STT/TTS)
* owner voice recognition
* wake phrase
* camera/vision
* real-time monitoring
* robotics/sensors
* unrestricted autonomy
* self-healing
* replacing v3.5
* replacing v4
* new master architecture
* new master blueprint
* new master roadmap
* GUI/web dashboard (CLI-first Stage 2; richer UI may follow later stages)
* PostgreSQL migration
* MCP-first rewrite
* multi-agent swarm
* plugin marketplace
* full computer control
* hidden background monitoring

**Voice belongs to Stage 3** (`docs/master/JARVIS_MASTER_ROADMAP.md`) and requires a separate execution order after Stage 2 stability.

---

## 6. v5 Safety Rules

Every v5 phase must obey:

* **read-only first** — default surfaces are inspection and summary, not mutation
* **no destructive action without approval** — any state change follows existing v3.5/v4 approval boundaries
* **no external side effects** — no outbound network, filesystem writes, or tool execution from dashboard/history views
* **no uncontrolled memory writes** — memory browser is inspect-only unless an existing approved learning/preference path is used
* **no hidden background monitoring** — no daemons, watchers, or passive telemetry beyond explicit user commands
* **no voice/vision early** — Stage 3 only
* **v3.5 remains certified kernel** — no behavior changes on authoritative runtime path unless a verified release-blocking fix is approved separately
* **v4 remains certified intelligence layer** — v5 surfaces compose v4; they do not bypass it
* **every phase requires tests and PROJECT_STATUS update** — no checkpoint closure without evidence
* **no completion claim without evidence** — tests, demos, and status updates required

---

## 7. Execution Rules

### Rule 1 — One checkpoint at a time

Do not implement multiple v5 phases in one prompt unless explicitly approved.

### Rule 2 — Evidence required

A checkpoint is not complete unless:

* code is implemented
* focused tests/evals are added
* tests pass
* behavior is demonstrated
* `PROJECT_STATUS.md` is updated

### Rule 3 — v3.5 and v4 regression safety

Every checkpoint must preserve certified v3.5 and v4 behavior.

At minimum, run:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

When v4 behavior is touched indirectly, also run:

```bash
python scripts/v4_eval_suite.py
```

### Rule 4 — No hidden runtime path

v5 must read from and compose with the certified v3.5 runtime and v4 intelligence layers.

Do not create a competing runtime or bypass `run_goal_outcome()`.

### Rule 5 — Structured summaries first

Dashboard/history/approval/memory/artifact views must use typed contracts before CLI formatting.

### Rule 6 — Safe fallback required

If persisted data is missing, corrupt, or incomplete, v5 surfaces must report honest status — not invent runs, approvals, or memory.

### Rule 7 — Daily-use direction

Every checkpoint must move toward owner daily usability, not only internal developer introspection.

---

## 8. Phase Overview

v5 Stage 2 implementation will happen in these phases:

```text
Phase 1 — V5 Contracts and Dashboard Data Model
Phase 2 — Run History and Status Index
Phase 3 — Approval Queue View
Phase 4 — Memory Browser / Inspection View
Phase 5 — Artifact Browser
Phase 6 — Owner Preference Manager Foundation
Phase 7 — Current Task and Pending Decision View
Phase 8 — Pause/Resume/Cancel Task Model
Phase 9 — V5 User-Facing CLI Surface
Phase 10 — V5 Eval and Daily-Use Readiness
Phase 11 — V5 Stabilization and Certification
```

---

## 9. Phase 1 — V5 Contracts and Dashboard Data Model

### Goal

Define read-only data structures before building any v5 service or CLI.

### Build

Create contracts under `core/contracts/v5/` for:

* dashboard summary
* run history item / run history page
* run status summary
* approval queue item / approval summary
* memory summary / memory inspection item
* artifact summary / artifact detail reference
* owner preference snapshot
* current task item
* pending decision item
* daily assistant status summary

Contracts must be serializable, validated, and safe for empty/missing data.

### Why first

Daily assistant surfaces need stable typed views over heterogeneous persisted v3.5/v4 state.

### Acceptance Criteria

* contracts exist and reject invalid data
* no service layer yet
* no CLI yet
* no runtime behavior change
* no writes to memory, artifacts, or runs

### Tests

Add tests for:

* contract construction
* required fields
* invalid values
* serialization/deserialization
* empty-state shapes

### Completion Evidence

* focused tests pass
* full test suite passes
* `PROJECT_STATUS.md` updated

---

## 10. Phase 2 — Run History and Status Index

### Goal

Create a safe read-only service for browsing run history and status without changing certified runtime behavior.

### Build

Create services that index/read:

* persisted runs
* run status/lifecycle stage
* verification outcome
* linked artifact references
* failure/reflection summaries where available

Expose paginated/filterable read models only.

### Acceptance Criteria

* read-only access to existing persisted run data
* no mutation of run records
* no new runtime execution path
* honest empty-state when no runs exist
* works without external services

### Tests

Add tests for:

* empty history
* single run summary
* multi-run ordering/filtering
* missing/corrupt record handling
* status field mapping

### Completion Evidence

* focused tests pass
* full test suite + replay gate pass
* `PROJECT_STATUS.md` updated

---

## 11. Phase 3 — Approval Queue View

### Goal

Expose pending approvals and autonomy proposals in a user-readable way.

### Build

Create read-only approval queue service over existing v3.5 controlled autonomy records:

* pending proposals
* approved/rejected/expired states
* risk level and approval requirement metadata
* linked run/goal context where available

No new autonomy rules. No auto-approval.

### Acceptance Criteria

* pending items are visible and understandable
* no new approval authority
* no execution from queue view alone
* safe handling when queue is empty

### Tests

Add tests for:

* pending queue extraction
* state filtering
* risk/approval metadata preservation
* empty queue
* stale/expired proposal handling

### Completion Evidence

* focused tests pass
* full test suite + replay gate pass
* `PROJECT_STATUS.md` updated

---

## 12. Phase 4 — Memory Browser / Inspection View

### Goal

Allow safe inspection of memory summaries and provenance.

### Build

Create read-only memory inspection service over v3.5 memory stores:

* episodic summaries
* procedural/skill candidate references where exposed
* provenance/source metadata
* recall bundle references when available

No uncontrolled memory edits. No silent learning writes.

### Acceptance Criteria

* inspect-only by default
* provenance visible
* no write path except through existing approved v4 learning flows (unchanged)
* safe redaction/ truncation for large records

### Tests

Add tests for:

* empty memory store
* episodic item rendering
* provenance fields present
* inspect-only guarantee (no write APIs in this phase)
* conflict/missing metadata handling

### Completion Evidence

* focused tests pass
* full test suite + replay gate pass
* `PROJECT_STATUS.md` updated

---

## 13. Phase 5 — Artifact Browser

### Goal

Expose created artifacts and results with provenance and verification status.

### Build

Create read-only artifact browser service:

* artifact list/detail references
* operation/path/sha256 or equivalent provenance fields
* verification status linkage
* run/task association

### Acceptance Criteria

* read-only artifact access
* verification status visible
* no artifact mutation
* safe empty-state

### Tests

Add tests for:

* artifact listing
* detail reference resolution
* verification linkage
* missing artifact handling
* run association

### Completion Evidence

* focused tests pass
* full test suite + replay gate pass
* `PROJECT_STATUS.md` updated

---

## 14. Phase 6 — Owner Preference Manager Foundation

### Goal

Create a bounded preference inspection/update model with approval/safety rules.

### Build

Create preference contracts and service for:

* reading owner preference snapshot
* proposing preference updates
* requiring explicit approval before persistence
* audit trail of preference changes

Preferences must remain narrow (display defaults, notification verbosity, safe UI hints) — not autonomy expansion.

### Acceptance Criteria

* inspect path exists
* update path requires explicit approval
* no hidden preference writes
* defaults safe when unset

### Tests

Add tests for:

* default preferences
* approved update flow
* rejected/unapproved update blocked
* audit record shape
* invalid preference rejection

### Completion Evidence

* focused tests pass
* full test suite + replay gate pass
* `PROJECT_STATUS.md` updated

---

## 15. Phase 7 — Current Task and Pending Decision View

### Goal

Show active, stale, and pending tasks plus unresolved decisions.

### Build

Create read models for:

* current task list derived from active/pending runs and v4 plan state where available
* stale task detection (bounded heuristics; honest labeling)
* pending decisions list (approvals, clarifications, verification waits)
* project/dashboard aggregate summary composing Phases 2–6 outputs

### Acceptance Criteria

* dashboard summary composes existing read services
* stale/pending labels are honest, not speculative
* no task execution from view alone

### Tests

Add tests for:

* active task extraction
* stale task labeling
* pending decision aggregation
* dashboard summary composition
* empty project state

### Completion Evidence

* focused tests pass
* full test suite + replay gate pass
* `PROJECT_STATUS.md` updated

---

## 16. Phase 8 — Pause/Resume/Cancel Task Model

### Goal

Add safe lifecycle controls only through existing certified runtime boundaries.

### Build

Define bounded pause/resume/cancel operations that:

* map to existing run/task lifecycle semantics
* require approval when risk demands it
* never bypass verification or autonomy rules
* produce structured status updates visible in Phase 7 views

No new background scheduler. No silent cancellation.

### Acceptance Criteria

* lifecycle actions go through certified boundaries
* destructive cancel requires approval
* paused/resumed state reflected in status index
* v3.5/v4 behavior preserved for normal run path

### Tests

Add tests for:

* pause/resume happy path
* cancel with approval required
* invalid transition rejection
* status index updates after lifecycle action
* regression safety on default run path

### Completion Evidence

* focused tests pass
* full test suite + replay gate + v4 eval suite pass
* `PROJECT_STATUS.md` updated

---

## 17. Phase 9 — V5 User-Facing CLI Surface

### Goal

Add simple user-facing commands for dashboard, history, approval, memory, artifacts, and status.

### Build

Add v5 CLI entry via `main.py` (or documented subcommand tree) for:

* dashboard / project summary
* run history browse
* approval queue view
* memory inspect
* artifact browse
* preferences inspect/propose
* current tasks / pending decisions
* rich status report

CLI output must be user-readable; internal packets hidden in normal mode.

### Acceptance Criteria

* owner can inspect daily assistant state without reading raw JSON files manually
* commands are documented
* `--json` debug mode available where consistent with v4 patterns
* no v3.5/v4 command regression

### Tests

Add tests for:

* each CLI command smoke path
* help text
* json/normal output modes
* empty-state messaging
* main.py routing

### Completion Evidence

* focused tests pass
* full test suite + replay gate + v4 eval suite pass
* README/docs updated for v5 CLI quickstart
* `PROJECT_STATUS.md` updated

---

## 18. Phase 10 — V5 Eval and Daily-Use Readiness

### Goal

Add evals proving daily assistant usability and no v4/v3.5 regression.

### Build

Add:

* v5 daily-use scenario tests (dashboard, history, approvals, memory inspect, artifacts, tasks, status)
* `scripts/v5_eval_suite.py` local runner (non-zero on failure)
* `docs/v5/V5_EVAL_SUITE.md` documenting scenarios

Scenarios must cover repeated daily workflows, not only happy-path smoke.

### Acceptance Criteria

* daily-use scenarios pass
* v3.5 regression tests pass
* v4 eval suite passes
* replay gate passes
* no false "ready for daily use" claims

### Tests

Run:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
```

### Completion Evidence

* eval suite green
* docs current
* `PROJECT_STATUS.md` updated

---

## 19. Phase 11 — V5 Stabilization and Certification

### Goal

Finalize Stage 2 with certification evidence and release notes.

### Build

Run full verification gates. Create:

```text
docs/v5/certification/V5_SYSTEM_CERTIFICATION.md
docs/v5/certification/RELEASE_NOTES_v5.0.md
```

Update README with Stage 2 quickstart and safety notes.

### Acceptance Criteria

Stage 2 is complete only if:

* owner can inspect runs, approvals, memory, artifacts, tasks, and status via v5 CLI
* daily-use eval suite passes
* preference updates remain approval-bounded
* pause/resume/cancel obey certified boundaries
* v3.5 regression tests pass
* v4 eval suite passes
* replay gate passes
* docs and certification bundle are current

Commit:

```text
release: certify jarvis v5.0 practical daily assistant layer
```

### Completion Evidence

* certification docs exist
* full verification recorded in `PROJECT_STATUS.md`
* tag decision documented by owner (optional `v5.0.0` after certification)

---

## 20. What Must Not Be Done Early

Do not start Stage 2 with:

* voice or wake phrase work
* camera/vision pipelines
* web/GUI dashboard before CLI contracts and read services exist
* autonomous background task runners
* unrestricted file/system mutation from "dashboard" actions
* replacing v4 natural-language entry
* rewriting v3.5 persistence layout without an approved storage checkpoint

---

## 21. First Implementation Checkpoint

The first implementation checkpoint is:

```text
Phase 1 — V5 Contracts and Dashboard Data Model
```

Governance is defined by `AGENTS.md`, `PROJECT_STATUS.md`, and this document.

**No v5 coding should begin outside this execution order.**

At time of document creation: execution order exists; **implementation has not started**.

---

## 22. Final Execution Statement

JARVIS v5 Stage 2 must be built from **read-only visibility to bounded control**, not from new intelligence or new runtime paths.

Correct order:

```text
contracts
→ run history/status index
→ approval queue view
→ memory inspection
→ artifact browser
→ owner preferences
→ tasks/decisions/dashboard
→ pause/resume/cancel (bounded)
→ user-facing CLI
→ daily-use evals
→ certification
```

This order protects the certified v3.5 kernel and v4.0 intelligence layer while moving JARVIS toward the Stage 2 target:

```text
a practical daily assistant the owner can use without manually inspecting internal files
```

Voice, identity, and ambient interaction remain **Stage 3** and are intentionally deferred.
