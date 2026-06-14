# Memory Retrieval Maturity Plan

**Checkpoint:** S2E-M9 — Memory Retrieval Maturity Plan  
**Date:** 2026-06-15  
**Start HEAD:** `ad08bf2` — `docs: roadmap owner memory control ux`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit/plan only — no retrieval runtime, embeddings, RAG, vector/graph retrieval, CLI, persistence, or indexing  
**Evidence base:** S2E-M1–M8 audits, Stage 2C/2D Memory OS, `memory_organization.py`, `project_memory.py`, `can_memory_answer()` gate

---

## 1. Executive Verdict

**Memory retrieval maturity is needed and is now planned at the scope, ranking, exclusion, context-budget, and explainability level.** It is **not** authorized for retrieval runtime, embeddings, RAG, vector/graph retrieval, CLI wiring, persistence changes, bulk import, UI/menu, tag/release, or source/contract/test changes.

### Why retrieval maturity is needed

S2E-M1–M8 designed project memory architecture, evidence citations, health, consolidation, conflict detection, ingestion pipeline, and owner control UX — all governing **what may become truth** and **how owners review it**. Stage 2C already wires confirmed-memory recall via `memory_retrieval_index` and `can_memory_answer()`. Without a unified **retrieval maturity plan**, future implementation would:

- Inject all memories into every response (no context budget)
- Treat stale, conflicting, or unconfirmed records as answer sources
- Let provider/tool/internet candidates override repo/test evidence
- Use old audit docs or checkpoint snapshots as current truth
- Hide provenance, stale markers, and conflict warnings from recall output
- Mix session/working memory with long-term owner-confirmed truth

### What problem it solves

- **Scope filtering** before ranking — project vs global vs session vs historical
- **Salience ranking** — critical owner rules and negative markers surface first; low-value noise suppressed
- **Authority-aware ranking** — repo/test beats docs; owner confirmation gates truth eligibility
- **Time-aware retrieval** — recency, staleness, and age rules prevent outdated facts in answers
- **Uncertainty-aware retrieval** — conflicting/stale/blocked/needs_review handled with warnings or exclusion
- **Context budget / attention control** — maximum records and evidence refs per response; relevance threshold
- **Irrelevant-memory exclusion** — rejected, superseded, archived, expired, blocked, and unconfirmed records excluded from default truth recall
- **Retrieval explainability** — why each memory was selected, with provenance and markers
- **Integration** with health, dedupe, conflict, evidence, ingestion, and owner UX layers

### What remains blocked

- Retrieval runtime services, ranking engines, embedding indexes
- RAG, vector retrieval, graph retrieval implementation
- CLI/shell command wiring beyond existing Stage 2C `memory recall`
- Persistence, indexing, bulk import, ingestion runtime
- Normal-query auto-recall of unconfirmed project facts (S2E-M1/S2E-M2 rule preserved)
- Phrase-table or regex recall shortcuts
- Tag `v5.0.0`, owner release acceptance claims
- Source/contract/test changes

---

## 2. Existing Foundation It Connects To

| Foundation | Retrieval plan connection |
|------------|--------------------------|
| **S2E-M1 audit** | Project-fact layer phasing; retrieval discipline; no normal-query auto-use of unconfirmed facts |
| **S2E-M2 contracts** | `ProjectMemoryScope`, `ProjectMemoryAuthoritySource`, `ProjectMemoryUncertainty`, `ProjectMemorySalience`, `StaleMarker`, `ConflictMarker`, `authority_rank()` — ranking inputs |
| **S2E-M3 design** | Citation required for evidence-backed recall; quote/summary labels; freshness affects rank |
| **S2E-M4 health plan** | Health findings produce retrieval warnings; critical blockers suppress trust |
| **S2E-M5 consolidation** | Duplicate groups suppress noisy near-duplicates from default recall |
| **S2E-M6 conflict design** | Open conflict markers block or warn; unresolved conflicts cannot collapse to one truth |
| **S2E-M7 ingestion** | Candidates pending until owner review — not retrieval-eligible as truth |
| **S2E-M8 owner UX** | Details view explains retrieval decisions; labels for current/historical/blocked |
| **Stage 2C gate** | `can_memory_answer()` — confirmed lifecycle + owner_confirmation_status; `memory recall` command surface |
| **Stage 2D boundary** | v4 JSONL owner-confirmed truth; `--memory-os-path` explicit; v3/working/session separate |
| **`PROJECT_STATUS` / roadmap / `AGENTS`** | Status = live snapshot authority; roadmap = checkpoint order; `AGENTS` = behavior rules and no-fake-claims |
| **Repo/test evidence priority** | Live git/test wins over doc snapshots in ranking tie-breaks |

**Integration rule:** Retrieval maturity extends the **existing confirmed-memory gate** — it does not create a parallel recall path or bypass owner confirmation.

---

## 3. Retrieval Scope Model

Retrieval must filter by `ProjectMemoryScope` (S2E-M2) **before** ranking. Default query context determines eligible scopes.

| Scope | Retrieval eligibility | Default behavior |
|-------|----------------------|------------------|
| **global** | Kernel-wide rules, safety boundaries, `AGENTS` negative rules | Include when query is system-wide or policy-related |
| **project** | Current JARVIS project facts, checkpoint state, repo/test evidence | **Default** for project/work queries |
| **session** | `WorkingMemoryService` scratch context only | Include only for active session context; **never** promoted to long-term truth in answers |
| **owner_preference** | Owner style, language, operating preferences | Include when preference-relevant; owner-confirmed only |
| **temporary_task** | Short-lived task context | Include only while task active; expire from default recall after task closes |
| **historical_only** | Superseded checkpoints, old decisions, archived episodes | Explain history when explicitly requested; **must not override current truth** in default recall |
| **future_deferred** | Planned but blocked capabilities (bulk import, LoRA, tag, etc.) | **Must not activate blocked work**; may explain "not yet authorized" only |

### Scope rules (mandatory)

1. **Session/working memory must not become long-term truth** — working keys excluded from durable answer authority; session scope capped by TTL
2. **historical_only may explain history but must not override current truth** — historical rows rank below current_truth confirmed records; labeled "Historical" in explainability
3. **future_deferred must not activate blocked work** — retrieval may cite deferral reason; cannot imply capability is live
4. **Scope mismatch exclusion** — unrelated project memories excluded when query scope is narrow (e.g. coding query does not inject release-tag memories unless relevance threshold met)
5. **Cross-store boundary** — v3 runtime JSON, v4 JSONL, working memory, and future project-memory store each scoped separately; no cross-store truth without explicit gate

### Query-to-scope mapping (design default)

| Query class | Primary scopes | Excluded by default |
|-------------|----------------|---------------------|
| Project status / checkpoint | `project`, `global` | `historical_only`, `future_deferred` |
| Owner preference / style | `owner_preference`, `global` | unrelated `project` facts |
| History / audit request | `historical_only`, `project` | none — but current truth labeled separately |
| Session follow-up | `session`, `temporary_task` | durable truth replacement |
| Blocked capability question | `future_deferred`, `global` | implying blocked work is active |

---

## 4. Salience Ranking Model

Uses S2E-M2 `ProjectMemorySalience` and S2E-M8 owner UX labels.

| Salience | Meaning | Retrieval priority |
|----------|---------|-------------------|
| **critical** | Owner rules, safety boundaries, negative markers (`no_tag`, `no_release`, `no_bulk_import`), release blockers | **Highest** — included first within context budget |
| **normal** | Checkpoint progress, project facts, confirmed preferences | **Default** ranking band |
| **low_value** | Historical detail, noisy duplicates, redundant summaries | **Suppressed by default** — included only if high relevance and budget remains |

### Salience rules

1. **Critical owner rules and negative markers rank high** — `NegativeMemoryMarkers` active → critical salience; surface in safety-related queries even at low lexical relevance
2. **Low-value/noisy memories suppressed by default** — near-duplicate groups (S2E-M5) contribute one primary only; others excluded unless owner requests full list
3. **Salience cannot be assigned by provider/tool output as truth** — provider/tool/internet candidates have no salience authority until owner confirms; proposed salience from ingestion is preview-only
4. **Owner salience override respected** — owner `change_salience` (S2E-M8) takes effect after confirm; retrieval uses confirmed value only
5. **Salience does not override authority** — critical but stale/blocked still excluded or warned per uncertainty rules

---

## 5. Authority-Aware Ranking Model

Uses S2E-M2 `authority_rank()` and S2E-M3 trust hierarchy for tie-breaking **after** scope and eligibility filters.

### Authority hierarchy (highest wins in modeled ranking)

```text
1. owner_statement (explicit OwnerDecisionRecord / owner-confirmed MemoryRecord)
2. test_output (fresh TestEvidenceRecord)
3. repo_evidence (fresh RepoEvidenceRecord)
4. project_status (current snapshot — revalidated)
5. agents (behavior rules)
6. roadmap (checkpoint order)
7. blueprint (architecture direction)
8. audit_doc (historical design evidence)
9. inferred_memory
10. tool_output / provider_output / internet_source (candidate-only)
```

### Authority rules (mandatory)

| Rule | Retrieval behavior |
|------|-------------------|
| **Repo/test evidence beats docs** | When same subject covered by repo/test and audit/status snapshot, repo/test ranks higher; doc side labeled stale if HEAD/test counts differ |
| **PROJECT_STATUS current snapshot beats old audits** | Live status + repo re-check wins over S2E-M* audit doc claims for current facts |
| **Roadmap controls checkpoint order** | Roadmap cited for "what is next allowed"; not completion proof alone |
| **Blueprint controls architecture direction** | Blueprint never overrides repo/test for live operational facts |
| **AGENTS controls agent behavior** | Negative rules from `AGENTS` surface as critical global-scope memories |
| **Provider/tool/internet candidate-only** | Cannot enter default truth recall until owner/repo/test gate promotes; rank capped below repo/test even if lexically relevant |
| **Inferred memory lowest authority** | Inferred joins rank last; never sole source for high-stakes claims |

**Tie-break order:** authority rank → recency (§6) → salience → confirmation status → relevance score.

---

## 6. Time-Aware Retrieval Model

### Temporal fields (all affect ranking or eligibility)

| Field | Retrieval use |
|-------|---------------|
| `created_at` | Baseline age; older records decay unless critical |
| `updated_at` | Recent mutation boost within same authority band |
| `source_timestamp` | Upstream source time; older source → stale candidate |
| `observed_at` | When runtime last observed source |
| `last_verified_at` | Revalidation freshness; missing → stale warning |
| `stale_after` | Passed → stale penalty or exclusion from `current_truth` recall |
| `expires_at` | Passed → treat as expired; exclude unless history request |
| `checkpoint_completed_at` | Checkpoint episode ordering; superseded checkpoints → historical |
| `owner_accepted_at` | Owner decision freshness; newer supersedes older on same subject |
| `current_runtime_time` | **Authoritative "now"** for all age/stale calculations — never guessed by provider |

### Age rules

| Store / layer | Age rule |
|---------------|----------|
| **Memory OS (v4 JSONL)** | Confirmed memories age from `created_at` / `updated_at`; `stale_after` overrides |
| **Project memory (future)** | Project facts age from `observed_at` + `last_verified_at`; repo/test revalidation required for HEAD/test claims |
| **Kernel (v3.5)** | Runtime learning items separate store; not mixed into v4 recall path |
| **Working/session** | Short TTL (session lifetime); never age into long-term truth |

### Stale/current sorting

1. **Current first** — `current_truth=true` and no active `StaleMarker` rank above historical
2. **Stale penalty** — `uncertainty=stale` or `StaleMarker` active → heavy rank penalty; include only with explicit stale warning (S2E-M8 label)
3. **Supersession ordering** — superseded row always below superseding row regardless of age
4. **Test evidence freshness** — `TestEvidenceRecord` older than latest known run for same command → stale side in ranking
5. **Status HEAD freshness** — `PROJECT_STATUS` HEAD claim older than `git rev-parse HEAD` → status-derived memory stale

---

## 7. Uncertainty-Aware Retrieval Model

Uses S2E-M2 `ProjectMemoryUncertainty` aligned with S2E-M6 conflict uncertainty states.

| Uncertainty | Default retrieval behavior |
|-------------|---------------------------|
| **confirmed** | Eligible for truth recall if lifecycle/confirmation gates pass |
| **likely** | Eligible with confidence band "medium"; repo/test/project facts |
| **inferred** | Low rank; never sole truth source; label "inferred" |
| **needs_review** | **Cannot answer as truth** — exclude from default recall; surface only in pending-review lists |
| **conflicting** | **Warning or exclude** — open `ConflictMarker` → exclude from collapsed truth; show both sides only in conflict/history mode |
| **stale** | Warning + rank penalty; exclude from `current_truth` default path |
| **blocked** | **Exclude** from normal answer sources; show blocker reason if query touches blocked subject |
| **unknown** | **Exclude from truth** — must not be filled by provider guess; say `UNKNOWN` and cite missing evidence |

### Uncertainty rules (mandatory)

1. **Conflicting/stale/blocked surfaced with warnings or excluded** — never silently pick a side (S2E-M6)
2. **needs_review cannot answer as truth** — ingestion candidates, provider output, unconfirmed teachings excluded
3. **unknown must not be filled by provider guess** — retrieval gap → composer reports limitation; no LLM invention as memory
4. **Uncertainty penalty in scoring** — see §9; `conflicting` and `blocked` carry maximum penalty
5. **Unresolved conflicts cannot collapse into one truth** — multiple sides may appear in explainability block; single truth only after owner resolution

---

## 8. Context Budget / Attention Control

### Budget limits (design defaults — implementation constants TBD)

| Limit | Default | Purpose |
|-------|---------|---------|
| **Maximum records per response** | 5 confirmed memories | Prevent context flood |
| **Maximum evidence refs** | 8 citations | Keep provenance auditable without dump |
| **Maximum project-fact rows** | 3 | Separate from semantic memory budget |
| **Session/working items** | 2 | Ephemeral context only |
| **Critical negative markers** | Always include if active (counts toward budget) | Safety non-negotiable |

### Selection algorithm (design — no code)

```text
1. Filter: scope match + eligibility (§3, §10)
2. Exclude: hard exclusions (rejected, blocked, unconfirmed, etc.)
3. Score: dimensions §9
4. Sort: critical-first, then score descending
5. Threshold: drop below relevance_floor (design default 0.35)
6. Cap: apply max records + max evidence refs
7. Explain: attach why-selected block per included record (§11)
```

### Attention rules

| Rule | Requirement |
|------|-------------|
| **Critical-first selection** | `salience=critical` records fill budget slots before normal/low_value |
| **Relevance threshold** | Below-threshold memories excluded even if abundant |
| **No inject-all-memory behavior** | Forbidden — explicit policy gate |
| **Suppress irrelevant memory** | Scope mismatch + low relevance → exclude |
| **Explain why memory was used** | Every included record has `why_selected` reason (§11) |
| **Include provenance for used memory** | `memory_id`, authority, confirmation status, evidence refs mandatory in explainability block |

---

## 9. Retrieval Candidate Scoring Design

**Plan only — no implementation, no formula code.** Future runtime combines weighted dimensions into a single rank score per eligible candidate.

| Dimension | Weight band | Notes |
|-----------|-------------|-------|
| **Relevance** | High | Query-to-content match (lexical in Stage 2C; semantic in later authorized stage only) |
| **Salience** | High | critical > normal > low_value multiplier |
| **Authority** | High | `authority_rank()` normalized |
| **Recency** | Medium | Decay from `observed_at` / `updated_at`; fresh repo/test boost |
| **Confirmation status** | Gate | Unconfirmed = ineligible (not scored) |
| **Uncertainty penalty** | High negative | conflicting/blocked max penalty; stale/needs_review/inferred graduated |
| **Conflict penalty** | High negative | Open `ConflictMarker` on record or group |
| **Stale penalty** | Medium negative | `StaleMarker` or `stale_after` passed |
| **Scope match** | Gate + boost | Wrong scope = ineligible; exact scope match = boost |
| **Owner-decision boost** | Medium | Active `OwnerDecisionRecord` on query subject |
| **Repo/test evidence boost** | Medium | Fresh `RepoEvidenceRecord` / `TestEvidenceRecord` on subject |

### Scoring rules

1. **Gates before scores** — confirmation, scope, hard exclusions apply first; ineligible records are not scored
2. **Provider/tool/internet cap** — even high relevance cannot outrank fresh repo/test on same subject
3. **Duplicate group dedup** — only highest-scoring primary per S2E-M5 group enters budget
4. **No score without provenance** — missing `evidence_refs` → ineligible for evidence-backed claims
5. **Tunable at implementation** — weights require eval evidence; S2E-M11 demo proves discipline

---

## 10. Irrelevant-Memory Exclusion Rules

Hard exclusions from **default truth recall** (owner/history/audit modes may relax with labels):

| Record state | Exclusion |
|--------------|-----------|
| **Rejected** | Always excluded — `lifecycle=rejected` |
| **Superseded** | Excluded unless historical explanation explicitly requested |
| **Archived** | Excluded unless audit/history/export mode |
| **Expired** | Excluded unless history request; `valid_until` passed |
| **Blocked** | Excluded as answer source; blocker reason available on direct query |
| **Unconfirmed candidates** | Excluded from truth — `TeachingCandidate`, `IngestionCandidate`, pending confirmation |
| **Provider/tool/internet output** | Excluded as truth — candidate-only until owner gate |
| **Unrelated project memories** | Excluded via scope match + relevance threshold |
| **Old checkpoint states as current truth** | Excluded — superseded `CheckpointMemoryRecord` or stale status snapshot |

### Alignment with `can_memory_answer()`

Stage 2C gate requires:

- `lifecycle_state = confirmed`
- `owner_confirmation_status = confirmed`
- Not rejected/superseded/archived/expired per validation rules
- No `AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES` as confirmed source

Retrieval plan **extends** this gate to project memory, uncertainty, conflict, and scope layers — does not weaken it.

---

## 11. Retrieval Explainability

Every memory included in a response must produce an **explainability block** (design schema — aligns with S2E-M8 details view).

| Field | Requirement |
|-------|-------------|
| `memory_id` / `record_id` | Stable ID — owner can `memory inspect` / `memory details` |
| `why_selected` | Plain language: "Matches project checkpoint query", "Critical negative rule active", "Owner-confirmed preference" |
| `source_authority` | Authority label + rank band |
| `confidence` | Score band: high / medium / low |
| `lifecycle` | Current / Historical / Superseded / Pending (owner language) |
| `current_vs_historical` | Explicit badge |
| `stale_marker` | Present if stale — "May be outdated" |
| `conflict_marker` | Present if open conflict — "Competing claims exist" |
| `evidence_refs` | Path, command, commit, citation ID |
| `owner_confirmation_status` | confirmed / pending / not_applicable |

### Explainability rules

1. Composer renders explainability — does not own facts (AGENTS rule 14)
2. Stale/conflict markers **never hidden** to shorten output
3. Historical memories labeled before content
4. Low-authority sources labeled "candidate context" if ever shown in debug/history mode
5. If budget excludes relevant memory, optional `limitations` line: "Additional memories excluded by context budget"

---

## 12. Health / Dedupe / Conflict Integration

| Layer | Retrieval effect |
|-------|------------------|
| **S2E-M4 health** | `HC-CONFLICT`, `HC-STALE-MEM`, `HC-BOUNDARY`, `HC-ORPHAN-CAND` → retrieval warnings or hard exclude; critical health blockers suppress trust in affected IDs |
| **S2E-M5 dedupe** | Duplicate groups: one primary in default recall; siblings suppressed; owner full-list mode shows group |
| **S2E-M6 conflict** | Open `ConflictMarker` → exclude from single-truth recall OR dual-side explainability with warning; **unresolved conflicts cannot collapse into one truth** |
| **Cross-layer** | Health finding on record X → X penalized or excluded until owner resolves via S2E-M8 flows |

---

## 13. Evidence / Citation Integration

Per S2E-M3:

| Rule | Retrieval effect |
|------|------------------|
| **Citation required** | Evidence-backed retrieval claims must link `evidence_refs`; missing → ineligible |
| **Quote vs summary label** | Preserved in recall output — "Quote from …" vs "Summary (not verbatim)" |
| **Stale citation warning** | `revalidation_needed` or hash mismatch → stale penalty + warning |
| **Missing citation blocks durable truth** | No citation → cannot rank as confirmed evidence |
| **Evidence freshness affects ranking** | Fresher `observed_at` / `last_verified_at` wins within authority band |

Provider/tool/internet citations rank as **candidate context only** — never as sole evidence for truth recall.

---

## 14. Ingestion and Owner UX Integration

| Checkpoint | Retrieval connection |
|------------|---------------------|
| **S2E-M7** | `IngestionCandidate` rows remain **pending** until owner confirm — not retrieval-eligible as truth; dry-run previews are **not retrieval truth** |
| **S2E-M8** | Details view fields feed explainability block; owner confirm/reject/defer controls future eligibility; labels (current/historical/blocked) used in recall output |

**Eligibility pipeline:**

```text
ingestion candidate → quality/dedupe/conflict gates → dry-run preview
  → owner confirm (S2E-M8) → MemoryRecord / project record
  → retrieval eligibility (this plan) → context budget → explainability
```

Owner reject/defer/archive → permanently excluded until re-ingested and re-confirmed.

---

## 15. Safety and Permission Model

| Marker | Retrieval behavior |
|--------|-------------------|
| **owner_only** | Recall allowed for owner session only; excluded from shared/default export recall |
| **private** | Excluded from default recall in multi-context; owner explicit recall OK |
| **sensitive** | Included only when query requires; warning banner in explainability |
| **blocked** | **Excluded** from normal answers; `NegativeMemoryMarkers` enforce |
| **public** | Default for non-sensitive project facts |
| **No raw private default recall** | Private/sensitive content never in default context pack |
| **Blocked memory excluded** | Cannot be used as normal answer source |
| **Permission markers in details** | Shown per S2E-M8 when owner inspects why memory was/wasn't used |

---

## 16. Integration with Future Checkpoints

| Checkpoint | S2E-M9 feed |
|------------|-------------|
| **S2E-M10** Tool / Internet Learning Candidate Safety Plan | External evidence enters with lowest authority; retrieval plan caps provider/tool/internet; uncertainty=needs_review; citation and staleness rules apply before any future promotion |
| **S2E-M11** Completion Demo Plan | Demo proves: recall respects budget, exclusions, explainability; stale/conflict visible; no inject-all; no provider truth |
| **Later authorized implementation** | Stage 2C `memory_retrieval_index` extended with scoring pipeline; semantic/vector retrieval only after explicit roadmap authorization — must obey gates defined here |

**Continuity chain:**

```text
S2E-M8 owner labels → S2E-M9 retrieval filters/ranks → S2E-M10 external source caps
S2E-M4/5/6 markers → S2E-M9 penalties/exclusions → S2E-M11 demo proof
Stage 2C can_memory_answer() → S2E-M9 extended gates → future runtime
```

---

## 17. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| Embeddings/RAG/vector/graph implementation in S2E-M9 | **FORBIDDEN** |
| Injecting all memories into context | **FORBIDDEN** |
| Provider/tool/internet as truth | **FORBIDDEN** |
| Retrieval without provenance | **FORBIDDEN** |
| Hiding stale/conflict markers | **FORBIDDEN** |
| Using old docs as current truth | **FORBIDDEN** |
| Phrase-table recall | **FORBIDDEN** |
| Hidden persistence / default path recall | **FORBIDDEN** |
| Bulk import implementation | **FORBIDDEN** |
| UI/menu implementation | **FORBIDDEN** |
| Retrieval runtime / CLI wiring in S2E-M9 | **FORBIDDEN** |
| Tag/release without owner acceptance | **FORBIDDEN** |
| Fake test claims | **FORBIDDEN** |
| Normal-query auto-recall of unconfirmed project facts | **FORBIDDEN** |
| Provider guess filling `unknown` uncertainty | **FORBIDDEN** |

---

## 18. Owner-Visible Conclusion

### What is now planned

- Memory retrieval maturity plan connecting S2E-M1–M8, Stage 2C/2D, and future S2E-M10–M11
- Scope model with session/historical/future_deferred discipline
- Salience, authority, time, and uncertainty ranking models
- Context budget, attention control, and candidate scoring dimensions
- Irrelevant-memory exclusion rules aligned with `can_memory_answer()`
- Retrieval explainability schema
- Health/dedupe/conflict/evidence/ingestion/UX integration
- Safety and permission recall rules

### What is still missing

- Retrieval runtime and ranking engine implementation
- Embeddings, RAG, vector, graph retrieval (later authorized stages only)
- CLI extensions beyond existing `memory recall`
- Persistence and indexing changes
- Tool/internet safety runtime (S2E-M10)
- Completion demo proof (S2E-M11)

### What S2E-M10 should do next

**S2E-M10 — Tool / Internet Learning Candidate Safety Plan** should define how tool/internet/LLM output creates **candidates only**, with source trust, citation requirement, staleness, quality gates, and owner confirmation — using S2E-M9 retrieval caps so external evidence never enters default truth recall without explicit owner/repo/test promotion.

---

*S2E-M9 complete at plan level. Retrieval implementation blocked until future authorized checkpoints.*
