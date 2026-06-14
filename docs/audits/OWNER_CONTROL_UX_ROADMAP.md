# Owner Control UX Roadmap

**Checkpoint:** S2E-M8 — Owner Control UX Roadmap  
**Date:** 2026-06-15  
**Start HEAD:** `9ed4cf0` — `docs: design knowledge ingestion candidate pipeline`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit only — no UI/menu, CLI/shell wiring, owner review runtime, candidate review service, persistence, retrieval, or indexing  
**Evidence base:** S2E-M1–M7 audits, Stage 2C/2D Memory OS, `memory_organization.py`, `project_memory.py`, `MemoryConfirmationService` discipline

---

## 1. Executive Verdict

**Owner control UX is needed and is now designed at the review-flow, details-view, preview, and command-roadmap level.** It is **not** authorized for UI/menu implementation, CLI wiring, candidate review runtime, persistence, retrieval indexing, bulk import, tag/release, or source/contract/test changes.

### Why owner control UX is needed

S2E-M1–M7 designed project memory architecture, contracts, evidence citations, health, consolidation, conflict detection, and ingestion candidate pipeline — all ending in **owner review gates**. Stage 2C already enforces teach → confirm → recall → correct → supersede → inspect → audit → export → archive with explicit `--memory-os-path`. Without a unified **owner-facing control UX roadmap**, future implementation would:

- Expose developer-field JSONL dumps as default review
- Hide dry-run previews behind silent persistence
- Offer "accept all" shortcuts that bypass confirmation discipline
- Bury conflicts, stale markers, duplicates, and permission warnings
- Treat provider/tool/internet candidates as normal answer sources

### What problem it solves

- **Simple owner language** for candidate review, health, conflicts, and dedupe — not contract field dumps
- **Explicit confirm/reject/defer** for single and batch candidates with no hidden save
- **Details on demand** — provenance, lifecycle, scope, authority, markers visible when owner asks
- **Dry-run preview UX** connected to S2E-M7 ingestion pipeline before any permanent write
- **Merge and conflict preview UX** connected to S2E-M5/S2E-M6 with owner approval required
- **Health report UX** connected to S2E-M4 for actionable owner summaries
- **Permission/safety display** so blocked, private, and low-authority sources are never mistaken for truth
- **Command/menu roadmap** (design only) for future wiring without implementing it in S2E-M8

### What remains blocked

- UI/menu implementation, chat memory browser, graphical dashboards
- CLI/shell command wiring (`memory review`, `memory preview`, etc.)
- Owner review runtime, candidate review service, preview renderers in Python
- Persistence, retrieval, indexing, bulk import, ingestion runtime
- Auto-confirm, auto-persist, default accept-all, hidden JSONL writes
- Tag `v5.0.0`, owner release acceptance through UX
- Source/contract/test changes

---

## 2. Existing Foundation It Connects To

| Foundation | Owner UX connection |
|------------|---------------------|
| **S2E-M1 audit** | Project-fact layer phasing; owner inspect/correct discipline; no hidden persistence |
| **S2E-M2 contracts** | `ProjectMemoryScope`, `ProjectMemoryAuthoritySource`, `ProjectMemoryUncertainty`, `ProjectMemorySalience`, `RelationshipLinks`, `NegativeMemoryMarkers`, `authority_rank()` — surfaced in details view on demand |
| **S2E-M3 design** | Evidence/citation display; quote vs summary labels; citation-missing warnings |
| **S2E-M4 health plan** | Health report UX; summary counts; critical blockers; recommended owner actions |
| **S2E-M5 consolidation** | Dedupe/merge preview UX; suggested primary/archive/supersede; no auto-merge |
| **S2E-M6 conflict design** | Conflict review UX; competing claims; authority comparison; explicit actions |
| **S2E-M7 ingestion** | Dry-run preview; batch/single candidate review; `auto_persist: false`, `auto_confirm: false` |
| **Stage 2C commands** | `memory recall`, `memory correct`, `memory supersede`, `memory inspect`, `memory audit`, `memory export`, `memory archive`, teach/confirm/reject — mutation pattern owner UX must extend, not bypass |
| **Stage 2D boundary** | v4 JSONL owner-confirmed truth only; `--memory-os-path` explicit; v3/working separate; no default hidden path |
| **`PROJECT_STATUS` / roadmap / `AGENTS`** | Status = live snapshot; roadmap = checkpoint order; `AGENTS` = agent negative rules and no-fake-claims discipline |
| **Repo/test evidence priority** | Owner UX compares live repo/test over doc snapshots in previews; never certifies provider output as truth |

**Integration rule:** Owner control UX is the **human-facing layer** atop existing candidate → confirm → supersede → archive mechanics — not an isolated future block or parallel truth path.

---

## 3. Compact Owner UX Principles

| Principle | Requirement |
|-----------|-------------|
| **Simple owner language** | Default views use plain labels: "Pending review", "Current memory", "Historical", "Blocked", "Needs more evidence" — not raw enum names |
| **No developer-field overload by default** | Default card shows: short summary, source type, current/historical badge, confidence band (high/medium/low), one-line action hint. Full contract fields only in details view |
| **Details available on demand** | `memory details --id <id>` (future) expands provenance, lifecycle, scope, authority, markers, evidence refs |
| **No hidden save** | Every permanent mutation requires explicit owner command + declared `--memory-os-path` (or future project-memory path). Preview steps never write JSONL |
| **No default accept all** | Empty selection = no mutation. Batch confirm requires explicit ID list or confirmed subset selection |
| **Every mutation owner-visible** | Confirm, reject, supersede, archive, scope/authority/salience edits produce audit-trail entries owner can inspect |
| **Current vs historical clearly labeled** | `current_truth`, `historical_only`, `superseded`, `archived`, `stale` badges always visible on memory cards and in recall output |

**Anti-patterns (forbidden in future implementation):**

- Raw JSONL dump as default review screen
- Provider/tool/internet row shown without "candidate only" badge
- Conflict or stale marker hidden to reduce noise
- "Save anyway" without dry-run preview when pipeline produced preview

---

## 4. Candidate Review Flow

Connects to S2E-M7 §11 owner review model and Stage 2C teach/confirm/reject discipline.

### Single candidate review

```text
Owner opens pending candidate (from dry-run preview or candidates list)
  → compact card: summary, source, scope, authority band, uncertainty, markers
  → owner chooses one action (no default):
      confirm | reject | defer | request_more_evidence
      mark_historical_only | assign_scope | lower_authority | change_salience
  → if confirm: explicit command required (see §13)
  → audit trail records action + timestamp + path used
```

### Batch candidate review

```text
Owner opens batch_id from IngestionDryRunPreview (S2E-M7 §10)
  → summary: candidate_count, duplicate_groups, conflict_groups, stale/permission warnings
  → selectable list with checkboxes (design — no UI in S2E-M8)
  → owner selects subset only — never implicit "all"
  → actions apply to selected IDs only
```

### Owner actions (all require explicit command)

| Action | Behavior | Truth write? |
|--------|----------|--------------|
| **Confirm selected** | Promote to `MemoryRecord` / project record via Stage 2C `memory confirm` or future project-memory confirm | Yes — after explicit command + path |
| **Reject selected** | `owner_rejected`; no truth write | No |
| **Request more evidence** | Defer; `owner_review_status=deferred`; stays `owner_review_required` | No |
| **Mark historical only** | Sets `proposed_memory_scope=historical_only` before confirm; labels card "Historical only" | Only after subsequent confirm |
| **Assign scope** | Owner overrides proposed scope (`project`, `global`, `owner_preference`, etc.) with audit trail | Metadata only until confirm |
| **Lower authority** | Owner downgrades authority; cannot raise provider/tool to `repo_evidence` | Metadata only until confirm |
| **Change salience** | Owner sets `critical` / `normal` / `low_value` | Metadata only until confirm |
| **Defer candidate** | Same as request more evidence; snooze from batch queue | No |
| **Archive candidate** | Remove from active review queue; no truth promotion | No truth write |

**Mandatory gates before confirm:**

- Quality gate passed (S2E-M7 §7)
- No open `conflict_scan_result.blocked` (S2E-M6)
- Duplicate group resolved or owner explicitly confirms despite warning
- Permission/safety check pass (§11)
- Declared memory path present (Stage 2D)

---

## 5. Details View Design

Future `memory details --id <id>` (design only) — compact default, expandable sections.

### Always-visible header (owner language)

| Display field | Source mapping |
|---------------|----------------|
| **ID** | `candidate_id` or `memory_id` |
| **Status badge** | Pending / Current / Historical / Superseded / Archived / Rejected / Blocked |
| **Short summary** | `content_summary` or candidate excerpt (quote vs summary labeled per S2E-M3) |
| **Source** | Plain label: "You said", "Repo file", "Test output", "Document snapshot", "Tool output (candidate only)", etc. |

### Expandable "Details" section (on demand)

| Field | Display rule |
|-------|--------------|
| `candidate_id` / `memory_id` | Copyable ID |
| `source` | `source_type` + path/URL |
| `provenance` | `captured_by`, `ingest_batch_id`, `schema_version`, parent chain |
| `lifecycle` | `lifecycle_state` + `owner_review_status` in plain language |
| `scope` | `ProjectMemoryScope` value + explanation |
| `authority_source` | Rank band + source name; low-authority badge if provider/tool/internet |
| `confidence` | Score + band (high ≥0.8, medium 0.5–0.8, low <0.5) |
| `uncertainty` | `needs_review`, `likely`, `confirmed`, `stale`, `conflicting`, etc. |
| `salience` | `critical` / `normal` / `low_value` |
| `timestamps` | `created_at`, `observed_at`, `source_timestamp`, `captured_at` |
| `stale marker` | Visible if `StaleMarker` active — "This may be outdated" |
| `duplicate marker` | `duplicate_group_id`, match type, suggested review |
| `conflict marker` | `conflict_id`, severity, competing side summary |
| `permission/safety marker` | `owner_only`, `private`, `sensitive`, `blocked`, `public` |
| `evidence refs` | Linked citations with path/command/hash; tap to expand quote |

**Forbidden:** Details view must not hide markers to simplify UI. Blocked records show reason, not normal memory card.

---

## 6. Dry-Run Preview UX

Connects to S2E-M7 §10 `IngestionDryRunPreview`.

### Owner-visible preview screen (design)

```text
Memory Preview — Batch <batch_id>
─────────────────────────────────
Candidates: 12    Duplicates: 2 groups    Conflicts: 1 open
Stale warnings: 3    Permission warnings: 1

⚠ Nothing saved yet. Confirm only selected items explicitly.

SOURCE SUMMARY
  [owner_doc] docs/notes.md — 4 chunks
  [repo_file] PROJECT_STATUS.md — 2 chunks

CANDIDATES (select to act)
  □ cand-001  semantic_memory  scope:project  authority:repo_evidence
              "Stage 2E active checkpoint..."  [Current snapshot — verify]
              quality: pass  dup: none  conflict: none

  □ cand-007  project_fact  authority:audit_doc
              "S2E-M9 complete"  [Historical design only — blocked for truth]
              quality: pass  conflict: CON-042 (docs_vs_repo)  ⚠ blocked

DUPLICATE GROUPS
  GRP-01: cand-003, cand-004 — suggested: review_batch, pick one primary

CONFLICT GROUPS
  CON-042: critical — status HEAD ≠ git HEAD — see memory conflicts

STALE WARNINGS
  cand-009: test evidence older than latest discover run

PERMISSION WARNINGS
  cand-011: sensitive scope — owner-only review required

RECOMMENDED ACTIONS
  • Review CON-042 before confirming project facts
  • Reject or defer cand-007 (audit doc cannot assert completion)
  • Pick primary in GRP-01 before batch confirm

FLAGS
  auto_persist: false
  auto_confirm: false
  hidden_persistence: false
```

**UX rules:**

- Preview banner: "Nothing saved yet" always shown
- Blocked candidates visually distinct; confirm disabled until conflict resolved or owner overrides with explicit acknowledge (still no auto-promote for repo conflicts)
- `accepted_by_default: false`, `rejected_by_default: false` — no pre-checked boxes
- Evidence refs section collapsible; not default view

---

## 7. Dedupe / Merge Preview UX

Connects to S2E-M5 §7 Consolidation Merge Preview.

### Owner-visible merge preview (design)

```text
Duplicate Review — Group <candidate_group_id>
──────────────────────────────────────────
Method: same_meaning_duplicate    Confidence: 0.87    Risk: warning

AFFECTED RECORDS
  mem-101  (confirmed, current)  "JARVIS uses JSONL for memory"
  mem-204  (confirmed, current)  "Memory stored in JSONL files"

SUGGESTED (not executed — your approval required)
  Primary: mem-101 (older owner confirm, higher authority)
  Archive: mem-204
  Supersede link: mem-101 supersedes mem-204
  Summary: "Single JSONL memory store (paraphrase)" — summary_of: [mem-101, mem-204]

RAW EVIDENCE REFS
  teach observation obs-44, confirm event evt-12

CONFLICT BLOCK
  (none) — or: open CON-018 blocks merge until resolved

ACTIONS
  [Approve merge preview] → runs explicit supersede command (not automatic)
  [Reject preview] → no change
  [View details] → full provenance
```

**UX rules:**

- **Conflict block visible** — if `conflict_flags` non-empty, merge approval disabled
- **Owner approval required** — button label must say what command will run
- **Raw evidence refs** always linked; summary labeled paraphrase
- Low-authority record cannot be suggested primary (provider/tool/internet)

---

## 8. Conflict Review UX

Connects to S2E-M6 §13 Conflict Preview.

### Owner-visible conflict screen (design)

```text
Memory Conflict — CON-042
─────────────────────────
Type: docs_vs_repo    Severity: critical    State: conflicting

SUMMARY
  PROJECT_STATUS HEAD does not match current git HEAD.

COMPETING CLAIMS
  Side A (status snapshot): HEAD 6165aa1 — authority: project_status
  Side B (live repo):       HEAD 9ed4cf0 — authority: repo_evidence

AUTHORITY COMPARISON
  Repo/test wins in preview comparison: yes (informational only)
  Stale/current: status side stale; repo side current

CURRENT vs STALE
  ● Current: repo evidence (9ed4cf0)
  ○ Stale:   status snapshot (6165aa1)

POSSIBLE ACTIONS (select one — no default)
  ○ keep_current       — keep repo side; mark status claim historical
  ○ supersede_old      — preview supersede of stale status-derived memory
  ○ reject_candidate   — reject unconfirmed status-derived candidate
  ○ mark_historical    — scope → historical_only
  ○ archive            — archive non-primary side
  ○ request_more_evidence — defer; re-fetch git + status

⚠ No action selected = no mutation.
```

**UX rules:**

- **No default mutation** — action radio/buttons have no pre-selection
- **Competing claims** shown side-by-side with authority and refs
- **Authority comparison** informational only — does not auto-execute `keep_current`
- Provider/tool/internet side always labeled "candidate only — cannot override repo/test"
- Open conflicts remain visible in health and recall contexts (S2E-M9 handoff)

---

## 9. Health Report UX

Connects to S2E-M4 health plan and Stage 2C `memory audit`.

### Owner-visible health summary (design)

```text
Memory Health Report
Checked: 2026-06-15T12:00:00Z    Path: --memory-os-path <declared>

SUMMARY COUNTS
  Memories: 42 current | 18 historical | 7 pending review
  Critical: 2    Warnings: 5    Info: 12

CRITICAL BLOCKERS (fix before release/bulk import)
  HC-BOUNDARY: v3 record shape detected in v4 JSONL (line 88)
  HC-CONFLICT: CON-042 open — docs_vs_repo

WARNINGS
  HC-STALE-MEM: 3 records past stale_after still marked current
  HC-DUP-NEAR: 2 near-duplicate groups — review duplicates
  HC-PENDING-REVIEW: 5 candidates pending > 7 days

PENDING REVIEW
  7 teaching candidates | 4 ingestion candidates

STALE RECORDS
  mem-055, mem-071, cand-009

CONFLICTS
  CON-042 (critical), CON-031 (warning)

BOUNDARY ISSUES
  Hidden path teach attempt blocked (info — S2D regression check pass)

RECOMMENDED OWNER ACTION
  1. Resolve CON-042 via memory conflicts
  2. Run memory duplicates for GRP-01, GRP-02
  3. Review pending candidates before bulk import

EVIDENCE REFS
  git rev-parse HEAD → 9ed4cf0
  unittest discover → 3394 run 0 fail (2026-06-14)
```

**UX rules:**

- Critical blockers at top; never collapsed by default
- Health report is **read-only** — no auto-fix buttons (S2E-M4 `auto_fix_allowed: false`)
- Each finding links to details/conflicts/duplicates views
- Revalidation uses repo/test commands cited in evidence refs

---

## 10. Evidence / Citation UX

Connects to S2E-M3 Evidence/Citation Memory Design.

### Citation card (embedded in details and previews)

| Display | Rule |
|---------|------|
| **Source path/url** | Repo-relative path or canonical URL — clickable in future UI |
| **Quote vs summary label** | "Quote" with excerpt bounds OR "Summary (not verbatim)" — never mixed |
| **captured_at / observed_at** | Shown relative + absolute; stale if `revalidation_needed` |
| **current_or_historical** | Badge on citation: Current evidence / Historical evidence |
| **confidence and uncertainty** | Band + enum in owner language |
| **citation missing warning** | Red banner: "No source cited — cannot confirm this memory" |

**Forbidden:**

- Summary displayed in quotation marks without `summary_boundary`
- Audit doc citation presented as live repo state
- Provider/tool/internet citation without "candidate only" label

---

## 11. Permission and Safety Display

| Marker | Owner-visible treatment |
|--------|-------------------------|
| **owner_only** | Lock icon; "Only you can view/confirm"; excluded from shared export default |
| **private** | "Private — not included in default export" |
| **sensitive** | Warning banner; confirm requires extra acknowledge step (design) |
| **blocked** | Red "Blocked" badge; not shown as normal answer source; reason displayed |
| **public** | Default for non-sensitive project facts |
| **external/tool/provider evidence** | "External source — candidate only" badge; cannot confirm without owner gate |
| **No raw private export by default** | Export preview lists excluded private/sensitive IDs; owner must opt in explicitly |
| **Blocked memory not answer source** | Recall/composer must not use `NegativeMemoryMarkers` blocked rows; UX shows "blocked from answers" |

Connects to S2E-M2 `NegativeMemoryMarkers`, `AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES`, and S2E-M7 §15 permission checks.

---

## 12. Minimal Command/Menu Roadmap

**Design only — no implementation in S2E-M8.** Future commands extend Stage 2C surfaces.

| Command (future) | Purpose | Connects to |
|------------------|---------|-------------|
| `memory review` | List pending candidates + batches awaiting owner | S2E-M7 pipeline terminus |
| `memory review --batch <id>` | Open dry-run preview for batch | S2E-M7 §10 |
| `memory details --id <id>` | Full details view §5 | Stage 2C inspect extension |
| `memory confirm --id <id>` | Confirm single candidate (existing pattern) | Stage 2C |
| `memory reject --id <id>` | Reject single candidate (existing pattern) | Stage 2C |
| `memory health` | Run health summary §9 | S2E-M4 |
| `memory conflicts` | List open conflicts; open conflict review §8 | S2E-M6 |
| `memory duplicates` | List duplicate/merge preview groups §7 | S2E-M5 |
| `memory preview --batch <id>` | Alias for dry-run preview §6 | S2E-M7 |

**Existing Stage 2C commands (already wired — UX must remain compatible):**

- `memory recall`, `memory correct`, `memory supersede`, `memory inspect`, `memory audit`, `memory export`, `memory archive`
- teach / confirm / reject with `--memory-os-path`

**Future menu ideas (design only):**

- "Review pending memories" → `memory review`
- "Check memory health" → `memory health`
- "Resolve conflicts" → `memory conflicts`
- No menu item for "Accept all" or "Save without preview"

---

## 13. Owner Decision Model

| Rule | Requirement |
|------|-------------|
| **Explicit confirmation** | `memory confirm --id <id>` or batch confirm with enumerated IDs; path flag required |
| **Explicit rejection** | `memory reject --id <id>`; no silent drop |
| **Explicit scope/authority edits** | Metadata changes logged; cannot bypass confirm for truth promotion |
| **Audit trail** | Every mutation records: action, actor=owner, timestamp, path, affected IDs, prior lifecycle |
| **No silent mutation** | Background ingestion, health, or consolidation services cannot write JSONL |
| **No release/tag acceptance through UX** | Release acceptance remains separate owner governance act; UX may show `no_release` blocker but cannot accept release |

**Decision flow invariant:**

```text
preview (optional) → owner selects action → explicit command → verification echo → audit entry
```

Empty selection or closed preview without action = **no state change**.

---

## 14. Integration with Future Checkpoints

| Checkpoint | S2E-M8 feed |
|------------|-------------|
| **S2E-M9** Memory Retrieval Maturity Plan | Retrieval must respect owner UX labels: suppress blocked/stale/conflicting from default recall; show "why recalled" using details-view fields; context budget prevents developer-field dump in answers |
| **S2E-M10** Tool / Internet Learning Candidate Safety Plan | External evidence uses permission display §11; confirm path same as ingestion candidates; tool/internet rows always enter via preview §6 |
| **S2E-M11** Completion Demo Plan | Demo proves: dry-run preview → selective confirm → health report → conflict review → no auto-fix; owner-visible command transcript |

**Continuity chain:**

```text
S2E-M7 dry-run → S2E-M8 owner review UX → S2E-M9 retrieval ranks only owner-approved current truth
S2E-M4 health → S2E-M8 health report → S2E-M11 demo proof
S2E-M5 dedupe + S2E-M6 conflict → S2E-M8 preview UX → explicit Stage 2C supersede/confirm
```

---

## 15. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| UI/menu implementation in S2E-M8 | **FORBIDDEN** |
| Hidden permanent save | **FORBIDDEN** |
| Default accept all | **FORBIDDEN** |
| Developer-only raw dumps as default UX | **FORBIDDEN** |
| Hiding provenance | **FORBIDDEN** |
| Hiding conflicts | **FORBIDDEN** |
| Hiding stale markers | **FORBIDDEN** |
| Provider/tool/internet as truth | **FORBIDDEN** |
| Bulk import implementation | **FORBIDDEN** |
| Tag/release without owner acceptance | **FORBIDDEN** |
| Fake test claims in UX copy | **FORBIDDEN** |
| CLI/shell wiring in S2E-M8 | **FORBIDDEN** |
| Candidate review service / runtime | **FORBIDDEN** |
| Persistence/retrieval/indexing changes | **FORBIDDEN** |

---

## 16. Owner-Visible Conclusion

### What is now designed

- Owner control UX roadmap connecting S2E-M1–M7, Stage 2C/2D, and future S2E-M9–M11
- Compact review principles: simple language, details on demand, no hidden save, no accept-all
- Candidate review flow (single + batch) with full action catalog
- Details view field map with marker visibility
- Dry-run, dedupe/merge, conflict, and health report UX formats
- Evidence/citation and permission/safety display rules
- Future command/menu roadmap (design only)
- Owner decision model with audit trail and no silent mutation

### What is still missing

- UI/menu implementation
- CLI command wiring for review/preview/health/conflicts/duplicates
- Owner review runtime and preview renderers
- Persistence and retrieval behavior (S2E-M9)
- Tool/internet safety runtime (S2E-M10)
- Completion demo proof (S2E-M11)

### What S2E-M9 should do next

**S2E-M9 — Memory Retrieval Maturity Plan** should define how recall ranks and filters memories using the owner UX labels designed here: authority priority, scope filtering, salience, staleness, uncertainty, context budget, and explicit exclusion of blocked/irrelevant memories — **without implementing embeddings/RAG** unless a later stage authorizes.

---

*S2E-M8 complete at design level. Implementation blocked until future authorized checkpoints.*
