# Test architect — design review, iteration 02 (delta, issue #229)

## Delta

- iteration-01 A1 / R1: FIXED. "Outside Windows it makes no venv: in a new directory, `python3` is a new symlink to
  `Path(sys.executable).resolve()` and `python` a new executable `#!/bin/sh` script that exits 1". The hooks start
  their tools from `<root>/venv/bin/<tool>` (`test/git_hook_stubs.py` module docstring), not through the hook's
  interpreter, so the base interpreter the symlink reaches runs the AC-2.1 and AC-5.1 rows.
- iteration-01 B1 / R7: FIXED. The AC-1.1 row runs "the committed command line and the no-commit command line given
  `--hook-source` ... and `enable`" and reads `--get-all`. P2 asserts "that same read" through `main` in each mode and
  through `enable`.
- iteration-01 C1: applied (`test_the_one_candidate_path_runs_only_python3`). C2: applied ("one reason `<name>: <did>`
  per candidate").
- R5, AC-4.2 rows: FIXED. "A planted `config.lock` fails the write with git's error and leaves the config bytes
  unchanged and no copy." The kept rows `test_a_failed_write_fails_the_setup_step_with_gits_error` and
  `test_session_start_reports_a_write_git_refuses_and_changes_nothing` still pass under C3 step 3.
- R4: FIXED. The `[remote "origin"]` case expects `remote.*.url` and `remote.*.fetch`, so it fails when a subsection
  is printed.
- R2: covered. The AC-4.2 rows' byte assertions fail on the local Windows run, and AC-5.2's snapshot assertion fails on
  `windows-latest`, when `O_BINARY` is missing.
- R6: the text is FIXED, but its row is NOT FIXED (B1).
- AC-3.2/AC-3.3 narrowing: still tested. The narrowed rows check their own precondition. A hooks-path failure skips
  `_reselect`, so no `SESSION_COMMAND_SET` is printed, and a repair writes the config file, so the "config bytes
  unchanged" check fails. The repaired branch of "does not fail" is covered by the gate row
  `test_the_gate_hands_on_both_lines_of_the_setup_child`.

### B1 — `test_both_path_lookups_agree` cannot fail for a copy that drops the working-directory, relative-entry or `.cmd` rule
Severity: B
Location: design.md § Testing Strategy "C2's copies"; § C2 `find_command`
Defect: The row compares only the members of `HOOK_COMMANDS`, which are `python` and `python3`
(`hooklib.HOOK_INTERPRETERS`). The layout it borrows, `test/test_git_hooks.py` `LOOKUP_FILES`, holds `python.exe` only
in the absolute entry and `python3.exe` nowhere. So a `find_command(windows=True)` that searches the working directory
or a relative entry, or that accepts `<name>.cmd`, gives the same answers as `path_lookup`. The AC-1.2 row
`test_find_command_searches_absolute_path_entries_only` names no working-directory case, and every other row replaces
`lookup_command`, so no row fails either.
Material-because: security. A probe that searches the working directory starts a `python.exe` planted at the work
tree's top at session start, which § Security Considerations "What the probe starts" excludes. Also
unmaintainable-by-rule `design-principles.md`: the row accepted for R6 does not hold the copy to its source's answers.
Proposed-edit: replace "give the same answer for each member of `HOOK_COMMANDS`." with "give the same answer, from
that row's working directory, for each member of `HOOK_COMMANDS` and for `sh`, `only-cmd`, `only-relative` and
`only-cwd`, the names that row finds only in the absolute entry or nowhere."

### C1 — The mode and lock clauses added by R3 and S-C3 have no oracle
Severity: C
Location: design.md § Testing Strategy, AC-4.2
Defect: The AC-4.2 rows assert bytes only. A `_restore` without the `os.chmod` of step 2 leaves the file at `0o600`
where git left the umask's mode, and a `_restore` that removes a lock it could not take still names the copy. Both pass
every row.
Proposed-edit: append to the `test_a_damaging_write_is_restored_and_fails` sentence: "Outside Windows it also asserts
that the restored config file's `stat.S_IMODE` is the one it had before the write." Replace "the damage also plants
`config.lock`." with "the damage also plants `config.lock`, which still exists afterwards."

### D1 — "that directory" on Windows
Severity: D
Location: design.md § Testing Strategy "The PATH with one working candidate"
Defect: On Windows "that directory" can be read as the venv rather than its `Scripts/`. (If it is misread,
`test_the_one_candidate_path_runs_only_python3` fails.)
Proposed-edit: "It returns a `PATH` value: that directory (on Windows the venv's `Scripts/`), then ...".

No finding on: the restated AC-1.1 row and P2 read-back; the R5 planted-lock row; the `remote.*` masking row; the
AC-3.1 install row; the pins this change restates; the exact-output rows, which write the record first.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_the_command_line_replaces_an_earlier_record` over committed `main`, no-commit `main`, `enable`; P2 read-back; AC-5.1 | COVERED |
| AC-1.2 | P2 over the eight `probe` outcomes; `test_find_command_searches_absolute_path_entries_only`; `test_run_probe_reports_this_interpreter` | COVERED |
| AC-1.3 | `COMMAND_CASES`, no-commit command-line rows expect `LINE_COMMAND` | COVERED |
| AC-2.1 | `test_the_hooks_start_with_the_recorded_command` + no-record control; `test_the_one_candidate_path_runs_only_python3`; `test_the_first_two_lines_are_the_header` | COVERED |
| AC-2.2 | `test_selecting_and_recording_change_no_tracked_file` | COVERED |
| AC-3.1 | `test_no_working_candidate_fails_before_any_write`; `test_install_fails_where_no_candidate_works`; P2 | COVERED |
| AC-3.2 | in-process `session_start` (three record states); `test_the_gate_hands_on_both_lines_of_the_setup_child` | COVERED |
| AC-3.3 | in-process no-working row: `SESSION_NO_COMMAND`, exit 1, config bytes | COVERED |
| AC-3.4 | recorded-and-working row: silent, one probe, config bytes | COVERED |
| AC-4.1 | `test_each_write_copies_the_config_file_first` | COVERED |
| AC-4.2 | `test_a_damaging_write_is_restored_and_fails` (incl. planted-lock refusal, `remote.*` names); `test_a_failed_restore_names_the_copy`; `test_an_undamaged_write_leaves_no_copy`; P1 | COVERED (C1) |
| AC-5.1 | `e2e_hook_command.py` `test_install_records_the_one_working_command_and_the_hooks_run_under_it` | COVERED |
| AC-5.2 | `e2e_hook_command.py` `test_a_damaging_write_leaves_the_config_file_as_it_was` | COVERED |
| UB-1 | existing setup-step and gate rows, record written first | COVERED |
| UB-2 | `test_git_hooks.py` hook rows; `e2e_git_hooks.py` foreign hooks | COVERED |
| UB-3 | `test_git_hooks.py` no-commit and chained-argument rows; `e2e_no_commit_git_hooks.py` | COVERED |
| UB-4 | byte-identity, parse and standard-library rows; `test_each_githooks_template_starts_with_the_header`; restated layout row; `test_the_row_ships_in_the_shared_tree` | COVERED |
| UB-5 | `test_plan_and_plan_only_write_no_git_config` (+ no backup); `test_install_plan_only_writes_nothing` | COVERED |
| UB-6 | existing top-level and timeout rows; `test_the_setup_childs_probes_fit_within_its_bound` | COVERED |

COVERED 19, GAP 0.

Verdict: NOT-READY (0 A, 1 B)
