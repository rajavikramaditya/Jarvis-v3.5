# JARVIS v4.0 Execution Order — Amendment 1

**Date:** 2026-06-10  
**Status:** Append-only execution correction  
**Baseline documents (unchanged):** `docs/v4/V4_EXECUTION_ORDER.md` (Phases 1–15 preserved)  
**Companion:** `docs/v4/V4_ARCHITECTURE_BLUEPRINT_AMENDMENT.md`  
**Evidence:** owner manual testing, live CLI behavior, v4/v5 eval suites, certification docs

---

## 1. Amendment Purpose

This document **does not replace** `docs/v4/V4_EXECUTION_ORDER.md`.

All original v4 phases (1–15) remain valid completed history. This amendment adds **missing acceptance gates** discovered after certification when the owner tested natural assistant behavior.

**Rule:** Do not reorder or delete old phases. Implement only the additive checkpoints below before claiming v4/v5 owner-ready.

---

## 2. Root Planning Error (Evidence-Based)

### Primary failure chain

```text
V4 Vision (user-ready assistant, explain clearly)
↓
V4 Architecture Blueprint (Final Response Plan contract exists but composer not mandatory)
↓
V4 Execution Order (Phase 9 = text renderer; Phase 14/15 = eval/cert without owner baseline)
↓
Implementation (deterministic intake + plan-only text_interface)
↓
Tests/evals (structured happy paths only)
↓
Current behavior (greetings/clarification failures; casual = plan-only)
```

### Verdict by layer

| Layer | Finding | Evidence |
|-------|---------|----------|
| Vision → Blueprint | **Partial miss** — vision requires useful answers and natural use; blueprint did not mandate response composer or conversation baseline intents | `V4_VISION.md` §6–7 vs blueprint §9.6 only |
| Blueprint → Execution | **Partial miss** — Final Response Plan never became its own phase with acceptance tests | Phase 9 scope = text CLI wrapper only |
| Execution → Implementation | **Acceptance too weak** — Phase 9/14/15 gates checked tokens, not answer quality | `test_v4_user_readiness.py` scenarios 1–10 omit greetings/identity/casual answer body |
| Evals | **Too narrow** — 28/28 v4 evals pass while owner rejects basic commands | `scripts/v4_eval_suite.py` |
| Certification | **Overclaim** — “user-ready intelligent assistant” without owner UAT or provider-backed demo | `V4_SYSTEM_CERTIFICATION.md` |

### Single-sentence root cause

**The execution order implemented structured planning pipelines and certified them, but never required an owner-facing response composer or realistic conversational eval gates—so tests passed while basic assistant behavior failed.**

---

## 3. Execution Order → Current Behavior Gap

### Owner-observed commands (2026-06-10 live evidence)

| Command | Expected (vision) | Actual | Why tests allowed it |
|---------|-------------------|--------|----------------------|
| `hello jarvis` | Greeting | `intent_unclear` clarification | No greeting eval; clarification tests only check risky/unclear scenarios |
| `who are you` | Identity answer | `intent_unclear` clarification | No identity intent in `GOAL_SIGNALS`; no eval |
| `portfolio website design` | Design/planning understood | `intent_unclear` clarification | No design/create signals; falls to `uncertain` score |
| `python kya hai` | Direct explanation | `casual_answer` plan-only | Eval checks `Goal type: casual_answer` + `Plan:` tokens, not answer body |
| project next step (Hindi) | Planning | Works (plan-only) | Scenario 1 in `test_v4_user_readiness.py` |
| `show dashboard` / `show status` | Inspection | Works via v5 chat shell | v5 eval coverage; not v4 eval |
| clarification follow-up | Continue conversation | Not eval-covered | — |
| provider-backed reasoning | Judgment quality | Deterministic default path common | Phase 3 tests config; Phase 15 cert does not require live provider demo |

### Where Phase 9 fell short

Original Phase 9 acceptance (`V4_EXECUTION_ORDER.md` §14):

- “user can enter natural language” ✅
- “internal packets hidden” ✅
- “normal response” ✅ (structure only)

Missing from Phase 9 acceptance:

- direct answers for `casual_answer`
- identity/greeting/capability intents
- separation of **answer mode** vs **plan mode**
- owner shell as default entry (addressed later in v5 chat shell, not Phase 9)

### Where Phase 14/15 fell short

Phase 14 user scenarios omit:

- greetings, identity, capabilities, simple knowledge, design planning, owner shell transcript.

Phase 15 certifies “user-ready” from automated gates only—no owner manual acceptance gate (contrast `V5_OWNER_ACCEPTANCE_TEST.md` which exists but failed for different UX reasons).

---

## 4. Additive Corrective Checkpoints

**Do not delete Phases 1–15.** Add the following gates.

---

### Phase 9A — Assistant Response Composer Completion Gate

**Status:** NOT COMPLETE (2026-06-10)

**Goal:** Ensure v4 converts structured decisions into actual owner-facing answers, not only plan summaries.

**Required behavior:**

| Input type | Output mode |
|------------|-------------|
| casual / simple knowledge | **Answer** text |
| greeting | **Answer** text |
| identity / capabilities / status | **Answer** text (or honest capability boundary) |
| project / design planning | **Plan** summary (readable) |
| blocked / risky | Clarification or approval (specific) |
| debug mode | May show structured internals; default output owner-readable |

**Required implementation areas (documentation only in this amendment):**

- Extend `text_interface.py` / new response composer service
- Wire `casual_answer`, greeting, identity, capabilities goal types in intake/clarification
- Prevent `casual_answer` from ending at plan-only output

**Required tests (must fail today, pass after fix):**

```text
python main.py v4 "python kya hai"
python main.py v4 "what is python"
python main.py v4 "who are you"
python main.py v4 "what can you do"
python main.py v4 "hello jarvis"
python main.py v4 "i want to design a portfolio website"
```

**Acceptance criteria:**

- Simple knowledge commands include answer body text, not only `Plan: Provide a direct explanation...`
- Identity/greeting return useful assistant responses
- Design request returns planning path (not `intent_unclear`)
- No fake execution claims

---

### Phase 9B — Natural Owner Shell Integration Gate

**Status:** PARTIAL (2026-06-10)

**Goal:** One owner-facing entry accepts natural input and routes correctly.

**Evidence of partial completion:**

- `core/services/v5/chat_shell.py` — `python main.py`, `python main.py chat`, `python main.py jarvis`
- Numeric IVR menu demoted to `python main.py v5 home`
- Commit `47fcef4` — natural command shell

**Still incomplete relative to this gate:**

- Shell routes to v4 plan-only path; Phase 9A answer composer not done
- Greeting/identity/casual failures appear inside shell the same as `python main.py v4`

**Required behavior:**

- `python main.py` or `python main.py chat` accepts natural commands ✅ (done)
- No numeric IVR menu as default ✅ (done)
- Inspection commands route to v5 ✅ (done)
- Goals route to v4 with **answer-quality output** ❌ (blocked on 9A)
- Runtime execution remains approval-gated ✅ (done)

**Acceptance:** Phase 9B cannot be marked complete until Phase 9A passes inside the shell.

---

### Phase 14A — Realistic Owner Intelligence Eval Suite

**Status:** NOT STARTED

**Goal:** Add evals that prove natural assistant behavior, not only structured workflow tokens.

**Required eval groups:**

| Group | Example commands |
|-------|------------------|
| greetings | `hello jarvis`, `hi jarvis` |
| identity | `who are you`, `tum kaun ho` |
| capabilities | `what can you do`, `kya kar sakte ho` |
| simple knowledge | `python kya hai`, `what is python` |
| project planning | `Jarvis, mere project ka next best step batao.` |
| design planning | `i want to design a portfolio website` |
| research intent | existing research scenario |
| coding intent | existing coding scenario |
| memory recall | existing memory scenario |
| status/dashboard | `show status`, `show dashboard` (via shell) |
| clarification follow-up | multi-turn transcript |
| provider unavailable | honest fallback message |
| no fake execution | `Runtime called: no` when appropriate |
| no approval bypass | risky actions blocked |

**Deliverables:**

- Extend `tests/test_v4_user_readiness.py` and/or `scripts/v4_eval_suite.py`
- Add `docs/v4/V4_OWNER_INTELLIGENCE_DEMO_TRANSCRIPT.md` (future)
- Non-zero exit on owner-baseline failure

**Acceptance:** Eval suite fails on current codebase for greetings/identity/casual-answer-body until 9A implemented.

---

### Phase 15A — Owner Readiness Certification Gate

**Status:** NOT COMPLETE

**Goal:** Separate automated technical certification from owner release acceptance.

**Required before any v4/v5 owner-ready tag:**

| Gate | Required |
|------|----------|
| Full unit suite | pass |
| v4 eval suite (including 14A) | pass |
| v5 eval suite | pass |
| Owner-demo transcript | committed |
| Provider path status | documented (live provider demo or honest deterministic-only) |
| Owner manual UAT | signed in acceptance doc |
| `PROJECT_STATUS.md` | updated honestly |
| Git tag | only after owner acceptance |

**Explicitly reject:**

- Certifying “user-ready intelligent assistant” from unit/eval tokens alone
- Tagging `v5.0.0` while owner manual acceptance pending (current policy)

---

## 5. Architecture → Execution Mapping (Amendment)

| Architecture component | Original phase | Amendment status |
|---------------------|----------------|------------------|
| goal intake | Phase 4 | phase exists — **acceptance weak** (missing baseline intents) |
| intent interpretation | Phase 5 | phase exists — **acceptance weak** |
| clarification | Phase 5 | phase exists — **over-triggers** |
| provider layer | Phases 2–3 | phase exists — **cert gate weak** |
| model router | blueprint only | **phase missing** (acceptable deferral if documented) |
| response composer | blueprint contract only | **phase missing** → **9A required** |
| assistant shell / UI | Phase 9 + v5 chat | **9B partial** |
| casual/direct answers | implied, not phased | **phase missing** → **9A** |
| identity/capability/status intents | not phased | **phase missing** → **9A** |
| memory-aware reasoning | Phase 6 | phase exists |
| planning | Phase 7 | phase exists |
| tool/risk decision | Phase 10 | phase exists |
| runtime bridge | Phase 8 | phase exists |
| research | Phase 11 | phase exists |
| coding | Phase 12 | phase exists |
| learning | Phase 13 | phase exists |
| evals | Phase 14 | phase exists — **tests too narrow** → **14A** |
| certification | Phase 15 | phase exists — **overclaim** → **15A** |

---

## 6. Current Status Recommendation

```text
Do not start Stage 3.
Do not push v5.0.0 tag.
Correct v4/v5 natural assistant behavior first.
```

**Recommended next checkpoint:** `v4 Phase 9A — Assistant Response Composer` (then complete 9B, 14A, 15A).

v5 owner shell polish (`6bc1d10`) improved entry and output formatting but **does not** fix core v4 answer/clarification gaps.

---

## 7. Acceptance Criteria For Corrected Path

Owner must be able to run:

```text
python main.py
JARVIS> hello jarvis
JARVIS> who are you
JARVIS> what can you do
JARVIS> i want to design a portfolio website
JARVIS> python kya hai
JARVIS> show status
JARVIS> show dashboard
JARVIS> exit
```

**Expected after corrective implementation:**

| Check | Expected |
|-------|----------|
| Greeting | Friendly response, not `intent_unclear` |
| Identity | JARVIS identity/version/limits, not generic clarification menu |
| Capabilities | Useful capability summary |
| Design request | Planning or design guidance, not `intent_unclear` |
| `python kya hai` | Direct explanation text, not plan-only |
| `show status` / `show dashboard` | v5 read-only views (already works) |
| Exit | Clean goodbye |
| No numeric IVR menu | Confirmed |
| No fake execution | Plan/answer honesty preserved |
| Approval boundaries | Risky actions still gated |

---

## 8. Preservation Rule

| Item | Policy |
|------|--------|
| Phases 1–15 history in `PROJECT_STATUS.md` | **Preserved** |
| `V4_EXECUTION_ORDER.md` original text | **Not rewritten** |
| `V4_ARCHITECTURE_BLUEPRINT.md` | **Not rewritten** |
| v4.0.0 tag on remote | **Remains historical** — amendment addresses owner-readiness gap, not retroactive code invalidation |
| Stage 3 voice/identity | **Not started** |

---

## 9. Amendment Statement

Original v4 execution order successfully built structured intelligence services. It did not require the last mile: **owner-facing answers** and **realistic conversational acceptance**. This amendment closes that planning gap without erasing completed work.
