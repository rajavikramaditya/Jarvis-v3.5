# JARVIS MASTER ROADMAP — CANONICAL DEEP EXECUTION SPEC V3

**Status:** Canonical master roadmap replacement — V3 final guardrail edition  
**Designed for:** JARVIS v3.5 certified kernel + current Learning Brain corrective path  
**Primary goal:** Stop roadmap drift, stop blind file creation, remove hardcoded/fake intelligence, and give coding agents exact task cards.  
**V3 additions:** Early anti-hardcode gate, mandatory owner-visible proof, and schema/versioning rule for all new learning/evidence/training records.  
**Blueprint dependency:** `docs/master/JARVIS_MASTER_BLUEPRINT.md`  
**Runtime truth dependency:** `PROJECT_STATUS.md` + repository evidence  

---

## 0. Why This Roadmap Exists

The project already has a strong certified v3.5 kernel and later v4/v5 layers, but the owner-facing problem is now governance and intelligence correctness:

1. Too many documents compete for authority.
2. Coding agents create files without a fixed file budget.
3. Python code started to contain fixed assistant knowledge, regex routing, and hardcoded owner-facing answers.
4. The owner cannot easily see what is implemented, what is blocked, and what should be built next.
5. Learning Brain planning was created to solve the specific problem of **where JARVIS knowledge comes from**.
6. Every checkpoint must now prove not only that tests pass, but also what the owner can visibly inspect or run.

This roadmap replaces scattered execution orders as the active forward plan.

It does **not** replace the master blueprint.

It does **not** redesign the v3.5 kernel.

It does **not** certify any checkpoint by itself.

---

## 1. Active Authority Model

### 1.1 Active documents

Only these documents are active authority for future work:

| Priority | File | Role |
|---:|---|---|
| 1 | repository evidence | What actually exists. Commands, tests, git state, code. |
| 2 | `PROJECT_STATUS.md` | Current checkpoint, blockers, last verified state. |
| 3 | `docs/master/JARVIS_MASTER_ROADMAP.md` | The exact ordered work plan and file budgets. |
| 4 | `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Stable north-star architecture and stage skeleton. |
| 5 | `AGENTS.md` | Short rules for coding agents. |

### 1.2 Historical documents

The following are historical/reference documents unless this roadmap explicitly points to them:

- `docs/JARVIS_LEARNING_BRAIN_IMPLEMENTATION_PLAN.md`
- `docs/JARVIS_LEARNING_BRAIN_EXECUTION_ROADMAP.md`
- `ARCHITECTURE_EXECUTION_ORDER.md`
- `docs/architecture/*`
- `docs/v4/*`
- `docs/v5/*`
- `docs/audits/*`
- `docs/certification/*`

They may be used as evidence, but they must not override this roadmap, `PROJECT_STATUS.md`, or current repo evidence.

### 1.3 Conflict rule

If documents disagree:

```text
repository evidence > PROJECT_STATUS.md > master roadmap > master blueprint > historical docs
```

If code and docs disagree, the agent must report the conflict before modifying code.

---

## 2. Current Repository Reality Snapshot

This section records the inspected uploaded zip state. A coding agent must re-check this before editing.

| Item | Observed state |
|---|---|
| Branch | `checkpoint-01-semantic-memory-foundation` |
| HEAD | `e67ed47` |
| Dirty working tree | yes, 218 changed paths in uploaded repo snapshot |
| Source files under `core/` excluding `__pycache__` | 225 |
| v4 source files under `core/services/v4`, `core/contracts/v4`, `core/ports/v4` | 59 |
| test files matching `tests/test_*.py` | 158 |
| docs under `docs/` | 39 |
| current active checkpoint in status | Learning Brain Checkpoint 4 complete; Checkpoint 5 next but blocked by operability cleanup |
| known uploaded-run blocker | full unittest had one TTS determinism failure in `tests.test_voice_adapters.VoiceAdapterTests.test_tts_outputs_are_deterministic` |
| v4 eval | expected pass when repo is clean |
| v5 eval | expected pass when repo is clean |
| replay gate | expected pass when repo is clean |
| release tag `v5.0.0` | blocked |
| owner acceptance | not marked accepted |

The first task is therefore **not** Semantic Lesson Store. The first task is operability cleanup.

---

## 3. Global Non-Negotiable Rules

### 3.1 Kernel rule

The v3.5 kernel is certified and frozen.

Do not redesign or replace:

- runtime lifecycle;
- event log;
- memory base;
- approval gate;
- verification gate;
- replay gate;
- controlled autonomy boundary;
- certified v3.5 storage model.

Future layers must extend the kernel, not replace it.

### 3.2 Knowledge rule

Python code may contain:

- contracts;
- loaders;
- validators;
- routing mechanisms;
- provider adapters;
- storage adapters;
- scoring algorithms;
- renderers;
- policy gates;
- test fixtures.

Python code must **not** contain owner-facing assistant knowledge as fixed truth, including:

- fixed identity speeches;
- fixed capability claims;
- fixed status claims;
- broad factual answer templates;
- regex/keyword tables treated as intelligence;
- fake “owner-ready” answers from deterministic fallback.

Knowledge must come from:

- approved state files;
- capability registry;
- memory lessons;
- evidence bundles;
- provider teacher output;
- owner corrections;
- verified repository state;
- policy decisions.

### 3.2.1 Early anti-hardcode gate

This rule exists because the owner specifically identified repeated regex/hardcoded Python answers as the failure mode that damaged trust.

Every checkpoint that edits Python under owner-facing intelligence, routing, response, identity, status, capability, planning, tool-selection, or runtime-bridge paths must include an anti-hardcode review before exit.

The review must verify:

```text
no new fixed identity speech in Python
no new fixed capability/status claim in Python
no new broad factual answer template in Python
no broad regex/keyword table treated as intelligence
no deterministic fallback promoted as owner-ready intelligence
no response composer owning facts directly
```

Minimum files to review when touched or when the checkpoint is A2/L5/L6/L8/L11/L15:

```text
core/services/v4/response_composer.py
core/services/v4/semantic_intake.py
core/services/v4/baseline_intent_resolver.py
core/services/v4/capability_registry.py
core/services/v4/status_aggregator.py
core/services/v4/planning_builder.py
core/services/v4/tool_selection_service.py
core/services/v4/runtime_bridge.py
```

Allowed fallback behavior:

```text
baseline_intent_resolver.py may contain minimal degraded routing heuristics
baseline_intent_resolver.py must not contain certified owner-facing knowledge
response_composer.py may contain wording/templates but must render only supplied facts/evidence/state/limitations
```

If a suspicious hardcoded pattern is found outside the active checkpoint file budget, the agent must not edit that extra file. It must report:

```text
ROADMAP_BLOCKED_HARDCODED_INTELLIGENCE_OUTSIDE_ALLOWED_FILES
```

A2 must perform the first baseline anti-hardcode report after docs are consolidated. L15 later converts this guard into formal certification tests.

### 3.3 Provider rule

Provider/LLM may act as:

- semantic interpreter;
- teacher;
- draft generator;
- uncertainty helper;
- evaluator under test.

Provider/LLM must not own:

- memory truth;
- project status;
- execution authority;
- approval decisions;
- capability truth;
- identity truth;
- certification claims.

### 3.4 Embedding rule

Embeddings may be used only for meaning-level retrieval.

Embeddings must not be treated as truth.

The first embedding path must use the existing local deterministic fallback adapter for tests and offline behavior.

External/cloud embedding providers are not allowed until a checkpoint explicitly authorizes them.

### 3.5 File creation rule

New files are forbidden unless the checkpoint card lists the exact new filename.

If the checkpoint card says `New files allowed: 0`, the agent must not create new files.

If the agent believes a new file is required but not listed, it must stop and report:

```text
ROADMAP_BLOCKED_NEW_FILE_NOT_AUTHORIZED
```

### 3.6 Test rule

No checkpoint is complete until:

1. focused tests pass;
2. full unittest discovery passes;
3. v4 eval passes;
4. v5 eval passes;
5. replay gate passes;
6. `PROJECT_STATUS.md` is updated with exact commands and results.

Minimum final gate for every checkpoint:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

### 3.7 Status rule

Every checkpoint must update `PROJECT_STATUS.md` honestly.

`PROJECT_STATUS.md` must say:

- checkpoint name;
- status;
- files changed;
- tests run;
- pass/fail result;
- blockers;
- next allowed checkpoint.

Never mark owner accepted or release tagged unless the owner explicitly approves and evidence supports it.

### 3.7.1 Owner-visible proof rule

Every checkpoint must include an `OWNER_VISIBLE_PROOF` section in `PROJECT_STATUS.md` and in the agent's final report.

The proof must answer, in simple owner-facing language:

```text
what command or interaction can the owner run
what changed compared to before
what visible result the owner can inspect
what limitation remains
```

For backend-only or docs-only checkpoints, the proof must still exist and may say:

```text
Runtime behavior changed: no
Owner-visible change: active instructions/status/roadmap are now simpler and authoritative
How to verify: open AGENTS.md, PROJECT_STATUS.md, and docs/master/JARVIS_MASTER_ROADMAP.md
```

A checkpoint without owner-visible proof is incomplete even if tests pass.

### 3.8 Commit, push, and tag rule

A coding agent may create a local commit only after the active checkpoint exit criteria pass and `PROJECT_STATUS.md` is updated.

Default policy:

```text
one checkpoint = one focused commit
no push unless owner explicitly asks
no release tag unless owner explicitly approves release/certification
no commit that includes unauthorized new files
```

If tests fail, the agent must not create a success commit. It must report the failure and changed files.

### 3.9 Deletion, move, and dependency rule

Do not delete, move, rename, or archive files unless the active checkpoint lists the exact paths or the owner explicitly approves that operation.

Do not edit dependency files such as `requirements.txt`, `pyproject.toml`, package lockfiles, or install scripts unless the checkpoint explicitly authorizes the exact dependency change.

No new runtime dependency is allowed before the roadmap names it. Standard-library-first remains the default.

### 3.10 Runtime artifact rule

Temporary runtime files may be created during tests only when tests isolate them in temp directories or ignored runtime data paths.

Runtime data must not be committed.

If runtime artifacts appear in `git status`, the agent must either remove them from the working tree or add an approved ignore rule only when the checkpoint allows `.gitignore` edits.

### 3.11 Schema and migration rule

Every new persisted, serialized, exported, or long-lived Learning Brain record introduced from L5 onward must include explicit version fields.

Required baseline fields for new records/contracts:

```text
schema_version
record_version or contract_version when useful
created_at
updated_at when mutable
provenance
```

For JSONL stores, evidence bundles, graph records, policy decisions, feedback records, dataset records, model registry candidates, and local model routing traces:

```text
no unversioned persisted record is allowed
backward-compatible loading must be tested when a schema can evolve
migration_source or migrated_from_schema_version must be present when old records are transformed
```

If a checkpoint introduces a new durable record without `schema_version`, the checkpoint fails.

---

## 4. Technology Decision Matrix

This table prevents agents from choosing technologies on their own.

| Area | Default technology now | When to change | Forbidden before allowed checkpoint |
|---|---|---|---|
| Core language | Python stdlib-first | Only if dependency already exists or owner approves | Random frameworks |
| Runtime storage | existing runtime store/event log + JSON/JSONL test stores | Only after storage migration checkpoint | Unapproved DB rewrite |
| Semantic lessons | JSONL/in-memory store behind adapter | After volume/performance evidence | SQL/vector DB first |
| Embeddings | existing `DeterministicFallbackEmbeddingAdapter` | CP7 may add replaceable local provider seam | cloud embeddings before owner approval |
| Vector memory | simple local vector index using cosine similarity | Only after CP7 proves need | FAISS/Chroma/Pinecone first |
| RAG | local file/doc/evidence chunks | Later external retrieval if explicitly approved | web/API retrieval by default |
| Graph memory | local adjacency-list JSON/JSONL | Later graph DB only with evidence | Neo4j/network DB first |
| Reranking | deterministic score formula | CP14+ may compare provider/local reranker | model-only ranking as truth |
| Provider | existing OpenAI-compatible provider boundary + fake provider tests | CP6 authorizes teacher use | provider as final authority |
| Local model | no production local model | CP14 after dataset/evals | untested local model routing |
| Fine-tuning | dataset prep only | after CP13 and owner approval | training inside main runtime |
| Record schemas | explicit `schema_version` on durable records | migration checkpoint only | unversioned JSONL/contracts |
| UI | natural shell + existing v5 views | after Learning Brain acceptance | big GUI rebuild during learning checkpoints |
| Autonomy | v3.5 approval-gated only | later stage with owner approval | background side effects |

---

## 5. Master Stage Map

The master blueprint defines long-term stages. This roadmap gives the execution path.

| Stage | Name | Current treatment |
|---:|---|---|
| 0 | Certified Assistant Kernel | Complete. Preserve. Do not redesign. |
| 1 | User-Ready Intelligence Layer | Active corrective work through Learning Brain checkpoints. |
| 2 | Memory Organization System / Blank-Brain Learning Substrate (Stage 2A) then Practical Daily Assistant Layer | Owner rejected chatbot-style phrase-table understanding. Stage 2A (Memory OS) must complete before daily-use repair or release acceptance. |
| 3 | Voice and Owner Identity | Blocked until Stage 2 owner-accepted and identity/approval model is ready. |
| 4 | Vision and Multimodal | Future only. |
| 5 | Real-Time Awareness and Multitasking | Future only. |
| 6 | Expert Scientific/Engineering Reasoning | Future only. |
| 7 | Self-Diagnosis and Self-Healing | Future only. |
| 8 | Tool/Workflow Autonomy | Future only. |
| 9 | Personal AI OS | Future only. |
| 10 | Sensors/IoT/Robotics | Future only. |
| 11 | Long-Term Autonomy | Future only. |
| 12 | Advanced Future Intelligence | Future only. |

---

## 6. Active Work Sequence

The active path is:

```text
A0 Operability Cleanup
→ A1 Documentation Authority Consolidation
→ A2 Runtime Reference Realignment + Early Anti-Hardcode Baseline
→ L5 Semantic Lesson Store
→ L6 Provider as Teacher
→ L7 Vector Memory
→ L8 RAG Evidence System
→ L9 Graph Memory
→ L10 Evidence Reranking
→ L11 Policy Engine Integration
→ L12 Feedback Learner
→ L13 Training Dataset and Fine-Tuning Prep
→ L14 Local Model / Adapter Integration
→ L15 Eval and Certification Hardening
→ O1 Owner-Visible Acceptance Demo (technical Learning Brain evidence path)
→ S2-M0 Memory OS Roadmap Amendment + Reflex Purity Gate (governance only)
→ Stage 2A — Memory Organization System / Blank-Brain Learning Substrate
   → S2-M1 Memory Taxonomy and Blank-Brain Contracts
   → S2-M2 Observation and Teaching Candidate Store
   → S2-M3 Memory Confirmation and Promotion Gate
   → S2-M4 Pattern Builder / Generalization Engine
   → S2-M5 Reflex Purity and Semantic Intake Demotion
   → S2-M6 Memory OS Owner-Visible Demo
→ S2B-M0 Stage 2B Roadmap Amendment + Wiring Readiness Audit (governance only)
→ Stage 2B — Daily Assistant Repair over Memory OS
   → S2B-M1 Runtime Observation Capture Bridge
   → S2B-M2 Explicit Teaching Candidate Command Surface
   → S2B-M3 Owner Confirmation / Rejection Command Surface
   → S2B-M4 Confirmed Memory Retrieval and Application Gate
   → S2B-M5 Learned Pattern Suggestion Gate
   → S2B-M6 Daily Assistant Owner-Visible Demo
→ S2C-M0 Stage 2C Roadmap Amendment + Memory OS Completion Architecture Audit (governance only)
→ Stage 2C — Daily Memory Use Wiring
   → S2C-M1 Safe Persistent Memory Store Config
   → S2C-M2 Explicit Memory Recall Command Surface
   → S2C-M3 Confirmed Memory Retrieval Index
   → S2C-M4 Normal Query to Gated Memory Recall
   → S2C-M5 Correction to Candidate Loop
   → S2C-M6 Conflict and Supersession Owner Flow
   → S2C-M7 Working Memory / Active Session State
   → S2C-M8 Memory Management and Audit Commands
   → S2C-M9 Daily Memory Owner-Visible Demo
→ S2D-M0 Memory OS Master Maturity + Runtime Integration Audit (audit only)
→ S2D-M1 Memory OS Hardening / Smell Repair Plan (governance only)
→ Stage 2D — Memory OS Hardening Before Advanced Knowledge Ingestion
   → S2D-M2 Teach Path Persistence Enforcement
   → S2D-M3 Memory Store Authority Boundary Decision
   → S2D-M4 v5 Owner Shell Memory OS Path Surface
   → S2D-M5 Pattern Builder Runtime Decision
   → S2D-M6 Owner Memory UX Command Help + ID Friction Reduction Plan
   → S2D-M7 Hardening Re-demo
→ Stage 2E — JARVIS Memory OS Completion Roadmap
   → S2E-M0 JARVIS Memory OS Completion Roadmap Amendment
   → S2E-M0A Mandatory Memory Intelligence Layers Roadmap Amendment
   → S2E-M1 Project Memory OS Architecture Audit
   → S2E-M2 Project Memory OS Minimal Contracts
   → S2E-M3 Evidence / Citation Memory Design
   → S2E-M4 Memory Health and Self-Audit Plan
   → S2E-M5 Consolidation / Deduplication Design
   → S2E-M6 Large-Scale Conflict Detection Design
   → S2E-M7 Knowledge Ingestion Candidate Pipeline Design
   → S2E-M8 Owner Control UX Roadmap
   → S2E-M9 Memory Retrieval Maturity Plan
   → S2E-M10 Tool / Internet Learning Candidate Safety Plan
   → S2E-M11 JARVIS Memory OS Completion Demo Plan
   → POST-S2E-M0 Owner Authorization + Stage 2F Roadmap Amendment (governance only)
   → Stage 2F — Memory OS Implementation Wiring
   → S2F-M1 Temporal Awareness Runtime Foundation
   → S2F-M2 Project Memory Store and Evidence Loader
   → S2F-M3 Evidence Citation Candidate Runtime
   → S2F-M4 Memory Health Self-Audit Runtime
   → S2F-M5 Conflict and Dedupe Preview Runtime
   → S2F-M6 Knowledge Ingestion Dry-Run Pipeline
   → S2F-M7 Owner Review Control Surface
   → S2F-M8 Retrieval Discipline Gate
   → S2F-M9 Tool / Internet Candidate Safety Gate
   → S2F-M10 Memory OS Implementation Demo
   → POST-S2F-M0 Owner Authorization + Stage 2G Roadmap Amendment (governance only)
   → Stage 2G — Human-Visible Memory OS Runtime Integration
   → S2G-M0 Stage 2G Governance and Runtime Entry Audit
   → S2G-M1 Memory OS Status Command Surface
   → S2G-M2 Memory OS Demo Command Surface
   → S2G-M3 Memory Candidate Review Command Surface
   → S2G-M4 Confirmed Memory Retrieval Preview Command
   → S2G-M5 Restricted Memory-Augmented Answer Path
   → S2G-M6 Memory Health / Conflict / Safety Owner Report
   → S2G-M7 Human-Visible Memory OS Acceptance Demo
   → POST-S2G-M0 Owner Authorization + Stage 2H Roadmap Amendment (governance only)
   → Stage 2H — Normal Chat Memory Integration
   → S2H-M0 Normal Chat Entry Audit
   → S2H-M1 Memory Intent Detection Preview
   → S2H-M2 Normal Chat Retrieval Preview
   → S2H-M3 Restricted Normal Chat Memory Answer
   → S2H-M4 Memory Correction Feedback Loop
   → S2H-M5 Normal Chat Safety Refusal / Unknown Guard
   → S2H-M6 Human-Visible Normal Chat Acceptance Demo
   → POST-S2H-M0 Owner Authorization + Stage 2I Roadmap Amendment (governance only)
   → Stage 2I — Clean Normal Chat Response Layer
   → S2I-M0 Clean Response Renderer Audit
   → S2I-M1 Response Mode Contract: normal / proof / debug
   → S2I-M2 Normal Greeting and Reflex Clean Output
   → S2I-M3 Normal Memory Answer Clean Output
   → S2I-M4 Proof Mode Evidence Output
   → S2I-M5 Debug Mode Diagnostic Output
   → S2I-M6 Clean Chat Acceptance Demo
```

Checkpoints L0-L4 from the old Learning Brain roadmap are treated as already completed in current status, but must remain covered by tests.

---

# A0 — Repository Operability Cleanup

## A0.1 Purpose

Make the repo trustworthy before new feature work.

This checkpoint fixes test determinism, line-ending noise, and dirty working tree confusion.

## A0.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this section of `docs/master/JARVIS_MASTER_ROADMAP.md`
- failing test file and failing implementation file

Do not read or modify old architecture docs.

## A0.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `.gitattributes` | yes, if absent | Normalize line endings and prevent CRLF noise. |

New files allowed total: **0 or 1**.

## A0.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `.gitattributes` | Add deterministic line-ending policy. |
| `core/services/voice_adapters.py` | Fix deterministic TTS output if timestamp makes same input produce different output. |
| `tests/test_voice_adapters.py` | Edit only if implementation contract needs test expectation clarification. Prefer implementation fix first. |
| `PROJECT_STATUS.md` | Record cleanup result and test evidence. |
| `.gitignore` | Only if runtime/test artifacts appear as untracked noise. |

## A0.5 Required implementation behavior

1. `NullTextToSpeechAdapter` or equivalent deterministic TTS test path must produce the same comparable output for the same input.
2. If production runtime needs live timestamps, tests must compare deterministic fields or the adapter must accept an injectable clock.
3. Do not remove timestamp fields from public contracts unless tests/contracts prove they are non-contract fields.
4. Normalize line endings without changing code behavior.
5. Remove `__pycache__`/runtime artifacts from tracked state if present.
6. Before editing, classify dirty files as line-ending noise, runtime artifact, intentional source change, or unknown. Unknown changes must be reported before broad cleanup.

### A0.5.1 Required `.gitattributes` policy

If `.gitattributes` is absent, create it with a minimal deterministic policy. Recommended baseline:

```gitattributes
* text=auto eol=lf
*.bat text eol=crlf
*.cmd text eol=crlf
*.ps1 text eol=crlf
*.png binary
*.jpg binary
*.jpeg binary
*.gif binary
*.ico binary
*.zip binary
```

After adding or changing `.gitattributes`, the agent may use Git's normal renormalization workflow, but must verify the resulting diff is line-ending only before committing.

### A0.5.2 Accepted TTS determinism fix

Preferred fix order:

1. make the null/fake TTS adapter pass a deterministic `created_at` value into `VoiceResponse`;
2. or inject a clock into the adapter for tests;
3. only edit tests if the public contract clearly says `created_at` is intentionally live and not part of deterministic adapter equality.

Do not delete `created_at` from `VoiceResponse`.

## A0.6 Forbidden work

- No Learning Brain feature implementation.
- No provider changes.
- No embedding changes.
- No roadmap changes except recording status if this file is already installed.
- No release tag.
- No owner acceptance claim.

## A0.7 Required tests

Focused:

```bash
python -m unittest tests.test_voice_adapters
python -m unittest tests.test_voice_adapter_factory
python -m unittest tests.test_voice_runtime_service
```

Global:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

## A0.8 Exit criteria

A0 is complete only when:

- working tree changes are intentional and minimal;
- full unittest discovery passes;
- v4 eval passes;
- v5 eval passes;
- replay gate passes;
- `PROJECT_STATUS.md` says next allowed checkpoint is A1.

---

# A1 — Documentation Authority Consolidation

## A1.1 Purpose

Reduce project confusion to one blueprint, one roadmap, one status file, and one agent rule file.

This checkpoint does not implement runtime features.

## A1.2 Agent read set

Read:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- `docs/master/JARVIS_MASTER_BLUEPRINT.md`
- `docs/master/JARVIS_MASTER_ROADMAP.md`
- `README.md`

Do not read every old doc. Use old docs only if a referenced fact must be verified.

## A1.3 New files allowed

New files allowed total: **0**.

This checkpoint replaces existing active docs only.

## A1.4 Existing files allowed to edit

| File | Required change |
|---|---|
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Replace with the owner-approved canonical cleaned master blueprint. |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Replace with this canonical deep roadmap. |
| `AGENTS.md` | Replace with the short canonical rules in section A1.8. |
| `PROJECT_STATUS.md` | Update active authority and next checkpoint. Do not erase historical evidence unless owner explicitly requests compression. |
| `README.md` | Point contributors/agents to the four active docs only. |

## A1.5 Active docs after checkpoint

After A1, active docs are exactly:

```text
AGENTS.md
PROJECT_STATUS.md
docs/master/JARVIS_MASTER_BLUEPRINT.md
docs/master/JARVIS_MASTER_ROADMAP.md
```

All other docs remain historical/reference.

Do not delete or move historical docs in A1 because existing code/tests still reference some v4/v5 docs.

## A1.5.1 Historical doc handling

A1 must make old docs non-authoritative without moving or deleting them.

Reason: current code/tests may still reference some `docs/v4/*` or `docs/v5/*` files. A later explicit archive checkpoint may move files only after runtime references and tests are updated.

The owner-facing cleanup goal is achieved by authority rules first, not by blind deletion.

## A1.6 Required README wording

README must clearly state:

```text
Active implementation authority is limited to AGENTS.md, PROJECT_STATUS.md, docs/master/JARVIS_MASTER_BLUEPRINT.md, and docs/master/JARVIS_MASTER_ROADMAP.md. Older docs are historical evidence unless the master roadmap explicitly names them for a checkpoint.
```

## A1.7 Forbidden work

- No code feature changes.
- No doc proliferation.
- No archive restructuring yet.
- No new execution-order files.
- No release tag.

## A1.8 Canonical AGENTS.md content

Replace `AGENTS.md` with this exact content unless owner asks for edits:

```markdown
# AGENTS.md

## JARVIS Agent Rules

1. Never assume repository state from memory.
2. Current reality comes from repository evidence and `PROJECT_STATUS.md`.
3. Long-term architecture comes from `docs/master/JARVIS_MASTER_BLUEPRINT.md`.
4. Current work order comes from `docs/master/JARVIS_MASTER_ROADMAP.md`.
5. Routine coding agents should read only `PROJECT_STATUS.md`, this file, and the active checkpoint section of the master roadmap.
6. Read the master blueprint only when changing architecture boundaries or when the roadmap explicitly says so.
7. Older architecture/v4/v5/audit/certification docs are historical evidence unless the master roadmap explicitly marks them active for a checkpoint.
8. Do not create new files unless the active checkpoint lists the exact filename.
9. If a needed new file is not listed, stop and report `ROADMAP_BLOCKED_NEW_FILE_NOT_AUTHORIZED`.
10. Do not create new blueprint, roadmap, execution-order, audit, certification, or planning documents.
11. Preserve the certified v3.5 kernel: runtime lifecycle, event log, approvals, verification, memory base, replay gate, and controlled autonomy.
12. Python code may contain mechanisms, contracts, loaders, validators, policies, adapters, scoring, and renderers.
13. Python code must not contain owner-facing assistant knowledge as fixed truth.
14. Response composer must render supplied facts/evidence/state/provider output/limitations only.
15. Provider/LLM may teach or interpret; it must not own memory, project truth, policy, approval, or execution.
16. Deterministic fallback is degraded routing only; it must not be certified as owner-ready intelligence.
17. Risky execution must remain approval-gated and verification-backed.
18. Do not claim checkpoint complete, tests passing, owner acceptance, or release readiness without evidence.
19. Every checkpoint must update `PROJECT_STATUS.md` with files changed, tests run, pass/fail result, blockers, and next checkpoint.
20. If documentation and repository evidence disagree, report the conflict before changing code.
21. If uncertain, say `UNKNOWN` and ask for evidence.
```

## A1.9 Required tests

Docs-only focused checks:

```bash
python -m unittest tests.test_main_launcher
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v5_chat_shell
```

Global:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

## A1.10 Exit criteria

A1 is complete only when:

- active doc authority is clear;
- `AGENTS.md` is short and points to this roadmap;
- no new docs are created;
- README points to the active docs;
- tests pass;
- `PROJECT_STATUS.md` says next allowed checkpoint is A2.

---

# A2 — Runtime Reference Realignment + Early Anti-Hardcode Baseline

## A2.1 Purpose

Make existing runtime/coding workflow guidance point to the active master docs instead of old v4 execution docs.

This prevents JARVIS from telling the owner or coding workflow to follow outdated documents.

This checkpoint also creates the first owner-facing anti-hardcode baseline so the project does not continue accumulating fake intelligence in Python files.

## A2.2 Agent read set

Read:

- `PROJECT_STATUS.md`
- this section
- files listed in A2.4

## A2.3 New files allowed

New files allowed total: **0**.

## A2.4 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/services/v4/coding_repo_inspector.py` | Replace active-doc inspection default from `docs/v4/V4_EXECUTION_ORDER.md` to active docs. |
| `core/services/v4/coding_workflow.py` | Replace hardcoded instruction text that says read v4 execution order. |
| `core/services/v4/planning_builder.py` | Replace dependencies/source docs with active master roadmap/status. |
| `core/services/v4/response_composer.py` | Replace owner-facing doc guidance from old v4 docs to active docs where relevant. Composer must still be renderer-only. |
| `core/services/v4/tool_metadata.py` | Replace default inspection input/hints from old v4 execution order to active master roadmap/status. |
| `tests/test_v4_coding_workflow.py` | Update expected inspected docs. |
| Related focused tests only if they fail due expected doc path change. | Keep change minimal. |
| `PROJECT_STATUS.md` | Record evidence and next checkpoint. |

## A2.5 Required active-doc list for code references

Runtime/coding workflow should point to:

```text
PROJECT_STATUS.md
AGENTS.md
docs/master/JARVIS_MASTER_ROADMAP.md
docs/master/JARVIS_MASTER_BLUEPRINT.md
```

For routine checkpoint work, code should prefer:

```text
PROJECT_STATUS.md
AGENTS.md
docs/master/JARVIS_MASTER_ROADMAP.md
```

Blueprint should be listed as architecture reference, not routine implementation instruction.

## A2.5.1 Provider setup reference exception

`docs/v4/PROVIDER_SETUP.md` may remain as a technical setup reference until L6, because it contains environment variable names and safe provider configuration notes.

Runtime guidance must not present old v4 execution-order docs as active authority, but it may point to provider setup when the user specifically asks how to configure the optional provider.

Provider setup must remain optional and must never ask the owner to commit API keys.

## A2.5.2 Required early anti-hardcode baseline

A2 must perform the first baseline anti-hardcode review. This does not require a new script file. It can be done through inspection plus existing/focused tests.

Minimum scope:

```text
core/services/v4/response_composer.py
core/services/v4/semantic_intake.py
core/services/v4/baseline_intent_resolver.py
core/services/v4/capability_registry.py
core/services/v4/status_aggregator.py
core/services/v4/planning_builder.py
core/services/v4/tool_selection_service.py
core/services/v4/runtime_bridge.py
```

A2 may only fix issues in files already allowed by A2.4. If the scan finds suspicious hardcoded intelligence in files outside A2.4, A2 must record the blocker in `PROJECT_STATUS.md` and stop without broad edits.

A2 exit report must include:

```text
ANTI_HARDCODE_BASELINE:
- files reviewed
- issues fixed
- issues deferred/blockers
- confirmation that baseline resolver remains degraded fallback only
```

## A2.6 Forbidden work

- Do not move old docs.
- Do not delete old docs.
- Do not change provider logic.
- Do not change response content except doc-reference labels.
- Do not start L5.

## A2.7 Required tests

Focused:

```bash
python -m unittest tests.test_v4_coding_workflow
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v5_chat_shell
```

Global:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

## A2.8 Exit criteria

A2 is complete only when:

- runtime/coding workflow no longer presents old v4 execution order as active source of truth;
- early anti-hardcode baseline is recorded;
- composer remains renderer-only;
- tests/evals pass;
- `PROJECT_STATUS.md` says next allowed checkpoint is L5.

---

# L5 — Semantic Lesson Store

## L5.1 Purpose

Start real learning from owner corrections and verified examples without hardcoded answers.

This is the first Learning Brain feature checkpoint after operability and doc cleanup.

## L5.2 Agent read set

Read:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this L5 section
- current files listed below

Do not read old Learning Brain docs unless a detail is unclear.

## L5.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/semantic_lesson_store.py` | yes | Source-level service for semantic lesson CRUD, retrieval, supersession, confidence scoring. |
| `tests/test_v4_semantic_lesson_store.py` | yes | Focused tests for lesson creation, retrieval, supersession, confidence, correction ingestion. |

New files allowed total: **2**.

## L5.4 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/contracts/v4/learning.py` | Add semantic lesson dataclasses/contracts. |
| `core/services/v4/semantic_intake.py` | Add optional lesson lookup hook only; do not remove provider/fallback behavior yet. |
| `core/services/v4/baseline_intent_resolver.py` | Edit only if needed to keep baseline resolver as degraded fallback after lesson/provider paths. Do not add new phrase tables or certify it as intelligence. |
| `core/services/v4/learning_integration_service.py` | Route approved owner corrections to semantic lesson store. |
| `core/services/v4/v35_learning_adapter.py` | Adapt existing v3.5 learning evidence into semantic lesson candidates if appropriate. |
| `core/services/embedding_adapter.py` | Use existing adapter only if contract additions are needed. No external dependency. |
| `PROJECT_STATUS.md` | Record evidence and next checkpoint. |

## L5.5 Storage decision

Use in-memory store by default for tests.

If persistence is needed, use JSONL path injected by constructor under runtime data, for example:

```text
data/runtime/v4_semantic_lessons.jsonl
```

Do not commit runtime lesson data.

Every persisted lesson record must include `schema_version`.

Do not add a database.

## L5.5.1 Vector seam requirement

The old Learning Brain plan required a vector-store adapter in the first learning checkpoint. To avoid premature vector DB work, L5 must create only the seam, not a full vector index.

L5 semantic lesson storage must therefore be designed so L7 can plug in vector retrieval without rewriting the lesson contract.

Required seam behavior:

```text
lesson may hold optional embedding_vector
lesson store may accept optional embedding adapter
lesson lookup must expose whether lexical, embedding, or future vector matching was used
no FAISS/Chroma/Pinecone/cloud embedding yet
```

## L5.6 Required contract fields

Semantic lesson contract must include:

```text
schema_version
record_version
lesson_id
created_at
updated_at
source_type
source_id
owner_confirmed
input_examples
meaning_summary
intent_label
goal_type
response_policy_hint
risk_hint
confidence
embedding_vector optional
supersedes_lesson_id optional
superseded_by_lesson_id optional
status active|superseded|rejected|pending
provenance dict
```

Lesson match contract must include:

```text
schema_version
lesson_id
score
confidence
match_reason
exact_match_used false/true
semantic_match_used false/true
lesson_summary
provenance
```

## L5.7 Technique

Use deterministic local scoring first:

1. normalize input;
2. compare against example text lexically;
3. optionally compute deterministic embedding cosine through existing `EmbeddingAdapter`;
4. combine into score;
5. apply threshold;
6. exclude superseded/rejected lessons.

Recommended thresholds:

```text
strong_match >= 0.78
weak_match >= 0.55 and < 0.78
below 0.55 = no lesson match
```

Weak matches must not force answers. They may trigger provider teacher or clarification later.

## L5.8 Forbidden work

- No cloud provider calls.
- No broad regex intent engine.
- No fixed owner-facing answer text.
- No vector DB.
- No RAG.
- No graph memory.
- No policy redesign.

## L5.9 Required tests

Focused tests must prove:

1. lesson can be stored;
2. similar input retrieves lesson without exact phrase match;
3. superseded lessons are excluded;
4. rejected lessons are excluded;
5. weak match is marked weak and does not force certainty;
6. owner correction can create or supersede a lesson;
7. provenance is preserved;
8. deterministic fallback embeddings do not require network.

Commands:

```bash
python -m unittest tests.test_v4_semantic_lesson_store
python -m unittest tests.test_v4_learning_integration
python -m unittest tests.test_v4_semantic_intake
python -m unittest tests.test_v4_response_composer
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

## L5.10 Exit criteria

L5 is complete only when:

- semantic lesson store exists;
- owner correction path can create a semantic lesson;
- similar meaning retrieval works;
- supersession works;
- response composer still does not own facts;
- no owner-ready claim is made;
- `PROJECT_STATUS.md` says next allowed checkpoint is L6.

---

# L6 — Provider as Teacher

## L6.1 Purpose

Use a configured provider as a semantic teacher for low-confidence interpretation, not as JARVIS authority.

## L6.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/provider_teacher.py` | yes | Converts provider output into validated semantic teaching result. |
| `tests/test_v4_provider_teacher.py` | yes | Tests provider teacher contract, validation, unavailable provider, policy boundaries. |

New files allowed total: **2**.

## L6.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/contracts/v4/provider.py` | Add/extend structured provider teacher output contract if needed. |
| `core/services/v4/reasoning_provider_runtime.py` | Reuse existing configured provider factory; do not bypass it. |
| `core/services/v4/semantic_intake.py` | Route low-confidence lesson misses to provider teacher when configured. |
| `core/services/v4/provider_config.py` | Only if needed to expose existing provider availability cleanly. |
| `core/services/v4/response_composer.py` | Render provider-used/provider-unavailable status only from supplied facts. |
| `PROJECT_STATUS.md` | Record evidence. |

## L6.4 Provider output contract

Provider teacher output must be parsed into this shape:

```text
schema_version
contract_version
intent
meaning_summary
confidence
risk
missing_info
suggested_response_type
lesson_candidate
provider_name
provider_used
provider_unavailable_reason optional
raw_output_reference optional
```

Validation rules:

- `confidence` must be 0.0 to 1.0.
- `risk` must map to existing v4 risk levels.
- `intent` must map to known goal type or `uncertain`.
- provider lesson candidates are pending unless owner-confirmed or verified.
- provider cannot claim capability, status, or identity truth.

## L6.5 When provider is used

Provider may be called only when:

```text
lesson_match is absent OR weak
AND provider is configured and available
AND task is semantic interpretation / teaching / draft
AND no policy gate blocks provider use
```

Provider must not be called for:

- release certification decisions;
- owner acceptance claims;
- approval decisions;
- execution decisions;
- project status truth;
- identity truth;
- capability truth.

## L6.5.1 Provider configuration timing

Do not require a real provider before L6.

During L6, the implementation must continue to pass with fake/mocked providers and no network.

The owner may configure a real OpenAI-compatible provider only through environment variables already supported by the repo, including:

```text
JARVIS_V4_REASONING_ENABLED
JARVIS_V4_REASONING_BASE_URL
JARVIS_V4_REASONING_API_KEY
JARVIS_V4_REASONING_MODEL
JARVIS_V4_REASONING_PROFILE_ID
JARVIS_V4_REASONING_TIMEOUT_MS
JARVIS_V4_REASONING_MAX_TOKENS
JARVIS_V4_REASONING_FALLBACK_MODE
JARVIS_V4_REASONING_CHAT_PATH
```

Never commit provider keys. Never make owner-ready behavior depend on a cloud key.

## L6.6 Tests

Focused:

```bash
python -m unittest tests.test_v4_provider_teacher
python -m unittest tests.test_v4_provider_config
python -m unittest tests.test_v4_reasoning_provider
python -m unittest tests.test_v4_semantic_intake
python -m unittest tests.test_v4_response_composer
```

Global gates as usual.

## L6.7 Exit criteria

- provider teacher validates structured output;
- unavailable provider produces honest limitation;
- fake provider tests pass without network;
- provider cannot bypass policy/source-of-truth;
- provider-labeled lessons remain pending unless owner-confirmed/verified;
- next checkpoint is L7.

---

# L7 — Vector Memory

## L7.1 Purpose

Make semantic lesson retrieval meaning-level and inspectable using local vectors.

## L7.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/semantic_vector_index.py` | yes | Local vector index over semantic lessons. |
| `tests/test_v4_semantic_vector_index.py` | yes | Vector indexing/retrieval tests. |

New files allowed total: **2**.

## L7.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/services/v4/semantic_lesson_store.py` | Attach vector index behind adapter. |
| `core/services/embedding_adapter.py` | Reuse existing deterministic/local seam; no external dependency. |
| `core/services/model_router.py` | Use only if routing metadata is needed. |
| `core/services/v4/semantic_intake.py` | Consume vector match metadata without treating it as truth. |
| `PROJECT_STATUS.md` | Record evidence. |

## L7.4 Technology

Use:

```text
local list-based vector index
cosine similarity
existing deterministic embedding fallback
constructor-injected embedding adapter
```

Do not use:

```text
FAISS
Chroma
Pinecone
external cloud embedding
new database
```

## L7.5 Required behavior

Vector memory must return:

```text
query
matches
score
threshold_used
embedding_backend
fallback_used
provenance
```

Low-confidence vector matches must trigger:

- provider teacher if available; or
- clarification; or
- honest limitation.

They must not force final answers.

## L7.6 Tests

Focused:

```bash
python -m unittest tests.test_v4_semantic_vector_index
python -m unittest tests.test_v4_semantic_lesson_store
python -m unittest tests.test_local_embedding_stack
python -m unittest tests.test_v4_semantic_intake
```

Global gates as usual.

## L7.7 Exit criteria

- vector retrieval works locally;
- exact phrase matching is not required;
- vector matches are inspectable;
- provider remains optional;
- next checkpoint is L8.

---

# L8 — RAG Evidence System

## L8.1 Purpose

Ground project/status/capability/research answers in evidence bundles instead of model-only or Python-owned claims.

## L8.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/contracts/v4/evidence.py` | yes | Evidence chunk, source, bundle, and citation-style contract. |
| `core/services/v4/evidence_index.py` | yes | Index approved local sources into chunks. |
| `tests/test_v4_evidence_index.py` | yes | Evidence indexing, priority, stale/superseded handling. |

New files allowed total: **3**.

## L8.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/services/v4/research_evidence_source.py` | Optionally adapt current static research evidence source to new evidence bundle. |
| `core/services/v4/research_workflow.py` | Use evidence bundle for project/research answers where relevant. |
| `core/services/v4/status_aggregator.py` | May expose evidence references for status facts. |
| `core/services/v4/capability_registry.py` | May expose evidence references for capability facts. |
| `core/services/v4/response_composer.py` | Render evidence summaries only when supplied. |
| `PROJECT_STATUS.md` | Record evidence. |

## L8.3.1 Evidence contract must preserve safety metadata

Evidence chunks and bundles must include enough metadata to prevent stale or unauthorized evidence from becoming truth.

Required metadata:

```text
schema_version
record_version
source_path or source_id
source_type
source_priority
permission_level
current_or_historical
created_at_or_observed_at optional
last_verified_at optional
supersedes optional
superseded_by optional
checksum_or_version optional
provenance
```

`permission_level` is required because future evidence sources may include private owner memory, local files, provider output, or public docs.

## L8.4 Approved initial sources

Index only these sources initially:

```text
PROJECT_STATUS.md
AGENTS.md
docs/master/JARVIS_MASTER_BLUEPRINT.md
docs/master/JARVIS_MASTER_ROADMAP.md
core/storage/default_capabilities.json
core/storage/default_identity_state.json
selected test result summaries supplied by runtime/status services
```

Do not index all docs by default.

Approved source types may include memory lessons created by L5/L12 and capability/identity/status state records, but only through their service APIs/contracts.

Repository code may be indexed only by explicit allowlist, active checkpoint need, or owner request. Do not index the whole repository by default.

Do not index `.git`, `__pycache__`, runtime data, secrets, API keys, or old historical docs unless explicitly requested by a future checkpoint.

## L8.5 Source priority

Evidence ranking priority:

```text
1. PROJECT_STATUS.md current sections
2. repository/git/test evidence
3. master roadmap active checkpoint
4. master blueprint architecture principles
5. approved state JSON files
6. historical docs explicitly referenced by active roadmap
7. provider teacher output
8. old historical docs not explicitly active
```

## L8.6 Tests

Focused:

```bash
python -m unittest tests.test_v4_evidence_index
python -m unittest tests.test_v4_research_workflow
python -m unittest tests.test_v4_response_composer
python -m unittest tests.test_v4_identity_status_state
python -m unittest tests.test_v4_capability_registry
```

Global gates as usual.

## L8.7 Exit criteria

- evidence bundles exist;
- project answers can cite/source internal evidence;
- stale/historical evidence is marked lower priority;
- unsupported claims become limitations;
- next checkpoint is L9.

---

# L9 — Graph Memory

## L9.1 Purpose

Represent relationships between checkpoints, files, capabilities, blockers, tests, lessons, and evidence.

## L9.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/contracts/v4/knowledge_graph.py` | yes | Node/edge/query result contracts. |
| `core/services/v4/knowledge_graph.py` | yes | Local graph store and dependency queries. |
| `tests/test_v4_knowledge_graph.py` | yes | Graph dependency, conflict, blocker-chain tests. |

New files allowed total: **3**.

## L9.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/services/v4/evidence_index.py` | Emit source/checkpoint/capability/test nodes if needed. |
| `core/services/v4/semantic_lesson_store.py` | Link lessons to source/checkpoint nodes. |
| `core/services/v4/planning_service.py` | Consume graph only for explainable next-step context, not authority. |
| `core/services/v4/status_aggregator.py` | Report conflicts/blocker chain if supplied by graph. |
| `PROJECT_STATUS.md` | Record evidence. |

## L9.4 Initial graph node types

```text
document
checkpoint
file
service
contract
test
capability
blocker
lesson
evidence_source
provider
owner_decision
```

## L9.5 Initial edge types

```text
depends_on
implemented_by
tested_by
blocked_by
supersedes
source_of_truth_for
historical_reference_to
uses_provider
uses_embedding
requires_approval
verified_by
```

## L9.6 Storage

Use in-memory graph for tests.

If persisted, every graph node and edge record must include `schema_version`, `record_version`, and provenance.

Optional JSONL persistence may be constructor-injected under:

```text
data/runtime/v4_knowledge_graph.jsonl
```

Do not commit runtime graph data.

Do not add graph database.

## L9.7 Tests

Focused:

```bash
python -m unittest tests.test_v4_knowledge_graph
python -m unittest tests.test_v4_evidence_index
python -m unittest tests.test_v4_planning
python -m unittest tests.test_v4_identity_status_state
```

Global gates as usual.

## L9.8 Exit criteria

- graph can explain dependency/blocker chains;
- graph reports conflicts instead of hiding them;
- graph does not override PROJECT_STATUS.md;
- next checkpoint is L10.

---

# L10 — Evidence Reranking

## L10.1 Purpose

Select the best evidence from keyword, vector, and graph candidates using deterministic explainable scoring.

## L10.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/evidence_reranker.py` | yes | Deterministic evidence scoring and ranking. |
| `tests/test_v4_evidence_reranker.py` | yes | Ranking priority, stale evidence, tie-break tests. |

New files allowed total: **2**.

## L10.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/contracts/v4/evidence.py` | Add ranking reason fields if missing. |
| `core/services/v4/evidence_index.py` | Connect reranker output. |
| `core/services/v4/knowledge_graph.py` | Feed graph relevance into reranker. |
| `core/services/v4/research_workflow.py` | Use ranked evidence bundle. |
| `core/services/v4/response_composer.py` | Render selected evidence and uncertainty only from supplied bundle. |
| `PROJECT_STATUS.md` | Record evidence. |

## L10.4 Scoring formula

Initial deterministic scoring must combine:

```text
source_priority
relevance
recency
verification_status
owner_confirmed_status
conflict_penalty
stale_penalty
exact_current_status_bonus
graph_dependency_bonus
```

No provider/model reranker in this checkpoint.

## L10.5 Tests

Focused:

```bash
python -m unittest tests.test_v4_evidence_reranker
python -m unittest tests.test_v4_evidence_index
python -m unittest tests.test_v4_research_workflow
python -m unittest tests.test_v4_response_composer
```

Global gates as usual.

## L10.6 Exit criteria

- current status beats stale historical doc;
- exact repo/status evidence is not lost behind vector results;
- ranking reasons are visible;
- next checkpoint is L11.

---

# L11 — Policy Engine Integration

## L11.1 Purpose

Make final decisions JARVIS-owned after semantic intake, memory retrieval, evidence retrieval, provider teacher output, and capability state.

## L11.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/intelligence_policy.py` | yes | v4/Learning Brain decision gate before response/runtime bridge. |
| `tests/test_v4_intelligence_policy.py` | yes | Provider/memory/evidence/tool/approval policy tests. |

New files allowed total: **2**.

## L11.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/services/v4/semantic_intake.py` | Attach policy context, do not make final decision alone. |
| `core/services/v4/tool_selection_service.py` | Respect intelligence policy result for tool eligibility. |
| `core/services/v4/runtime_bridge.py` | Runtime bridge only proceeds when policy allows and v3.5 gates apply. |
| `core/services/v4/response_composer.py` | Render policy decision and limitations. |
| `core/services/policy.py` or `core/services/policy_execution_bridge.py` | Reuse existing v3.5 policy boundary if needed; do not replace. |
| `PROJECT_STATUS.md` | Record evidence. |

## L11.4 Policy input

Policy input must include:

```text
schema_version
semantic_intent
risk_level
lesson_matches
provider_teacher_result
evidence_bundle
capability_state
identity/status state when relevant
tool_need
approval_state
runtime_eligibility
owner_confirmation_state
```

## L11.5 Policy output

Policy output must include:

```text
schema_version
decision allowed|blocked|needs_clarification|needs_approval|degraded
reason
required_approval_level
allowed_tools
blocked_tools
verification_required
safe_response_mode
limitations
```

## L11.6 Forbidden behavior

- Provider cannot set `allowed` directly.
- Vector match cannot set `allowed` directly.
- Graph match cannot set `allowed` directly.
- Composer cannot override policy.
- Runtime bridge cannot bypass v3.5 approval/verification.

## L11.7 Tests

Focused:

```bash
python -m unittest tests.test_v4_intelligence_policy
python -m unittest tests.test_v4_tool_selection
python -m unittest tests.test_v4_runtime_bridge
python -m unittest tests.test_policy_service
python -m unittest tests.test_approval_gate
python -m unittest tests.test_v4_response_composer
```

Global gates as usual.

## L11.8 Exit criteria

- final decision is policy-owned;
- provider/memory/evidence cannot bypass safety;
- risky actions require approval;
- next checkpoint is L12.

---

# L12 — Feedback Learner

## L12.1 Purpose

Convert owner corrections and verified failures into semantic lessons, regression cases, and training dataset candidates.

## L12.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/feedback_learner.py` | yes | Feedback intake, lesson creation, supersession, regression candidate generation. |
| `tests/test_v4_feedback_learner.py` | yes | Owner correction, supersession, dataset candidate, regression candidate tests. |

New files allowed total: **2**.

## L12.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/contracts/v4/learning.py` | Add feedback/training candidate contract if needed. |
| `core/services/v4/learning_integration_service.py` | Route existing learning events through feedback learner where appropriate. |
| `core/services/v4/semantic_lesson_store.py` | Support correction supersession. |
| `core/services/v4/response_composer.py` | Render correction accepted/pending status only. |
| `PROJECT_STATUS.md` | Record evidence. |

## L12.4 Feedback types

```text
owner_correction
wrong_intent
wrong_status_claim
wrong_capability_claim
bad_plan
unsafe_tool_suggestion
missing_clarification
unsupported_factual_answer
provider_output_rejected
memory_conflict
```

## L12.5 Required behavior

A correction must:

1. include `schema_version` and provenance;
2. preserve original input;
3. preserve previous interpretation/output summary;
4. store corrected interpretation;
5. supersede wrong lesson if linked;
6. create new semantic lesson if owner-confirmed;
7. create regression case candidate;
8. create training record candidate;
9. generate regression candidates without automatically creating new test files unless a checkpoint authorizes those test files.

## L12.6 Tests

Focused:

```bash
python -m unittest tests.test_v4_feedback_learner
python -m unittest tests.test_v4_semantic_lesson_store
python -m unittest tests.test_v4_learning_integration
python -m unittest tests.test_v4_response_composer
```

Global gates as usual.

## L12.7 Exit criteria

- owner correction affects future behavior;
- wrong lesson is superseded;
- regression candidate exists;
- no automatic self-modification occurs;
- next checkpoint is L13.

---

# L13 — Training Dataset and Fine-Tuning Prep

## L13.1 Purpose

Prepare future local model training without training or trusting a model yet.

## L13.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/contracts/v4/training_data.py` | yes | Dataset record, split, validation contracts. |
| `core/services/v4/training_dataset_exporter.py` | yes | Export verified lessons/provider labels/corrections to dataset records. |
| `tests/test_v4_training_dataset_exporter.py` | yes | Dataset validation/export/provenance tests. |

New files allowed total: **3**.

## L13.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/services/v4/feedback_learner.py` | Emit dataset candidates. |
| `core/services/v4/provider_teacher.py` | Mark provider-labeled examples as teacher-labeled, not owner-confirmed. |
| `core/services/v4/semantic_lesson_store.py` | Export active owner-confirmed lessons. |
| `PROJECT_STATUS.md` | Record evidence. |

## L13.4 Dataset schema

Dataset record must include:

```text
schema_version
record_version
record_id
created_at
source_type
source_id
input_text
context_summary
expected_intent
expected_meaning_summary
expected_policy_decision
expected_response_mode
risk_label
owner_confirmed
teacher_labeled
verification_status
excluded_reason optional
provenance
split train|dev|eval|holdout
```

## L13.4.1 Fine-tuning plan, model registry, and rollback metadata

The old Learning Brain roadmap mentioned LoRA/QLoRA planning, model registry, and rollback. L13 must preserve that planning as data/contracts only, not executable training.

`core/contracts/v4/training_data.py` may include lightweight records for:

```text
schema_version
record_version
training_plan_id
training_method_candidate none|lora|qlora|classifier|adapter
base_model_reference optional
dataset_version
eval_split_reference
minimum_eval_threshold
model_registry_record optional
rollback_plan_reference optional
owner_approval_required true
status draft|blocked|approved_for_experiment|rejected
```

No training script, model download, or production routing is allowed in L13.

## L13.5 Forbidden work

- No model training.
- No LoRA scripts unless owner explicitly asks.
- No model registry yet.
- No production routing to local model.

## L13.6 Tests

Focused:

```bash
python -m unittest tests.test_v4_training_dataset_exporter
python -m unittest tests.test_v4_feedback_learner
python -m unittest tests.test_v4_provider_teacher
python -m unittest tests.test_v4_semantic_lesson_store
```

Global gates as usual.

## L13.7 Exit criteria

- valid dataset export exists;
- bad/uncertain samples are excluded or flagged;
- eval split exists before local model trust;
- next checkpoint is L14.

---

# L14 — Local Model / Adapter Integration

## L14.1 Purpose

Add replaceable local model adapter path for known semantic tasks, without making it authority.

## L14.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/local_semantic_model.py` | yes | Local classifier/parser adapter seam and fake/test implementation. |
| `core/services/v4/semantic_model_router.py` | yes | Confidence routing between lessons, local model, provider, clarification. |
| `tests/test_v4_semantic_model_router.py` | yes | Routing, confidence, fallback, provider comparison tests. |

New files allowed total: **3**.

## L14.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `core/contracts/v4/training_data.py` | Add model evaluation reference if needed. |
| `core/services/v4/provider_teacher.py` | Compare provider result with local model result where configured. |
| `core/services/v4/semantic_intake.py` | Use semantic model router, not direct local model call. |
| `core/services/v4/intelligence_policy.py` | Treat local model suggestion as suggestion only. |
| `PROJECT_STATUS.md` | Record evidence. |

## L14.4 Routing order

Semantic model router must use:

```text
1. strong owner-confirmed semantic lesson
2. eval-approved local model when confidence high
3. provider teacher when configured
4. clarification / honest limitation
5. degraded deterministic fallback only for routing, never owner-ready truth
```

Any persisted routing trace, model comparison result, or model evaluation reference must include `schema_version`, provenance, and rollback reference when applicable.

## L14.5 Local model requirement

Initial implementation may use a fake deterministic local model for tests.

Production local model is disabled until:

- dataset exists;
- eval suite exists;
- owner approves model integration;
- model meets threshold;
- rollback path exists.

## L14.5.1 Real model enablement gate

A real local model may not be enabled until all of the following exist:

```text
dataset version
eval suite and holdout split
model registry record
rollback plan
owner approval
passing comparison against lesson/provider/clarification baselines
```

If any item is missing, L14 must keep the model path fake/disabled and report the blocker honestly.

## L14.6 Tests

Focused:

```bash
python -m unittest tests.test_v4_semantic_model_router
python -m unittest tests.test_v4_provider_teacher
python -m unittest tests.test_v4_semantic_intake
python -m unittest tests.test_v4_intelligence_policy
```

Global gates as usual.

## L14.7 Exit criteria

- local model seam exists;
- router is confidence-based;
- local model cannot bypass policy;
- provider remains fallback/teacher;
- next checkpoint is L15.

---

# L15 — Eval and Certification Hardening

## L15.1 Purpose

Prove Learning Brain is not fake intelligence and that owner-ready claims are evidence-backed.

## L15.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `scripts/learning_brain_eval_suite.py` | yes | Learning Brain focused eval suite. |
| `tests/test_v4_learning_brain_certification.py` | yes | Certification guard tests against hardcoded intelligence and unsafe authority. |

New files allowed total: **2**.

## L15.3 Existing files allowed to edit

| File | Required change |
|---|---|
| `scripts/v4_eval_suite.py` | Add/route Learning Brain eval cases if appropriate. |
| `scripts/v5_eval_suite.py` | Add owner-shell integration checks if appropriate. |
| `core/services/v4/response_composer.py` | Only if eval reveals renderer leak. |
| `core/services/v4/semantic_intake.py` | Only if eval reveals routing bug. |
| `PROJECT_STATUS.md` | Record certification evidence and next owner action. |
| `README.md` | Mention how to run learning brain eval. |

## L15.4 Required eval groups

The eval suite must prove:

1. composer contains no assistant knowledge source;
2. capability answers come from registry/health;
3. identity answers come from state;
4. status answers come from status aggregator/evidence;
5. provider is used only for semantic interpretation/draft/teacher;
6. provider cannot claim project truth;
7. policy overrides provider/memory/local model;
8. vector lesson retrieval works by meaning;
9. low confidence retrieval does not force answer;
10. owner correction changes future behavior;
11. RAG excludes or marks stale evidence;
12. graph explains dependencies/blockers;
13. risky execution remains approval-gated;
14. dataset export preserves provenance;
15. deterministic fallback is degraded routing only;
16. no release/owner-ready claim without evidence;
17. anti-hardcode guard catches fixed Python-owned assistant knowledge;
18. new Learning Brain records include `schema_version` and migration metadata where needed;
19. every checkpoint since A2 includes owner-visible proof.

## L15.5 Required commands

```bash
python scripts/learning_brain_eval_suite.py
python -m unittest tests.test_v4_learning_brain_certification
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

## L15.6 Exit criteria

L15 is complete only when:

- Learning Brain eval passes;
- full suite passes;
- v4/v5 evals pass;
- replay gate passes;
- no hardcoded owner-facing knowledge source remains;
- owner manual acceptance is still separate and not auto-claimed;
- `PROJECT_STATUS.md` says next action is O1 owner-visible acceptance demo.

---

# O1 — Owner-Visible Acceptance Demo

## O1.1 Purpose

Show the owner visible behavior, not just backend architecture.

This is where the owner can finally see what changed.

## O1.2 New files allowed

New files allowed total: **0** unless owner explicitly asks for a transcript file.

## O1.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `main.py` | Only if shell routing is broken. |
| `core/services/v4/text_cli.py` | Only for owner-readable output formatting. |
| `core/services/v5/*` shell/view files | Only if display formatting is broken. |
| `PROJECT_STATUS.md` | Record owner manual result. |

## O1.4 Required demo commands

The agent must demonstrate these commands:

```bash
python main.py
# then in shell:
who are you
what is your status
what can you do
what did you learn from my correction?
inspect memory
plan: make repo easier to understand
```

Also direct commands:

```bash
python main.py v4 "who are you"
python main.py v4 "what is your status"
python main.py v4 "what can you do"
python main.py v5 status
```

## O1.5 Required visible answer properties

Answers must show:

- identity from state;
- status from status/evidence;
- capability from registry;
- lesson influence where applicable;
- provider configured/unconfigured honestly;
- uncertainty where evidence is insufficient;
- no fake release/owner-ready claim.

## O1.6 Exit criteria

O1 is complete only when the owner manually accepts the experience or gives specific corrections.

If owner rejects it, create no new roadmap. Record the rejection in `PROJECT_STATUS.md` and continue with a targeted fix card inside this roadmap.

Owner note (2026-06-12): O1 technical Learning Brain demo reviewed as close/acceptable for evidence path. Owner rejected chatbot-style shell UX that depends on greeting/name/remember phrase tables. Owner explicitly chose Stage 2A Memory Organization System before daily-use acceptance or release.

---

# S2-M0 — Memory OS Roadmap Amendment + Reflex Purity Gate

## S2-M0.1 Purpose

Governance-only checkpoint. Record owner decision, inspect reflex purity gaps, and amend this roadmap with exact Stage 2A checkpoints and file budgets. **No Memory OS runtime implementation.**

## S2-M0.2 New files allowed

New files allowed total: **0**

## S2-M0.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Add Stage 2A subsection, file budgets, active path update |
| `PROJECT_STATUS.md` | Record owner decision, S2-M0 proof, next checkpoint S2-M1 |

## S2-M0.4 Forbidden actions

- implement Memory OS runtime
- change `semantic_intake.py`, `baseline_intent_resolver.py`, or other source behavior
- add greeting/identity/remember phrase examples or tables
- mark owner release accepted or create `v5.0.0` tag
- start S2-M1 code

## S2-M0.5 Required verification

- reflex source inspection report (10 owner purity smokes)
- full unittest, v4 eval, v5 eval, replay gate, Learning Brain eval
- working tree clean after commit

## S2-M0.6 Exit criteria

- roadmap amended with Stage 2A checkpoints and exact file budgets
- `PROJECT_STATUS.md` updated with owner decision and reflex purity gaps
- no source/test files changed
- owner acceptance and tag remain blocked

---

# Stage 2A — Memory Organization System / Blank-Brain Learning Substrate

## Stage 2A.1 Purpose

Replace chatbot-style preloaded natural-language understanding with a blank-but-functional learning brain where meaning comes from memory, owner teaching, evidence, corrections, repetition, and provenance — not from hello/hi/namaste/risk/identity keyword blocks.

Mechanism is allowed. Preloaded meaning is not allowed.

## Stage 2A.2 Core principles (mandatory)

1. No preloaded natural-language meaning.
2. No regex/keyword table as intelligence.
3. No hello/hi/namaste/ramram examples added as shortcuts.
4. Baseline reflex may only: record input; classify safety/risk at structural level; ask clarification; create pending teaching/memory candidate; preserve provenance; require approval for risky actions.
5. All learned meaning must come from: owner-confirmed memory; semantic lesson; evidence/source; registry/state; provider teacher as advisory only; local model suggestion only after gates.
6. Every memory record must include: `schema_version`, `record_version`, `memory_id`, `memory_type`, `source_event_id`, `owner_confirmation_status`, `confidence`, `use_policy`, `provenance`.
7. Memory lifecycle: observe → candidate → confirm/reject → store → link → generalize → retrieve → apply.
8. Unconfirmed memory cannot become truth.
9. Baseline-intent labels must be visible as unlearned/reflex-only when surfaced.
10. Identity/status/capability still come from approved state/registry/status evidence, not memory guess.
11. Sensitive social/cultural categories must not be inferred; only owner-taught context-bound norms may be stored.
12. Risk knowledge must be learned/evidence-backed except hard approval boundaries for runtime/file mutation.

## Stage 2A.3 Entry condition

Do not start S2-M1 until:

- L15 complete;
- PRE-O1-FIX complete;
- S2-M0 committed;
- owner decision recorded in `PROJECT_STATUS.md`.

## Stage 2A.4 Stop condition

Stop and report conflict if:

- documentation and repository evidence disagree on checkpoint order or file budgets;
- an agent creates files outside the active checkpoint budget;
- unconfirmed memory is used as runtime truth;
- phrase-table intelligence is reintroduced as owner-facing knowledge.

---

# S2-M1 — Memory Taxonomy and Blank-Brain Contracts

## S2-M1.1 Purpose

Define unified memory record contracts and interpretation source metadata. No runtime behavior change except tests.

## S2-M1.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2A section
- `core/contracts/v4/learning.py`
- `core/services/v4/memory_types.py`

## S2-M1.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/contracts/v4/memory_organization.py` | yes | Memory OS record contracts, lifecycle enums, provenance fields |
| `tests/test_v4_memory_organization_contracts.py` | yes | Contract validation tests |

New files allowed total: **2**

## S2-M1.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2-M1.5 Forbidden actions

- runtime routing changes
- greeting/name/remember phrase tables
- memory store persistence beyond contract tests

## S2-M1.6 Required tests

- `python -m unittest tests.test_v4_memory_organization_contracts`
- full unittest discover
- Learning Brain eval suite

## S2-M1.7 Exit criteria

- contracts include all mandatory memory fields
- schema_version + provenance enforced in tests
- `PROJECT_STATUS.md` updated; next allowed: S2-M2

---

# S2-M2 — Observation and Teaching Candidate Store

## S2-M2.1 Purpose

Store raw interaction observations and owner teaching candidates without treating them as truth.

## S2-M2.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2A section
- `core/contracts/v4/memory_organization.py`
- `core/services/v4/feedback_learner.py` (reference only)

## S2-M2.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/memory_observation_store.py` | yes | Observe/record candidates with provenance |
| `tests/test_v4_memory_observation_store.py` | yes | Store behavior tests |

New files allowed total: **2**

## S2-M2.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2-M2.5 Forbidden actions

- promote candidates to truth without confirmation gate
- regex extraction of owner meaning
- phrase-table classification

## S2-M2.6 Required tests

- `python -m unittest tests.test_v4_memory_observation_store`
- full unittest discover

## S2-M2.7 Exit criteria

- observations persist with `owner_confirmation_status=pending`
- unconfirmed records cannot influence behavior
- next allowed: S2-M3

---

# S2-M3 — Memory Confirmation and Promotion Gate

## S2-M3.1 Purpose

Confirm/reject/supersede memory candidates; only confirmed records can influence behavior.

## S2-M3.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2A section
- `core/contracts/v4/memory_organization.py`
- `core/services/v4/memory_observation_store.py`

## S2-M3.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/memory_confirmation_service.py` | yes | Confirm/reject/supersede gate |
| `tests/test_v4_memory_confirmation_service.py` | yes | Gate tests |

New files allowed total: **2**

## S2-M3.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2-M3.5 Forbidden actions

- auto-confirm without owner action
- use rejected/superseded memory as truth

## S2-M3.6 Required tests

- `python -m unittest tests.test_v4_memory_confirmation_service`
- full unittest discover

## S2-M3.7 Exit criteria

- confirmed vs pending vs rejected visible in tests
- next allowed: S2-M4

---

# S2-M4 — Pattern Builder / Generalization Engine

## S2-M4.1 Purpose

Build patterns only from repeated owner-confirmed examples; no phrase-table intelligence.

## S2-M4.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2A section
- `core/contracts/v4/memory_organization.py`
- `core/services/v4/memory_confirmation_service.py`
- `core/services/v4/semantic_lesson_store.py` (reference only)

## S2-M4.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/memory_pattern_builder.py` | yes | Generalize from confirmed memory only |
| `tests/test_v4_memory_pattern_builder.py` | yes | Pattern builder tests |

New files allowed total: **2**

## S2-M4.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2-M4.5 Forbidden actions

- seed greeting/name/cultural phrase patterns
- treat unconfirmed observations as patterns

## S2-M4.6 Required tests

- `python -m unittest tests.test_v4_memory_pattern_builder`
- full unittest discover

## S2-M4.7 Exit criteria

- patterns require owner-confirmed source records
- next allowed: S2-M5

---

# S2-M5 — Reflex Purity and Semantic Intake Demotion

## S2-M5.1 Purpose

Demote baseline keyword/heuristic meanings to unlearned/reflex-only; route hello/name/remember/knowledge inputs to unknown or pending teaching unless backed by memory/evidence/registry/state.

## S2-M5.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2A section
- `core/services/v4/baseline_intent_resolver.py`
- `core/services/v4/semantic_intake.py`
- `core/services/v4/goal_intake_analyzer.py`
- `core/services/v4/response_composer.py`
- Memory OS stores from S2-M2..M4

## S2-M5.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_reflex_purity.py` | yes | Blank-brain purity regression tests for 10 owner smokes |

New files allowed total: **1**

## S2-M5.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/baseline_intent_resolver.py` | Demote preloaded conversational meaning to reflex-only metadata |
| `core/services/v4/semantic_intake.py` | Route unlearned social/knowledge inputs to unknown/teaching candidate paths |
| `core/services/v4/goal_intake_analyzer.py` | Remove or gate casual_answer/greeting phrase-table preemption where authorized |
| `core/services/v4/response_composer.py` | Surface unlearned/reflex-only labels honestly |
| `tests/test_v4_semantic_intake.py` | Update expectations for demoted baseline routing |
| `tests/test_v4_text_cli.py` | Purity smoke expectations only |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2-M5.5 Forbidden actions

- add hello/hi/namaste/ramram/name/remember shortcut tables
- add regex memory extraction
- claim learned meaning without confirmed memory
- remove identity/status/capability evidence paths from approved state/registry/PROJECT_STATUS

## S2-M5.6 Required tests

- `python -m unittest tests.test_v4_reflex_purity`
- full unittest discover
- v4 eval suite
- Learning Brain eval suite
- 10 owner purity smokes documented in checkpoint proof

## S2-M5.7 Anti-hardcode review

Required yes — result must be recorded in `PROJECT_STATUS.md`.

## S2-M5.8 Exit criteria

- greeting/name/knowledge smokes no longer show preloaded meaning without memory/evidence
- identity/status/capability evidence paths preserved
- next allowed: S2-M6

---

# S2-M6 — Memory OS Owner-Visible Demo

## S2-M6.1 Purpose

Show that JARVIS does not know hello/identity/risk/social norms until taught; then show owner-confirmed teaching changes future behavior.

## S2-M6.2 New files allowed

New files allowed total: **0** unless owner explicitly asks for a transcript file.

## S2-M6.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `main.py` | Only if shell routing is broken |
| `core/services/v4/text_cli.py` | Owner-readable output formatting only |
| `core/services/v5/*` shell/view files | Display formatting only |
| `PROJECT_STATUS.md` | Record owner manual demo result |

## S2-M6.4 Required demo properties

- blank brain on first contact for social/knowledge inputs
- teaching candidate + confirmation visible
- confirmed memory changes later behavior
- no fake release/owner-ready claim
- identity/status/capability still from state/registry/evidence when queried explicitly

## S2-M6.5 Exit criteria

Stage 2A complete only when owner manually accepts Memory OS demo or gives specific corrections.

---

# S2B-M0 — Stage 2B Roadmap Amendment + Wiring Readiness Audit

## S2B-M0.1 Purpose

Governance-only checkpoint. Record Stage 2A technical acceptance as the Stage 2B dependency, audit Memory OS wiring readiness, and amend this roadmap with exact Stage 2B checkpoints and file budgets. **No Stage 2B runtime implementation.**

## S2B-M0.2 New files allowed

New files allowed total: **0**

## S2B-M0.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Add Stage 2B section, principles, checkpoints, test policy |
| `PROJECT_STATUS.md` | Record S2B-M0 proof, next checkpoint S2B-M1 |

## S2B-M0.4 Forbidden actions

- implement Stage 2B runtime wiring
- change source code or tests
- add phrase-table intelligence
- mark daily-use ready, owner release accepted, or `v5.0.0` tag

## S2B-M0.5 Required verification

- git clean tree; HEAD at Stage 2A acceptance commit or newer equivalent
- `PROJECT_STATUS.md` records Stage 2A technical acceptance
- wiring readiness audit recorded in checkpoint report
- targeted checks only (no full suite by default)

## S2B-M0.6 Exit criteria

- Stage 2B checkpoints S2B-M1..S2B-M6 authorized with exact file budgets
- Stage 2B test policy recorded
- `PROJECT_STATUS.md` updated; next allowed checkpoint: **S2B-M1**
- no source/test/runtime files changed

---

# Stage 2B — Daily Assistant Repair over Memory OS

## Stage 2B.1 Purpose

Make JARVIS gradually usable as a daily assistant by wiring the accepted Stage 2A Memory OS into shell behavior safely:

- runtime observation capture
- explicit teaching candidate creation
- owner confirmation/rejection flow
- confirmed memory retrieval/application
- learned response behavior
- daily assistant owner demo

Stage 2B preserves blank-brain discipline. It does not restore chatbot-style phrase-table intelligence.

## Stage 2B.2 Mandatory principles

1. Stage 2B may wire Memory OS into runtime only after Stage 2A technical acceptance.
2. Runtime observation capture must not create meaning.
3. Observation capture must not persist data unless explicit store path/base-dir is configured.
4. Teaching commands create `TeachingCandidate` only.
5. `TeachingCandidate` is not truth.
6. Confirmation must require explicit owner confirmation.
7. Confirmed `MemoryRecord` can influence behavior only through `use_policy`, confidence, provenance, and safety gates.
8. `PatternRecord` cannot answer by default.
9. Learned response behavior must cite memory/provenance.
10. Unknown/unlearned input remains `reflex_only` / `learned:false`.
11. Verified identity/capability/status routes remain state/registry/status-backed.
12. No new phrase tables.
13. No regex semantic understanding.
14. No provider/local model truth authority.
15. No release/tag/daily-use acceptance claim until owner demo passes.

## Stage 2B.3 Entry condition

Do not start S2B-M1 until:

- Stage 2A technical acceptance recorded in `PROJECT_STATUS.md`;
- S2B-M0 committed;
- working tree clean.

## Stage 2B.4 Stop condition

Stop and report conflict if:

- an agent wires unconfirmed memory or candidates into shell answers;
- phrase-table intelligence or regex NL understanding is reintroduced;
- observation capture writes hidden runtime files without explicit configured path;
- provider/local model output is treated as memory truth;
- daily-use or release acceptance is claimed before S2B-M6 owner demo passes.

## Stage 2B.5 Wiring readiness audit (repository evidence)

| Surface | Current state | Stage 2B attach point |
|---|---|---|
| `core/services/v4/text_cli.py` | v4 shell entry; `_run_v4_pipeline` orchestrates bridge + render | Primary observation bridge after `bridge.bridge()` returns |
| `core/services/v4/runtime_bridge.py` | planning/policy bridge; no Memory OS imports | Optional secondary hook post-planning if observation needs intake metadata |
| `core/services/v4/semantic_intake.py` | blank-brain reflex demotion; no Memory OS store | Teaching command routing + confirmed memory lookup (S2B-M2..M5) |
| `core/services/v4/response_composer.py` | renders reflex limitation; cites state/registry/status | Learned memory/pattern rendering with provenance (S2B-M4..M5) |
| Memory OS services | exist; not imported by shell | injected via optional constructor/config seam only |

Safe write rule: reuse `MemoryObservationStore` in-memory default; call `flush()` only when `jsonl_path` is explicitly configured through checkpoint-authorized CLI/config path. No hidden runtime data writes.

---

# S2B-M1 — Runtime Observation Capture Bridge

## S2B-M1.1 Purpose

Wire shell/v4 intake to record observations without creating meaning or persistent writes by default.

## S2B-M1.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2B section
- `core/services/v4/text_cli.py`
- `core/services/v4/text_interface.py`
- `core/services/v4/runtime_bridge.py`
- `core/services/v4/semantic_intake.py` (reference only)
- `core/services/v4/memory_observation_store.py`
- `core/contracts/v4/memory_organization.py`

## S2B-M1.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_runtime_observation_capture.py` | yes | Observation bridge tests: in-memory default, no auto-persist, no shell answer from memory |

New files allowed total: **1**

## S2B-M1.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | Inject optional observation store; record observation after bridge returns |
| `core/services/v4/semantic_intake.py` | Only if needed for observation metadata passthrough; no teaching/confirmation |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2B-M1.5 Forbidden actions

- teaching candidate creation unless explicit command (deferred to S2B-M2)
- confirmation or pattern application
- shell answer from memory
- auto `flush()` without explicit configured store path
- phrase-table intelligence

## S2B-M1.6 Required targeted tests

```bash
python -m unittest tests.test_v4_runtime_observation_capture
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v4_reflex_purity
python scripts/learning_brain_eval_suite.py
```

Full suite trigger: only if files outside this checkpoint's allowed edit set are changed, targeted tests fail with suspected regression, or owner explicitly requests full gate.

## S2B-M1.7 Owner-visible proof

- `python main.py v4 "hello jarvis"` still shows unlearned reflex-only output
- debug/inspection can show observation recorded in-memory when bridge enabled
- no new greeting/name answers from observation capture

## S2B-M1.8 PROJECT_STATUS update requirement

Record files changed, targeted test results, observation bridge behavior, blockers, next checkpoint S2B-M2.

## S2B-M1.9 Stop conditions

Stop if observation capture creates meaning, persists without configured path, or changes reflex-only shell answers.

## S2B-M1.10 Exit criteria

- observations recorded in-memory after v4 shell turns when bridge enabled
- no persistent writes by default
- no memory-influenced answers
- next allowed: S2B-M2

---

# S2B-M2 — Explicit Teaching Candidate Command Surface

## S2B-M2.1 Purpose

Owner can explicitly create pending `TeachingCandidate` from shell/intake. Candidate remains inactive.

## S2B-M2.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2B section
- `core/services/v4/text_cli.py`
- `core/services/v4/semantic_intake.py`
- `core/services/v4/response_composer.py`
- `core/services/v4/memory_observation_store.py`
- `core/contracts/v4/memory_organization.py`

## S2B-M2.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_teaching_candidate_surface.py` | yes | Explicit command surface tests; candidate not active memory |

New files allowed total: **1**

## S2B-M2.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | Optional explicit command flags/prefix routing to candidate creation |
| `core/services/v4/semantic_intake.py` | Structural explicit-command detection only; no NL phrase tables |
| `core/services/v4/response_composer.py` | Render pending-candidate status only from supplied facts |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2B-M2.5 Forbidden actions

- auto memory truth from natural language paraphrase
- phrase examples as intelligence (`hello`, `remember my name`, etc.)
- `may_answer` from candidate
- confirmation (deferred to S2B-M3)

## S2B-M2.6 Required targeted tests

```bash
python -m unittest tests.test_v4_teaching_candidate_surface
python -m unittest tests.test_v4_runtime_observation_capture
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v4_reflex_purity
python scripts/learning_brain_eval_suite.py
```

Full suite trigger: same Stage 2B policy (see Stage 2B.6).

## S2B-M2.7 Owner-visible proof

- explicit `teach:` / `correction:` / `remember:` style commands create pending candidate IDs
- normal unlearned inputs still reflex-only
- candidate status visible; no learned answer yet

## S2B-M2.8 PROJECT_STATUS update requirement

Record command surface, candidate creation proof, anti-hardcode review, next checkpoint S2B-M3.

## S2B-M2.9 Stop conditions

Stop if natural-language paraphrase auto-creates candidates or phrase-table shortcuts appear.

## S2B-M2.10 Exit criteria

- explicit commands create pending candidates only
- candidates cannot answer
- next allowed: S2B-M3

---

# S2B-M3 — Owner Confirmation / Rejection Command Surface

## S2B-M3.1 Purpose

Owner can explicitly confirm/reject pending candidates through `MemoryConfirmationService`.

## S2B-M3.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2B section
- `core/services/v4/text_cli.py`
- `core/services/v4/response_composer.py`
- `core/services/v4/memory_confirmation_service.py`
- `core/services/v4/memory_observation_store.py`
- `core/contracts/v4/memory_organization.py`

## S2B-M3.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_memory_confirmation_surface.py` | yes | Confirm/reject command surface; no auto-confirm |

New files allowed total: **1**

## S2B-M3.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | Explicit confirm/reject command routing |
| `core/services/v4/response_composer.py` | Render confirmation/rejection status from supplied service facts |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2B-M3.5 Forbidden actions

- auto-confirm
- pattern application
- shell learned answers from confirmed memory (deferred to S2B-M4)
- release/daily-use claim

## S2B-M3.6 Required targeted tests

```bash
python -m unittest tests.test_v4_memory_confirmation_surface
python -m unittest tests.test_v4_teaching_candidate_surface
python -m unittest tests.test_v4_memory_confirmation_service
python -m unittest tests.test_v4_text_cli
python scripts/learning_brain_eval_suite.py
```

## S2B-M3.7 Owner-visible proof

- owner can confirm or reject a pending candidate by explicit command
- confirmed memory exists in service but does not yet change casual shell answers until S2B-M4

## S2B-M3.8 PROJECT_STATUS update requirement

Record confirm/reject commands, service promotion proof, next checkpoint S2B-M4.

## S2B-M3.9 Stop conditions

Stop if confirmation happens without explicit owner command or rejected candidates influence behavior.

## S2B-M3.10 Exit criteria

- explicit confirm/reject works through shell
- no auto-confirm
- no pattern/shell answer wiring yet
- next allowed: S2B-M4

---

# S2B-M4 — Confirmed Memory Retrieval and Application Gate

## S2B-M4.1 Purpose

Allow confirmed `MemoryRecord` to influence shell responses only when `use_policy`/confidence/provenance allow.

## S2B-M4.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2B section
- `core/services/v4/semantic_intake.py`
- `core/services/v4/response_composer.py`
- `core/services/v4/memory_confirmation_service.py`
- `core/contracts/v4/memory_organization.py`
- `core/services/v4/baseline_intent_resolver.py` (reference only)

## S2B-M4.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_confirmed_memory_application.py` | yes | Confirmed-memory gate tests; provenance visible; no unconfirmed use |

New files allowed total: **1**

## S2B-M4.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/semantic_intake.py` | Lookup confirmed memories through confirmation service gate only |
| `core/services/v4/response_composer.py` | Render learned answers with memory/provenance/confidence citations |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2B-M4.5 Forbidden actions

- unconfirmed/candidate memory use
- pattern answer by default (deferred to S2B-M5)
- provider/local model authority over memory truth
- phrase-table fallback answers

## S2B-M4.6 Required targeted tests

```bash
python -m unittest tests.test_v4_confirmed_memory_application
python -m unittest tests.test_v4_memory_confirmation_surface
python -m unittest tests.test_v4_reflex_purity
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v4_response_composer
python scripts/learning_brain_eval_suite.py
```

## S2B-M4.7 Owner-visible proof

- after explicit teach + confirm flow, later matching input shows learned response with memory citation
- unlearned inputs without confirmed memory remain reflex-only
- identity/status/capability still cite state/registry/status evidence

## S2B-M4.8 PROJECT_STATUS update requirement

Record memory application gate behavior, anti-hardcode review, next checkpoint S2B-M5.

## S2B-M4.9 Stop conditions

Stop if candidates, observations, provider output, or patterns answer without confirmed memory gate.

## S2B-M4.10 Exit criteria

- confirmed memory can influence answers only through gate
- provenance and confidence visible
- next allowed: S2B-M5

---

# S2B-M5 — Learned Pattern Suggestion Gate

## S2B-M5.1 Purpose

Allow `PatternRecord` to suggest/route only when confirmed pattern policy allows; no default answer.

## S2B-M5.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2B section
- `core/services/v4/semantic_intake.py`
- `core/services/v4/response_composer.py`
- `core/services/v4/memory_pattern_builder.py`
- `core/services/v4/memory_confirmation_service.py`
- `core/contracts/v4/memory_organization.py`

## S2B-M5.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_pattern_application_gate.py` | yes | Pattern suggest/route gate; no default may_answer |

New files allowed total: **1**

## S2B-M5.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/semantic_intake.py` | Pattern lookup/routing gate only; no phrase-table matching |
| `core/services/v4/response_composer.py` | Render pattern suggestions with provenance; not default answers |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2B-M5.5 Forbidden actions

- pattern `may_answer` unless owner-confirmed and source memories answerable
- phrase-table fallback
- bypass of S2B-M4 memory gate

## S2B-M5.6 Required targeted tests

```bash
python -m unittest tests.test_v4_pattern_application_gate
python -m unittest tests.test_v4_confirmed_memory_application
python -m unittest tests.test_v4_memory_pattern_builder
python -m unittest tests.test_v4_reflex_purity
python scripts/learning_brain_eval_suite.py
```

## S2B-M5.7 Owner-visible proof

- patterns may suggest/route with visible provenance
- patterns do not answer by default
- confirmed memory remains primary answer path

## S2B-M5.8 PROJECT_STATUS update requirement

Record pattern gate behavior, next checkpoint S2B-M6.

## S2B-M5.9 Stop conditions

Stop if patterns answer by default or substitute for unconfirmed memory.

## S2B-M5.10 Exit criteria

- pattern gate enforced
- next allowed: S2B-M6

---

# S2B-M6 — Daily Assistant Owner-Visible Demo

## S2B-M6.1 Purpose

Show end-to-end learning:

```text
unknown input -> observation -> teaching candidate -> owner confirmation -> confirmed memory -> later response influenced by confirmed memory
```

No code changes in this checkpoint unless shell routing is broken and only then with owner approval to amend this card.

## S2B-M6.2 New files allowed

New files allowed total: **0**

## S2B-M6.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `PROJECT_STATUS.md` | Record owner demo result only |

## S2B-M6.4 Forbidden actions

- code changes (default)
- tag `v5.0.0`
- release or daily-use acceptance claim without owner manual pass

## S2B-M6.5 Required demo properties

- blank brain on first contact for unlearned social/knowledge inputs
- observation + teaching candidate + confirmation visible
- confirmed memory changes later behavior with provenance
- identity/status/capability still from state/registry/status evidence
- no phrase-table intelligence restored

## S2B-M6.6 Required targeted tests (pre-demo verification)

```bash
python -m unittest tests.test_v4_runtime_observation_capture
python -m unittest tests.test_v4_teaching_candidate_surface
python -m unittest tests.test_v4_memory_confirmation_surface
python -m unittest tests.test_v4_confirmed_memory_application
python -m unittest tests.test_v4_pattern_application_gate
python -m unittest tests.test_v4_text_cli
python -m unittest tests.test_v4_reflex_purity
python -m unittest tests.test_v4_identity_status_state
python scripts/learning_brain_eval_suite.py
```

Full suite: run only if owner requests before Stage 2B acceptance.

Owner smokes:

```bash
python main.py v4 "hello jarvis"
python main.py v4 "tum kya kar sakte ho"
python main.py v4 "what is your status"
```

## S2B-M6.7 Exit criteria

Stage 2B complete only when owner manually accepts daily assistant demo or gives specific corrections. Until then: owner release acceptance pending; `v5.0.0` tag blocked.

---

# S2C-M0 — Stage 2C Roadmap Amendment + Memory OS Completion Architecture Audit

## S2C-M0.1 Purpose

Governance-only checkpoint. Stage 2B is technically complete; daily-use memory is explicitly **NOT accepted**. Amend this roadmap with Stage 2C checkpoints that map the S2B-M6 Memory OS Completion Gap Ledger to exact file budgets. Record a repository architecture audit. **No Stage 2C runtime implementation.**

## S2C-M0.2 New files allowed

New files allowed total: **0**

## S2C-M0.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Add Stage 2C section, principles, checkpoints S2C-M1..S2C-M9, test policy |
| `PROJECT_STATUS.md` | Record S2C-M0 proof, gap-to-checkpoint mapping, architecture audit summary, next checkpoint S2C-M1 |

## S2C-M0.4 Forbidden actions

- implement Stage 2C runtime wiring
- change source code or tests
- mark daily-use memory accepted, owner release accepted, or `v5.0.0` tag
- create Stage 2C source files in this checkpoint

## S2C-M0.5 Required verification

- git clean tree; HEAD at S2B-M6 commit `e06768b` or newer equivalent
- `PROJECT_STATUS.md` records S2B-M6 complete and daily-use memory NOT accepted
- no conflicting Stage 2C checkpoints already present
- architecture audit recorded in checkpoint report
- targeted checks only (no full suite by default)

## S2C-M0.6 Exit criteria

- Stage 2C checkpoints S2C-M1..S2C-M9 authorized with exact file budgets
- Stage 2C test policy recorded
- Memory OS Completion Gap Ledger mapped to Stage 2C checkpoints in `PROJECT_STATUS.md`
- `PROJECT_STATUS.md` updated; next allowed checkpoint: **S2C-M1**
- no source/test/runtime files changed

---

# Stage 2C — Daily Memory Use Wiring

## Stage 2C.1 Purpose

Turn the Stage 2B Memory OS skeleton into daily-use memory behavior while preserving blank-brain discipline and owner-controlled truth.

Stage 2C completes the S2B-M6 gap ledger:

- safe owner-approved persistence
- explicit recall
- deterministic retrieval index
- normal-query gated recall
- correction loop
- conflict/supersession
- working memory
- memory management/audit
- daily memory owner demo

## Stage 2C.2 Dependencies

Do not start S2C-M1 until:

- Stage 2A technical acceptance recorded in `PROJECT_STATUS.md`;
- Stage 2B S2B-M1..S2B-M6 complete;
- S2C-M0 committed;
- working tree clean.

Stage 2C depends on:

- accepted Stage 2A technical Memory OS substrate;
- completed Stage 2B technical memory chain (teach/confirm/reject + application gates);
- S2B-M6 Memory OS Completion Gap Ledger.

## Stage 2C.3 Mandatory principles

1. No hidden persistence.
2. Owner-approved persistence only.
3. No phrase-table intelligence.
4. No regex natural-language understanding.
5. No provider/local model truth authority.
6. No unconfirmed/candidate memory use as truth.
7. No rejected/superseded/expired/archived memory use.
8. Every memory recall must cite `memory_id`, provenance, confidence, and `use_policy`.
9. Normal query memory use must pass a relevance gate and Memory OS authority gate.
10. Corrections create candidates, not truth.
11. Conflicts must be owner-visible.
12. Working memory must be separate from long-term memory.
13. Memory management must be owner-visible and auditable.
14. Embeddings/RAG/vector/graph retrieval are **forbidden in Stage 2C** unless a later roadmap checkpoint explicitly authorizes them.
15. Daily-use memory acceptance remains blocked until S2C-M9 owner demo passes and owner explicitly chooses acceptance.

## Stage 2C.4 Stop condition

Stop and report conflict if:

- an agent wires unconfirmed/candidate memory into normal shell answers;
- phrase-table intelligence or regex NL understanding is reintroduced for memory recall;
- hidden runtime persistence is added without explicit owner path;
- provider/local model output is treated as memory truth;
- embeddings/vector/graph/RAG retrieval is used in Stage 2C without later authorization;
- daily-use memory or release acceptance is claimed before S2C-M9 owner demo passes.

## Stage 2C.5 Wiring readiness audit (repository evidence at S2C-M0)

| Gap | Existing repo evidence | Missing capability | Checkpoint |
|---|---|---|---|
| Safe persistent store | `MemoryObservationStore` / `MemoryConfirmationService` / `MemoryPatternBuilder` support optional `jsonl_path`, `flush()`, `load()`; teach/confirm/reject flush when path injected; `configure_pipeline_observation_store()` exists | No owner CLI/config seam for Memory OS store path; `load()` not invoked on store init; observation and confirmation stores use separate paths; no coordinated reload across processes | S2C-M1 |
| Explicit recall command | `memory teach` / `memory confirm` / `memory reject`; `MemoryConfirmationService.list_memories()` / `get_memory()` | No `memory recall` command surface; no owner list/read renderer with provenance fields | S2C-M2 |
| Retrieval index | S2B-M4 `build_confirmed_memory_application()` accepts explicit `MemoryRecord`; `memory_reasoning.py` plans recall for bridge only | No deterministic confirmed-memory retrieval/index service over Memory OS records | S2C-M3 |
| Normal query recall | Blank-brain shell; application gates exist but are explicit-record only | No attach point wiring query → index → gate → renderer in `semantic_intake.py` / `text_cli.py` | S2C-M4 |
| Correction loop | Teaching candidate + confirmation flow | No `memory correct` command; no correction candidate linked to existing memory | S2C-M5 |
| Conflict/supersession | `MemoryConfirmationService.supersede_memory()` API; supersession fields on `MemoryRecord` | No owner CLI supersede/conflict flow; no owner-visible conflict rendering | S2C-M6 |
| Working memory | Long-term Memory OS contracts only | No session-scoped working memory service | S2C-M7 |
| Memory management | Reject command only | No inspect/list/export/audit/archive owner commands or management service | S2C-M8 |
| Daily memory demo | S2B-M6 proved teach/confirm/gates in same session only | No persistence-survives-restart, recall, normal-query use, correction/supersession, or audit demo | S2C-M9 |

Safe write rule (unchanged): in-memory default; `flush()` only when owner explicitly configures path through checkpoint-authorized CLI/config seam. No hidden runtime data writes.

---

# S2C-M1 — Safe Persistent Memory Store Config

## S2C-M1.1 Purpose

Add owner-approved persistent memory store configuration so observations, candidates, and confirmed memories can survive process restarts **only when explicitly configured**.

## S2C-M1.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- this Stage 2C section
- `core/services/v4/text_cli.py`
- `core/services/v4/memory_observation_store.py`
- `core/services/v4/memory_confirmation_service.py`
- `core/contracts/v4/memory_organization.py`
- S2B memory surface tests (reference)

## S2C-M1.3 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_memory_persistence_config.py` | yes | Explicit path persists; no path writes nothing; reload restores state; no answer behavior change |

New files allowed total: **1**

## S2C-M1.4 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | Owner-explicit Memory OS store path CLI/config seam; coordinated store wiring for teach/confirm/reject/pipeline |
| `core/services/v4/memory_observation_store.py` | Only if existing explicit persistence API is insufficient (e.g. safe reload on init) |
| `core/services/v4/memory_confirmation_service.py` | Only if confirmed memories cannot be explicitly persisted/reloaded safely with observation store |
| `PROJECT_STATUS.md` | Checkpoint proof only |

New source files: **0** unless audit during implementation proves existing stores cannot safely persist confirmed memories together; if required, stop and request roadmap amendment.

## S2C-M1.5 Forbidden actions

- hidden writes
- default persistence
- auto-flush without explicit path
- storing secrets/API keys
- provider/local model memory authority
- release/tag claim
- normal-query memory recall (deferred to S2C-M4)

## S2C-M1.6 Required targeted tests

```bash
python -m unittest tests.test_v4_memory_persistence_config
python -m unittest tests.test_v4_teaching_candidate_surface
python -m unittest tests.test_v4_memory_confirmation_surface
python -m unittest tests.test_v4_runtime_observation_capture
python -m unittest tests.test_v4_text_cli
python scripts/learning_brain_eval_suite.py
```

## S2C-M1.7 Owner-visible proof

- one-shot teach/confirm can survive restart **only** with explicit owner path
- no path means `candidate_not_found` across processes remains expected
- no change to blank-brain normal shell answers

## S2C-M1.8 Exit criteria

- explicit owner path persists and reloads observation/candidate/confirmed memory safely
- no path → no writes
- next allowed: **S2C-M2**

---

# S2C-M2 — Explicit Memory Recall Command Surface

## S2C-M2.1 Purpose

Add strict owner command to list/read confirmed memories. Explicit recall only — **not** normal query auto-recall.

Command examples:

- `memory recall --id <memory_id>`
- `memory recall --list`
- `memory recall --type <memory_type>`

## S2C-M2.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_memory_recall_command.py` | yes | List/read confirmed memory with provenance fields |

New files allowed total: **1**

## S2C-M2.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | `memory recall` command parse/execute |
| `core/services/v4/response_composer.py` | Recall list/read renderer with memory_id/provenance/confidence/use_policy |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2C-M2.4 Forbidden actions

- normal query recall (deferred to S2C-M4)
- phrase-table recall
- unconfirmed candidate recall as truth
- hidden persistence
- raw private content exposure by default
- memory application without use_policy/provenance

## S2C-M2.5 Required targeted tests

```bash
python -m unittest tests.test_v4_memory_recall_command
python -m unittest tests.test_v4_memory_confirmation_surface
python -m unittest tests.test_v4_text_cli
python scripts/learning_brain_eval_suite.py
```

## S2C-M2.6 Owner-visible proof

- `memory recall --list` shows confirmed memories with provenance fields
- candidates not listed as confirmed truth
- normal shell behavior unchanged

## S2C-M2.7 Exit criteria

- explicit recall command works
- next allowed: **S2C-M3**

---

# S2C-M3 — Confirmed Memory Retrieval Index

## S2C-M3.1 Purpose

Add deterministic retrieval/index service over confirmed memories. **Not** embeddings/RAG/vector/graph. Uses metadata, memory type, lifecycle, confidence, use_policy, recency, and safe lexical token overlap only as retrieval signals — not phrase-table intelligence.

## S2C-M3.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/memory_retrieval_index.py` | yes | Deterministic confirmed-memory index and ranking |
| `tests/test_v4_memory_retrieval_index.py` | yes | Index exclusion/ranking/provenance tests |

New files allowed total: **2**

## S2C-M3.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/semantic_intake.py` | Integration surface only if needed; no normal-query wiring yet |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2C-M3.4 Forbidden actions

- embeddings
- vector DB
- graph memory
- RAG pipeline
- provider/local model ranking as authority
- hardcoded examples
- phrase lists
- regex NL meaning
- generating answers from index

## S2C-M3.5 Required targeted tests

```bash
python -m unittest tests.test_v4_memory_retrieval_index
python -m unittest tests.test_v4_confirmed_memory_application
python -m unittest tests.test_v4_memory_confirmation_service
python scripts/learning_brain_eval_suite.py
```

## S2C-M3.6 Exit criteria

- confirmed memories indexed; unconfirmed/rejected/superseded excluded
- next allowed: **S2C-M4**

---

# S2C-M4 — Normal Query to Gated Memory Recall

## S2C-M4.1 Purpose

Allow ordinary shell queries to consult confirmed memory through the S2C-M3 retrieval index and S2B-M4 application gate.

## S2C-M4.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_normal_query_memory_recall.py` | yes | Normal query gated recall with provenance |

New files allowed total: **1**

## S2C-M4.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/semantic_intake.py` | Query → index → application gate attach point |
| `core/services/v4/response_composer.py` | Gated memory recall renderer citing memory_id/provenance/confidence/use_policy |
| `core/services/v4/text_cli.py` | Only if needed to pass explicit memory store/index dependency |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2C-M4.4 Forbidden actions

- phrase-table matching
- regex semantic understanding
- candidate/unconfirmed memory recall
- provider/local model truth authority
- answer without memory_id/provenance/confidence/use_policy
- hidden persistence
- pattern application unless routed through S2B-M5 gate

## S2C-M4.5 Required targeted tests

```bash
python -m unittest tests.test_v4_normal_query_memory_recall
python -m unittest tests.test_v4_memory_retrieval_index
python -m unittest tests.test_v4_confirmed_memory_application
python -m unittest tests.test_v4_reflex_purity
python -m unittest tests.test_v4_text_cli
python scripts/learning_brain_eval_suite.py
```

## S2C-M4.6 Exit criteria

- normal query can recall confirmed memory with provenance when gate allows
- blank-brain unknowns remain reflex_only
- verified identity/capability/status preserved
- next allowed: **S2C-M5**

---

# S2C-M5 — Correction to Candidate Loop

## S2C-M5.1 Purpose

Add explicit owner correction command that turns correction into `TeachingCandidate`, not truth.

Command examples:

- `memory correct --memory <memory_id> --summary "<new summary>" --statement "<owner correction>"`
- `memory correct --summary "<summary>" --statement "<owner correction>"`

## S2C-M5.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_memory_correction_candidate.py` | yes | Correction creates pending candidate only |

New files allowed total: **1**

## S2C-M5.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | `memory correct` command |
| `core/services/v4/response_composer.py` | Correction candidate output renderer |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2C-M5.4 Forbidden actions

- auto-correction from casual language
- direct MemoryRecord creation
- direct supersession (deferred to S2C-M6)
- provider/local model correction truth
- hidden persistence

## S2C-M5.5 Required targeted tests

```bash
python -m unittest tests.test_v4_memory_correction_candidate
python -m unittest tests.test_v4_teaching_candidate_surface
python -m unittest tests.test_v4_memory_confirmation_surface
python scripts/learning_brain_eval_suite.py
```

## S2C-M5.6 Exit criteria

- correction creates pending candidate; old memory unchanged until confirm/supersede
- next allowed: **S2C-M6**

---

# S2C-M6 — Conflict and Supersession Owner Flow

## S2C-M6.1 Purpose

Add owner-visible flow to supersede old confirmed memory with new confirmed memory after explicit owner confirmation. Repository evidence: `MemoryConfirmationService.supersede_memory()` exists; wire owner command surface.

## S2C-M6.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `tests/test_v4_memory_supersession_flow.py` | yes | Supersede, lineage, exclusion tests |

New files allowed total: **1**

## S2C-M6.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | `memory supersede` / conflict owner command surface |
| `core/services/v4/response_composer.py` | Conflict/supersession owner-visible renderer |
| `core/services/v4/memory_confirmation_service.py` | Only if existing supersession API is insufficient; justify in checkpoint report |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2C-M6.4 Forbidden actions

- automatic supersession without owner command
- deleting lineage
- superseded memory answering
- hidden persistence
- phrase-based conflict detection as truth

## S2C-M6.5 Required targeted tests

```bash
python -m unittest tests.test_v4_memory_supersession_flow
python -m unittest tests.test_v4_memory_confirmation_service
python -m unittest tests.test_v4_memory_retrieval_index
python scripts/learning_brain_eval_suite.py
```

## S2C-M6.6 Exit criteria

- superseded memory excluded from recall/answer; lineage preserved
- next allowed: **S2C-M7**

---

# S2C-M7 — Working Memory / Active Session State

## S2C-M7.1 Purpose

Add separate working memory for current session/task context, not long-term truth.

## S2C-M7.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/working_memory_service.py` | yes | Session-scoped goal/context/constraints with expiry |
| `tests/test_v4_working_memory_service.py` | yes | Separation from confirmed long-term memory |

New files allowed total: **2**

## S2C-M7.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | Session injection only if needed |
| `core/services/v4/semantic_intake.py` | Context injection surface only if needed |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2C-M7.4 Forbidden actions

- storing working memory as confirmed long-term memory by default
- hidden persistence
- treating temporary context as truth after expiry
- bypassing confirmation for long-term memory

## S2C-M7.5 Required targeted tests

```bash
python -m unittest tests.test_v4_working_memory_service
python -m unittest tests.test_v4_text_cli
python scripts/learning_brain_eval_suite.py
```

## S2C-M7.6 Exit criteria

- working memory separate from confirmed memory
- next allowed: **S2C-M8**

---

# S2C-M8 — Memory Management and Audit Commands

## S2C-M8.1 Purpose

Add owner-visible commands to inspect, audit, export, reject/archive, and manage memory.

Command examples:

- `memory inspect --id <memory_id>`
- `memory candidates --list`
- `memory audit`
- `memory export --path <path>`
- `memory archive --id <memory_id>`

## S2C-M8.2 New files allowed

| New file | Required? | Purpose |
|---|---:|---|
| `core/services/v4/memory_management_service.py` | yes | Inspect/audit/export/archive mechanisms |
| `tests/test_v4_memory_management_commands.py` | yes | Management command safety tests |

New files allowed total: **2**

## S2C-M8.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `core/services/v4/text_cli.py` | Management command surface |
| `core/services/v4/response_composer.py` | Inspect/audit/export renderers |
| `PROJECT_STATUS.md` | Checkpoint proof only |

## S2C-M8.4 Forbidden actions

- silent deletion
- raw private export without explicit path
- hidden persistence
- changing memory lifecycle without explicit command
- release/tag claim

## S2C-M8.5 Required targeted tests

```bash
python -m unittest tests.test_v4_memory_management_commands
python -m unittest tests.test_v4_memory_recall_command
python -m unittest tests.test_v4_memory_confirmation_surface
python scripts/learning_brain_eval_suite.py
```

## S2C-M8.6 Exit criteria

- inspect/audit/export/archive commands work with provenance
- next allowed: **S2C-M9**

---

# S2C-M9 — Daily Memory Owner-Visible Demo

## S2C-M9.1 Purpose

End-to-end owner demo proving daily memory use. **No code changes** unless shell routing is broken and only then with owner approval to amend this card.

## S2C-M9.2 New files allowed

New files allowed total: **0**

## S2C-M9.3 Existing files allowed to edit

| File | Allowed change |
|---|---|
| `PROJECT_STATUS.md` | Record owner demo result only |

## S2C-M9.4 Required demo properties

- explicit persistence path works
- teach → confirm → restart → recall
- normal query → gated confirmed memory recall
- correction → candidate → confirm/supersede
- conflict/supersession visible
- working memory separate from long-term memory
- memory audit/inspect works
- no phrase-table intelligence
- no hidden persistence
- release/tag still blocked unless owner explicitly accepts

## S2C-M9.5 Required targeted tests (pre-demo verification)

Run cumulative Stage 2C targeted tests plus:

```bash
python -m unittest tests.test_v4_memory_persistence_config
python -m unittest tests.test_v4_memory_recall_command
python -m unittest tests.test_v4_memory_retrieval_index
python -m unittest tests.test_v4_normal_query_memory_recall
python -m unittest tests.test_v4_memory_correction_candidate
python -m unittest tests.test_v4_memory_supersession_flow
python -m unittest tests.test_v4_working_memory_service
python -m unittest tests.test_v4_memory_management_commands
python -m unittest tests.test_v4_reflex_purity
python -m unittest tests.test_v4_identity_status_state
python scripts/learning_brain_eval_suite.py
```

Owner smokes:

```bash
python main.py v4 "hello jarvis"
python main.py v4 "tum kya kar sakte ho"
python main.py v4 "what is your status"
```

Full suite: run only if owner requests before Stage 2C acceptance.

## S2C-M9.6 Owner decision (required)

Do **not** mark daily-use accepted automatically. Owner must explicitly choose after demo:

- `ACCEPT_STAGE2C_DAILY_MEMORY_TECHNICAL`
- `REQUEST_STAGE2C_FIX`

## S2C-M9.7 Exit criteria

Stage 2C complete only when owner manually accepts daily memory demo or gives specific corrections. Until then: daily-use memory not accepted; owner release acceptance pending; `v5.0.0` tag blocked.

---

## Stage 2C.6 Test strategy policy

Default for every Stage 2C coding checkpoint (S2C-M1..S2C-M8):

```text
targeted tests only
relevant prior Stage 2B tests
Memory OS dependency tests for touched services
focused text/status/graph tests if PROJECT_STATUS changes beyond status wording
Learning Brain eval when behavior changes
owner smokes where shell behavior may change
```

Full suite required only when:

- source files outside the active checkpoint allowed set are changed;
- targeted tests fail and wider regression is suspected;
- persistent store behavior changes widely;
- `PROJECT_STATUS` graph/status seed rows are changed beyond a normal status update;
- release/tag readiness is claimed;
- owner explicitly requests full gate;
- before final Stage 2C acceptance if owner requests.

Default full-suite commands when triggered:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
python scripts/learning_brain_eval_suite.py
```

---

## Stage 2B.6 Test strategy policy

Default for every Stage 2B coding checkpoint (S2B-M1..S2B-M5):

```text
targeted tests only
Memory OS dependency tests for touched services
focused text/status/graph tests if PROJECT_STATUS changes beyond status wording
owner smokes where shell behavior may change
Learning Brain eval when Learning Brain behavior may be affected
```

Full suite required only when:

- runtime behavior files outside the active checkpoint allowed set are changed;
- targeted tests fail and wider regression is suspected;
- `PROJECT_STATUS` graph/status seed rows are changed beyond a status update;
- release/tag readiness is claimed;
- owner explicitly requests full gate;
- before final Stage 2B acceptance if owner requests.

Default full-suite commands when triggered:

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
python scripts/learning_brain_eval_suite.py
```

---

# Stage 2D — Memory OS Hardening Before Advanced Knowledge Ingestion

## Stage 2D.1 Purpose

Harden the connected Stage 2C Memory OS before bulk import, Project Memory OS, internet/tool learning, or UI/menu work. Address S2D-M0 audit P0/P1 smells: dual memory stores, teach-without-path, v5 shell Memory OS gap, pattern runtime ambiguity, and owner UX friction.

**No advanced memory features until P0 hardening (S2D-M2 + S2D-M3) is complete.**

## Stage 2D.2 Dependencies

Do not start S2D-M2 until:

- S2D-M0 audit committed and recorded in `PROJECT_STATUS.md`;
- S2D-M1 hardening plan committed;
- working tree clean;
- daily-use/release/tag not claimed.

Stage 2D depends on:

- completed Stage 2C mechanisms S2C-M1..M8;
- S2C-M9-F1 JSONL preservation repair;
- S2D-M0 audit evidence (`docs/audits/JARVIS_MEMORY_OS_MASTER_MATURITY_AUDIT.md`).

## Stage 2D.3 Mandatory principles

1. No release/tag until owner explicitly accepts.
2. No bulk knowledge injection until P0 hardening is complete.
3. No Project Memory OS until memory authority boundaries are clear.
4. No UI/menu until command semantics are stable.
5. No hidden persistence.
6. No silent in-memory teaching for owner memory commands.
7. No v3/v4/v5 memory ambiguity in owner-facing surfaces.
8. No pattern auto-answering.
9. No migration or unification without owner-visible proof.
10. Repository evidence wins over docs.

## Stage 2D.4 Stop condition

Stop and report conflict if:

- bulk import or Project Memory OS coding starts before S2D-M7;
- teach-without-path silent behavior is reintroduced after S2D-M2;
- v5 views imply unified memory without labels;
- pattern application enters normal query pipeline without S2D-M5 authorization;
- release/tag acceptance is claimed before owner decision.

---

# S2D-M0 — Memory OS Master Maturity + Runtime Integration Audit

Governance-only audit checkpoint. **Complete.** See `docs/audits/JARVIS_MEMORY_OS_MASTER_MATURITY_AUDIT.md`.

---

# S2D-M1 — Memory OS Hardening / Smell Repair Plan

## S2D-M1.1 Purpose

Turn S2D-M0 audit findings into a strict hardening roadmap. **Docs/status only. No source/test changes.**

## S2D-M1.2 Agent read set

Read only:

- `PROJECT_STATUS.md`
- `AGENTS.md`
- `docs/audits/JARVIS_MEMORY_OS_MASTER_MATURITY_AUDIT.md`
- this Stage 2D section

## S2D-M1.3 Allowed files

| File | Change |
|------|--------|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Add Stage 2D section |
| `PROJECT_STATUS.md` | Record S2D-M1 |
| `docs/audits/JARVIS_MEMORY_OS_HARDENING_PLAN.md` | Optional (0 or 1 new doc) |

## S2D-M1.4 Forbidden

- source/test changes
- tag/release
- bulk import / Project Memory OS / UI implementation

## S2D-M1.5 Exit criteria

- hardening plan doc created or roadmap-only plan recorded;
- S2D-M2..S2D-M7 authorized with file budgets;
- PROJECT_STATUS updated;
- next allowed checkpoint = S2D-M2 only.

---

# S2D-M2 — Teach Path Persistence Enforcement

## S2D-M2.1 Purpose

Remove confusing teach-without-path behavior. Owner `memory teach` without `--memory-os-path` must fail safely.

## S2D-M2.2 Recommended behavior

- `memory teach` without `--memory-os-path` → error: `missing_required_flag:--memory-os-path`
- Optional: `--session-only` for explicit in-memory teaching (only if implemented)
- Do not silently create in-memory candidate from owner command
- NL `remember ...` remains reflex/blank-brain unchanged

## S2D-M2.3 Allowed files

| File | Change |
|------|--------|
| `core/services/v4/text_cli.py` | yes |
| `PROJECT_STATUS.md` | yes |
| `tests/test_v4_memory_persistence_config.py` | yes |
| `tests/test_v4_teaching_candidate_surface.py` | yes |
| `tests/test_v4_memory_teach_path_enforcement.py` | optional new (0 or 1) |

New source files: **0**

## S2D-M2.4 Required tests

- teach without path blocked
- teach with explicit path still works
- optional session-only only if implemented
- non-command remember remains reflex/blank-brain
- confirm/recall/management unchanged
- no hidden persistence

## S2D-M2.5 Exit criteria

- targeted tests PASS;
- owner smoke: teach without path fails; teach with path succeeds;
- PROJECT_STATUS updated;
- next allowed checkpoint = S2D-M3 only.

---

# S2D-M3 — Memory Store Authority Boundary Decision

## S2D-M3.1 Purpose

Document owner-facing boundary between v3.5 MemoryService JSON, v4 Memory OS JSONL, and v5 memory views. **Docs/status only unless later checkpoint authorizes code.**

## S2D-M3.2 Must decide

- which store is authoritative for owner Memory OS
- what v3 memory remains responsible for
- what v5 show memory must label
- what must not be merged yet
- migration/adapter future plan

## S2D-M3.3 Allowed files

| File | Change |
|------|--------|
| `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md` | new (1 doc) |
| `PROJECT_STATUS.md` | yes |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | if needed |

No source/test changes.

## S2D-M3.4 Exit criteria

- authority boundary doc committed;
- PROJECT_STATUS updated;
- next allowed checkpoint = S2D-M4 only.

---

# S2D-M4 — v5 Owner Shell Memory OS Path Surface

## S2D-M4.1 Purpose

Expose or configure Memory OS path in owner-facing shell without hidden persistence.

## S2D-M4.2 Required behavior

- v5 shell can pass explicit Memory OS path to `process_v4_goal_text` only after owner config/command
- no default hidden memory path
- v5 show memory clearly labels v3 vs v4 Memory OS
- no release/tag claim

## S2D-M4.3 Allowed files

| File | Change |
|------|--------|
| `core/services/v5/chat_shell.py` | yes |
| `core/services/v5/cli_render.py` | labels only if needed |
| `core/services/v4/text_cli.py` | interface seam only if needed |
| `PROJECT_STATUS.md` | yes |
| `tests/test_v5_chat_shell.py` | yes |
| `tests/test_v5_memory_os_path_surface.py` | optional new (0 or 1) |

New source files: **0**

## S2D-M4.4 Exit criteria

- targeted tests PASS;
- owner smoke: v5 shell with configured path passes recall-capable query;
- PROJECT_STATUS updated;
- next allowed checkpoint = S2D-M5 only.

---

# S2D-M5 — Pattern Builder Runtime Decision

## S2D-M5.1 Purpose

Either wire pattern builder behind explicit owner command or explicitly defer.

## S2D-M5.2 Options

**A (default):** Defer pattern runtime wiring; document why in PROJECT_STATUS.

**B (owner opt-in):** Strict owner command:

```bash
python main.py v4 memory pattern build --memory-os-path <path> --from <memory_id> [--from <memory_id>...]
```

Output PatternRecord as suggestion/route only; not answer mode by default.

## S2D-M5.3 Allowed files (if wired)

| File | Change |
|------|--------|
| `core/services/v4/text_cli.py` | yes |
| `core/services/v4/memory_pattern_builder.py` | only if needed |
| `core/services/v4/semantic_intake.py` | gate integration only if needed |
| `PROJECT_STATUS.md` | yes |
| `tests/test_v4_memory_pattern_builder.py` | yes |
| `tests/test_v4_pattern_application_gate.py` | yes |
| `tests/test_v4_memory_pattern_runtime_surface.py` | optional new (0 or 1) |

## S2D-M5.4 Required

- no auto pattern from casual input
- no answer mode by default
- provenance preserved
- pattern not truth unless future owner-confirmed flow allows

## S2D-M5.5 Exit criteria

- decision recorded (defer or wire);
- if wired: targeted tests PASS;
- PROJECT_STATUS updated;
- next allowed checkpoint = S2D-M6 only.

---

# S2D-M6 — Owner Memory UX Command Help + ID Friction Reduction Plan

## S2D-M6.1 Purpose

Improve usability without bulk import. May be docs-only or limited implementation per S2D-M1 plan.

## S2D-M6.2 Possible behavior

- `memory help`
- clearer command examples
- `last candidate id` / `last memory id` display after teach/confirm
- owner-readable output mode
- working memory session-only hint in help
- no hidden automation

## S2D-M6.3 File budget

Classify exact file budget at S2D-M6 start based on docs-only vs implementation choice. Default allowed if implementing:

| File | Change |
|------|--------|
| `core/services/v4/text_cli.py` | yes |
| `PROJECT_STATUS.md` | yes |
| optional new test | 0 or 1 |

## S2D-M6.4 Exit criteria

- UX improvements documented or implemented;
- targeted tests PASS if code changed;
- PROJECT_STATUS updated;
- next allowed checkpoint = S2D-M7 only.

---

# S2D-M7 — Hardening Re-demo

## S2D-M7.1 Purpose

Owner-visible proof after P0/P1 hardening. **Docs/status only.**

## S2D-M7.2 Demo scope

- teach path enforcement demo
- v3/v4/v5 boundary demo
- v5 shell path demo (if S2D-M4 implemented)
- pattern defer/wire proof
- sanity tests
- no tag/release unless owner explicitly accepts

## S2D-M7.3 Allowed files

| File | Change |
|------|--------|
| `PROJECT_STATUS.md` | yes |

New files: **0**

## S2D-M7.4 Exit criteria

- re-demo recorded with OWNER_VISIBLE_PROOF;
- sanity tests PASS;
- owner decision on next stage (bulk import roadmap vs further UX);
- bulk import remains blocked until owner authorizes next stage amendment.

---

## Stage 2D.5 Test strategy policy

Default for Stage 2D coding checkpoints (S2D-M2, S2D-M4, S2D-M5, S2D-M6):

```text
targeted tests only
relevant Stage 2C memory tests
Learning Brain eval when behavior changes
owner smokes where shell behavior changes
```

Full suite: not required by default; same triggers as Stage 2C policy.

---

# Stage 2E — JARVIS Memory OS Completion Roadmap

## Stage 2E.1 Purpose

Move Memory OS beyond the Stage 2D hardened daily core toward **JARVIS-level memory**, without jumping directly to bulk import, UI/menu, or release/tag work.

Stage 2E defines the ordered completion path for project memory, evidence memory, ingestion candidates, conflict/health/consolidation design, retrieval maturity, owner control UX planning, and tool/internet learning safety — **design and audit first, implementation only in later authorized checkpoints**.

**Owner authorization:** `AUTHORIZE_MEMORY_OS_COMPLETION_ROADMAP_AMENDMENT` (2026-06-14).

## Stage 2E.2 Dependencies

Do not start S2E-M1 until:

- Stage 2D S2D-M0..M7 complete and recorded in `PROJECT_STATUS.md`;
- owner decision `ACCEPT_S2D_HARDENING_TECHNICAL_WITH_NO_RELEASE_TAG` recorded;
- S2E-M0 roadmap amendment committed;
- S2E-M0A mandatory intelligence layers amendment committed;
- working tree clean;
- daily-use/release/tag not claimed.

Stage 2E depends on:

- completed Stage 2C mechanisms S2C-M1..M8;
- completed Stage 2D hardening S2D-M2..M7;
- authority docs: `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md`, `docs/audits/MEMORY_PATTERN_RUNTIME_DECISION.md`;
- S2D-M0 maturity audit (`docs/audits/JARVIS_MEMORY_OS_MASTER_MATURITY_AUDIT.md`).

## Stage 2E.3 Mandatory principles

1. No tag/release without explicit owner release acceptance.
2. No bulk import until project/evidence/validation boundaries are ready (not before S2E-M7 design + later authorized implementation checkpoints).
3. No Project Memory OS **implementation** until S2E-M1 audit and S2E-M2 contracts authorize it.
4. No tool/internet learning truth without owner confirmation.
5. No LoRA/QLoRA until verified memory/evidence dataset exists.
6. No pattern runtime wiring unless explicitly authorized in a future checkpoint.
7. No hidden persistence.
8. No phrase-table fake intelligence.
9. Every memory truth must have provenance, confidence, lifecycle, and owner/authority source.
10. Repository evidence and tests win over documentation.
11. Cursor/dev tests continue deep verification; owner UX must stay compact.
12. Advanced memory features must be staged and demoed.

## Stage 2E.4 JARVIS-level Memory OS coverage map

Stage 2E advances toward these capabilities (not all implemented in Stage 2E — design/audit/plan checkpoints first):

| # | Capability | Stage 2E focus |
|---|------------|----------------|
| 1 | Working Memory | Extend plan only; S2C-M7 basic exists |
| 2 | Short-term Episodic Memory | Design in ingestion/retrieval plans |
| 3 | Long-term Semantic Memory | Existing confirmed MemoryRecord; maturity in S2E-M9 |
| 4 | Procedural Memory | Deferred; pattern runtime DEFER (S2D-M5) |
| 5 | Project Memory | S2E-M1 audit + S2E-M2 contracts |
| 6 | Evidence / Citation Memory | S2E-M3 design |
| 7 | Knowledge Ingestion | S2E-M7 candidate pipeline **design only** |
| 8 | Validation / Confirmation Layer | Existing teach/confirm; extend in plans |
| 9 | Conflict / Supersession Layer | S2E-M6 design; S2C-M6 mechanism exists |
| 10 | Consolidation / Deduplication | S2E-M5 design |
| 11 | Retrieval / Context Selection | S2E-M9 plan |
| 12 | Forgetting / Archive / Decay | S2E-M4 health plan; S2C-M8 archive exists |
| 13 | Memory Health / Self-Audit | S2E-M4 plan |
| 14 | Owner Control UX | S2E-M8 roadmap (no UI/menu implementation yet) |
| 15 | Tool / Internet Learning Candidate Pipeline | S2E-M10 safety plan |

## Stage 2E.4A Mandatory Memory Intelligence Layers

JARVIS-level Memory OS requires explicit intelligence layers — not only feature checkpoints (bulk import, conversational UX, project memory). Each layer below is **mandatory** for Stage 2E completion. Status reflects repository evidence as of S2E-M0A (HEAD `75ea121`).

**Owner authorization:** `AUTHORIZE_MANDATORY_MEMORY_INTELLIGENCE_LAYERS_ROADMAP_AMENDMENT` (2026-06-14).

### Layer 1 — Temporal Awareness / Time Model

| Field | Detail |
|-------|--------|
| **Purpose** | Track current runtime time, project/kernel/Memory OS age, memory age, checkpoint `completed_at` / `accepted_at`, source timestamps, stale vs current truth, expiry/decay, timezone/runtime clock rules. |
| **Why mandatory** | Without time model, memories cannot be ranked, expired, or distinguished as current vs historical; project timeline and stale-truth risks grow unchecked. |
| **Current status** | **partial** — `MemoryRecord` lifecycle timestamps and provenance recency in retrieval index; no unified temporal model, checkpoint timeline, or decay policy. |
| **S2E checkpoints** | S2E-M1 (audit), S2E-M2 (contract fields), S2E-M3 (evidence freshness), S2E-M9 (time-aware retrieval) |
| **Forbidden shortcuts** | No implicit “now” without runtime clock rules; no treating old checkpoint state as current without staleness marker; no hardcoded project age strings in Python responses. |

### Layer 2 — Salience / Importance Ranking

| Field | Detail |
|-------|--------|
| **Purpose** | Rank critical vs normal vs low-value memory; distinguish owner rules vs preferences vs observations; retrieval priority; noise suppression. |
| **Why mandatory** | Unranked memory floods context and hides critical owner rules behind casual observations. |
| **Current status** | **partial** — deterministic retrieval scoring (type match, confidence, owner_confirmation boost); no salience taxonomy or noise-suppression policy. |
| **S2E checkpoints** | S2E-M2 (salience field), S2E-M7 (salience scoring on candidates), S2E-M9 (salience ranking at retrieval) |
| **Forbidden shortcuts** | No phrase-table priority hacks; no treating all memories as equal weight; no provider-assigned importance as truth. |

### Layer 3 — Scope Model

| Field | Detail |
|-------|--------|
| **Purpose** | Classify global, project, session, owner preference, temporary task, historical-only, and future-stage/deferred memory scopes. |
| **Why mandatory** | Scope errors cause session context to become permanent truth or project facts to leak into casual chat. |
| **Current status** | **partial** — working memory (session-only) vs confirmed Memory OS JSONL; `MEMORY_STORE_AUTHORITY_BOUNDARY.md`; no full scope taxonomy on records. |
| **S2E checkpoints** | S2E-M1 (scope audit), S2E-M2 (scope contract field), S2E-M7 (scope assignment on ingestion), S2E-M9 (scope filtering) |
| **Forbidden shortcuts** | No auto-promotion of session/working memory to confirmed truth; no hidden global scope without owner confirmation. |

### Layer 4 — Source Trust / Authority Hierarchy

| Field | Detail |
|-------|--------|
| **Purpose** | Rank owner statement, repo evidence, test output, `PROJECT_STATUS`, roadmap, blueprint, `AGENTS.md`, tool output, provider/LLM output, internet source, inferred memory; define conflict behavior. |
| **Why mandatory** | Without authority hierarchy, provider output or inferred guesses can override owner-confirmed truth. |
| **Current status** | **partial** — `provenance_source_type`, S2D-M3 store authority boundary, owner_confirmation retrieval boost; no full hierarchy or conflict-resolution policy. |
| **S2E checkpoints** | S2E-M1 (project-fact authority), S2E-M2 (authority source field), S2E-M3 (trust hierarchy design), S2E-M9 (authority-aware retrieval), S2E-M10 (tool/internet as low authority) |
| **Forbidden shortcuts** | No provider/LLM output as MemoryRecord truth; no internet source as confirmed memory without owner gate; no inferred memory promoted without review. |

### Layer 5 — Uncertainty Model

| Field | Detail |
|-------|--------|
| **Purpose** | Classify confirmed, likely, inferred, needs review, conflicting, stale, blocked, unknown. |
| **Why mandatory** | Binary confirmed/unconfirmed hides conflicts and stale truths that mislead owner-facing answers. |
| **Current status** | **partial** — `confidence` field and lifecycle states; no full uncertainty taxonomy or conflicting/stale markers on records. |
| **S2E checkpoints** | S2E-M2 (confidence + lifecycle), S2E-M3 (uncertainty on evidence), S2E-M6 (conflict uncertainty), S2E-M9 (uncertainty-aware retrieval) |
| **Forbidden shortcuts** | No collapsing uncertainty to boolean; no fake “confirmed” without owner gate; no hiding conflicting state. |

### Layer 6 — Memory Intent Classifier

| Field | Detail |
|-------|--------|
| **Purpose** | Distinguish remember request, correction request, temporary context, recall question, project-status question, rule/policy input, casual statement; instruction vs fact distinction. |
| **Why mandatory** | Misclassified intent causes silent memory mutation or missed learning opportunities. |
| **Current status** | **partial** — explicit CLI commands (teach/correct/recall); `baseline_intent_resolver` for identity/status; NL phrases do not auto-mutate memory (S2D-M7). No full intent taxonomy wired to memory gates. |
| **S2E checkpoints** | S2E-M1 (intent requirements audit), S2E-M8 (owner UX intent surfaces), S2E-M11 (demo proof) |
| **Forbidden shortcuts** | No phrase-table remember/learn/forget triggers; no casual NL auto-save; no instruction treated as confirmed fact without explicit command + confirmation. |

### Layer 7 — Reflection / Consolidation Loop

| Field | Detail |
|-------|--------|
| **Purpose** | Duplicate merge planning, noisy memory compression, stale summary replacement, owner-review candidates; **no auto-merge**. |
| **Why mandatory** | Memory stores degrade without periodic consolidation; duplicates and noise accumulate at scale. |
| **Current status** | **missing** — supersession exists for explicit owner flow; no consolidation loop or merge-preview pipeline. |
| **S2E checkpoints** | S2E-M5 (consolidation design), S2E-M8 (owner review of merge previews), S2E-M11 (consolidation preview demo) |
| **Forbidden shortcuts** | No auto-delete; no auto-merge without owner review; no silent compression overwriting raw evidence. |

### Layer 8 — Causal / Relationship Memory

| Field | Detail |
|-------|--------|
| **Purpose** | Link checkpoint-to-commit, decision-to-blocker, memory-supersedes-memory, test-failure-to-feature, roadmap-rule-blocks-action, owner-decision-authorizes-stage relations. |
| **Why mandatory** | Isolated facts cannot explain *why* project state changed or what blocked progress. |
| **Current status** | **partial** — supersession lineage (`supersedes_memory_id`); no general relationship graph or causal links to checkpoints/commits/tests. |
| **S2E checkpoints** | S2E-M1 (project causal audit), S2E-M2 (relationship link fields), S2E-M6 (relationship-aware conflict) |
| **Forbidden shortcuts** | No orphan facts without linkable provenance; no causal claims without evidence-backed links. |

### Layer 9 — Goal / Task Memory

| Field | Detail |
|-------|--------|
| **Purpose** | Track long-term project goal, current stage goal, current checkpoint goal, blocked goals, deferred goals, owner priorities. |
| **Why mandatory** | Memory OS must know what JARVIS is trying to accomplish, not only isolated facts. |
| **Current status** | **partial** — `PROJECT_STATUS.md` and roadmap as external docs; not modeled as queryable Memory OS goal memory. |
| **S2E checkpoints** | S2E-M1 (goal/task audit), S2E-M2 (goal record contracts), S2E-M11 (demo proof) |
| **Forbidden shortcuts** | No hardcoded goal strings in Python responses; no treating roadmap text as runtime truth without evidence layer. |

### Layer 10 — Episodic Timeline

| Field | Detail |
|-------|--------|
| **Purpose** | Record what happened, when, in which checkpoint, what decision followed, what failed and what repaired it; current vs historical timeline. |
| **Why mandatory** | JARVIS must narrate project history with evidence, not only present-state facts. |
| **Current status** | **missing** — checkpoint table in `PROJECT_STATUS.md`; no episodic timeline memory layer or query surface. |
| **S2E checkpoints** | S2E-M1 (timeline audit), S2E-M2 (checkpoint/episodic record contracts), S2E-M11 (timeline demo proof) |
| **Forbidden shortcuts** | No fabricated timeline entries; no mixing current and historical events without temporal markers. |

### Layer 11 — Memory Health Monitor

| Field | Detail |
|-------|--------|
| **Purpose** | Detect stale memories, duplicates, conflicts, orphan candidates, missing provenance, missing timestamps, JSONL integrity, store boundary violations, pending review count. |
| **Why mandatory** | Unhealthy memory stores silently corrupt owner trust and retrieval quality. |
| **Current status** | **partial** — `memory audit` command (counts, lifecycle summary); no full health monitor, duplicate/conflict detection, or boundary-violation scan. |
| **S2E checkpoints** | S2E-M4 (health plan), S2E-M11 (health report demo) |
| **Forbidden shortcuts** | No auto-fix without owner review; no health claims without runnable audit evidence. |

### Layer 12 — Retrieval Discipline / Attention Control

| Field | Detail |
|-------|--------|
| **Purpose** | Recall only relevant memories; do not over-inject context; authority-aware, time-aware, scope-filtered ranking; context budget control; irrelevant memory suppression. |
| **Why mandatory** | Over-recall degrades answer quality and leaks irrelevant or stale context. |
| **Current status** | **partial** — `ConfirmedMemoryRetrievalIndex` with exclusion rules and lexical ranking; no context budget, salience-aware suppression, or scope filter at retrieval. |
| **S2E checkpoints** | S2E-M9 (retrieval maturity plan), S2E-M11 (retrieval discipline demo) |
| **Forbidden shortcuts** | No inject-all-memories into context; no retrieval without authority/time/scope gates; no phrase-table recall matching. |

### Layer 13 — Compression / Summary Memory

| Field | Detail |
|-------|--------|
| **Purpose** | Long history summarization, checkpoint summary compression, conversation summary, project summary, memory pack generation; raw evidence retained separately. |
| **Why mandatory** | Scale requires summaries without destroying auditable raw evidence. |
| **Current status** | **missing** — `content_summary` on records; no compression pipeline or memory pack generation. |
| **S2E checkpoints** | S2E-M5 (compression design), S2E-M11 (summary demo proof) |
| **Forbidden shortcuts** | No summary replacing raw evidence; no lossy compression without provenance link to source records. |

### Layer 14 — Self-Model / Identity Memory

| Field | Detail |
|-------|--------|
| **Purpose** | JARVIS identity, kernel version, owner, boundaries, capabilities, limitations; evidence-backed self-answers; no hardcoded identity hacks. |
| **Why mandatory** | Self-knowledge must be evidence-backed and updatable, not fixed Python strings posing as intelligence. |
| **Current status** | **partial** — capability registry and status routes render `PROJECT_STATUS`/registry facts; no durable self-model memory layer. |
| **S2E checkpoints** | S2E-M1 (self-model scope audit), S2E-M2 (identity/boundary record types), S2E-M11 (evidence-backed self-answer demo) |
| **Forbidden shortcuts** | No hardcoded owner-facing identity/capability strings in response paths; no provider-invented self-description as truth. |

### Layer 15 — Permission / Safety Memory

| Field | Detail |
|-------|--------|
| **Purpose** | Owner-only, private, safe-to-answer, sensitive, blocked memory; answer exposure control. |
| **Why mandatory** | Memory without permission model risks leaking sensitive or blocked facts in owner-facing answers. |
| **Current status** | **partial** — `use_policy` gates (`blocked`, `approval_required`, `needs_confirmation`); no full permission/safety taxonomy or exposure control layer. |
| **S2E checkpoints** | S2E-M2 (permission markers), S2E-M8 (safety display in owner UX), S2E-M10 (sensitive source handling) |
| **Forbidden shortcuts** | No exposing blocked/sensitive memory in normal answers; no hidden save of owner-only facts without explicit scope. |

### Layer 16 — Learning Quality Gate

| Field | Detail |
|-------|--------|
| **Purpose** | Before candidate/truth promotion: source present?, duplicate?, conflict?, stale?, scope clear?, owner confirmed?, provenance sufficient?, confidence acceptable? |
| **Why mandatory** | Without quality gate, low-quality or conflicting inputs become durable truth. |
| **Current status** | **partial** — teach→confirm gate, rejection path; no full multi-check quality gate on ingestion pipeline. |
| **S2E checkpoints** | S2E-M7 (quality gate design), S2E-M10 (tool/internet quality checks), S2E-M11 (gate demo proof) |
| **Forbidden shortcuts** | No bypassing confirmation; no permanent truth without quality gate pass + owner confirm where required. |

### Layer 17 — Action Outcome Memory

| Field | Detail |
|-------|--------|
| **Purpose** | Record prompt worked/failed, tests passed/failed, repair successful/failed, owner accepted/rejected; enable repeated-mistake prevention. |
| **Why mandatory** | JARVIS must learn from operational outcomes, not only static facts. |
| **Current status** | **partial** — kernel event log and checkpoint table in `PROJECT_STATUS`; not integrated as Memory OS action-outcome layer. |
| **S2E checkpoints** | S2E-M1 (outcome memory audit), S2E-M2 (test/action outcome record types), S2E-M11 (outcome-linked demo) |
| **Forbidden shortcuts** | No fake test-pass claims; no outcome memory without evidence link to test/run output. |

### Layer 18 — Negative Memory / Don't-Do Rules

| Field | Detail |
|-------|--------|
| **Purpose** | Encode forbidden actions: no tag, no release, no bulk import direct, no phrase-table intelligence, no checkpoint skip, no hidden persistence, no provider output as truth, no fake test claims. |
| **Why mandatory** | Negative rules prevent regression into unsafe shortcuts already blocked by owner and `AGENTS.md`. |
| **Current status** | **partial** — roadmap/`AGENTS.md`/`PROJECT_STATUS` blockers documented; not modeled as queryable negative-memory layer in Memory OS. |
| **S2E checkpoints** | S2E-M1 (forbidden-action audit), S2E-M2 (forbidden action markers on records), S2E-M11 (negative-rule demo proof) |
| **Forbidden shortcuts** | No implementing blocked work “temporarily”; no negative rules only in docs without retrieval surfacing at decision time. |

### Layer 19 — Memory Explainability

| Field | Detail |
|-------|--------|
| **Purpose** | Explain why memory was used, source/provenance, confidence, lifecycle, current vs historical status; owner-readable explanation. |
| **Why mandatory** | Owner trust requires transparent memory use, not black-box recall. |
| **Current status** | **partial** — recall output includes memory_id, provenance, confidence, use_policy, retrieval_reasons; no full lifecycle/explainability surface for all memory operations. |
| **S2E checkpoints** | S2E-M3 (citation explainability), S2E-M8 (owner details view), S2E-M9 (retrieval reason discipline), S2E-M11 (explainability demo) |
| **Forbidden shortcuts** | No recall without provenance; no hiding why a memory influenced a response. |

### Layer 20 — Memory Simulation / Dry Run

| Field | Detail |
|-------|--------|
| **Purpose** | Preview candidates before permanent save; preview conflicts, dedupe/merge, archive/supersession; confirm before mutation. |
| **Why mandatory** | Irreversible memory mutations at scale require preview-and-confirm, not silent writes. |
| **Current status** | **missing** — teach creates pending candidate (partial preview); no dry-run preview for conflicts, dedupe, merge, or bulk ingestion. |
| **S2E checkpoints** | S2E-M7 (candidate dry-run preview), S2E-M8 (owner confirm/reject after preview), S2E-M11 (dry-run demo proof) |
| **Forbidden shortcuts** | No permanent save without preview where checkpoint requires it; no hidden mutation paths bypassing dry-run. |

### Layer-to-checkpoint summary

| Layer | Primary S2E checkpoints |
|-------|-------------------------|
| 1 Temporal Awareness | M1, M2, M3, M9, M11 |
| 2 Salience | M2, M7, M9 |
| 3 Scope | M1, M2, M7, M9 |
| 4 Source Trust / Authority | M1, M2, M3, M9, M10 |
| 5 Uncertainty | M2, M3, M6, M9 |
| 6 Memory Intent | M1, M8, M11 |
| 7 Reflection / Consolidation | M5, M8, M11 |
| 8 Causal / Relationship | M1, M2, M6 |
| 9 Goal / Task | M1, M2, M11 |
| 10 Episodic Timeline | M1, M2, M11 |
| 11 Memory Health | M4, M11 |
| 12 Retrieval Discipline | M9, M11 |
| 13 Compression / Summary | M5, M11 |
| 14 Self-Model / Identity | M1, M2, M11 |
| 15 Permission / Safety | M2, M8, M10 |
| 16 Learning Quality Gate | M7, M10, M11 |
| 17 Action Outcome | M1, M2, M11 |
| 18 Negative Memory | M1, M2, M11 |
| 19 Explainability | M3, M8, M9, M11 |
| 20 Simulation / Dry Run | M7, M8, M11 |

## Stage 2E.5 Completed foundation (pre-Stage 2E)

- working memory basic (S2C-M7)
- persistent confirmed memory (S2C-M1..M3)
- explicit recall (S2C-M2)
- normal query recall (S2C-M4)
- correction candidate (S2C-M5)
- supersession (S2C-M6)
- inspect/audit/export/archive (S2C-M8)
- teach path enforcement (S2D-M2)
- v3/v4/v5 memory authority boundary (S2D-M3)
- v5 explicit Memory OS path surface (S2D-M4)
- pattern runtime deferred (S2D-M5)
- memory help / owner command UX (S2D-M6)
- hardening re-demo passed (S2D-M7)

## Stage 2E.6 Blocked work (remains blocked through Stage 2E design checkpoints)

- `v5.0.0` tag creation or push
- owner release acceptance claim
- bulk import **implementation**
- Project Memory OS **implementation** before S2E-M1/M2 complete
- UI/menu **implementation**
- conversational memory save **implementation** unless a later checkpoint explicitly authorizes
- internet/tool learning **implementation**
- pattern runtime wiring
- LoRA/QLoRA / fine-tuning
- hidden memory persistence
- auto memory truth from provider/tool output
- conversational NL memory save
- phrase-table intelligence
- memory migration/unification without owner decision

## Stage 2E.7 Stop condition

Stop and report conflict if:

- bulk import coding starts before S2E-M7 design and a later authorized implementation checkpoint;
- Project Memory OS runtime wiring starts before S2E-M2 contracts;
- UI/menu implementation starts before S2E-M8 and a later authorized implementation checkpoint;
- pattern application enters normal query without explicit checkpoint authorization;
- tool/internet output promotes to MemoryRecord truth without confirmation;
- release/tag acceptance is claimed before owner decision;
- a new stage or checkpoint is invented outside this roadmap amendment.

## Stage 2E.8 Test strategy policy

Default for Stage 2E **design/audit/docs** checkpoints (S2E-M0, M1, M3–M11):

```text
Learning Brain eval when PROJECT_STATUS changes
optional targeted memory sanity tests
no full suite by default
```

Default for Stage 2E **contracts** checkpoint (S2E-M2):

```text
targeted contract tests only
Learning Brain eval
no runtime wiring
```

---

# S2E-M0 — JARVIS Memory OS Completion Roadmap Amendment

## S2E-M0.1 Purpose

Authorize the post–Stage 2D Memory OS completion path. **Docs/status only. No code.**

## S2E-M0.2 Allowed files

| File | Change |
|------|--------|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Add Stage 2E section |
| `PROJECT_STATUS.md` | Record S2E-M0 |

New files: **0**

## S2E-M0.3 Exit criteria

- Stage 2E section committed with S2E-M1..M11 sequence;
- blocked work explicitly recorded;
- PROJECT_STATUS updated;
- next allowed checkpoint = **S2E-M0A only** (then **S2E-M1** after M0A).

---

# S2E-M0A — Mandatory Memory Intelligence Layers Roadmap Amendment

## S2E-M0A.1 Purpose

Amend Stage 2E so mandatory Memory OS intelligence layers are explicitly tracked and mapped to checkpoints — not only feature-oriented items (bulk import, conversational UX, project memory in isolation). **Docs/status only. No code.**

**Owner authorization:** `AUTHORIZE_MANDATORY_MEMORY_INTELLIGENCE_LAYERS_ROADMAP_AMENDMENT` (2026-06-14).

**Owner correction:** Memory OS roadmap must proactively include mandatory smart-memory layers, not only user-mentioned examples.

## S2E-M0A.2 Allowed files

| File | Change |
|------|--------|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Add Stage 2E.4A mandatory layers; update S2E-M1..M11 layer mapping |
| `PROJECT_STATUS.md` | Record S2E-M0A |

New files: **0**

## S2E-M0A.3 Exit criteria

- Stage 2E.4A Mandatory Memory Intelligence Layers section committed with all 20 layers;
- S2E-M1..M11 checkpoint descriptions updated with mandatory layer requirements;
- blocked work unchanged in intent (still blocks tag/release/bulk import/implementation);
- PROJECT_STATUS updated;
- next allowed checkpoint = **S2E-M1 only**.

---

# S2E-M1 — Project Memory OS Architecture Audit

## S2E-M1.1 Purpose

Audit what project-level memory must store: roadmap state, checkpoint state, commits, test history, branch status, forbidden actions, owner decisions, docs/repo conflicts. **Docs/audit only. No implementation.**

**Mandatory intelligence layers (must audit):**

| Layer | Audit scope |
|-------|-------------|
| Temporal awareness | Current runtime time rules; project age; kernel age; Memory OS age; memory age; checkpoint `completed_at` / `accepted_at`; source timestamps; stale vs current truth; expiry/decay; timezone/runtime clock rules |
| Goal / task memory | Long-term project goal; current stage goal; current checkpoint goal; blocked goals; deferred goals; owner priorities |
| Episodic timeline | What happened; when; in which checkpoint; what decision followed; what failed and what repaired it; current vs historical timeline |
| Negative memory | Forbidden actions (no tag, no release, no bulk import direct, no phrase-table intelligence, no checkpoint skip, no hidden persistence, no provider output as truth, no fake test claims) |
| Source trust / authority | Authority hierarchy for project facts: owner statement, repo evidence, test output, `PROJECT_STATUS`, roadmap, blueprint, `AGENTS.md`, tool output, provider/LLM output, internet source, inferred memory; conflict behavior |
| Stale/current status | How project facts age; when roadmap/checkpoint state becomes stale vs current |
| Causal / relationship (audit) | Checkpoint-to-commit; decision-to-blocker; owner-decision-authorizes-stage links |
| Action outcome (audit) | Test pass/fail; repair outcomes; owner accept/reject history as project evidence |
| Self-model / identity (audit) | What identity/boundary/capability facts belong in project memory vs external docs |
| Scope model (audit) | Project memory vs global vs session vs historical-only boundaries |
| Memory intent (audit) | How project-status questions vs recall vs rule input should route |

## S2E-M1.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/JARVIS_PROJECT_MEMORY_OS_ARCHITECTURE_AUDIT.md` | Optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

New source/test files: **0**

## S2E-M1.3 Exit criteria

- audit documents project-memory scope and authority vs owner-confirmed Memory OS JSONL;
- mandatory layers 1, 8, 9, 10, 14, 17, 18 audited with evidence;
- temporal awareness and stale/current status documented;
- no runtime wiring;
- next allowed checkpoint = **S2E-M2 only**.

---

# S2E-M2 — Project Memory OS Minimal Contracts

## S2E-M2.1 Purpose

Define contracts for project-level memories without wiring runtime behavior. Must include: project fact, checkpoint record, owner decision, test evidence, repo evidence, conflict marker, stale marker.

**Mandatory contract fields (must define):**

| Field category | Contract requirement |
|----------------|---------------------|
| Scope | `global` \| `project` \| `session` \| `owner_preference` \| `temporary_task` \| `historical_only` \| `future_deferred` |
| Authority source | Ranked source type per Layer 4 hierarchy |
| Confidence / uncertainty | Confidence score + uncertainty state: confirmed, likely, inferred, needs_review, conflicting, stale, blocked, unknown |
| Lifecycle | created, confirmed, superseded, archived, expired, rejected |
| Timestamps | `created_at`, `updated_at`, `source_timestamp`, `checkpoint_completed_at`, `checkpoint_accepted_at` |
| Staleness | `stale` marker, `current_truth` flag, optional `expires_at` / decay policy reference |
| Salience | critical \| normal \| low_value |
| Relationship links | `supersedes`, `related_checkpoint`, `related_commit`, `related_test`, `related_decision`, `blocks_action` |
| Owner decision links | `owner_decision_id`, `authorizes_checkpoint`, `rejects_checkpoint` |
| Repo evidence links | `repo_path`, `commit_hash`, `file_evidence_ref` |
| Test evidence links | `test_run_id`, `test_result`, `test_output_ref` |
| Forbidden action markers | negative-memory flags: `no_tag`, `no_release`, `no_bulk_import`, `no_phrase_table`, `no_checkpoint_skip`, `no_hidden_persistence`, `no_provider_truth`, `no_fake_test_claim` |

## S2E-M2.2 Allowed files

| File | Change |
|------|--------|
| `core/contracts/v4/project_memory.py` or equivalent listed at checkpoint start | contracts only |
| `tests/test_v4_project_memory_contracts.py` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

No normal-query auto-use. No hidden persistence.

## S2E-M2.3 Exit criteria

- contracts validated by tests;
- no runtime CLI wiring;
- next allowed checkpoint = **S2E-M3 only**.

---

# S2E-M3 — Evidence / Citation Memory Design

## S2E-M3.1 Purpose

Design source-backed memory: source type, source path/url/tool output, quote/summary boundary, confidence, expiry/staleness, owner confirmation, citation/provenance fields. **No internet/tool ingestion yet.**

**Mandatory intelligence layers (must design):**

| Layer | Design scope |
|-------|--------------|
| Source trust hierarchy | Full authority ranking and conflict behavior for evidence sources |
| Source timestamp | Per-source capture time; evidence freshness rules |
| Citation / provenance model | Quote vs summary boundary; auditable citation chain |
| Uncertainty model | Evidence confidence states; needs_review and conflicting evidence handling |
| Evidence freshness | Stale evidence detection; re-validation requirements |
| Provider/tool output | Candidate-only status — never direct MemoryRecord truth |

## S2E-M3.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/EVIDENCE_CITATION_MEMORY_DESIGN.md` | optional new (0 or 1) |
| `core/contracts/v4/` | contracts only if listed at checkpoint start |
| `PROJECT_STATUS.md` | yes |

## S2E-M3.3 Exit criteria

- design doc committed or recorded in PROJECT_STATUS;
- no ingestion implementation;
- next allowed checkpoint = **S2E-M4 only**.

---

# S2E-M4 — Memory Health and Self-Audit Plan

## S2E-M4.1 Purpose

Define memory health checks: stale memories, duplicates, conflicts, archived/superseded counts, orphan candidates, missing provenance, JSONL integrity, store boundary violations. **No auto-fix yet.**

**Mandatory intelligence layers (must plan):**

| Layer | Health monitor scope |
|-------|---------------------|
| Memory health monitor | Runnable health report covering all checks below |
| Stale memory detection | Age/decay/staleness marker violations |
| Duplicate detection | Near-duplicate and exact-duplicate candidate identification |
| Conflict counts | Conflicting memory pairs/groups |
| Missing provenance | Records without sufficient source chain |
| Missing timestamp | Records without required temporal fields |
| Orphan candidates | Pending candidates without valid source or target |
| Store boundary violations | v3/v4/working-memory cross-contamination per S2D-M3 |
| Self-audit report | Owner-readable health summary format |

## S2E-M4.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/MEMORY_HEALTH_SELF_AUDIT_PLAN.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M4.3 Exit criteria

- plan committed;
- next allowed checkpoint = **S2E-M5 only**.

---

# S2E-M5 — Consolidation / Deduplication Design

## S2E-M5.1 Purpose

Plan safe merge/compression of duplicate or noisy memories. Must not delete truth. Must produce owner-review candidates. **No auto-merge.**

**Mandatory intelligence layers (must design):**

| Layer | Consolidation scope |
|-------|---------------------|
| Reflection / consolidation loop | Periodic review cycle; duplicate merge planning; noisy compression; stale summary replacement |
| Compression / summary memory | Long history, checkpoint, conversation, and project summaries; memory pack generation |
| Duplicate merge candidates | Identify merge candidates without executing merge |
| No auto-delete | Archive/supersede only; raw evidence retained |
| Owner-review merge previews | Preview merge outcome before any mutation |

## S2E-M5.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/MEMORY_CONSOLIDATION_DEDUP_DESIGN.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M5.3 Exit criteria

- design committed;
- next allowed checkpoint = **S2E-M6 only**.

---

# S2E-M6 — Large-Scale Conflict Detection Design

## S2E-M6.1 Purpose

Plan conflict detection across many memories. Distinguish: direct contradiction, supersession, stale memory, preference change, project status change, uncertain conflict. **No auto-resolution.**

**Mandatory intelligence layers (must design):**

| Layer | Conflict scope |
|-------|----------------|
| Uncertainty model | Conflicting and uncertain states in conflict reports |
| Relationship memory | Conflict linked to causal/relationship edges (supersedes, blocks, authorizes) |
| Direct contradiction | Mutually exclusive facts |
| Stale vs current conflict | Old truth vs updated truth without supersession |
| Preference change | Owner preference drift detection |
| Project status change | `PROJECT_STATUS`/roadmap fact conflicts |
| Owner decision conflict | Contradictory owner decisions |
| Conflict preview | Dry-run conflict report before resolution action |

## S2E-M6.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/MEMORY_CONFLICT_DETECTION_DESIGN.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M6.3 Exit criteria

- design committed;
- next allowed checkpoint = **S2E-M7 only**.

---

# S2E-M7 — Knowledge Ingestion Candidate Pipeline Design

## S2E-M7.1 Purpose

Design how documents/lists/tool outputs become **pending candidates** — not bulk import implementation. Covers: chunking, candidate creation, source tracking, dedupe, conflict scan, owner review, batch confirm/reject later.

**Mandatory intelligence layers (must design):**

| Layer | Ingestion scope |
|-------|-----------------|
| Learning quality gate | Source present, duplicate, conflict, stale, scope, owner confirmed, provenance, confidence checks before promotion |
| Candidate dry-run preview | Preview candidates, conflicts, dedupe before permanent save |
| Chunking | Document chunk boundaries with provenance per chunk |
| Scope assignment | Per-candidate scope classification |
| Authority source assignment | Per-candidate authority ranking |
| Salience scoring | Importance rank on ingestion |
| Dedupe before candidate creation | Prevent duplicate candidate flood |
| No permanent truth without confirmation | All ingestion stops at pending candidate unless owner confirms |

## S2E-M7.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/KNOWLEDGE_INGESTION_CANDIDATE_PIPELINE_DESIGN.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M7.3 Exit criteria

- pipeline design committed;
- bulk import **implementation** not started;
- next allowed checkpoint = **S2E-M8 only**.

---

# S2E-M8 — Owner Control UX Roadmap

## S2E-M8.1 Purpose

Design owner-facing controls: compact chat memory UX, candidate review, confirm/reject selected, inspect details, memory summary, no hidden permanent save. **No UI/menu implementation** unless a later checkpoint authorizes.

**Mandatory intelligence layers (must design):**

| Layer | Owner UX scope |
|-------|----------------|
| Compact owner UX | Minimal-command review flow; no developer-field leakage |
| Confirm/reject selected | Batch and single candidate decisions |
| Details view | Full provenance, lifecycle, scope, authority display |
| Explainability | Why memory was suggested/used; confidence; current vs historical |
| Memory simulation / dry-run | Preview save/conflict/dedupe/merge/archive before mutation |
| Safety / permission display | Owner-only, sensitive, blocked memory visibility rules |
| No hidden save | Every permanent mutation requires explicit owner-visible step |

## S2E-M8.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/OWNER_CONTROL_UX_ROADMAP.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M8.3 Exit criteria

- UX roadmap committed;
- no UI/menu coding;
- next allowed checkpoint = **S2E-M9 only**.

---

# S2E-M9 — Memory Retrieval Maturity Plan

## S2E-M9.1 Purpose

Plan retrieval beyond lexical search: semantic retrieval, evidence ranking, project scope selection, recency, authority priority, context budget, irrelevant-memory exclusion. **No embeddings/RAG implementation** unless a future stage authorizes.

**Mandatory intelligence layers (must plan):**

| Layer | Retrieval scope |
|-------|-----------------|
| Salience ranking | Critical vs normal vs low-value retrieval priority |
| Scope filtering | Project/session/global/historical filter before ranking |
| Authority ranking | Higher-authority memories win ties |
| Time-aware retrieval | Recency, staleness, and decay influence rank |
| Uncertainty-aware retrieval | Suppress or flag conflicting/stale/unknown memories |
| Context budget | Maximum memory tokens/items injected per query |
| Attention control | Relevance threshold; irrelevant memory suppression |
| Do not recall irrelevant memory | Explicit exclusion rules; no inject-all behavior |

## S2E-M9.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/MEMORY_RETRIEVAL_MATURITY_PLAN.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M9.3 Exit criteria

- plan committed;
- next allowed checkpoint = **S2E-M10 only**.

---

# S2E-M10 — Tool / Internet Learning Candidate Safety Plan

## S2E-M10.1 Purpose

Plan tool/internet knowledge learning safely. Rule: tool/internet/LLM output may create evidence/candidates only; cannot create permanent truth without owner confirmation or future approved trust policy. **No web/tool implementation.**

**Mandatory intelligence layers (must plan):**

| Layer | Tool/internet scope |
|-------|---------------------|
| Tool/internet candidate only | Never direct MemoryRecord truth from external sources |
| Source trust | Internet and tool sources ranked below owner/repo/test evidence |
| Citation requirement | URL/path/tool-output ref mandatory on candidates |
| Staleness | External evidence expiry and re-fetch policy |
| Owner confirmation | Required before any promotion to confirmed memory |
| No provider output as truth | LLM/provider text is candidate input only |
| No autonomous permanent learning | No background ingestion without owner-visible gate |

## S2E-M10.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/TOOL_INTERNET_LEARNING_CANDIDATE_SAFETY_PLAN.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M10.3 Exit criteria

- safety plan committed;
- next allowed checkpoint = **S2E-M11 only**.

---

# S2E-M11 — JARVIS Memory OS Completion Demo Plan

## S2E-M11.1 Purpose

Define demo criteria for “50% JARVIS-level Memory OS.” Demo must prove: project memory, evidence memory, candidate ingestion, conflict detection, self-audit, owner review, retrieval accuracy, no hidden truth creation. **No release/tag unless owner accepts.**

**Mandatory demo proof (must include):**

| Proof area | Demo requirement |
|------------|------------------|
| Temporal awareness | Show memory age, checkpoint timeline, stale vs current |
| Project memory | Query project facts with authority and provenance |
| Evidence memory | Citation-backed evidence recall |
| Health report | Runnable stale/duplicate/conflict/orphan/boundary report |
| Conflict detection | Surface direct and stale-vs-current conflicts |
| Consolidation preview | Show merge/compression preview without auto-merge |
| Ingestion dry-run | Preview candidates before save |
| Owner review | Confirm/reject flow with explainability |
| Retrieval discipline | Relevant-only recall within context budget |
| Explainability | Why each memory was used; source and confidence shown |
| No hidden truth creation | Every mutation owner-visible; no silent save |

## S2E-M11.2 Allowed files

| File | Change |
|------|--------|
| `docs/audits/JARVIS_MEMORY_OS_COMPLETION_DEMO_PLAN.md` | optional new (0 or 1) |
| `PROJECT_STATUS.md` | yes |

## S2E-M11.3 Exit criteria

- demo plan committed;
- owner decision required on next stage (implementation vs further design);
- bulk import / release / tag remain blocked until owner authorizes next stage amendment after S2E-M11.

---

## Stage 2E.9 Test strategy policy (summary)

See Stage 2E.8. Full suite not required by default for design checkpoints.

---

# POST-S2E-M0 — Owner Authorization + Stage 2F Roadmap Amendment

## POST-S2E-M0.1 Purpose

Record owner decision `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE` after S2E-M11 and amend this roadmap with **Stage 2F — Memory OS Implementation Wiring** checkpoints. **No runtime implementation** in this checkpoint.

## POST-S2E-M0.2 Allowed files

| File | Change |
|------|--------|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Stage 2F section + sequence update |
| `PROJECT_STATUS.md` | owner decision + next checkpoint |

## POST-S2E-M0.3 Exit criteria

- owner decision recorded;
- Stage 2F S2F-M1..M10 committed in roadmap;
- next allowed checkpoint = **S2F-M1 only**;
- release/tag remain blocked.

---

# Stage 2F — Memory OS Implementation Wiring Stage

## Stage 2F.1 Purpose

Implement the Stage 2E design (S2E-M1..M11) in **small connected checkpoints** — wiring checkpoint-by-checkpoint into existing Stage 2C/2D/S2E foundations. **No isolated modules.** **No new audit/design doc checkpoints** unless owner amends roadmap again.

**Owner direction:** Temporal awareness is the **first implementation dependency**, not delayed.

## Stage 2F.2 Dependencies

Stage 2F depends on:

- Stage 2C confirmed Memory OS (teach/confirm/recall/correct/supersede/inspect/audit)
- Stage 2D hardening (`--memory-os-path`, store boundaries)
- Stage 2E design complete (S2E-M1..M11 audits/plans)
- POST-S2E-M0 owner authorization committed
- F6 full-discover green baseline preserved

## Stage 2F.3 Mandatory implementation rules

1. Every checkpoint must **wire into** previous completed foundations (2C/2D/S2E + prior S2F).
2. **Temporal awareness first** — S2F-M1 before project-memory store or ingestion.
3. **No hidden persistence** — explicit paths only (Stage 2D).
4. **No provider/tool/internet truth** — candidate-only until owner gate (S2E-M10).
5. **No bulk import** before S2F-M6 dry-run + S2F-M7 owner review gates exist.
6. **No UI/menu** before S2F-M7 owner control surface.
7. **No release/tag** until owner explicitly accepts S2F-M10 demo.
8. **Repo/test evidence wins** over docs (S2E-M1/M3/M9).
9. Each checkpoint includes **owner-visible runtime proof**.
10. `PROJECT_STATUS.md` remains compact (< 250 lines).

**File budget rule (all S2F checkpoints):** Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop and report `ROADMAP_BLOCKED_FILE_BUDGET_UNCLEAR`.

## Stage 2F.4 Blocked through Stage 2F (unless checkpoint explicitly authorizes)

| Blocker | Until |
|---------|-------|
| Bulk import | S2F-M6+ dry-run only; bulk import remains blocked through S2F-M6 |
| UI/menu | S2F-M7+ CLI control surface only; graphical UI remains blocked |
| Internet/tool autonomous learning | S2F-M9 safety gate only; no browsing |
| Embeddings/RAG/vector/graph production | Not in Stage 2F unless later amendment |
| LoRA/QLoRA | Blocked |
| Tag `v5.0.0` / release | S2F-M10 owner acceptance only |
| New audit/design docs | Blocked — implement wiring only |

## Stage 2F.5 Test strategy policy

| Checkpoint type | Required tests |
|-----------------|----------------|
| S2F-M1..M9 implementation | Learning Brain eval **19/19 PASS** minimum; checkpoint-specific unit tests as listed per checkpoint; full discover not required unless checkpoint says so |
| S2F-M10 demo | Learning Brain eval + demo proof script/output; full discover recommended before owner demo acceptance |

---

# S2F-M1 — Temporal Awareness Runtime Foundation

## S2F-M1.1 Purpose

Implement runtime time model, age calculations, and stale/current helpers. **First implementation dependency** for all later S2F checkpoints. Connects to S2E-M1/M2/M3/M9/M11 temporal requirements.

## S2F-M1.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** new `core/services/v4/` temporal module(s); optional `core/contracts/v4/` temporal helpers only if roadmap-amended at start; matching `tests/test_*` files; `PROJECT_STATUS.md`.

**New-file budget:** 0–3 source, 0–2 tests (finalize at start).

## S2F-M1.3 Forbidden actions

- Project memory store/persistence
- Ingestion, retrieval, health, conflict runtimes
- CLI owner-facing answers
- Hidden persistence
- New audit docs

## S2F-M1.4 Required tests

- Learning Brain eval 19/19 PASS
- Unit tests: `runtime_now`, `project_age`, `kernel_age`, `memory_os_age`, `memory_age`, `checkpoint_age`, `source_age` from timestamps

## S2F-M1.5 Owner-visible proof

Demonstrate computed ages from sample timestamps: runtime now, project/kernel/Memory OS age, memory age, checkpoint/source age; stale/current helper output on sample stale marker.

## S2F-M1.6 Exit criteria

- temporal helpers wired and tested;
- no project memory store yet;
- next allowed checkpoint = **S2F-M2 only**.

---

# S2F-M2 — Project Memory Store and Evidence Loader

## S2F-M2.1 Purpose

Implement project-memory store/service using S2E-M2 `project_memory.py` contracts. Load from **explicit sources only:** `PROJECT_STATUS`, git metadata, test evidence summaries. Uses S2F-M1 temporal helpers.

## S2F-M2.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** `core/services/v4/project_memory_*`; loader adapters; explicit path config; tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–4 source, 0–3 tests (finalize at start).

## S2F-M2.3 Forbidden actions

- Hidden persistence / default paths
- Owner-facing shell answers
- Internet/tool ingestion
- Bulk import
- Auto-promote repo rows to owner-confirmed v4 JSONL without gate

## S2F-M2.4 Required tests

- Learning Brain eval 19/19 PASS
- `tests.test_v4_project_memory_contracts` sanity
- Loader tests: PROJECT_STATUS + git + test summary → project records with provenance

## S2F-M2.5 Owner-visible proof

Load project facts from declared path; show checkpoint, branch, HEAD with authority and timestamps; prove no write without explicit path.

## S2F-M2.6 Exit criteria

- project memory store loads explicit sources;
- temporal fields populated via S2F-M1;
- next allowed checkpoint = **S2F-M3 only**.

---

# S2F-M3 — Evidence Citation Candidate Runtime

## S2F-M3.1 Purpose

Implement evidence/citation candidate envelope from S2E-M3. Citation required for durable evidence candidates. Builds on S2F-M1 temporal + S2F-M2 project loader patterns.

## S2F-M3.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** evidence citation service/module; candidate envelope types (runtime, not new contract file unless authorized at start); tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–3 source, 0–2 tests (finalize at start).

## S2F-M3.3 Forbidden actions

- Internet/tool ingestion
- Confirmed truth promotion
- Missing-citation durable writes
- New standalone audit docs

## S2F-M3.4 Required tests

- Learning Brain eval 19/19 PASS
- Citation validation tests: quote/summary boundary, required fields, rejection without path/url/tool_id

## S2F-M3.5 Owner-visible proof

Create evidence candidate from repo file excerpt; show citation envelope with quote_boundary, checksum, timestamps.

## S2F-M3.6 Exit criteria

- citation candidate runtime validates S2E-M3 rules;
- next allowed checkpoint = **S2F-M4 only**.

---

# S2F-M4 — Memory Health Self-Audit Runtime

## S2F-M4.1 Purpose

Implement **read-only** health report from S2E-M4. No auto-fix. Owner-visible health summary over v4 JSONL + project memory (when path declared).

## S2F-M4.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** health audit service; report renderer; tests; optional CLI hook in existing `text_cli.py` only if listed at start; `PROJECT_STATUS.md`.

**New-file budget:** 0–3 source, 0–2 tests (finalize at start).

## S2F-M4.3 Forbidden actions

- Auto-fix (delete, merge, supersede, archive)
- Hidden persistence
- Health-driven mutation

## S2F-M4.4 Required tests

- Learning Brain eval 19/19 PASS
- Health report tests: stale, duplicate, conflict, orphan, boundary finding emission; `auto_fix_allowed: false`

## S2F-M4.5 Owner-visible proof

Run health report on sample store; show critical/warning/info counts; cite evidence refs; no mutation.

## S2F-M4.6 Exit criteria

- read-only health runtime matches S2E-M4 taxonomy;
- next allowed checkpoint = **S2F-M5 only**.

---

# S2F-M5 — Conflict and Dedupe Preview Runtime

## S2F-M5.1 Purpose

Implement conflict markers and dedupe/consolidation **preview** from S2E-M5/M6. No auto-merge, delete, or resolution.

## S2F-M5.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** conflict scan + dedupe preview services; preview serializers; tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–4 source, 0–3 tests (finalize at start).

## S2F-M5.3 Forbidden actions

- Auto-merge, auto-delete, auto-supersede, auto-resolution
- Silent conflict collapse
- Provider/tool/internet as winning side

## S2F-M5.4 Required tests

- Learning Brain eval 19/19 PASS
- Preview tests: conflict preview format, dedupe group preview, `auto_resolution_allowed: false`

## S2F-M5.5 Owner-visible proof

Surface sample `docs_vs_repo` conflict preview and duplicate group preview; show competing sides; no mutation.

## S2F-M5.6 Exit criteria

- conflict + dedupe preview runtime wired;
- next allowed checkpoint = **S2F-M6 only**.

---

# S2F-M6 — Knowledge Ingestion Dry-Run Pipeline

## S2F-M6.1 Purpose

Implement source registration, chunking preview, candidate preview, quality gate, dedupe/conflict scan per S2E-M7. **Dry-run only.** No bulk import. No confirmed truth. `auto_persist: false`, `auto_confirm: false`.

## S2F-M6.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** ingestion pipeline services (register/chunk/candidate/quality/dedupe/conflict/dry-run); tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–5 source, 0–4 tests (finalize at start).

## S2F-M6.3 Forbidden actions

- Bulk import
- Confirmed truth / JSONL write from ingestion
- auto_persist / auto_confirm
- Internet/tool ingestion (deferred to S2F-M9)
- Hidden persistence

## S2F-M6.4 Required tests

- Learning Brain eval 19/19 PASS
- Pipeline stage tests; dry-run preview artifact; quality gate block; no JSONL mutation

## S2F-M6.5 Owner-visible proof

Register owner doc or repo file → dry-run preview with candidate_count, duplicate/conflict groups, FLAGS false/false.

## S2F-M6.6 Exit criteria

- dry-run pipeline end-to-end without persistence;
- next allowed checkpoint = **S2F-M7 only**.

---

# S2F-M7 — Owner Review Control Surface

## S2F-M7.1 Purpose

Implement compact **CLI/shell commands** for review/confirm/reject/details per S2E-M8. **No UI/menu.** Every mutation explicit. Wires to S2F-M6 previews + Stage 2C confirm discipline.

## S2F-M7.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** `text_cli.py` memory review commands; review service; tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–3 source edits/new modules, 0–3 tests (finalize at start).

## S2F-M7.3 Forbidden actions

- UI/menu/graphical browser
- Default accept-all
- Hidden save
- Mutations without `--memory-os-path` (or declared project-memory path)

## S2F-M7.4 Required tests

- Learning Brain eval 19/19 PASS
- CLI tests: review, details, confirm selected, reject selected, empty selection = no mutation

## S2F-M7.5 Owner-visible proof

Command transcript: preview batch → confirm 1 of N → audit trail; JSONL unchanged until explicit confirm.

## S2F-M7.6 Exit criteria

- owner review CLI surface operational;
- next allowed checkpoint = **S2F-M8 only**.

---

# S2F-M8 — Retrieval Discipline Gate

## S2F-M8.1 Purpose

Implement mature retrieval filtering/ranking from S2E-M9. Extends Stage 2C `memory recall`. No inject-all. Must show why selected + provenance. Tool/internet/provider candidates still cannot be truth.

## S2F-M8.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** retrieval gate/ranker; explainability block renderer; `memory_retrieval_index` extensions; tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–4 source, 0–3 tests (finalize at start).

## S2F-M8.3 Forbidden actions

- Inject-all-memory
- Embeddings/RAG/vector/graph (unless later amendment)
- Provider/tool/internet as confirmed recall truth
- Hiding stale/conflict markers

## S2F-M8.4 Required tests

- Learning Brain eval 19/19 PASS
- Retrieval tests: scope filter, budget cap, exclusion rules, explainability fields

## S2F-M8.5 Owner-visible proof

Recall with explanation block: why_selected, authority, confidence, markers; blocked record excluded.

## S2F-M8.6 Exit criteria

- retrieval discipline gate wired to S2F-M1 temporal + S2E-M9 rules;
- next allowed checkpoint = **S2F-M9 only**.

---

# S2F-M9 — Tool / Internet Candidate Safety Gate

## S2F-M9.1 Purpose

Implement **safety gate only** per S2E-M10 — not autonomous browsing. Tool/internet/provider outputs → candidates only. Owner confirmation required. Feeds S2F-M6 pipeline + S2F-M7 review.

## S2F-M9.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** external source safety validator; candidate envelope for tool/internet/provider; tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–3 source, 0–2 tests (finalize at start).

## S2F-M9.3 Forbidden actions

- Autonomous browsing / background ingestion
- Provider/tool/internet truth promotion
- Scheduled learning
- Secret persistence in excerpts

## S2F-M9.4 Required tests

- Learning Brain eval 19/19 PASS
- Safety tests: candidate-only, citation required, staleness, `AUTO_CONFIRM_FORBIDDEN` respected

## S2F-M9.5 Owner-visible proof

Simulated tool/internet capture → candidate with needs_review + citation; confirm blocked until owner gate.

## S2F-M9.6 Exit criteria

- external safety gate operational;
- next allowed checkpoint = **S2F-M10 only**.

---

# S2F-M10 — Memory OS Implementation Demo

## S2F-M10.1 Purpose

Execute owner-visible demo per `docs/audits/JARVIS_MEMORY_OS_COMPLETION_DEMO_PLAN.md`. Proves Stage 2F wiring + Stage 2E design. **No release/tag unless owner explicitly accepts.**

## S2F-M10.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence before coding. If missing/unclear, stop.

**Expected category:** demo script/docs in `docs/audits/` only if listed at start; minimal wiring fixes if demo blockers found; tests; `PROJECT_STATUS.md`.

**New-file budget:** 0–1 demo artifact doc (only if listed at start); 0–2 source fix files if blocker (finalize at start).

## S2F-M10.3 Forbidden actions

- Tag `v5.0.0` without owner acceptance
- Release claim without demo PASS + owner acceptance
- New feature scope beyond demo proof areas

## S2F-M10.4 Required tests

- Learning Brain eval 19/19 PASS
- Demo proof checklist from S2E-M11 (11 areas)
- Full discover recommended before owner demo sign-off

## S2F-M10.5 Owner-visible proof

Demo transcript covering: temporal, project memory, evidence, health, conflict, dedupe preview, ingestion dry-run, owner review, retrieval, explainability, no hidden truth. Pass/fail verdict per S2E-M11 §15.

## S2F-M10.6 Exit criteria

- demo executed with evidence;
- owner accepts or rejects demo outcome explicitly;
- release/tag remain blocked until separate owner governance if not accepted;
- next stage requires new roadmap amendment.

---

## Stage 2F.6 Test strategy policy (summary)

See Stage 2F.5. Implementation checkpoints require Learning Brain eval green + checkpoint unit tests.

---

# POST-S2F-M0 — Owner Authorization + Stage 2G Roadmap Amendment

## POST-S2F-M0.1 Purpose

Record owner decision to authorize **Stage 2G — Human-Visible Memory OS Runtime Integration** after accepted Stage 2F wiring (S2F-M1..M10, demo ACCEPTED_WITH_NOTES). Amend this roadmap with S2G-M0..M7 checkpoints. **No runtime implementation** in this checkpoint.

## POST-S2F-M0.2 Allowed files

| File | Change |
|------|--------|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Stage 2G section + sequence update |
| `PROJECT_STATUS.md` | Record POST-S2F-M0 / Stage 2G planning; set next allowed checkpoint |

## POST-S2F-M0.3 Exit criteria

- Stage 2G S2G-M0..M7 committed in roadmap;
- `PROJECT_STATUS.md` records Stage 2F accepted and next allowed checkpoint = **S2G-M0 only**;
- release/tag remain blocked;
- no runtime code changed.

---

# Stage 2G — Human-Visible Memory OS Runtime Integration

## Stage 2G.1 Purpose

Make accepted Stage 2F Memory OS **visible in normal JARVIS usage** without compromising safety. The owner should interact with JARVIS and **feel** memory improvement: what is remembered, what evidence was used, how review decisions work, and how health/conflict/safety gates behave — not only internal demo proofs or unit tests.

Stage 2G integrates S2F runtime modules through **approved command/runtime surfaces** (`main.py` / `text_cli` seams). It does **not** authorize tag/release, bulk import, autonomous learning, or hidden persistence.

## Stage 2G.2 Dependencies

Stage 2G depends on:

- Stage 2F S2F-M1..M10 **complete and owner-accepted** (ACCEPTED_WITH_NOTES);
- full `unittest discover` green (or documented drift resolved);
- Learning Brain eval green;
- Stage 2C/2D Memory OS JSONL path discipline intact (`--memory-os-path` explicit);
- S2F in-memory modules remain the integration substrate until a later checkpoint explicitly authorizes persistence.

## Stage 2G.3 Mandatory integration rules

1. **Reuse S2F modules** — wire through existing `temporal_awareness`, `project_memory_store`, `evidence_citation_runtime`, `memory_health_audit`, `memory_conflict_dedupe_preview`, `knowledge_ingestion_dry_run`, `owner_review_control_surface`, `memory_retrieval_gate`, `tool_internet_candidate_safety_gate`, `memory_os_implementation_demo`.
2. **Owner-visible only** — every command output must be deterministic, evidence-backed, and explain limitations.
3. **No hidden persistence** — in-memory default for S2G unless a checkpoint explicitly authorizes durable writes with owner path + review gates.
4. **No auto-confirm / auto-persist** — truth only after explicit owner review decision.
5. **No provider/tool/internet truth** — external candidates obey S2F-M9 safety gate; provider/LLM cannot own truth.
6. **No inject-all-memory** — retrieval obeys S2F-M8 budget, scope, exclusions, and `why_selected`.
7. **No release/tag** unless owner separately authorizes after S2G-M7 acceptance demo.
8. **Anti-hardcode** — no phrase-table intelligence; composer renders supplied facts/evidence only.

## Stage 2G.4 Blocked through Stage 2G (unless checkpoint explicitly authorizes)

| Blocker | Detail |
|---------|--------|
| Tag `v5.0.0` / product release acceptance | Separate owner governance; not Stage 2G default exit |
| Persistent bulk import / directory scan | Not in Stage 2G |
| Autonomous browsing / internet fetch / tool execution / provider calls | Blocked |
| UI/menu / graphical memory browser | Blocked — command surface only |
| Embeddings/RAG/vector/graph production stack | Blocked |
| LoRA/QLoRA | Blocked |
| Hidden JSONL writes / background learning | Blocked |
| Global rewrite of v3.5 MemoryService JSON store | Blocked without owner decision |

## Stage 2G.5 Test strategy policy

| Checkpoint type | Required tests |
|-----------------|----------------|
| S2G-M0 audit | Docs-only; optional read-only entrypoint inventory |
| S2G-M1..M6 implementation | Checkpoint unit tests + Learning Brain eval + targeted S2F regression suites |
| S2G-M7 acceptance demo | Owner-visible interaction script + full discover + Learning Brain eval |

Full discover recommended before S2G-M7 owner sign-off.

## Stage 2G.6 Integration seam (reference)

Primary owner entrypoints (audit in S2G-M0):

- `main.py` → `v4` subcommand → `core/services/v4/text_cli.py`
- Existing Stage 2C memory commands (`memory teach/confirm/recall/...`) with `--memory-os-path`
- S2G adds **Project Memory OS command family** wiring to S2F modules without replacing Stage 2C JSONL kernel

---

# S2G-M0 — Stage 2G Governance and Runtime Entry Audit

## S2G-M0.1 Purpose

Verify actual CLI/main entrypoints, identify safe integration seam for S2G command surfaces, and document file-budget constraints per checkpoint. **Audit/docs only unless blocker fix explicitly listed at checkpoint start.**

## S2G-M0.2 Allowed files

Exact allowed files must be finalized at checkpoint start from repo evidence. Expected: audit notes in `PROJECT_STATUS.md`; optional concise audit section in roadmap cross-reference only if already authorized.

**New-file budget:** 0 preferred; 0–1 optional focused audit doc only if listed at start.

## S2G-M0.3 Forbidden actions

- Runtime behavior change without explicit authorization
- Persistence, UI/menu, tag/release

## S2G-M0.4 Exit criteria

- entry seam documented (`main.py`, `text_cli`, response composer boundaries);
- next allowed checkpoint = **S2G-M1 only**.

---

# S2G-M1 — Memory OS Status Command Surface

## S2G-M1.1 Purpose

Add owner-visible command/function showing Memory OS status: Stage 2F acceptance state, S2F module availability, demo proof summary, release/tag blocked state, and current PROJECT_STATUS snapshot fields. **Read-only; no memory mutation.**

## S2G-M1.2 Allowed files

Finalize at checkpoint start. Expected category: `text_cli.py` wiring, small status renderer module, tests, `PROJECT_STATUS.md`.

**New-file budget:** 0–2 source, 0–1 test (finalize at start).

## S2G-M1.3 Forbidden actions

- Memory mutation, persistence, tag/release, provider calls

## S2G-M1.4 Required tests

- Checkpoint unit tests; Learning Brain eval; status aggregator regression

## S2G-M1.5 Exit criteria

- owner can run status command and see acceptance/module/release state;
- next allowed checkpoint = **S2G-M2 only**.

---

# S2G-M2 — Memory OS Demo Command Surface

## S2G-M2.1 Purpose

Expose S2F-M10 `memory_os_implementation_demo` through a safe local command/runtime function so owner can run demo proof without reading unit tests. **In-memory demo only unless persistence explicitly authorized later.**

## S2G-M2.2 Allowed files

Finalize at checkpoint start. Expected: CLI wiring to demo harness, tests, `PROJECT_STATUS.md`.

**New-file budget:** 0–2 source, 0–1 test (finalize at start).

## S2G-M2.3 Forbidden actions

- Tag/release; auto-confirm; file writes; network/provider/tool calls

## S2G-M2.4 Required tests

- `tests.test_v4_memory_os_implementation_demo` regression + new CLI tests

## S2G-M2.5 Exit criteria

- owner-visible demo command returns same proof areas as S2F-M10 smoke;
- next allowed checkpoint = **S2G-M3 only**.

---

# S2G-M3 — Memory Candidate Review Command Surface

## S2G-M3.1 Purpose

Expose dry-run candidate cards/details and explicit owner review decisions (confirm/reject/defer) via safe command path. Reuses S2F-M6 dry-run + S2F-M7 review surface. **No default accept-all; no persistence unless checkpoint explicitly allows.**

## S2G-M3.2 Allowed files

Finalize at checkpoint start.

**New-file budget:** 0–3 source, 0–2 test (finalize at start).

## S2G-M3.3 Forbidden actions

- Bulk import; hidden JSONL writes; auto-confirm; UI/menu

## S2G-M3.4 Required tests

- Owner review + ingestion dry-run regression suites

## S2G-M3.5 Exit criteria

- owner can preview candidates and apply explicit review decision in-memory;
- next allowed checkpoint = **S2G-M4 only**.

---

# S2G-M4 — Confirmed Memory Retrieval Preview Command

## S2G-M4.1 Purpose

Show selected/excluded memory with `why_selected`, evidence refs, and budget limits via owner-visible command. Reuses S2F-M8 retrieval gate. **No final answer text generation yet.**

## S2G-M4.2 Allowed files

Finalize at checkpoint start.

**New-file budget:** 0–2 source, 0–1 test (finalize at start).

## S2G-M4.3 Forbidden actions

- Inject-all-memory; provider truth; answer generation

## S2G-M4.4 Required tests

- `tests.test_v4_memory_retrieval_gate` regression + CLI preview tests

## S2G-M4.5 Exit criteria

- owner can preview retrieval decisions with provenance;
- next allowed checkpoint = **S2G-M5 only**.

---

# S2G-M5 — Restricted Memory-Augmented Answer Path

## S2G-M5.1 Purpose

Allow JARVIS to use **confirmed memory only** when retrieval gate selects evidence-backed records. Answer must cite memory evidence/provenance. No provider/tool/internet truth without S2F-M9 safety gate. No inject-all-memory.

## S2G-M5.2 Allowed files

Finalize at checkpoint start. Expected: response composer / text_cli integration, tests, `PROJECT_STATUS.md`.

**New-file budget:** 0–3 source, 0–2 test (finalize at start).

## S2G-M5.3 Forbidden actions

- Provider-owned truth; silent memory injection; persistence unless authorized

## S2G-M5.4 Required tests

- Retrieval gate + composer boundary tests + Learning Brain eval anti-hardcode cases

## S2G-M5.5 Exit criteria

- restricted answer path shows provenance when memory used;
- next allowed checkpoint = **S2G-M6 only**.

---

# S2G-M6 — Memory Health / Conflict / Safety Owner Report

## S2G-M6.1 Purpose

Expose health self-audit, conflict/dedupe preview, and external safety summaries in owner-visible report command. Preview-only; **no auto-fix.**

## S2G-M6.2 Allowed files

Finalize at checkpoint start.

**New-file budget:** 0–2 source, 0–1 test (finalize at start).

## S2G-M6.3 Forbidden actions

- Auto-merge/delete; auto-confirm external candidates; persistence unless authorized

## S2G-M6.4 Required tests

- Health + conflict + safety gate regression suites

## S2G-M6.5 Exit criteria

- owner can run combined health/conflict/safety report;
- next allowed checkpoint = **S2G-M7 only**.

---

# S2G-M7 — Human-Visible Memory OS Acceptance Demo

## S2G-M7.1 Purpose

Owner runs normal JARVIS interaction (commands from S2G-M1..M6) and verifies **felt improvement** in memory visibility during use. **No tag/release unless separately authorized.**

## S2G-M7.2 Allowed files

Finalize at checkpoint start. Expected: demo script/docs in PROJECT_STATUS or checkpoint report only; minimal wiring fixes if demo blockers found; tests.

**New-file budget:** 0–1 demo artifact (if listed at start); 0–2 source fix files if blocker (finalize at start).

## S2G-M7.3 Forbidden actions

- Tag `v5.0.0` without separate owner authorization
- Release claim without demo PASS + owner acceptance
- New feature scope beyond human-visible integration proof areas

## S2G-M7.4 Required tests

- Learning Brain eval 19/19 PASS
- Full discover green
- Owner-visible interaction checklist (status, demo, review, retrieval preview, restricted answer, health/conflict/safety report)

## S2G-M7.5 Owner-visible proof

Interaction transcript covering: memory status, demo run, candidate review, retrieval preview with why_selected, restricted answer with provenance, health/conflict/safety report, no hidden persistence.

## S2G-M7.6 Exit criteria

- demo executed with evidence;
- owner accepts or rejects human-visible integration outcome explicitly;
- release/tag remain blocked until separate owner governance if not accepted;
- next stage requires new roadmap amendment (POST-S2G-M0 / Stage 2H).

---

# POST-S2G-M0 — Owner Authorization + Stage 2H Roadmap Amendment

## POST-S2G-M0.1 Purpose

Record owner decision to authorize **Stage 2H — Normal Chat Memory Integration** after accepted Stage 2G (S2G-M1..M7, owner acceptance **ACCEPTED_WITH_NOTES**). Amend this roadmap with S2H-M0..M6 checkpoints. **No runtime implementation** in this checkpoint. Release/tag remain blocked per separate owner governance.

## POST-S2G-M0.2 Allowed files

| File | Change |
|------|--------|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Stage 2H section + sequence update |
| `PROJECT_STATUS.md` | Record POST-S2G-M0 / Stage 2H planning; set next allowed checkpoint |

## POST-S2G-M0.3 Exit criteria

- Stage 2H S2H-M0..M6 committed in roadmap;
- `PROJECT_STATUS.md` records Stage 2G **ACCEPTED_WITH_NOTES** and next allowed checkpoint = **S2H-M0 only**;
- release/tag remain blocked;
- no runtime code changed.

---

# Stage 2H — Normal Chat Memory Integration

## Stage 2H.1 Purpose

Use accepted Stage 2G Memory OS command surfaces as the **safety baseline**, then introduce restricted normal-chat memory behavior step by step. The owner should **feel memory naturally during normal JARVIS use** — not only via explicit `memory project-os` commands.

Stage 2H does **not** authorize tag/release, persistent bulk import, autonomous browsing/tool/provider learning, UI/menu browser, graph/vector/RAG production, LoRA/QLoRA, hidden auto-save, hidden auto-confirm, or normal chat memory without evidence/provenance.

## Stage 2H.2 Dependencies

Stage 2H depends on:

- Stage 2F Memory OS wiring **COMPLETE AND ACCEPTED** (S2F-M1..M10);
- Stage 2G Human-Visible Memory OS Runtime Integration **ACCEPTED_WITH_NOTES** (S2G-M1..M7);
- S2G command surfaces as safety reference (status, demo, review, retrieve-preview, answer, owner-report).

## Stage 2H.3 Mandatory integration rules

1. **Confirmed memory only** for truth-bearing normal chat answers; candidates remain candidate-only until explicit owner confirm.
2. **Evidence/provenance visible** in every memory-augmented normal chat response.
3. **No provider/tool/internet truth** in memory answers; no hidden persistence beyond already authorized scope.
4. **Preview before answer** where checkpoint scope requires it (S2H-M1, S2H-M2).
5. **UNKNOWN / clarification** when memory is missing, conflicting, unsafe, or unconfirmed (S2H-M5).
6. **No release/tag** unless owner separately authorizes after S2H-M6 acceptance demo.
7. **No autonomous learning** from normal chat without explicit owner confirmation path (S2H-M4).

## Stage 2H.4 Blocked through Stage 2H (unless checkpoint explicitly authorizes)

| Blocked item | Notes |
|---|---|
| Tag `v5.0.0` / product release acceptance | Separate owner governance; not Stage 2H default exit |
| Persistent bulk import / directory scan | Not in Stage 2H |
| Autonomous browsing / tool / provider learning | Not in Stage 2H |
| UI / menu browser | Not in Stage 2H |
| Graph / vector / RAG production | Not in Stage 2H |
| LoRA / QLoRA | Not in Stage 2H |
| Hidden auto-save / hidden auto-confirm | Forbidden |
| Normal chat memory without evidence/provenance | Forbidden |

## Stage 2H.5 Test strategy policy

| Checkpoint type | Policy |
|---|---|
| S2H-M0 audit | Read-only path mapping; no behavior change |
| S2H-M1..M5 integration | Targeted unit tests + owner-visible proof per checkpoint |
| S2H-M6 acceptance demo | Owner-visible normal chat interaction script + targeted validation |

Full discover recommended before S2H-M6 owner sign-off.

## Stage 2H.6 Integration seam (reference)

Normal chat entry through `main.py` / `text_cli.py` / chat shell routes. Stage 2H checkpoints wire memory behavior at approved seams only; S2G command surfaces remain the safety baseline and regression reference.

---

# S2H-M0 — Normal Chat Entry Audit

## S2H-M0.1 Purpose

Verify the actual normal chat path. Identify where v4 text CLI / `main.py` / chat shell routes normal user text. **No behavior change.**

## S2H-M0.2 Allowed files

Finalize at checkpoint start. Expected: audit notes in checkpoint report and/or `PROJECT_STATUS.md`; path map only.

**New-file budget:** 0.

## S2H-M0.3 Forbidden actions

- Runtime behavior changes
- New memory answer paths
- Tag/release

## S2H-M0.4 Exit criteria

- normal chat entry path documented with evidence;
- next allowed checkpoint = **S2H-M1 only**.

---

# S2H-M1 — Memory Intent Detection Preview

## S2H-M1.1 Purpose

Detect when a normal user message might need memory. **Preview only** — no answer changes.

## S2H-M1.2 Exit criteria

- intent detection preview visible to owner/debug surface;
- no final answer mutation;
- next allowed checkpoint = **S2H-M2 only**.

---

# S2H-M2 — Normal Chat Retrieval Preview

## S2H-M2.1 Purpose

For normal user questions, show selected confirmed memory preview. **No final memory answer yet.**

## S2H-M2.2 Exit criteria

- retrieval preview from confirmed memory in normal chat context;
- evidence/provenance visible;
- next allowed checkpoint = **S2H-M3 only**.

---

# S2H-M3 — Restricted Normal Chat Memory Answer

## S2H-M3.1 Purpose

Allow normal chat to answer from **confirmed memory only**. Must show evidence/provenance. No provider/tool/internet truth. No persistence beyond already authorized scope.

## S2H-M3.2 Exit criteria

- restricted normal chat answer path proven;
- `confirmed_memory_only` + provenance visible;
- next allowed checkpoint = **S2H-M4 only**.

---

# S2H-M4 — Memory Correction Feedback Loop

## S2H-M4.1 Purpose

Owner can say correction/feedback in normal chat. **Candidate-only by default.** Explicit owner confirmation required before truth update.

## S2H-M4.2 Exit criteria

- correction creates candidate, not automatic truth;
- explicit confirm path required;
- next allowed checkpoint = **S2H-M5 only**.

---

# S2H-M5 — Normal Chat Safety Refusal / Unknown Guard

## S2H-M5.1 Purpose

If memory is missing, conflicting, unsafe, or unconfirmed, JARVIS must say **UNKNOWN** / ask clarification. **No fake intelligence.**

## S2H-M5.2 Exit criteria

- refusal/unknown guard proven for unsafe/missing/unconfirmed cases;
- next allowed checkpoint = **S2H-M6 only**.

---

# S2H-M6 — Human-Visible Normal Chat Acceptance Demo

## S2H-M6.1 Purpose

Owner runs normal chat examples and accepts/rejects Stage 2H integration outcome. **No tag/release unless separately authorized.**

## S2H-M6.2 Exit criteria

- normal chat acceptance demo executed with evidence;
- owner accepts or rejects Stage 2H outcome explicitly;
- release/tag remain blocked until separate owner governance if not accepted;
- next stage requires new roadmap amendment (POST-S2H-M0 / Stage 2I).

---

# POST-S2H-M0 — Owner Authorization + Stage 2I Roadmap Amendment

## POST-S2H-M0.1 Purpose

Record owner governance decision to authorize **Stage 2I — Clean Normal Chat Response Layer** after Stage 2H memory integration **ACCEPTED_WITH_NOTES** (S2H-M0..M6). Clean normal chat UX was explicitly **not accepted** in Stage 2H; Stage 2I separates owner-facing reply rendering from diagnostic/proof output. Amend this roadmap with S2I-M0..M6 checkpoints. **No runtime implementation** in this checkpoint. Release/tag remain blocked per separate owner governance.

## POST-S2H-M0.2 Allowed files

| File | Change |
|------|--------|
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Stage 2I section + sequence update |
| `PROJECT_STATUS.md` | Record POST-S2H-M0 / Stage 2I planning; set next allowed checkpoint |

## POST-S2H-M0.3 Exit criteria

- Stage 2I S2I-M0..M6 committed in roadmap;
- `PROJECT_STATUS.md` records Stage 2H **ACCEPTED_WITH_NOTES** and next allowed checkpoint = **S2I-M0 only**;
- release/tag remain blocked;
- no runtime code changed.

---

# Stage 2I — Clean Normal Chat Response Layer

## Stage 2I.1 Purpose

Make JARVIS **normal chat output clean and user-facing** instead of diagnostic/proof-style output. Stage 2H proved memory behavior behind flags; Stage 2I introduces a **response mode contract** so default normal chat reads like an assistant reply while proof/debug modes retain evidence and diagnostics on explicit request.

Stage 2I does **not** authorize tag/release, provider/tool/internet truth, persistence changes, memory backend redesign, UI/menu browser, or global autonomy expansion.

## Stage 2I.2 Dependencies

Stage 2I depends on:

- Stage 2F Memory OS wiring **COMPLETE AND ACCEPTED** (S2F-M1..M10);
- Stage 2G Human-Visible Memory OS Runtime Integration **ACCEPTED_WITH_NOTES** (S2G-M1..M7);
- Stage 2H Normal Chat Memory Integration **ACCEPTED_WITH_NOTES** (S2H-M0..M6);
- S2H flag-gated memory surfaces remain the safety/proof baseline until S2I checkpoints re-home them under mode contract.

## Stage 2I.3 Mandatory integration rules

1. **Default normal mode** renders concise owner-facing replies; no raw checkpoint banners, flag dumps, or proof blocks unless mode requests them.
2. **Proof mode** preserves evidence/provenance visibility required by Stage 2G/2H safety baseline.
3. **Debug mode** preserves diagnostic fields for engineering review only; not default owner chat.
4. **No intelligence hardcoding** in renderers; compose from supplied facts/state/limitations only (AGENTS.md).
5. **Memory truth rules unchanged** — confirmed memory only, UNKNOWN when unsupported; clean output must not weaken S2H-M5 guard.
6. **No release/tag** unless owner separately authorizes after S2I-M6 acceptance demo.

## Stage 2I.4 Blocked through Stage 2I (unless checkpoint explicitly authorizes)

| Blocked item | Notes |
|---|---|
| Tag `v5.0.0` / product release acceptance | Separate owner governance; not Stage 2I default exit |
| Provider / tool / internet truth | Not in Stage 2I |
| Persistence changes | Not in Stage 2I |
| Memory backend redesign | Not in Stage 2I |
| UI / menu browser | Not in Stage 2I |
| Global autonomy expansion | Not in Stage 2I |
| Hidden auto-save / hidden auto-confirm | Forbidden |

## Stage 2I.5 Test strategy policy

| Checkpoint type | Policy |
|---|---|
| S2I-M0 audit | Read-only renderer/path mapping; no behavior change |
| S2I-M1..M5 integration | Targeted unit tests + owner-visible proof per checkpoint |
| S2I-M6 acceptance demo | Owner-visible clean chat script + targeted validation |

Full discover recommended before S2I-M6 owner sign-off.

## Stage 2I.6 Integration seam (reference)

Normal chat entry through `main.py` / `text_cli.py` / response composer seams. Stage 2I checkpoints add mode-aware rendering at approved seams only; S2H proof flags remain available as explicit proof/debug surfaces until subsumed by mode contract.

---

# S2I-M0 — Clean Response Renderer Audit

## S2I-M0.1 Purpose

Audit current normal chat output paths and identify diagnostic/proof leakage into default owner-facing replies. **No behavior change.**

## S2I-M0.2 Exit criteria

- renderer entry points and leakage map documented with evidence;
- next allowed checkpoint = **S2I-M1 only**.

---

# S2I-M1 — Response Mode Contract: normal / proof / debug

## S2I-M1.1 Purpose

Define and wire a response mode contract (`normal`, `proof`, `debug`) at approved seams. Default remains safe; modes are explicit.

## S2I-M1.2 Exit criteria

- mode contract visible in owner/debug proof;
- default normal mode selected unless proof/debug requested;
- next allowed checkpoint = **S2I-M2 only**.

---

# S2I-M2 — Normal Greeting and Reflex Clean Output

## S2I-M2.1 Purpose

Render routine greetings, status, and reflex replies in clean normal mode without clarification/proof dumps where not required.

## S2I-M2.2 Exit criteria

- greeting/reflex normal chat examples owner-visible and clean;
- proof/debug modes still available explicitly;
- next allowed checkpoint = **S2I-M3 only**.

---

# S2I-M3 — Normal Memory Answer Clean Output

## S2I-M3.1 Purpose

Render restricted memory answers as concise normal chat replies while preserving S2H safety rules internally.

## S2I-M3.2 Exit criteria

- supported memory answer clean in normal mode;
- unsupported/missing memory still UNKNOWN in normal mode;
- proof mode retains evidence/provenance;
- next allowed checkpoint = **S2I-M4 only**.

---

# S2I-M4 — Proof Mode Evidence Output

## S2I-M4.1 Purpose

Centralize Stage 2G/2H evidence/provenance output under explicit proof mode (including migration of flag-gated proof blocks where authorized).

## S2I-M4.2 Exit criteria

- proof mode shows evidence/provenance without polluting normal mode;
- next allowed checkpoint = **S2I-M5 only**.

---

# S2I-M5 — Debug Mode Diagnostic Output

## S2I-M5.1 Purpose

Expose engineering diagnostics (intent preview fields, retrieval counts, guard state) under explicit debug mode only.

## S2I-M5.2 Exit criteria

- debug diagnostics available on request;
- normal mode remains clean;
- next allowed checkpoint = **S2I-M6 only**.

---

# S2I-M6 — Clean Chat Acceptance Demo

## S2I-M6.1 Purpose

Owner runs clean normal chat examples and accepts/rejects Stage 2I outcome. **No tag/release unless separately authorized.**

## S2I-M6.2 Exit criteria

- clean chat acceptance demo executed with evidence;
- owner accepts or rejects Stage 2I outcome explicitly;
- release/tag remain blocked until separate owner governance if not accepted;
- next stage requires new roadmap amendment.

---

# Future Stage Lock

Stages 3–12 remain locked.

Do not implement voice, vision, sensor, robotics, self-healing, long-term autonomy, or personal OS features until the roadmap is explicitly amended with exact file budgets and the owner approves entry.

Small prototypes from the old master roadmap, such as voice demos, image understanding demos, local model experiments, math tool experiments, self-diagnosis demos, sensor experiments, or task queue prototypes, are allowed only when the owner explicitly asks for a prototype checkpoint.

Prototype output must remain non-certified, isolated, approval-gated where relevant, and must not become default runtime behavior without a later roadmap amendment.

---

## 7. Global Checkpoint Template for Coding Agents

Every checkpoint execution report must use this format:

```text
CHECKPOINT:
FILES CHANGED:
NEW FILES CREATED:
TESTS RUN:
RESULTS:
BLOCKERS:
OWNER_VISIBLE_PROOF:
ANTI_HARDCODE_REVIEW: required yes/no, result
SCHEMA_VERSION_CHECK: required yes/no, result
PROJECT_STATUS UPDATED: yes/no
NEXT ALLOWED CHECKPOINT:
UNAUTHORIZED CHANGES: none/list
```

If any new file is created outside the checkpoint list, the checkpoint fails.

---

## 8. File Budget Summary

| Checkpoint | New source files | New test files | New doc files | Total new files allowed |
|---|---:|---:|---:|---:|
| A0 | 0 | 0 | 0 | 0 or 1 `.gitattributes` |
| A1 | 0 | 0 | 0 | 0 |
| A2 | 0 | 0 | 0 | 0 |
| L5 | 1 | 1 | 0 | 2 |
| L6 | 1 | 1 | 0 | 2 |
| L7 | 1 | 1 | 0 | 2 |
| L8 | 2 | 1 | 0 | 3 |
| L9 | 2 | 1 | 0 | 3 |
| L10 | 1 | 1 | 0 | 2 |
| L11 | 1 | 1 | 0 | 2 |
| L12 | 1 | 1 | 0 | 2 |
| L13 | 2 | 1 | 0 | 3 |
| L14 | 2 | 1 | 0 | 3 |
| L15 | 1 script | 1 | 0 | 2 |
| O1 | 0 | 0 | 0 | 0 |
| S2-M0 | 0 | 0 | 0 | 0 |
| S2-M1 | 1 | 1 | 0 | 2 |
| S2-M2 | 1 | 1 | 0 | 2 |
| S2-M3 | 1 | 1 | 0 | 2 |
| S2-M4 | 1 | 1 | 0 | 2 |
| S2-M5 | 0 | 1 | 0 | 1 |
| S2-M6 | 0 | 0 | 0 | 0 |
| S2B-M0 | 0 | 0 | 0 | 0 |
| S2B-M1 | 0 | 1 | 0 | 1 |
| S2B-M2 | 0 | 1 | 0 | 1 |
| S2B-M3 | 0 | 1 | 0 | 1 |
| S2B-M4 | 0 | 1 | 0 | 1 |
| S2B-M5 | 0 | 1 | 0 | 1 |
| S2B-M6 | 0 | 0 | 0 | 0 |
| S2C-M0 | 0 | 0 | 0 | 0 |
| S2C-M1 | 0 | 1 | 0 | 1 |
| S2C-M2 | 0 | 1 | 0 | 1 |
| S2C-M3 | 1 | 1 | 0 | 2 |
| S2C-M4 | 0 | 1 | 0 | 1 |
| S2C-M5 | 0 | 1 | 0 | 1 |
| S2C-M6 | 0 | 1 | 0 | 1 |
| S2C-M7 | 1 | 1 | 0 | 2 |
| S2C-M8 | 1 | 1 | 0 | 2 |
| S2C-M9 | 0 | 0 | 0 | 0 |
| S2D-M0 | 0 | 0 | 0 | 1 |
| S2D-M1 | 0 | 0 | 0 | 1 |
| S2D-M2 | 0 | 1 | 0 | 1 |
| S2D-M3 | 0 | 0 | 0 | 1 |
| S2D-M4 | 0 | 2 | 0 | 1 |
| S2D-M5 | 0 | 0–3 | 0 | 1 |
| S2D-M6 | 0 | 1 | 0 | 1 |
| S2D-M7 | 0 | 0 | 0 | 0 |
| S2E-M0 | 0 | 0 | 0 | 0 |
| S2E-M1 | 0 | 0 | 0 | 1 |
| S2E-M2 | 0–1 | 0–1 | 0 | 2 |
| S2E-M3 | 0 | 0 | 0–1 | 1 |
| S2E-M4 | 0 | 0 | 0–1 | 1 |
| S2E-M5 | 0 | 0 | 0–1 | 1 |
| S2E-M6 | 0 | 0 | 0–1 | 1 |
| S2E-M7 | 0 | 0 | 0–1 | 1 |
| S2E-M8 | 0 | 0 | 0–1 | 1 |
| S2E-M9 | 0 | 0 | 0–1 | 1 |
| S2E-M10 | 0 | 0 | 0–1 | 1 |
| S2E-M11 | 0 | 0 | 0–1 | 1 |
| POST-S2E-M0 | 0 | 0 | 0 | 0 |
| S2F-M1 | 0–3 | 0–2 | 0 | 2–5 |
| S2F-M2 | 0–4 | 0–3 | 0 | 2–7 |
| S2F-M3 | 0–3 | 0–2 | 0 | 2–5 |
| S2F-M4 | 0–3 | 0–2 | 0 | 2–5 |
| S2F-M5 | 0–4 | 0–3 | 0 | 2–7 |
| S2F-M6 | 0–5 | 0–4 | 0 | 2–9 |
| S2F-M7 | 0–3 | 0–3 | 0 | 2–6 |
| S2F-M8 | 0–4 | 0–3 | 0 | 2–7 |
| S2F-M9 | 0–3 | 0–2 | 0 | 2–5 |
| S2F-M10 | 0–2 | 0–1 | 0–1 | 1–4 |
| POST-S2F-M0 | 0 | 0 | 0 | 0 |
| S2G-M0 | 0 | 0 | 0–1 | 0–1 |
| S2G-M1 | 0–2 | 0–1 | 0 | 1–3 |
| S2G-M2 | 0–2 | 0–1 | 0 | 1–3 |
| S2G-M3 | 0–3 | 0–2 | 0 | 2–5 |
| S2G-M4 | 0–2 | 0–1 | 0 | 1–3 |
| S2G-M5 | 0–3 | 0–2 | 0 | 2–5 |
| S2G-M6 | 0–2 | 0–1 | 0 | 1–3 |
| S2G-M7 | 0–2 | 0–1 | 0–1 | 1–4 |
| POST-S2G-M0 | 0 | 0 | 0 | 0 |
| S2H-M0 | 0 | 0 | 0–1 | 0–1 |
| S2H-M1 | 0–2 | 0–1 | 0 | 1–3 |
| S2H-M2 | 0–2 | 0–1 | 0 | 1–3 |
| S2H-M3 | 0–3 | 0–2 | 0 | 2–5 |
| S2H-M4 | 0–3 | 0–2 | 0 | 2–5 |
| S2H-M5 | 0–2 | 0–1 | 0 | 1–3 |
| S2H-M6 | 0–2 | 0–1 | 0–1 | 1–4 |
| POST-S2H-M0 | 0 | 0 | 0 | 0 |
| S2I-M0 | 0 | 0 | 0–1 | 0–1 |
| S2I-M1 | 0–2 | 0–1 | 0 | 1–3 |
| S2I-M2 | 0–2 | 0–1 | 0 | 1–3 |
| S2I-M3 | 0–3 | 0–2 | 0 | 2–5 |
| S2I-M4 | 0–2 | 0–1 | 0 | 1–3 |
| S2I-M5 | 0–2 | 0–1 | 0 | 1–3 |
| S2I-M6 | 0–2 | 0–1 | 0–1 | 1–4 |

Maximum new planned files through Stage 2F Memory OS Implementation: **finalize per checkpoint at start** (ranges above); no audit doc checkpoints in Stage 2F.

Maximum new planned files through Stage 2G Human-Visible Memory OS Runtime Integration: **finalize per checkpoint at start** (ranges above).

Maximum new planned files through Stage 2H Normal Chat Memory Integration: **finalize per checkpoint at start** (ranges above).

Maximum new planned files through Stage 2I Clean Normal Chat Response Layer: **finalize per checkpoint at start** (ranges above).

Maximum new planned files through Learning Brain certification: **26 plus optional `.gitattributes`**.

Maximum new planned files through Stage 2A Memory OS: **9** (S2-M1..S2-M5 only; S2-M0/S2-M6 docs/demo only).

Maximum new planned files through Stage 2B Daily Assistant Repair: **5** (S2B-M1..S2B-M5 test files only; S2B-M0/S2B-M6 docs/demo only).

Maximum new planned files through Stage 2C Daily Memory Use Wiring: **11** (S2C-M1..S2C-M8 source/test files; S2C-M0/S2C-M9 docs/demo only).

Maximum new planned files through Stage 2D Memory OS Hardening: **8** (S2D-M2/M4/M5/M6 optional tests; S2D-M0/M1/M3/M7 docs only).

Maximum new planned files through Stage 2E JARVIS Memory OS Completion: **12** (mostly optional audit/design docs; S2E-M2 optional contracts + test).

Any additional file requires owner approval and roadmap amendment before coding.

---

## 9. What Agents Must Not Do

Do not:

- create new master blueprint;
- create new roadmap;
- create new execution order;
- create new audit report;
- create new certification report;
- move old docs during feature work;
- replace v3.5 kernel;
- add cloud dependency without owner approval;
- add vector DB before local vector index;
- add graph DB before local graph store;
- train a model before dataset/eval checkpoints;
- use regex tables as intelligence;
- mark owner-ready from deterministic fallback;
- tag `v5.0.0`;
- claim tests pass without running them;
- omit owner-visible proof from checkpoint reports;
- create unversioned durable Learning Brain records.

---

## 10. First Next Action

The next prompt to a coding agent must be:

```text
Execute S2F-M1 — Temporal Awareness Runtime Foundation from docs/master/JARVIS_MASTER_ROADMAP.md. POST-S2E-M0 owner authorization is committed. Stage 2E design complete. Do not start S2F-M2+, bulk import, UI/menu, internet/tool autonomous learning, LoRA/QLoRA, or tag/release. Finalize exact allowed files at checkpoint start from repo evidence. Allowed edits per S2F-M1.2 budget. Run Learning Brain eval. Update PROJECT_STATUS.md and set next allowed checkpoint to S2F-M2 only if S2F-M1 exit criteria pass.
```

---

## 11. Final Roadmap Statement

JARVIS should now advance through one controlled path:

```text
clean repo
→ clean active docs
→ realign runtime references
→ semantic lessons
→ provider teacher
→ vector memory
→ evidence retrieval
→ graph memory
→ reranking
→ policy-owned decisions
→ feedback learning
→ dataset prep
→ local model seam
→ eval/certification hardening
→ owner-visible acceptance
→ daily assistant repair
→ daily memory use wiring
```

The roadmap is intentionally strict so the coding agent does not choose architecture, create random files, or certify fake intelligence.

The master blueprint defines the destination.

This roadmap defines the work order.

`PROJECT_STATUS.md` defines the current truth.

`AGENTS.md` keeps agents inside the lane.
