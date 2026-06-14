# Knowledge Ingestion Candidate Pipeline Design

**Checkpoint:** S2E-M7 — Knowledge Ingestion Candidate Pipeline Design  
**Date:** 2026-06-14  
**Start HEAD:** `8a68a45` — `docs: design memory conflict detection`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit only — no source, test, contract, runtime, bulk import, persistence, or CLI  
**Evidence base:** S2E-M1–M6 audits, Stage 2C/2D Memory OS, `memory_organization.py`, `project_memory.py`, `MemoryConfirmationService` discipline

---

## 1. Executive Verdict

**Knowledge ingestion candidate pipeline is needed and is now designed at the source → chunk → candidate → quality gate → dedupe → conflict scan → dry-run preview → owner review level.** It is **not** authorized for ingestion runtime, bulk import, document parsers, tool/internet learning implementation, candidate store changes, persistence, retrieval, indexing, CLI wiring, or tag/release.

### Why it is needed

JARVIS must eventually accept knowledge from **many sources** — owner documents, repo files, test/git output, status/roadmap snapshots, audit docs, and (later) tool/provider/internet output — without silently promoting any of it to owner-confirmed truth. Stage 2C already governs teach → confirm for explicit owner input; S2E-M1–M6 designed project memory, evidence citations, health, consolidation, and conflict layers. **No unified ingestion pipeline** yet defines how external material becomes **pending candidates** with provenance, chunking, dedupe, conflict scan, quality gate, and dry-run preview before owner review.

Without this design, bulk import, tool learning, and project-memory ingestion would bypass authority hierarchy, skip conflict/dedupe gates, or write hidden persistence.

### What problem it solves

- **Source taxonomy:** Classify ingestion inputs with authority defaults
- **Staged pipeline:** Register → validate → chunk → extract → create candidates → quality/dedupe/conflict gates → dry-run → owner review
- **Chunking discipline:** Auditable boundaries with quote vs summary separation (S2E-M3)
- **Candidate records:** Proposed scope, authority, salience, uncertainty — never truth until gated
- **Learning quality gate:** Mandatory checks before owner review
- **Dedupe before creation** (S2E-M5) and **conflict scan before review** (S2E-M6)
- **Dry-run preview:** Batch/single owner-visible preview with `auto_persist: false`, `auto_confirm: false`
- **Handoffs:** S2E-M8 owner UX, S2E-M9 retrieval, S2E-M10 tool/internet safety, S2E-M11 demo

### What remains blocked

- Ingestion runtime, bulk import, document parser, tool/internet/provider ingestion services
- Candidate store / persistence / retrieval / indexing changes
- CLI/shell commands, UI/menu
- Direct `MemoryRecord` or project-memory truth from ingestion
- Source/contract/test changes
- Tag `v5.0.0` / owner release acceptance claims

---

## 2. Existing Foundation It Connects To

| Foundation | Ingestion pipeline connection |
|------------|------------------------------|
| **S2E-M1 audit** | Project-fact layer phasing; read-only candidate ingestion before runtime; no hidden persistence |
| **S2E-M2 contracts** | `ProjectMemoryScope`, `ProjectMemoryAuthoritySource`, `ProjectMemoryUncertainty`, `ProjectMemorySalience`, `RelationshipLinks`, `NegativeMemoryMarkers`, `authority_rank()` |
| **S2E-M3 design** | EvidenceCitation envelope; quote/summary boundary; checksum/freshness; citation required |
| **S2E-M4 health plan** | Pre-review health checks; `HC-DUP-*`, `HC-CONFLICT`, `HC-BOUNDARY`; no auto-fix |
| **S2E-M5 consolidation** | Dedup detection methods; candidate flood throttle; no auto-merge |
| **S2E-M6 conflict design** | Conflict taxonomy; scan before promotion; unresolved conflict blocks confirm |
| **Stage 2C lifecycle** | observe → `TeachingCandidate` → confirm/reject → `MemoryRecord` → supersede/archive via `MemoryConfirmationService` |
| **Stage 2D boundary** | v4 JSONL owner-confirmed truth only; `--memory-os-path` explicit; v3/working separate |
| **`PROJECT_STATUS` / roadmap / `AGENTS`** | Status = live snapshot; roadmap = checkpoint order; `AGENTS` = agent negative rules |
| **Repo/test priority** | Repo/test evidence ranks above doc snapshots in candidate authority assignment |

**Integration rule:** Ingestion extends the **existing candidate → confirm** pattern — it does not create a parallel truth path.

---

## 3. Ingestion Source Taxonomy

| Source type | Default authority | Default uncertainty | Candidate-only? | Notes |
|-------------|-------------------|---------------------|-----------------|-------|
| `owner_provided_document` | `owner_statement` (after explicit upload/register) | `needs_review` until owner confirms content | No — owner gate required | PDF/Markdown/text lists owner supplies |
| `owner_provided_list` | `owner_statement` | `needs_review` | No — explicit confirm per item or batch | Structured bullet/list import |
| `local_repo_file` | `repo_evidence` | `likely` | No — confirm for semantic memory; repo evidence for project facts | Repo-relative path + hash required |
| `project_status_snapshot` | `project_status` | `likely` | Yes for live facts until repo re-check | Snapshot ≠ live truth alone |
| `roadmap_snapshot` | `roadmap` | `likely` | Yes — orders work, not completion proof | Checkpoint order authority only |
| `audit_doc_snapshot` | `audit_doc` | `inferred` / `stale` | **Yes** — design evidence only | S2E-M* docs |
| `test_output` | `test_output` | `likely` | No for `TestEvidenceRecord`; yes for semantic teach candidates | Must cite `test_command` |
| `git_output` | `repo_evidence` | `likely` | Project-fact candidates; semantic needs owner confirm | commit hash, branch, diff stat |
| `tool_output` | `tool_output` | `needs_review` | **Yes** — never direct truth | S2E-M10 safety input |
| `provider_output` | `provider_output` | `needs_review` | **Yes** — never direct truth | Same as `AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES` |
| `internet_source` | `internet_source` | `needs_review` / `unknown` | **Yes** — never direct truth | URL + fetch timestamp required |
| `inferred_summary` | `inferred_memory` | `inferred` | **Yes** — lowest authority | Derived joins; never self-promotes |

**Mandatory clarity:**

- **Provider/tool/internet are candidate-only** — cannot become `MemoryRecord` or `current_truth` without owner gate
- **Inferred summaries are low-authority** — capped at `needs_review` / `inferred`
- **Repo/test evidence ranks above docs** — doc snapshots create candidates that must pass conflict scan against live repo/test
- **Owner statement must be explicit** — casual NL or provider paraphrase is not `owner_statement` without confirm command

---

## 4. Candidate Pipeline Stages

```text
source_registered → source_validated → chunked → evidence_extracted
  → candidate_created → quality_checked → duplicate_scanned → conflict_scanned
  → dry_run_preview_created → owner_review_required
  → owner_confirmed | owner_rejected → archived_or_expired
```

| Stage | Meaning | Truth? | Mutation in S2E-M7? |
|-------|---------|--------|---------------------|
| `source_registered` | Owner/system registers source with path/URL and type | No | Design only |
| `source_validated` | Path exists, schema readable, permission check pass | No | No |
| `chunked` | Source split into auditable chunks (§5) | No | No |
| `evidence_extracted` | Citations attached per chunk (S2E-M3) | No | No |
| `candidate_created` | `IngestionCandidate` rows proposed (§6) | No | No |
| `quality_checked` | Learning quality gate pass/fail (§7) | No | No |
| `duplicate_scanned` | S2E-M5 dedup methods applied (§8) | No | No |
| `conflict_scanned` | S2E-M6 taxonomy applied (§9) | No | No |
| `dry_run_preview_created` | Owner-visible preview artifact (§10) | **Preview only** | No |
| `owner_review_required` | Awaiting owner action (S2E-M8 UX) | No | No |
| `owner_confirmed` | Owner runs explicit confirm → `MemoryRecord` / project record | Yes — via Stage 2C command | **Blocked in S2E-M7** |
| `owner_rejected` | Candidate rejected; no truth write | No | **Blocked in S2E-M7** |
| `archived_or_expired` | TTL passed or owner archived preview | No | No |

**Mandatory:** No candidate becomes truth without **owner confirmation** or **repo/test authority gate** for appropriate project-fact record types. All permanent mutation remains **blocked in S2E-M7**.

---

## 5. Chunking Design

Every chunk must serialize as a **SourceChunk** (design type — implementation deferred):

| Field | Requirement |
|-------|-------------|
| `chunk_id` | Stable ID within `source_id` |
| `source_id` | Parent registration event ID |
| `source_path_or_url` | Repo-relative path or canonical URL |
| `chunk_index` | Zero-based order in source |
| `heading_section_ref` | Section title/anchor when available |
| `line_range` or `offset_range` | `{start_line, end_line}` or byte offsets when available |
| `quote_boundary` | Verbatim excerpt bounds (S2E-M3) |
| `summary_boundary` | Marker if accompanying text is paraphrase |
| `checksum` / `version` | Content hash; source file version/commit when available |
| `source_timestamp` | Time on source (mtime, commit date, published date) |
| `observed_at` | When runtime observed source |
| `captured_at` | When chunk bytes stored in candidate pipeline |
| `provenance` | `{captured_by, ingest_batch_id, schema_version}` |

**Policies:**

- **Max chunk size:** design default 4000 characters or 200 lines — split on section boundaries first, then paragraph, then hard split with overlap marker
- **No quote/summary confusion:** verbatim text must have `quote_boundary`; paraphrase must have `summary_boundary=true`
- Chunks without citation envelope **cannot** advance past `evidence_extracted`

---

## 6. Candidate Record Design

Future **IngestionCandidate** (design type — distinct from but aligned with `TeachingCandidate`):

| Field | Requirement |
|-------|-------------|
| `candidate_id` | Stable UUID or deterministic hash |
| `source_id` | Parent source registration |
| `chunk_ids` | Tuple of contributing chunk IDs |
| `candidate_type` | `semantic_memory` \| `project_fact` \| `evidence_only` \| `owner_decision` \| `negative_rule` |
| `proposed_memory_scope` | `ProjectMemoryScope` value |
| `proposed_authority_source` | `ProjectMemoryAuthoritySource` from §3 |
| `proposed_salience` | `critical` \| `normal` \| `low_value` |
| `proposed_uncertainty` | From S2E-M2 enum; low-authority capped at `needs_review` |
| `confidence_score` | 0.0–1.0 on candidate itself |
| `lifecycle_state` | Pipeline stage from §4 |
| `owner_review_status` | `pending` \| `approved` \| `rejected` \| `deferred` |
| `evidence_refs` | Citation IDs, test commands, commit hashes |
| `relationship_links` | S2E-M2 `RelationshipLinks` (derived_from, related_checkpoint, etc.) |
| `negative_rule_markers` | Active `no_tag`, `no_bulk_import`, etc. when applicable |
| `quality_gate_result` | Pass/fail + check IDs from §7 |
| `duplicate_scan_result` | Group ID, match type, blocked flag |
| `conflict_scan_result` | `conflict_id` refs, severity, blocked flag |
| `dry_run_preview_ref` | Link to preview artifact §10 |
| `provenance` | Full capture chain including `ingest_batch_id` |

**Alignment:** Semantic memory candidates map to future `TeachingCandidate`-equivalent rows; project-fact candidates map to S2E-M2 record types — all **pending** until owner/repo/test gate.

---

## 7. Learning Quality Gate

Mandatory checks before `owner_review_required` (all must pass or candidate stays blocked):

| Check ID | Requirement |
|----------|-------------|
| `QG-SOURCE` | Source present and validated |
| `QG-PROV` | Provenance present with `schema_version` |
| `QG-SCHEMA` | Candidate schema/version valid |
| `QG-SCOPE` | `proposed_memory_scope` assigned and not ambiguous |
| `QG-AUTHORITY` | `proposed_authority_source` assigned from §3 taxonomy |
| `QG-CONFIDENCE` | `confidence_score` within policy floor for candidate type |
| `QG-SALIENCE` | `proposed_salience` assigned |
| `QG-TIMESTAMP` | `source_timestamp`, `observed_at`, `captured_at` present |
| `QG-DEDUPE` | Duplicate scan complete (§8) |
| `QG-CONFLICT` | Conflict scan complete (§9) |
| `QG-STALE` | Stale scan complete — stale evidence flagged not hidden |
| `QG-PERMISSION` | Permission/safety check complete (§15) |
| `QG-OWNER-GATE` | Owner confirmation requirement explicit on record |
| `QG-NO-LOW-TRUTH` | Provider/tool/internet cannot have `proposed_uncertainty=confirmed` |
| `QG-NO-HIDDEN` | Explicit store path declared; no default hidden persistence |

**Result:** `quality_gate_result: {passed: bool, failed_checks: [...], blocked: bool}` — `blocked=true` prevents dry-run promotion to confirm path.

---

## 8. Dedupe Before Candidate Creation

Connects to S2E-M5 §4 — run **before** or **during** `candidate_created`, never after owner confirm:

| Method | Signal | Pipeline action |
|--------|--------|-----------------|
| Exact duplicate | Same content hash / `candidate_id` | Block new candidate or attach to existing group |
| Same source duplicate | Same `source_id` + chunk overlap | Group under `duplicate_group_id` |
| Same meaning duplicate | Normalized similarity ≥ 0.92 | Flag `needs_review`; group preview |
| Same evidence duplicate | Same citation checksum (S2E-M3) | Block or merge into evidence-only group |
| Candidate flood | >N candidates per source in 24h | Throttle; batch preview only |
| Summary duplicate | Paraphrase matches existing summary | Flag stale/summary conflict |

**Rules:**

- `duplicate_scan_result` may **block** candidate creation or **group** for batch preview
- **No auto-merge** — grouped candidates await owner review (S2E-M8)
- Low-authority duplicates cannot become primary in group

---

## 9. Conflict Scan Before Owner Review

Connects to S2E-M6 §3 — mandatory before `dry_run_preview_created`:

| Conflict type | Scan against | Block promotion? |
|---------------|--------------|------------------|
| `direct_contradiction` | Confirmed `MemoryRecord` / project facts | Yes |
| `stale_vs_current` | `StaleMarker`, newer evidence | Warning; block if `current_truth` implied |
| `docs_vs_repo` | Live git vs doc snapshot candidates | Yes for project-fact promote |
| `roadmap_vs_project_status` | Status vs roadmap snapshots | Warning |
| `old_test_vs_fresh_test` | Latest `TestEvidenceRecord` | Warning; block stale test claims |
| `owner_decision_conflict` | Active `OwnerDecisionRecord` | Yes |
| `provider_tool_internet_vs_repo_test` | Low-authority vs repo/test | Yes for auto-promote; candidate remains |
| `permission_safety_conflict` | `NegativeMemoryMarkers`, `AGENTS` rules | Yes |

**Rule:** `conflict_scan_result.blocked=true` or open `conflict_id` → candidate **cannot** reach `owner_confirmed` until owner resolves via S2E-M6 preview actions. Unresolved conflict blocks promotion.

---

## 10. Dry-Run Preview Model

Owner-visible **IngestionDryRunPreview** (design default):

```text
Ingestion Dry-Run Preview
batch_id: <uuid>
candidate_count: <N>
accepted_by_default: false
rejected_by_default: false

SOURCE SUMMARY
  sources: [{source_id, type, path_or_url, chunk_count}, ...]

CANDIDATE SUMMARIES
  - candidate_id: <id>
    type: semantic_memory|project_fact|...
    scope: <scope>
    authority: <source>
    salience: critical|normal|low_value
    uncertainty: needs_review|likely|...
    excerpt: "<short quote or summary label>"
    quality_gate: pass|fail|blocked
    duplicate_group: <id>|none
    conflict_ids: [<id>, ...]|none

DUPLICATE GROUPS
  group_id: <id> — candidates: [<id>, ...] — suggested_action: review_batch

CONFLICT GROUPS
  conflict_id: <id> — severity: critical|warning|info — sides: [...]

STALE WARNINGS
  [<candidate_id>: stale_reason>, ...]

PERMISSION WARNINGS
  [<candidate_id>: blocked_reason>, ...]

RECOMMENDED ACTIONS
  - confirm_selected: explicit owner command required
  - reject_selected: explicit reject
  - request_more_evidence: defer batch
  - assign_scope / lower_authority / change_salience: owner metadata only

EVIDENCE REFS
  [file:..., commit:..., test:..., citation:...]

FLAGS
  auto_persist: false
  auto_confirm: false
  hidden_persistence: false
```

**Mandatory:** Preview is **not truth**; no JSONL write without owner explicit confirm path and declared `--memory-os-path` (or future project-memory path).

---

## 11. Owner Review Model

| Mode | Behavior |
|------|----------|
| **Single candidate review** | Owner inspects one preview row; confirm/reject/defer |
| **Batch review** | Owner inspects `batch_id`; select subset |
| **Confirm selected** | Runs Stage 2C `memory confirm` or future project-memory confirm — **explicit command** |
| **Reject selected** | Marks `owner_rejected`; no truth write |
| **Request more evidence** | Defers; keeps `owner_review_required` |
| **Mark historical only** | Sets `proposed_memory_scope=historical_only` before confirm |
| **Assign scope** | Owner overrides proposed scope with audit trail |
| **Lower authority** | Owner downgrades authority; cannot upgrade provider to repo |
| **Change salience** | Owner adjusts critical/normal/low |
| **No hidden save** | All writes require declared path + command |
| **No default accept all** | Empty selection = no mutation |

Maps to S2E-M8 owner UX; S2E-M7 defines policy only.

---

## 12. Authority, Scope, Salience Assignment

| Rule | Detail |
|------|--------|
| **Authority from source type** | §3 defaults; `authority_rank()` for tie-break in preview only |
| **Owner override** | Owner may lower authority or scope; cannot silently raise provider/tool to `repo_evidence` |
| **Scope assignment** | `global`, `project`, `session`, `owner_preference`, `temporary_task`, `historical_only`, `future_deferred` per S2E-M2 |
| **Salience** | `critical` (owner rules, safety), `normal` (facts), `low_value` (noise) |
| **Low-authority cap** | Provider/tool/internet/inferred capped at `needs_review` uncertainty |
| **Project facts** | Require repo/status/test/owner evidence path — doc-only candidates default `historical_only` or blocked |

---

## 13. Evidence / Citation Integration

Per S2E-M3:

| Rule | Requirement |
|------|-------------|
| Citation required | Every candidate links ≥1 `EvidenceCitation` |
| Quote vs summary | `quote_boundary` vs `summary_boundary` preserved in chunk and candidate |
| Source timestamp | Required on citation; missing → `QG-TIMESTAMP` fail |
| Stale evidence | Flagged in preview; not hidden |
| Checksum/version | When available; used in dedupe and conflict scan |
| Citation-less promotion | **FORBIDDEN** — `QG-PROV` blocks |

Ingestion candidates are **evidence-backed proposals** — not answers.

---

## 14. Health and Conflict Integration

| S2E-M4 / S2E-M6 handoff | Ingestion behavior |
|-------------------------|-------------------|
| Health check before review | Run applicable `HC-*` on candidate batch context |
| Conflict markers attached | `conflict_scan_result` refs `ConflictMarker` IDs |
| Stale markers attached | Surface `StaleMarker` warnings in preview |
| Duplicate markers attached | Link `duplicate_group_id` to consolidation design |
| Critical blockers surfaced | Top of dry-run preview |
| No auto-fix | Health/conflict/dedupe findings never mutate stores |

---

## 15. Safety and Permission Model

| Class | Rule |
|-------|------|
| **Owner-only / private** | Redact in default preview; full detail owner-only export |
| **Sensitive** | `sensitivity_hint` required; confirm needs explicit ack |
| **Blocked** | `QG-PERMISSION` fail; excluded from confirm path |
| **Public** | Normal preview |
| **Internet/tool/provider** | Exposure limits — never default export of raw fetches; candidate-only |
| **No raw private default export** | Preview uses redacted excerpts |
| **No hidden persistence** | Refuse pipeline without declared path |
| **No autonomous permanent learning** | All paths stop at candidate or preview in S2E-M7 |

Aligns with Stage 2D `--memory-os-path` and v3/v4/project/working boundary rules.

---

## 16. Integration with Future Checkpoints

| Checkpoint | S2E-M7 feed |
|------------|-------------|
| **S2E-M8** Owner Control UX | Dry-run preview format §10; single/batch review §11; confirm/reject commands |
| **S2E-M9** Retrieval maturity | Ingested candidates not in normal recall until confirmed; scope/authority filters |
| **S2E-M10** Tool/internet safety | `tool_output` / `internet_source` taxonomy; quality gate extensions; exposure limits |
| **S2E-M11** Completion demo | Ingestion dry-run demo — register source, preview candidates, no auto-confirm |

---

## 17. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| Bulk import implementation | **FORBIDDEN** in S2E-M7 |
| Direct confirmed memory from ingestion | **FORBIDDEN** |
| Default accept all | **FORBIDDEN** |
| Hidden persistence | **FORBIDDEN** |
| Citation-less candidate promotion | **FORBIDDEN** |
| Provider/tool/internet as truth | **FORBIDDEN** |
| Phrase-table intelligence | **FORBIDDEN** |
| Bypassing dedupe/conflict scan | **FORBIDDEN** |
| Auto-merge / auto-delete | **FORBIDDEN** |
| UI/menu implementation | **FORBIDDEN** |
| Tag/release without owner acceptance | **FORBIDDEN** |
| Fake test claims | **FORBIDDEN** |

---

## 18. Owner-Visible Conclusion

### What is now designed

- Ingestion source taxonomy (12 types) with authority defaults
- Full candidate pipeline stages from source registration through owner confirm/reject
- Chunking model with quote/summary discipline
- IngestionCandidate record fields aligned with S2E-M2/M3
- Learning quality gate (15 checks)
- Dedupe-before-create (S2E-M5) and conflict-before-review (S2E-M6) integration
- Dry-run preview and owner review models with no default accept
- Safety/permission and future checkpoint handoffs

### What is still missing

- Ingestion runtime, parsers, bulk import
- Candidate store persistence and retrieval
- CLI/shell wiring and owner UX (S2E-M8)
- Tool/internet learning services (S2E-M10)
- Contract types for `IngestionCandidate` / `SourceChunk` if needed at implementation

### What S2E-M8 should do next

Design the **Owner Control UX Roadmap**: compact surfaces for ingestion dry-run preview, single/batch confirm/reject, conflict/consolidation review, memory health summary, and explicit command mapping — **no UI/menu implementation** until later authorized checkpoints.

---

*End of S2E-M7 design. No runtime implementation authorized.*
