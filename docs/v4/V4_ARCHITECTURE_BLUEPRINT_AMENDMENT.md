# JARVIS v4.0 Architecture Blueprint — Amendment 1

**Date:** 2026-06-10  
**Status:** Append-only architecture correction  
**Baseline documents (unchanged):** `docs/v4/V4_VISION.md`, `docs/v4/V4_ARCHITECTURE_BLUEPRINT.md`  
**Evidence sources:** owner manual testing, `docs/audits/JARVIS_FULL_STACK_ALIGNMENT_AUDIT.md`, `docs/v5/certification/V5_OWNER_EXPERIENCE_GAP_AUDIT.md`, live v4/v5 CLI behavior

---

## 1. Amendment Purpose

This document **does not replace** `docs/v4/V4_ARCHITECTURE_BLUEPRINT.md`.

It records missing or weakly enforced owner-facing intelligence requirements discovered after v4/v5 implementation and certification. Original blueprint phases, layers, and contracts remain valid historical architecture. This amendment adds mandatory gates that should have been explicit before claiming “user-ready intelligent assistant.”

**Rule:** Future v4/v5 owner-readiness work must satisfy both the original blueprint **and** this amendment.

---

## 2. Missing / Weak Architecture Areas

### A. Assistant Response Composer Is Mandatory

**Original blueprint state:** Partially covered.

- Blueprint defines a **Final Response Plan** structured contract (Section 9.6).
- Cognitive loop ends with “Respond” (Section 10).
- Layer 1 accepts natural goals but does not require answer composition separate from planning.

**Observed gap (evidence):**

```text
python kya hai
→ Goal type: casual_answer
→ Plan: Provide a direct explanation without heavy planning overhead.
→ Result: plan prepared only; execution not claimed.
```

No actual explanation is returned to the owner.

**Amendment requirement:**

v4 must include a mandatory **Assistant Response Composer** between structured decisions and `text_interface` output.

| Goal class | Required owner output |
|------------|----------------------|
| `casual_answer` / simple knowledge | Direct answer text |
| greeting / identity / capabilities | Direct assistant identity response |
| `project_planning` / design planning | Useful plan summary (current behavior acceptable if readable) |
| blocked / clarification | Specific question, not generic menu |

**Bad behavior (must fail acceptance):**

```text
python kya hai → Plan: Provide a direct explanation...
```

**Correct behavior (must pass acceptance):**

```text
python kya hai → Python ek programming language hai...
```

Implementation may use provider-backed generation or bounded deterministic answer templates, but **plan-only output is not sufficient** for casual/direct answer goals.

---

### B. Natural Conversation Baseline

**Original blueprint state:** Partially covered.

- Blueprint lists `casual answer` as a goal type (Section 6).
- Vision Section 6 describes natural daily commands but not baseline conversational intents.

**Missing intent classes:**

| Intent | Current behavior (2026-06-10) | Required |
|--------|------------------------------|----------|
| greeting (`hello jarvis`) | `intent_unclear` clarification | Friendly greeting + offer to help |
| identity (`who are you`) | `intent_unclear` clarification | JARVIS identity, version, role, limits |
| capabilities (`what can you do`) | not tested in v4 evals | Capability summary without module names |
| status (`what is your status`) | no v4 path; v5 inspection only | Short status or route to v5 view |
| simple explanation (`python kya hai`) | plan-only | Direct answer |
| design planning (`portfolio website design`) | `intent_unclear` clarification | Design/planning workflow or structured plan |
| project next step | works (plan-only) | acceptable planning path |
| clarification follow-up | weak / not eval-covered | Must continue prior intent |

**Amendment requirement:** Before advanced workflows are considered complete, v4 must pass a **Natural Conversation Baseline** covering the intents above.

---

### C. Provider-Backed Understanding Gate

**Original blueprint state:** Covered in design, weakly enforced in certification.

- Blueprint Layer 3 requires real provider + deterministic fallback (Section 7).
- Model Router is defined (Section 8) but not required as a shipped v4 component.
- Phase 3 execution added provider config; default owner path often uses deterministic intake/planning.

**Observed risk:**

Certification language (`V4_SYSTEM_CERTIFICATION.md`) claims **“user-ready intelligent assistant”** while owner path can run entirely on deterministic keyword routing without demonstrated provider-backed answers.

**Amendment requirement:** Certification must distinguish:

```text
technical structured fallback works
```

from:

```text
real reasoning provider-backed assistant works
```

If only deterministic fallback is active, docs/certification must say so honestly and owner-readiness claim must remain **pending**.

---

### D. Clarification Quality Gate

**Original blueprint state:** Covered in principle, weak in enforcement.

- Blueprint Section 11 says clarification should not happen for obvious low-risk tasks.
- Implementation (`clarification_decision.py`, `goal_intake_analyzer.py`) still routes many obvious commands to `uncertain` → generic clarification.

**Live evidence (2026-06-10):**

| Command | Result |
|---------|--------|
| `hello jarvis` | Clarification — `intent_unclear` |
| `who are you` | Clarification — `intent_unclear` |
| `portfolio website design` | Clarification — `intent_unclear` |

Generic question used:

```text
Do you want planning, research, repo inspection, or a safe read-only next step for this request?
```

**Amendment requirement:** Clarification must be **specific and rare**. The following must **not** be classified `intent_unclear`:

```text
hello jarvis
who are you
what can you do
i want to design a portfolio website
python kya hai
```

---

### E. Direct Answer Capability

**Original blueprint state:** Partially covered.

- `casual_answer` goal type and `direct_answer` expected output exist in `goal_intake_analyzer.py`.
- No architecture gate requires the response composer to emit answers.

**Amendment requirement:** For safe, simple questions, JARVIS must **answer directly**, not only emit a plan task titled “Provide a direct explanation.”

Direct answer and plan response must be **explicitly separated** in architecture and tests.

---

### F. Owner Shell / First Interface Contract

**Original blueprint state:** Missing as release-defining contract.

- Blueprint Layer 1 defines text-first interface examples but not default entry behavior.
- v4 Phase 9 delivered `python main.py v4 "<goal>"` one-shot command.
- v5 Stage 2 added inspection CLI; owner shell correction (2026-06-10) added `python main.py chat`.

**Amendment requirement:**

- Natural input is the **primary** owner path.
- Numeric IVR menu or internal subcommands may exist but **cannot** be the release-defining assistant experience.
- Owner shell must route: natural goals → v4; inspection → v5; execution → certified v3.5 path with explicit approval.

Reference: `core/services/v5/chat_shell.py` (implemented), `docs/audits/JARVIS_FULL_STACK_ALIGNMENT_AUDIT.md`.

---

### G. Eval and UAT Must Test Owner Feel

**Original blueprint state:** Weakly covered.

- Blueprint acceptance criteria mention user-ready behavior (Section 26.10) but defer test detail to execution order.
- v4 Phase 14 evals (`tests/test_v4_user_readiness.py`, `scripts/v4_eval_suite.py`) focus on structured happy paths: project next step, research, coding, memory, risky action.
- Evals do **not** cover greetings, identity, capabilities, simple Hindi knowledge questions, or direct-answer vs plan-only distinction.

**Amendment requirement:** Evals/UAT must include realistic owner commands and **owner-demo transcripts**, not only token-presence checks on planning workflows.

---

## 3. Vision → Architecture Mapping (Amendment Summary)

| Vision requirement | Original blueprint | Amendment verdict |
|--------------------|-------------------|-------------------|
| Natural goal understanding | goal intake layer, goal types | **covered but weakly enforced** — baseline intents missing |
| Hindi/Hinglish/English | signals in intake analyzer | **partially covered** — Hindi casual works; greetings/design fail |
| Real reasoning provider | Layer 3, Phase 3 | **covered but weakly enforced** — cert overclaims without demo path |
| Provider fallback honesty | fallback section | **covered** |
| Useful clarification | Section 11 | **covered but weakly enforced** — over-triggers `intent_unclear` |
| Planning quality | planning layer | **covered** for project/research/coding paths |
| Research workflow | workflow architecture | **covered** |
| Coding workflow | workflow architecture | **covered** |
| Memory use | memory intelligence layer | **covered** |
| Tool selection | tool intelligence layer | **covered** |
| Verification | verification layer | **covered** for runtime; weak for direct answers |
| Learning/corrections | learning integration | **covered** |
| Controlled autonomy | approval gates | **covered** |
| User-ready assistant behavior | stated, not gated | **missing enforcement** |
| Owner use without internal modules | Phase 9 one-shot CLI | **partially covered** — shell improved in v5 correction |
| Final response quality | Final Response Plan contract only | **missing** — composer not mandatory |

---

## 4. Updated Architecture Acceptance Criteria

**Additive only.** Original blueprint Section 26 criteria remain valid.

A v4/v5 owner-ready release additionally requires:

1. **Response composer demonstrated** — casual/simple/identity intents return answers, not plan-only stubs.
2. **Natural conversation baseline passes** — greeting, identity, capabilities, simple explanation, design planning, project planning.
3. **Clarification quality gate passes** — obvious commands above are not `intent_unclear`.
4. **Provider path status documented** — either provider-backed answers demonstrated, or certification honestly states deterministic-only mode.
5. **Owner shell contract satisfied** — `python main.py` / `python main.py chat` accept natural input; no numeric IVR menu as default.
6. **Direct answer vs plan response correctly separated** — tests assert output type per goal class.
7. **Owner-demo transcript committed** — realistic session captured and reviewed.
8. **Owner manual acceptance recorded** — separate from automated technical certification.
9. **No fake execution** — plan-only remains honest; runtime only via approved paths.
10. **Tag blocked until owner acceptance** — applies to v5.0.0 and any re-certification of v4 owner-readiness.

---

## 5. Relationship to Original Blueprint

| Document | Role |
|----------|------|
| `V4_ARCHITECTURE_BLUEPRINT.md` | Historical architecture shape — **preserved** |
| `V4_ARCHITECTURE_BLUEPRINT_AMENDMENT.md` (this file) | Owner-facing intelligence enforcement — **additive** |
| `V4_EXECUTION_ORDER_AMENDMENT.md` | Corrective checkpoints — **companion** |

Do not delete or rewrite original blueprint phases. Implement amendments as additive checkpoints **9A, 9B, 14A, 15A** per execution order amendment.

---

## 6. Amendment Statement

The original v4 architecture correctly described structured intelligence above v3.5. It under-specified **owner-facing answer composition**, **baseline conversational intents**, **clarification quality enforcement**, and **certification separation** between technical fallback success and real assistant readiness.

Corrective work is architecture-completion, not architecture replacement.
