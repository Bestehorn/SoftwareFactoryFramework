# Test-architect lane — design iteration 03 (issue #181), delta b840624..df87b58

| Iteration-02 finding | Resolved? | Evidence |
|---|---|---|
| T13 (B) | yes | Correctness Properties UB-1 now has both older dispatcher-path spellings: `command` `python .claude/hooks/hooks.py pre-tool-use`, and `command` `python` with `args` `[".claude\\hooks\\hooks.py", "pre-tool-use"]`. The bullet assigns them to `test_the_check_judges_the_full_local_registration` and `test_the_selftest_lines_follow_the_file_that_registers`. Traced against `hooks.py`: `_is_framework_entry` selects both, because `"hooks.py" in text`. `_launch_fields` then yields `launch` `"an older command form"` against the expected `"the launcher"`, so `registration_check` returns 1 and its report holds `an older command form`, and `_registration_line` WARNs carrying that report. Suppose a `_shared_file_registers` tested only `LAUNCHER`. Each case would then reach the Local rows: `--check` exits 2 naming `--no-commit`, and `_registration_line` adds no line (D4). Both oracles fail, and each spelling guards its own separator. The `format_hooks.py` cases still guard the opposite direction, a test that is too wide. D3 now names the predicate `_is_dispatcher_entry` and spells it as the Glossary's framework entry. |
| T14 (C) | yes | D3 "Local" bullet: "A resolver error → 2, carrying its message, the local settings file and `<hook interpreter> .claude/hooks/hooks.py registration --local --no-commit` (DL-010)". This matches the "Local, no interpreter" table row and the AC-4.1 assertion (`NOT_FOUND`, the local file, `registration --local --no-commit`). |

I checked the other parts of the delta and found no defect.

- Operability now says "2 where `.claude/settings.json` holds no framework entry and nothing registers (today 1)". Today `_is_framework_entry` selects the `format_hooks.py` entry, and a `{}` or project-hook-only file has no framework entry for any event, so `registration_check` returns 1 in each case. The claim is correct for each variant the tests enumerate. The absent case keeps its own clause.
- D5 restates both sentences of `prompts/setup-claude.txt` Part 12.1. No test pins either sentence: a Grep for both phrases outside the spec finds only `prompts/setup-claude.txt`, so no existing test breaks.
- The "earlier `LAUNCHER` text" sentence describes the narrower predicate. That checkout holds no Glossary framework entry, so it falls outside UB-1. The Operability "no framework entry" clause already lists the verdict change, so no criterion is left without a test.
- DL-011 and DL-012 change no oracle.

### T15 — The "New rows" case lists omit the older dispatcher-path cases that UB-1 assigns to them
Severity: C
Location: design.md § Testing Strategy "New rows" (`test_the_check_judges_the_full_local_registration`, `test_the_selftest_lines_follow_the_file_that_registers`)
Defect: Correctness Properties UB-1 makes both older dispatcher-path spellings cases of these two tests, but their "New rows" entries do not list them. The `--check` row still reads "on every Local row of the D3 table", and these cases are Committed rows. An author who works from the row list alone would leave them out.
Material-because: clarification only. The obligation is already stated in § Correctness Properties UB-1, so no criterion goes untested.
Proposed-edit: Append to the `test_the_check_judges_the_full_local_registration` row "and with `.claude/settings.json` holding only an older dispatcher-path entry, in both spellings of § Correctness Properties UB-1 (exit 1)". In the `test_the_selftest_lines_follow_the_file_that_registers` row, add "an older dispatcher-path entry (both spellings)" after "a committed project".

## Coverage

| Criterion | Tests | Fails today | Status |
|---|---|---|---|
| AC-1.1 | `test_the_no_commit_registration_records_the_full_form` (derived `_as_no_commit` block, whole-file oracle, `_WriteSpy`); E2E 3 | yes: today `--no-commit` writes only the per-host record | COVERED |
| AC-1.2 | E2E 3 (`git status --untracked-files=no`, `_file_list` without `__pycache__`) | guard: fails on any other write | COVERED |
| AC-2.1 | `test_the_check_judges_the_full_local_registration` (absent, `project_guard.py`, `format_hooks.py`, beside `_local_settings_before`); E2E 3 | yes: an absent `settings.json` exits 2 | COVERED |
| AC-2.2 | `test_the_selftest_lines_follow_the_file_that_registers`; E2E 3 | yes: `_registration_line` WARNs | COVERED |
| AC-3.1 | E2E 3 (every event key, one blocking PreToolUse spawn, both PATHs); unit: a pasted copy beside the full form is Local drift | yes: no `--no-commit` hook to count or spawn | COVERED |
| AC-3.2 | `test_the_check_reports_a_registration_in_both_files`; selftest Both case | yes: `python` exits 0 today, and `_registration_line` PASSes | COVERED |
| AC-4.1 | `test_the_check_judges_the_full_local_registration` (three rows, plus the no-interpreter and no-library rows, patched path); E2E 2, 4 | yes: no `--no-commit` in any report | COVERED |
| AC-4.2 | `test_the_selftest_lines_follow_the_file_that_registers` (absent, `format_hooks.py`; both answers); E2E 2 | yes: a `python` host PASSes | COVERED |
| UB-1 | unchanged rows; changed `test_the_selftest_judges_the_per_host_record`; `{not json`, `[]`; selftest committed case; both older dispatcher-path spellings (exit 1, `an older command form`, not `--no-commit`) | guard: fails for a predicate that is too narrow or too wide | COVERED |
| UB-2 | `test_local_registration_writes_removes_and_preserves` (the fixture holds the `--no-commit` lookalike); the preserving half; committed `--check` exit 0 | guard | COVERED |

Example tests are still the right kind, because no criterion ranges over an input domain. COVERED 10, GAP 0. TEST-READY.

CLEAN
