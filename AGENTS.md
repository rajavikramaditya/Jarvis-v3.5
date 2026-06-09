# AGENTS.md

## Purpose

Build JARVIS as a local-first modular assistant kernel, not a chatbot.

Lifecycle:

goal → run → plan → task → action → verification → artifact → reflection

---

## Read Order

Always read:

1. PROJECT_STATUS.md
2. ARCHITECTURE_EXECUTION_ORDER.md

Read only when required:

* `docs/architecture/ARCHITECTURE_BLUEPRINT.md`
* `docs/architecture/IMPLEMENTATION_BLUEPRINT.md`

Do not reload large documents unnecessarily.

---

## Execution Rules

* Determine the active checkpoint from PROJECT_STATUS.md.
* Verify checkpoint order from ARCHITECTURE_EXECUTION_ORDER.md.
* Work only on the active checkpoint.
* Do not skip checkpoints.
* Do not reorder checkpoints.
* Do not expand project scope.
* If repository reality conflicts with documentation, report the conflict.

---

## Implementation Rules

* Preserve architecture boundaries.
* Prefer small focused changes.
* No broad rewrites.
* No fake success.
* No hardcoded chatbot behavior.
* No regex-heavy quick fixes.
* Report uncertainty instead of guessing.

---

## Testing Rules

Default:

* Run focused tests for changed files.
* Run directly affected tests.

Run full suite only for:

* contract changes
* major integration checkpoints
* phase completion
* explicit user request

If full suite is skipped, report why.

---

## PROJECT_STATUS Rule

Update PROJECT_STATUS.md only after verified checkpoint progress.

Do not update status for:

* discussions
* audits
* plans
* unverified work

---

## Delivery Format

Report:

* Changed Files
* Summary
* Tests Run
* Failures
* Next Recommended Action

Never claim completion without evidence.

---

## Final Rule

PROJECT_STATUS.md defines current reality.

ARCHITECTURE_EXECUTION_ORDER.md defines what comes next.

Do not replace evidence with assumptions.
