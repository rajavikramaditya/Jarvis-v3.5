# AGENTS.md

## Purpose

This file defines how coding agents must work inside this repository.

---

## Source of Truth

Always read first:

1. `PROJECT_STATUS.md`
2. `AGENTS.md`

Then read the active execution-order document named in `PROJECT_STATUS.md`.

For current v4 work:

* `docs/v4/V4_EXECUTION_ORDER.md`

Read architecture docs only when the active checkpoint needs them.

---

## Work Rules

* Determine the active checkpoint from `PROJECT_STATUS.md`.
* Verify it against the active execution-order document.
* Work only on that checkpoint.
* Do not skip checkpoints.
* Do not reorder checkpoints.
* Do not expand scope.
* If docs and repository evidence conflict, report the conflict.

---

## v3.5 Freeze Rule

JARVIS v3.5.0 is frozen and certified.

Do not change certified v3.5 runtime behavior unless explicitly instructed.

v4 must extend v3.5, not replace it.

---

## Implementation Rules

* Prefer small focused changes.
* Preserve architecture boundaries.
* No broad rewrites.
* No fake success.
* No hardcoded chatbot shortcuts.
* No provider/API work before the execution order allows it.

---

## Testing Rules

Run focused tests for changed areas.

Run the full suite for:

* contract changes
* integration changes
* phase completion
* explicit user request

If tests are skipped, explain why.

---

## Status Rule

Update `PROJECT_STATUS.md` only after verified progress.

Do not update status for plans, discussions, or unverified work.

---

## Delivery Format

Report:

* Changed Files
* Summary
* Tests Run
* Failures
* Commit
* Next Recommended Action

Never claim completion without evidence.
