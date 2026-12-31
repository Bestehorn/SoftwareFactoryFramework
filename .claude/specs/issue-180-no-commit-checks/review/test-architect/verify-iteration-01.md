# Test-architect review — VERIFY iteration 01, issue #180

Reviewed at head 4b2e174, read with `git show`: the six test modules, the seven captures under `evidence/`, and CI run
52881558889 (PR #216, `pull_request`, head 4b2e1746f4a4691cfd5d9c12b856fe315f69c71a).

## Findings

### C1 — F.1's declared evidence is not yet on the head SHA
Severity: C
Location: tasks.md § Final, F.1
Defect: F.1 names `success` of the `tests` leg and of `report` as its evidence. Run 52881558889 has `verify (tests)`
success and `report` failure. `report` failed because `forge` failed in
`test/forge/forge_claim_race.py::test_retire_by_host` with `ERROR: GitHub API POST
"https://api.github.com/repos/bestehorn-sff-test/sff-test-20261231015027-f319dabf26584d858638600bb7c1ae53/issues"
failed: HTTP 500` (`1 failed, 56 passed`). That is the fixture-write outage of issue #215. No path in
`git diff --name-only origin/main` is a wrapper, `github_api` or `test/forge` file.
Proposed-edit: no spec edit. F.1 stays unticked until a run on the head SHA ends with `report` success, for example
after a re-run of the failed `forge` job.

## Verification checks

- **Every test exists and none is skipped or weakened.**
  - Grep finds no `skip`, `xfail` or `importorskip` in the six modules.
  - From base d5e02c6 to head, the only lines removed from `test_run_checks.py` are imports and docstring text.
  - The Wave 1 and Wave 2 test files are unchanged from the Wave 2 commit c91a505 to head.
  - The E2E asserts that git is on PATH and that detect-secrets is installed at the needed version. It never skips.
- **Every oracle can fail.**
  - `run_tests` argvs are written out literally per worker form and junit form, with cores and `has_xdist` pinned.
  - The no-commit argv with `--coverage` must exactly equal the argv without it.
  - The D2 property's oracle reads lines with a `whole_lines` defined in the test module, not the product's.
  - The profile-agreement tests read `src/hooks/ruff.toml` and the root `[tool.bandit]` as plain text.
  - The E2E's target line length is 80 and the framework's is 120. `src/app/mod.py` and the hidden test each hold a
    comment between the two lengths, so a swapped profile names the wrong files.
  - The target sets `fix = true` and has a fixable `F401`. The byte-identity assertion therefore fails if `--no-fix`
    is missing.
  - The hidden test always fails when run. The junit assertion therefore fails if an `--ignore=` is missing.
- **Property tests only where a criterion quantifies.**
  - The one property is `test_hidden_paths_are_the_anchored_existing_entries`: exclude-file contents over drawn trees,
    plus four explicit examples.
  - Every fixed-value criterion is tested by examples.
- **Tests were written first.**
  - Each red capture runs exactly its wave's TEST files: Wave 1 `7 failed, 102 passed`, Wave 2 `39 failed, 71 passed`,
    Wave 3 `40 failed, 55 passed`.
  - Every red failure is an `AssertionError`. No capture shows an import, attribute or type error.
  - The rows tasks.md says pass red do pass:
    - `test_hidden_paths_without_an_exclude_file_is_empty`;
    - the committed-state rows except `not-a-git-repository`;
    - `test_committed_command_is_todays` and `test_fail_fast_is_refused_in_both_modes`;
    - the committed rows of the detect-secrets and missing-tool tests.
  - The E2E fails red at its step-4 assertion: `FAILED CHECKS` lists `security/detect-secrets` with exit 3.
- **The green captures match their tasks.**
  - Wave 0: `364 passed`, the files 0.4 names.
  - Waves 1, 2 and 3: `1224 passed`, `495 passed`, `707 passed`. Each run holds the wave's TEST files and 0.4's guard
    files.
  - 0.4's diff check holds: `git diff --name-only origin/main` lists no barred path.
- **The E2E is automated and CI runs it.**
  - `src/payload/test/test_run_checks_no_commit_e2e.py` lies under `testpaths`.
  - `verify (tests)` runs `python scripts/run_checks.py --group tests` and reports `10203 passed in 267.46s`, with no
    skip.
  - Its coverage table shows the module at 97%. The missed lines are the cached-load return, the concise-format
    branch and the failure-message helpers, so the scenario body ran.
  - No step needs a person.
- **CI run 52881558889, per job.**
  - success: verify (lint), verify (types), verify (security), verify (tests), installer-e2e (ubuntu-latest),
    installer-e2e (windows-latest), forge-gitlab.
  - failure: forge (C1), and report because of it. The report's merged summary is `7 passed, 0 failed, 0 skipped`.

## Coverage

| Id | Tests at head | Status |
|---|---|---|
| AC-1.1 | no_commit_commands_name_no_framework_section; no_commit_coverage_adds_no_coverage_option; keeps_reporting_workers_and_junit; E2E | COVERED |
| AC-1.2 | target_ruff_halves_never_write; detect_secrets_scans_a_copy_of_the_target_baseline; E2E (byte-identity, git status) | COVERED |
| AC-2.1 | no_commit_inventory_names_both_halves; target_halves_take_the_target_configuration (16 rows); detect_secrets copy; E2E | COVERED |
| AC-2.2 | an_unconfigured_tool_passes_with_a_note (4 tools); E2E (mypy, bandit notes) | COVERED |
| AC-2.3 | hidden_paths property + empty-file + linked-worktree; target_halves_exclude_every_hidden_path_under_their_paths; E2E | COVERED |
| AC-3.1 | framework_halves_judge_the_framework_files_by_the_profile; a_long_framework_file_list_runs_in_batches; E2E | COVERED |
| AC-3.2 | the_framework_ruff_settings_are_the_hooks_profile; the_framework_bandit_skips_are_the_framework_skips | COVERED |
| AC-4.1 | no_commit_command_ignores_every_hidden_path; keeps_reporting_workers_and_junit; E2E (junit, --ignore=) | COVERED |
| AC-4.2 | no_commit_coverage_adds_no_coverage_option; no_commit_coverage_note_goes_to_standard_error; E2E | COVERED |
| AC-4.3 | no_commit_e2e_keeps_the_target_pytest_options | COVERED |
| AC-5.1 | every_no_commit_report_lies_under_reports; root-record no-commit test; E2E (reports/, git status) | COVERED |
| AC-6.1 | the_mode_is_read_once_before_any_check (6); the_mode_is_read_once_before_the_command (4) | COVERED |
| AC-6.2 | an_unreadable_state_refuses_before_any_check (4 incl. pyproject dir); ..._before_pytest (4) | COVERED |
| AC-6.3 | committed_states_list_todays_commands (5); committed_states_print_todays_command (5) | COVERED |
| AC-7.1 | a_missing_tool_names_its_pip_command (5 x 2 modes); missing_pytest_names_its_pip_command | COVERED |
| AC-7.2 | rule_8_has_a_row_for_each_diverging_step; every_row_of_rule_8_takes_one_branch (SKIP_ISSUES without 180) | COVERED |
| UB-1 | committed_command_is_todays; committed_states x2; a_checkout_without_a_root_record_lists_todays_relative_text | COVERED |
| UB-2 | a_failing_no_commit_check_stops_no_other; fail_fast_is_refused_in_both_modes; keeps_reporting; E2E | COVERED |
| UB-3 | a_root_record_keeps_the_framework_files_under_the_root_in_no_commit; configured_run_starts_every_check_... | COVERED |

0 A, 0 B, 1 C, 0 D; 19 COVERED, 0 GAP. The test lane's verdict is unaffected by C1. The whole-suite CI verdict on the
head SHA is red until `forge` is green again.

Verdict: READY
