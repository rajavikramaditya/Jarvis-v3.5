# JARVIS Learning Brain Implementation Plan

**Status:** Corrected implementation plan  
**Purpose:** Define how to implement the final JARVIS growth architecture in the current repository without hardcoded intelligence.

---

## 1. Implementation Objective

Implement JARVIS as a learning, memory-grounded, provider-assisted assistant system.

The system must ensure:

- LLM/provider is used for semantic interpretation and teaching, not ownership;
- JARVIS owns memory, policy, identity, capability records, approval, verification, and final action decisions;
- Python code contains mechanisms only, not assistant knowledge;
- answers are generated from memory, state, evidence, capability records, RAG, provider reasoning, or honest limitation;
- deterministic fallback is not certified as intelligence;
- future independence is supported through vector memory, graph memory, feedback datasets, and fine-tuning/adapters.

---

## 2. Non-Negotiable Rules

1. No hardcoded owner-facing knowledge in Python files.
2. No fixed identity, capability, status, or factual answers in code.
3. Response composer must render facts; it must not store facts.
4. LLM must not decide final action, approval, project truth, or execution.
5. Deterministic fallback may route, clarify, format, or refuse; it must not fake understanding.
6. Owner-ready intelligence requires evidence-backed answers.
7. Every owner correction must become structured learning data.
8. Current JARVIS must extend v3.5; do not replace certified v3.5 systems.

---

## 3. Target Runtime Flow

```text
user input
→ semantic intake
→ confidence decision
→ memory / lesson retrieval
→ RAG / graph / state retrieval
→ capability and health verification
→ policy decision
→ response rendering
→ owner feedback capture
→ lesson / dataset update
```

---

## 4. System Components To Implement

### 4.1 Semantic Intake Layer

**Responsibility:** Convert natural language into structured meaning.

**Inputs:**

- raw user input;
- conversation context;
- memory hints;
- provider availability;
- retrieved semantic lessons.

**Outputs:**

- intent label;
- confidence;
- goal type;
- requested output type;
- risk level;
- missing information;
- provider-used flag;
- fallback-used flag.

**Implementation requirements:**

- use provider-backed interpretation when configured;
- use semantic lesson retrieval before fallback;
- use confidence thresholds;
- return honest uncertainty when confidence is low;
- do not implement broad keyword/regex intent engine.

**Acceptance:**

- common learned intents classify through semantic lessons/provider;
- low confidence triggers teacher/clarification;
- no fake provider-backed claim.

---

### 4.2 Vector Memory

**Responsibility:** Store and retrieve meaning-level lessons.

**Stores:**

- semantic lessons;
- owner corrections;
- input examples;
- intent labels;
- meaning summaries;
- response policy hints;
- owner preferences.

**Implementation requirements:**

- add embedding adapter boundary;
- store embeddings with provenance;
- support similarity search;
- support supersession;
- support confidence scoring;
- preserve owner-confirmed flag.

**Acceptance:**

- similar inputs retrieve prior lessons;
- exact phrase match is not required;
- superseded lessons are excluded;
- low-confidence matches do not force answers.

---

### 4.3 Graph Memory

**Responsibility:** Store relationships and dependencies.

**Stores relationships between:**

- project phases;
- source-of-truth documents;
- modules;
- capabilities;
- blockers;
- tests;
- verification evidence;
- memory lessons.

**Implementation requirements:**

- add graph storage contract;
- support nodes and edges;
- support queries for dependency and source-of-truth reasoning;
- connect graph to project-status decisions.

**Acceptance:**

- next checkpoint reasoning uses status + execution order + graph;
- blocker chains are explainable;
- stale or conflicting relationships are reported.

---

### 4.4 RAG / Evidence Retrieval

**Responsibility:** Retrieve grounded evidence from repository, docs, memory, and status files.

**Sources:**

- `PROJECT_STATUS.md`;
- execution-order documents;
- architecture documents;
- audit reports;
- repository code;
- memory lessons;
- capability records;
- verification results.

**Implementation requirements:**

- chunk and index approved sources;
- attach source metadata;
- track timestamps;
- track supersession;
- preserve permission level;
- return evidence bundles, not raw untrusted text only.

**Acceptance:**

- project answers use evidence bundles;
- current state prefers `PROJECT_STATUS.md` and active execution order;
- stale evidence is excluded or marked;
- repository claims include repository evidence.

---

### 4.5 Reranker

**Responsibility:** Select best evidence from retrieval results.

**Implementation requirements:**

- combine keyword, vector, and graph candidates;
- score by relevance, recency, source priority, verification status, and owner-confirmed status;
- return top evidence bundle with reasons.

**Acceptance:**

- weak/stale evidence ranks below current source-of-truth;
- relevant exact repository evidence is not lost behind vector-only results;
- final decision can explain evidence choice.

---

### 4.6 Capability Registry

**Responsibility:** Store current JARVIS capabilities and limitations.

**Capability records must include:**

- capability id;
- display label;
- source subsystem;
- enabled/disabled state;
- required provider/tool;
- approval requirement;
- health status;
- last verification result;
- last verified commit;
- limitations;
- owner-visible flag.

**Implementation requirements:**

- create registry storage;
- add capability loader;
- add health probes;
- connect tests/verification results;
- expose read API for capability questions.

**Acceptance:**

- capability answers are generated from registry + health;
- disabled/unverified/broken features are not claimed as available;
- provider-dependent capabilities report provider status.

---

### 4.7 Identity and Status State

**Responsibility:** Store and retrieve JARVIS identity and current status facts.

**Identity state must include:**

- assistant name;
- owner-defined purpose;
- current version/layer;
- certified kernel dependency;
- current mode;
- release/certification status;
- owner acceptance status;
- safety boundary.

**Status state must include:**

- active checkpoint;
- blocked gates;
- provider availability;
- memory/storage health;
- runtime mode;
- latest verification summary;
- repository cleanliness when inspected.

**Implementation requirements:**

- move identity/status facts out of response code;
- load identity/status from approved state sources;
- report missing/conflicting state honestly.

**Acceptance:**

- identity answers come from state, not Python strings;
- status answers come from live/persisted state;
- conflicts are reported.

---

### 4.8 Policy Engine

**Responsibility:** Decide what JARVIS is allowed to do.

**Inputs:**

- semantic intent;
- risk;
- capability state;
- approval state;
- tool permissions;
- project status;
- memory/evidence;
- owner rules.

**Outputs:**

- allowed/blocked;
- approval required;
- safe default;
- tool decision;
- runtime eligibility;
- verification requirement.

**Implementation requirements:**

- keep final authority outside LLM;
- enforce approval gates;
- block risky actions without approval;
- preserve v3.5 certified runtime boundaries.

**Acceptance:**

- provider cannot bypass approval;
- unsafe requests are blocked or clarified;
- execution is never claimed without runtime and verification evidence.

---

### 4.9 Response Composer

**Responsibility:** Render facts and decisions into owner-facing output.

**Inputs:**

- intent;
- facts;
- evidence bundle;
- memory result;
- capability state;
- health result;
- policy decision;
- provider draft if used;
- limitations.

**Implementation requirements:**

- remove assistant knowledge from composer code;
- no fixed identity/capability/factual speeches;
- render only provided facts;
- include evidence/source status when relevant;
- clearly mark fallback/provider usage.

**Acceptance:**

- composer has rendering logic only;
- answer content changes when capability/state changes;
- no owner-ready intelligence claim from fallback-only output.

---

### 4.10 Feedback Learner

**Responsibility:** Convert owner feedback into lessons and training data.

**Inputs:**

- owner correction;
- original input;
- previous interpretation;
- previous output;
- corrected intent;
- corrected policy;
- corrected response expectation.

**Outputs:**

- semantic lesson;
- memory update;
- regression test candidate;
- training dataset record;
- supersession if prior lesson was wrong.

**Implementation requirements:**

- add feedback capture API;
- add lesson creation;
- add owner-confirmed flag;
- add export to training dataset;
- generate eval/regression candidates.

**Acceptance:**

- owner corrections affect future behavior;
- repeated mistake becomes test/eval case;
- training dataset grows from verified corrections.

---

### 4.11 Fine-Tuning / Adapter Pipeline

**Responsibility:** Reduce dependency on external providers over time.

**Training stages:**

1. export owner/teacher-labeled dataset;
2. train local intent classifier;
3. train local semantic parser;
4. train LoRA/QLoRA adapter on open-weight model;
5. evaluate local model before routing production traffic to it.

**Implementation requirements:**

- dataset schema;
- export pipeline;
- train/eval scripts;
- model registry;
- confidence comparison between provider and local model;
- rollback path.

**Acceptance:**

- local model handles known JARVIS intents only after evaluation;
- provider remains fallback/teacher;
- unknown tasks still use provider or clarification;
- no local model is trusted without eval evidence.

---

## 5. Implementation Order

### Phase 1 — Stop Hardcoded Intelligence

**Goal:** Prevent current deterministic templates from being treated as intelligence.

**Tasks:**

- audit response composer and semantic intake for hardcoded assistant knowledge;
- mark existing baseline responses as fallback/degraded only;
- update status/docs to block owner-ready certification from fallback-only behavior;
- define test that fails if composer owns assistant knowledge.

**Exit criteria:**

- no owner-ready claim from hardcoded fallback;
- response composer knowledge boundary documented and tested.

---

### Phase 2 — Capability Registry

**Goal:** Make capability answers evidence-based.

**Tasks:**

- add capability registry contract;
- add capability records for existing verified subsystems;
- add health probes;
- connect last test/verification evidence;
- update capability answer path to query registry.

**Exit criteria:**

- capability answer changes based on registry/health state;
- unverified capability is not claimed.

---

### Phase 3 — Identity and Status State

**Goal:** Move identity/status answers to state sources.

**Tasks:**

- add identity state contract;
- connect identity to project status and certified kernel state;
- add status aggregator;
- update identity/status answer paths.

**Exit criteria:**

- identity answer is generated from state;
- status answer is generated from live/persisted state;
- missing/conflicting state is reported.

---

### Phase 4 — Semantic Lesson Store

**Goal:** Start real learning from owner/teacher feedback.

**Tasks:**

- add semantic lesson schema;
- add embedding adapter;
- add vector store adapter;
- add lesson retrieval;
- add confidence scoring;
- add owner correction ingestion.

**Exit criteria:**

- similar inputs retrieve learned lessons;
- low-confidence lesson does not force answer;
- correction updates future behavior.

---

### Phase 5 — Provider as Teacher

**Goal:** Use LLM for meaning extraction, not ownership.

**Tasks:**

- define provider output contract for semantic labels;
- route low-confidence inputs to provider if configured;
- validate provider output through JARVIS policy;
- store provider-labeled lessons when owner-approved or verified.

**Exit criteria:**

- provider labels intent/meaning;
- JARVIS owns final decision;
- provider output cannot bypass policy.

---

### Phase 6 — RAG Evidence System

**Goal:** Ground answers in local/project evidence.

**Tasks:**

- index approved docs/repo/memory sources;
- add source metadata;
- add supersession tracking;
- implement evidence bundle retrieval;
- connect evidence bundle to answer pipeline.

**Exit criteria:**

- project/repo answers use evidence;
- stale/superseded evidence is handled;
- unsupported claims are avoided.

---

### Phase 7 — Graph Memory

**Goal:** Represent relationships and dependencies.

**Tasks:**

- add graph storage;
- add source-of-truth nodes;
- add phase/dependency edges;
- connect graph to next-checkpoint reasoning;
- add conflict detection.

**Exit criteria:**

- next checkpoint uses graph + status evidence;
- dependency/blocker reasoning is explainable.

---

### Phase 8 — Reranking

**Goal:** Improve evidence quality.

**Tasks:**

- combine keyword/vector/graph candidates;
- implement rerank scoring;
- prioritize source-of-truth and verified evidence;
- expose evidence ranking reasons.

**Exit criteria:**

- best evidence selected consistently;
- stale/weak evidence demoted.

---

### Phase 9 — Policy Engine Integration

**Goal:** Make final decisions JARVIS-owned.

**Tasks:**

- integrate policy engine after semantic intake and retrieval;
- enforce risk/approval/tool boundaries;
- validate provider and memory suggestions;
- connect to v3.5 runtime eligibility.

**Exit criteria:**

- LLM cannot decide execution;
- risky actions are approval-gated;
- runtime claims require verification.

---

### Phase 10 — Renderer-Only Response Composer

**Goal:** Complete response composer correction.

**Tasks:**

- make composer accept facts/evidence/state only;
- remove fixed assistant knowledge from composer;
- render capability, identity, status, factual, planning, clarification modes;
- expose provider/fallback/evidence status.

**Exit criteria:**

- composer is not source of truth;
- answers trace to memory/state/evidence/provider;
- fallback is clearly marked.

---

### Phase 11 — Feedback Learner

**Goal:** Turn mistakes into learning.

**Tasks:**

- capture owner corrections;
- store semantic lesson;
- supersede wrong lesson;
- generate regression case;
- export training record.

**Exit criteria:**

- corrected behavior improves future run;
- correction appears in memory and dataset;
- tests/evals capture repeated mistakes.

---

### Phase 12 — Training Dataset and Fine-Tuning Prep

**Goal:** Prepare future local JARVIS model.

**Tasks:**

- define dataset schema;
- export teacher/owner-labeled examples;
- add dataset validation;
- add eval split;
- prepare LoRA/QLoRA training plan.

**Exit criteria:**

- training-ready dataset exists;
- bad/uncertain samples are excluded;
- eval gates exist before model trust.

---

### Phase 13 — Local Model / Adapter Integration

**Goal:** Reduce provider dependency for known tasks.

**Tasks:**

- train or plug local classifier/parser;
- compare against provider labels;
- add confidence router;
- use local model only when eval-approved;
- fallback to provider/clarification when uncertain.

**Exit criteria:**

- local model handles known JARVIS intents;
- provider dependency reduced;
- unknown tasks remain safe.

---

## 6. Testing Strategy

Required test groups:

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

---

## 7. Certification Gates

Owner-ready intelligence cannot be certified until:

1. deterministic fallback is not treated as intelligence;
2. capability answers are evidence-based;
3. identity/status answers are state-based;
4. factual answers use provider, memory, RAG, or honest limitation;
5. semantic lessons and corrections work;
6. policy engine owns final decisions;
7. response composer is renderer-only;
8. evals cover owner conversation, capability, identity, status, project reasoning, and safety;
9. owner manual acceptance is recorded;
10. tag/release remains blocked until all gates pass.

---

## 8. Current Repository Impact

Current local commits not yet pushed must be reviewed against this plan:

- `a679854` reconciliation doc;
- `6b46be8` semantic intake baseline.

Before continuing implementation:

1. verify whether these commits added hardcoded assistant knowledge;
2. decide whether to revert, downgrade, or refactor those parts;
3. preserve useful infrastructure only if it supports the corrected architecture;
4. do not certify Phase 9A as owner-ready until response knowledge comes from state/evidence/memory/provider.

---

## 9. Final Implementation Direction

The next correct work is not adding more conversational cases.

The next correct work is:

```text
hardcoded intelligence audit
→ capability registry
→ identity/status state
→ semantic lesson memory
→ provider teacher contract
→ evidence retrieval
→ graph memory
→ policy-owned decisions
→ renderer-only composer
→ feedback learner
→ fine-tuning pipeline
```

This is the implementation path for growing JARVIS from a certified runtime into a learning assistant system.
