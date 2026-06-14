# Large-Scale Conflict Detection Design

**Checkpoint:** S2E-M6 — Large-Scale Conflict Detection Design  
**Date:** 2026-06-14  
**Start HEAD:** `f1ba0a2` — `docs: design memory consolidation dedup`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit only — no source, test, contract, runtime, auto-resolution, or persistence  
**Evidence base:** S2E-M1–M5 audits, Stage 2C supersession/archive, Stage 2D authority boundary, `memory_organization.py`, `project_memory.py`

---

## 1. Executive Verdict

**Large-scale conflict detection is needed and is now designed at the taxonomy, marker, preview, and routing level.** It is **not** authorized for runtime services, conflict resolvers, auto-resolution, consolidation runtime, ingestion, persistence, retrieval, CLI wiring, or tag/release.

### Why it is needed

Memory OS and Project Memory OS accumulate **competing truths** across:

- Owner-confirmed memories (Stage 2C)
- Project-fact records (S2E-M2)
- Evidence citations (S2E-M3)
- Health findings (S2E-M4 `HC-CONFLICT`)
- Consolidation groups blocked by open conflicts (S2E-M5)
- Live repo/test evidence vs doc snapshots

Without governed conflict detection, JARVIS may answer with stale facts, merge contradictory records silently, or let provider/tool/internet output override repo/test authority. At scale, manual agent discipline cannot reliably surface every contradiction.

### What problem it solves

- **Taxonomy:** Classify conflict types before any mutation
- **Markers:** Durable `ConflictMarker` records (extends S2E-M2) with severity and uncertainty
- **Authority-aware comparison:** Repo/test wins over docs; owner decisions gate direction
- **Stale vs current:** Distinguish supersession from unresolved contradiction
- **Owner preview:** Compact competing-claims report with explicit actions — no default mutation
- **Handoffs:** Health counts conflicts; consolidation blocks merge; ingestion scans candidates (S2E-M7+)

### What remains blocked

- Conflict detection runtime / resolver services
- Auto-delete, auto-supersede, auto-archive, auto-merge
- Consolidation runtime (S2E-M5 design only)
- Ingestion, UI/menu, persistence, retrieval indexing
- Source/contract/test changes
- Tag `v5.0.0` / owner release acceptance claims

---

## 2. Existing Foundation It Connects To

| Foundation | Conflict detection connection |
|------------|------------------------------|
| **S2E-M1 audit** | Project-fact layer; docs/repo conflict requirement; no truth deletion |
| **S2E-M2 contracts** | `ConflictMarker`, `StaleMarker`, `ProjectMemoryUncertainty`, `authority_rank()`, `LOW_AUTHORITY_SOURCES` |
| **S2E-M3 design** | Citation checksum/freshness; quote/summary boundary; provider/tool candidate-only |
| **S2E-M4 health plan** | `HC-CONFLICT`, `HC-OWNER-DEC-CONFLICT`, `HC-PM-STALE`, `HC-TEST-STALE` → emit markers only |
| **S2E-M5 consolidation** | `conflict_flags` block merge approval; no compress conflicting records |
| **Stage 2C supersession** | `memory supersede`, `MemoryConfirmationService.supersede_memory` — owner-initiated resolution pattern |
| **Stage 2C archive** | `MemoryManagementService` archive — explicit lifecycle, not delete |
| **Stage 2D authority** | v4 JSONL owner-confirmed truth; v3/working separate; `--memory-os-path` explicit path |
| **`PROJECT_STATUS` / roadmap / `AGENTS`** | Status = current snapshot; roadmap = checkpoint order; blueprint = architecture direction; `AGENTS` = agent behavior rules |
| **Repo/test priority** | `RepoEvidenceRecord`, `TestEvidenceRecord` primary in conflict comparison |

**Integration rule:** Conflict detection is a **read-only diagnostic and preview layer** atop existing stores — it finds, classifies, and routes; it does not resolve.

---

## 3. Conflict Taxonomy

Future detection must classify conflicts into stable `conflict_type` codes:

| Type | Definition | Primary stores |
|------|------------|----------------|
| **direct_contradiction** | Mutually exclusive facts same scope (e.g. two confirmed memories assert opposite values) | v4 JSONL, project memory |
| **stale_vs_current** | Old truth still `current_truth` while newer evidence exists without supersession | project memory, evidence |
| **roadmap_vs_project_status** | Roadmap next-checkpoint ≠ `PROJECT_STATUS` next allowed | project memory, docs |
| **docs_vs_repo** | `PROJECT_STATUS` HEAD/branch/dirty claim ≠ live git evidence | project memory, repo evidence |
| **old_test_vs_fresh_test** | Older `TestEvidenceRecord` pass/fail counts conflict with newer run same command | project memory |
| **owner_decision_conflict** | Two active `OwnerDecisionRecord` authorize/reject same subject | project memory |
| **preference_change** | New owner preference contradicts prior confirmed preference without supersede | v4 JSONL |
| **project_status_change** | Checkpoint complete/active claim disagrees with repo/test proof | project memory |
| **authority_source_conflict** | Same claim backed by unequal authority sources (docs vs repo/test) | cross-store |
| **provider_tool_internet_vs_repo_test** | Low-authority citation contradicts repo/test evidence | evidence, candidates |
| **duplicate_with_different_meaning** | Near-duplicate text but incompatible semantics (not mergeable dedup) | v4 JSONL → S2E-M5 handoff |
| **permission_safety_conflict** | Action attempted while `NegativeMemoryMarkers` or `AGENTS` rule blocks | project memory |
| **lifecycle_conflict** | Record lifecycle inconsistent with usage (superseded still answerable, archived still `current_truth`) | v4 JSONL, project memory |

**Detection output:** One or more `ConflictMarker` records (or preview rows) per detected instance — never silent collapse.

---

## 4. Conflict Marker Model

Extends S2E-M2 `ConflictMarker` with required future fields for large-scale detection reports:

| Field | Requirement |
|-------|-------------|
| `conflict_id` | Stable ID (`record_id` in contract); UUID or deterministic hash of sides + type |
| `detected_at` | ISO UTC when scan found conflict |
| `conflict_type` | Taxonomy code from §3 |
| `severity` | `critical` \| `warning` \| `info` |
| `uncertainty_state` | `conflicting` \| `stale` \| `needs_review` \| `blocked` \| `unknown` |
| `affected_record_ids` | Tuple of memory/project/evidence IDs |
| `source_refs` | Paths, URLs, commands cited |
| `authority_sources` | Tuple of `ProjectMemoryAuthoritySource` per side |
| `current_truth_candidates` | Record IDs asserting current truth |
| `stale_candidates` | Record IDs flagged stale but still active |
| `owner_decision_refs` | Linked `OwnerDecisionRecord` IDs |
| `test_evidence_refs` | Linked `TestEvidenceRecord` IDs |
| `recommended_owner_action` | Plain-language next step |
| `auto_resolution_allowed` | **false** — mandatory |
| `provenance` | `{detected_by, scan_command, schema_version, memory_store_path}` |

**Contract alignment:** S2E-M2 `ConflictMarker` already has `side_primary`, `side_secondary`, `related_record_ids`, `status` (`open` \| `acknowledged`). Future runtime maps extended fields into preview JSON; contract amendment deferred to owner authorization.

**Status lifecycle (design):** `open` → `acknowledged` (owner saw preview) → resolution only via explicit Stage 2C command — marker may remain `open` until owner acts; no auto-close.

---

## 5. Severity and Uncertainty Model

### Severity

| Severity | When | Examples |
|----------|------|----------|
| **critical** | Blocks trustworthy owner action or violates truth contract | Release/tag conflict with `no_release`; repo HEAD ≠ status HEAD; confirmed memory direct contradiction; provider-only source marked confirmed; blocked work marked active |
| **warning** | Degraded trust; review soon | Old test pass vs newer fail same command; stale `current_truth`; roadmap/status next-checkpoint drift; duplicate-with-different-meaning |
| **info** | Historical timeline preserved; no immediate action | Superseded decision still readable; old checkpoint row vs latest (both `historical_only`); archived inventory conflict notation |

### Uncertainty states

| State | Meaning |
|-------|---------|
| **conflicting** | Two or more credible sides; no authority winner without owner/repo/test gate |
| **stale** | One side outdated by time/evidence; may resolve via supersession not contradiction |
| **needs_review** | Low-authority or inferred input; owner must classify |
| **blocked** | Negative memory or policy forbids action until owner clears |
| **unknown** | Insufficient evidence to classify; request more evidence |

**Rule:** Severity and uncertainty are **independent** — e.g. `warning` + `conflicting` is valid. Neither triggers mutation.

---

## 6. Stale vs Current Conflict Rules

| Signal | Rule |
|--------|------|
| `current_truth` flag | Only one side per scope may be `current_truth=true` without open `stale_vs_current` or `direct_contradiction` |
| `historical_only` scope | Must not authorize actions; conflict with `current_truth` on same subject → `warning` minimum |
| `stale_after` | Passed → row is stale candidate; if still `current_truth` → `stale_vs_current` |
| `last_verified_at` | No revalidation within policy → escalate stale severity |
| `source_timestamp` | Older than competing repo/test capture → stale side |
| `checkpoint_completed_at` | Old checkpoint row vs latest `PROJECT_STATUS` → stale unless `historical_only` |
| `owner_accepted_at` | Newer decision supersedes older on same subject — stale if old still active |
| `superseded_at` | Superseded row must not be `current_truth` — lifecycle conflict if violated |
| Old checkpoint state vs latest | Info if both historical; critical if old marked complete while tests fail |
| Old owner decision vs latest | Info on archived decision; critical if both authorize opposite actions |

**Distinction:** `stale_vs_current` often resolves via **supersession preview** (S2E-M5); `direct_contradiction` requires **owner choice** between competing confirmed truths.

---

## 7. Authority-Aware Conflict Rules

| Authority rule | Conflict behavior |
|----------------|-------------------|
| **Repo/test evidence beats docs** | `docs_vs_repo` and `authority_source_conflict` default primary = repo/test side in preview comparison — not auto-applied mutation |
| **`PROJECT_STATUS` current snapshot beats old audit docs** | Audit doc claiming checkpoint state ≠ live status → status + repo re-check wins in preview |
| **Roadmap controls checkpoint order** | `roadmap_vs_project_status` — roadmap orders work; status records completion; both cited, neither alone auto-wins fact claims |
| **Blueprint controls architecture direction** | Blueprint never overrides repo/test for live facts |
| **`AGENTS` controls agent behavior** | Permission conflicts reference `AGENTS` negative rules |
| **Provider/tool/internet cannot override owner/repo/test** | `provider_tool_internet_vs_repo_test` — low side stays candidate; never auto-promoted |
| **Inferred memory is lowest authority** | Cannot win conflict without owner confirmation |
| **Owner-confirmed decision** | `OwnerDecisionRecord` can authorize/reject direction; does not auto-mutate memory rows |

Uses S2E-M2 `authority_rank()` and `CONFIRMED_TRUTH_AUTHORITY_SOURCES` / `LOW_AUTHORITY_SOURCES` for side ordering in previews only.

---

## 8. Project Conflict Model

| Conflict case | Detection signal | Severity default |
|---------------|------------------|------------------|
| **Branch/HEAD mismatch** | `PROJECT_STATUS` HEAD ≠ `git rev-parse HEAD` | critical |
| **Checkpoint state mismatch** | Status says complete; roadmap says blocked; tests fail | critical |
| **Roadmap next-checkpoint mismatch** | Status next ≠ roadmap next allowed | warning |
| **`PROJECT_STATUS` stale claim** | HEAD line older than latest commit on branch | warning → critical if release claimed |
| **Release/tag acceptance conflict** | Tag exists or acceptance claimed while `no_release` / pending | critical |
| **Test evidence mismatch** | Status test summary ≠ latest `TestEvidenceRecord` | warning |
| **Blocked work accidentally marked active** | Consolidation/ingestion marked started while roadmap blocks | critical |
| **Owner decision conflict** | Two active decisions same `checkpoint_id` or subject | critical |
| **Commit evidence missing** | Checkpoint complete without `RepoEvidenceRecord` commit hash | warning |

Project conflicts feed `CheckpointMemoryRecord`, `RepoEvidenceRecord`, `TestEvidenceRecord`, and `OwnerDecisionRecord` cross-checks — same preview pipeline as memory conflicts.

---

## 9. Memory Conflict Model

| Conflict case | Detection | Notes |
|---------------|-----------|-------|
| **Confirmed memory contradiction** | Two `MemoryRecord` same scope, incompatible `content_summary` | `direct_contradiction` |
| **Confirmed vs rejected** | Rejected candidate content matches confirmed memory | lifecycle + contradiction |
| **Superseded memory still current** | `lifecycle=superseded` but `current_truth=true` | `lifecycle_conflict` critical |
| **Archived memory still retrievable as truth** | `can_memory_answer` true on archived | critical per S2E-M4 |
| **Expired memory still answerable** | Past `valid_until` in answer path | critical |
| **Candidate promoted without owner confirmation** | `MemoryRecord` without confirm provenance | critical |
| **Session/working memory treated as long-term truth** | Working keys in v4 JSONL or recall path | `HC-BOUNDARY` + lifecycle conflict |
| **v3/v4/project/working boundary** | Wrong store type in wrong file | Stage 2D boundary conflict |

Resolution path: owner runs `memory supersede`, `memory correct`, `reject`, or `archive` — never automatic.

---

## 10. Evidence Conflict Model

Connects to S2E-M3:

| Case | Conflict type | Rule |
|------|---------------|------|
| Same source, different summaries | `duplicate_with_different_meaning` or `direct_contradiction` | Compare checksums; both sides in preview |
| Quote/summary mismatch | `authority_source_conflict` | Quote is verbatim; summary labeled paraphrase — mismatch is critical if presented as quote |
| Stale citation as current truth | `stale_vs_current` | Freshness rules from S2E-M3 |
| Missing `source_timestamp` | `needs_review` uncertainty | Cannot rank staleness |
| Checksum/version mismatch | `docs_vs_repo` or `provider_tool_internet_vs_repo_test` | Newer verified checksum preferred in preview comparison only |
| Provider/tool/internet vs repo/test | `provider_tool_internet_vs_repo_test` | Repo/test side primary in preview |
| Citation without source path/URL | `HC-PROV-MISSING` handoff | critical if used in answer |

Evidence conflicts **never** auto-delete citations — supersede or mark `historical_only` after owner review.

---

## 11. Consolidation Safety Handoff

Per S2E-M5 §12:

| Rule | Requirement |
|------|-------------|
| **Conflict marker blocks merge approval** | Non-empty `conflict_flags` → `owner_approved` transition forbidden |
| **Unresolved conflicts cannot compress into one truth** | No single summary primary across open conflict sides |
| **Conflicting records cannot auto-merge** | Dedup near-match with semantic conflict → route here, not S2E-M5 merge |
| **Summary must preserve conflict flags** | `summary_of` rows include `open_conflict_ids` metadata |
| **Raw evidence must remain retained** | Archive/supersede only; no deletion to clear conflict |

Consolidation **defers** to conflict detection when `HC-CONFLICT` or open `ConflictMarker` present.

---

## 12. Health / Self-Audit Handoff

Per S2E-M4:

| Handoff | Behavior |
|---------|----------|
| Health audit can count conflicts | `HC-CONFLICT` tally in owner report § |
| Health audit surfaces critical blockers | Critical conflicts in report top section |
| Health audit must not auto-resolve | `auto_fix_allowed: false` on all findings |
| Owner report includes conflict evidence refs | `conflict_id`, `source_refs`, `test_evidence_refs` |

Health **finds** → conflict design **classifies and previews** → owner **resolves** via Stage 2C commands.

---

## 13. Conflict Preview and Owner Review

Compact owner preview format (design default):

```text
Conflict Preview
conflict_id: <id>
detected_at: <ISO>
conflict_type: <taxonomy_code>
severity: critical|warning|info
uncertainty_state: conflicting|stale|needs_review|blocked|unknown

SHORT SUMMARY
  <one-line plain language>

AFFECTED RECORDS
  <record_id>: <type> — <lifecycle> — current_truth=<bool>
  ...

COMPETING CLAIMS
  side_primary: "<claim text>" | authority=<source> | refs=[...]
  side_secondary: "<claim text>" | authority=<source> | refs=[...]

AUTHORITY COMPARISON
  repo_test_wins_preview: true|false  # informational only
  stale_current_status: stale_side=<id> current_side=<id>

RECOMMENDED OWNER ACTION
  <plain language>

POSSIBLE ACTIONS (no default — owner selects explicitly)
  keep_current       — retain primary side; mark secondary historical/rejected
  supersede_old      — run memory supersede / project-memory supersede preview
  reject_candidate   — reject low-authority or unconfirmed side
  mark_historical    — scope → historical_only without delete
  archive            — move non-primary to archived lifecycle
  request_more_evidence — defer; keep open marker

auto_resolution_allowed: false
provenance: {detected_by, scan_command, schema_version}
```

Maps to S2E-M8 owner UX; **no hidden persistence** of resolution.

---

## 14. No Auto-Resolution Rule

| Action | S2E-M6 status |
|--------|---------------|
| Automatic delete | **FORBIDDEN** |
| Automatic supersession | **FORBIDDEN** |
| Automatic archive | **FORBIDDEN** |
| Automatic merge | **FORBIDDEN** |
| Provider/tool/internet resolution | **FORBIDDEN** |
| Stale/current collapse without owner or repo/test authority | **FORBIDDEN** |
| Hidden persistence of resolution | **FORBIDDEN** |

Approved path: owner reviews preview → executes explicit Stage 2C / future project-memory command → optional `ConflictMarker` status `acknowledged`. Open markers may remain until owner acts.

---

## 15. Integration with Future Checkpoints

| Checkpoint | S2E-M6 feed |
|------------|-------------|
| **S2E-M7** Ingestion candidate pipeline | Conflict scan on every candidate batch; no promote while `open` conflict with repo/test; dry-run preview includes conflict_ids |
| **S2E-M8** Owner control UX | Conflict preview format §13; action buttons map to explicit commands only |
| **S2E-M9** Retrieval maturity | Uncertainty-aware retrieval deprioritizes `conflicting`/`stale` sides; never hides open conflicts |
| **S2E-M10** Tool/internet learning safety | All external evidence enters as candidate; conflict with repo/test blocks auto-use |
| **S2E-M11** Completion demo | Conflict detection demo proof — surface open marker, show preview, no auto-fix |

---

## 16. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| Hiding conflicts | **FORBIDDEN** |
| Resolving conflicts silently | **FORBIDDEN** |
| Treating provider/tool/internet as resolver | **FORBIDDEN** |
| Treating old docs as current truth | **FORBIDDEN** |
| Compressing conflicts into one summary truth | **FORBIDDEN** |
| Deleting records to make health green | **FORBIDDEN** |
| Fake test claims | **FORBIDDEN** |
| Release/tag without owner acceptance | **FORBIDDEN** |
| Bulk import implementation | **FORBIDDEN** |
| UI/menu implementation | **FORBIDDEN** |

---

## 17. Owner-Visible Conclusion

### What is now designed

- Conflict taxonomy (13+ types) across memory, project, and evidence layers
- Extended conflict marker model with severity, uncertainty, and authority fields
- Stale vs current and authority-aware comparison rules
- Project, memory, and evidence conflict detection models
- Owner preview format with explicit possible actions and no default mutation
- Handoffs to S2E-M4 health, S2E-M5 consolidation, and S2E-M7–M11 future work
- Explicit no-auto-resolution discipline

### What is still missing

- Conflict detection runtime and scan orchestration
- Conflict resolver service (intentionally not authorized)
- Persistence/retrieval of conflict markers at scale
- Owner UX surfaces (S2E-M8)
- Ingestion-time conflict scan (S2E-M7)
- Contract field expansion if preview schema exceeds S2E-M2 `ConflictMarker`

### What S2E-M7 should do next

Design the **Knowledge Ingestion Candidate Pipeline**: chunking, candidate creation, source tracking, dedupe, **conflict scan using this taxonomy**, owner review, and batch confirm/reject — all stopping at pending candidates without permanent truth until owner confirms.

---

*End of S2E-M6 design. No runtime implementation authorized.*
