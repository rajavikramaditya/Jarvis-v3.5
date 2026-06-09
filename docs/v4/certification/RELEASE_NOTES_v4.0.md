# RELEASE_NOTES_v4.0.md

JARVIS v4.0 — Intelligent User-Ready Assistant Layer

**Version:** v4.0  
**Headline:** Intelligent User-Ready Assistant Layer  
**Release date:** 2026-06-09  
**Certification:** `docs/v4/certification/V4_SYSTEM_CERTIFICATION.md`  
**Baseline:** JARVIS v3.5.0 certified frozen kernel

---

## What Changed from v3.5

v3.5 delivers a deterministic, read-only runtime kernel with structured goals and full lifecycle persistence.

v4 adds a **natural-language assistant layer** on top without replacing the kernel:

| v3.5 | v4.0 |
|------|------|
| Structured goals (`read_file`, `list_folder`) | Natural-language goals via `python main.py v4 "..."` |
| Rule-based planning on default path | Intent interpretation, clarification, planning intelligence |
| No user-facing reasoning | Optional reasoning provider with safe fallback |
| No research/coding workflows | Evidence-backed research; inspect-only coding with approval gates |
| Memory/learning on kernel path | Bounded correction/learning integration via v4 CLI |
| CLI subcommands only | User-readable v4 responses (plan, risk, next action) |

v3.5 `run-goal`, replay gate, memory, and verification paths are unchanged and remain authoritative for execution.

---

## Main Capabilities

- **Natural goal intake** — Hindi/English mixed goals accepted on v4 path
- **Planning** — Project next-step plans with verification and tool recommendations
- **Clarification** — Blocks unclear or risky requests with explicit questions
- **Tool selection & risk** — Low/medium/high risk classification; destructive ops blocked
- **Research workflow** — Subquestions, evidence items, citations, synthesis, uncertainty
- **Coding workflow** — Inspect-only repo evidence and fix proposals; `--approve` for minimal edits
- **Learning integration** — Correction candidates; `--learn-approve` to store; repository evidence wins
- **v3.5 bridge** — `--execute --base-dir` to continue through certified runtime when approved
- **Eval suite** — 28 automated user-readiness and behavior checks

---

## How to Run

```bash
# v4 natural-language assistant
python main.py v4 "Jarvis, mere project ka next best step batao."

# v3.5 authoritative execution (unchanged)
python main.py run-goal read_file sample.txt --base-dir <dir> --json

# Regression gates
python -m unittest discover -s tests -p "test_*.py"
python scripts/ci_replay_gate.py
python scripts/v4_eval_suite.py
```

Help:

```bash
python main.py --help
```

---

## Provider Setup Note

v4 reasoning uses an **optional** OpenAI-compatible HTTP provider. It is **not required** for certification tests or default offline use.

See `docs/v4/PROVIDER_SETUP.md` for environment variables (`JARVIS_V4_REASONING_*`). When unconfigured, v4 returns structured fallback results — it does not claim cloud reasoning succeeded.

v3.5 `run_goal_outcome` never calls external providers.

---

## Examples

```bash
python main.py v4 "Jarvis, mere project ka next best step batao."
python main.py v4 "Delete old files from the repo."
python main.py v4 "Research karke batao best model provider strategy kya hogi."
python main.py v4 "Code me issue dhundo aur fix proposal do."
python main.py v4 "Correction: next checkpoint is Phase 15, not Phase 14."
python main.py v4 "<coding goal>" --approve
python main.py v4 "<correction>" --learn-approve
python main.py v4 "<goal>" --execute --base-dir sandbox
```

---

## Safety Boundaries

- Destructive or unclear actions require clarification and/or approval
- Coding file writes require `--approve`
- Learning persistence requires `--learn-approve`
- Runtime execution requires explicit `--execute --base-dir`
- Research must cite evidence; insufficient evidence does not invent citations
- v3.5 sandbox and read-only defaults remain in force on the execution path

---

## Limitations

- Not a general chatbot — structured lifecycle and verification still govern outcomes
- No live web research by default in test/offline path (fixture/local evidence)
- Coding edits limited to whitelisted minimal applier
- No GUI, voice product, or HTTP API in v4.0 scope
- PostgreSQL/pgvector and real voice hardware deferred
- Optional provider does not auto-enable broad tool execution

Full list: certification report section 15.

---

## Upgrade / Continuation Note

- **v3.5 users:** Keep using `run-goal` and existing subcommands; nothing removed from the certified kernel path
- **v4 users:** Add `python main.py v4 "..."` for natural-language planning and workflows; use flags for execute/approve/learn-approve
- **Freeze policy:** v3.5 remains frozen; future kernel changes require a new version line

---

## Next Direction (Master Roadmap)

v4.0 completes the planned v4 execution order (`docs/v4/V4_EXECUTION_ORDER.md` Phases 1–15).

Post-v4 work follows `docs/master/JARVIS_MASTER_ROADMAP.md`:

- Choose next stage explicitly (expanded tool autonomy, voice productization, storage upgrade, interfaces, etc.)
- Do not skip dependency order or restart architecture from scratch
- Prototypes allowed only when they do not break safety gates

No new active implementation checkpoint is set until the owner selects the next stage.
