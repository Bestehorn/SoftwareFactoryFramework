# Test-architect lane — design iteration 01 (issue #181)

### T1 — The AC-1.1 oracle is the function under test
Severity: B
Location: design.md § Correctness Properties AC-1.1
Defect: The written entries are compared with `registration_block(interpreter=name, no_commit=True)`. That is the same function `local_registration` writes from and `local_registration_check` judges against, so a no-commit block that drops an event, a matcher or a timeout still passes the unit row, `--check` and the E2E, which inspects PreToolUse only.
Material-because: AC-1.1 ("one entry per event `hooks.py registration` prints"): no test fails when any event other than PreToolUse is missing or differs.
Proposed-edit: First AC-1.1 bullet: "for each answer, the no-commit block equals the shared block `registration_block()` with each hook's `command` set to the answer and `--no-commit` appended to its `args` (an `_as_no_commit` helper beside `_as_per_host`, asserted as `test_the_per_host_block_differs_only_by_command_and_marker` asserts the per-host block), and the written entries equal that derived block".

### T2 — On one fixture, the AC-1.1 "launcher views" assertion contradicts the UB-2 assertion
Severity: B
Location: design.md § Correctness Properties AC-1.1, UB-2
Defect: Starting from `_local_settings_before`, PreToolUse keeps the pasted unmarked shared copy, which the UB-2 bullet requires to survive. Its launcher views (D3: `_is_launcher_hook`) are therefore two, and "one per event" cannot hold. Reading the bullet as no-commit views only drops the check that the per-host record was removed (D2 step 2).
Material-because: AC-1.1, UB-2: written as specified, the test is red against the design. Read the permissive way, D2's removal goes untested.
Proposed-edit: "from an absent file, the file's `hooks` object equals the derived block (T1); from `_local_settings_before` plus a per-host record, the written file equals that content without its per-host hooks and with the derived block's entry appended to each event (the `written == expected` oracle of `_check_writes_then_removes`)".

### T3 — The plan asserts that every Local row names the file and the command, but D3's error row does not
Severity: B
Location: design.md § Correctness Properties AC-4.1; § D3 row "Local, no interpreter or library"
Defect: The test runs "every Local row ... for both answers" and asserts that each report holds `str(lib.local_settings_file(project))` and `registration --local --no-commit`. D3 gives that row exit 2 with only the resolver's or the library's error, and the row has no answer to fix.
Material-because: AC-4.1: as written the test is red against the design for this row. Dropping the row instead leaves the local judgement's exit 2 with no interpreter or no library untested.
Proposed-edit: "each report of the Local drift, Nothing registers and Local file broken rows holds ...; with `.claude/settings.json` absent, the 'Local, no interpreter or library' row exits 2 with `NOT_FOUND` in the report under `_raising`, and with `LIB_ERROR_TEXT` with `hooks.lib` set to `None`". The spec lane may judge whether AC-4.1 needs the same carve-out.

### T4 — UB-1's unparseable-settings.json clause has no test through the new routing
Severity: B
Location: design.md § Correctness Properties UB-1; § D3 `_shared_file_registers`; § D4
Defect: The only broken-file row, `test_registration_check_tolerates_the_projects_own_hooks`, calls `registration_check` directly, which D3 leaves unchanged. If `_shared_file_registers` returned `False` there, `--check` would still exit 2, but `selftest` would lose its WARN and FAIL `LABEL_HOOKS_START`, and no listed test would fail.
Material-because: UB-1 ("or is a file that does not parse as a JSON object ... `selftest` SHALL CONTINUE TO report today's lines").
Proposed-edit: Add to `test_the_selftest_lines_follow_the_file_that_registers` and `test_the_check_judges_the_full_local_registration` the cases `.claude/settings.json` = `{not json` and `[]`: `_registration_line` WARNs naming `settings.json`, `_hooks_start_line` reports as today (PASS for `python`), and `_main(CHECK_ARGV)` exits 2 with a report naming `settings.json` and not `--no-commit`.

### T5 — No UB-2 case covers a project hook ending with `--no-commit` but holding no launcher
Severity: B
Location: design.md § Correctness Properties UB-2; § D1 `_is_no_commit_hook`
Defect: `_local_settings_before` holds a non-launcher lookalike for `--per-host` only. If `_is_no_commit_hook` omitted its launcher test, every recording would delete a project's own `... --no-commit` hook and `_doubled_half` would count it, and no listed test would fail.
Material-because: UB-2 ("keep every ... hook ... it did not write").
Proposed-edit: Append to the UB-2 bullet: "and a project hook whose `args` end with `NO_COMMIT_MARKER` but hold no launcher (added to `_local_settings_before` beside the `MARKER` one) survives both forms, and with the shared block pasted, `--check` for the answer `python` exits 0".

### C findings (non-gating; restate only)
- T6 (C) — E2E step 3: launcher hooks are counted and spawned for PreToolUse only; AC-3.1 says "each event". Count every event key `registration` prints.
- T7 (C) — E2E step 4: name its PATH (python-only, the last recording's). On the python3 PATH, Linux `--check` in `linked` is "Local drift".
- T8 (C) — AC-4.1 unit: the patched `local_settings_file` must return a path outside `<project>/.claude/`, else it equals the default and cannot fail.
- T9 (C) — AC-3.2: `registration --local` is a substring of the `--no-commit` remedy, and for `python3` per-host drift alone meets the oracle. Assert the doubled report's own text.
- T10 (C) — § Residuals: CI's Windows runner (`installer-e2e`) runs only `test/e2e_installer`. CI also never launches step 3's `python` entry through a Windows `python.exe`. Name both gaps and why: `.github/workflows/` changes only by promotion.
- T11 (C) — AC-2.1: add exit 0 on a file that also holds `env`, `permissions` and non-launcher project hooks (`_local_settings_before` minus its pasted copy).
- T12 (C) — § D3 "Local drift": "a pasted copy beside the full form" is AC-3.1's case, not AC-4.1's. Its remedy `--no-commit` keeps the copy (UB-2), so the remedy does not clear the drift (design lane).

## Coverage

| Criterion | Test(s) | Fails today | Status |
|---|---|---|---|
| AC-1.1 | `test_the_no_commit_registration_records_the_full_form`; E2E 3 | yes: no `no_commit`/`full`; no `--no-commit` hook | GAP (T1, T2) |
| AC-1.2 | E2E 3 (`git status`, `_file_list`) | guard: fails on any other write | COVERED |
| AC-2.1 | `test_the_check_judges_the_full_local_registration`; E2E 3 | yes: absent settings.json exits 2 | COVERED (T11) |
| AC-2.2 | `test_the_selftest_lines_follow_the_file_that_registers`; E2E 3 | yes: `_registration_line` WARNs | COVERED |
| AC-3.1 | E2E 3 | yes: no `--no-commit` hook to spawn | COVERED (T6) |
| AC-3.2 | `test_the_check_reports_a_registration_in_both_files` | yes, for the answer `python` | COVERED (T9) |
| AC-4.1 | `test_the_check_judges_the_full_local_registration`; E2E 2, 4 | yes: no `--no-commit` in report | COVERED (T3) |
| AC-4.2 | `test_the_selftest_lines_follow_the_file_that_registers`; E2E 2 | yes: a `python` host PASSes | COVERED |
| UB-1 | unchanged rows; changed `test_the_selftest_judges_the_per_host_record` | guard | GAP (T4) |
| UB-2 | `test_local_registration_writes_removes_and_preserves`; preserving half | guard | GAP (T5) |

Example tests throughout is the right kind: no criterion ranges over an input domain. The E2E spawns the installed copy's entries in exec form on restricted PATHs, with no human step, in `verify (tests)`. The changed-row list is complete: no other suite runs `hooks.py selftest` or `--check` on an installed project.

COVERED 7, GAP 3. NOT-READY.

NOT-CLEAN (0 A, 5 B)
