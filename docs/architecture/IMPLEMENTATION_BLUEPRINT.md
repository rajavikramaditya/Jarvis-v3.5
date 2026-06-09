# DOCUMENT SCOPE

This document is a target-state implementation blueprint.

Purpose:

* Define implementation order.
* Define module contracts.
* Define architecture-aligned development phases.
* Define testing requirements.
* Define long-term roadmap.

This document MUST NOT contain:

* Current repository state
* Current checkpoint number
* Progress tracking
* Completion percentages
* Temporary implementation status
* Active sprint information
* Current blockers
* Development journal entries

Current project progress belongs in:

* PROJECT_STATUS.md

If repository state conflicts with this document, treat this document as the target implementation roadmap and consult PROJECT_STATUS.md for actual progress.

The blueprint describes where the system is intended to go, not where the repository currently is.

# Implementation Blueprint for a Solo-Developer JARVIS-like Personal AI Assistant

## Executive summary

A realistic JARVIS-like assistant for one developer in 2026 should be built as a **workflow system with durable state**, not as an ever-larger chat prompt. The center of gravity should be a persistent lifecycle of **goal → run → plan → task → action → verification → artifact → reflection**, wrapped by conversational and voice interfaces. That direction matches current agent engineering guidance: Anthropic recommends starting from augmented LLMs and workflows before escalating to broader autonomy; LangGraph’s runtime emphasizes durable execution and human-in-the-loop controls; and OpenAI’s current developer stack likewise frames agents as applications that plan, call tools, and keep state around application-owned orchestration. citeturn0search0turn0search1turn18search0turn18search1

The most important architectural separation is between **reasoning, planning, execution, verification, memory, and learning**. ReAct showed the value of interleaving reasoning and acting; Toolformer showed why tool-use matters; CRITIC and Code Interpreter-style execution show that external tools are essential for checking and refining outputs; Reflexion and Voyager show that meaningful improvement can come from language-level feedback, skill libraries, and experience stores without retraining the base model. For a solo project, that means “learning” should primarily mean **better memory, better prompts, better tools, better tests, and better reusable skills**, not training your own frontier model. citeturn1search0turn1search1turn11search2turn18search5turn1search2turn25search0

Long-term memory should also be treated as a **layered storage problem**, not as “just send the whole transcript back.” Long-context models still show “lost in the middle” behavior, and LoCoMo found that even long-context and retrieval-augmented strategies still lag far behind humans on long-range conversational memory, especially when temporal and causal structure matters. MemGPT, Generative Agents, and newer memory systems all point toward a hierarchy of raw experience, reflection, and structured retrieval rather than a flat transcript dump. citeturn2search2turn26academia13turn2search0turn1search3turn2search15

For infrastructure, the most practical long-term target is a **modular monolith** with typed contracts, a PostgreSQL source of truth, an append-only event log, an artifact store, and optional background workers. PostgreSQL can already hold structured JSON documents, full-text search indexes, and vector embeddings through `pgvector`, which is a better fit for a solo developer than immediately operating separate databases for everything. Redis can remain optional until you genuinely need lower-latency worker fan-out or hot working-memory caches. citeturn3search0turn19search0turn19search10turn3search1turn3search2

Your stack should be **hybrid local/cloud**. Keep speech recognition, text-to-speech, embeddings, retrieval, logs, approvals, and artifact storage local where possible. Use a cloud reasoning model for the genuinely hard parts: long-horizon planning, high-stakes synthesis, hard coding/debugging loops, and difficult multimodal or research-heavy tasks. `llama.cpp` and Ollama are practical local inference options; Whisper remains a strong local ASR baseline; Piper is a practical local TTS option; and local embedding models such as Nomic Embed or BGE are viable for persistent memory and retrieval. citeturn5search0turn5search1turn5search2turn5search3turn5search6turn13search0turn13search1turn27view0

The blueprint below is intentionally **refactor-first**. The current repository shape, existing framework choices, current database, deployment topology, GUI framework, and target operating systems are unspecified in your brief, so the design uses **ports/adapters, explicit schemas, and temporary legacy wrappers** so you can move code incrementally instead of rewriting it.

| Decision area | Recommendation |
|---|---|
| Core architecture | Modular monolith with typed service boundaries |
| Persistent lifecycle | `run -> plan -> task -> action -> verification -> artifact -> reflection` |
| Default autonomy model | Single orchestrator plus tools; multi-agent only later for parallelizable sub-work |
| Primary datastore | PostgreSQL + `jsonb` + FTS + `pgvector` |
| Bootstrap option | SQLite okay only as a temporary compatibility layer |
| Internal messaging | In-process bus + PostgreSQL outbox; optional Redis Streams later |
| Artifact storage | Local content-addressed filesystem first; optional S3-compatible storage later |
| Local components | Whisper, Piper, local embeddings, optional Ollama/`llama.cpp` |
| Cloud components | Heavy reasoning, complex multimodal understanding, difficult coding/research |
| Learning model | Reflection, replay tests, preference extraction, skill promotion, no frontier-model training |
| Safety posture | Approval gates, risk levels, Docker sandbox, audit trail, explicit completion tests |
| Realistic scope | About **32–45 person-weeks** of active work spread across **24–36 months** |

## Recommended architecture

The target system should behave like an **assistant runtime** with multiple interfaces rather than like a chat product. Conversation, CLI, HTTP, and voice should all feed a shared runtime that manages runs, tasks, memory, and tools. That aligns with the dominant trajectory of current agent tooling: Anthropic’s guidance emphasizes workflows before broad autonomy, while LangGraph, OpenAI’s Agents SDK, and MCP all assume a world where the model is one component in a larger runtime that owns state, tools, and approvals. citeturn0search0turn17search18turn18search0turn10search0turn10search2

For a solo developer, the right split is:

| Layer | Owns | Does not own |
|---|---|---|
| Reasoning | Step-level deliberation, option generation, self-critique | Durable state, side effects, final truth |
| Planning | Goal decomposition, task graph, dependencies, done conditions | Tool execution, long-term memory |
| Execution | Tool calls, shell/code runs, file edits, API actions | Planning policy, memory condensation |
| Verification | Tests, checklists, assertions, external evidence, completion | Creative synthesis, persistent memory |
| Memory | Persistent preferences, episodes, facts, skills, retrieval | Tool side effects, verifiers |
| Learning | Reflections, policy updates, skill promotion, replay cases | Real-time execution decisions |

That separation is supported by the literature. ReAct mixes reasoning and acting inside a loop; Generative Agents explicitly separate memory, reflection, and planning; MemGPT formalizes memory hierarchy; CRITIC emphasizes tool-assisted verification; Reflexion improves subsequent attempts through textual feedback; Voyager uses an ever-growing skill library instead of weight updates; and LATS is best seen as a specialized planning/search upgrade for bounded hard problems, not the default control loop. citeturn1search0turn1search3turn2search0turn11search2turn1search2turn25search0turn11search3

The most important product choice is to stay **single-agent first**. Multi-agent systems are useful for parallel research, decomposition, or adversarial review, but Anthropic’s agent guidance starts from workflows, and its own multi-agent research system uses parallel agents for a specific research workload rather than as the universal default. AutoGen is still relevant conceptually, but the official repository is now in maintenance mode, which is a strong reason not to make it the foundation of a multi-year solo project. citeturn0search0turn0search16turn0search6turn0search2

The recommended runtime stack is a conservative Python stack: **FastAPI** for HTTP and DI, **Pydantic** for typed contracts and JSON Schema alignment, **SQLAlchemy async** for data access, **Alembic** for migrations, **PostgreSQL** for structured state and text search, **pgvector** for embeddings, **Docker** for risky execution, and **OpenTelemetry + Prometheus** for traces and metrics. FastAPI supports dependency injection and background task hooks, SQLAlchemy supports asyncio, Alembic is the standard migration tool for SQLAlchemy, Docker gives isolated file system/process/network contexts, and OpenTelemetry/Prometheus form a vendor-neutral observability path. citeturn4search8turn4search4turn4search2turn4search3turn15search0turn15search18turn6search14turn6search3

```mermaid
flowchart LR
    UI[CLI / HTTP / Voice / Chat UI] --> IF[Interfaces]
    IF --> RT[AgentRuntime]

    RT --> PL[PlannerService]
    RT --> MEM[MemoryService]
    RT --> RET[RetrievalService]
    RT --> EX[ExecutionService]
    RT --> VER[VerificationService]
    RT --> LEARN[LearningService]
    RT --> ART[ArtifactService]
    RT --> POL[PolicyService]

    EX --> APPROVAL[User approval gate]
    EX --> TOOLS[Tool registry / MCP bridge]
    TOOLS --> LEGACY[Existing Python modules via adapters]
    TOOLS --> LOCAL[Local services]
    TOOLS --> CLOUD[Cloud model APIs]
    TOOLS --> SANDBOX[DockerSandbox]

    MEM --> DB[(PostgreSQL + pgvector)]
    ART --> FS[(Local artifact store / optional S3)]
    RT --> OUTBOX[(PostgreSQL outbox)]
    OUTBOX --> WORKERS[Async workers]
    WORKERS --> REDIS[(Optional Redis Streams)]
```

A final architectural rule is crucial: **do not make the framework your domain model**. If you choose LangGraph later for durable workflows, or OpenAI/Anthropic SDKs for some model adapters, keep your `Run`, `Plan`, `Task`, `Action`, `VerificationResult`, and `Artifact` contracts framework-independent. That keeps the refactor incremental, avoids vendor lock-in, and prevents a future migration from becoming a rewrite. LangGraph explicitly recommends thinking in nodes and shared state, but your shared state should still belong to your application first. citeturn0search9turn17search6turn18search2

## Repository blueprint and module contracts

Because the current repository structure is unspecified, the tree below should be treated as the **target end-state after refactor**, not as a day-one rename. Existing code should temporarily live under `src/jarvis/legacy/` and be exposed through typed adapter classes until it can be moved or retired.

FastAPI’s DI model, Pydantic’s validation layer, SQLAlchemy’s async ORM support, and Alembic’s migration flow make this style of modular monolith practical in Python without forcing a distributed architecture. citeturn4search8turn20search4turn4search2turn4search11

```text
repo/
├─ pyproject.toml
├─ README.md
├─ Makefile
├─ .env.example
├─ docker-compose.yml
├─ alembic.ini
├─ config/
│  ├─ base.yaml
│  ├─ dev.yaml
│  ├─ prod.yaml
│  ├─ policy.yaml
│  └─ prompts/
│     ├─ planner.md
│     ├─ executor.md
│     ├─ verifier.md
│     ├─ memory_extract.md
│     └─ reflection.md
├─ docs/
│  ├─ architecture.md
│  ├─ runbooks/
│  ├─ schemas/
│  └─ adr/
├─ migrations/
├─ schemas/
│  ├─ packets/
│  ├─ runtime/
│  └─ memory/
├─ scripts/
├─ state/
│  ├─ artifacts/
│  ├─ cache/
│  └─ exports/
├─ src/
│  └─ jarvis/
│     ├─ __init__.py
│     ├─ bootstrap.py
│     ├─ config.py
│     ├─ contracts/
│     │  ├─ packets.py
│     │  ├─ runtime.py
│     │  ├─ memory.py
│     │  ├─ artifacts.py
│     │  └─ approvals.py
│     ├─ ports/
│     │  ├─ ai.py
│     │  ├─ tools.py
│     │  ├─ repositories.py
│     │  └─ execution.py
│     ├─ services/
│     │  ├─ runtime.py
│     │  ├─ planner.py
│     │  ├─ memory.py
│     │  ├─ retrieval.py
│     │  ├─ execution.py
│     │  ├─ verification.py
│     │  ├─ learning.py
│     │  ├─ artifacts.py
│     │  └─ policy.py
│     ├─ adapters/
│     │  ├─ db/postgres.py
│     │  ├─ queue/outbox.py
│     │  ├─ queue/redis_streams.py
│     │  ├─ models/cloud.py
│     │  ├─ models/local.py
│     │  ├─ embeddings/local.py
│     │  ├─ speech/whisper.py
│     │  ├─ speech/piper.py
│     │  ├─ tools/mcp.py
│     │  └─ exec/docker.py
│     ├─ interfaces/
│     │  ├─ http_api.py
│     │  ├─ ws_api.py
│     │  ├─ cli.py
│     │  └─ voice.py
│     ├─ observability/
│     │  └─ telemetry.py
│     └─ legacy/
│        └─ ...
└─ tests/
   ├─ unit/
   ├─ integration/
   ├─ e2e/
   ├─ property/
   ├─ regression/
   └─ fixtures/
```

The **core modules** should look like this:

| Module | Responsibility | Public API signatures |
|---|---|---|
| `jarvis.config` | Load runtime settings, model routing, paths, feature flags | `def load_settings(env: str | None = None) -> Settings` |
| `jarvis.bootstrap` | Wire dependencies and application startup | `def create_runtime(settings: Settings) -> AgentRuntime`<br>`def create_http_app(settings: Settings) -> FastAPI` |
| `jarvis.contracts.packets` | Packet envelopes and event/command typing | `class PacketEnvelope(BaseModel)`<br>`def new_command(type_: str, data: dict, **ids) -> PacketEnvelope`<br>`def new_event(type_: str, data: dict, **ids) -> PacketEnvelope` |
| `jarvis.contracts.runtime` | `GoalRequest`, `RunRecord`, `PlanRecord`, `TaskRecord`, `ActionRecord`, `ExecutionTrace`, `VerificationResult` | Pydantic models only; no side effects |
| `jarvis.contracts.memory` | `MemoryItem`, `MemoryQuery`, `MemoryBundle`, `CondenseReport` | Pydantic models only |
| `jarvis.contracts.artifacts` | `ArtifactRecord`, `ArtifactLink`, `ArtifactManifest` | Pydantic models only |
| `jarvis.contracts.approvals` | Approval requests, risk classes, audit entries | `class ApprovalRequest(BaseModel)`<br>`class ApprovalDecision(BaseModel)` |
| `jarvis.ports.ai` | Protocols for chat/reasoning model, embedder, STT, TTS | `class ChatModel(Protocol): async def complete(self, request: ModelRequest) -> ModelResponse`<br>`class Embedder(Protocol): async def embed(self, texts: list[str], *, task: str) -> list[list[float]]` |
| `jarvis.ports.tools` | Tool protocol and registry contract | `class Tool(Protocol): async def invoke(self, call: ToolCall) -> ToolResult`<br>`class ToolRegistry(Protocol): async def get_tools(self, scope: ToolScope) -> list[ToolSpec]` |
| `jarvis.ports.repositories` | Repository/UoW contracts for DB access | `class UnitOfWork(Protocol): async def __aenter__(self) -> Self`<br>`async def commit(self) -> None` |
| `jarvis.ports.execution` | Artifact store and sandbox contracts | `class ArtifactStore(Protocol): async def put_bytes(...) -> ArtifactRecord`<br>`class Sandbox(Protocol): async def run(self, spec: SandboxRunSpec) -> SandboxRunResult` |
| `jarvis.services.runtime` | Master orchestration loop and run lifecycle | `class AgentRuntime:`<br>`async def submit_goal(self, goal: GoalRequest, *, actor_id: str) -> RunRecord`<br>`async def tick(self, run_id: UUID) -> RunRecord`<br>`async def resume_run(self, run_id: UUID) -> RunRecord`<br>`async def cancel_run(self, run_id: UUID, *, reason: str) -> None` |
| `jarvis.services.planner` | Goal decomposition and plan repair | `class PlannerService:`<br>`async def draft_plan(self, run: RunRecord, context: ContextBundle) -> PlanRecord`<br>`async def revise_plan(self, run: RunRecord, delta: PlanRevisionRequest) -> PlanRecord` |
| `jarvis.services.memory` | Ingest events into memory layers; summarize and promote facts | `class MemoryService:`<br>`async def ingest_event(self, packet: PacketEnvelope) -> list[MemoryWriteResult]`<br>`async def recall(self, query: MemoryQuery) -> MemoryBundle`<br>`async def condense_session(self, session_id: UUID) -> CondenseReport` |
| `jarvis.services.retrieval` | Hybrid lexical + vector + rerank retrieval | `class RetrievalService:`<br>`async def search_memory(self, query: RetrievalQuery) -> list[RetrievedItem]`<br>`async def search_artifacts(self, query: RetrievalQuery) -> list[RetrievedItem]` |
| `jarvis.services.execution` | Convert ready tasks into approved actions and execute them | `class ExecutionService:`<br>`async def propose_action(self, task: TaskRecord) -> ActionRecord`<br>`async def execute_action(self, action: ActionRecord) -> ActionResult`<br>`async def execute_task(self, task_id: UUID) -> TaskExecutionResult` |
| `jarvis.services.verification` | Objective completion tests and evidence aggregation | `class VerificationService:`<br>`async def verify_task(self, task_id: UUID) -> VerificationResult`<br>`async def verify_run(self, run_id: UUID) -> VerificationSummary` |
| `jarvis.services.learning` | Reflection, replay-case creation, skill promotion | `class LearningService:`<br>`async def reflect_run(self, run_id: UUID) -> ReflectionArtifact`<br>`async def promote_skill(self, run_id: UUID) -> SkillPromotionResult` |
| `jarvis.services.artifacts` | Artifact registration, linking, and manifest generation | `class ArtifactService:`<br>`async def register_bytes(...) -> ArtifactRecord`<br>`async def register_path(...) -> ArtifactRecord`<br>`async def link(self, parent_id: UUID, child_id: UUID, *, relation: str) -> None` |
| `jarvis.services.policy` | Risk classification, approval policy, redaction rules | `class PolicyService:`<br>`def classify_action_risk(self, action: ActionRecord) -> RiskLevel`<br>`def requires_approval(self, action: ActionRecord) -> bool`<br>`def redact_packet(self, packet: PacketEnvelope) -> PacketEnvelope` |

The **adapter and interface modules** should be:

| Module | Responsibility | Public API signatures |
|---|---|---|
| `jarvis.adapters.db.postgres` | SQLAlchemy/Alembic-backed repositories and UoW | `class PostgresUnitOfWork(UnitOfWork)` |
| `jarvis.adapters.queue.outbox` | Durable internal message delivery via DB outbox table | `class OutboxPublisher:` `async def publish(self, packet: PacketEnvelope) -> None`<br>`class OutboxWorker:` `async def drain(self, *, batch_size: int = 100) -> int` |
| `jarvis.adapters.queue.redis_streams` | Optional low-latency fan-out and worker transport | `class RedisStreamBus:` `async def publish(self, packet: PacketEnvelope) -> str` |
| `jarvis.adapters.models.cloud` | Cloud reasoning/model router behind `ChatModel` | `class CloudModelAdapter(ChatModel)` |
| `jarvis.adapters.models.local` | Ollama/`llama.cpp` adapter for local text models | `class LocalModelAdapter(ChatModel)` |
| `jarvis.adapters.embeddings.local` | Local embedding adapter | `class LocalEmbeddingAdapter(Embedder)` |
| `jarvis.adapters.speech.whisper` | Local STT adapter | `class WhisperSTTAdapter(SpeechToText)` |
| `jarvis.adapters.speech.piper` | Local TTS adapter | `class PiperTTSAdapter(TextToSpeech)` |
| `jarvis.adapters.tools.mcp` | MCP client/bridge and tool discovery | `class MCPToolRegistry(ToolRegistry)` |
| `jarvis.adapters.exec.docker` | Sandboxed code and shell execution | `class DockerSandbox(Sandbox)` |
| `jarvis.interfaces.http_api` | REST endpoints for goals, runs, approvals, artifacts | `def build_router(runtime: AgentRuntime) -> APIRouter` |
| `jarvis.interfaces.ws_api` | Event and progress streaming to UI | `class WebSocketEventHub:` `async def publish(self, packet: PacketEnvelope) -> None` |
| `jarvis.interfaces.cli` | Local operator/developer CLI | `def main(argv: list[str] | None = None) -> int` |
| `jarvis.interfaces.voice` | Voice loop coordinating STT, runtime, and TTS | `class VoiceLoop:` `async def run_once(self) -> VoiceTurnResult` |
| `jarvis.observability.telemetry` | Tracing, metrics, correlation IDs, packet spans | `def configure_telemetry(settings: Settings) -> None` |

A practical design note: keep every call path entering the runtime through **typed contracts**, even if the current implementation behind the adapter is messy. That is what makes a rewrite avoidable.

## Packet contracts and data schemas

Use **JSON Schema Draft 2020-12** for all durable schemas and a **CloudEvents-style envelope** for commands and events. JSON Schema 2020-12 is the current standard draft family, and CloudEvents exists specifically to standardize event data across systems. Keep **JSON as the default serialization format** everywhere you need durability or debuggability. Add **MessagePack only as an optional optimization** for Redis-based transports after you profile and confirm the need. Redis Streams are explicitly an append-only log with consumer-group semantics, which makes them a good optional fan-out transport later. citeturn21search1turn21search7turn21search0turn21search3turn21search2turn21search11turn3search2

The packet envelope should be stable and boring:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.jarvis.local/packets/envelope.v1.json",
  "type": "object",
  "required": [
    "specversion",
    "id",
    "type",
    "source",
    "time",
    "schema_version",
    "data"
  ],
  "properties": {
    "specversion": { "const": "1.0" },
    "id": { "type": "string", "format": "uuid" },
    "type": { "type": "string", "pattern": "^jarvis\\.[a-z0-9_.-]+\\.v[0-9]+$" },
    "source": { "type": "string" },
    "subject": { "type": ["string", "null"] },
    "time": { "type": "string", "format": "date-time" },
    "schema_version": { "type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$" },
    "correlation_id": { "type": ["string", "null"], "format": "uuid" },
    "causation_id": { "type": ["string", "null"], "format": "uuid" },
    "run_id": { "type": ["string", "null"], "format": "uuid" },
    "task_id": { "type": ["string", "null"], "format": "uuid" },
    "actor_id": { "type": ["string", "null"] },
    "risk_level": { "type": ["string", "null"], "enum": ["read", "local_write", "external_write", "destructive", null] },
    "data": { "type": "object" }
  },
  "additionalProperties": false
}
```

Use the following transport methods:

| Transport | Use | Serialization | Durability |
|---|---|---|---|
| HTTPS `POST /v1/goals` | Ingress commands from UI/CLI/automation | JSON | Durable once persisted |
| WebSocket `/v1/events` | Progress streaming to clients | JSON | Non-durable live stream |
| PostgreSQL `outbox_events` | Internal durable async delivery | JSON | Durable |
| Redis Streams `jarvis.events.*` | Optional later worker fan-out | JSON initially, MessagePack optional | Durable while retained |
| `*.jsonl.gz` archives | Long-term packet export | JSON Lines | Durable archived |

A **goal submitted** command should look like this:

```json
{
  "specversion": "1.0",
  "id": "c4c5635a-bd6a-4de1-a3d4-5356a1dc8a0c",
  "type": "jarvis.goal.submitted.v1",
  "source": "jarvis.interfaces.http_api",
  "subject": "goal/engine-design",
  "time": "2026-06-04T12:00:00Z",
  "schema_version": "1.0.0",
  "correlation_id": "c4c5635a-bd6a-4de1-a3d4-5356a1dc8a0c",
  "causation_id": null,
  "run_id": null,
  "task_id": null,
  "actor_id": "user:vikram",
  "risk_level": "read",
  "data": {
    "goal_id": "engine-design",
    "title": "Design a prototype single-cylinder engine",
    "objective": "Produce a requirements-backed concept design with assumptions, trade-offs, and verification checks.",
    "constraints": {
      "budget": "low",
      "compute": "limited",
      "autonomy_mode": "approval_required"
    },
    "acceptance_criteria": [
      "Requirements list exists",
      "At least three alternatives compared",
      "Assumptions explicitly listed",
      "Verification checklist included"
    ]
  }
}
```

A **tool action completed** event should look like this:

```json
{
  "specversion": "1.0",
  "id": "d2e2fd42-cf82-4926-b13c-5e98f16ebe6b",
  "type": "jarvis.action.completed.v1",
  "source": "jarvis.services.execution",
  "subject": "action/8b91b783-6f3b-4577-90f4-8e71bd6759cd",
  "time": "2026-06-04T12:03:22Z",
  "schema_version": "1.0.0",
  "correlation_id": "c4c5635a-bd6a-4de1-a3d4-5356a1dc8a0c",
  "causation_id": "9ac8a4d8-1d34-4f47-9375-8a4c8a8aae52",
  "run_id": "7740fd94-6915-4828-a226-bab80ab4b6bc",
  "task_id": "4fb8396e-05ee-4f5d-a48d-c44f53e48224",
  "actor_id": "agent:executor",
  "risk_level": "read",
  "data": {
    "action_id": "8b91b783-6f3b-4577-90f4-8e71bd6759cd",
    "tool_name": "research.web_search",
    "status": "succeeded",
    "duration_ms": 918,
    "artifact_ids": ["2b5b31d5-fb43-42af-9e34-cffdefbe0dad"],
    "summary": "Collected three primary references and one standards document."
  }
}
```

The durable runtime schemas should live in `schemas/runtime/` and start as compact, explicit JSON Schemas like these:

```json
{
  "$id": "https://schemas.jarvis.local/runtime/run.v1.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["run_id", "user_id", "title", "status", "mode", "created_at"],
  "properties": {
    "run_id": { "type": "string", "format": "uuid" },
    "user_id": { "type": "string", "format": "uuid" },
    "title": { "type": "string" },
    "objective": { "type": "string" },
    "status": { "type": "string", "enum": ["draft", "planning", "running", "waiting_approval", "verifying", "done", "failed", "cancelled"] },
    "mode": { "type": "string", "enum": ["chat", "voice", "cli", "api"] },
    "constraints": { "type": "object" },
    "acceptance_criteria": { "type": "array", "items": { "type": "string" } },
    "created_at": { "type": "string", "format": "date-time" },
    "updated_at": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

```json
{
  "$id": "https://schemas.jarvis.local/runtime/plan.v1.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["plan_id", "run_id", "status", "tasks", "created_at"],
  "properties": {
    "plan_id": { "type": "string", "format": "uuid" },
    "run_id": { "type": "string", "format": "uuid" },
    "status": { "type": "string", "enum": ["draft", "approved", "active", "superseded", "done"] },
    "assumptions": { "type": "array", "items": { "type": "string" } },
    "open_questions": { "type": "array", "items": { "type": "string" } },
    "tasks": {
      "type": "array",
      "items": { "type": "string", "format": "uuid" }
    },
    "completion_tests": {
      "type": "array",
      "items": { "type": "string" }
    },
    "created_at": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

```json
{
  "$id": "https://schemas.jarvis.local/runtime/task.v1.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["task_id", "run_id", "title", "status", "priority", "created_at"],
  "properties": {
    "task_id": { "type": "string", "format": "uuid" },
    "run_id": { "type": "string", "format": "uuid" },
    "parent_task_id": { "type": ["string", "null"], "format": "uuid" },
    "title": { "type": "string" },
    "description": { "type": "string" },
    "status": { "type": "string", "enum": ["draft", "ready", "blocked", "waiting_approval", "running", "waiting_input", "verifying", "done", "failed", "cancelled"] },
    "priority": { "type": "integer", "minimum": 0, "maximum": 100 },
    "depends_on": { "type": "array", "items": { "type": "string", "format": "uuid" } },
    "inputs": { "type": "object" },
    "acceptance_criteria": { "type": "array", "items": { "type": "string" } },
    "approval_policy": { "type": "string", "enum": ["none", "suggest", "explicit", "always"] },
    "created_at": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

```json
{
  "$id": "https://schemas.jarvis.local/runtime/action.v1.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["action_id", "task_id", "kind", "status", "idempotency_key", "created_at"],
  "properties": {
    "action_id": { "type": "string", "format": "uuid" },
    "task_id": { "type": "string", "format": "uuid" },
    "kind": { "type": "string", "enum": ["llm_call", "tool_call", "shell_exec", "code_run", "file_write", "ask_user", "verify"] },
    "tool_name": { "type": ["string", "null"] },
    "arguments": { "type": "object" },
    "status": { "type": "string", "enum": ["proposed", "approved", "running", "succeeded", "failed", "cancelled"] },
    "risk_level": { "type": "string", "enum": ["read", "local_write", "external_write", "destructive"] },
    "idempotency_key": { "type": "string" },
    "approval_id": { "type": ["string", "null"], "format": "uuid" },
    "created_at": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

```json
{
  "$id": "https://schemas.jarvis.local/runtime/execution_trace.v1.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["trace_id", "run_id", "steps"],
  "properties": {
    "trace_id": { "type": "string", "format": "uuid" },
    "run_id": { "type": "string", "format": "uuid" },
    "steps": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["step_id", "at", "kind", "packet_type"],
        "properties": {
          "step_id": { "type": "string", "format": "uuid" },
          "at": { "type": "string", "format": "date-time" },
          "kind": { "type": "string", "enum": ["thought", "tool", "artifact", "verification", "approval", "error"] },
          "packet_type": { "type": "string" },
          "summary": { "type": "string" },
          "artifact_ids": { "type": "array", "items": { "type": "string", "format": "uuid" } },
          "metrics": { "type": "object" }
        },
        "additionalProperties": false
      }
    }
  },
  "additionalProperties": false
}
```

```json
{
  "$id": "https://schemas.jarvis.local/runtime/verification_result.v1.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["verification_id", "subject_kind", "subject_id", "overall_status", "checks"],
  "properties": {
    "verification_id": { "type": "string", "format": "uuid" },
    "subject_kind": { "type": "string", "enum": ["task", "run", "artifact"] },
    "subject_id": { "type": "string", "format": "uuid" },
    "overall_status": { "type": "string", "enum": ["pass", "fail", "inconclusive"] },
    "score": { "type": ["number", "null"] },
    "checks": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["name", "status"],
        "properties": {
          "name": { "type": "string" },
          "status": { "type": "string", "enum": ["pass", "fail", "skip", "error"] },
          "evidence": { "type": "array", "items": { "type": "string" } },
          "details": { "type": "object" }
        },
        "additionalProperties": false
      }
    }
  },
  "additionalProperties": false
}
```

```json
{
  "$id": "https://schemas.jarvis.local/runtime/artifact.v1.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["artifact_id", "kind", "uri", "mime_type", "sha256", "created_at"],
  "properties": {
    "artifact_id": { "type": "string", "format": "uuid" },
    "kind": { "type": "string", "enum": ["document", "code", "dataset", "image", "audio", "model", "report", "trace", "memory_snapshot"] },
    "uri": { "type": "string" },
    "mime_type": { "type": "string" },
    "sha256": { "type": "string" },
    "bytes": { "type": ["integer", "null"], "minimum": 0 },
    "producer_kind": { "type": ["string", "null"] },
    "producer_id": { "type": ["string", "null"], "format": "uuid" },
    "metadata": { "type": "object" },
    "retention_class": { "type": "string", "enum": ["ephemeral", "standard", "archive"] },
    "created_at": { "type": "string", "format": "date-time" }
  },
  "additionalProperties": false
}
```

For versioning, use this rule set:

| Rule | Policy |
|---|---|
| Envelope version | Keep `specversion="1.0"` stable |
| Entity schema version | Semantic version in `schema_version` |
| Minor change | Additive fields only; old readers must ignore them |
| Major change | New `$id` plus new packet `type` suffix, e.g. `jarvis.task.updated.v2` |
| DB migration | One Alembic revision per schema major/minor change |
| Backfill | Never mutate packet archives; transform on read or via replay jobs |

## Storage and memory architecture

For the long-term target, use **PostgreSQL as the source of truth**. PostgreSQL natively supports `jsonb`, GIN indexing for JSON and composite values, full-text search via `tsvector`/`tsquery`, and declarative partitioning. `pgvector` adds vector storage and approximate indexes such as HNSW and IVFFlat. That combination is strong enough that a solo developer can avoid operating a separate vector database for a long time. citeturn3search0turn3search4turn19search6turn19search10turn19search1turn24search0turn3search1

If the current project already uses SQLite, keep it briefly behind repository adapters while you refactor, because SQLite already offers FTS5 and JSON functionality. But do **not** make `sqlite-vec` the long-term core memory store for this project: its own documentation still flags it as pre-v1 and breaking-change-prone. Use that only as a compatibility bridge or local prototype layer. citeturn23search0turn23search1turn9search0turn9search16

Assume a **single active retrieval embedding model** at a time. The DDL below uses `vector(512)` and assumes a local `nomic-embed-text-v1.5` deployment truncated to 512 dimensions, which the official model card explicitly supports through Matryoshka-style dimensionality reduction. If you later want multiple embedding dimensions simultaneously, split them into versioned embedding tables rather than making the base schema ambiguous. citeturn27view0

```sql
create extension if not exists vector;

create table users (
    user_id uuid primary key,
    handle text not null unique,
    display_name text,
    locale text not null default 'en-US',
    timezone text not null default 'Asia/Kolkata',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table user_preferences (
    preference_id uuid primary key,
    user_id uuid not null references users(user_id),
    pref_key text not null,
    pref_value_json jsonb not null default '{}'::jsonb,
    source text not null default 'explicit',
    confidence double precision not null default 1.0,
    updated_at timestamptz not null default now(),
    unique (user_id, pref_key)
);

create table sessions (
    session_id uuid primary key,
    user_id uuid not null references users(user_id),
    channel text not null check (channel in ('chat', 'voice', 'cli', 'api')),
    title text,
    started_at timestamptz not null default now(),
    ended_at timestamptz
);

create table runs (
    run_id uuid primary key,
    session_id uuid references sessions(session_id),
    user_id uuid not null references users(user_id),
    title text not null,
    objective text not null,
    status text not null check (status in ('draft', 'planning', 'running', 'waiting_approval', 'verifying', 'done', 'failed', 'cancelled')),
    mode text not null,
    constraints_json jsonb not null default '{}'::jsonb,
    acceptance_json jsonb not null default '[]'::jsonb,
    plan_revision int not null default 0,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    closed_at timestamptz
);

create table plans (
    plan_id uuid primary key,
    run_id uuid not null references runs(run_id),
    revision int not null,
    status text not null check (status in ('draft', 'approved', 'active', 'superseded', 'done')),
    assumptions_json jsonb not null default '[]'::jsonb,
    open_questions_json jsonb not null default '[]'::jsonb,
    completion_tests_json jsonb not null default '[]'::jsonb,
    plan_doc jsonb not null,
    created_at timestamptz not null default now(),
    unique (run_id, revision)
);

create table tasks (
    task_id uuid primary key,
    run_id uuid not null references runs(run_id),
    plan_id uuid not null references plans(plan_id),
    parent_task_id uuid references tasks(task_id),
    title text not null,
    description text,
    status text not null check (status in ('draft', 'ready', 'blocked', 'waiting_approval', 'running', 'waiting_input', 'verifying', 'done', 'failed', 'cancelled')),
    priority int not null default 50,
    approval_policy text not null default 'explicit',
    inputs_json jsonb not null default '{}'::jsonb,
    acceptance_json jsonb not null default '[]'::jsonb,
    depends_on_json jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    due_at timestamptz
);

create table actions (
    action_id uuid primary key,
    task_id uuid not null references tasks(task_id),
    run_id uuid not null references runs(run_id),
    kind text not null check (kind in ('llm_call', 'tool_call', 'shell_exec', 'code_run', 'file_write', 'ask_user', 'verify')),
    tool_name text,
    status text not null check (status in ('proposed', 'approved', 'running', 'succeeded', 'failed', 'cancelled')),
    risk_level text not null check (risk_level in ('read', 'local_write', 'external_write', 'destructive')),
    idempotency_key text not null,
    request_json jsonb not null,
    result_json jsonb,
    started_at timestamptz,
    finished_at timestamptz,
    created_at timestamptz not null default now(),
    unique (idempotency_key)
);

create table approvals (
    approval_id uuid primary key,
    action_id uuid not null references actions(action_id),
    requested_by text not null,
    decision text not null check (decision in ('pending', 'approved', 'rejected', 'expired')),
    rationale text,
    decided_at timestamptz,
    created_at timestamptz not null default now()
);

create table verification_results (
    verification_id uuid primary key,
    subject_kind text not null check (subject_kind in ('task', 'run', 'artifact')),
    subject_id uuid not null,
    overall_status text not null check (overall_status in ('pass', 'fail', 'inconclusive')),
    score double precision,
    checks_json jsonb not null,
    created_at timestamptz not null default now()
);
```

```sql
create table artifacts (
    artifact_id uuid primary key,
    run_id uuid references runs(run_id),
    task_id uuid references tasks(task_id),
    action_id uuid references actions(action_id),
    kind text not null check (kind in ('document', 'code', 'dataset', 'image', 'audio', 'model', 'report', 'trace', 'memory_snapshot')),
    uri text not null,
    mime_type text not null,
    sha256 text not null,
    bytes bigint,
    retention_class text not null default 'standard',
    metadata_json jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    unique (sha256)
);

create table memory_items (
    memory_id uuid primary key,
    user_id uuid not null references users(user_id),
    run_id uuid references runs(run_id),
    session_id uuid references sessions(session_id),
    memory_kind text not null check (memory_kind in ('working', 'episodic', 'semantic', 'profile', 'procedural')),
    scope text not null check (scope in ('session', 'run', 'user', 'project', 'global')),
    title text,
    content_text text,
    summary_text text,
    fact_json jsonb not null default '{}'::jsonb,
    source_event_ids uuid[] not null default '{}',
    confidence double precision not null default 0.5,
    valid_at timestamptz,
    expires_at timestamptz,
    superseded_by uuid references memory_items(memory_id),
    is_pinned boolean not null default false,
    tsv tsvector generated always as (
        to_tsvector('english', coalesce(title,'') || ' ' || coalesce(content_text,'') || ' ' || coalesce(summary_text,''))
    ) stored,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table memory_edges (
    edge_id uuid primary key,
    src_memory_id uuid not null references memory_items(memory_id),
    dst_memory_id uuid not null references memory_items(memory_id),
    relation text not null,
    weight double precision not null default 1.0,
    created_at timestamptz not null default now(),
    unique (src_memory_id, dst_memory_id, relation)
);

create table embeddings (
    embedding_id uuid primary key,
    owner_kind text not null check (owner_kind in ('memory', 'artifact', 'task', 'plan', 'event')),
    owner_id uuid not null,
    embedding_model text not null default 'nomic-embed-text-v1.5@512',
    embedding vector(512) not null,
    created_at timestamptz not null default now(),
    unique (owner_kind, owner_id, embedding_model)
);
```

```sql
create table event_log (
    event_id uuid not null,
    created_at timestamptz not null,
    packet_type text not null,
    run_id uuid,
    task_id uuid,
    actor_id text,
    payload_json jsonb not null,
    primary key (event_id, created_at)
) partition by range (created_at);

create table model_calls (
    model_call_id uuid not null,
    started_at timestamptz not null,
    finished_at timestamptz,
    run_id uuid,
    task_id uuid,
    provider text not null,
    model_name text not null,
    purpose text not null,
    token_usage_json jsonb,
    prompt_redacted_json jsonb,
    response_redacted_json jsonb,
    latency_ms int,
    cost_estimate numeric(12,6),
    primary key (model_call_id, started_at)
) partition by range (started_at);

create table tool_invocations (
    tool_call_id uuid not null,
    started_at timestamptz not null,
    finished_at timestamptz,
    run_id uuid,
    task_id uuid,
    tool_name text not null,
    status text not null,
    request_redacted_json jsonb,
    response_redacted_json jsonb,
    latency_ms int,
    primary key (tool_call_id, started_at)
) partition by range (started_at);

create table outbox_events (
    outbox_id bigserial primary key,
    packet_id uuid not null unique,
    packet_type text not null,
    payload_json jsonb not null,
    available_at timestamptz not null default now(),
    delivered_at timestamptz,
    attempts int not null default 0,
    last_error text
);
```

Add these indexes immediately:

```sql
create index idx_runs_user_status on runs (user_id, status, updated_at desc);
create index idx_tasks_run_status on tasks (run_id, status, priority desc, updated_at desc);
create index idx_actions_task_status on actions (task_id, status, created_at desc);
create index idx_approvals_action on approvals (action_id, decision);
create index idx_artifacts_run on artifacts (run_id, created_at desc);
create index idx_memory_items_kind_scope on memory_items (user_id, memory_kind, scope, created_at desc);
create index idx_memory_items_tsv on memory_items using gin (tsv);
create index idx_memory_items_fact_json on memory_items using gin (fact_json jsonb_path_ops);
create index idx_event_log_run on event_log (run_id, created_at desc);
create index idx_event_log_type on event_log (packet_type, created_at desc);
create index idx_event_log_payload on event_log using gin (payload_json);
create index idx_tool_invocations_run on tool_invocations (run_id, started_at desc);
create index idx_model_calls_run on model_calls (run_id, started_at desc);
create index idx_embeddings_hnsw on embeddings using hnsw (embedding vector_cosine_ops);
```

Those choices rely on PostgreSQL’s native `jsonb`, GIN, full-text, and partitioning features plus pgvector’s approximate indexes. citeturn3search0turn3search4turn19search10turn19search1turn24search0

The memory layer should evolve like this:

| Memory layer | Storage backend | TTL / retention | Retrieval strategy | Condensation policy |
|---|---|---|---|---|
| Working memory | `runs`, `tasks`, recent `event_log`, optional Redis cache | 24h after run closes; rebuildable | Always load current run, open tasks, latest approvals, latest trace summary | Re-summarize on every major task completion |
| Episodic memory | `memory_items(memory_kind='episodic')` + source event refs | Keep raw indefinitely unless user deletes; archive old embeddings if needed | Recency-weighted hybrid search over summaries + time filters + source references | Create one episode summary per closed task and one session summary per session |
| Semantic memory | `memory_items(memory_kind='semantic')` + `fact_json` + embeddings | Indefinite until superseded or invalidated | Exact slot lookup first, then hybrid search, then rerank | Nightly dedupe, contradiction detection, supersession |
| Profile memory | `memory_items(memory_kind='profile')` + `user_preferences` | Indefinite, but changes require explicit overwrite | Exact key lookup first; vector search only for fallback | Only promote explicit preferences or repeated confirmed patterns |
| Procedural memory | `memory_items(memory_kind='procedural')` + artifacts | Indefinite if linked to verified successful runs | Retrieval by tool/task type + semantic search + success score | Promote only after verified success, not after first attempt |

The retrieval policy should be **hybrid and provenance-preserving**. PostgreSQL full-text search gives lexical recall, pgvector gives semantic recall, and a local cross-encoder reranker can improve final ranking quality. SentenceTransformers documents the common retrieve-and-rerank pipeline explicitly, and long-context research plus LoCoMo strongly support keeping memory retrieval targeted instead of flooding the model with long transcripts. citeturn13search25turn13search14turn13search13turn2search2turn26academia13

Feature extraction should follow a staged pipeline:

1. Raw conversation/action/tool packets are appended to `event_log`.
2. Closed tasks generate one episodic summary artifact.
3. An extraction pass proposes semantic facts, preferences, and candidate procedures.
4. A conflict resolver either supersedes older memory, lowers confidence, or asks for review.
5. Only verified, repeated, or user-confirmed procedures get promoted into procedural memory.

That mirrors the general direction of Generative Agents, MemGPT, Reflexion, Voyager, and Mem0: log everything, summarize selectively, retrieve dynamically, and promote stable abstractions only when they earn it. citeturn1search3turn2search0turn1search2turn25search0turn26academia11

The retention policy should be explicit:

| Data | Hot retention in DB | Archive policy | Purge policy |
|---|---|---|---|
| `event_log` | 90 days | Gzipped JSONL forever unless user chooses otherwise | User-request deletion |
| `model_calls` prompts/responses | 30 days full redacted payloads | 365 days aggregate metrics only | Remove detailed payloads after 30 days |
| `tool_invocations` | 180 days | Summaries/metrics longer-term | Delete raw payloads after 180 days |
| Working memory | 24h after run close | None | Purge automatically |
| Episodic/semantic/profile/procedural memory | Indefinite by default | Periodic exports | User-request deletion or supersession |
| `outbox_events` | 14 days after delivery | None | Purge automatically |
| Artifacts | Standard/Archive class-dependent | Keep manifests indefinitely | Purge only when unreferenced and beyond retention |

## Implementation roadmap and test strategy

The realistic delivery strategy is a **multi-year staircase**, not a moonshot. The hard constraint is not model capability first; it is engineering surface area, safety, and eval quality. The order below is designed so that each phase produces a stable refactor seam and a usable assistant improvement.

```mermaid
gantt
    title Illustrative multi-year implementation cadence
    dateFormat  YYYY-MM-DD
    section Foundation
    Contracts and observability      :a1, 2026-07-01, 21d
    Runtime lifecycle                :a2, after a1, 35d
    section Execution
    Tools, approvals, sandbox        :a3, after a2, 28d
    section Memory
    Memory and retrieval             :a4, after a3, 42d
    section Quality
    Verification and artifacts       :a5, after a4, 42d
    section Interfaces
    Voice and local model stack      :a6, after a5, 28d
    section Improvement
    Learning, evals, proactivity     :a7, after a6, 49d
```

The implementation order should be:

| Phase | Goal | Scope | Estimated effort | Depends on | Minimal exit criteria |
|---|---|---|---|---|---|
| Foundation shell | Freeze contracts before behavior changes | Add Pydantic contracts, packet envelope, config module, telemetry, temporary legacy adapters | 3–4 person-weeks | None | Existing features still work through adapters; packets persisted; traces visible |
| Runtime lifecycle | Turn conversations into durable runs and tasks | Implement `Run`, `Plan`, `Task`, `Action` tables and `AgentRuntime`; no autonomy beyond planning yet | 4–6 person-weeks | Foundation shell | You can submit a goal, get a plan, track progress, pause/resume/cancel |
| Tools and approvals | Controlled execution | Tool registry, approval gate, policy service, Docker sandbox, artifact registration | 4–5 person-weeks | Runtime lifecycle | Read-only tasks execute automatically; write actions require approval; artifacts stored |
| Memory and retrieval | Persistent cross-session usefulness | Episodic summaries, semantic extraction, profile memory, hybrid retrieval, reranking | 5–7 person-weeks | Tools and approvals | Assistant recalls stable preferences and prior project state with provenance |
| Verification and artifacts | Completion over conversation | Verification service, completion tests, result scoring, report manifests, replay of outputs | 5–7 person-weeks | Memory and retrieval | Tasks can objectively pass/fail; run completion is verifier-driven |
| Voice and local stack | Natural interaction and offline baseline | Whisper STT, Piper TTS, local embedding service, optional local LLM router | 4–6 person-weeks | Runtime lifecycle plus Memory | Voice session can create and inspect runs; local fallbacks work |
| Learning and evals | Improve from use without model training | Reflection artifacts, skill promotion, regression suite, proactive suggestions with strict opt-in | 6–10 person-weeks | All earlier phases | Replay suite demonstrates measurable improvement without regressions |

The biggest testing mistake in an agent system is to wait until the end and rely on “manual chatting.” You need **unit tests, integration tests, end-to-end runs, property-based tests, and replay-based regression tests** from the start. Pytest makes parametrized tests easy, Hypothesis supports both property-based and stateful testing, and OpenTelemetry/Prometheus deserve phase-one integration so you can debug behavior later with trace evidence instead of guesswork. PROMETHEUS itself recommends making instrumentation integral to the code, not an afterthought. citeturn6search12turn7search0turn7search9turn6search14turn6search7

The minimum required tests for each phase should be:

| Phase | Unit tests | Integration tests | End-to-end tests | Property/stateful tests | Verification criteria and sample cases |
|---|---|---|---|---|---|
| Foundation shell | Contract validation, settings load, packet creation, redaction rules | DB connection, migration apply/rollback, telemetry startup | Existing legacy command still functions through new interface | Packet serialize/deserialize round-trip preserves IDs and `type` | Sample: malformed packet rejected; correlation IDs survive persistence |
| Runtime lifecycle | Plan/task status transitions, dependency resolution, `tick()` behavior | Insert run → plan → tasks → action proposals in DB | Submit one goal and resume it after process restart | Plan DAG is acyclic; no task can depend on unknown task; cancelled runs cannot reopen automatically | Sample: “research topic” goal produces plan and task graph; pause/resume unchanged |
| Tools and approvals | Risk classification, idempotency keys, sandbox request validation | Tool call persistence, approval decision updates action state, Docker execution path | Read-only research task auto-runs; file-write task pauses for approval | Same `idempotency_key` never creates duplicate side effects; destructive actions always require approval | Sample: file write without approval is blocked; repeated tool result does not duplicate artifact |
| Memory and retrieval | Memory extraction rules, supersession logic, confidence updates | Episodic summary creation, vector insert/update, full-text + vector hybrid query | Assistant remembers stated preference in later session and cites source item | Retrieval never returns expired memory; superseded memories are not highest-rank by default | Sample: “prefer concise answers” reused after restart; corrected preference overwrites old one |
| Verification and artifacts | Check aggregation, score computation, manifest generation | Artifact registration linked to action + task + verification | Coding task runs tests and produces pass/fail result plus artifact manifest | A task cannot become `done` if required checks fail; artifact hash must be stable across reads | Sample: report task fails if required citations count below threshold; coding task fails on test failure |
| Voice and local stack | STT/TTS adapter normalization, voice session state machine | Audio file → STT → runtime → TTS artifact | Spoken goal submission creates run and returns spoken summary | Voice session packets preserve causal order; empty-audio input yields no side effects | Sample: 10s audio creates run; interrupt command cancels speaking and returns current status |
| Learning and evals | Reflection scoring, skill promotion thresholds, replay-case serialization | Replay suite loads prior traces and compares outputs/verifications | Same benchmark set rerun monthly with drift report | For approved skill promotions, at least one replay case must improve while zero protected cases regress | Sample: repeated project-planning runs become shorter and still pass same verifier checks |

The **minimum viable test inventory** should include these concrete cases very early:

| Test case | Why it matters |
|---|---|
| Packet round-trip property test | Prevent silent schema drift |
| Plan graph acyclic test | Prevent impossible schedules |
| Approval gate enforcement test | Prevent unsafe tool execution |
| Idempotent action replay test | Prevent duplicate APIs/file writes |
| Memory supersession test | Prevent contradictory preferences |
| Retrieval provenance test | Prevent unsupported recalled facts |
| Run resume-after-restart test | Prove durability |
| Verification-gates-done test | Ensure “done” means objective completion |
| Regression replay from real user traces | Measure improvement over time |

For coding or artifact-heavy tasks, use **containerized reproducibility** whenever feasible. That mirrors how SWE-bench and SWE-agent frame reproducible software-agent evaluation and will save you from nondeterministic host-environment breakage later. citeturn11search11turn11search1turn15search0

## Build-vs-buy decisions, technical obstacles, and primary references

The most important build-vs-buy rule is simple: **buy intelligence, build control**. In other words, outsource expensive general reasoning to strong models, but keep runtime control, memory, verification, approvals, storage, and observability in your own codebase.

A practical split is:

| Component | Build locally | Outsource / use existing models | Recommendation |
|---|---|---|---|
| Orchestration runtime | Yes | No | Build yourself so runs, tasks, approvals, and memory remain portable |
| Heavy reasoning and planning | No | Yes | Use a frontier cloud model that can reason over tools and long tasks; keep behind `ChatModel` adapter citeturn18search0turn18search1 |
| Routine extraction/classification | Usually | Sometimes | Use rules or small local models first |
| Local inference | Yes | Optional | Use Ollama or `llama.cpp` for local fallback and privacy-sensitive transformations citeturn5search0turn5search1 |
| Embeddings | Yes | Optional | Prefer local embeddings; `nomic-embed-text-v1.5` supports 512-dim truncation, and BGE-small is a lighter alternative citeturn27view0turn13search1 |
| Reranking | Yes | Optional | Use a local cross-encoder only for top-k rerank to control cost citeturn13search25turn13search14 |
| STT | Yes | Optional | Whisper is the default local speech baseline citeturn5search2turn5search6 |
| TTS | Yes | Optional | Piper is practical for fast local TTS citeturn5search3 |
| Tool connector protocol | Yes | Use standard | Adopt MCP for interoperability instead of inventing a proprietary permanent tool protocol citeturn10search0turn10search2turn10search18 |
| Search/vector storage | Yes | Optional | Start with Postgres + pgvector; only add Qdrant if scale or multi-vector needs justify another service citeturn3search1turn24search0turn3search7 |
| Code execution | Yes | Optional | Local Docker sandbox first; optionally use cloud code interpreters for overflow or trusted workflows citeturn15search0turn18search5 |
| Web/file/computer tools | No | Yes, selectively | Existing model providers already ship high-value tools like web search, file search, and code interpreters citeturn18search1turn18search5turn18search7 |

The main technical obstacles are not mystical AI problems; they are system-engineering problems:

| Obstacle | Why it is hard | Mitigation |
|---|---|---|
| Long-horizon task drift | Models lose track of commitments over many steps | Persistent task graph, explicit acceptance criteria, verifier-owned completion |
| Memory corruption | Preferences and facts get duplicated, contradicted, or hallucinated | Keep raw source events, use supersession, require provenance, never overwrite without trace |
| Unsafe side effects | Shell, files, and APIs can do real damage | Risk tiers, approval gates, Docker sandbox, audit log, idempotency keys |
| Evaluation blindness | Systems appear useful until they subtly regress | Replay suites, benchmark tasks, property/stateful tests, metrics/traces |
| Context bloat | Token cost grows and recall worsens | Layered memory with targeted retrieval and reranking |
| Tool brittleness | Tool schemas or outputs drift and agents fail silently | Typed tool contracts, adapter tests, golden payload tests |
| Ops sprawl | Too many services overwhelm one developer | Modular monolith first; postpone extra infrastructure |
| Voice latency | Conversation feels broken if every turn waits on cloud loops | Keep STT/TTS local; stream partial status; shortcut simple commands locally |

There are also very clear design decisions worth copying from existing systems—and a few worth avoiding.

| System or source | Copy | Avoid |
|---|---|---|
| Anthropic effective agents | Start with workflows, escalate complexity only when needed citeturn0search0 | Defaulting to broad autonomous loops too early |
| LangGraph | Durable execution, shared state, human-in-the-loop checkpoints citeturn0search1turn17search18 | Letting framework graphs become your domain model |
| MCP | Standardized tools/resources/prompts boundary citeturn10search0turn10search2turn10search10 | Permanent proprietary action protocol |
| OpenAI Responses / Agents SDK | Tool-based model calls, stateful interactions, code/file/web tooling behind adapters citeturn18search0turn18search1turn18search5turn18search7 | Vendor-specific business objects in your core runtime |
| Claude Code | Permission modes, plan mode hooks, sandboxing, explicit approvals citeturn12search0turn12search20turn12search4turn12search8 | “bypass permissions” style defaults |
| Cursor | Plan mode and repo-aware code execution with reviewability citeturn12search1turn12search25 | Hiding state transitions or relying on vague completion criteria |
| GitHub Copilot cloud agent | Issue → plan → branch → diff → review artifact flow citeturn12search3turn12search19 | Background autonomy before you have reproducible infra and tests |
| Generative Agents / MemGPT / Mem0 | Layered memory, reflection, profile persistence, retrieval over replaying full history citeturn1search3turn2search0turn26academia11 | One giant vector dump or one giant transcript prompt |
| Reflexion / Voyager | Improve via reflections, environment feedback, reusable skills citeturn1search2turn25search0 | Treating every run as isolated with no structured learning |
| SWE-agent / SWE-bench | Artifact-centric coding loop with reproducible execution and evaluation citeturn11search1turn11search11 | Claiming coding competence without verifier-backed execution |
| AutoGen | Useful as a conceptual reference for agent composition citeturn0search2 | Basing a multi-year greenfield core on a repo now marked maintenance mode citeturn0search6 |

The most relevant primary references for your project are these:

| Reference | Why it matters |
|---|---|
| ReAct citeturn1search0 | The core reasoning-plus-action loop |
| Toolformer citeturn1search1 | Why tool-use belongs in the architecture |
| CRITIC citeturn11search2 | Verification through external feedback/tools |
| Reflexion citeturn1search2 | Learning from textual feedback without finetuning |
| Generative Agents citeturn1search3 | Long-lived memory + reflection + planning pattern |
| MemGPT citeturn2search0 | Memory hierarchy as an OS-style problem |
| Voyager citeturn25search0 | Skill library and lifelong improvement pattern |
| Lost in the Middle citeturn2search2 | Why long context alone is not enough |
| LoCoMo citeturn26academia13 | Why long-horizon conversational memory needs explicit architecture |
| LangGraph docs citeturn0search1turn17search18 | Durable runtime ideas for stateful agents |
| MCP specification/docs citeturn10search0turn10search2turn10search18 | Standard connector surface for tools and data |
| PostgreSQL + pgvector docs citeturn3search0turn19search0turn24search0 | Practical long-term storage foundation |
| Whisper and Piper citeturn5search2turn5search3 | Practical local voice stack |
| SentenceTransformers retrieve/rerank docs citeturn13search25turn13search14 | Practical retrieval architecture |
| Claude Code, Cursor, Copilot cloud agent docs citeturn12search0turn12search1turn12search3 | Best current examples of artifact-centric, approval-aware assistant behavior |

If I were implementing this from an existing Python codebase under your constraints, I would hold to four non-negotiable rules through every refactor: **persist state explicitly, verify outputs objectively, keep memory layered, and never let side effects outrun approvals**. Everything else—models, frameworks, even tool protocols—can evolve behind those boundaries.