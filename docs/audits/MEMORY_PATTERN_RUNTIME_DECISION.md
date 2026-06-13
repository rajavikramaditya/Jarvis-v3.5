# Memory Pattern Runtime Decision (Stage 2D S2D-M5)

**Checkpoint:** S2D-M5 — Pattern Builder Runtime Decision  
**Date:** 2026-06-13  
**Start HEAD:** `bbc72db` — feat: add explicit memory os path surface to v5 shell  
**Authority:** `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md`, `docs/audits/JARVIS_MEMORY_OS_HARDENING_PLAN.md`

---

## 1. Executive decision

**Decision:** **DEFER** MemoryPatternBuilder runtime wiring.

Pattern builder and pattern application gate remain **tested substrate only**. They are **not** wired into v4 CLI, normal-query pipeline, or v5 owner shell. No new CLI command is added in S2D-M5. Pattern runtime activation requires a **future explicit owner-approved checkpoint** (Option B below) or continued deferral (Option A).

---

## 2. Current pattern substrate inventory

| Component | Location | Role |
|-----------|----------|------|
| **MemoryPatternBuilder** | `core/services/v4/memory_pattern_builder.py` | Builds `PatternRecord` from confirmed `MemoryRecord` sources via `MemoryConfirmationService` |
| **Pattern application gate** | `core/services/v4/semantic_intake.py` — `build_pattern_application` / `evaluate_pattern_application` | Gates `PatternRecord` for suggest/route only; blocks answer mode by default |
| **Pattern renderer** | `core/services/v4/response_composer.py` — `render_pattern_application` | Renders gated pattern application context (test/substrate use) |
| **Contracts** | `core/contracts/v4/memory_organization.py` — `PatternRecord`, validators | Schema + validation; pattern is not MemoryRecord truth |

**MemoryPatternBuilder inputs:**

- Confirmed `MemoryRecord` IDs (minimum count configurable; default 2)
- Owner-confirmed source memories resolved through `MemoryConfirmationService`
- Explicit builder parameters: `pattern_type`, `generalized_summary`, optional `use_policy`, `confidence`, `limitations`

**MemoryPatternBuilder outputs:**

- `PatternRecord` (in-memory; optional JSONL persistence when `jsonl_path` injected)
- Provenance stamped with `v4_memory_pattern_builder` service name
- Does **not** create or mutate `MemoryRecord`, observations, or teaching candidates

---

## 3. Runtime wiring status

Repository evidence (S2D-M5 audit):

| Question | Answer |
|----------|--------|
| Imported by v4 `text_cli.py`? | **No** — zero references to `MemoryPatternBuilder`, `build_pattern_application`, or `PatternRecord` |
| Called by `_run_v4_pipeline` / normal query? | **No** |
| Called by v5 shell? | **No** — v5 has no Memory OS pattern surface |
| Pattern gate called by owner runtime? | **No** — gate exists in `semantic_intake.py` but only tests invoke it directly |
| Patterns able to answer by default? | **No** — `_resolve_pattern_application_mode` blocks `may_answer` with `pattern_answer_mode_blocked_by_default` |
| Pattern records treated as MemoryRecord truth? | **No** — contracts and tests enforce separation; gate does not promote patterns to confirmed memory |

**Conclusion:** Substrate is complete and tested; owner-facing runtime integration is intentionally absent.

---

## 4. Why defer now

1. **Pattern generalization is powerful** — premature wiring could produce plausible but unverified behavioral shortcuts before bulk/project memory and store-authority proof are stronger.
2. **Owner Memory OS truth must remain MemoryRecord-based** — confirmed via `--memory-os-path` JSONL per S2D-M3 authority boundary.
3. **PatternRecord may suggest/route only** in a future owner-approved checkpoint; it must not become silent truth or answer source.
4. **Store authority and UX hardening remain primary** — S2D-M2..M4 established path enforcement and v5 labeling; S2D-M6+ address command friction before advanced generalization.
5. **S2D-M0 audit and S2D-M1 hardening plan** both recommended default defer for S2D-M5.

---

## 5. Safety risks if wired early

| Risk | Impact |
|------|--------|
| Auto-pattern from casual input | Fake intelligence; owner-unconfirmed generalizations presented as learned behavior |
| Pattern answer mode in normal query | Bypasses MemoryRecord confirmation chain; provider-like authority from derived records |
| Pattern as confirmed truth | Violates S2D-M3 authority boundary; conflates PatternRecord with owner-confirmed Memory OS |
| Bulk/project memory dependency | Patterns built on incomplete stores amplify wrong generalizations at scale |
| Hidden runtime application | Owner cannot audit what pattern influenced a response; breaks one-JARVIS transparency goal |
| v5 shell auto-application | Would extend disconnected behavior into daily shell without explicit owner command |

Existing gate tests block many of these at the mechanism level, but **runtime wiring without owner command + UX gates** would still expose untested owner-facing paths.

---

## 6. Future Option A — keep deferred

- No code changes
- Document substrate only (this file + PROJECT_STATUS)
- Pattern builder/gate tests continue as regression guard
- Normal queries and v5 shell continue MemoryRecord recall only (when path configured)

---

## 7. Future Option B — explicit owner command

If owner later authorizes pattern runtime, minimum surface:

```bash
python main.py v4 memory pattern build --memory-os-path <path> --from <memory_id> [--from <memory_id>...]
```

**Future Option B requirements (all mandatory):**

- Explicit owner command only — no casual-input or normal-query auto build
- Source memory IDs required — from confirmed MemoryRecord in specified JSONL path
- Provenance required on every PatternRecord
- Pattern lifecycle / confidence visible in owner output
- Application mode **suggestion/route only** — answer mode blocked by default
- Cannot mutate MemoryRecord truth
- Cannot bypass owner confirmation for memory promotion
- Targeted tests required before any runtime activation
- Separate checkpoint authorization — not implied by S2D-M5 defer

Pattern application in normal query remains **forbidden** until a distinct future checkpoint explicitly authorizes it with the same safety gates.

---

## 8. Required safety gates for future wiring

Before any pattern runtime activation:

1. S2D-M3 authority boundary honored — patterns never replace MemoryRecord truth
2. Explicit `--memory-os-path` on all pattern commands
3. `PATTERN_ANSWER_BLOCKED_REASON` enforced in runtime path
4. No auto pattern from repeated conversations or NL phrases
5. No pattern from provider/local model output without owner confirmation chain
6. Provenance + source memory IDs in all owner-visible output
7. Regression: `test_v4_memory_pattern_builder`, `test_v4_pattern_application_gate`, normal-query recall tests
8. Anti-hardcode review on any owner-facing render path
9. Bulk import (S2D-M7) not used as pattern dependency until separately authorized

---

## 9. Forbidden shortcuts

- Auto pattern creation from repeated conversations
- Pattern answer mode in owner runtime
- Pattern treated as confirmed memory truth
- Pattern created from provider/local model output without owner confirmation
- Pattern application in normal query without explicit future checkpoint
- Pattern-based bulk import before S2D-M7 authorization
- v5 shell pattern behavior without explicit design checkpoint
- Hidden default pattern store or silent pattern load

---

## 10. Test coverage status

| Test module | Coverage | S2D-M5 run |
|-------------|----------|------------|
| `tests/test_v4_memory_pattern_builder.py` | Builder from confirmed memory, validation, JSONL optional persistence, no MemoryRecord mutation | **PASS** |
| `tests/test_v4_pattern_application_gate.py` | Gate suggest/route, answer blocked, provenance, no confirmation service side effects | **PASS** |
| `tests/test_v4_text_cli.py` | v4 CLI unchanged; no pattern CLI surface | **PASS** |
| `tests/test_v4_normal_query_memory_recall.py` | Normal query MemoryRecord recall only | **PASS** |
| `tests/test_v5_memory_os_path_surface.py` | v5 shell no pattern behavior | **PASS** |

**S2D-M5 targeted combined:** 176/176 PASS  
**Learning Brain eval:** 19/19 PASS

Full unittest discover not run by design.

---

## 11. Impact on bulk import / Project Memory OS

- **Bulk import:** remains **blocked** — patterns must not become bulk-import generalization shortcut
- **Project Memory OS:** remains **blocked** — pattern runtime defer does not authorize project-scoped memory
- **UI/menu:** remains **blocked**
- **v5.0.0 tag / release acceptance:** remains **blocked**

Pattern defer is independent of daily-use memory owner decision; daily-use acceptance remains **WAITING_FOR_OWNER_DECISION**.

---

## 12. Owner-visible conclusion

**What exists today:** JARVIS can build and gate patterns in tested code paths. Owners use confirmed Memory OS memory via explicit v4 commands and v5 shell path configuration (S2D-M4). Normal queries recall **MemoryRecord** evidence when `--memory-os-path` / session path is set.

**What does not exist today:** No owner command to build patterns at runtime. No pattern influence on normal queries or v5 shell. No pattern answer mode. Patterns are not memory truth.

**What this decision means:** Pattern generalization stays in the lab until the owner explicitly authorizes a future checkpoint with strict command-only wiring. This protects against fake intelligence while preserving a tested foundation for later work.
