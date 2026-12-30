# Test-architect lane — design iteration 02 (issue #181), delta 91404bb..b840624

| Iteration-01 finding | Resolved? | Evidence |
|---|---|---|
| T1 (B) | yes | Correctness Properties AC-1.1, first bullet: the block is derived from `registration_block()` through `_as_no_commit`. The second bullet compares the file's `hooks` object with that derived block, so a dropped event or field fails. |
| T2 (B) | yes | AC-1.1, second bullet: an absent-file oracle and the whole-file `written == expected` oracle from `_local_settings_before`. The "one launcher view per event" claim is gone, so UB-2's surviving pasted copy no longer contradicts it. |
| T3 (B) | yes | AC-4.1 limits the file-and-command assertion to the Local drift, Nothing registers and Local file broken rows. The D3 row splits (DL-010). "Local, no interpreter" asserts `NOT_FOUND`, the file and the command. "Local, no library" asserts `LIB_ERROR_TEXT`. Both match the table. |
| T4 (B) | yes | The UB-1 bullet and both test-row lists add `{not json` and `[]`. A `_shared_file_registers` returning `False` there fails the WARN, the PASS and the "not `--no-commit`" assertions. |
| T5 (B) | yes | UB-2 bullet: a non-launcher `NO_COMMIT_MARKER` hook is added to `_local_settings_before`, and the committed `--check` for `python` exits 0. Because `_check_writes_then_removes` shares that fixture, plain `--local` is guarded too. |
| T6 (C) | yes | E2E step 3 counts every event key `registration` prints. |
| T7 (C) | yes | E2E step 4: "on the python-only PATH (the last recording's)". |
| T8 (C) | yes | The patched `local_settings_file` returns a path outside `<project>/.claude/`. |
| T9 (C) | yes | AC-3.2 asserts `_doubled_half`'s own remedy, removing the framework entries from `.claude/settings.json`. |
| T10 (C) | yes | Residuals, third bullet, names both Windows CI gaps and the promotion reason. |
| T11 (C) | yes | AC-2.1 adds exit 0 beside `_local_settings_before` without its pasted copy. |
| T12 (C) | yes | D3 row "Local drift (AC-3.1, AC-4.1)", the removal-by-hand line, and the AC-3.1 unit row. |

### T13 — The dispatcher-path half of the restated framework-entry test has no case through `_shared_file_registers`
Severity: B
Location: requirements.md § Glossary "Framework entry"; design.md § D3 `_shared_file_registers`; § Correctness Properties UB-1
Defect: The delta (X1) defines a framework entry as a hook whose `args` hold `LAUNCHER` or whose `command` or `args` name `.claude/hooks/hooks.py` (with `/` or `\`). Every `.claude/settings.json` fixture that reaches `_shared_file_registers` holds either the launcher (the pasted block) or no framework entry (`project_guard.py`, `format_hooks.py`). An older dispatcher-path form appears in none of them, and `hooks.py` supports that form (`_is_framework_entry`: "or an older `hooks.py` form"; `_launch_fields`: "an older command form"). So an implementation that tests only `LAUNCHER` passes every listed row. A checkout holding an older form would then be judged as Nothing registers: `--check` exits 2 naming `--no-commit` (today it exits 1 naming the older form), and `selftest` drops its WARN and FAILs `LABEL_HOOKS_START`.
Material-because: UB-1 ("WHILE `.claude/settings.json` holds a framework entry ... SHALL CONTINUE TO judge ... with today's exit codes, and `selftest` SHALL CONTINUE TO report today's lines"): no test fails when this branch of the predicate is dropped.
Proposed-edit: Append to the UB-1 bullet: "With `.claude/settings.json` holding only an older dispatcher-path PreToolUse entry, once as `command` `python .claude/hooks/hooks.py pre-tool-use` and once as `command` `python` with `args` `[".claude\\hooks\\hooks.py", "pre-tool-use"]`, `_registration_line` WARNs and `_main(CHECK_ARGV)` exits 1. Each report holds `an older command form` and not `--no-commit`." Add "an older dispatcher-path entry (both spellings)" to the case lists of `test_the_check_judges_the_full_local_registration` and `test_the_selftest_lines_follow_the_file_that_registers`.

### C findings (non-gating; restate only)
- T14 (C) — design.md § D3 "Local" bullet still reads "A resolver error → 2, carrying its message". Restate it to match the table row the delta split (DL-010): "A resolver error → 2, carrying its message, the local file and the `--no-commit` command spelled `<hook interpreter>`." Otherwise the bullet and the AC-4.1 assertion describe different reports.

## Coverage

| Criterion | Tests | Fails today | Status |
|---|---|---|---|
| AC-1.1 | `test_the_no_commit_registration_records_the_full_form` (derived `_as_no_commit` block, whole-file oracle, `_WriteSpy`); E2E 3 | yes: no `no_commit`/`full`; today `--no-commit` writes only the per-host record | COVERED |
| AC-1.2 | E2E 3 (`git status --untracked-files=no`, `_file_list` without `__pycache__`) | guard: fails on any other write | COVERED |
| AC-2.1 | `test_the_check_judges_the_full_local_registration` (absent, `project_guard.py`, `format_hooks.py`, beside `_local_settings_before`); E2E 3 | yes: an absent `settings.json` exits 2 | COVERED |
| AC-2.2 | `test_the_selftest_lines_follow_the_file_that_registers`; E2E 3 | yes: `_registration_line` WARNs | COVERED |
| AC-3.1 | E2E 3 (every event key, one blocking PreToolUse spawn, both PATHs); unit: pasted copy beside the full form is Local drift | yes: no `--no-commit` hook to count or spawn | COVERED |
| AC-3.2 | `test_the_check_reports_a_registration_in_both_files`; selftest Both case | yes: `python` exits 0 today; neither answer reports the `settings.json` remedy; `_registration_line` PASSes | COVERED |
| AC-4.1 | `test_the_check_judges_the_full_local_registration` (three rows plus the no-interpreter and no-library rows, patched path); E2E 2, 4 | yes: no `--no-commit` in any report | COVERED |
| AC-4.2 | `test_the_selftest_lines_follow_the_file_that_registers` (absent, `format_hooks.py`; both answers); E2E 2 | yes: a `python` host PASSes | COVERED |
| UB-1 | unchanged rows; changed `test_the_selftest_judges_the_per_host_record`; `{not json`, `[]`; selftest committed case | guard | GAP (T13) |
| UB-2 | `test_local_registration_writes_removes_and_preserves` (fixture now holds the `--no-commit` lookalike); preserving half; committed `--check` exit 0 | guard | COVERED |

Example tests remain the right kind: no criterion ranges over an input domain. The `format_hooks.py` cases guard X1's narrowing: an `_is_framework_entry`-based `_shared_file_registers` fails AC-4.1 and AC-4.2. T13 guards the other direction, a predicate narrowed too far.

COVERED 9, GAP 1. NOT-READY.

NOT-CLEAN (0 A, 1 B)
