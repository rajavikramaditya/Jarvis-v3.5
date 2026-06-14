# Memory Consolidation / Deduplication Design

**Checkpoint:** S2E-M5 — Consolidation / Deduplication Design  
**Date:** 2026-06-14  
**Start HEAD:** `5d7d90e` — `docs: plan memory health self audit`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit only — no source, test, contract, runtime, auto-merge, or auto-delete  
**Evidence base:** S2E-M1–M4 audits, Stage 2C supersession/archive, `memory_organization.py`, `project_memory.py`

---

## 1. Executive Verdict

**Consolidation and deduplication are needed and are now designed at the owner-review preview level.** They are **not** authorized for runtime services, auto-merge, auto-delete, auto-supersede, compression engines, or persistence changes.

### Why they are needed

Memory OS accumulates **duplicate and noisy records** across:

- Repeated teach/correct flows (Stage 2C)
- Pending teaching candidates and observations
- Project-memory evidence rows (S2E-M2)
- Evidence citations (S2E-M3)
- Health findings (S2E-M4 `HC-DUP-*`)

Without a governed consolidation path, owners face candidate floods, ambiguous recall, and stale summaries mistaken for current truth. Consolidation must **reduce noise without erasing evidence**.

### What problem it solves

- **Duplicate detection → review groups** instead of silent merge
- **Summary/compression memory** that links back to raw records — never replaces authority
- **Stale summary replacement** via supersession preview, not overwrite
- **Bridge** from health findings to owner UX (S2E-M8) and ingestion throttle (S2E-M7)

### What remains blocked

- Consolidation/dedup/compression runtime
- Auto-merge, auto-delete, auto-archive, auto-supersede
- Conflict resolution (S2E-M6)
- Ingestion, UI/menu, tag/release
- Source/contract/test changes

---

## 2. Existing Foundation It Connects To

| Foundation | Consolidation connection |
|------------|-------------------------|
| **S2E-M1 audit** | Project-fact layer; supersession model; no truth deletion |
| **S2E-M2 contracts** | `RelationshipLinks`, `StaleMarker`, lifecycle; project record types |
| **S2E-M3 design** | Citation chain; quote/summary boundary; checksum comparison for dup detection |
| **S2E-M4 health plan** | `HC-DUP-EXACT`, `HC-DUP-NEAR`, `HC-DUP-FLOOD` → handoff to this design |
| **Stage 2C supersession** | `memory supersede`, `MemoryConfirmationService.supersede_memory` — owner-initiated mutation pattern |
| **Stage 2C archive** | `MemoryManagementService` archive — explicit lifecycle, not delete |
| **Stage 2D boundary** | v4 JSONL only for owner-confirmed truth; no v3/working merge |
| **`--memory-os-path`** | Consolidation previews scoped to explicit path; no hidden store |
| **Authority model** | Repo/test evidence retained in merge groups; provider/tool never auto-merged |

---

## 3. Consolidation Scope

Future consolidation **may consider** (preview only):

| Category | Examples | Store |
|----------|----------|-------|
| Duplicate confirmed memories | Same semantic teach confirmed twice | v4 `MemoryRecord` |
| Duplicate pending candidates | Same `source_observation_id` teach candidates | v4 `TeachingCandidate` |
| Noisy observations | Redundant pipeline observations | `ObservationRecord` |
| Stale summaries | Old paraphrase still `current_truth` | project memory |
| Repeated checkpoint evidence | Multiple `CheckpointMemoryRecord` same ID | project memory |
| Repeated owner decisions | Duplicate decision text same subject | `OwnerDecisionRecord` |
| Repeated test evidence | Same command, same counts | `TestEvidenceRecord` |
| Repeated evidence citations | Same `source_id` + excerpt hash | evidence layer |
| Historical project facts | `historical_only` scope rows | project memory |
| Conversation/project summaries | Compressed timeline packs | future summary records |

**Out of scope for auto-consolidation:** v3.5 `MemoryService` items (separate store); working memory (session-only); provider/tool/internet rows without owner gate.

---

## 4. Deduplication Detection Model

Detection produces **ConsolidationReviewCandidate** groups only — **no mutation**.

| Method | Signal | Threshold (TBD at implementation) |
|--------|--------|-------------------------------------|
| Exact duplicate | Same `record_id` or identical normalized content hash | hash match |
| Same source duplicate | Same `provenance.source_id` + `memory_type` / record type | exact key |
| Same meaning duplicate | Normalized summary similarity | similarity ≥ 0.92 (design default) |
| Same evidence duplicate | Same `evidence_excerpt_ref` + checksum (S2E-M3) | hash match |
| Candidate flood | >N pending per source in 24h | N=5 default |
| Duplicate checkpoint facts | Same `checkpoint_id` + `checkpoint_status` | key match |
| Duplicate owner decisions | Same `owner_decision_id` or same authorize/reject target | key match |
| Duplicate test evidence | Same `test_command` + identical counts + same day | key + time window |
| Near-duplicate summary | Summary embedding/text similarity | ≥ 0.85 preview only |

**Rules:**

- Detection **creates review candidates only**
- **No automatic merge**
- **No automatic deletion**
- Low-authority sources (provider/tool/internet) detected but **cannot** be primary in merge preview

---

## 5. Consolidation Candidate Lifecycle

```text
detected → grouped → preview_created → owner_review_required
    → owner_approved | owner_rejected
    → superseded | archived | expired
```

| Stage | Meaning | Truth? |
|-------|---------|--------|
| `detected` | Health or dedup scan found match | No |
| `grouped` | Records assigned `candidate_group_id` | No |
| `preview_created` | Merge preview artifact generated | **Preview only — not truth** |
| `owner_review_required` | Awaiting owner action (S2E-M8 UX) | No |
| `owner_approved` | Owner authorized mutation command | Triggers explicit supersede/archive |
| `owner_rejected` | Owner declined merge | No change to source records |
| `superseded` | Primary record replaced lineage | Historical retained |
| `archived` | Non-primary moved to archived lifecycle | Raw retained |
| `expired` | Preview TTL passed without action | No mutation |

**Mandatory:**

- **Raw evidence remains retained** — archive/supersede, never hard delete in v4 design
- **Merge preview is not truth** until owner runs Stage 2C command
- **Owner approval required** before any `MemoryRecord` or project-memory mutation

---

## 6. Summary / Compression Memory Design

| Summary type | Purpose | Authority rule |
|--------------|---------|----------------|
| **Checkpoint summary** | Compress checkpoint episode timeline | `summary_of` checkpoint record IDs; not authority over `PROJECT_STATUS` |
| **Project timeline summary** | Long Stage 2E episode narrative | Links `related_checkpoint`, `related_test` |
| **Conversation summary** | Session teach/correct thread | `derived_from` observations; not `MemoryRecord` replacement |
| **Evidence pack summary** | Bundle citations for one claim | `raw_evidence_refs` required |
| **Memory pack summary** | Export-oriented pack (S2C export pattern) | Read-only aggregation |
| **Stale summary replacement** | New summary supersedes old | Old → `historical_only`; preview first |

**Compression rules:**

- Every summary record must include `summary_of: tuple[record_id, ...]` and `raw_evidence_refs`
- **Summary cannot replace raw evidence as authority** — recall may show summary with link to raw
- Quote boundaries (S2E-M3) preserved in underlying citations; summary labeled paraphrase
- Supersession uses existing `supersedes` / `superseded_by` — no in-place overwrite

---

## 7. Owner-Review Merge Preview Format

Compact default preview (design schema):

```text
Consolidation Merge Preview
candidate_group_id: <uuid>
detected_at: <ISO>
detection_method: exact|near|same_source|same_evidence|...

AFFECTED RECORDS
  primary_candidate: <record_id>
  merge_group: [<id>, <id>, ...]

SUGGESTED ACTION (not executed)
  suggested_primary_record: <id>
  suggested_archive_records: [<id>, ...]
  suggested_supersede_links: <id> supersedes <id>
  suggested_summary: "<paraphrase>" | summary_of: [...]

PROVENANCE
  provenance_refs: [file:..., commit:..., test:...]
  raw_evidence_refs: [...]

FLAGS
  conflict_flags: [open_conflict_id, ...]  # blocks approval if non-empty
  stale_flags: [stale_marker_id, ...]
  confidence: 0.0-1.0
  risk_severity: critical|warning|info

RECOMMENDED OWNER ACTION
  Review and run explicit command:
  memory supersede --memory-os-path <path> --old <id> --candidate <id>
  OR reject preview (no mutation)

auto_fix_allowed: false
```

Maps to S2E-M8 owner UX; **no developer JSONL dump** as default.

---

## 8. No Auto-Delete / No Auto-Merge Rule

| Action | S2E-M5 status |
|--------|---------------|
| Silent deletion | **FORBIDDEN** |
| Silent archive | **FORBIDDEN** |
| Silent supersession | **FORBIDDEN** |
| Silent summary replacement | **FORBIDDEN** |
| Provider/tool/internet auto-merge | **FORBIDDEN** |
| Owner confirmation for mutation | **REQUIRED** |

Approved path: owner executes existing Stage 2C commands (`memory supersede`, `memory confirm`, `archive`) after reviewing preview — same discipline as teach/confirm chain.

---

## 9. Relationship and Lineage Model

Extends S2E-M2 `RelationshipLinks` and `MemoryRecord` link fields:

| Link type | Semantics | Use in consolidation |
|-----------|-----------|----------------------|
| `supersedes` | New record replaces old lineage | Primary after approved merge |
| `superseded_by` | Inverse link on archived row | Audit trail |
| `archived_from` | Archive provenance | Non-primary in group |
| `summary_of` | Summary derived from record IDs | Compression memory |
| `duplicate_of` | Detection grouping (same group) | Preview only until approved |
| `derived_from` | Observation/citation parent | Candidate chain |
| `related_checkpoint` | Project checkpoint link | Timeline summaries |
| `related_commit` | Git evidence | Repo dedup |
| `related_test` | Test evidence link | Test dedup |
| `related_owner_decision` | Governance link | Decision dedup |
| `raw_evidence_refs` | Citation/excerpt pointers | Mandatory on summaries |

**Lineage integrity:** Approved merge must populate `supersedes` + `superseded_by`; health plan `HC-ORPHAN` checks apply post-mutation (future).

---

## 10. Evidence and Citation Consolidation

Per S2E-M3:

| Case | Consolidation behavior |
|------|------------------------|
| Duplicate citations | Group by `source_id` + checksum; preview merge excerpts |
| Stale citations | Do not merge into primary; flag `stale`; suggest supersession |
| Quote/summary boundary | Never merge quote into summary without `summary_boundary` |
| Checksum/version compare | Primary selection prefers newest verified checksum |
| Citation grouping | `candidate_group_id` spans citation + memory rows |
| Source supersession | Newer capture supersedes; old → historical |
| Provider/tool/internet | **Candidate-only** — cannot be `suggested_primary_record` |

---

## 11. Health Plan Handoff

| S2E-M4 finding | S2E-M5 response |
|----------------|-----------------|
| `HC-DUP-EXACT` | Create `detected` → `grouped` → `preview_created` |
| `HC-DUP-NEAR` | Same with `owner_review_required` |
| `HC-DUP-FLOOD` | Throttle grouping; no merge until owner reviews batch |
| `HC-CONFLICT` | **No preview** — hand off S2E-M6 |
| Health report | Lists preview IDs only; `auto_fix_allowed: false` |

Health audit **finds**; consolidation design **defines review path**; neither auto-fixes.

---

## 12. Conflict-Safe Consolidation

Prepare for S2E-M6:

| Rule | Requirement |
|------|-------------|
| Conflicting records | **Do not merge** — `conflict_flags` non-empty blocks approval |
| Unresolved conflicts | Cannot compress into single truth summary |
| Open `ConflictMarker` | Blocks `owner_approved` transition |
| Stale vs current | Both visible in preview; stale not hidden in primary |
| Uncertain records | `needs_review` / `inferred` → owner_review_required |
| Provider vs repo | Repo/test primary; provider rows archived or rejected from group |

---

## 13. Project Memory Consolidation

| S2E-M2 record | Dedup key | Preview action |
|---------------|-----------|----------------|
| `CheckpointMemoryRecord` | `checkpoint_id` + status | Supersede older checkpoint row |
| `OwnerDecisionRecord` | `owner_decision_id` / target checkpoint | Keep latest `owner_accepted_at` |
| `RepoEvidenceRecord` | `commit_hash` + `repo_path` | Keep freshest `observed_at` |
| `TestEvidenceRecord` | `test_command` | Supersede older run |
| `StaleMarker` | `related_record_id` | Do not merge away — surface in preview |
| `NegativeMemoryMarkers` | active flags | Never merged off without owner decision |
| Action outcomes | linked test evidence | Summary only with refs |
| Timeline summaries | `summary_of` checkpoints | New preview supersedes old summary |

Project memory consolidation uses same preview lifecycle — **no separate auto-merge path**.

---

## 14. Safety and Permission Model

| Class | Preview rule |
|-------|--------------|
| Owner-only / private | Redact in default preview; full detail in owner-only export |
| Sensitive | `sensitivity_hint` required; merge preview needs explicit confirm |
| Blocked | Excluded from `suggested_primary_record` |
| Archived | May appear in group as `suggested_archive_records` only |
| Export | Opt-in; no raw private in default preview |
| Hidden persistence | Consolidation refuses groups without declared store path |

---

## 15. Integration with Future Checkpoints

| Checkpoint | S2E-M5 feed |
|------------|-------------|
| **S2E-M6** Conflict detection | Conflict-block rules; no merge on open markers |
| **S2E-M7** Ingestion | Candidate flood grouping; preview before bulk confirm |
| **S2E-M8** Owner UX | Merge preview format §7; approve/reject flows |
| **S2E-M9** Retrieval | Summaries secondary to raw; stale summaries deprioritized |
| **S2E-M11** Demo | Consolidation preview demo proof |

---

## 16. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| Auto-merge | **FORBIDDEN** |
| Auto-delete | **FORBIDDEN** |
| Auto-archive | **FORBIDDEN** |
| Lossy summary replacing raw authority | **FORBIDDEN** |
| Hiding duplicate/conflict details | **FORBIDDEN** |
| Merging stale/current without owner review | **FORBIDDEN** |
| Provider/tool/internet deciding merges | **FORBIDDEN** |
| Bulk import implementation | **FORBIDDEN** |
| UI/menu implementation | **FORBIDDEN** |
| Tag/release without owner acceptance | **FORBIDDEN** |
| Fake test claims in merge primary selection | **FORBIDDEN** |

---

## 17. Owner-Visible Conclusion

### What is now designed

- Consolidation scope across v4 memory, project memory, and citations
- Dedup detection methods (exact → near → flood)
- Owner-review candidate lifecycle with preview-not-truth rule
- Summary/compression types with `summary_of` / `raw_evidence_refs` back-links
- Merge preview format with `auto_fix_allowed: false`
- Lineage model, health handoff, conflict-safe gates, safety permissions

### What is still missing

- Runnable dedup/consolidation service
- Similarity algorithms implementation
- Owner UX for approve/reject (S2E-M8)
- Conflict detection at scale (S2E-M6)
- Retrieval ranking for summaries vs raw (S2E-M9)

### What S2E-M6 should do next

**S2E-M6 — Large-Scale Conflict Detection Design:** plan detection across memory groups (direct contradiction, supersession vs conflict, stale vs current, preference change, project status change) with **no auto-resolution** — consumes `conflict_flags` from merge previews and health plan §8.

---

## Appendix — Evidence Citations

| Claim | Evidence |
|-------|----------|
| Health dup handoff | `MEMORY_HEALTH_SELF_AUDIT_PLAN.md` §7 |
| Supersession mechanism | Stage 2C `MemoryConfirmationService.supersede_memory` |
| Relationship links | `project_memory.py` — `RelationshipLinks` |
| Citation boundaries | `EVIDENCE_CITATION_MEMORY_DESIGN.md` §5 |
| Roadmap S2E-M5 | `JARVIS_MASTER_ROADMAP.md` §S2E-M5 |

---

*End of S2E-M5 design. No source or test files modified.*
