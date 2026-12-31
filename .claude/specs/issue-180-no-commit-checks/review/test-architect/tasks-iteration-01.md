# Test-architect review — tasks iteration 01, issue #180

`tasks.md` read against the approved `requirements.md` and `design.md`, and against the scripts and suites it edits.
Test names below drop their `test_` prefix.

## Findings

### C1 — `test_run_tests.py` rows can wait on the suite slot the CI suite holds
Severity: C
Location: tasks.md § Every wave, "Test rules"; § 2.2
Defect: the rules replace `subprocess.call` but leave `run_tests.suite_slot` live. Without `--print-command` or a file
target, `main` enters `suite_slot` (`needs_slot([])`), and `SuiteSlot` polls with `timeout=None`. The CI `tests`
leg's own `run_tests.py` has no target and holds a slot of the same `default_lock_dir`. `default_cap` is 1 below 8
vCPUs. A row written as a run, for example `the_mode_is_read_once_before_the_command`, then waits forever.
Proposed-edit: append to "Test rules": "In `test_run_tests.py`, `run_tests.suite_slot` is replaced too, by a stand-in
that records its label, so no row takes a slot of the per-user lock directory."

### C2 — 1.2 never runs red
Severity: C
Location: tasks.md § 0.2, § 1.2, § Coverage AC-3.2
Defect: 0.2 gives `FRAMEWORK_RUFF_SETTINGS` and `FRAMEWORK_BANDIT_SKIPS` their design values. Both agreement tests pass
in their only red run, so no capture shows their equality assertion failing.
Proposed-edit:
- In 0.2, add "but `FRAMEWORK_RUFF_SETTINGS` and `FRAMEWORK_BANDIT_SKIPS` the empty tuple".
- Add the task "1.6 IMPL: D4's values of both constants. — Files: `src/payload/scripts/run_checks.py` — Validates:
  AC-3.2".
- In 1.2, replace "Both pass in the red run, Wave 0 giving the design values" with "Both fail in the red run on their
  equality assertion".
- In the AC-3.2 Coverage row, set the IMPL task to 1.6.

### C3 — `a_failing_no_commit_check_stops_no_other` passes red unless it names the framework halves
Severity: C
Location: tasks.md § 3.1
Defect: in Wave 3's red run, `inventory` ignores the `NoCommitInstall`. "Every check of every requested group
recorded" is then true of today's rows whenever the expected checks are read from `inventory`.
Proposed-edit: append to 3.1: "`a_failing_no_commit_check_stops_no_other` names the checks it expects, among them
`ruff-check-framework`, `ruff-format-framework` and `bandit-framework`, so it fails in the red run."

### C4 — 1.2's load by path must register the module
Severity: C
Location: tasks.md § 1.2
Defect: `dataclasses` resolves `run_checks.py`'s postponed annotations through `sys.modules` while it creates each
class. `test_run_checks.py` `_load` registers the module first for that reason, as its comment says. 2.2 names that
loader; 1.2 does not.
Proposed-edit: after "loading `src/payload/scripts/run_checks.py` by path" add "as `test_run_checks.py` `_load` does".

### C5 — an existing row reaches real git after 2.3
Severity: C
Location: tasks.md § 2.1
Defect: `chg_list_shows_the_bandit_command_whole` calls `run_checks.main` in `tmp_path` without `isolate`. After 2.3
it runs the real `Clone.at`, so its mode comes from whatever repository encloses `tmp_path`.
Proposed-edit: after "`isolate` installs the `Clone.at` stand-in" add ", as does
`test_chg_list_shows_the_bandit_command_whole`".

### D1 — "Test rules" reads as binding 1.1
Severity: D
Location: tasks.md § Every wave, "Test rules"
Defect: 1.1's rows use `test_install_mode.py`'s real-git fixtures; its linked-worktree row needs `linked_worktree`.
Proposed-edit: replace "The unit tests follow" with "The unit tests of `run_checks.py` and `run_tests.py` follow".

## Red runs under the stubs

- Pass in the red run by design:
  - 1.1 `hidden_paths_without_an_exclude_file_is_empty`: 0.1's `()` equals its oracle.
  - 1.2, both rows (C2).
  - The committed rows of 2.1 `committed_states_list_todays_commands`. Its `NotAGitRepositoryError` row fails on the
    missing line.
  - 2.2 `committed_command_is_todays`.
  - 2.2 `fail_fast_is_refused_in_both_modes`: `reject_failfast` runs before the mode is read.
  - The committed rows of 2.2 `committed_states_print_todays_command`.
- Every other new row fails on an assertion:
  - Each name it calls exists from Wave 0 with the keyword it passes: `hidden_paths`, `inventory(install=)`,
    `build_command(hidden=)`, `require_pytest(no_commit=)`, and `read_mode` and `Clone.at`, which exist today.
  - `main` reads no mode before 2.3 and 2.4.
  - In Wave 3's red run, today's rows fail 3.1's oracles: `--baseline .secrets.baseline`, `-o addopts=`,
    `--ignore-missing-imports`, and no framework halves.
  - 3.2 fails at step 4: more checks fail, and `--print-command` carries `--cov`.
- Guards: 0.4's files load every edited script. `run_tests_imports_suite_slot` still binds after 0.3's `sys.path`
  line. Grep adds `test_framework_install_layout.py`, `test_e2e_layout.py`, the `setup-claude.txt` readers and
  `test_instruction_corpus_budget.py`. No other module of `src/payload/test/` or `src/hooks/tests/` loads them.
- Waves: the files are disjoint, and each TEST precedes its IMPL (C2 aside).
- F.1 is runnable:
  - `ci.yml` runs a branch on `pull_request`.
  - The `tests` leg collects `src/payload/test`.
  - `report` runs under `if: always()`.
  - The wrapper has `list-runs`, `wait-run`, `get-run` and `get-jobs`.
  - 3.2's helpers exist.
  - The six copies close every import (`framework_update_check` imports `suite_semaphore`).

## Coverage

Task files: 0.4, 2.1 and 3.1 are `test_run_checks.py`; 2.2 is `test_run_tests.py`; 1.1 is `test_install_mode.py`; 1.2
is `test/test_check_profile_agreement.py`; 1.3 is `test/test_install_mode_texts.py`; 3.2 is the E2E module (F.1).

| Id | Task | Tests | Status |
|---|---|---|---|
| AC-1.1 | 2.2, 3.1, 3.2 | no_commit_coverage_adds_no_coverage_option, ..._name_no_framework_section, E2E | COVERED |
| AC-1.2 | 3.1, 3.2 | target_ruff_halves_never_write, detect_secrets_scans_a_copy_..., E2E | COVERED |
| AC-2.1 | 3.1, 3.2 | ..._names_both_halves, ..._take_the_target_configuration, detect_secrets copy, E2E | COVERED |
| AC-2.2 | 3.1, 3.2 | an_unconfigured_tool_passes_with_a_note, E2E | COVERED |
| AC-2.3 | 1.1, 3.1, 3.2 | hidden_paths_... property, ..._exclude_every_hidden_path_..., E2E | COVERED |
| AC-3.1 | 3.1, 3.2 | framework_halves_judge_..., a_long_framework_file_list_..., E2E | COVERED |
| AC-3.2 | 1.2 | ..._ruff_settings_are_the_hooks_profile, ..._bandit_skips_are_the_framework_skips | COVERED (C2) |
| AC-4.1 | 2.2, 3.2 | ..._ignores_every_hidden_path, ..._keeps_reporting_workers_and_junit, E2E | COVERED |
| AC-4.2 | 2.2, 3.2 | no_commit_coverage_adds_..., ..._note_goes_to_standard_error, E2E | COVERED |
| AC-4.3 | 3.1 | no_commit_e2e_keeps_the_target_pytest_options | COVERED |
| AC-5.1 | 3.1, 3.2 | every_no_commit_report_lies_under_reports, detect_secrets copy, E2E | COVERED |
| AC-6.1 | 2.1, 2.2 | the_mode_is_read_once_before_any_check / _the_command | COVERED |
| AC-6.2 | 2.1, 2.2 | an_unreadable_state_refuses_before_any_check / _pytest | COVERED |
| AC-6.3 | 2.1, 2.2 | committed_states_list_... / _print_todays_command | COVERED |
| AC-7.1 | 3.1, 2.2 | a_missing_tool_names_..., missing_pytest_names_its_pip_command | COVERED |
| AC-7.2 | 1.3 | rule_8_has_a_row_for_each_..., every_row_of_rule_8_takes_one_branch | COVERED |
| UB-1 | 0.4, 2.1, 2.2 | ..._lists_todays_relative_text, committed_states x2, committed_command_is_todays | COVERED |
| UB-2 | 3.1, 2.2, 3.2 | ..._stops_no_other (C3), fail_fast_..., keeps_reporting, detect_secrets copy, E2E | COVERED |
| UB-3 | 3.1, 0.4 | ..._under_the_root_in_no_commit, configured_run_starts_every_check_... | COVERED |

Verdict: READY (0 A, 0 B; 19 COVERED, 0 GAP)
