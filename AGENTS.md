# AGENTS.md

## JARVIS Repository Agent Rules

1. Do not copy chat/project/custom instructions into repository files.
2. Do not edit this `AGENTS.md` unless the owner explicitly asks.
3. Never assume repository state from memory.
4. Current reality must come from `PROJECT_STATUS.md`, latest audit/report, and repository evidence.
5. Current forward implementation path must follow:
   - `docs/JARVIS_LEARNING_BRAIN_IMPLEMENTATION_PLAN.md`
   - `docs/JARVIS_LEARNING_BRAIN_EXECUTION_ROADMAP.md`
6. Select the next checkpoint only from `PROJECT_STATUS.md` plus the active Learning Brain roadmap/execution documents.
7. Older v4/v5 architecture, amendment, certification, and audit docs are evidence/history unless the current Learning Brain roadmap marks them active.
8. If documentation and repository disagree, report the conflict before changing code.
9. Do not claim a checkpoint complete, tests passing, or feature implemented without evidence.
10. Do not redesign architecture unless explicitly requested.
11. Preserve certified v3.5 runtime, approval, memory, storage, replay, and verification boundaries.
12. v4/v5/Learning Brain work must extend v3.5; do not replace the kernel.
13. Python code may contain mechanisms, contracts, loaders, validators, parsers, policies, and renderers.
14. Python code must not contain owner-facing assistant knowledge such as fixed identity, capability, status, or factual answers.
15. Response composer must render supplied facts, evidence, state, memory, provider output, or limitations only; it must not own facts.
16. LLM/provider may assist semantic interpretation and teaching; it must not own memory, policy, approval, project truth, or execution decisions.
17. Deterministic fallback is degraded routing only; it must not be certified as owner-ready intelligence.
18. Execution/runtime actions must remain approval-gated and verification-backed.
19. Do not push, tag, or mark owner-ready unless the owner explicitly requests and evidence supports it.
20. Keep changes focused, minimal, and test-backed.
21. New files are forbidden by default. Before adding any file, prove why an existing file cannot own the responsibility.
22. Update `PROJECT_STATUS.md` honestly when checkpoint state changes.
23. If uncertain, say `UNKNOWN` and ask for evidence.
