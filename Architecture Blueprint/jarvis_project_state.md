# JARVIS Project State Ledger

_Last updated: [update date/time here]_

---

## Project Vision
Build a genuinely capable JARVIS-style modular AI assistant.

Core principles:
- One module = one responsibility
- No fake intelligence
- Structured packet communication only
- Lower modules do not generate user-facing conversational text
- Cognitive selector = final response authority
- API = tool/teacher, not brain replacement
- Local-first intelligence, hybrid fallback when needed

---

## Current Architecture Status

### Stable Foundations (Completed)
- ✅ Modular architecture established
- ✅ `intent_engine.py` basic routing working
- ✅ `ai_understanding.py` routing corrections implemented
- ✅ greeting / identity / social status / health routing working
- ✅ `orchestrator.py` direct response path added
- ✅ `cognitive_selector.py` upgraded as final output cognition layer
- ✅ diagnostics timestamp-aware recovery logic improved
- ✅ `self_awareness.py` health reporting improved
- ✅ system test route working
- ✅ health test route working

---

## Current Working Behaviors (Verified)

Tested successful:
- ✅ `hello`
- ✅ `tum kaise ho`
- ✅ `tumhara kya naam hai`
- ✅ `kaun ho`
- ✅ `system test`
- ✅ `health test karo`

Expected current behavior:
- Greeting → proper social greeting
- Identity query → assistant identity response
- Social status → assistant status response
- Health query → runtime health packet
- System test → system diagnostics packet

---

## Current Blockers (Next Real Engineering Gaps)

### High Priority
- ❌ Input normalizer missing
- ❌ Fuzzy/semantic understanding missing (still regex-heavy)
- ❌ capability registry not implemented
- ❌ planner engine not implemented
- ❌ verifier engine not implemented

### Medium Priority
- ❌ code agent not implemented
- ❌ structured knowledge base not implemented
- ❌ learning engine not implemented
- ❌ conversation state strengthening needed

### Runtime Issues To Fix
- ⚠ occasional voice stream closure issue
- ⚠ edge TTS shutdown sequencing issue
- ⚠ memory truth/reliability needs revalidation

---

## Current Phase
**Phase 1 — Foundation Stabilization Complete (basic)**

Next target:
**Phase 2 — Intelligence Foundation Upgrade**

Immediate focus order:
1. `input_normalizer.py`
2. semantic understanding upgrade
3. `capability_registry.py`
4. `planner.py`
5. `verifier.py`

---

## Next Exact Task
**Build `input_normalizer.py`**

Purpose:
- typo cleanup
- shorthand expansion
- multilingual cleanup
- punctuation normalization
- speech recognition cleanup

Examples:
- `hu r u` → normalized semantic form
- `tumhara nam kya h` → normalized semantic form
- speech noise cleanup

Exit criteria:
- noisy user inputs normalize consistently
- intent engine receives cleaner input

---

## Architecture Lock Rules
Never violate:
- selector must not become router
- orchestrator must not become reasoning brain
- self_awareness must not talk directly to user
- diagnostics must log truth, not interpretation
- lower modules must not hardcode conversational output
- planner ≠ memory brain
- API dependency must not become default intelligence

---

## Last Stable Build Check
Status: ✅ Stable basic assistant

Passing:
- identity queries
- social queries
- diagnostics queries
- routing corrections

Not yet production-grade:
- semantic intelligence
- planning
- verification
- autonomous project execution

---

## Change Log (Maintain This)

### Entry Template
```md
Date:
Changed:
Reason:
Tests Passed:
New Bugs:
Next Task:
Rollback Point:
```

---

### Latest Entry
Date: [fill]
Changed: routing + selector + self awareness stabilization
Reason: foundation cleanup
Tests Passed:
- hello
- social status
- identity
- health test
- system test

New Bugs:
- voice stream issue
- TTS shutdown issue

Next Task:
input_normalizer.py

Rollback Point:
[zip/git tag]

