# Tool / Internet Learning Candidate Safety Plan

**Checkpoint:** S2E-M10 — Tool / Internet Learning Candidate Safety Plan  
**Date:** 2026-06-15  
**Start HEAD:** `bd266df` — `docs: plan memory retrieval maturity`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit/safety-plan only — no web browsing, tool learning, internet ingestion, provider ingestion, background learning, CLI, persistence, or retrieval/indexing  
**Evidence base:** S2E-M1–M9 audits, Stage 2C/2D Memory OS, `memory_organization.py` (`AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES`), `project_memory.py` (`LOW_AUTHORITY_SOURCES`)

---

## 1. Executive Verdict

**Tool/internet learning safety is needed and is now planned at the candidate-only, trust-hierarchy, citation, staleness, owner-confirmation, and autonomous-learning-ban level.** It is **not** authorized for web/tool implementation, internet ingestion, provider ingestion, background learning, retrieval runtime, CLI wiring, persistence changes, bulk import, UI/menu, tag/release, or source/contract/test changes.

### Why tool/internet learning safety is needed

S2E-M1–M9 designed project memory architecture, evidence citations, health, consolidation, conflict detection, ingestion pipeline, owner control UX, and retrieval maturity — all enforcing **owner/repo/test authority** over external input. S2E-M7 already classifies `tool_output`, `provider_output`, and `internet_source` as **candidate-only** in the ingestion taxonomy. Stage 2C/2D and `AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES` forbid auto-confirming provider-teacher sources.

Without a dedicated **tool/internet safety plan**, future implementation would:

- Promote LLM summaries, search results, or tool stdout to `MemoryRecord` truth silently
- Let external claims override live repo/test evidence
- Run background browsing or scheduled ingestion without owner-visible gates
- Skip citations, staleness checks, and conflict scans on external evidence
- Bypass owner review (S2E-M8) and retrieval caps (S2E-M9)

### What problem it solves

- **External source taxonomy** — tool, internet, provider, API, search, webpage, and user-supplied external inputs classified uniformly
- **Candidate-only rule** — external sources create evidence/candidates only; never direct confirmed truth
- **Source trust hierarchy** — owner/repo/test always above tool/provider/internet unless future approved trust policy
- **Citation requirement** — mandatory provenance envelope for every external candidate
- **Staleness/revalidation** — external evidence expires; old sources cannot become current truth without re-fetch
- **Owner confirmation policy** — explicit confirm/reject/defer; no default accept-all; no background permanent learning
- **Safety/permission policy** — private, sensitive, blocked, secret-avoidance, no hidden persistence
- **Provider/tool/internet-specific policies** — each channel's constraints defined
- **Integration** with dedupe, conflict, health, retrieval, and S2E-M11 demo proof

### What remains blocked

- Web browsing, tool learning, internet ingestion, provider ingestion runtimes
- Background/autonomous/scheduled learning
- CLI/shell wiring, persistence, retrieval/indexing changes
- Bulk import implementation
- Tag `v5.0.0`, owner release acceptance claims
- Source/contract/test changes (unless future owner-authorized implementation stage)

---

## 2. Existing Foundation It Connects To

| Foundation | Tool/internet safety connection |
|------------|--------------------------------|
| **S2E-M1 audit** | Project-fact authority; provider/tool/internet not project truth; no hidden persistence |
| **S2E-M2 contracts** | `ProjectMemoryAuthoritySource` (`tool_output`, `provider_output`, `internet_source`, `inferred_memory`); `LOW_AUTHORITY_SOURCES`; `authority_rank()`; permission markers |
| **S2E-M3 design** | Evidence citation envelope; quote/summary boundary; trust hierarchy; candidate-only promotion rules |
| **S2E-M4 health plan** | `HC-EVIDENCE-STALE`, provider-only confirmed checks; external freshness health |
| **S2E-M5 consolidation** | External duplicate grouping; no auto-merge of tool/internet candidates |
| **S2E-M6 conflict design** | `provider_tool_internet_vs_repo_test` conflict type; open marker blocks promotion |
| **S2E-M7 ingestion** | Source taxonomy §3; quality gate `QG-NO-LOW-TRUTH`, `QG-PERMISSION`; pipeline handoff to S2E-M10 |
| **S2E-M8 owner UX** | Confirm/reject/defer; dry-run preview; permission display; no hidden save |
| **S2E-M9 retrieval** | External candidates excluded from default truth recall; needs_review/stale/conflicting caps |
| **Stage 2C/2D** | teach → confirm → reject; `--memory-os-path` explicit; `MemoryConfirmationService` discipline |
| **`AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES`** | `provider_teacher` cannot auto-confirm — extends to all external source types in safety plan |
| **`PROJECT_STATUS` / roadmap / `AGENTS`** | Status = live snapshot; roadmap = checkpoint order; `AGENTS` = no fake claims, provider cannot own truth |
| **Repo/test evidence priority** | Live git/test wins over external claims in conflict comparison and retrieval ranking |

**Integration rule:** Tool/internet safety is a **governed extension** of the S2E-M7 ingestion candidate pipeline — not a parallel learning path or provider-owned memory store.

---

## 3. External Source Taxonomy

Extends S2E-M7 §3 and S2E-M3 §3 for tool/internet/provider channels.

| Source type | Maps to S2E-M2 authority | Default uncertainty | Candidate-only? | Required capture |
|-------------|-------------------------|---------------------|-----------------|------------------|
| **tool_output** | `tool_output` | `needs_review` | **Yes** | `tool_id`, command/args hash, stdout/stderr excerpt, exit code, `observed_at` |
| **internet_source** | `internet_source` | `needs_review` / `unknown` | **Yes** | Canonical URL, fetch timestamp, HTTP status, content hash |
| **provider_output** | `provider_output` | `needs_review` | **Yes** | Provider name, model ID, prompt hash, response excerpt, `captured_at` |
| **LLM_summary** | `provider_output` (subtype) | `needs_review` / `inferred` | **Yes** | Parent source IDs summarized; `summary_boundary=true` |
| **API_response** | `tool_output` or `internet_source` | `needs_review` | **Yes** | API endpoint, request ID, response hash, rate-limit metadata |
| **search_result** | `internet_source` (subtype) | `needs_review` / `unknown` | **Yes** | Search query, engine, result URL, snippet boundary, rank position |
| **webpage_snapshot** | `internet_source` (subtype) | `needs_review` | **Yes** | URL, snapshot hash, `source_timestamp` (Last-Modified if available), section anchor |
| **downloaded_document** | `internet_source` or `owner_provided_external` | `needs_review` | **Yes** until owner confirms | File path, checksum, download URL, license note if known |
| **local_tool_result** | `tool_output` (subtype) | `needs_review` | **Yes** | Local tool name, workspace path, result artifact ref |
| **user_provided_external_source** | `owner_statement` (after explicit register) | `needs_review` until owner confirms content | No — owner gate required | Owner upload/register event; not same as provider paraphrase |

**Mandatory clarity:**

- All rows except explicit **user_provided_external_source** with owner register event are **candidate-only**
- **LLM_summary** is never verbatim truth — always `summary_boundary=true`
- **Search snippets** are excerpts, not full page authority
- **Downloaded documents** follow S2E-M7 chunking + quality gate before owner review

---

## 4. Candidate-Only Rule

**Core rule (mandatory):**

```text
Tool output, internet source, and provider/LLM output may create evidence/candidates only.
They cannot create permanent memory truth without owner confirmation
or a future owner-approved trust policy.
```

| Prohibition | Detail |
|-------------|--------|
| **Cannot create confirmed MemoryRecord directly** | External input → `IngestionCandidate` / `TeachingCandidate` / evidence row only |
| **Cannot mark current_truth true by itself** | `current_truth` requires owner confirm or repo/test authority gate |
| **Cannot authorize release/tag** | External source cannot satisfy `no_release` / release acceptance |
| **Cannot override owner/repo/test evidence** | Conflict scan blocks promotion when repo/test contradicts |
| **Cannot bypass owner review** | S2E-M7 pipeline → dry-run preview → S2E-M8 owner action required |

**Alignment with contracts:**

- `AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES` includes `provider_teacher` — safety plan extends to all §3 external types
- `LOW_AUTHORITY_SOURCES` in `project_memory.py` — `confirmed` uncertainty forbidden on low-authority sources
- `can_memory_answer()` — only confirmed owner-confirmed `MemoryRecord` paths

---

## 5. Source Trust Hierarchy

Ranked authority for conflict comparison, retrieval ranking, and promotion eligibility (highest wins in preview — not auto-mutation):

```text
1. owner_statement / explicit OwnerDecisionRecord
2. test_output (fresh TestEvidenceRecord)
3. repo_evidence (fresh RepoEvidenceRecord)
4. project_status (current snapshot, revalidated)
5. agents (behavior rules)
6. roadmap (checkpoint order)
7. blueprint (architecture direction)
8. audit_doc (historical design evidence)
9. local_tool_result (local, auditable tool — still candidate until owner gate)
10. tool_output (generic tool stdout/API)
11. internet_source (URL-backed external)
12. provider_output / LLM_summary (lowest operational authority)
13. inferred_summary (derived joins — never self-promotes)
```

### Trust rules

| Rule | Requirement |
|------|-------------|
| **Internet/tool/provider below owner/repo/test** | Default for all external types unless future **owner-approved trust policy** explicitly elevates a bounded scope (implementation blocked until authorized) |
| **Repo/test beats external on same subject** | `provider_tool_internet_vs_repo_test` conflict (S2E-M6) |
| **PROJECT_STATUS beats old external snapshots** | Status + repo re-check wins over cached webpage |
| **Roadmap/blueprint/AGENTS** | Order and behavior authority — not live operational fact proof |
| **Audit docs** | Design evidence only — not completion proof |
| **Inferred summary lowest** | Cannot promote without owner bridge to `owner_statement` |

---

## 6. Citation Requirement

Every external candidate must include a complete **EvidenceCitation** envelope (S2E-M3 §4) plus external-specific fields:

| Field | Requirement |
|-------|-------------|
| `source_type` | From §3 taxonomy |
| `source_url` / `source_path` / `tool_id` | Mutually exclusive per capture type; at least one required |
| `captured_at` | When bytes stored in candidate pipeline |
| `observed_at` | When runtime observed/fetched source |
| `source_timestamp` | Upstream time when available (HTTP Last-Modified, tool run time, commit date N/A) |
| `quote_boundary` | Verbatim excerpt bounds when quote stored |
| `summary_boundary` | `true` for LLM_summary, paraphrase, search snippet |
| `evidence_excerpt_ref` | Pointer to stored excerpt blob or inline hash |
| `checksum` / `version` | Content hash; API response version; webpage etag when available |
| `provenance_chain` | `{captured_by, capture_method, parent_source_id}` ordered list |
| `permission/safety_marker` | `public` / `private` / `sensitive` / `owner_only` / `blocked` |

**Validation gate (design):**

- Missing `source_type` + (`source_url` OR `source_path` OR `tool_id`) → **reject candidate creation**
- Missing `captured_at` + `observed_at` → **QG-TIMESTAMP fail** (S2E-M7)
- Missing citation → **cannot promote** to durable truth (S2E-M3, S2E-M9)
- Secret patterns (API keys, tokens, passwords) in excerpt → **blocked** candidate; redact in display

---

## 7. Staleness and Revalidation Policy

| Field / marker | Policy |
|----------------|--------|
| `stale_after` | Design default: internet 7 days, search results 24 hours, tool output session-scoped, provider output 1 hour for volatile facts |
| `expires_at` | Hard expiry — candidate ineligible for confirm after date |
| `last_verified_at` | Required re-fetch/re-run before promotion if external fact affects project truth |
| `revalidation_needed` | Set when checksum mismatch, HTTP 304/etag change, or repo/test contradicts |
| `source_changed` | Upstream content hash differs from capture — mark stale; block `current_truth` promotion |
| `unavailable_source` | URL 404, tool error, API timeout — uncertainty=`unknown`; exclude from truth |
| `current_or_historical` | External evidence defaults `current` only until stale; then `historical` |
| **Old external evidence rule** | **Cannot become current truth without revalidation** — owner must re-fetch or confirm with fresh citation |

### Revalidation triggers

1. Owner attempts confirm on external candidate → mandatory freshness check
2. Health scan (`HC-EVIDENCE-STALE`) flags expired external citations
3. Conflict scan detects external vs repo/test mismatch
4. Retrieval (S2E-M9) applies stale penalty — excluded from default truth recall

---

## 8. Owner Confirmation Policy

Maps to S2E-M8 §4 candidate review flow. External candidates **always** require owner-visible gate.

| Action | Behavior |
|--------|----------|
| **Confirm selected** | Explicit command after dry-run preview; promotes only selected IDs; declared path required |
| **Reject selected** | No truth write; candidate archived from review queue |
| **Mark historical only** | Scope → `historical_only` before confirm; external reference kept, not current truth |
| **Request more evidence** | Defer; may require re-fetch URL, re-run tool, or owner document |
| **Lower authority** | Owner may downgrade; **cannot** raise provider/internet to `repo_evidence` |
| **Assign scope** | Owner sets `project`, `global`, `owner_preference`, etc. |
| **Change salience** | Owner adjusts critical/normal/low_value after review |
| **No default accept all** | Empty selection = no mutation; batch confirm requires explicit ID list |
| **No background permanent learning** | No cron/scheduled promotion; no autonomous confirm |

**Promotion bridge:** External candidate confirmed by owner becomes `owner_statement`-backed memory — not still `provider_output` as confirmed authority.

---

## 9. Safety and Permission Policy

| Marker | Policy |
|--------|--------|
| **private** | Owner session only; excluded from default export and shared recall |
| **owner_only** | Same as private; explicit owner auth for confirm |
| **sensitive** | Extra acknowledge step in S2E-M8 UX; warning in retrieval explainability |
| **blocked** | Cannot promote; cannot be normal answer source; reason displayed |
| **public** | Default for non-sensitive external references |
| **Copyrighted/quoted content** | Quote length limits (S2E-M3 §5); summary preferred over long verbatim; license note when known |
| **Secret/API-key avoidance** | Scan excerpts for token patterns; block or redact; never persist secrets in JSONL |
| **No raw private default export** | Export preview excludes private/sensitive external captures unless owner opts in |
| **No hidden persistence** | All candidate stores require explicit path (`--memory-os-path` or future dedicated path); no default background write |

---

## 10. Provider/LLM Output Policy

| Rule | Requirement |
|------|-------------|
| **May summarize, label, or draft candidate only** | Provider assists interpretation — does not own memory |
| **Cannot own truth** | AGENTS rule 15; blueprint Learning Brain model |
| **Cannot confirm memory** | No provider-initiated `memory confirm` |
| **Cannot claim project status** | Status from `PROJECT_STATUS` + repo/test only |
| **Cannot decide release/tag** | `OwnerDecisionRecord` + negative markers only |
| **Cannot override policy gate** | Intelligence policy remains above provider routing |
| **Must carry uncertainty and provenance** | `uncertainty=needs_review` minimum; `provider_output` authority; model ID + prompt hash in citation |

**Composer rule:** Provider text in answers must be labeled advisory when not backed by owner-confirmed memory or repo/test evidence.

---

## 11. Tool Output Policy

| Rule | Requirement |
|------|-------------|
| **Evidence candidate only** | stdout/stderr/artifact → `tool_output` candidate |
| **Tool errors captured as uncertainty** | Non-zero exit, stderr, timeout → `unknown` or `needs_review`; not silent drop |
| **Must include command/tool name and timestamp** | `tool_id`, invocation args hash, `observed_at` |
| **Cannot mutate memory without owner-visible gate** | Tool result → candidate pipeline → preview → owner confirm |
| **Cannot become truth without review** | Even "successful" tool output requires owner or repo/test bridge for semantic memory |

**Local vs remote:** `local_tool_result` (repo-local, auditable) ranks slightly above generic `tool_output` in preview comparison — still candidate-only until owner gate.

---

## 12. Internet Source Policy

| Rule | Requirement |
|------|-------------|
| **URL/source ref required** | Canonical URL; no citation-less web claims |
| **Timestamp required** | `captured_at`, `observed_at`, fetch `source_timestamp` when available |
| **Freshness required** | Revalidation before confirm; stale webpage blocked for `current_truth` |
| **External claims need citation** | Quote/summary boundary per S2E-M3 |
| **Conflicting internet sources** | Multiple URLs disagree → `ConflictMarker`; no auto-pick winner |
| **Cannot override repo/test/owner** | `provider_tool_internet_vs_repo_test` blocks promotion |

**Search results:** Snippets are low-authority excerpts; full page fetch required for durable confirm of factual claims.

---

## 13. Conflict and Dedupe Integration

| Layer | External source behavior |
|-------|-------------------------|
| **S2E-M5 dedupe** | Same URL+excerpt hash, same tool run, duplicate search snippets → grouped; one primary in preview; **no auto-merge** |
| **S2E-M6 conflict** | External vs repo/test/owner → `ConflictMarker`; **unresolved conflict blocks promotion** |
| **Duplicate external candidates** | Grouped before owner review (S2E-M7 §8) |
| **No auto-resolution** | Owner picks action via S2E-M8 conflict UX |
| **No auto-merge** | Provider paraphrase ≠ owner confirm |

---

## 14. Health and Retrieval Integration

| Layer | External source behavior |
|-------|-------------------------|
| **S2E-M4 health** | `HC-EVIDENCE-STALE` on expired external citations; `HC-PROV-MISSING` on citation gaps; provider-only confirmed → critical |
| **S2E-M9 retrieval** | Suppress `needs_review`/`stale`/`conflicting`/`blocked` external candidates from default truth recall |
| **Warnings until confirmed** | External evidence in debug/history mode only with "candidate only" badge |
| **Citation missing blocks durable truth** | No promotion, no `can_memory_answer` eligibility |

---

## 15. Autonomous/Background Learning Ban

| Forbidden behavior | Status |
|--------------------|--------|
| Background ingestion | **FORBIDDEN** |
| Automatic browsing | **FORBIDDEN** |
| Autonomous memory mutation | **FORBIDDEN** |
| Scheduled internet learning without owner authorization | **FORBIDDEN** |
| Tool output promoted to memory automatically | **FORBIDDEN** |
| Provider output promoted to truth automatically | **FORBIDDEN** |
| Cron/watch/webhook-driven candidate confirm | **FORBIDDEN** |
| Silent JSONL append from tool/provider/internet | **FORBIDDEN** |

**Allowed path only:**

```text
owner-authorized fetch/run → candidate created → quality/dedupe/conflict gates
  → dry-run preview → owner review (S2E-M8) → explicit confirm → MemoryRecord
```

---

## 16. Future Implementation Gate

Before any tool/internet learning **implementation** checkpoint, all prerequisites must be met:

| Prerequisite | Requirement |
|--------------|-------------|
| **Owner authorizes implementation stage** | Roadmap amendment + explicit checkpoint — not S2E-M10 |
| **Contracts updated if required** | Owner authorization for `project_memory.py` / `memory_organization.py` changes |
| **Candidate store path explicit** | `--memory-os-path` or dedicated external-candidate path — no hidden default |
| **Owner review UX exists** | S2E-M8 flows implemented (or minimal CLI equivalent authorized) |
| **Citation/provenance validation exists** | S2E-M3 envelope validators wired |
| **Health/conflict/dedupe checks exist** | S2E-M4/M5/M6 runtime or read-only scanners |
| **Tests added** | External candidate create/confirm/reject/stale/conflict cases |
| **No hidden persistence** | S2D regression tests pass |

**S2E-M10 does not satisfy this gate** — plan only.

---

## 17. Integration with S2E-M11

S2E-M11 completion demo must prove tool/internet safety discipline:

| Demo proof | Requirement |
|------------|-------------|
| **External source candidate dry-run** | Tool or internet input → preview artifact; `auto_persist: false` |
| **Citation visible** | URL/tool_id, timestamps, quote/summary labels in owner view |
| **Stale warning visible** | Expired external evidence flagged before confirm |
| **Owner review required** | No confirm without explicit owner command |
| **No hidden truth creation** | JSONL unchanged until owner confirm + declared path |
| **Candidate-only proof** | Provider/tool/internet rows labeled; not in `can_memory_answer` path until confirmed |
| **Conflict visible** | External vs repo/test conflict surfaced; no auto-resolution |
| **Retrieval exclusion** | Unconfirmed external not in default recall (S2E-M9) |

---

## 18. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| Web/tool implementation in S2E-M10 | **FORBIDDEN** |
| Provider/tool/internet as truth | **FORBIDDEN** |
| Citation-less promotion | **FORBIDDEN** |
| Background learning | **FORBIDDEN** |
| Hidden persistence | **FORBIDDEN** |
| Default accept all | **FORBIDDEN** |
| Bypassing owner confirmation | **FORBIDDEN** |
| Old external source as current truth | **FORBIDDEN** |
| Release/tag without owner acceptance | **FORBIDDEN** |
| Fake test claims | **FORBIDDEN** |
| Internet ingestion / provider ingestion runtime | **FORBIDDEN** |
| Autonomous permanent learning | **FORBIDDEN** |
| CLI/shell wiring in S2E-M10 | **FORBIDDEN** |
| Contract/source changes in S2E-M10 | **FORBIDDEN** |

---

## 19. Owner-Visible Conclusion

### What is now planned

- Tool/internet learning candidate safety plan connecting S2E-M1–M9 and Stage 2C/2D
- External source taxonomy (10 types)
- Candidate-only rule with trust hierarchy
- Citation, staleness, owner confirmation, and permission policies
- Provider, tool, and internet-specific policies
- Conflict/dedupe/health/retrieval integration
- Autonomous/background learning ban
- Future implementation gate prerequisites
- S2E-M11 demo proof requirements

### What is still missing

- Web browsing, tool learning, internet ingestion, provider ingestion implementation
- Background/scheduled learning runtime
- Candidate store persistence changes
- Owner review UX implementation (S2E-M8 design)
- Completion demo plan and proof (S2E-M11)

### What S2E-M11 should do next

**S2E-M11 — JARVIS Memory OS Completion Demo Plan** should define demo criteria proving the full Memory OS design chain: project memory, evidence memory, candidate ingestion, conflict detection, self-audit, owner review, retrieval accuracy, external candidate-only discipline, and no hidden truth creation — **without** release/tag unless owner accepts.

---

*S2E-M10 complete at safety-plan level. Tool/internet implementation blocked until future owner-authorized checkpoints.*
