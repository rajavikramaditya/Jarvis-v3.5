# JARVIS v4 — Coding Workflow (Phase 12)

## Purpose

Phase 12 adds a safe, evidence-first coding workflow for v4 goals. JARVIS inspects project rules and repository evidence before proposing any code change.

## Inspect-only behavior

Default coding goals produce an inspect-only plan:

- reads `PROJECT_STATUS.md`, `AGENTS.md`, and `docs/v4/V4_EXECUTION_ORDER.md`
- proposes minimal steps
- does not modify files

## Approval boundary

File modifications require explicit approval:

```bash
python main.py v4 "Fix small issue in sample.py" --approve --base-dir <dir>
```

Without `--approve`, status remains `inspect_only` or `approval_required`.

Phase 12 only applies whitelisted minimal fixes (marker-based) when approval and target evidence are present.

## Verification / test evidence rule

Coding workflow reports:

- `tests_to_run`
- `tests_run`
- `test_results`
- `verification_status`

Failed verification returns `verification_failed` honestly. PROJECT_STATUS must not be treated as complete for the coding task when tests fail.

## Current limitation

- No broad rewrites or architecture redesign
- No unrestricted auto-editing
- No v3.5 runtime bypass
- Approved edits limited to whitelisted minimal fix markers in Phase 12

## Example CLI commands

```bash
python main.py v4 "Code me issue dhundo aur fix proposal do."
python main.py v4 "Fix this small bug, but ask before changing files."
python main.py v4 "Fix small issue in sample.py" --approve --base-dir .
python main.py v4 "Python list kya hoti hai?"
```
