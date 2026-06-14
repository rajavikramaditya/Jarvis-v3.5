# Memory Health and Self-Audit Plan

**Checkpoint:** S2E-M4 — Memory Health and Self-Audit Plan  
**Date:** 2026-06-14  
**Start HEAD:** `baaea16` — `docs: design evidence citation memory`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit only — no source, test, contract, runtime, or auto-fix implementation  
**Evidence base:** S2E-M1/M2/M3 audits, Stage 2C/2D Memory OS, `memory_management_service.py`, `MEMORY_STORE_AUTHORITY_BOUNDARY.md`

---

## 1. Executive Verdict

**Memory Health and Self-Audit are needed and are now planned at the check/report level.** They are **not** authorized for runtime services, CLI commands, auto-fix, deduplication, conflict resolution, or persistence changes.

### Why they are needed

Stage 2C delivers **memory audit/export/archive** (`MemoryManagementService.audit`) over loaded v4 JSONL state, but it counts lifecycle buckets only — it does not systematically detect:

- Stale or contradictory project facts
- Orphan teaching candidates
- Missing provenance or timestamps
- JSONL integrity failures
- v3/v4/working-memory boundary violations
- Evidence citation health issues (S2E-M3)
- Project-memory drift (S2E-M2)

As Memory OS scales toward ingestion (S2E-M7) and owner UX (S2E-M8), **silent rot** (stale truth, duplicate floods, open conflicts) would erode owner trust without a governed health layer.

### What problem they solve

- **Visibility:** Owner-readable health summary before release, bulk import, or checkpoint claims
- **Safety:** Detect issues without mutating records
- **Continuity:** Bridge Stage 2C audit commands → S2E-M5 dedup → S2E-M6 conflict → S2E-M11 demo proof
- **Authority:** Health checks use repo/test evidence; never certify provider/tool output as healthy truth

### What remains blocked

- Health runtime service / CLI wiring
- Auto-fix (delete, merge, supersede, archive)
- Consolidation implementation (S2E-M5)
- Large-scale conflict detection implementation (S2E-M6)
- Ingestion, UI/menu, tag/release
- Source/contract/test changes

---

## 2. Existing Foundation It Connects To

| Foundation | Health plan connection |
|------------|------------------------|
| **S2E-M1 audit** | Memory health scope; stale/conflict/orphan detection requirements |
| **S2E-M2 contracts** | `StaleMarker`, `ConflictMarker`, `NegativeMemoryMarkers`, lifecycle/uncertainty fields to validate |
| **S2E-M3 design** | Citation/provenance/freshness checks; quote vs summary violations |
| **Stage 2C management** | `memory inspect/candidates/audit/export/archive` — audit baseline; export snapshot pattern |
| **Stage 2D authority** | v4 JSONL vs v3 JSON vs working memory vs v5 `show memory` boundary checks |
| **`--memory-os-path`** | Health must verify explicit path; flag hidden/default persistence |
| **`PROJECT_STATUS`** | Live snapshot cross-check vs repo/test for project-memory health |
| **Repo/test priority** | Health revalidation uses git + test commands, not doc prose alone |

**Integration rule:** Health is a **read-only diagnostic layer** atop existing stores — not a new memory silo.

---

## 3. Health Check Taxonomy

Future runnable checks (design IDs — implementation deferred):

| Check ID | Detects | Primary store |
|----------|---------|---------------|
| `HC-STALE-MEM` | Memories past `stale_after` / `valid_until` still `current_truth` | v4 JSONL, project memory |
| `HC-DUP-EXACT` | Identical `memory_id` or content hash duplicates | v4 JSONL |
| `HC-DUP-NEAR` | Near-duplicate summaries/candidates (preview only) | v4 JSONL → S2E-M5 |
| `HC-CONFLICT` | Open `ConflictMarker` or contradictory confirmed records | project memory → S2E-M6 |
| `HC-ARCH-SUPER-COUNT` | Superseded/archived still counted as active | v4 JSONL |
| `HC-ORPHAN-CAND` | `TeachingCandidate` without observation/source link | v4 JSONL |
| `HC-PROV-MISSING` | Record missing `schema_version`, provenance, or `evidence_refs` | all durable records |
| `HC-TIME-MISSING` | Required temporal fields absent (`created_at`, `observed_at`) | project + evidence |
| `HC-JSONL-INTEGRITY` | Malformed lines, schema mismatch, duplicate IDs | v4 JSONL |
| `HC-BOUNDARY` | v3 record in v4 path, working memory persisted, wrong store | S2D-M3 rules |
| `HC-PENDING-REVIEW` | Candidates `needs_review` older than threshold | evidence + project |
| `HC-LOW-CONF` | Confirmed record with `confidence_score` below policy floor | project memory |
| `HC-NEG-RULE` | Release/tag attempted while `no_tag`/`no_release` markers active | project memory |
| `HC-EVIDENCE-STALE` | Citation freshness failed (S2E-M3) | evidence layer |
| `HC-PM-STALE` | Project checkpoint/test/HEAD claims stale | project memory |
| `HC-OWNER-DEC-CONFLICT` | Contradictory `OwnerDecisionRecord` pairs | project memory |
| `HC-TEST-STALE` | `TestEvidenceRecord` superseded by newer run | project memory |

---

## 4. Required Health Fields

Every future health finding must serialize as a **HealthFinding** record (design type):

| Field | Requirement |
|-------|-------------|
| `health_check_id` | Taxonomy ID from §3 |
| `checked_at` | ISO UTC runtime timestamp |
| `memory_store_path` | Explicit path audited (`--memory-os-path` or project-memory path) or `read_only:status_aggregator` |
| `scope` | `ProjectMemoryScope` or store scope (`v4_memory_os`, `v3_runtime`, `working`, `project`) |
| `authority_source` | Source used to evaluate finding |
| `lifecycle` | Affected record lifecycle state |
| `severity` | `critical` \| `warning` \| `info` |
| `confidence` | 0.0–1.0 on finding itself |
| `issue_type` | Stable machine-readable code |
| `affected_record_ids` | Tuple of IDs (empty if store-level) |
| `evidence_refs` | Command output, file path, commit hash |
| `recommended_owner_action` | Plain-language next step |
| `auto_fix_allowed` | **false** by default (S2E-M4 rule) |
| `provenance` | `{checked_by, check_command, schema_version}` |

---

## 5. Severity Model

| Severity | When | Examples |
|----------|------|----------|
| **critical** | Blocks trustworthy owner action or violates truth contract | Confirmed memory missing provenance; repo HEAD ≠ status HEAD; release requested with `no_release`; JSONL parse failure; confirmed record with provider-only source |
| **warning** | Degraded trust; needs owner review soon | Stale `current_truth`; duplicate pending candidates; pending review > N days; test evidence older than latest discover |
| **info** | Informational counts; no immediate action | Archived count; low-value memories; historical-only records; superseded inventory |

**Rule:** Severity never auto-escalates to mutation. Critical findings appear in owner summary top section.

---

## 6. Stale Memory Detection Plan

| Signal | Detection | Severity |
|--------|-----------|----------|
| `stale_after` passed | `now > stale_after` and `is_stale=false` | warning → critical if `current_truth` |
| `expires_at` passed | lifecycle should be `expired` | warning |
| `last_verified_at` old | No revalidation within policy window | warning |
| `current_truth=false` but used in answer path | Policy violation (future retrieval audit) | critical |
| `historical_only` scope | Must not authorize actions | info if correct; warning if `current_truth` |
| Old checkpoint evidence | `CheckpointMemoryRecord` superseded | info |
| Old test evidence | Newer `TestEvidenceRecord` exists for same command | warning on old row |
| Superseded owner decision | Newer `OwnerDecisionRecord` with `supersedes` link | info on old |
| `revalidation_needed` | Per S2E-M3 freshness rules | warning |

**Handoff:** Stale duplicates may feed S2E-M5 preview; stale conflicts feed S2E-M6.

---

## 7. Duplicate and Consolidation Pre-Check Plan

| Duplicate class | Detection | S2E-M4 action | S2E-M5 handoff |
|-----------------|-----------|---------------|----------------|
| Exact duplicate | Same `memory_id` or identical content hash | Report `HC-DUP-EXACT` | Merge preview candidate |
| Near duplicate | Normalized summary similarity (threshold TBD) | Report `HC-DUP-NEAR` | Owner-review merge preview |
| Same source duplicate | Same `provenance.source_id` + type | warning | Consolidation preview |
| Same meaning duplicate | Semantic similarity (future; not truth merge) | warning | S2E-M5 design |
| Candidate flood | >N pending candidates per source | warning | Ingestion throttle (S2E-M7) |

**Rules:**

- **Consolidation preview only** in health report — list pairs/groups
- **No auto-merge**
- **No deletion**
- Export preview refs for S2E-M8 owner UX

---

## 8. Conflict Pre-Check Plan

| Conflict type | Detection | S2E-M4 action | S2E-M6 handoff |
|---------------|-----------|---------------|----------------|
| Direct contradiction | Conflicting `content_summary` same scope | `HC-CONFLICT` | Pair grouping |
| Stale vs current | `StaleMarker` + `current_truth` on sibling | warning/critical | Conflict graph |
| Roadmap vs status | Checkpoint next mismatch | `ConflictMarker` pattern | Open marker |
| Docs vs repo | HEAD/dirty tree mismatch | critical | Primary=repo |
| Owner decision conflict | Two active decisions same subject | critical | Supersession review |
| Test result conflict | pass vs fail same command window | warning | Supersede old |
| Provider/tool vs repo | Citation hash mismatch | warning | needs_review |

**Rules:**

- Emit/find `ConflictMarker` references only
- **No auto-resolution**
- Surface both sides in owner report

---

## 9. Orphan and Lifecycle Integrity Plan

| Condition | Expected | Violation |
|-----------|----------|-----------|
| Pending candidate | Linked `source_observation_id` or teach provenance | `HC-ORPHAN-CAND` critical |
| Confirmed memory | Prior candidate or explicit owner confirm path | `HC-PROV-MISSING` critical |
| Superseded record | `superseded_by` / `relationships.supersedes` populated | warning |
| Archived + `current_truth` | `current_truth` must be false | critical |
| Rejected record retrievable | `can_memory_answer` must be false | critical |
| Expired record answerable | Policy block | critical |
| Action outcome claim | Linked `TestEvidenceRecord` or `evidence_refs` | warning if missing |

Aligns with `memory_organization.validate_memory_record` rules — health extends to project memory + JSONL file scan.

---

## 10. JSONL and Store Boundary Integrity Plan

| Check | Detection |
|-------|-----------|
| Malformed JSONL | Line parse errors in `_load_memory_os_jsonl` path |
| Missing `schema_version` | Row validation per `memory_organization` |
| Unsupported `record_version` | Schema gate |
| Duplicate `record_id` | Same ID two rows |
| v3 in v4 file | `MemoryItem` shape in v4 JSONL |
| v4 in v3 JSON | Memory OS row types in v3 store |
| Working memory persisted | Session keys in JSONL (forbidden) |
| Hidden persistence | Default path teach without `--memory-os-path` (S2D-M2 regression) |
| v5 `show memory` confusion | Label check — not v4 truth (manual checklist in self-audit) |
| Committed private artifacts | Untracked `*memory_os_confirmation.jsonl` in repo root (info/warning) |

**Explicit path rule:** Health audit refuses to run write checks without declared `memory_os_path` / project-memory path in report provenance.

---

## 11. Evidence and Citation Health Plan

Per S2E-M3 `EVIDENCE_CITATION_MEMORY_DESIGN.md`:

| Check | Violation |
|-------|-----------|
| Citation missing path/URL | `HC-PROV-MISSING` |
| Quote without `quote_boundary` | warning |
| Summary without `summary_boundary` | warning |
| Summary labeled as quote | critical |
| Stale evidence + `current_truth` | critical |
| Provider/tool/internet promoted to confirmed | critical |
| Missing checksum when excerpt stored | warning |
| `revalidation_needed` ignored | warning |

Provider/tool/internet rows must remain `needs_review` — health certifies **structure**, not external truth.

---

## 12. Project Memory Health Plan

Per S2E-M2 `project_memory.py`:

| Check | Source |
|-------|--------|
| Checkpoint state stale | `CheckpointMemoryRecord` vs `PROJECT_STATUS` |
| Branch/HEAD mismatch | `RepoEvidenceRecord` vs `git rev-parse` |
| Test evidence old | `TestEvidenceRecord` vs latest command run |
| Owner decision missing | Blocked work in status without `OwnerDecisionRecord` |
| Blocked work not marked | Negative markers absent when status says blocked |
| Negative-rule markers missing | `no_release` when release pending claim |
| Stale PROJECT_STATUS claim | Status HEAD ≠ git |
| Release/tag conflict | `no_tag`/`no_release` + tag exists or release claimed |

Uses `authority_rank()` — repo/test findings outrank doc-derived rows in conflict summary.

---

## 13. Owner-Readable Self-Audit Report Format

**Default output:** compact sections, not raw JSONL dump.

```text
JARVIS Memory Health Report
checked_at: <ISO>
stores_audited: v4:<path>|project:<path>|status:PROJECT_STATUS.md

SUMMARY
  critical: <n>
  warning: <n>
  info: <n>
  pending_review: <n>
  stale_records: <n>
  open_conflicts: <n>

CRITICAL BLOCKERS
  - <issue_type>: <one-line> | action: <recommended_owner_action>
  - evidence: <evidence_ref>

WARNINGS
  - ...

PENDING REVIEW
  - candidate_id / evidence_id: <summary> | since: <date>

STALE RECORDS
  - record_id: <reason> | stale_after: <date>

CONFLICTS (open)
  - conflict_id: <side_primary> vs <side_secondary>

STORE BOUNDARY
  - v4 path: <path> | v3 path: <path> | working: session-only OK/FAIL

RECOMMENDED NEXT OWNER ACTION
  - <plain language>

PROOF / EVIDENCE REFS
  - git: <hash> | test: <command> | file: <path>
```

**Extends** `MemoryManagementService.audit()` summary — adds cross-store and project-memory dimensions. Full export remains opt-in via existing `export_snapshot` (Stage 2C), not default self-audit.

---

## 14. Safety and No-Auto-Fix Rule

| Rule | Status |
|------|--------|
| Self-audit reports only | **MANDATORY** |
| No automatic deletion | **MANDATORY** |
| No automatic merge | **MANDATORY** |
| No automatic supersession | **MANDATORY** |
| No automatic archive | **MANDATORY** |
| No hidden persistence | **MANDATORY** |
| Owner confirmation for any mutation | **MANDATORY** |
| `auto_fix_allowed` default | **false** |

Health runtime (future checkpoint) may **suggest** `memory supersede` / `archive` commands — owner must execute explicitly via Stage 2C CLI.

---

## 15. Integration with Future Checkpoints

| Checkpoint | S2E-M4 feed |
|------------|-------------|
| **S2E-M5** Consolidation | Duplicate pre-check taxonomy + preview-only groups |
| **S2E-M6** Conflict detection | Conflict pre-check types + open marker discipline |
| **S2E-M7** Ingestion | Orphan/candidate flood checks; path gate |
| **S2E-M8** Owner UX | Report format §13; recommended actions |
| **S2E-M9** Retrieval | Stale/low-conf findings inform retrieval eligibility |
| **S2E-M11** Demo | Health report as owner-visible proof artifact |

---

## 16. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| Claiming health without runnable evidence | **FORBIDDEN** |
| Auto-fixing health issues | **FORBIDDEN** |
| Hiding conflicts | **FORBIDDEN** |
| Ignoring stale records | **FORBIDDEN** |
| Silent duplicate merge | **FORBIDDEN** |
| Silent record deletion | **FORBIDDEN** |
| Provider/tool/internet as health authority | **FORBIDDEN** |
| Old docs as current truth | **FORBIDDEN** |
| Fake test claims | **FORBIDDEN** |
| Tag/release without owner acceptance | **FORBIDDEN** |

---

## 17. Owner-Visible Conclusion

### What is now planned

- Full health check taxonomy (17+ check types)
- HealthFinding field schema with severity and no-auto-fix default
- Stale, duplicate pre-check, conflict pre-check, orphan/lifecycle, JSONL/boundary, evidence, and project-memory plans
- Owner-readable self-audit report format
- Explicit integration with S2E-M1–M3 and Stage 2C/2D

### What is still missing

- Runnable health service / CLI command
- Automated revalidation jobs (git/test re-run)
- Consolidation merge engine (S2E-M5)
- Conflict resolution engine (S2E-M6)
- Owner UX for health dashboard (S2E-M8)

### What S2E-M5 should do next

**S2E-M5 — Consolidation / Deduplication Design:** define safe merge/compression previews from `HC-DUP-*` findings — owner-review candidates only, no truth deletion, handoff from §7 duplicate pre-check plan.

---

## Appendix — Evidence Citations

| Claim | Evidence |
|-------|----------|
| Stage 2C audit | `memory_management_service.py` — `audit()`, `export_snapshot()` |
| Store boundary | `docs/audits/MEMORY_STORE_AUTHORITY_BOUNDARY.md` |
| Evidence health | `docs/audits/EVIDENCE_CITATION_MEMORY_DESIGN.md` |
| Project memory fields | `core/contracts/v4/project_memory.py` |
| S2E-M1 health scope | `docs/audits/JARVIS_PROJECT_MEMORY_OS_ARCHITECTURE_AUDIT.md` §5 |
| Roadmap S2E-M4 | `docs/master/JARVIS_MASTER_ROADMAP.md` §S2E-M4 |

---

*End of S2E-M4 plan. No source or test files modified.*
