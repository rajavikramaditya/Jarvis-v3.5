# UAT Round 1 Fix Report

JARVIS v3.5 — Windows UTF-8 inspect output fix

**Date:** 2026-06-08  
**Scope:** CR-03 / CR-04 only (CLI JSON output serialization)

---

## Changed Files

| File | Change |
|------|--------|
| `core/services/runtime_cli.py` | Added `_serialize_cli_json()` and `_write_json_stdout()`; `--json` mode writes UTF-8 bytes to `sys.stdout.buffer` instead of `print(json.dumps(...))` |
| `tests/test_runtime_cli.py` | Added `test_cli_main_inspect_run_json_stdout_utf8_with_bom_content` (cp1252-wrapped stdout + BOM artifact content) |

---

## Root Cause

On Windows, default console encoding is often cp1252. `cli_main()` printed JSON via:

```python
print(json.dumps(result, ensure_ascii=False, ...))
```

`inspect-run --json` includes artifact evidence with raw file content. When `sample.txt` is written with UTF-8 BOM (`\ufeff`), Python's text-mode stdout encodes output as cp1252 and raises:

```text
UnicodeEncodeError: 'charmap' codec can't encode character '\ufeff'
```

Runtime persistence and `inspect_run_cli()` data assembly were already correct; only stdout emission failed.

---

## Tests Run

```text
python -m unittest tests.test_runtime_cli.RuntimeCliTests.test_cli_main_inspect_run_json_stdout_utf8_with_bom_content -v
python -m unittest discover -s tests -p "test_*.py"
```

**Result:** 1819 tests OK (1 skipped) — full discover pass after fix.

---

## Retest Results

Retested CR-03 and CR-04 with original BOM-bearing `sample.txt` (`Set-Content -Encoding utf8` / explicit `\ufeff`), default environment (no `PYTHONIOENCODING` override), via subprocess capture:

| Scenario | Exit | Result |
|----------|------|--------|
| **CR-03** `inspect-run --json` | 0 | `artifact_count=1`, `memory_count=1`, `reflection_count=1`; no stderr traceback |
| **CR-04** second `inspect-run --json` | 0 | Output identical to CR-03; `schema_version=2` |

BOM character preserved in valid UTF-8 JSON output (`\ufeff` present in stdout bytes).

---

## Commit

```text
uat-fix: windows utf8 inspect output
```

---

## Remaining UAT Issues

| ID | Status | Notes |
|----|--------|-------|
| **FL-02** | BLOCKED (Round 1) | Sandbox path-traversal CLI test not executed in automated Round 1; requires manual operator run in isolated temp dirs |
| **CR-03 / CR-04** | **FIXED** | No longer fail on Windows default console with BOM content |

**UAT classification after fix:** **B — UAT MOSTLY READY** (pending manual FL-02 only from Round 1 scope).

---

## Final Report

### Changed Files

- `core/services/runtime_cli.py`
- `tests/test_runtime_cli.py`
- `UAT_ROUND1_FIX_REPORT.md` (this file)

### Root Cause

Windows cp1252 stdout encoding when printing JSON containing UTF-8 BOM from artifact evidence.

### Tests Run

1819 OK, 1 skipped (full discover).

### Retest Results

CR-03 PASS, CR-04 PASS (BOM sample, default console).

### Commit

`uat-fix: windows utf8 inspect output`

### Remaining UAT Issues

FL-02 manual sandbox traversal test only.
