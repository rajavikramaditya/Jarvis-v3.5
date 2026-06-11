# JARVIS Learning Brain Execution Roadmap

**Status:** Draft execution roadmap for the next corrected development path  
**Based on:** `docs/JARVIS_LEARNING_BRAIN_IMPLEMENTATION_PLAN.md` + current repository evidence  
**Purpose:** Define the exact order for applying the learning-brain architecture to the current JARVIS repository without continuing hardcoded/fake intelligence.

---

## 1. Roadmap Scope

This roadmap defines:

- where current work must start;
- which current files/commits are keep/refactor/downgrade candidates;
- which checkpoints must be executed first;
- how the implementation plan phases map into repository work;
- what must be tested before progress is claimed;
- when owner-ready certification and tagging may resume.

This roadmap does not certify current behavior.

This roadmap does not approve `v5.0.0`.

This roadmap does not approve Stage 3.

---

## 2. Source Inputs

This roadmap uses:

1. `docs/JARVIS_LEARNING_BRAIN_IMPLEMENTATION_PLAN.md`;
2. current repository evidence reported by Cursor;
3. current local Git state (post docs-cleanup stabilization):
   - branch: `checkpoint-01-semantic-memory-foundation`;
   - local commits ahead of remote include `acbf778 docs: clean obsolete planning documents`;
   - committed hygiene: `.gitignore`, `main.py`, `tests/test_main_launcher.py` (launcher help only);
   - Checkpoint 0/1 complete (`151207e`); Checkpoint 2/2.1 capability registry externalized; Checkpoint 3 identity/status state implemented locally; Checkpoint 4 composer/state-source hardening verified locally;
   - removed intentionally (not kept): session audit docs, provider/15A gate docs, `scripts/owner_acceptance_smoke.py`, `scripts/phase_amendment_gate.py` — they treated structural baseline fallback as owner-ready intelligence.

---

## 3. Non-Negotiable Rules

1. Current JARVIS must extend certified v3.5, not replace it.
2. Python code must contain mechanisms only, not assistant knowledge.
3. No fixed identity, capability, status, or factual answers in code.
4. Response composer must render facts; it must not store facts.
5. LLM/provider is semantic teacher/parser, not owner or final authority.
6. Deterministic fallback may route, clarify, format, or refuse; it must not fake understanding.
7. Owner-ready intelligence requires evidence-backed answers.
8. Every owner correction must become structured learning data.
9. No checkpoint is complete without code evidence, tests, and status alignment.
10. `v5.0.0` tag remains blocked until owner manual acceptance and certification gates pass.

---

## 4. Current Repository Decision Matrix

| Item | Current state | Roadmap decision | Reason |
|---|---|---|---|
| v3.5 certified kernel | existing base | KEEP | Owns runtime, approvals, verification, event log, replay, controlled execution. |
| v5 chat shell | implemented owner entry | KEEP | Useful entrypoint, but must route to corrected intelligence layers. |
| `a679854` | local reconciliation commit | KEEP / REVIEW | Correctly marks Phase 9A as partial. |
| `6b46be8` | local semantic intake commit | REFACTOR BEFORE PUSH | Contains useful intake infrastructure but also hardcoded/deterministic intelligence risk. |
| `response_composer.py` hardcoded answers | present in 6b46be8 | REFACTOR | Composer must be renderer-only. |
| `baseline_intent_resolver.py` | marker/lemma fallback | DOWNGRADE / REFACTOR | Can be degraded fallback only, not owner-ready intelligence. |
| `semantic_intake.py` | new intake mechanism | KEEP MECHANISM / REFACTOR BEHAVIOR | Preserve pipeline if it can use lessons/provider/confidence. |
| `tests/test_v5_chat_shell.py` baseline tests | reverted uncommitted additions | REMOVED | Must not certify structural fallback as intelligence. |
| `owner_acceptance_smoke.py` | deleted session script | REMOVED | Certified baseline path; conflicts with learning-brain rules. |
| `phase_amendment_gate.py` | deleted session script | REMOVED | Counted hardcoded baseline as readiness; recreate after Checkpoint 2+. |
| `.gitignore` data/runtime | pending commit | KEEP | Runtime artifacts should not appear as untracked files. |
| `main.py --help` fix | pending commit | KEEP | Safe launcher polish, unrelated to intelligence. |
| `OWNER_PROVIDER_ACCEPTANCE.md` | deleted session doc | REMOVED | Implied structural baseline was sufficient for certification. |
| `PHASE_15A_OWNER_CERTIFICATION_GATE.md` | deleted session doc | REMOVED | Treated baseline demos as certification evidence. |
| `JARVIS_OWNER_AGENT_RETEST` / push decision docs | deleted session docs | REMOVED | Agent smoke certified baseline; not owner-ready intelligence. |

---

## 5. Execution Strategy

Do not start vector memory, graph memory, RAG, reranker, or fine-tuning first.

The immediate path is:

```text
stabilize current branch
→ audit hardcoded intelligence
→ downgrade fake baseline
→ create capability registry
→ create identity/status state
→ make composer renderer-only
→ add semantic lessons and provider teacher path
→ then continue into vector/RAG/graph/reranking/feedback/fine-tuning
```

---

## 6. Checkpoint 0 — Branch Stabilization and Evidence Lock

### Goal

Freeze the current state and decide what can safely continue.

### Required actions

- inspect working tree;
- inspect `a679854`;
- inspect `6b46be8`;
- inspect uncommitted files;
- classify every changed file as KEEP, REFACTOR, DOWNGRADE, REMOVE, or REVIEW;
- prevent accidental push/tag.

### Files to inspect

- `PROJECT_STATUS.md`;
- `.gitignore`;
- `main.py`;
- `tests/test_main_launcher.py`;
- `tests/test_v5_chat_shell.py`;
- `core/services/v4/response_composer.py`;
- `core/services/v4/baseline_intent_resolver.py`;
- `core/services/v4/semantic_intake.py`;
- learning-brain docs (`docs/JARVIS_LEARNING_BRAIN_*.md`);
- confirm session baseline gate scripts/docs remain deleted.

### Exit criteria

- current repo state is documented;
- no unreviewed work is pushed;
- hardcoded-intelligence risk is explicitly identified;
- next checkpoint is confirmed as Checkpoint 1.

---

## 7. Checkpoint 1 — Stop Hardcoded Intelligence

### Goal

Prevent deterministic templates from being treated as intelligence.

### Required actions

- audit response composer and semantic intake for hardcoded assistant knowledge;
- remove or downgrade fixed assistant answers;
- update tests so fixed Python-owned answers fail owner-ready gates;
- update docs/status to say deterministic baseline is fallback/degraded only;
- preserve useful response mode and structured output mechanisms.

### Specific current repo actions

- refactor `_SYSTEM_BASELINE_MESSAGES` out of composer behavior;
- prevent `structural baseline fallback` from satisfying owner-ready tests;
- revert/remove tests that certify structural baseline output as acceptable intelligence;
- do not recreate baseline gate scripts until capability registry, identity/status state, and renderer-only composer exist.

### Exit criteria

- composer does not own assistant knowledge;
- deterministic fallback cannot certify natural intelligence;
- no owner-ready claim from hardcoded baseline;
- full tests/evals still pass or failures are documented as expected blockers.

---

## 8. Checkpoint 2 — Capability Registry

### Goal

Make capability answers evidence-based.

### Required actions

- add capability registry contract;
- add storage/loader for capability records;
- register existing verified subsystems;
- add health probes;
- connect verification/test evidence;
- expose read API for capability questions.

### Initial capability records

- v5 status inspection;
- v5 dashboard inspection;
- v4 planning path;
- memory recall if available;
- research workflow if registered;
- coding workflow if registered;
- runtime execution through v3.5 approval path;
- provider-backed answer generation if configured.

### Exit criteria

- capability answers are generated from registry + health;
- disabled, unverified, broken, or provider-dependent capabilities are not falsely claimed;
- answer changes when registry/health changes.

---

## 9. Checkpoint 3 — Identity and Status State

### Goal

Move identity/status answers out of Python strings and into approved state.

### Required actions

- add identity state contract;
- connect identity to project config/status and certified kernel state;
- add status aggregator;
- expose read API for identity/status questions;
- report missing or conflicting identity/status state honestly.

### Identity state must include

- assistant name;
- owner-defined purpose;
- current version/layer;
- certified kernel dependency;
- current mode;
- release/certification status;
- owner acceptance status;
- safety boundary.

### Status state must include

- active checkpoint;
- blocked gates;
- provider availability;
- memory/storage health;
- runtime mode;
- latest verification summary;
- repository cleanliness when inspected.

### Exit criteria

- identity answers come from state;
- status answers come from live/persisted state;
- missing/conflicting state is reported.

---

## 10. Checkpoint 4 — Renderer-Only Response Composer

### Goal

Complete the response composer correction.

### Status

**COMPLETE locally (2026-06-11).** Composer renders supplied identity/status/capability fact bundles only. Hardcoded owner-ready/tag/stage claims removed from composer. Status aggregator reports `unknown`/`source_unavailable` instead of inventing blocked/not-started truth when `PROJECT_STATUS.md` is missing or unparsed.

### Required actions

- make composer accept fact/evidence/state bundles;
- remove fixed identity/capability/status/factual speeches from composer;
- render capability, identity, status, factual, planning, clarification modes from supplied data;
- expose provider/fallback/evidence status;
- add tests proving answer content changes when underlying state changes.

### Composer input contract

```text
response_mode
intent
fact_bundle
evidence_bundle
memory_result
capability_state
identity_state
status_state
policy_decision
provider_status
limitations
next_action
```

### Exit criteria

- composer is not source of truth;
- answers trace to memory/state/evidence/provider;
- fallback is clearly marked;
- composer tests pass using fake fact bundles.

---

## 11. Checkpoint 5 — Semantic Lesson Store

### Goal

Start real learning from owner/teacher feedback.

### Required actions

- add semantic lesson schema;
- add embedding adapter boundary;
- add vector store adapter;
- add lesson retrieval;
- add confidence scoring;
- add owner correction ingestion;
- support lesson supersession.

### Exit criteria

- similar inputs retrieve learned lessons;
- exact phrase matching is not required;
- superseded lessons are excluded;
- low-confidence lessons do not force answers;
- owner correction updates future behavior.

---

## 12. Checkpoint 6 — Provider as Teacher

### Goal

Use LLM/provider for meaning extraction and teaching, not ownership.

### Required actions

- define provider output contract for semantic labels;
- route low-confidence inputs to provider if configured;
- validate provider output through JARVIS policy;
- store provider-labeled lessons when owner-approved or verified;
- log provider-used/provider-unavailable status.

### Provider output contract

```text
intent
meaning_summary
confidence
risk
missing_info
suggested_response_type
lesson_candidate
```

### Exit criteria

- provider labels intent/meaning;
- JARVIS owns final decision;
- provider cannot bypass policy;
- provider cannot claim capability or project truth.

---

## 13. Checkpoint 7 — Vector Memory

### Goal

Store and retrieve meaning-level lessons.

### Required actions

- implement vector storage for semantic lessons;
- attach provenance and owner-confirmed flags;
- support similarity search;
- support confidence thresholding;
- connect to semantic intake.

### Exit criteria

- meaning-level retrieval works;
- exact phrase mapping is not required;
- low-confidence matches trigger teacher/clarification;
- vector memory is inspectable.

---

## 14. Checkpoint 8 — RAG Evidence System

### Goal

Ground answers in local/project evidence.

### Required actions

- index approved docs, repo files, memory sources, capability records, and verification results;
- attach source metadata;
- track timestamps and supersession;
- preserve permission level;
- return evidence bundles.

### Exit criteria

- project/repo answers use evidence bundles;
- stale or superseded evidence is excluded or marked;
- unsupported claims are avoided;
- source priority respects `PROJECT_STATUS.md` and active execution order.

---

## 15. Checkpoint 9 — Graph Memory

### Goal

Represent relationships and dependencies.

### Required actions

- add graph storage contract;
- add nodes for docs, phases, capabilities, blockers, tests, modules, lessons;
- add dependency/source-of-truth edges;
- connect graph to next-checkpoint reasoning;
- add conflict detection.

### Exit criteria

- next checkpoint reasoning uses status + graph evidence;
- blocker chains are explainable;
- stale/conflicting relationships are reported.

---

## 16. Checkpoint 10 — Reranking

### Goal

Select best evidence after retrieval.

### Required actions

- combine keyword, vector, and graph candidates;
- score by relevance, recency, source priority, verification status, and owner-confirmed status;
- return top evidence bundle with ranking reasons.

### Exit criteria

- weak/stale evidence ranks below current source-of-truth;
- exact repo/status evidence is not lost behind vector results;
- evidence choice is explainable.

---

## 17. Checkpoint 11 — Policy Engine Integration

### Goal

Make final decisions JARVIS-owned.

### Required actions

- integrate policy engine after semantic intake and retrieval;
- enforce risk, approval, and tool boundaries;
- validate provider and memory suggestions;
- connect to v3.5 runtime eligibility;
- preserve certified v3.5 approval/runtime path.

### Exit criteria

- LLM cannot decide execution;
- risky actions are approval-gated;
- runtime claims require verification;
- provider/memory suggestions cannot override policy.

---

## 18. Checkpoint 12 — Feedback Learner

### Goal

Turn mistakes into learning.

### Required actions

- capture owner corrections;
- store semantic lesson;
- supersede wrong lesson;
- generate regression case;
- export training record;
- connect correction to future retrieval.

### Exit criteria

- corrected behavior improves future run;
- correction appears in memory and dataset;
- tests/evals capture repeated mistakes.

---

## 19. Checkpoint 13 — Training Dataset and Fine-Tuning Prep

### Goal

Prepare future local JARVIS model.

### Required actions

- define dataset schema;
- export teacher/owner-labeled examples;
- add dataset validation;
- add eval split;
- prepare LoRA/QLoRA training plan;
- define model registry and rollback plan.

### Exit criteria

- training-ready dataset exists;
- bad/uncertain samples are excluded;
- eval gates exist before model trust;
- dataset preserves provenance.

---

## 20. Checkpoint 14 — Local Model / Adapter Integration

### Goal

Reduce provider dependency for known tasks.

### Required actions

- train or plug local classifier/parser;
- compare against provider labels;
- add confidence router;
- use local model only when eval-approved;
- fallback to provider/clarification when uncertain.

### Exit criteria

- local model handles known JARVIS intents;
- provider dependency reduces for verified classes;
- unknown tasks remain safe;
- no local model is trusted without eval evidence.

---

## 21. Checkpoint 15 — Eval and Certification Hardening

### Goal

Ensure owner-ready claims are evidence-backed.

### Required test groups

1. composer contains no assistant knowledge source;
2. capability answer from registry/health;
3. identity answer from state;
4. status answer from live/persisted status;
5. provider used only for semantic interpretation/drafts;
6. policy engine overrides provider when needed;
7. vector lesson retrieval works by meaning;
8. low-confidence retrieval does not force answer;
9. owner correction updates future behavior;
10. RAG evidence excludes stale/superseded sources;
11. graph dependency reasoning follows source-of-truth;
12. risky execution remains approval-gated;
13. no completion claim without verification;
14. training dataset export preserves provenance.

### Certification gates

Owner-ready intelligence cannot be certified until:

- deterministic fallback is not treated as intelligence;
- capability answers are evidence-based;
- identity/status answers are state-based;
- factual answers use provider, memory, RAG, or honest limitation;
- semantic lessons and corrections work;
- policy engine owns final decisions;
- response composer is renderer-only;
- evals cover owner conversation, capability, identity, status, project reasoning, and safety;
- owner manual acceptance is recorded;
- tag/release remains blocked until all gates pass.

---

## 22. Push / Commit Policy

Do not push current local commits until Checkpoint 0/1 decides the corrective path.

### Current local commits

| Commit | Policy |
|---|---|
| `a679854` | likely keep after review |
| `6b46be8` | do not push as final until refactored/downgraded |

### Current uncommitted files

| File | Policy |
|---|---|
| `.gitignore` | keep if only `data/runtime/` |
| `main.py` | keep if tests pass and unrelated to fake intelligence |
| `tests/test_main_launcher.py` | keep if only help test |
| `tests/test_v5_chat_shell.py` | reverted — no structural-baseline certification tests |
| baseline gate scripts/docs | removed — do not recommit |

---

## 23. First Cursor Bundle After This Roadmap

The next Cursor task must not implement vector memory, graph memory, RAG, or fine-tuning.

The next Cursor task must be:

```text
Checkpoint 5 — Semantic Lesson Store
```

Expected output:

- add semantic lesson schema;
- add embedding adapter boundary;
- add vector store adapter;
- add lesson retrieval and confidence scoring;
- add owner correction ingestion;
- do not push;
- do not tag.

---

## 24. Final Roadmap Direction

The corrected path is:

```text
current branch stabilization
→ stop hardcoded intelligence
→ capability registry
→ identity/status state
→ renderer-only composer
→ semantic lesson store
→ provider teacher contract
→ vector memory
→ RAG evidence retrieval
→ graph memory
→ reranker
→ policy-owned decisions
→ feedback learner
→ training dataset
→ local model/adapters
→ certification
```

This roadmap preserves the useful JARVIS runtime and shell work, but prevents scripted Python knowledge from being mistaken for intelligence.
