# PROJECT_STATUS

Evidence-based current truth for JARVIS. Last updated: 2026-06-12 (L6 — Provider as Teacher).

Repository evidence wins over documentation when they disagree.

---

## 1. Current Snapshot

| Field | Value |
|-------|-------|
| **Project** | JARVIS |
| **Branch** | `checkpoint-01-semantic-memory-foundation` |
| **Start HEAD** | `c1a285f` — `feat: add semantic lesson store` |
| **Final HEAD** | `bc132c1` — `feat: add provider teacher` |
| **Working tree** | Clean |
| **Latest verified checkpoint** | L6 complete (this commit) |
| **Next allowed checkpoint** | L7 — Vector Memory |
| **Owner acceptance** | **Not accepted** |
| **v5.0.0 tag** | **Blocked** |

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED** — not created, not pushed.

**Owner manual acceptance:** **Pending**

---

## 2. Active Authority

| File | Role |
|------|------|
| `AGENTS.md` | Agent execution rules |
| `PROJECT_STATUS.md` | Current checkpoint, blockers, last verified state |
| `docs/master/JARVIS_MASTER_BLUEPRINT.md` | Long-term architecture reference |
| `docs/master/JARVIS_MASTER_ROADMAP.md` | Checkpoint order |

---

## 3. Current Checkpoint State

| Checkpoint | Commit | Status |
|------------|--------|--------|
| **L5** | `c1a285f` | Complete |
| **L6** | `bc132c1` | **Complete** |
| **L7** | — | **Next** — Vector Memory |

**L6 scope:** Provider-as-teacher for weak/no semantic lesson matches. Provider teaches interpretation only — not project/memory/policy/approval/execution/identity/capability/status truth. Optional; tests pass without network.

### Runtime parser fields (status aggregator)

## Current Checkpoint

**Checkpoint ID:** L6 — Provider as Teacher (Learning Brain)

**Status:** **L6 COMPLETE — provider teacher integrated behind semantic intake. Owner-ready intelligence blocked. Stage 3 not started. Do not start L7 until authorized. Do not mark manual acceptance. Do not tag v5.0.0.**

---

## 4. Last Verified Test Evidence

## Last Verified Checkpoint

**Checkpoint ID:** L6 — Provider as Teacher

**Result:** 2457 tests OK (1 skipped); replay gate 4/4; v4 eval 47/47; v5 eval 29/29 — L6 run 2026-06-12

**Status:** **L6 COMPLETE — next allowed: L7 — Vector Memory**

**Focused:**

```bash
python -m unittest tests.test_v4_provider_teacher
python -m unittest tests.test_v4_provider_config
python -m unittest tests.test_v4_reasoning_provider
python -m unittest tests.test_v4_semantic_intake
python -m unittest tests.test_v4_response_composer
```

**Global:**

```bash
python -m unittest discover -s tests -p "test_*.py"
python scripts/v4_eval_suite.py
python scripts/v5_eval_suite.py
python scripts/ci_replay_gate.py
```

**L6 files changed:**

- `core/contracts/v4/provider.py` (ProviderTeacherResult contract)
- `core/services/v4/provider_teacher.py` **(new)**
- `core/services/v4/semantic_intake.py` (lesson-then-teacher routing)
- `core/services/v4/provider_config.py` (teacher availability helper)
- `core/services/v4/reasoning_provider_runtime.py` (teacher invoke wrapper)
- `core/services/v4/response_composer.py` (render teacher status from facts)
- `tests/test_v4_provider_teacher.py` **(new)**
- `PROJECT_STATUS.md`

**New files:** exactly 2.

---

## 5. Blockers

| Blocker | Detail |
|---------|--------|
| **Owner-ready intelligence** | Blocked — provider is teacher only, not authority |
| **Owner manual acceptance** | Pending |
| **v5.0.0 tag** | Blocked |
| **L7** | Next allowed — not started |
| **User-visible UX** | Provider teacher exists behind intake; dramatic UX change deferred to L7–L15/O1 |

---

## 6. Current Active Work Path

```
L7 → L8 → L9 → L10 → L11 → L12 → L13 → L14 → L15 → O1
```

---

## 7. Frozen / Historical Summary

v3.5 frozen; v4.0/v5.0 certified historical layers; owner acceptance blocked.

---

## 8. Owner-Visible Proof

### L6 — What changed

- `ProviderTeacherService` validates provider teaching output into structured contract
- Semantic intake calls provider teacher only when lesson match is absent/weak and truth/policy gates allow
- Strong owner-confirmed semantic lessons beat provider teacher
- Unavailable/malformed provider paths return honest limitations; no network required in tests
- Response composer renders provider teacher used/unavailable from supplied intake facts

### How owner can verify

```bash
python -m unittest tests.test_v4_provider_teacher
python -m unittest tests.test_v4_semantic_intake
python -m unittest discover -s tests -p "test_*.py"
```

**Visible results:** 11 provider-teacher tests pass; semantic intake tests unchanged; full suite 2457 OK.

### Limitation remaining

- User-facing UX may not look dramatically different until L7–L15/O1
- Real cloud provider optional via existing env vars; not required for tests or owner-ready behavior
- Owner acceptance and v5.0.0 tag still blocked

### PROVIDER_TEACHER summary

Teacher contract: `schema_version` 1.0, `contract_version` 1.0. Blocks identity/status/capability/certification/approval truth claims. Lesson candidates always `pending` with `owner_confirmed=false`. Uses existing `reasoning_provider_runtime` boundaries.

### PROVIDER_UNAVAILABLE behavior

Returns `ProviderTeacherOutcome(status=unavailable)` with honest reason; semantic intake records `provider_teacher:unavailable` in known_context and degraded routing continues.

### ANTI_HARDCODE_REVIEW

**Reviewed:** provider_teacher, semantic_intake, semantic_lesson_store, response_composer, baseline_intent_resolver, capability_registry, status_aggregator, planning_builder, tool_selection_service, runtime_bridge

**Fixed:** None required beyond teacher-not-authority enforcement in contract validation

**Confirmation:** No new hardcoded intelligence; provider is teacher not authority; composer renderer-only

### SCHEMA_CONTRACT_CHECK

`ProviderTeacherResult.schema_version` = `1.0`; `contract_version` = `1.0`; provenance on all teacher results; lesson candidates forced pending.

---

## 9. Status File Rules

Stay concise; replace per checkpoint; record tests, blockers, next checkpoint, proof. Never mark owner accepted, tagged, or L7 started without authorization.
