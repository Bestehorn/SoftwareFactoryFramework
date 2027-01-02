# Test architect — design review, iteration 03 (delta, issue #229)

## Delta

- iteration-02 B1 / R8: FIXED. The row now compares "from that row's working directory, for each member of
  `HOOK_COMMANDS` and for `sh`, `only-cmd`, `only-relative` and `only-cwd`". All four names are in
  `test/test_git_hooks.py` `LOOKUP_NAMES`. In `LOOKUP_FILES`, `only-cmd.cmd` is only in the absolute entry,
  `only-relative.exe` only in the relative entry (`<working directory>/relative`), and `only-cwd.exe` only in the
  working directory. `path_lookup` answers None for all three and `<absolute>/sh.exe` for `sh`. So the row fails for a
  `find_command(windows=True)` that searches the working directory (`only-cwd`), that searches a relative entry
  (`only-relative`, and `sh` from the first entry), or that accepts `.cmd` (`only-cmd`). `python.exe` is left out on
  purpose, and rightly: `path_lookup` accepts a name that already ends in `.exe`, and `find_command` is never given one.
- iteration-02 C1: applied. "Outside Windows it also asserts that the restored config file's `stat.S_IMODE` is the one
  it had before the write", and the planted `config.lock` "still exists afterwards". The second assertion fails for a
  `_restore` that removes a lock step 1 could not take ("A lock step 1 could not take is never removed"). For the first,
  see C1 below.
- iteration-02 D1: applied ("that directory (on Windows the venv's `Scripts/`)").
- The revision's other edits: `_write_config` step 1 now removes an unfilled copy. § Data "The copy" now says "removed
  in every other case, a refused write included". Both match the existing oracles: the planted-lock refused write
  ("no copy"), `test_an_undamaged_write_leaves_no_copy`, and the AC-3.1 row ("no copy exists"). The `Path.stat` and
  `Path.chmod` wording and the `path_lookup` docstring change no test. No A/B was introduced.

### C1 — The mode assertion cannot fail where the config file is already `0o600`
Severity: C
Location: design.md § Testing Strategy, AC-4.2 `test_a_damaging_write_is_restored_and_fails`
Defect: The row compares the file's mode with the mode it had before the write, and the row never sets that mode. A
file created under a umask of `077` has no group or other bits. Where the prior mode is `0o600`, the mode `_restore`
step 1 creates the lock with, a `_restore` that skips its step-2 `Path.chmod` passes the row.
Proposed-edit: replace "Outside Windows it also asserts that the restored config file's `stat.S_IMODE` is the one it
had before the write." with "Outside Windows the row first gives the config file mode `0o640` and also asserts that the
restored file's `stat.S_IMODE` is `0o640`."

### C2 — `_restore` step 4 has no row
Severity: C
Location: design.md § Testing Strategy, AC-4.2; § C3 `_restore` step 4
Defect: The only failed-restore row fails at step 1 (planted lock). No row makes step 2 or 3 fail. So a step 4 that
leaves `<common>/config.lock` behind passes every row, for example one that does not close the descriptor or remove
the lock. Git then refuses every later local write.
Proposed-edit: append to the `test_a_failed_restore_names_the_copy` sentence: "It also runs with `_replace` raising
`OSError`: the failure names the copy with `restored` false, and no `config.lock` remains."

No finding on: the restated B1 row, the kept-lock assertion, step 1's copy removal, § Data "The copy", the step-4
`0o600` before removal (C2 gives it an oracle), the Security "left unnamed" wording.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_the_command_line_replaces_an_earlier_record` over committed `main`, no-commit `main`, `enable`; P2 read-back; AC-5.1 | COVERED |
| AC-1.2 | P2 over the eight `probe` outcomes; `test_find_command_searches_absolute_path_entries_only`; `test_run_probe_reports_this_interpreter`; `test_both_path_lookups_agree` | COVERED |
| AC-1.3 | `COMMAND_CASES`, no-commit command-line rows expect `LINE_COMMAND` | COVERED |
| AC-2.1 | `test_the_hooks_start_with_the_recorded_command` + no-record control; `test_the_one_candidate_path_runs_only_python3`; `test_the_first_two_lines_are_the_header` | COVERED |
| AC-2.2 | `test_selecting_and_recording_change_no_tracked_file` | COVERED |
| AC-3.1 | `test_no_working_candidate_fails_before_any_write`; `test_install_fails_where_no_candidate_works`; P2 | COVERED |
| AC-3.2 | in-process `session_start` (three record states); `test_the_gate_hands_on_both_lines_of_the_setup_child` | COVERED |
| AC-3.3 | in-process no-working row: `SESSION_NO_COMMAND`, exit 1, config bytes | COVERED |
| AC-3.4 | recorded-and-working row: silent, one probe, config bytes | COVERED |
| AC-4.1 | `test_each_write_copies_the_config_file_first` | COVERED |
| AC-4.2 | `test_a_damaging_write_is_restored_and_fails` (planted-lock refusal, `remote.*` names, restored mode); `test_a_failed_restore_names_the_copy` (kept lock); `test_an_undamaged_write_leaves_no_copy`; P1 | COVERED (C1, C2) |
| AC-5.1 | `e2e_hook_command.py` `test_install_records_the_one_working_command_and_the_hooks_run_under_it` | COVERED |
| AC-5.2 | `e2e_hook_command.py` `test_a_damaging_write_leaves_the_config_file_as_it_was` | COVERED |
| UB-1 | existing setup-step and gate rows, record written first | COVERED |
| UB-2 | `test_git_hooks.py` hook rows; `e2e_git_hooks.py` foreign hooks | COVERED |
| UB-3 | `test_git_hooks.py` no-commit and chained-argument rows; `e2e_no_commit_git_hooks.py` | COVERED |
| UB-4 | byte-identity, parse and standard-library rows; `test_each_githooks_template_starts_with_the_header`; restated layout row; `test_the_row_ships_in_the_shared_tree` | COVERED |
| UB-5 | `test_plan_and_plan_only_write_no_git_config` (+ no backup); `test_install_plan_only_writes_nothing` | COVERED |
| UB-6 | existing top-level and timeout rows; `test_the_setup_childs_probes_fit_within_its_bound` | COVERED |

COVERED 19, GAP 0.

Verdict: READY
