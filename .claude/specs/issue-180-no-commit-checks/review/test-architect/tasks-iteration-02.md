# Test-architect review — tasks iteration 02 (delta), issue #180

Delta reviewed: 0.2's empty D4 constants with 1.2 red and IMPL 1.6; D3's read and its error row moved from 2.3 to 3.3
with the `pyproject.toml`-directory row from 2.1 to 3.1; the `suite_slot` stand-in; the green Grep by product path;
iteration 01's C3, C4, C5 and D1. Test names drop their `test_` prefix.

## Findings

### C1 — 2.3 carries `TargetConfiguration` defaults that 0.2 does not give it
Severity: C
Location: tasks.md § 0.2, § 2.3
Defect: 2.3's `NoCommitInstall` carries "0.2's `TargetConfiguration` defaults", but 0.2 says only "frozen
`TargetConfiguration` (D3's table)", so neither task names the not-configured value Wave 2's no-commit mode holds
until 3.3 reads the target.
Proposed-edit: in 0.2, replace "frozen `TargetConfiguration` (D3's table)" with "frozen `TargetConfiguration` (D3's
table), each field defaulting to the tool not configured".

### C2 — two configured rows of `target_halves_take_the_target_configuration` pass red under a weak oracle
Severity: C
Location: tasks.md § 3.1
Defect: in Wave 3's red run, Wave 2's `install_state` returns the defaults and 0.2's `inventory` ignores `install`,
so the listing holds today's rows. Today's `ruff_check_argv` (`PY -m ruff check <paths>`) and `detect_secrets_argv`
(`--baseline .secrets.baseline`) carry no option of the framework's profile. A ruff or detect-secrets row checked only
for "a command with no option of the framework's profile" therefore passes red. Against D5's command written out
(`--no-fix --no-fix-only`; `--baseline R/secrets.baseline`), it fails. The mypy and bandit rows fail red either way,
on today's `--ignore-missing-imports` and `-x src/_version.py`. The `[tool.ruffx]` and `# [tool.ruff]` rows fail red
too, because today's rows have a command where a note is expected.
Proposed-edit: in 3.1, after `test_target_halves_take_the_target_configuration` add "(each configured tool's command
written out as D5's no-commit row)".

## Delta checks

- **1.2 red against the empty tuples.**
  - The sources are not empty. `src/hooks/ruff.toml` holds `line-length`, `target-version`, `[lint]` `select` and
    `ignore`, `[lint.mccabe]` and `[lint.isort]`. The root `pyproject.toml` `[tool.bandit]` holds
    `skips = ["B101"]`. So both equality assertions fail.
  - With the equality assertion first, as the test plan orders them, no lookup on an empty tuple runs before an
    assertion.
  - `_load` registers the module in `sys.modules` before `exec_module`. `split_tables` exists in
    `test/test_mypy_baseline.py`.
  - 1.6 is Wave 1's only task on `run_checks.py` and follows 1.2. No other test reads either constant before 3.1, by
    which time 1.6 has landed.
- **2.1's remaining rows against Wave 1 and 2.3.**
  - Red: `main` reads no mode before 2.3. The read-once row counts zero. The malformed-record, exclude-directory and
    failing-import rows run as today and record commands. All of these are assertion failures.
  - Reachability: `read_mode` reads only the record and the marker. The exclude-directory row reaches
    `_exclude_bytes`'s `InstallModeError` through `hidden_paths` (1.4, Wave 1).
  - Green: all three refusals come from 2.3's rows, none from D3's read, so removing the configuration row from 2.3
    leaves every 2.1 row reachable. The committed-state rows still pass red, and the `NotAGitRepositoryError` row
    still fails on its missing line.
- **3.1's moved row against Wave 2.**
  - 2.3 reads no configuration. Today's only read of `pyproject.toml` is `bandit_argv`'s
    `Path("pyproject.toml").is_file()`, which is False for a directory and raises nothing.
  - So the run proceeds and records commands: an assertion failure, not an `IsADirectoryError`.
  - 3.3 builds the refusal. AC-6.2 is in the `Validates:` of both 3.1 and 3.3.
- **`target_halves_take_the_target_configuration` against Wave 2.**
  - It reaches D3 only through `install_state` or `main`, both from Wave 0, so its red run raises no `AttributeError`.
  - Every row fails on an assertion once its oracle is D5's command (C2).
- **`suite_slot` stand-in.** `suite_slot` is a module global of `run_tests.py`, and `main` reads it when it is called.
  A `monkeypatch` stand-in therefore replaces it for every row that reaches `with suite_slot(...)`.
- **C5 site.** `chg_list_shows_the_bandit_command_whole` asserts on `capsys` standard output only. With the stand-in,
  its `tmp_path` has no `.git`, and the `NotAGitRepositoryError` line goes to standard error through `logger`.
- **Waves.**
  - The files are disjoint in every wave, and each TEST precedes its paired IMPL.
  - AC-6.2's configuration clause is now tested (3.1) and built (3.3) in the same wave.
  - F.1 is unchanged.
- **Coverage.** No new GAP.

## Coverage

| Id | TEST tasks | Tests | Status |
|---|---|---|---|
| AC-1.1 | 2.2, 3.1, 3.2 | no_commit_coverage_adds_no_coverage_option, ..._name_no_framework_section, E2E | COVERED |
| AC-1.2 | 3.1, 3.2 | target_ruff_halves_never_write, detect_secrets_scans_a_copy_..., E2E | COVERED |
| AC-2.1 | 3.1, 3.2 | ..._names_both_halves, ..._take_the_target_configuration (C2), detect_secrets copy, E2E | COVERED |
| AC-2.2 | 3.1, 3.2 | an_unconfigured_tool_passes_with_a_note, E2E | COVERED |
| AC-2.3 | 1.1, 3.1, 3.2 | hidden_paths_... property, ..._exclude_every_hidden_path_..., E2E | COVERED |
| AC-3.1 | 3.1, 3.2 | framework_halves_judge_..., a_long_framework_file_list_..., E2E | COVERED |
| AC-3.2 | 1.2 (IMPL 1.6) | ..._ruff_settings_are_the_hooks_profile, ..._bandit_skips_are_the_framework_skips | COVERED |
| AC-4.1 | 2.2, 3.2 | ..._ignores_every_hidden_path, ..._keeps_reporting_workers_and_junit, E2E | COVERED |
| AC-4.2 | 2.2, 3.2 | no_commit_coverage_adds_..., ..._note_goes_to_standard_error, E2E | COVERED |
| AC-4.3 | 3.1 | no_commit_e2e_keeps_the_target_pytest_options | COVERED |
| AC-5.1 | 3.1, 3.2 | every_no_commit_report_lies_under_reports, detect_secrets copy, E2E | COVERED |
| AC-6.1 | 2.1, 2.2 | the_mode_is_read_once_before_any_check / _the_command | COVERED |
| AC-6.2 | 2.1, 2.2, 3.1 | an_unreadable_state_refuses_... (record, exclude, import in 2.1; configuration in 3.1) / _pytest | COVERED |
| AC-6.3 | 2.1, 2.2 | committed_states_list_... / _print_todays_command | COVERED |
| AC-7.1 | 3.1, 2.2 | a_missing_tool_names_..., missing_pytest_names_its_pip_command | COVERED |
| AC-7.2 | 1.3 | rule_8_has_a_row_for_each_..., every_row_of_rule_8_takes_one_branch | COVERED |
| UB-1 | 0.4, 2.1, 2.2 | ..._lists_todays_relative_text, committed_states x2, committed_command_is_todays | COVERED |
| UB-2 | 3.1, 2.2, 3.2 | ..._stops_no_other (names the framework halves), fail_fast_..., keeps_reporting, E2E | COVERED |
| UB-3 | 3.1, 0.4 | ..._under_the_root_in_no_commit, configured_run_starts_every_check_... | COVERED |

0 A, 0 B, 2 C, 0 D; 19 COVERED, 0 GAP.

Verdict: READY
