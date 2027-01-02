# Test architect — VERIFY, delta review of the implemented diff, iteration 01 (issue #229)

Scope: `git diff origin/main...HEAD` at 6e6b831, against design § Testing Strategy and § Correctness Properties. CI
run 53238750254 on 250cbab (`evidence/verify/cycle2-full-suite.txt`) shows 12225 passed and `e2e_hook_command.py ..`
on both `installer-e2e` legs, with no skip, xfail or error line.

## Findings

### B1 — No row checks that a damaging write git cannot read gives git's error
Severity: B
Location: `src/payload/test/test_setup_hooks.py` § `DAMAGE_ROWS`, `test_a_damaging_write_is_restored_and_fails`,
`test_a_guarded_write_keeps_every_prior_setting_or_restores_the_file`; requirements.md § AC-4.2
Defect: When the listing after the write fails, `src/payload/scripts/setup_hooks.py` `_damage` returns
`DAMAGE_UNREADABLE.format(config=config, reason=_git_error(answer=answer))`, and no row checks that reason. The only
oracle for the branch is the test constant `DAMAGE_UNREADABLE = "git cannot read "`, one of the two phrases in the
`truncated-to-half` row's `one_of`. P1 checks only `step` and `RESTORED_WORD`. `e2e_hook_command.py`
`restored_line_of` checks only `DAMAGED_STEP` and `WORD_RESTORED`. No other row makes the listing after the write
fail. Git's error is checked only for the refused write (`runner.answer.errors in text`) and for `effective`. So a
`_damage` that drops `: {reason}`, or the config path, passes every row.
Material-because: AC-4.2 — "The failure SHALL ... give git's error or the prior setting that was lost or changed".
The prior-setting half has exact oracles (`remote-section-removed`, `remote-url-changed`). The git's-error half has
none.
Proposed-edit: in `src/payload/test/test_setup_hooks.py` add `UnparseableLineDamage(Damage)`, whose `damaged` appends
a section header with no closing `]` (`[remote "origin"`). Have `DamagingGit` keep as `listed_after` the answer of
the first `git config --local --list -z` call after the damaged write. Add the `DAMAGE_ROWS` row
`unparseable-line-appended`. For it, assert three things: `runner.listed_after.returncode` is not 0; the failure text
holds `git cannot read {config} after it: ` naming the config file (`names_paths`); and that text is followed by
`runner.listed_after.errors`. The row runs over every `WRITE_CASES` entry, as the other damage rows do. The edit adds
a row and no requirement.

## Checked, no finding

- Each design row exists and asserts its oracle. P2 enumerates every outcome with `itertools.product` over committed
  `main`, no-commit `main` and `enable`. The AC-3.2 to AC-3.4 rows compare output exactly with test-held templates.
- AC-2.1: `test_the_hooks_start_with_the_recorded_command` has a control with no record that must fail the commit and
  start no tool. A header that probes candidates at hook time therefore fails, and
  `test_the_first_two_lines_are_the_header` pins the bytes.
- Install and apply fail: `framework_installer/commands.py` `enable_tracked_hooks` raises `InstallerError` for every
  `SetupHooksError`. `GitWriteError` and `NoHookCommandError` subclass it. `test_install_fails_where_no_candidate_works`
  and the locked case of `test_apply_enables_the_tracked_hooks` exercise that path.
- AC-5.1 and AC-5.2: each e2e row asserts the status of every step it judges. `on_path` gives the one-candidate `PATH`
  to child processes only. `record_failures` compares the record with `python3`. `stage_failures` requires exactly one
  stage call per command. `copy_failures` requires a new copy that holds the snapshot.
- Removed rows: the five removed tests are the ones design § Pins names, and each has its restated row. The only
  other changes to existing assertions are in `test/test_git_hooks.py`
  (`test_the_copied_record_constants_equal_their_sources`, `test_msvc_command_line_joins_the_quoted_arguments_with_one_space`).
  They add a type assertion or a `str` conversion and drop no assertion. The `test_the_command_line_sets_the_local_value_and_prints_its_lines`
  assertion now also requires `LINE_COMMAND` last.
- Vacuity: no added line adds a skip, xfail, skipif, importorskip, deselect or `collect_ignore`. The one `addopts` hit
  is a docstring's run command.
- Evidence: the `# tasks:` headers of `red/wave-1..3`, `green/wave-1..3` and `green/final.txt` declare 1.1 to 3.8 and
  F.1, pair by pair. The red captures fail on assertions.
- The C1 and C2 of design iteration-03 were applied: `CONFIG_MODE` is set before the write, and
  `test_a_failed_restore_names_the_copy[rename-refused]` exists.

## Residuals

- Verifier report O1 (mutant M9 is caught only on Windows) stands as recorded. Not graded here.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_the_command_line_replaces_an_earlier_record`; P2 `test_each_form_records_the_first_working_candidate`; AC-5.1 | COVERED |
| AC-1.2 | P2 `test_select_command_takes_the_first_working_candidate`; `test_probe_classifies_each_case_of_the_table`; `test_find_command_searches_absolute_path_entries_only`; `test_run_probe_reports_this_interpreter`; `test_both_path_lookups_agree`; `test_the_hook_commands_agree` | COVERED |
| AC-1.3 | `COMMAND_CASES` (last line `LINE_COMMAND`); the no-commit command-line rows; `e2e_no_commit_git_hooks.py` setup row | COVERED |
| AC-2.1 | `test_the_hooks_start_with_the_recorded_command` + control; `test_the_first_two_lines_are_the_header`; `test_each_githooks_template_starts_with_the_header`; AC-5.1 row | COVERED |
| AC-2.2 | `test_selecting_and_recording_change_no_tracked_file` | COVERED |
| AC-3.1 | `test_no_working_candidate_fails_before_any_write`; `test_install_fails_where_no_candidate_works`; P2 | COVERED |
| AC-3.2 | `test_session_start_records_the_first_working_candidate`; `test_session_start_reports_a_record_read_that_fails`; `test_the_gate_hands_on_both_lines_of_the_setup_child` | COVERED |
| AC-3.3 | `test_session_start_names_each_candidate_where_none_works` | COVERED |
| AC-3.4 | `test_session_start_is_silent_where_the_recorded_command_works`; exact-output rows with the record written first | COVERED |
| AC-4.1 | `test_each_write_copies_the_config_file_first` (six form cases); `test_a_config_that_cannot_be_copied_aside_writes_nothing` | COVERED |
| AC-4.2 | `test_a_damaging_write_is_restored_and_fails`; `test_a_planted_config_lock_fails_the_write_with_gits_error`; `test_a_failed_restore_names_the_copy`; `test_a_restore_failure_of_each_kind_names_the_copy`; P1 — git's error of an unreadable file unchecked | GAP (B1) |
| AC-5.1 | `e2e_hook_command.py` `test_install_records_the_one_working_command_and_the_hooks_run_under_it`, both CI legs | COVERED |
| AC-5.2 | `e2e_hook_command.py` `test_a_damaging_write_leaves_the_config_file_as_it_was`, both CI legs | COVERED |
| UB-1 | `test_the_command_line_sets_the_local_value_and_prints_its_lines`; `test_session_start_is_silent_where_the_value_resolves`; `test_the_gate_is_silent_where_the_value_resolves` | COVERED |
| UB-2 | AC-5.1 row (`stage_failures`, `marker_failures`); `e2e_git_hooks.py` foreign-hook rows; `test_pre_push_runs_the_type_check_and_the_suite_only_under_the_outage_marker` | COVERED |
| UB-3 | `test_git_hooks.py` chain rows; `e2e_no_commit_git_hooks.py` rows | COVERED |
| UB-4 | `test_both_templates_are_byte_identical`; parse and standard-library rows; `test_the_row_ships_in_the_shared_tree`; restated layout row; no `layout.json` in the diff | COVERED |
| UB-5 | `test_plan_and_plan_only_write_no_git_config` (config bytes, writes, no copy) | COVERED |
| UB-6 | `test_the_setup_childs_probes_fit_within_its_bound`; gate rows asserting `ALLOWED_EXIT`; top-level rows | COVERED |

0 A, 1 B, 0 C, 0 D. 19 criteria: 18 COVERED, 1 GAP. NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
