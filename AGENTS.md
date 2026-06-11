# AGENTS.md

## JARVIS Agent Rules

1. Never assume repository state from memory.
2. Current reality comes from repository evidence and `PROJECT_STATUS.md`.
3. Long-term architecture comes from `docs/master/JARVIS_MASTER_BLUEPRINT.md`.
4. Current work order comes from `docs/master/JARVIS_MASTER_ROADMAP.md`.
5. Routine coding agents should read only `PROJECT_STATUS.md`, this file, and the active checkpoint section of the master roadmap.
6. Read the master blueprint only when changing architecture boundaries or when the roadmap explicitly says so.
7. Older architecture/v4/v5/audit/certification docs are historical evidence unless the master roadmap explicitly marks them active for a checkpoint.
8. Do not create new files unless the active checkpoint lists the exact filename.
9. If a needed new file is not listed, stop and report `ROADMAP_BLOCKED_NEW_FILE_NOT_AUTHORIZED`.
10. Do not create new blueprint, roadmap, execution-order, audit, certification, or planning documents.
11. Preserve the certified v3.5 kernel: runtime lifecycle, event log, approvals, verification, memory base, replay gate, and controlled autonomy.
12. Python code may contain mechanisms, contracts, loaders, validators, policies, adapters, scoring, and renderers.
13. Python code must not contain owner-facing assistant knowledge as fixed truth.
14. Response composer must render supplied facts/evidence/state/provider output/limitations only.
15. Provider/LLM may teach or interpret; it must not own memory, project truth, policy, approval, or execution.
16. Deterministic fallback is degraded routing only; it must not be certified as owner-ready intelligence.
17. Risky execution must remain approval-gated and verification-backed.
18. Do not claim checkpoint complete, tests passing, owner acceptance, or release readiness without evidence.
19. Every checkpoint must update `PROJECT_STATUS.md` with files changed, tests run, pass/fail result, blockers, and next checkpoint.
20. Every checkpoint report must include `OWNER_VISIBLE_PROOF`, even for docs-only/backend-only work.
21. Every Python-editing checkpoint must include anti-hardcode review for changed owner-facing intelligence/response/routing files.
22. Every new durable Learning Brain record must include `schema_version` and provenance.
23. If documentation and repository evidence disagree, report the conflict before changing code.
24. If uncertain, say `UNKNOWN` and ask for evidence.
