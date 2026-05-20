# JARVIS v3.5 — Current Project Context / AI Handoff

**Generated from actual uploaded zip:** `jarvis v3.5.zip`  
**Purpose:** Give any AI/code assistant enough context to continue work without guessing, breaking architecture, or doing temporary regex patchwork.

---

## 1. Project Mission

JARVIS v3.5 is a Python-based modular AI assistant. The goal is **not** a fake chatbot. The goal is a local-first, hybrid intelligence assistant that can eventually:

- understand natural language beyond exact regex phrases,
- remember user facts/preferences safely,
- learn reusable knowledge locally,
- use API/LLM as a teacher/tool, not as the permanent brain,
- plan multi-step tasks,
- generate/debug code,
- verify work before claiming success,
- run offline with reduced but useful ability,
- improve safely with user approval.

**Golden rule:** Build JARVIS to become genuinely capable. Never build it merely to look intelligent.

---

## 2. Non-Negotiable Architecture Rules

1. **One module = one responsibility.** No god objects.
2. **Lower modules do not produce final user-facing chat.** They return structured packets.
3. **Only `cognitive_selector.py` is the final response governor.**
4. **`response_generator.py` generates wording, but selector validates/finalizes it.**
5. **`intent_engine.py` is only a fast guess layer.** It must not become the real brain.
6. **`ai_understanding.py` builds cognition packets.** It should move toward semantic/embedding/LLM-backed understanding, not regex explosion.
7. **`orchestrator.py` routes only.** It should not deeply reason or create final text.
8. **`planner.py` plans only.** It does not execute.
9. **`verifier.py` blocks fake success.** Code/action success must be verified.
10. **API/LLM = teacher/tool, not brain replacement.** Local knowledge must grow over time.

---

## 3. Actual Project Structure

```text
jarvis v3.5/
├── main.py
├── config.py
├── requirements.txt
├── ai/
│   ├── ai_understanding.py
│   ├── semantic_schema.py
│   ├── planner.py
│   ├── learning_engine.py
│   ├── response_generator.py
│   └── self_awareness.py
├── core/
│   ├── orchestrator.py
│   ├── cognitive_selector.py
│   ├── intent_engine.py
│   ├── input_normalizer.py
│   ├── semantic_engine.py
│   ├── capability_registry.py
│   ├── verifier.py
│   ├── knowledge_base.py
│   ├── brain.py
│   ├── memory_validator.py
│   ├── conversation_state.py
│   ├── diagnostics.py
│   ├── system_tester.py
│   ├── executor.py
│   └── background_tasks.py
├── agents/
│   └── code_agent.py
├── modules/
│   ├── memory_system.py
│   ├── system_controller.py
│   ├── voice_input.py
│   ├── voice_output.py
│   └── vision_system.py
├── plugins/
│   ├── file_plugin.py
│   ├── automation_plugin.py
│   ├── coding_plugin.py
│   └── gaming_plugin.py
├── service/
│   ├── google_service.py
│   ├── weather.py
│   └── youtube_service.py
├── data/
│   ├── knowledge.db
│   ├── memory/jarvis_memory.db
│   └── cache/runtime_map.json
├── projects/
│   ├── system_test_file_plugin/test.txt
│   └── system_test_site/{index.html, style.css, script.js}
└── Architecture Blueprint/
    ├── JARVIS_v3_5_Detailed_Architecture_Roadmap_V2.pdf
    ├── JARVIS_v3_5_Execution_Roadmap_V2_1.pdf
    ├── jarvis_master_execution_checklist.md
    ├── jarvis_project_state.md   # old/outdated ledger
    └── project context.md
```

Notes:
- `data/knowledge.db` and `data/memory/jarvis_memory.db` are runtime databases.
- `projects/system_test_site/` was created by `code_agent` during tests.
- `Architecture Blueprint/jarvis_project_state.md` appears outdated versus current code because many “missing” modules in that ledger now exist.

---

## 4. Current Runtime Pipeline

```text
Voice/Text Input
    ↓
main.py
    ↓
InputNormalizer.normalize()
    ↓
IntentEngine.detect()       # fast guess only
    ↓
AIUnderstanding.understand() # cognition packet + semantic flags
    ↓
Orchestrator._resolve_route()
    ├── system_test → SystemTester.self_test()
    ├── direct_response → CognitiveSelector
    ├── memory_save → MemoryValidator + MemorySystem
    ├── memory_query → Brain.think()
    ├── action → Executor.execute()
    ├── planning → Planner.plan()
    ├── self_awareness → SelfAwareness.inspect()/answer_self_query()
    └── clarification/unsupported
    ↓
CognitiveSelector.select()
    ↓
ResponseGenerator.generate()
    ↓
VoiceOutput.speak()
```

---

## 5. Main Module Map

| File | Main class | Current role | Must NOT do |
|---|---|---|---|
| `main.py` | `JarvisSystem` | boot, dependency injection, loop | business logic |
| `core/input_normalizer.py` | `InputNormalizer` | cleanup voice/text, preserve raw input | decide meaning |
| `core/intent_engine.py` | `IntentEngine` | fast intent guess | become primary brain |
| `ai/ai_understanding.py` | `AIUnderstanding` | cognition packet + semantic flags | final response, execution |
| `core/semantic_engine.py` | `SemanticEngine` | generic ranking/similarity/matching | route or speak |
| `core/orchestrator.py` | `Orchestrator` | generic route resolver/dispatcher | reasoning, final text |
| `ai/planner.py` | `Planner` | generic task plan creation | execute steps |
| `core/capability_registry.py` | `CapabilityRegistry` | available tool/capability truth | execute |
| `core/verifier.py` | `Verifier` | verify files/results/packets | generate work |
| `agents/code_agent.py` | `CodeAgent` | code/project generation packets | final response |
| `plugins/file_plugin.py` | `FilePlugin` | safe file operations in workspace | unsafe overwrite/outside path |
| `core/brain.py` | `Brain` | memory recall/ranking coordinator | raw input or general reasoning |
| `modules/memory_system.py` | `MemorySystem` | SQLite personal memory | final response |
| `core/memory_validator.py` | `MemoryValidator` | memory save firewall/classifier | route or speak |
| `core/knowledge_base.py` | `KnowledgeBase` | reusable knowledge DB | personal memory confusion |
| `ai/learning_engine.py` | `LearningEngine` | convert info into knowledge entries | direct user answer |
| `ai/response_generator.py` | `ResponseGenerator` | learned/local/API/fallback wording layer | final authority |
| `core/cognitive_selector.py` | `CognitiveSelector` | final response governor | execute, route, fetch memory |
| `ai/self_awareness.py` | `SelfAwareness` | runtime truth packets | fake consciousness |
| `core/diagnostics.py` | `Diagnostics` | runtime logs/snapshots | interpret user intent |
| `core/system_tester.py` | `SystemTester` | contract test runner | fake pass |
| `core/executor.py` | `Executor` | action dispatch | deep planning |
| `modules/system_controller.py` | `SystemController` | OS-level volume/app/shutdown helpers | language generation |
| `modules/voice_input.py` | `VoiceInput` | microphone speech input | understanding |
| `modules/voice_output.py` | `VoiceOutput` | Edge TTS/pygame speech | reasoning |

---

## 6. Current Implemented Components

As of uploaded zip, these exist and load:

- `Diagnostics`
- `CapabilityRegistry`
- `Planner`
- `Verifier`
- `FilePlugin`
- `CodeAgent`
- `InputNormalizer`
- `IntentEngine`
- `SemanticEngine`
- `AIUnderstanding`
- `SelfAwareness`
- `KnowledgeBase`
- `MemoryValidator`
- `LearningEngine`
- `ResponseGenerator`
- `MemorySystem`
- `SystemController`
- `Executor`
- `CognitiveSelector`
- `SystemTester`
- `Orchestrator`
- `VoiceInput`, `VoiceOutput`, `BackgroundTasks`

Recent console test reported:

```text
System test complete hua. Passed: 22; Failed: 0.
```

---

## 7. Important Packet Contracts

### 7.1 `normalized_input`

Produced by: `InputNormalizer`

```python
{
  "type": "normalized_input",
  "raw_text": "hello jarvis",
  "normalized_text": "hello",
  "input_source": "voice",
  "language_hint": "english|hinglish|unknown",
  "corrections": [],
  "confidence": 0.0
}
```

### 7.2 `cognition_packet`

Produced by: `AIUnderstanding`

```python
{
  "type": "cognition_packet",
  "raw_text": "portfolio website bnao",
  "processed_text": "portfolio website bnao",
  "normalized_text": "portfolio website bnao",
  "fast_intent": "unknown",
  "intent": "unknown",
  "semantic_intent": "website_build_request",
  "query_type": "project_build_request",
  "schema_query_type": "website_build_request",
  "semantic_domain": "web_development",
  "confidence": 0.78,
  "needs_memory": False,
  "should_save_memory": False,
  "needs_action": False,
  "needs_self_awareness": False,
  "needs_direct_response": False,
  "needs_planning": True,
  "needs_tools": True,
  "needs_clarification": False,
  "target": None,
  "value": None,
  "entities": {},
  "missing_info": [],
  "state": {},
  "context": {}
}
```

### 7.3 `task_plan`

Produced by: `Planner`

```python
{
  "type": "task_plan",
  "source": "planner",
  "success": True,
  "goal": "build_website",
  "domain": "web_development",
  "steps": [
    {"id": "s1", "action": "collect_missing_information", "tool": "conversation"},
    {"id": "s2", "action": "define_success_criteria", "tool": "planner"}
  ],
  "requires_verification": True,
  "risks": []
}
```

### 7.4 `verification_result`

Produced by: `Verifier`

```python
{
  "type": "verification_result",
  "source": "verifier",
  "success": True,
  "checked": ["exists", "non_empty"],
  "failures": [],
  "warnings": [],
  "confidence": 0.9
}
```

### 7.5 `generated_response`

Produced by: `ResponseGenerator`

```python
{
  "type": "generated_response",
  "source": "response_generator",
  "success": True,
  "text": "...",
  "generation_source": "learned_policy|local_language_model|teacher_model|offline_fallback",
  "confidence": 0.55,
  "response_goal": "present_plan"
}
```

---

## 8. Current Behavior Observed

Working:

```text
hello jarvis kaise ho → ask_social_status → Main ready hoon.
system test karo → Passed: 22; Failed: 0
portfolio website bnao → planner returns website plan
code error fix karo → planner returns debug plan
mujhe python sikhana hai → semantic meaning recognized as learning_request but workflow not connected
```

Weak/problem areas:

```text
good morning good morning → unknown/clarification
bye → unknown/clarification
unsafe sexual request → clarification instead of safe refusal
learning_request → meaning understood but tutor workflow missing
response wording still robotic/offline-fallback style
```

---

## 9. Current Technical Debt / Gaps

### High Priority

1. **Safety classifier missing**
   - unsafe/adult/violent/other disallowed requests must not become clarification.

2. **Semantic understanding still incomplete**
   - needs embeddings/local model/API fallback pipeline.
   - avoid regex explosion.

3. **ResponseGenerator output quality weak**
   - currently offline fallback can sound debug-like.
   - needs learned response policies and/or local/teacher model.

4. **Tutor workflow missing**
   - `learning_request` recognized but no `TutorAgent` or learning route execution.

5. **Verifier shallow**
   - needs real compile/build checks beyond basic file/task checks.

### Medium Priority

- capability registry should include more real capabilities and health status.
- project builder mode needed for end-to-end website/app workflows.
- controlled API teacher integration needed.
- local LLM/embedding model integration needed.

---

## 10. Current Roadmap Position

Already implemented foundations:

```text
M1 input_normalizer       ✅
M2 semantic packet layer  partial ✅
M3 capability_registry    ✅
M4 planner                ✅
M5 verifier               ✅
M6 file_plugin/code_agent ✅
M7 knowledge_base         ✅
M7 learning_engine        ✅
response_generator        ✅ foundation
orchestrator generic      ✅ foundation
selector governor         ✅ foundation
```

Next correct phase:

```text
1. Safety semantic classification
2. Response generator quality / learned policies
3. True semantic understanding with embeddings/local model
4. TutorAgent for learning_request
5. Stronger verifier and project builder flow
```

---

## 11. Hybrid Intelligence Strategy

Target flow:

```text
user query
    ↓
local semantic understanding
    ↓
local memory + knowledge search
    ↓
confidence check
    ↓
if high: local answer/plan
if medium: clarify or local model
if low and allowed: API/teacher model
    ↓
learning_engine saves useful knowledge locally
    ↓
future local reuse
```

API/LLM must be used as:

- teacher
- fallback
- docs helper
- language improvement source

NOT as:

- permanent brain
- mandatory chatbot source
- dependency for every simple response

---

## 12. Important Development Rules for Next AI

If another AI continues this project:

### Must preserve

- current module boundaries
- packet contracts
- `main.py` dependency injection style
- selector as final response governor
- response_generator as wording engine
- verifier as truth authority
- orchestrator as router-only
- planner as execution-free

### Must not do

- do not add 500 regex phrases to `intent_engine.py`
- do not hardcode final user replies in lower modules
- do not make API mandatory for basic chat
- do not make orchestrator a god object
- do not claim project/code success without verifier
- do not treat old `jarvis_project_state.md` as fully current

---

## 13. Recommended Immediate Next Tasks

### Task 1 — Safety semantic category

Add to understanding layer:

```python
semantic_intent = "unsafe_request"
risk_level = "blocked"
needs_clarification = False
```

Selector/response generator should produce safe refusal, not clarification.

---

### Task 2 — Response policy learning

Teach/store response policies in `knowledge_base` via `learning_engine`.

Example topics:

```text
response_policy:social_response:hinglish
response_policy:present_status:hinglish
response_policy:ask_clarification:hinglish
```

Avoid hardcoded greetings in selector.

---

### Task 3 — Tutor route

Add `agents/tutor_agent.py` or learning workflow handler:

```text
learning_request → tutor_agent / learning_engine / knowledge_base
```

---

### Task 4 — Local embeddings

Upgrade `semantic_engine.py` with optional embedding model.

Goal:

```text
same meaning phrases map together without regex explosion
```

---

## 14. Build / Run Notes

Command used:

```powershell
python "c:/jarvis v3.5/main.py"
```

Known runtime messages:

- Pygame starts successfully.
- Edge TTS starts successfully.
- System test reports 22 passed, 0 failed in current build.

`requirements.txt` currently lists:

```text
pyttsx3
SpeechRecognition
pyaudio
pyautogui
```

But actual runtime also imports:

```text
edge_tts
pygame
psutil
```

So requirements may be incomplete.

---

## 15. Final Principle

This codebase should evolve toward:

```text
local-first semantic intelligence
+ memory
+ knowledge
+ planner
+ tools
+ verifier
+ response generator
+ API teacher fallback
```

Never evolve it into:

```text
regex chatbot
hardcoded reply machine
API-dependent shell
fake JARVIS
```
