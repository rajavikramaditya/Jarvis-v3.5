# JARVIS v4 — Learning and Correction Integration (Phase 13)

## Purpose

Phase 13 connects v4 outcomes and user corrections to the existing v3.5 procedural memory foundation through a bounded adapter. Learning is inspectable, approval-bounded, and does not replace repository evidence.

## Correction behavior

User corrections are classified (for example project/process corrections) and stored as correction candidates through `MemoryService` when approved.

Repository evidence wins over memory. Corrections do not blindly overwrite `PROJECT_STATUS.md`.

## Failure lesson behavior

Failed runs or failure descriptions can produce:

- failure lesson records
- replay case candidates when useful

Failed verification is never stored as success.

## Skill candidate behavior

Repeated workflow patterns can produce archived skill candidates pending eval/approval. Nothing is auto-promoted to an active skill.

## Approval / safety rules

- low-value noise is skipped
- unsafe instructions are rejected
- sensitive content requires approval
- external prompt-injection style content is not stored as instruction
- storage requires `--learn-approve` and a memory path for CLI persistence

## Current limitation

No autonomous self-improvement, no v4 certification, and no unrestricted long-term memory writes.

## Example commands

```bash
python main.py v4 "Correction: next checkpoint is Phase 13, not Phase 12."
python scripts/v4_learning_demo.py "Correction: next checkpoint is Phase 13, not Phase 12."
python scripts/v4_learning_demo.py "Correction: next checkpoint is Phase 13, not Phase 12." --learn-approve
```
