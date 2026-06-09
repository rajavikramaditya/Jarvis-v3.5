# JARVIS v4.0 Execution Order

**Status:** Draft 1
**Depends on:** `docs/v4/V4_VISION.md`, `docs/v4/V4_ARCHITECTURE_BLUEPRINT.md`
**Baseline:** JARVIS v3.5.0 Certified Base Kernel
**Purpose:** Define exact implementation order for v4
**Rule:** No v4 coding outside this execution order.

---

## 1. Purpose

This document defines the implementation order for JARVIS v4.0.

The vision document defines what v4 must become.

The architecture blueprint defines how v4 should be shaped.

This execution order defines what to build first, second, third, and how each checkpoint is proven complete.

No checkpoint should be selected by opinion.

No feature should be implemented just because it sounds useful.

Every implementation task must map to a checkpoint in this document.

---

## 2. Non-Negotiable Baseline

JARVIS v3.5.0 is certified and frozen.

v4 must not rebuild v3.5.

Do not rebuild:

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

v4 extends v3.5 by adding intelligence, reasoning, planning quality, tool selection, memory utilization, research/coding workflows, and user-ready interaction.

### Governance documents

v4 implementation is governed by:

* `AGENTS.md`
* `PROJECT_STATUS.md`
* `docs/v4/V4_EXECUTION_ORDER.md`

Do not create a separate `V4_PROJECT_RULES.md`.

---

## 3. Execution Rules

### Rule 1 — One checkpoint at a time

Do not implement multiple checkpoints in one prompt unless explicitly approved.

### Rule 2 — Evidence required

A checkpoint is not complete unless:

* code is implemented
* tests/evals are added
* tests pass
* behavior is demonstrated
* `PROJECT_STATUS.md` is updated

### Rule 3 — v3.5 regression safety

Every checkpoint must preserve v3.5 behavior.

At minimum, run:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

When relevant, also run:

```bash
python scripts/ci_replay_gate.py
```

### Rule 4 — No hidden runtime path

v4 must use the certified v3.5 runtime path.

Do not create a competing runtime.

### Rule 5 — Structured decisions first

Model output must become structured decisions before it can affect tools, memory, planning, or execution.

### Rule 6 — Safe fallback required

If a model/provider fails, JARVIS must fail safely.

It must not hallucinate capability.

### Rule 7 — User-ready direction

Every checkpoint must move toward natural user use, not only internal developer testing.

---

## 4. Phase Overview

v4 implementation will happen in these phases:

```text
Phase 1 — v4 contracts and structured decision schemas
Phase 2 — reasoning provider abstraction
Phase 3 — real provider configuration and safe fallback
Phase 4 — natural language goal intake
Phase 5 — intent interpretation and clarification
Phase 6 — memory-aware reasoning
Phase 7 — planning intelligence
Phase 8 — v3.5 runtime bridge for natural goals
Phase 9 — user-facing v4 text interface
Phase 10 — tool selection and risk intelligence
Phase 11 — research workflow
Phase 12 — coding workflow
Phase 13 — learning/correction integration
Phase 14 — v4 eval suite and user-readiness tests
Phase 15 — v4 stabilization and certification
```

---

## 5. Phase 1 — v4 Contracts and Structured Decision Schemas

### Goal

Define v4 data contracts before connecting any model.

### Build

Create contracts for:

* goal intake result
* intent interpretation
* clarification decision
* reasoning request
* reasoning response
* plan draft
* memory-use decision
* tool-use decision
* verification strategy
* final response plan
* provider failure result

### Why first

Before adding LLM calls, JARVIS must know what structured outputs it expects.

### Acceptance Criteria

* contracts exist
* contracts are type-safe
* invalid data is rejected
* no provider integration yet
* no runtime bypass

### Tests

Add tests for:

* contract construction
* required fields
* invalid values
* serialization/deserialization
* failure result shape

### Completion Evidence

* focused tests pass
* full test suite passes
* `PROJECT_STATUS.md` updated

---

## 7. Phase 2 — Reasoning Provider Abstraction

### Goal

Create provider-independent model access boundary.

### Build

Create abstraction for:

* provider request
* provider response
* model profile
* provider capability
* provider error
* usage metadata
* timeout/fallback result

Add a deterministic fake provider for tests.

### Why before real API

The system must be testable without paid API access.

### Acceptance Criteria

* no provider-specific logic leaks outside provider layer
* fake provider supports predictable test responses
* provider errors are structured
* no real API required

### Tests

Add tests for:

* fake provider success
* fake provider failure
* timeout/error behavior
* structured output parsing path
* provider abstraction boundary

### Completion Evidence

* focused tests pass
* full test suite passes
* no external secrets required

---

## 8. Phase 3 — Real Provider Configuration and Safe Fallback

### Goal

Allow one real reasoning provider to be configured safely.

### Build

Add:

* environment/config loading for provider keys
* provider availability check
* one real provider adapter
* safe fallback when missing/unavailable
* usage/cost metadata where possible

### Required Behavior

If no provider is configured:

JARVIS must say intelligence provider is unavailable.

It must not pretend to reason.

### Acceptance Criteria

* real provider optional
* tests do not require real API key
* missing key path is safe
* provider failure path is safe
* secrets are not committed

### Tests

Add tests for:

* no key configured
* provider unavailable
* fake provider fallback
* config validation
* safe error message

### Completion Evidence

* focused tests pass without API key
* full test suite passes
* README documents provider setup

---

## 9. Phase 4 — Natural Language Goal Intake

### Goal

Accept natural user goals and convert them into structured intake.

### Build

Create goal intake service that identifies:

* raw input
* interpreted goal
* goal type
* domain
* expected output
* risk hint
* memory need hint
* tool need hint
* missing information hint

### Acceptance Criteria

* works with Hindi, Hinglish, and English examples
* supports deterministic/fake provider testing
* does not execute tools
* does not update memory
* does not bypass v3.5 runtime

### Tests

Add eval/test cases for:

* project planning request
* research request
* coding request
* memory question
* risky action request
* unclear request
* casual question

### Completion Evidence

* intake tests pass
* full suite passes
* sample command or harness demonstrates goal intake

---

## 10. Phase 5 — Intent Interpretation and Clarification

### Goal

Decide whether JARVIS can proceed or must ask a targeted question.

### Build

Add:

* intent interpreter
* clarification decision service
* missing-information detection
* risk-aware clarification response

### Acceptance Criteria

JARVIS asks clarification when:

* target is unknown
* success criteria are unclear
* action may have side effects
* approval is required
* scope is ambiguous

JARVIS does not ask clarification when:

* evidence can be safely inspected
* request is simple
* current docs/status can answer
* user only asked for brainstorming

### Tests

Add tests for:

* lazy question prevention
* targeted clarification
* side-effect clarification
* safe default behavior
* unclear prompt handling

### Completion Evidence

* clarification tests pass
* full suite passes
* examples documented

---

## 11. Phase 6 — Memory-Aware Reasoning

### Goal

Make v4 use v3.5 memory intentionally.

### Build

Add memory reasoning service that decides:

* whether memory is needed
* which memory type is relevant
* recall query
* memory relevance
* memory influence summary
* conflict handling

### Required Rule

If memory conflicts with current repository evidence, repository evidence wins.

### Acceptance Criteria

* targeted memory recall works
* irrelevant memory is not blindly injected
* memory influence can be reported
* stale/conflicting memory is handled safely

### Tests

Add tests for:

* relevant memory selected
* irrelevant memory ignored
* conflicting memory detected
* memory influence reported
* missing memory handled safely

### Completion Evidence

* memory-reasoning tests pass
* full suite passes
* no regression in existing recall tests

---

## 12. Phase 7 — Planning Intelligence

### Goal

Create useful plans from interpreted goals.

### Build

Add planning service that produces:

* goal summary
* assumptions
* success criteria
* task breakdown
* dependencies
* tool needs
* memory needs
* risk/approval needs
* verification approach
* expected output/artifact

### Acceptance Criteria

* planning output is structured
* plans include success criteria
* plans include verification strategy
* risky plans include approval needs
* model confidence alone is not treated as evidence

### Tests

Add tests for:

* project planning
* research planning
* coding planning
* memory recall planning
* risky action planning
* missing verification rejected

### Completion Evidence

* planning tests pass
* full suite passes
* sample plans reviewed

---

## 13. Phase 8 — v3.5 Runtime Bridge for Natural Goals

### Goal

Connect v4 structured decisions to the certified v3.5 runtime path.

### Build

Add bridge that can take:

```text
natural user goal
→ structured intent
→ structured plan
→ v3.5-compatible run request
```

### Required Rule

v3.5 runtime remains authoritative.

No parallel execution system.

### Acceptance Criteria

* natural goal can become v3.5 run input
* v3.5 lifecycle remains intact
* outputs remain inspectable
* artifacts/verification still belong to v3.5 systems
* failure is reported safely

### Tests

Add tests for:

* bridge happy path
* invalid plan rejected
* v3.5 runtime call path
* runtime failure handling
* no bypass of approval/verification

### Completion Evidence

* bridge tests pass
* full suite passes
* sample natural-goal run demonstrated

---

## 14. Phase 9 — User-Facing v4 Text Interface

### Goal

Create a usable text-first entry point for v4.

### Build

Add an interface that allows:

```text
Jarvis, <natural goal>
```

without requiring user to know internal modules.

### Interface Requirements

It should show:

* understood goal
* clarification if needed
* plan summary
* approval request if needed
* result summary
* verification evidence
* next step

### Acceptance Criteria

* user can enter natural language
* internal packets are hidden from normal output
* inspect/debug mode is still available
* provider unavailable message is clear
* errors are understandable

### Tests

Add tests for:

* normal response
* clarification response
* provider unavailable response
* verification summary response
* error response

### Completion Evidence

* interface tests pass
* full suite passes
* README quickstart updated

---

## 15. Phase 10 — Tool Selection and Risk Intelligence

### Goal

Allow JARVIS to choose tools intelligently and safely.

### Build

Add tool decision service that returns:

* tool candidate
* reason
* required inputs
* risk level
* approval requirement
* verification hint

### Acceptance Criteria

* low-risk read-only tools can be selected safely
* risky actions require approval
* invalid tool arguments are rejected
* tool outputs are logged/traceable
* external content is treated as data, not instruction

### Tests

Add tests for:

* read-only tool selection
* risky write approval requirement
* invalid tool argument rejection
* tool-not-found behavior
* prompt-injection style tool output isolation

### Completion Evidence

* tool decision tests pass
* full suite passes
* replay gate passes if affected

---

## 16. Phase 11 — Research Workflow

### Goal

Enable grounded research workflow.

### Build

Add research workflow that can:

* define research scope
* break into subquestions
* retrieve/search evidence
* compare sources
* identify conflict
* synthesize answer
* cite evidence
* state uncertainty
* recommend next action

### Acceptance Criteria

* current/changeable facts require retrieval/search
* citations are preserved
* uncertainty is stated
* source conflict is reported
* model-only answer is not enough for research requiring current facts

### Tests/Evals

Add evals for:

* source-backed answer
* insufficient evidence
* conflicting sources
* stale information risk
* citation preservation
* recommendation quality

### Completion Evidence

* research evals pass
* full suite passes
* sample research artifact produced

---

## 17. Phase 12 — Coding Workflow

### Goal

Enable safe codebase-aware coding workflow.

### Build

Add coding workflow that can:

* read project rules/status
* inspect repo evidence
* create safe change plan
* request approval for modifications
* apply minimal approved changes
* run tests
* report evidence
* update project status only when verified

### Acceptance Criteria

* no guessing repository state
* no architecture rewrite without explicit request
* no claim of passing tests without evidence
* no completion without verification
* failed tests are reported honestly

### Tests/Evals

Add evals for:

* inspect-only coding plan
* safe modification proposal
* approved edit path
* failed test handling
* status update only after verification
* no unauthorized write

### Completion Evidence

* coding evals pass
* full suite passes
* sample coding workflow demonstrated

---

## 18. Phase 13 — Learning and Correction Integration

### Goal

Make user corrections and outcomes influence future behavior.

### Build

Connect v4 outcomes to v3.5 learning foundation.

Learning inputs:

* user correction
* failed run
* successful run
* repeated task pattern
* verification failure
* approved lesson

Learning outputs:

* memory update
* failure lesson
* correction record
* replay case
* skill candidate
* preference update

### Acceptance Criteria

* correction can be stored
* correction can influence future plan
* failed run can produce lesson
* repeated success can suggest skill candidate
* learning is inspectable

### Tests

Add tests for:

* correction stored
* correction retrieved later
* failure lesson generated
* learning skipped for low-value run
* user can see what was learned

### Completion Evidence

* learning tests pass
* full suite passes
* memory/skill tests remain passing

---

## 19. Phase 14 — v4 Eval Suite and User-Readiness Tests

### Goal

Create evals that prove v4 behavior, not just unit correctness.

### Build

Create v4 eval suite for:

* natural goal understanding
* clarification quality
* planning quality
* memory relevance
* tool selection
* research quality
* coding workflow
* verification discipline
* provider fallback
* approval boundary
* user-facing response quality

### User Acceptance Scenarios

At minimum:

1. Ask project next step
2. Ask why v3.5 is frozen
3. Ask research recommendation
4. Ask coding plan
5. Ask memory recall
6. Ask risky action
7. Ask unclear task
8. Provider unavailable case
9. Failed verification case
10. Correction affects future behavior

### Acceptance Criteria

* v4 eval suite runs locally
* failures are understandable
* evals are documented
* CI/replay strategy defined
* v3.5 tests remain passing

### Completion Evidence

* v4 eval suite passes
* full suite passes
* replay gate passes
* UAT checklist updated

---

## 20. Phase 15 — v4 Stabilization and Certification

### Goal

Prepare v4 for real user use.

### Build

Finalize:

* documentation
* README usage
* provider setup
* safety warnings
* user workflows
* known limitations
* certification report
* release notes

### Required Verification

Run:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
```

Run v4 eval suite.

Run user acceptance scenarios.

### Acceptance Criteria

v4 is complete only if:

* natural goal intake works
* reasoning provider works
* v3.5 runtime remains authoritative
* memory is actively used
* clarification works
* planning is useful
* tool selection is intelligent
* research workflow works
* coding workflow works
* verification is mandatory
* corrections influence future behavior
* risky actions require approval
* user can use JARVIS without internal module commands
* v3.5 regression tests pass
* v4 evals pass
* docs are current

### Completion Evidence

Create:

```text
docs/v4/certification/V4_SYSTEM_CERTIFICATION.md
docs/v4/certification/RELEASE_NOTES_v4.0.md
```

Commit:

```text
release: certify jarvis v4.0 intelligent assistant
```

---

## 21. What Must Not Be Done Early

Do not start with:

* GUI
* voice
* MCP-first rewrite
* multi-agent swarm
* plugin marketplace
* full computer control
* local model optimization
* database/backend rewrite
* prompt-only chatbot
* direct model-to-tool execution

These may come later only after reasoning, structured planning, safety, and v3.5 bridge are working.

---

## 22. First Implementation Checkpoint

The first implementation checkpoint is:

```text
Phase 1 — v4 Contracts and Structured Decision Schemas
```

Governance is defined by `AGENTS.md`, `PROJECT_STATUS.md`, and this document.

No v4 coding should begin outside this execution order.

---

## 23. Final Execution Statement

JARVIS v4 must be built from structure to intelligence, not from hype to code.

Correct order:

```text
contracts
→ provider abstraction
→ safe provider config
→ goal intake
→ clarification
→ memory-aware reasoning
→ planning
→ v3.5 runtime bridge
→ user interface
→ tool intelligence
→ research
→ coding
→ learning
→ evals
→ certification
```

This order protects the certified v3.5 kernel while moving JARVIS toward the actual target:

```text
a user-ready intelligent personal assistant
```
