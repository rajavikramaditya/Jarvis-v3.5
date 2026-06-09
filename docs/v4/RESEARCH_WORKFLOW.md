# JARVIS v4 — Research Workflow (Phase 11)

## Purpose

Phase 11 adds a grounded research workflow for v4 goals. Research output must be evidence-backed; model-only answers are not treated as sourced completion for current or changeable facts.

## Evidence requirement

- Research goals flow: interpret → scope → subquestions → retrieve → compare → conflict detect → synthesize → cite → uncertainty → recommend.
- Default offline path uses deterministic static fixtures (`StaticResearchEvidenceSource`).
- If no evidence source is configured, or current facts cannot be retrieved, status is `insufficient_evidence`.

## Citation / provenance

Each evidence item preserves structured provenance:

- `source_id`, `title`, `url_or_path`, `retrieved_at`, `claim_supported`

Citations are internal structured references in Phase 11 (no invented IDs).

## Insufficient evidence

When retrieval is missing or stale current facts are required without a fresh source:

- status: `insufficient_evidence`
- no synthesis as if sourced
- recommendation explains what evidence is missing
- next action: configure research source or run approved retrieval

## Conflict handling

When sources disagree:

- status: `conflicting_evidence`
- `conflict_detected: true`
- conflict summary and conflicting claims preserved
- uncertainty raised; cautious recommendation

## Current limitation

No unrestricted live web retrieval in the default Phase 11 path. Optional configured adapters must remain stdlib-only, safe, and testable offline.

## CLI

```bash
python main.py v4 "Research karke batao best model provider strategy kya hogi."
python main.py v4 "Aaj ka best cheapest AI provider kaun sa hai?"
python main.py v4 "Python list kya hoti hai?"
```

Research summary is appended after the standard v4 bridge response. Internal packets remain hidden in normal mode.
