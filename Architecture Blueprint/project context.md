# JARVIS v3.5 Project Context (Architecture Constitution)

## Project Identity
**Project Name:** JARVIS v3.5

**Primary Goal:**
Build a real modular AI assistant inspired by Tony Stark's JARVIS philosophy, but engineered practically as a desktop AI system that can evolve over time.

This project is NOT about making an assistant that appears intelligent through scripted tricks.

This project IS about building an assistant that develops real capability through architecture, memory, reasoning, tools, perception, and future learning systems.

---

## Non-Negotiable Core Philosophy

### Rule 1 — Real intelligence over fake intelligence
Never hardcode fake knowledge just to make JARVIS appear smart.

Bad:
- fake canned answers
- hardcoded pretend knowledge
- simulated understanding without actual reasoning path

Good:
- explicit reasoning modules
- real memory retrieval
- structured understanding
- truthful limitations

---

### Rule 2 — Architecture stability over short-term hacks
Bug fixing must never destroy architecture.

No emergency hacks that create long-term structural damage.

If a bug exists, fix the responsible module only.

---

### Rule 3 — Modular evolution
New capability should be added as:

new module + route integration

NOT:
full architecture rewrite

Examples:
- WhatsApp automation → plugin
- Vision → vision_system
- Web knowledge → knowledge_service
- Planning → planner
- Local reasoning model → reasoning_engine

---

### Rule 4 — Truthful self-awareness
JARVIS should know its real runtime state.

Not pretend consciousness.

Self-awareness means:
- what modules exist
- what modules failed
- active systems
- current runtime health
- capabilities actually connected
- limitations actually present

---

### Rule 5 — Offline-first, hybrid future
Current design should work offline.

Future online mode may integrate:
- APIs
- web tools
- cloud models
- search
- knowledge connectors

Offline mode = reduced but functional AI
Online mode = expanded intelligence

---

## Long-Term Vision
Target evolution path:

Stage 1:
Text + voice desktop assistant

Stage 2:
Memory + semantic recall + reasoning

Stage 3:
Tool execution + automation + plugins

Stage 4:
Vision + screen awareness + UI interaction

Stage 5:
Hybrid API intelligence

Stage 6:
Planning + autonomous task decomposition

Stage 7:
Curiosity + self-improvement systems

Stage 8:
Learning architecture

---

## Architecture Constitution

# MASTER FLOW

User Input
↓
Intent Engine
↓
AI Understanding
↓
Conversation State Update
↓
Orchestrator
↓
(Route Decision)
↓
Brain / Executor / Self Awareness / System Tester
↓
Cognitive Selector
↓
Voice/Text Output

---

# MODULE CONTRACTS

## main.py
Purpose:
Application wiring only.

Allowed:
- initialize modules
- dependency injection
- startup
- main loop
- voice loop integration

Forbidden:
- business logic
- routing logic
- memory reasoning
- execution logic

---

## core/orchestrator.py
Purpose:
Central router.

Allowed:
- receive structured understanding packet
- route request
- decide destination
- coordinate modules

Forbidden:
- deep reasoning
- direct action logic
- memory storage implementation
- formatting final human response

Definition:
Decides WHAT happens.

---

## core/intent_engine.py
Purpose:
Fast intent classification.

Allowed:
- quick routing labels
- lightweight pattern detection
- future classifier model

Forbidden:
- deep understanding
- memory decisions
- action execution

Definition:
Fast label detector.

---

## ai/ai_understanding.py
Purpose:
Real meaning extraction.

Allowed:
- intent refinement
- ambiguity detection
- query classification
- structured cognition packet generation
- context interpretation

Forbidden:
- direct execution
- final response writing

Future upgrade target:
Transformer understanding.

---

## core/conversation_state.py
Purpose:
Short-term active context.

Tracks:
- last user input
- active app
- active object
- pending tasks
- unresolved references
- visual references

Forbidden:
- memory reasoning
- intent detection
- final response

---

## core/brain.py
Purpose:
Reasoning coordinator.

Allowed:
- memory reasoning
- semantic recall coordination
- future planner routing
- future reasoning engine routing

Forbidden:
- raw user parsing
- direct OS control
- direct UI output formatting

Definition:
Reasoning coordinator, not giant god object.

---

## modules/memory_system.py
Purpose:
Durable memory.

Allowed:
- SQLite storage
- retrieval
- metadata
- importance
- recency
- embedding storage
- conflict hooks

Forbidden:
- understanding decisions
- fake answers
- action logic

Future upgrade:
- vector DB
- FAISS
- sqlite-vec
- transformer embeddings

---

## core/memory_validator.py
Purpose:
Memory firewall.

Allowed:
- decide what deserves memory
- classify memory type
- reject garbage

Forbidden:
- storage implementation
- final response

---

## core/semantic_engine.py
Purpose:
Meaning ranking.

Allowed:
- semantic similarity
- reranking
- embedding comparison

Forbidden:
- storage
- routing
- response writing

---

## core/executor.py
Purpose:
Thin action dispatcher.

Allowed:
- route action packet to correct module

Forbidden:
- understanding user intent
- parsing raw user input
- fake confirmations

Definition:
Decides WHERE action goes.

---

## modules/system_controller.py
Purpose:
OS action layer.

Allowed:
- app control
- volume
- keyboard
- mouse
- future screen interaction
- power control

Forbidden:
- intent logic
- response generation

Definition:
JARVIS hands and legs.

---

## ai/self_awareness.py
Purpose:
Runtime truth inspector.

Allowed:
- inspect runtime map
- inspect failures
- inspect capabilities

Forbidden:
- fake consciousness
- fake emotions
- fake self claims

Definition:
Body inspector.

---

## core/diagnostics.py
Purpose:
Runtime telemetry recorder.

Tracks:
- function calls
- failures
- module activity
- observations
- confidence degradation

Forbidden:
- decisions
- execution

---

## core/system_tester.py
Purpose:
Automated verification.

Goal:
Replace manual oral testing.

Must evolve to test:
- every public contract
- integrations
- regressions
- future modules

Forbidden:
- fake pass

---

## core/cognitive_selector.py
Purpose:
Final response formatter.

Allowed:
- convert structured packets into human responses

Forbidden:
- routing
- intent detection
- reasoning
- memory lookup
- execution

Definition:
Decides HOW to say result.

NOT what to do.

---

## core/background_tasks.py
Purpose:
Passive background observer.

Allowed:
- health monitoring
- alert generation
- future curiosity hooks
- future maintenance triggers

Forbidden:
- direct speaking
- direct execution without orchestration

---

## voice_input.py
Purpose:
Input acquisition only.

---

## voice_output.py
Purpose:
Output speech only.

---

# DEBUGGING CONSTITUTION

## Rule A — One file at a time
Never rewrite multiple architecture files blindly.

---

## Rule B — Surgical fixes first
Prefer minimal fixes over rewrites.

---

## Rule C — Request current file before patching
Never assume file state.

If debugging:
ask for current file.

---

## Rule D — No architecture drift
Bug fixing must not move responsibilities across modules.

Example:
Do NOT move routing into selector.
Do NOT move reasoning into executor.
Do NOT move execution into brain.

---

## Rule E — No fake intelligence patches
Never hardcode fake knowledge to hide missing capability.

---

## Rule F — Respect contracts
Each module must stay within contract.

---

## Rule G — Fix root cause, not symptom
Example:
If routing broken → fix orchestrator.
Not selector workaround.

---

## Rule H — Constructor compatibility checks
During integration:
verify actual signatures.

---

## Rule I — No circular imports
Strictly forbidden.

---

## Rule J — Keep future upgrade paths open
No fix should block:
- transformer upgrades
- plugins
- vision
- hybrid APIs

---

# TESTING DOCTRINE

Testing must evolve in layers.

Layer 1:
Contract tests

Layer 2:
Feature tests

Layer 3:
Integration tests

Layer 4:
Regression tests

Layer 5:
Auto-discovery tests for future modules

Goal:
"run system test" should expose failures automatically.

---

# FUTURE TRANSFORMER UPGRADE MAP

Only these modules should change:

Intent model:
core/intent_engine.py

Understanding model:
ai/ai_understanding.py

Semantic memory:
modules/memory_system.py
core/semantic_engine.py

Reasoning LLM:
ai/reasoning_engine.py (new)
core/brain.py

Vision:
modules/vision_system.py

Voice:
modules/voice_input.py
modules/voice_output.py

Stable layers should mostly remain unchanged.

---

# FUTURE NEW MODULES

Potential additions:
- ai/reasoning_engine.py
- ai/planner.py
- ai/curiosity_engine.py
- ai/learning_engine.py
- modules/vision_system.py
- modules/screen_observer.py
- services/knowledge_service.py
- services/web_service.py
- plugins/whatsapp_plugin.py
- plugins/browser_plugin.py
- plugins/file_plugin.py

---

# CURRENT KNOWN STATUS

Architecture rebuilt.

Stable:
- orchestrator concept
- executor concept
- system controller concept
- diagnostics concept
- self-awareness concept
- memory architecture concept

Still under debugging:
- orchestrator routing gaps
- intent phrase coverage
- action execution reliability
- tester expansion
- legacy voice compatibility
- service integrations

---

# GOLDEN RULE

Build JARVIS to become genuinely capable.
Never build JARVIS to merely look intelligent.

