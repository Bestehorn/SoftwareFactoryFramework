# Test-architect review — design iteration 02 (delta), issue #180

## Iteration-01 findings

- B1 — RESOLVED for the forms it named: `test_no_commit_command_keeps_reporting_workers_and_junit` states the exact
  argv, written out literally. The `--coverage` form is N1.
- B2 — RESOLVED: `test_committed_command_is_todays` writes today's argv literally, `test_committed_states_print_todays_command`
  drives the five states, and both stand in the UB-1 row, the second in AC-6.3's.
- B3 — RESOLVED: both pip tests assert `.[dev]` and `dependency manifest` absent.
- C1 — RESOLVED: `isolate` installs the `Clone.at` stand-in. `install_mode.read_mode` reads files only (no
  `_is_tracked`), so `Clone.at` (`framework_update_check.common_git_dir`) is the one git call, and `isolate`'s
  `refuse_subprocess` patches the shared `subprocess.run` it uses.

### N1 — the no-commit `--coverage` argv has no exact oracle, and it is the form `run_checks.py` runs
Severity: B
Location: design.md § Test plan, `test_no_commit_coverage_adds_no_coverage_option`, `test_no_commit_command_keeps_reporting_workers_and_junit`
Defect: the exact-argv test covers the worker forms and `--junit` only; with `--coverage` the plan checks only that
`--cov=`, `--cov-report` and `--cov-fail-under` are absent, and the E2E that no `--cov` is printed. `run_checks.py`
`run_tests_argv` always passes `--coverage`, so a build adding `--no-cov`, `-p no:cov` or `-o addopts=` there passes.
Material-because: AC-4.1 and AC-4.2 (`--no-cov` turns off the target's own gate) are untested on the path `tests/pytest` takes.
Proposed-edit: "`test_no_commit_coverage_adds_no_coverage_option` — parametrized over the worker forms and `--junit`:
the no-commit argv with `--coverage` equals exactly the one without it."

### N2 — the exit-3 oracle cannot tell a command's exit 3 from the check's
Severity: B
Location: design.md § Test plan, `test_detect_secrets_scans_a_copy_of_the_target_baseline`; § D5 baseline copy
Defect: "a recorder answering exit 3 gives a PASS and exit 1 a FAIL" drives one command. `run_check` keeps the first
non-zero code of a batched check (`code = code or command_code`), so mapping 3 to 0 after the loop, not per command,
passes the test and reports a later batch's exit 1 as PASS.
Material-because: security — on a target large enough to batch, a new secret after a batch the hook rewrote passes.
Proposed-edit: append "; over `long_file_list()`, a recorder answering 3 for the first batch and 1 for the second gives
a FAIL with exit 1, every batch run".

### N3 — nothing keeps the committed install's exit 3 a failure
Severity: B
Location: design.md § Test plan, `test_detect_secrets_scans_a_copy_of_the_target_baseline`; § Traceability UB-2
Defect: today a committed-install exit 3 (the hook rewrote the tracked `.secrets.baseline`) fails the check. No test
answers detect-secrets with 3 (`test_a_failing_batch_fails_the_check` uses 2 and 5) and the new test drives the
no-commit mode only, so a mapping applied in both modes passes.
Material-because: regression — UB-2: the committed install stops reporting a rewritten tracked baseline.
Proposed-edit: append "; in the committed install (`isolate` alone) a recorder answering 3 gives a FAIL with exit 3",
and add the test to the UB-2 row.

### N4 — AC-7.2's revised item-5 clause has no oracle
Severity: B
Location: design.md § Test plan, `test/test_install_mode_texts.py`; requirements.md AC-7.2
Defect: the revision adds "item 5 without its `addopts` bullet" to AC-7.2, but the new `DIVERGING_STEPS` entry names
only `#180` and `bandit finding`, and `test_rule_8_has_a_row_for_each_diverging_step` checks only the phrases in
`names`, so a row without the `addopts` clause passes.
Material-because: AC-7.2's item-5 clause is untested.
Proposed-edit: "a new step for Part 11 items 4, 5 takes `UNTRACKED_ONLY` and names `#180`, `bandit finding` and `addopts`".

### C findings (do not gate)
- C1 — E2E: `.secrets.baseline`'s byte-identity proves AC-1.2 only if the hook rewrote the copy. It does
  (`pre_commit_hook.py` `should_update_baseline` returns True when `baseline_version != VERSION`); assert it: "the
  detect-secrets output holds `The baseline file was updated` and names `reports/secrets.baseline`".
- C2 — `isolate` stubs `tracked_files`, so the baseline on disk is in the list only if passed: "`isolate`'s `files`
  hold `.secrets.baseline` and `config/.secrets.baseline`".
- C3 — mypy: write the token out (`--exclude=^src/aws_config\.py/?$`) and add a hidden `src/fw` beside a target
  `src/fwx`; an unescaped or unanchored pattern still "holds the path" and drops target source.
- C4 — the `.bandit` case: state H(`BANDIT_PATHS`) non-empty, so "opens" separates exclude-first from an H-only list.
- C5 — "a `timeout=`, as `_is_tracked` bounds its git call" reads as `GIT_TIMEOUT_SECONDS` (60 s) for a child
  running four groups and an `-n auto` suite; name the module's own bound.
- C6 — the literal run_tests argv under `local` goes through `os.cpu_count()` and `has_xdist()`; say both are pinned.
- C7 — AC-7.1: parametrize `test_a_missing_tool_names_its_pip_command` over `CONSOLE_SCRIPTS` with the packages written
  out (`detect-secrets`, `bandit[toml]`), so D8's mapping is pinned.

Falsifiable as revised: the E2E baseline's earlier `version`, so scanning the tracked file breaks its byte-identity;
the ignore-before-select assertion, backed by the E2E's "no other framework file" (devops iteration-01 B1: PLR0913 in
three copies in the file's order); `--no-fix --no-fix-only`, with the `fix = true` target keeping `mod.py` identical.

E2E runnability: COVERED. `verify` runs on `ubuntu-latest` after `pip install -e ".[dev]"` (every tool present). No
credential is read. `HOME`/`USERPROFILE` under `tmp_path` move `suite_semaphore.default_lock_dir` (`Path.home()`), so
the child's slot never waits on the enclosing suite's; `stdin=DEVNULL` and a bound end it.

## Coverage

| Id | Tests | Oracle | Status |
|---|---|---|---|
| AC-1.1 | no_framework_section, E2E | no framework section option; notes | COVERED |
| AC-1.2 | never_write, baseline copy, E2E | `--no-fix --no-fix-only`; tracked baseline, `mod.py` byte-identical | COVERED (C1) |
| AC-2.1 | target_configuration, baseline copy, E2E | exact command per D3 file; exit 3 single command | GAP (N2) |
| AC-2.2 | unconfigured_note, E2E | PASS naming the files looked for | COVERED |
| AC-2.3 | exclude_hidden, hidden_paths property, E2E | `--extend-exclude=`, `--exclude=`, `-x` per H(P) | COVERED (C3) |
| AC-3.1 | framework_halves, batches, E2E | `--isolated` and pairs, F(P); only the seeded file fails | COVERED |
| AC-3.2 | profile_agreement x2 | pairs equal the profile; ignore before select | COVERED |
| AC-4.1 | ignores_hidden, keeps_reporting, E2E | exact argv without `--coverage` only | GAP (N1) |
| AC-4.2 | no_coverage_option, note_to_stderr, E2E | three `--cov*` options absent | GAP (N1) |
| AC-4.3 | e2e_keeps_target_options | row exactly `PY <framework>/scripts/run_tests.py test/e2e` | COVERED |
| AC-5.1 | reports_under_reports, E2E | every report under R; porcelain empty | COVERED |
| AC-6.1 | mode_read_once x2 | once, nothing before the call | COVERED |
| AC-6.2 | unreadable_state x2 | exit non-zero, reason, nothing recorded | COVERED |
| AC-6.3 | committed_states_list, committed_states_print | five states; one stderr line | COVERED |
| AC-7.1 | missing_tool_pip, missing_pytest_pip | pip named; `.[dev]`, manifest absent | COVERED (C7) |
| AC-7.2 | rule_8 rows, one branch | `untracked only`, `#180`, `bandit finding` | GAP (N4) |
| UB-1 | committed_states_list/print, committed_command, without_root_record | literal argv, five states | COVERED |
| UB-2 | stops_no_other, fail_fast, E2E | committed exit 3 unasserted | GAP (N3) |
| UB-3 | root_record_no_commit, configured_run | paths under the root | COVERED |

Verdict: NOT-READY (0 A, 4 B; 14 COVERED, 5 GAP)
