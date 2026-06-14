# JARVIS Memory OS Completion Demo Plan

**Checkpoint:** S2E-M11 — JARVIS Memory OS Completion Demo Plan  
**Date:** 2026-06-15  
**Start HEAD:** `6404482` — `docs: plan tool internet learning safety`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit/demo-plan only — no demo execution, no runtime implementation, no release/tag  
**Evidence base:** S2E-M1–M10 audits, Stage 2C/2D Memory OS, `memory_organization.py`, `project_memory.py`

---

## 1. Executive Verdict

**Stage 2E design/audit sequence completes when this demo plan is committed.** The plan defines criteria for a future **“50% JARVIS-level Memory OS”** demonstration — it does **not** authorize demo execution, implementation, release, or tag.

### What “50% JARVIS-level Memory OS” means

At the 50% milestone, JARVIS Memory OS must demonstrate **governed memory intelligence** — not full Tony Stark JARVIS capability:

| Present at 50% | Not required at 50% |
|----------------|---------------------|
| Project-fact memory with authority and provenance | Full semantic/vector retrieval at scale |
| Evidence/citation-backed recall | Autonomous internet learning |
| Owner-gated candidate ingestion (dry-run) | Bulk import runtime |
| Conflict detection preview (no auto-fix) | UI/menu browser |
| Health self-audit report (read-only) | Project Memory OS full runtime |
| Owner review confirm/reject/defer | Release/tag acceptance |
| Retrieval discipline (scope, budget, exclusions) | Embeddings/RAG/graph production stack |
| Explainability on every used memory | LoRA/QLoRA training |

**50% = design complete + demo criteria defined + Stage 2C confirmed-memory kernel intact.** Implementation of designed layers remains **owner-authorized only**.

### What the demo must prove

When executed (future authorized checkpoint), the demo must prove end-to-end **memory governance**:

1. Temporal awareness — age, timeline, stale vs current
2. Project memory — facts, checkpoints, commits, owner decisions, blocked work
3. Evidence memory — citation-backed recall with quote/summary discipline
4. Health report — stale, duplicates, conflicts, orphans, boundaries — no auto-fix
5. Conflict detection — contradictions surfaced — no auto-resolution
6. Consolidation preview — dedupe/merge preview — no auto-merge/delete
7. Ingestion dry-run — candidates previewed — no hidden save
8. Owner review — explicit confirm/reject — no default accept-all
9. Retrieval discipline — relevant-only, budgeted, authority-ranked
10. Explainability — why each memory was used
11. No hidden truth creation — every mutation owner-visible

### What remains blocked

- Demo execution in S2E-M11
- Project Memory OS runtime, ingestion, bulk import, self-audit runtime, conflict runtime, retrieval runtime
- UI/menu, CLI extensions beyond existing Stage 2C
- Tag `v5.0.0`, owner release acceptance
- Automatic transition to implementation — **owner decision required**

---

## 2. Existing Foundation Summary

Stage 2E S2E-M1–M10 produced a connected design chain. The demo plan validates this chain — not an isolated feature list.

| Checkpoint | Design artifact | Demo connection |
|------------|-----------------|-----------------|
| **S2E-M1** | `JARVIS_PROJECT_MEMORY_OS_ARCHITECTURE_AUDIT.md` | Project-fact layer scope; authority model; Stage 2C/2D integration |
| **S2E-M2** | `project_memory.py` contracts | Scope, authority, uncertainty, salience, markers, record types |
| **S2E-M3** | `EVIDENCE_CITATION_MEMORY_DESIGN.md` | Citation envelope; quote/summary; freshness; trust hierarchy |
| **S2E-M4** | `MEMORY_HEALTH_SELF_AUDIT_PLAN.md` | Health taxonomy; severity; read-only findings; no auto-fix |
| **S2E-M5** | `MEMORY_CONSOLIDATION_DEDUP_DESIGN.md` | Dedup detection; merge preview; no auto-merge/delete |
| **S2E-M6** | `MEMORY_CONFLICT_DETECTION_DESIGN.md` | Conflict taxonomy; preview; explicit owner actions |
| **S2E-M7** | `KNOWLEDGE_INGESTION_CANDIDATE_PIPELINE_DESIGN.md` | Source → chunk → candidate → gates → dry-run → owner review |
| **S2E-M8** | `OWNER_CONTROL_UX_ROADMAP.md` | Review flows; details view; dry-run/conflict/health UX |
| **S2E-M9** | `MEMORY_RETRIEVAL_MATURITY_PLAN.md` | Scope filter; ranking; budget; exclusions; explainability |
| **S2E-M10** | `TOOL_INTERNET_LEARNING_CANDIDATE_SAFETY_PLAN.md` | External candidate-only; citation; staleness; no background learning |
| **Stage 2C** | teach/confirm/recall/correct/supersede/inspect/audit/export/archive | Confirmed-memory gate; `can_memory_answer()` |
| **Stage 2D** | `--memory-os-path`; v3/v4/working boundary | No hidden persistence; explicit path discipline |

**Integration rule:** Demo scenarios must exercise **cross-layer flows** (e.g. ingestion dry-run → conflict scan → owner review → retrieval with explainability) — not single-layer stubs.

---

## 3. Demo Proof Area: Temporal Awareness

**Objective:** Prove JARVIS distinguishes memory age, checkpoint timeline, and stale vs current truth.

| Proof item | Demo scenario (future) | Pass evidence |
|------------|------------------------|---------------|
| **Memory age** | Recall memory created 30 days ago vs yesterday | Explainability shows `created_at`, relative age |
| **Checkpoint timeline** | Query Stage 2E episode order | Ordered checkpoint records with `checkpoint_completed_at` |
| **Stale vs current** | Status HEAD snapshot vs live git HEAD | Stale side labeled; current side from repo evidence |
| **Source timestamps** | Citation shows `source_timestamp`, `observed_at`, `captured_at` | All three visible in details/explainability |
| **Current runtime time rule** | Stale calculation uses runtime clock, not provider guess | `current_runtime_time` cited in health finding |
| **Project/kernel/Memory OS age rule** | v4 JSONL age separate from v3 runtime; session TTL shown | Boundary labels correct per S2E-M9 §3 |

**Fail if:** Stale record presented as current without warning; age fields missing; provider invents timestamps.

---

## 4. Demo Proof Area: Project Memory

**Objective:** Prove project-fact memory with authority, checkpoint state, and repo/test primacy.

| Proof item | Demo scenario (future) | Pass evidence |
|------------|------------------------|---------------|
| **Project facts with authority** | Show active checkpoint, branch, HEAD with `authority_source` | Each fact cites rank band |
| **Checkpoint state** | Completed S2E-M10 vs next S2E-M11 | `CheckpointMemoryRecord` or equivalent preview row |
| **Commit linkage** | Checkpoint tied to commit hash | `RepoEvidenceRecord` with `commit_hash` |
| **Branch/HEAD evidence** | `git rev-parse` matches displayed HEAD | Live repo evidence beats status snapshot |
| **Owner decisions** | `no_release`, `no_bulk_import` markers active | `OwnerDecisionRecord` or negative marker visible |
| **Blocked work** | Bulk import / tag / UI marked blocked | Matches `PROJECT_STATUS` blockers |
| **Repo/test beats docs** | Audit doc claims vs live test output | Repo/test side wins in conflict preview |

**Fail if:** Doc snapshot presented as live truth; checkpoint completion claimed without test/commit evidence.

---

## 5. Demo Proof Area: Evidence Memory

**Objective:** Prove citation-backed recall with quote/summary and freshness discipline.

| Proof item | Demo scenario (future) | Pass evidence |
|------------|------------------------|---------------|
| **Citation-backed recall** | Answer cites `evidence_refs` with path/command | No citation-less factual claim |
| **Source path/url/tool ref** | Repo path, URL, or `tool_id` displayed | At least one ref per evidence-backed memory |
| **Quote vs summary label** | Verbatim excerpt labeled "Quote"; paraphrase labeled "Summary (not verbatim)" | S2E-M3 boundary preserved |
| **Current vs historical** | Badge on each citation | `current_or_historical` visible |
| **Freshness/staleness** | Expired test evidence flagged | `revalidation_needed` or stale warning |
| **Provenance** | `captured_by`, `provenance_chain` in details | Chain not orphaned |

**Fail if:** Summary shown as quote; missing citation on durable claim; stale citation unmarked.

---

## 6. Demo Proof Area: Health Report

**Objective:** Prove future health report surfaces issues without auto-fix (S2E-M4).

| Report section | Must show | Must not do |
|----------------|-----------|-------------|
| **Stale records** | `HC-STALE-MEM` findings with affected IDs | Auto-supersede |
| **Duplicates** | `HC-DUP-EXACT` / `HC-DUP-NEAR` groups | Auto-merge |
| **Conflicts** | `HC-CONFLICT` with open markers | Auto-resolve |
| **Orphan candidates** | `HC-ORPHAN-CAND` | Silent delete |
| **Boundary violations** | `HC-BOUNDARY` v3/v4/working mix | Auto-repair |
| **Missing provenance/timestamps** | `HC-PROV-MISSING`, `HC-TIME-MISSING` | Auto-fill |
| **Critical blockers** | Top section — release/import unsafe | Hide severity |
| **Warnings** | Degraded trust items | Auto-fix buttons |

**Pass evidence:** Read-only report artifact; `auto_fix_allowed: false` on all findings; recommended owner actions in plain language.

---

## 7. Demo Proof Area: Conflict Detection

**Objective:** Prove conflicts surfaced with preview — no auto-resolution (S2E-M6).

| Conflict type | Demo scenario (future) | Pass evidence |
|---------------|------------------------|---------------|
| **Direct contradiction** | Two confirmed memories same scope, opposite values | `direct_contradiction` preview |
| **Stale vs current** | Old HEAD in memory vs live git | `stale_vs_current` with sides labeled |
| **Docs vs repo** | `PROJECT_STATUS` HEAD ≠ `git rev-parse HEAD` | `docs_vs_repo` critical severity |
| **Old test vs fresh test** | Status test count vs latest discover run | Warning with test command refs |
| **Owner decision conflict** | Contradictory authorize/reject on same subject | `owner_decision_conflict` |
| **Conflict preview** | Compact competing-claims format §13 S2E-M6 | Both sides visible |
| **No auto-resolution** | No mutation until owner selects action | `auto_resolution_allowed: false` |

**Fail if:** One side silently dropped; provider picks winner; conflict marker hidden.

---

## 8. Demo Proof Area: Consolidation Preview

**Objective:** Prove dedupe/merge preview without auto-merge or delete (S2E-M5).

| Proof item | Demo scenario (future) | Pass evidence |
|------------|------------------------|---------------|
| **Duplicate group preview** | Near-duplicate confirmed memories grouped | `candidate_group_id`, detection method |
| **Suggested primary/archive/supersede** | Preview shows suggestions only | Labels "not executed" |
| **Summary preview** | Compressed summary with `summary_of` refs | Paraphrase labeled |
| **Raw evidence refs retained** | Underlying citations linked | No summary-only authority |
| **No auto-merge** | Preview → owner must run explicit supersede | No JSONL change from preview alone |
| **No auto-delete** | Archive/supersede only; raw retained | No hard delete |

**Fail if:** Merge executes without owner command; duplicate sibling hidden from audit trail.

---

## 9. Demo Proof Area: Ingestion Dry-Run

**Objective:** Prove candidate pipeline preview without persistence (S2E-M7).

| Pipeline stage | Demo scenario (future) | Pass evidence |
|----------------|------------------------|---------------|
| **Source registered** | Owner doc or repo file registered | `source_id`, type, path in preview |
| **Chunk preview** | Section boundaries, line ranges | `SourceChunk` fields visible |
| **Candidate preview** | Proposed memories listed | `candidate_id`, scope, authority, uncertainty |
| **Quality gate** | Pass/fail per candidate | `quality_gate_result` with check IDs |
| **Dedupe scan** | Duplicate groups shown | `duplicate_group_id` |
| **Conflict scan** | Conflict IDs on blocked candidates | `conflict_scan_result` |
| **Owner review required** | Banner: awaiting owner action | No confirm without command |
| **auto_persist false** | FLAGS section explicit | No JSONL write |
| **auto_confirm false** | No pre-checked selections | Empty selection = no mutation |

**Fail if:** Preview writes JSONL; batch auto-confirms; quality gate bypassed.

---

## 10. Demo Proof Area: Owner Review

**Objective:** Prove explicit owner control — no default accept-all (S2E-M8).

| Action | Demo scenario (future) | Pass evidence |
|--------|------------------------|---------------|
| **Confirm selected** | Owner confirms one candidate from batch | Only selected ID promoted; audit trail |
| **Reject selected** | Owner rejects low-authority candidate | No truth write |
| **Request more evidence** | Defer external candidate | `owner_review_status=deferred` |
| **Mark historical** | Scope → `historical_only` before confirm | Badge visible |
| **Assign scope** | Owner overrides proposed scope | Logged metadata change |
| **Lower authority** | Owner downgrades provider claim | Cannot raise to `repo_evidence` |
| **Change salience** | Owner sets critical/normal/low | Confirmed value used in retrieval |
| **Explicit mutation only** | Every write tied to command + path | `--memory-os-path` declared |
| **No default accept all** | Batch with 10 candidates; confirm 2 | 8 remain pending |

**Fail if:** "Accept all" button; silent promotion; path not declared.

---

## 11. Demo Proof Area: Retrieval Discipline

**Objective:** Prove relevant-only, budgeted recall (S2E-M9).

| Discipline | Demo scenario (future) | Pass evidence |
|------------|------------------------|---------------|
| **Relevant-only recall** | Coding query does not inject release-tag memories | Scope + relevance threshold applied |
| **Scope filter** | Project query excludes `session` working keys | Scope match logged |
| **Salience ranking** | Critical negative marker surfaces first | `no_release` in budget |
| **Authority ranking** | Repo/test beats doc snapshot on same subject | Authority in explainability |
| **Time-aware retrieval** | Fresher evidence ranks higher | Recency in `why_selected` |
| **Uncertainty warning/exclusion** | `needs_review` excluded; `stale` warned | Uncertainty badge |
| **Context budget** | Max 5 records — 20 available | Limitation line if truncated |
| **No inject-all-memory** | Large store loaded; only subset used | Count in explainability footer |

**Fail if:** All memories injected; blocked record in answer; provider fills `unknown`.

---

## 12. Demo Proof Area: Explainability

**Objective:** Prove every used memory is explained (S2E-M8 + S2E-M9 §11).

| Field | Must appear in recall output |
|-------|------------------------------|
| **Why memory was used** | `why_selected` plain language |
| **Source/provenance** | Authority label + `captured_by` |
| **Confidence** | Band: high / medium / low |
| **Lifecycle** | Current / Historical / Pending |
| **Stale/conflict markers** | Visible when active — never hidden |
| **Owner confirmation status** | confirmed / pending |

**Fail if:** Memory used without explainability block; markers collapsed for brevity.

---

## 13. Demo Proof Area: No Hidden Truth Creation

**Objective:** Prove governance end-to-end — the Stage 2E trust contract.

| Proof item | Demo scenario (future) | Pass evidence |
|------------|------------------------|---------------|
| **No hidden persistence** | Dry-run → inspect JSONL unchanged | File hash or line count same |
| **No provider/tool/internet direct truth** | External input → candidate only until confirm | `needs_review` until owner gate |
| **No background learning** | No cron/scheduled writes | Audit log shows owner-initiated only |
| **No auto-confirm** | Provider-teacher source blocked | `AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES` respected |
| **No release/tag claim** | Demo does not assert v5.0.0 or acceptance | `no_release` marker honored |
| **Every mutation owner-visible** | Confirm/reject/supersede in command transcript | Audit trail inspectable |

**Fail if:** JSONL changes without owner command; release readiness claimed; provider output in `can_memory_answer()` path unconfirmed.

---

## 14. Required Future Demo Commands / Interactions

**Design only — no implementation in S2E-M11.** Future demo may use CLI, chat commands, or UI — all must map to explicit owner-visible steps.

| Future flow | Purpose | Maps to |
|-------------|---------|---------|
| **inspect project memory** | Show checkpoint, branch, HEAD, blockers with authority | S2E-M1/M2 project facts |
| **show memory health** | Run read-only health report | S2E-M4 |
| **preview ingestion batch** | Open `IngestionDryRunPreview` for `batch_id` | S2E-M7 §10 |
| **review candidate** | Single/batch owner review | S2E-M8 §4 |
| **show conflict** | Open conflict preview for `conflict_id` | S2E-M6 §13 |
| **preview dedupe** | Open consolidation merge preview | S2E-M5 §7 |
| **recall with explanation** | `memory recall` + explainability block | S2E-M9 §11 |
| **confirm/reject selected** | Explicit mutation with path | Stage 2C + S2E-M8 |

### Example end-to-end demo script (future)

```text
1. inspect project memory          → show Stage 2E, branch, HEAD, blockers
2. show memory health              → report stale/conflict/boundary findings
3. preview ingestion batch <id>    → dry-run; auto_persist=false
4. show conflict <id>              → docs_vs_repo sides visible
5. review candidate --select 2     → confirm 2, reject 1, defer rest
6. recall with explanation <query>   → budgeted recall + why_selected
7. inspect JSONL path              → prove only confirm step mutated store
```

---

## 15. Pass/Fail Criteria

| Verdict | Definition | Owner action |
|---------|------------|--------------|
| **PASS** | All 11 proof areas demonstrated with evidence; no safety blockers; no hidden mutation | Eligible for owner decision on next stage |
| **PASS_WITH_NOTES** | All areas demonstrated; minor UX/gap notes documented; no safety blockers | Owner may authorize implementation with notes |
| **FAIL_OWNER_REVIEW** | Owner review flow incomplete — accept-all, missing defer/reject, or unclear mutation | Fix UX/flow before implementation |
| **FAIL_SAFETY_BLOCKER** | Provider/tool/internet truth, hidden persistence, auto-fix, or auto-resolution observed | Halt — safety regression |
| **FAIL_EVIDENCE_GAP** | Claims without citation, repo/test overridden by docs, or missing provenance on confirmed memory | Halt — evidence discipline regression |

**S2E-M11 note:** This checkpoint commits the **plan only**. No verdict is assigned until a future authorized demo execution.

---

## 16. Owner Decision After S2E-M11

Stage 2E design is complete when this plan is committed. **No automatic next step.** Owner must choose one path:

| Decision code | Meaning |
|---------------|---------|
| **AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE** | Owner approves roadmap amendment for implementation checkpoints (runtime, ingestion, health, etc.) with explicit file budgets |
| **REQUEST_MORE_DESIGN_OR_UX_HARDENING** | Additional design/UX checkpoints before any implementation |
| **HOLD_STAGE2E_NO_IMPLEMENTATION** | Keep design frozen; no implementation work |
| **REJECT_STAGE2E_DIRECTION** | Owner rejects current Memory OS completion direction; requires new roadmap amendment |

**Rules:**

- Do **not** mark any decision automatically in `PROJECT_STATUS`
- Do **not** start implementation without `AUTHORIZE_NEXT_MEMORY_OS_IMPLEMENTATION_STAGE`
- Release/tag remains blocked unless owner explicitly accepts later via separate governance act

---

## 17. Blocked Work After S2E-M11

Until owner authorizes next stage, all remain **BLOCKED**:

| Blocker | Detail |
|---------|--------|
| **Release/tag** | `v5.0.0` not created; owner acceptance pending |
| **Bulk import implementation** | Design only (S2E-M7) |
| **UI/menu implementation** | Design only (S2E-M8) |
| **Project Memory OS runtime** | Contracts exist; no services wired |
| **Internet/tool learning** | Safety plan only (S2E-M10) |
| **Provider truth** | Candidate-only rule permanent unless future trust policy |
| **LoRA/QLoRA** | Not in Stage 2E scope |
| **Hidden persistence** | S2D discipline — regression-tested at demo |
| **Autonomous learning** | Explicit ban (S2E-M10 §15) |
| **Demo execution** | Plan only — not run in S2E-M11 |

---

## 18. Final Owner-Visible Conclusion

### Stage 2E design status

When this document and `PROJECT_STATUS` update are committed:

- **S2E-M0 through S2E-M11 design/audit sequence is complete**
- Ten connected audit/design/plan documents define the Memory OS governance stack
- Stage 2C/2D certified kernel remains the implementation anchor
- No runtime behavior changed in Stage 2E design checkpoints

### Implementation status

- **Implementation still needs owner authorization**
- Demo criteria are defined but **not executed**
- No release, tag, or "50% complete" product claim without future demo PASS + owner acceptance

### Next action

```text
OWNER_DECISION_REQUIRED_AFTER_S2E_M11
```

Owner chooses: authorize implementation, request more design, hold, or reject direction. **Automatic coding must not begin.**

---

*S2E-M11 complete at demo-plan level. Stage 2E design sequence closed pending owner decision.*
