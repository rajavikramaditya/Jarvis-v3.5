# Evidence / Citation Memory Design

**Checkpoint:** S2E-M3 — Evidence / Citation Memory Design  
**Date:** 2026-06-14  
**Start HEAD:** `0b87aed` — `feat: add project memory contracts`  
**Branch:** `checkpoint-01-semantic-memory-foundation`  
**Type:** Design/audit only — no source, test, ingestion, persistence, or runtime implementation  
**Evidence base:** S2E-M1 audit, S2E-M2 contracts, Stage 2C/2D Memory OS, `memory_organization.py`, `evidence_index.py`

---

## 1. Executive Verdict

**Evidence / Citation Memory is needed and is now designed at the policy/field level.** It is **not** authorized for ingestion, persistence, retrieval, CLI wiring, internet/tool learning, or promotion to owner-confirmed truth.

### Why it is needed

Stage 2C/2D Memory OS already governs **owner-confirmed semantic memory** (`MemoryRecord` via teach → confirm). S2E-M2 added **project-fact contracts** (`RepoEvidenceRecord`, `TestEvidenceRecord`, markers). Neither layer yet defines a **unified evidence/citation discipline** for:

- How a source is captured with auditable provenance
- How quotes differ from summaries
- How freshness and staleness affect eligibility
- How provider/tool/internet output stays candidate-only
- How citations surface in owner-facing answers without becoming hidden truth

Without this design, S2E-M7 ingestion, S2E-M8 owner UX, S2E-M9 retrieval, and S2E-M10 tool/internet safety would invent incompatible rules.

### What problem it solves

- **Citation-less claims:** status prose or LLM output presented without source path/command/hash
- **Quote/summary confusion:** paraphrase treated as verbatim evidence
- **Stale evidence as current truth:** old test pass counts or HEAD hashes reused after repo drift
- **Authority inversion:** docs or provider output overriding live repo/test evidence
- **Silent promotion:** external evidence becoming `MemoryRecord` or `current_truth` without owner/repo/test gates

### What remains blocked

- Evidence ingestion runtime (S2E-M7+)
- Internet/tool learning implementation (S2E-M10+)
- Project Memory OS persistence/retrieval/CLI
- Bulk import, UI/menu, tag/release
- Contract changes without owner authorization
- Auto-resolution of conflicts
- Normal-query auto-use of unconfirmed evidence

---

## 2. Existing Foundation It Connects To

| Foundation | Connection |
|------------|------------|
| **S2E-M1 audit** | Authority hierarchy, temporal/stale/conflict models, storage phasing (read-only ingestion before separate project-memory JSONL) |
| **S2E-M2 `project_memory.py`** | `ProjectMemoryAuthoritySource`, uncertainty/lifecycle enums, `RepoEvidenceRecord`, `TestEvidenceRecord`, `ConflictMarker`, `StaleMarker`, `authority_rank()` |
| **Memory OS lifecycle** | observe → teaching candidate → confirm/reject → `MemoryRecord` → supersede/archive maps to evidence: discover → capture → candidate → owner_confirmed/rejected → superseded/archived |
| **`memory_organization.py`** | `MemoryProvenance`, `InterpretationSource`, `ObservationRecord`, `TeachingCandidate`; `evidence_refs`; advisory vs authoritative source types; `AUTO_CONFIRM_FORBIDDEN_SOURCE_TYPES` |
| **`evidence_index.py`** | Local file evidence indexing with provenance stamps; stale/exclusion awareness (Learning Brain RAG stale case) — **evidence layer, not truth** |
| **Explicit `--memory-os-path`** | S2D-M2: no hidden persistence; future evidence store requires explicit owner path flag (design: `--project-memory-path` or dedicated evidence JSONL path TBD at implementation) |
| **Authority model** | Repo/test > `PROJECT_STATUS` > roadmap > blueprint > `AGENTS.md` > audits > inferred > tool/provider/internet |
| **Owner confirmation** | `MemoryConfirmationService` discipline: external input creates candidates; owner confirms before truth |

**Integration rule:** Evidence/Citation Memory is a **cross-cutting design** binding project memory contracts and owner-confirmed Memory OS — not a separate product silo.

---

## 3. Evidence Source Taxonomy

| Source type | Intended authority | Default uncertainty | May become `current_truth`? | Notes |
|-------------|-------------------|---------------------|----------------------------|-------|
| `owner_statement` | Highest for governance decisions | `confirmed` (after explicit record) | Yes — via `OwnerDecisionRecord` | Extends owner confirm/reject discipline |
| `repo_evidence` | High — live repository | `likely` until re-verified | Yes — via `RepoEvidenceRecord` + fresh check | git hash, file path, diff stat |
| `test_output` | High — executed commands | `likely` until re-run | Yes — via `TestEvidenceRecord` + command ref | Must cite `test_command` |
| `project_status` | Medium — current snapshot doc | `likely` | Only if matches repo re-check | Historical status is `historical_only` |
| `roadmap` | Medium — order authority | `likely` | No alone — orders work, not live facts | Checkpoint order, not completion proof |
| `blueprint` | Low-medium — architecture direction | `inferred` | No | Design north star only |
| `agents` | Medium — behavior rules | `confirmed` for rule text | For agent constraints only | Negative-memory source |
| `audit_doc` | Low — historical evidence | `inferred` / `stale` | No as live truth | S2E-M1/M3 docs are design evidence |
| `local_file` | High when repo-relative path + hash | `likely` | Yes with `RepoEvidenceRecord` | Maps to `repo_evidence` in S2E-M2 enum |
| `tool_output` | Low — candidate only | `needs_review` | **Never** without owner gate | S2E-M10 safety plan input |
| `provider_output` | Low — candidate only | `needs_review` | **Never** without owner gate | Same as `MemorySourceType.provider_teacher` advisory rule |
| `internet_source` | Lowest — candidate only | `needs_review` / `unknown` | **Never** without owner gate | URL + fetch timestamp required |
| `inferred_memory` | Lowest | `inferred` | **Never** | Derived joins; never self-promotes |

**S2E-M2 mapping:** `local_file` rolls into `repo_evidence` at contract level; internet/tool/provider use existing `LOW_AUTHORITY_SOURCES` in `project_memory.py`.

---

## 4. Citation / Provenance Model

Every captured evidence item must support an auditable **EvidenceCitation** envelope (design type — implementation deferred):

| Field | Purpose |
|-------|---------|
| `source_id` | Stable identifier for this capture event |
| `source_path` or `source_url` | Repo-relative path or canonical URL (mutually exclusive per record) |
| `source_type` | From §3 taxonomy |
| `source_timestamp` | Time on source (commit date, file mtime, published date if known) |
| `observed_at` | When JARVIS/runtime observed the source |
| `captured_at` | When evidence bytes/excerpt were stored in candidate record |
| `quote_boundary` | `{start_line, end_line}` or `{start_offset, end_offset}` or `section_anchor` |
| `summary_boundary` | Marker that accompanying text is paraphrase not verbatim |
| `evidence_excerpt_ref` | Pointer to stored excerpt blob or inline hash ref |
| `checksum` / `content_hash` | SHA-256 of quoted excerpt or file slice when available |
| `version` | File `record_version`, git commit, or schema version |
| `provenance_chain` | Ordered list of `{captured_by, capture_method, parent_source_id}` |
| `captured_by` | Service name (`status_aggregator`, `evidence_index`, future ingestion) |
| `current_or_historical` | `current` \| `historical` — mirrors knowledge graph marker |

**Provenance chain rules:**

1. Root capture must name `captured_by` service and method (e.g., `git rev-parse HEAD`, `unittest discover`).
2. Derived citations (summary from quote, merge from duplicates) append parent `source_id` — no orphan summaries.
3. Reuse `MemoryProvenance.evidence_refs` tuple pattern for cross-links.
4. Citation without `source_path`/`source_url` + `source_type` is **invalid** for durable evidence (design rejection at validation).

**Connection to Memory OS:** Evidence citations feed `TeachingCandidate` / observation `interpretation_sources` as **advisory evidence only** until owner confirms semantic memory; they feed `RepoEvidenceRecord` / `TestEvidenceRecord` for project facts.

---

## 5. Quote vs Summary Boundary

| Rule | Requirement |
|------|-------------|
| **Direct quote** | Short verbatim excerpt only; must have `quote_boundary` + `checksum` when stored |
| **Summary** | Must set `summary_boundary=true`; must cite parent `source_id`(s); never labeled "verbatim" |
| **Quote length limit** | Default max **500 characters** or **20 lines** per excerpt (implementation constant TBD); overflow → `evidence_excerpt_ref` to external blob |
| **Source reference** | Prefer `repo_path:line` or `doc_path:section` or `url#fragment` |
| **Stale quotes** | If `source_timestamp` or file hash differs on re-check → `StaleMarker` + `current_or_historical=historical` |
| **Owner-facing display** | Composer must render: `Summary (not verbatim): …` vs `Quote from {path}: "…"` — extends response composer evidence-only rule |

**Forbidden:** Summary presented as quote; quote without boundary; quote from audit doc treated as live repo state.

---

## 6. Authority and Trust Hierarchy

**Ranked authority (highest wins in modeled conflicts):**

```text
1. owner_statement (explicit OwnerDecisionRecord)
2. test_output (fresh command evidence)
3. repo_evidence (fresh git/file evidence)
4. project_status (current snapshot)
5. agents (behavior rules)
6. roadmap (checkpoint order)
7. blueprint (architecture direction)
8. audit_doc (historical design evidence)
9. inferred_memory
10. tool_output / provider_output / internet_source (tie: tool 10, provider 10, internet 5 per S2E-M2 authority_rank)
```

**Operational rules:**

- **Repo/test beats docs:** If `PROJECT_STATUS` HEAD ≠ `git rev-parse HEAD` → `ConflictMarker`, repo side primary
- **`PROJECT_STATUS` beats historical audits:** Live status snapshot > S2E-M1/M3 audit prose
- **Roadmap controls order, not completion:** Roadmap says S2E-M4 next; status says S2E-M3 complete — both valid, different roles
- **Blueprint:** direction only; never release/tag authorization
- **`AGENTS.md`:** agent must stop on doc/repo conflict (AGENTS §23)
- **Provider/tool/internet:** candidate/evidence only; maps to `MemorySourceType.provider_teacher` advisory pattern
- **Owner decision:** can authorize checkpoint, reject release, or reject bulk import — explicit `OwnerDecisionRecord`, not inferred chat text
- **Conflicts surfaced:** `ConflictMarker.status=open`; no silent pick-winner in S2E-M3

---

## 7. Freshness and Staleness Model

| Field | Semantics |
|-------|-----------|
| `source_timestamp` | Time intrinsic to source artifact |
| `observed_at` | When JARVIS last read/executed against source |
| `last_verified_at` | When freshness check last passed |
| `stale_after` | Optional ISO time after which revalidation required |
| `expires_at` | Optional hard expiry (e.g., session-scoped evidence) |
| `revalidation_needed` | Boolean derived: now > `stale_after` OR hash/HEAD mismatch |
| `current_truth` | May be true only if not stale, not conflicting, lifecycle confirmed/likely |
| `historical_only` | Scope marker — retrieval for explanation, not authorization |
| **Source supersession** | New capture with newer `observed_at` supersedes; link `relationships.supersedes` |
| **Old vs fresh test** | New `TestEvidenceRecord` with same `test_command` supersedes; old → `stale` + `historical_only` |
| **Stale retrieval** | May display with `uncertainty=stale` + limitation banner; **must not** authorize release/tag/bulk import |

**Revalidation triggers:** git HEAD change, file mtime change, test command re-run fail, `stale_after` elapsed, owner decision superseded.

**Connection:** Maps to S2E-M2 `StaleMarker`, `is_stale`, `stale_after`, `current_truth` on records.

---

## 8. Uncertainty Model

| State | Meaning | Citation display | Candidate promotion | Retrieval eligibility | Owner answers |
|-------|---------|------------------|---------------------|----------------------|---------------|
| `confirmed` | Owner or fresh repo/test verified | Full citation allowed | May promote with gate | Yes for project facts | May cite as current |
| `likely` | Strong doc/repo parse, not re-verified | Citation + "not re-verified" | Candidate → needs review | Yes with limitation | Use with freshness caveat |
| `inferred` | Derived join or blueprint/audit | Source chain required | Cannot auto-promote | Explain-only | Label inferred |
| `needs_review` | Tool/provider/internet capture | Citation + candidate banner | **Blocked** until owner | Candidates list only | Do not state as fact |
| `conflicting` | Open `ConflictMarker` | Show both sides | Blocked | Surface conflict | Report conflict |
| `stale` | Failed freshness | Historical citation | Supersede path only | Historical scope | Warn stale |
| `blocked` | Negative marker or policy | No promotion | Rejected | No | State blocked |
| `unknown` | Missing provenance | Minimal | Cannot promote | No | Say unknown |

**Promotion rule:** Only `confirmed` + high authority (`owner_statement`, fresh `repo_evidence`, fresh `test_output`) may set `current_truth=true`. Tool/provider/internet cannot reach `confirmed` without owner decision bridging to `owner_statement`.

---

## 9. Evidence Candidate Lifecycle

```text
discovered → captured → candidate → needs_review → owner_confirmed | rejected
                                                      ↓
                                              superseded → archived → expired
```

| Stage | Meaning | Truth status |
|-------|---------|--------------|
| `discovered` | Source identified, not yet read | Not memory |
| `captured` | Citation envelope filled, excerpt stored | Not memory |
| `candidate` | Eligible for owner/project review | **Not truth** — parallels `TeachingCandidate` |
| `needs_review` | Low-authority or conflicting | **Not truth** |
| `owner_confirmed` | Owner or authorized gate passed | Project fact or semantic memory per target store |
| `rejected` | Owner/agent rejected promotion | Never truth |
| `superseded` | Newer evidence replaces | Historical only |
| `archived` | Moved to `historical_only` scope | Not current |
| `expired` | Past `expires_at` | Not eligible |

**Gates:**

- Evidence candidate **≠** `MemoryRecord` truth
- External/provider/tool evidence **cannot self-promote** — requires `MemoryConfirmationService`-style confirm or `OwnerDecisionRecord`
- Repo/test may auto-capture as `likely` project facts but **not** `confirmed` until revalidation policy satisfied (S2E-M7 implementation)

**Mapping to S2E-M2 lifecycle:** `candidate` ≈ `created`; `owner_confirmed` ≈ `confirmed`; aligns with `ProjectMemoryLifecycle` where applicable.

---

## 10. Project Memory Contract Mapping

| Design concept | S2E-M2 contract / field | Exists today | Future extension (not S2E-M3) |
|----------------|-------------------------|--------------|-------------------------------|
| Evidence citation envelope | `ProjectMemoryProvenance` + record fields | `observed_at`, `source_timestamp`, `evidence_refs` | Add `EvidenceCitation` sub-struct in contract amend |
| Repo file/git evidence | `RepoEvidenceRecord` | `repo_path`, `commit_hash`, `file_evidence_ref` | `content_hash`, `quote_boundary` |
| Test command evidence | `TestEvidenceRecord` | `test_command`, `test_result`, `test_output_ref`, counts | `captured_at`, excerpt hash |
| Owner governance | `OwnerDecisionRecord` | `authorizes_checkpoint`, `rejects_checkpoint` | Link to evidence `source_id` |
| Open conflict | `ConflictMarker` | `side_primary`, `side_secondary`, `status=open` | `conflict_type` enum expansion |
| Staleness | `StaleMarker` + `is_stale` | `stale_after`, `last_verified_at`, `current_truth` | `revalidation_needed` computed field |
| Negative rules | `NegativeMemoryMarkers` | all `no_*` flags | S2E-M8 UX surfacing |
| Relationships | `RelationshipLinks` | `supersedes`, `related_*` | Citation parent chain |
| Generic project fact | `ProjectMemoryRecord` | envelope + optional link fields | `record_type` + citation attachment |
| Authority | `ProjectMemoryAuthoritySource` | full enum | add `local_file` alias doc only |
| Uncertainty | `ProjectMemoryUncertainty` | full enum | — |
| Scope / historical | `ProjectMemoryScope` | `historical_only` | — |

**No contract changes in S2E-M3** — design maps to existing S2E-M2 fields; gaps listed for future owner-authorized contract amend.

---

## 11. Conflict Behavior

| Conflict type | Detection | S2E-M3 behavior |
|---------------|-----------|-----------------|
| Source conflict | Two citations, same claim, different hash | `ConflictMarker`, `uncertainty=conflicting` |
| Docs vs repo | Status HEAD ≠ git HEAD | `ConflictMarker` type `docs_vs_repo` |
| Roadmap vs status | Next checkpoint mismatch | `ConflictMarker` type `roadmap_vs_status`; both preserved |
| Old vs fresh test | Same command, different result | Supersede old `TestEvidenceRecord`; mark stale |
| Provider/tool vs repo | LLM claim ≠ file content | Provider side `needs_review`; repo primary |
| Owner decision conflict | New decision supersedes old | `relationships.supersedes` on `OwnerDecisionRecord` |
| Stale vs current | `revalidation_needed` | `StaleMarker`; downgrade uncertainty |

**Rule:** Create/report markers only — **no auto-resolution** in S2E-M3. Resolution requires owner decision or checkpoint update to `PROJECT_STATUS` with evidence.

---

## 12. Safety and Permission Model

| Class | Handling |
|-------|----------|
| **Owner-only / private** | `scope=owner_preference`; export blocked by default; redact in citations |
| **Public evidence** | Repo paths, public docs, test commands — cite freely with boundaries |
| **Sensitive evidence** | `sensitivity_hint` pattern from `MemoryRecord`; confirm before promotion |
| **Blocked evidence** | `uncertainty=blocked` + `NegativeMemoryMarkers`; no retrieval for action auth |
| **Provider/tool/internet** | Store as candidate with `needs_review`; never default export of raw prompts |
| **Export** | Memory audit/export pattern — owner-initiated only; no raw private dump |
| **Persistence** | Explicit path only; no default evidence JSONL path |
| **Ingestion** | S2E-M7+ only; requires owner-visible gate and dry-run preview (S2E-M7/M8) |

---

## 13. Integration with Future Checkpoints

| Checkpoint | How S2E-M3 design feeds it |
|------------|---------------------------|
| **S2E-M4** Memory Health | Stale/orphan/missing-provenance checks use citation required fields |
| **S2E-M5** Consolidation | Quote/summary boundary prevents duplicate paraphrase merges |
| **S2E-M6** Conflict Detection | `ConflictMarker` types and no-auto-resolve rule |
| **S2E-M7** Ingestion Pipeline | Candidate lifecycle, citation envelope, explicit path |
| **S2E-M8** Owner UX | Citation display, needs_review queue, confirm/reject after preview |
| **S2E-M9** Retrieval Maturity | Uncertainty + staleness + authority-aware ranking |
| **S2E-M10** Tool/Internet Safety | Low-authority taxonomy, candidate-only, exposure rules |
| **S2E-M11** Demo Plan | Evidence-backed answers with citations in owner-visible proof |

---

## 14. Forbidden Shortcuts

| Shortcut | Status |
|----------|--------|
| Internet/tool/provider output as direct truth | **FORBIDDEN** |
| Hidden evidence ingestion | **FORBIDDEN** |
| Bulk import implementation | **FORBIDDEN** (S2E-M7+ gated) |
| Citation-less memory truth | **FORBIDDEN** |
| Quote/summary confusion | **FORBIDDEN** |
| Stale evidence as current truth | **FORBIDDEN** |
| Provider as status authority | **FORBIDDEN** |
| Docs overriding repo/test | **FORBIDDEN** |
| Fake test claims without `test_command` | **FORBIDDEN** (`no_fake_test_claim`) |
| Tag/release without owner acceptance | **FORBIDDEN** |
| Auto conflict resolution | **FORBIDDEN** in S2E-M3 |
| Normal-query auto-use of candidates | **FORBIDDEN** |

---

## 15. Owner-Visible Conclusion

### What is now designed

- Evidence source taxonomy with authority ranks
- Citation/provenance field model (quote vs summary, checksum, chain)
- Freshness/staleness and supersession rules
- Uncertainty states and promotion/retrieval eligibility
- Evidence candidate lifecycle aligned with Memory OS teach/confirm
- Mapping to S2E-M2 contracts without code changes
- Safety/permission boundaries for external sources
- Future checkpoint feed-through through S2E-M11

### What is still missing

- Runtime evidence capture services
- Persistence format and explicit path flag implementation
- Ingestion pipeline (S2E-M7)
- Owner review UX for evidence candidates (S2E-M8)
- Retrieval index with authority-aware ranking (S2E-M9)
- Tool/internet safety enforcement (S2E-M10)
- Contract fields for full `EvidenceCitation` sub-struct (optional future amend)

### What S2E-M4 should do next

**S2E-M4 — Memory Health and Self-Audit Plan:** define health checks for stale citations, orphan evidence candidates, missing provenance, open conflicts, superseded-but-current_truth rows, JSONL integrity, and store-boundary violations — **plan only, no auto-fix**.

---

## Appendix — Evidence Citations

| Claim | Evidence |
|-------|----------|
| S2E-M2 contracts | `core/contracts/v4/project_memory.py` |
| Memory OS lifecycle | `memory_organization.py` — `TeachingCandidate`, `MemoryRecord` |
| Low authority enforcement | `project_memory.py` — `LOW_AUTHORITY_SOURCES`, `_validate_truth_authority_rules` |
| Evidence index pattern | `core/services/v4/evidence_index.py` |
| S2E-M1 authority | `docs/audits/JARVIS_PROJECT_MEMORY_OS_ARCHITECTURE_AUDIT.md` §2, §8 |
| Roadmap S2E-M3 scope | `docs/master/JARVIS_MASTER_ROADMAP.md` §S2E-M3 |

---

*End of S2E-M3 design. No source or test files modified.*
