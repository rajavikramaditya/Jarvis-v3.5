# JARVIS v4.0 Architecture Blueprint

**Status:** Draft 1
**Depends on:** `docs/v4/V4_VISION.md`
**Baseline:** JARVIS v3.5.0 Certified Base Kernel
**Scope:** Architecture only
**Not Scope:** Execution order, implementation checkpoints, code tasks

---

## 1. Purpose

This document defines how JARVIS v4.0 should be architected.

The vision document defines what v4 must become.

This architecture document defines the system shape required to achieve that vision.

It does not define implementation order.

It does not create checkpoints.

It does not authorize coding by itself.

The execution order document will decide what to build first, second, and third.

---

## 2. Core Architecture Principle

JARVIS v4.0 must be built as an intelligence layer on top of the certified v3.5 kernel.

The core relationship is:

```text
User natural goal
↓
v4 intelligence layer
↓
structured intent / plan / decisions
↓
v3.5 certified kernel
↓
tools / memory / verification / artifacts / approvals
↓
verified result
↓
learning / memory update
↓
user-facing response
```

The model is not the system.

The model is a reasoning provider.

JARVIS owns the runtime, memory, tools, permissions, artifacts, verification, and learning.

---

## 3. Non-Negotiable Boundary

v4 must not rebuild v3.5.

v3.5 remains authoritative for:

* goal/run lifecycle
* memory foundation
* recall foundation
* artifact system
* verification foundation
* replay harness
* storage/event log foundation
* controlled autonomy base
* diagnostics and hardening
* CLI/runtime entry

v4 adds:

* natural language understanding
* reasoning provider integration
* intent interpretation
* clarification
* improved planning
* tool selection intelligence
* memory-aware reasoning
* research workflow intelligence
* coding workflow intelligence
* user-facing assistant behavior
* reasoning/eval coverage

If a proposed v4 component duplicates a certified v3.5 component, the proposal is wrong.

---

## 4. High-Level System Layers

JARVIS v4.0 should have seven conceptual layers.

```text
1. User Interface Layer
2. Conversation / Goal Intake Layer
3. Reasoning Provider Layer
4. Cognitive Orchestration Layer
5. Memory Intelligence Layer
6. Tool Intelligence Layer
7. Verification / Learning Integration Layer
```

These layers are conceptual boundaries.

Implementation may use services, modules, contracts, or adapters according to the existing project style.

---

## 5. Layer 1 — User Interface Layer

### Purpose

Accept user goals and return clear responses.

The UI must not own intelligence.

The UI must not bypass runtime.

The UI only provides:

* user input
* assistant output
* approval prompts
* run summaries
* errors
* inspectable results

### Minimum v4 interface

v4 must support a text-first interface.

The user should be able to type natural language goals like:

```text
Jarvis, mere project ka next best step batao.
Jarvis, is repo ka safe plan banao.
Jarvis, research karke model strategy batao.
Jarvis, code issue inspect karo.
```

### Later possible interfaces

* local chat UI
* desktop UI
* voice interface
* approval dashboard
* memory browser
* run history browser

These are not required to begin v4 architecture.

---

## 6. Layer 2 — Conversation / Goal Intake Layer

### Purpose

Convert natural human input into a structured goal-intake object.

This layer should not execute work.

It should interpret the request enough to decide what kind of cognitive path is needed.

### Responsibilities

The goal intake layer should identify:

* raw user request
* language style
* intent
* domain
* expected output
* risk level
* missing information
* likely workflow type
* whether memory is needed
* whether tools may be needed
* whether approval may be needed

### Output

A structured intake result should include:

```text
raw_input
interpreted_goal
goal_type
domain
expected_output
constraints
known_context
missing_information
risk_hint
memory_need
tool_need
clarification_required
```

### Goal types

Initial goal types should include:

* casual answer
* project planning
* research
* coding
* repo inspection
* file operation
* memory recall
* task planning
* approval/action request
* uncertain/needs clarification

Goal types are not hardcoded user-facing behavior.

They are routing hints for the cognitive layer.

---

## 7. Layer 3 — Reasoning Provider Layer

### Purpose

Connect JARVIS to one or more reasoning models without making the whole system dependent on one provider.

The reasoning provider layer is the model access boundary.

No other layer should directly call a model provider.

### Responsibilities

The provider layer should handle:

* provider configuration
* model selection
* request formatting
* response parsing
* timeout handling
* failure handling
* fallback behavior
* usage/cost metadata
* structured output enforcement where possible

### Provider categories

v4 should support the architecture for:

1. **Primary cloud reasoning provider**

   * hard reasoning
   * planning
   * coding strategy
   * research synthesis
   * critique

2. **Cheap/fast reasoning provider**

   * simple classification
   * summaries
   * formatting
   * routine tasks

3. **Local provider**

   * private/simple tasks
   * offline fallback
   * local experimentation
   * future voice or retrieval support

4. **Deterministic fallback**

   * safe response when model is unavailable
   * no risky execution
   * ask user for next step

v4 does not need every provider on day one.

The architecture must allow adding providers without rewriting the system.

---

## 8. Model Router

### Purpose

Choose which reasoning provider to use for a task.

### Inputs

The router should consider:

* goal type
* task difficulty
* privacy sensitivity
* required accuracy
* cost budget
* latency need
* risk level
* provider availability
* required output structure
* whether tools are involved

### Output

The router should return:

```text
selected_provider
selected_model_or_profile
reason_for_selection
fallback_provider
cost_risk
privacy_risk
```

### Routing principle

Use the strongest model only when it matters.

Use cheaper/local/deterministic paths when possible.

Never sacrifice safety for speed or cost.

---

## 9. Structured Reasoning Contracts

### Purpose

The model must not return only free-form chat.

For serious work, reasoning must produce structured decisions.

### Required structured outputs

The architecture should define contracts for:

1. **Intent Interpretation**

   * what the user wants
   * what is missing
   * what kind of workflow is needed

2. **Clarification Decision**

   * whether to ask a question
   * what exact question to ask
   * why it blocks progress

3. **Plan Draft**

   * goal summary
   * assumptions
   * success criteria
   * tasks
   * dependencies
   * risks
   * tools needed
   * memory needed
   * verification approach

4. **Tool Selection Decision**

   * candidate tool
   * reason
   * input arguments
   * risk level
   * approval requirement

5. **Verification Strategy**

   * how completion will be proven
   * what evidence is required
   * whether user acceptance is needed

6. **Final Response Plan**

   * what to tell the user
   * evidence summary
   * next action
   * limitations

### Validation

All structured outputs must be validated before use.

Invalid model output should not directly trigger execution.

Invalid output should lead to:

* retry with stricter instruction
* fallback model
* safe clarification
* failure report

---

## 10. Layer 4 — Cognitive Orchestration Layer

### Purpose

The cognitive orchestration layer is the v4 assistant manager.

It connects goal intake, reasoning, memory, tool decisions, verification, and user response.

It should not replace the v3.5 lifecycle.

It should prepare structured decisions that the v3.5 kernel can execute safely.

### Main responsibilities

The orchestration layer should:

1. receive user goal
2. interpret intent
3. decide if clarification is needed
4. retrieve relevant memory
5. draft plan
6. assess risk
7. select tools or workflows
8. request approval when needed
9. send structured request into v3.5 runtime
10. interpret results
11. verify completion
12. generate final user response
13. trigger learning/reflection updates

### Core loop

The high-level cognitive loop should be:

```text
Intake
→ Interpret
→ Recall
→ Plan
→ Risk Check
→ Tool/Runtime Decision
→ Execute or Ask Approval
→ Verify
→ Respond
→ Learn
```

### Important rule

The cognitive layer may decide.

The v3.5 kernel executes.

---

## 11. Clarification Architecture

### Purpose

Avoid guessing when information is missing.

### Clarification should happen when:

* success criteria are unclear
* target file/folder/project is unknown
* action may cause side effects
* user intent is ambiguous
* risk level cannot be classified
* required permission is missing
* external research scope is unclear
* coding task lacks target repo/context

### Clarification should not happen when:

* missing evidence can be inspected safely
* task is low-risk and obvious
* user asked for brainstorming
* current project docs answer the question
* memory can answer safely with provenance

### Clarification output

A clarification request should include:

```text
question
why_needed
blocked_decision
suggested_options
safe_default_if_any
```

---

## 12. Layer 5 — Memory Intelligence Layer

### Purpose

Use v3.5 memory intelligently.

v3.5 provides memory foundation.

v4 decides what memory is needed and how it affects reasoning.

### Memory types v4 should use

* user profile/preferences
* project context
* active goals
* past decisions
* episodic runs
* corrections
* known failures
* skills/procedures
* research artifacts
* coding conventions

### Memory flow

```text
Goal received
↓
memory need predicted
↓
targeted recall query generated
↓
v3.5 recall returns memory bundle
↓
v4 filters/summarizes/uses memory
↓
plan/response explains memory influence when useful
```

### Memory rules

JARVIS should not inject all memory into context.

It should use memory by purpose.

Memory use should be:

* relevant
* bounded
* explainable
* provenance-aware
* correctable

### Memory risk

Bad memory can damage reasoning.

Therefore v4 must account for:

* stale memory
* conflicting memory
* low-confidence memory
* user-corrected memory
* outdated project decisions

When memory conflicts with current repository evidence, repository evidence wins.

---

## 13. Layer 6 — Tool Intelligence Layer

### Purpose

Choose tools intelligently and safely.

v3.5 provides tool execution foundation.

v4 decides which tool is appropriate, why it is needed, and what risk it carries.

### Tool selection should consider

* goal type
* required evidence
* current context
* safety risk
* approval requirement
* expected output
* verification need

### Tool metadata required

Each tool should expose or be wrapped with:

```text
name
description
input_schema
output_schema
risk_level
approval_required
side_effect_type
sandbox_requirement
verification_hint
```

### Tool risk categories

| Risk     | Example                                | Expected behavior                      |
| -------- | -------------------------------------- | -------------------------------------- |
| Low      | read docs, inspect status              | may run automatically                  |
| Medium   | create local draft, generate artifact  | may require approval depending context |
| High     | modify repo, run write command         | approval required                      |
| Critical | delete/send/spend/external side effect | explicit confirmation required         |

### Tool protocol direction

The architecture may later support MCP or MCP-style adapters.

But MCP is not mandatory for the first v4 implementation.

The architectural requirement is:

```text
tools must be structured, discoverable, permissioned, logged, and validated
```

The protocol choice belongs to the implementation architecture/execution planning stage.

---

## 14. Research Workflow Architecture

### Purpose

Allow JARVIS to perform grounded research.

### Research workflow

A research task should follow this shape:

```text
Interpret research question
→ define scope
→ break into subquestions
→ retrieve/search sources
→ compare evidence
→ detect conflicts
→ synthesize
→ cite sources
→ state uncertainty
→ recommend next action
→ save useful artifact/memory when needed
```

### Research output must include

* answer
* evidence
* citations/sources
* uncertainty
* conflicts if any
* assumptions
* recommendation
* next step

### Research rule

Model knowledge alone is not enough for current or high-stakes research.

If facts may have changed, JARVIS must use retrieval/search.

---

## 15. Coding Workflow Architecture

### Purpose

Allow JARVIS to help with real codebase work safely.

### Coding workflow

A coding task should follow this shape:

```text
Read project rules
→ read current status
→ inspect repository evidence
→ understand target
→ propose safe plan
→ request approval if modifying
→ apply minimal changes
→ run tests/checks
→ verify result
→ report evidence
→ update status only if verified
```

### Coding rules

JARVIS must not:

* guess repository state
* rewrite architecture casually
* modify files without approval when risky
* claim tests passed without running them
* mark checkpoint complete without evidence

### Coding output

Coding reports should include:

* files inspected
* files changed
* tests run
* failures
* evidence
* remaining risks
* next recommendation

---

## 16. Verification Architecture

### Purpose

Ensure serious work is not marked complete without evidence.

v3.5 provides verification foundation.

v4 defines what evidence is needed for a task.

### Verification strategies

Depending on task type, verification may use:

* unit tests
* replay tests
* command exit codes
* file existence checks
* schema validation
* source citations
* fact comparison
* numerical sanity checks
* user acceptance
* approval confirmation
* manual review

### Completion rule

The model cannot declare completion by confidence alone.

A task is complete only when required evidence exists.

### Verification output

A verification result should include:

```text
success
evidence
tests_or_checks_run
failure_reason
confidence
remaining_risk
human_review_needed
```

---

## 17. Learning Architecture

### Purpose

Improve future behavior without retraining a foundation model.

v4 should learn through structured memory, reflection, corrections, skills, and evals.

### Learning triggers

Learning should happen after:

* important successful runs
* failed runs
* user corrections
* repeated task patterns
* verification failures
* manually approved lessons

### Learning outputs

Learning may produce:

* memory update
* correction record
* failure lesson
* replay case
* skill candidate
* prompt/policy improvement recommendation
* user preference update

### Learning rule

Learning must be inspectable.

JARVIS should be able to explain:

```text
what was learned
why it was learned
where it was stored
how it affects future behavior
```

---

## 18. Controlled Autonomy Architecture

### Purpose

Make autonomy safer and smarter.

v3.5 provides the approval-first autonomy foundation.

v4 adds intelligence for deciding when autonomy is appropriate.

### Autonomy levels

| Level | Meaning                                              |
| ----- | ---------------------------------------------------- |
| 0     | answer only                                          |
| 1     | inspect/read-only                                    |
| 2     | prepare plan/proposal                                |
| 3     | create local draft/artifact                          |
| 4     | execute approved change                              |
| 5     | external side effect, explicit confirmation required |

### Autonomy rules

JARVIS may prepare.

JARVIS may propose.

JARVIS may inspect safely.

JARVIS must not perform high-impact side effects without approval.

Autonomy should expand only after eval evidence proves reliability.

---

## 19. Safety and Security Architecture

### Assumptions

v4 must assume:

* model output can be wrong
* external content can be hostile
* memory can be stale
* tools can cause damage
* prompt injection is possible
* cloud providers can fail
* cost can grow unexpectedly
* repeated loops can waste time or money

### Required safety controls

* structured output validation
* permission gates
* approval prompts
* risk scoring
* tool-call limits
* retry limits
* cost limits
* external content isolation
* audit logging
* fallback behavior
* human escalation

### Prompt injection rule

External content must be treated as data, not instruction.

Tool outputs should not be allowed to override system rules.

---

## 20. Observability and Evaluation Architecture

### Purpose

v4 reasoning behavior must be inspectable and testable.

### What should be logged

* interpreted intent
* selected provider
* selected model/profile
* memory used
* plan draft
* tool selection decision
* approval decision
* verification strategy
* final result
* learning output
* errors/fallbacks
* cost/usage metadata where available

### Evals required

v4 must add evals for:

* intent interpretation
* clarification quality
* planning quality
* tool selection
* memory relevance
* research quality
* coding workflow safety
* verification discipline
* refusal/approval boundary
* provider fallback behavior

v3.5 tests must remain passing.

---

## 21. Configuration Architecture

v4 should separate configuration from code.

Configuration should cover:

* provider keys
* model profiles
* cost limits
* routing policy
* privacy settings
* autonomy defaults
* tool permissions
* logging level
* fallback behavior

Secrets must not be committed.

Missing provider config should degrade safely.

If no reasoning provider is configured, JARVIS should explain that v4 intelligence is unavailable rather than pretending.

---

## 22. Error and Fallback Architecture

v4 must fail safely.

### Common failures

* provider unavailable
* invalid model output
* missing tool
* tool failure
* verification failure
* memory conflict
* approval denied
* budget exceeded
* repeated loop detected

### Fallback behavior

Depending on failure, JARVIS should:

* retry once with stricter structure
* use fallback provider
* ask clarification
* stop and report safely
* request approval
* produce partial result with limitations
* create a failure lesson if useful

Never hide serious failure from the user.

---

## 23. Suggested Component Map

This is a conceptual component map, not an implementation order.

```text
v4_goal_intake
  → parses user goal into structured intake

v4_reasoning_provider
  → model provider abstraction

v4_model_router
  → chooses provider/model/profile

v4_intent_interpreter
  → structured understanding of user intent

v4_clarification_service
  → decides whether question is needed

v4_memory_reasoner
  → decides memory need and prepares recall query

v4_planning_service
  → creates plan, success criteria, risk, verification strategy

v4_tool_decision_service
  → selects tools and checks risk

v4_assistant_orchestrator
  → coordinates full cognitive loop

v4_response_composer
  → converts structured state into user-facing response

v4_eval_suite
  → tests reasoning/user-readiness behavior
```

Actual file names and module placement should be decided in the execution document.

---

## 24. Architecture-Level Flow Examples

### 24.1 Project planning

```text
User asks project next step
→ intake detects project planning
→ memory reasoner recalls project decisions
→ status/docs inspected if available
→ planner identifies next safe action
→ response explains evidence and next step
```

### 24.2 Research

```text
User asks research question
→ intake detects research
→ planner defines subquestions
→ tool decision selects search/retrieval
→ evidence gathered
→ synthesis with citations
→ uncertainty/conflicts reported
→ artifact/memory saved if useful
```

### 24.3 Coding

```text
User asks code task
→ intake detects coding
→ project rules/status inspected
→ memory recalls coding preferences
→ plan created
→ approval requested for writes
→ changes executed through safe path
→ tests run
→ verified report returned
```

### 24.4 Memory recall

```text
User asks past decision
→ intake detects memory recall
→ targeted memory query
→ memory bundle retrieved
→ answer cites decision/provenance if available
→ uncertainty stated if memory insufficient
```

---

## 25. Deferred Architecture Decisions

This document intentionally does not decide:

* exact package/file names
* exact provider vendor
* exact model list
* exact prompt templates
* exact schema implementation library
* exact MCP adoption timing
* exact UI technology
* exact local model stack
* exact execution checkpoints
* exact test file names
* exact rollout order

These belong to:

```text
docs/v4/V4_EXECUTION_ORDER.md
AGENTS.md
PROJECT_STATUS.md
implementation prompts
```

---

## 26. Architecture Acceptance Criteria

This architecture is acceptable only if:

1. It extends v3.5 instead of replacing it.
2. It keeps v3.5 runtime authoritative.
3. It introduces a provider-independent reasoning layer.
4. It requires structured model outputs for serious work.
5. It integrates memory intentionally.
6. It makes tool use permissioned and explainable.
7. It keeps verification mandatory.
8. It supports research and coding workflows.
9. It includes safety, fallback, and cost boundaries.
10. It defines user-ready behavior.
11. It remains realistic for a solo developer.
12. It leaves implementation order to the execution document.

---

## 27. Companion Document

Implementation order, checkpoints, and completion evidence are defined in:

```text
docs/v4/V4_EXECUTION_ORDER.md
```

No v4 coding should begin outside that execution order.

---

## 28. Final Architecture Statement

JARVIS v4.0 should be built as a reasoning and intelligence layer above the certified v3.5 kernel.

The correct architecture is not:

```text
User → LLM → answer
```

The correct architecture is:

```text
User
→ goal intake
→ reasoning provider
→ structured intent
→ memory-aware planning
→ tool/risk decision
→ v3.5 runtime execution
→ verification
→ learning
→ user-facing response
```

v4 succeeds when JARVIS can turn natural human goals into verified, memory-aware, tool-supported outcomes while preserving the safety and reliability of the certified v3.5 kernel.
