# Test-architect review — design iteration 01, issue #180

### B1 — AC-4.1's "no option beyond" clause has no oracle
Severity: B
Location: design.md § Test plan, `test_run_tests.py`, `test_no_commit_command_keeps_reporting_workers_and_junit`
Defect: the no-commit `run_tests.py` tests assert that options are present. None asserts that `-c`, `-o`, `--rootdir` and `-p` (D6's last bullet) are absent, and the E2E cannot see them either, because its target has no `addopts`.
Material-because: AC-4.1's first clause is untested. An `-o addopts=` copied from `run_checks.e2e_argv` passes every named test.
Proposed-edit: "`test_no_commit_command_keeps_reporting_workers_and_junit` — parametrized over the worker forms and `--junit`: the argv equals exactly `sys.executable -m pytest`, `REPORT_ARGS`, the worker form's `-n`, `--junitxml=<path>`, one `--ignore=<h>` per hidden path, then the caller's arguments."

### B2 — UB-1 of run_tests.py is unprotected in three committed states, and its oracle reads the module's constants
Severity: B
Location: design.md § Test plan, `test_committed_command_is_todays`, `test_install_mode_absent_or_no_clone_is_the_committed_install`; § Traceability UB-1, AC-6.3
Defect: only "absent" and "no clone" are driven through `run_tests.main`. A `committed` record, a marker with no record, and `not-installed` are not. The committed argv is also built from `REPORT_ARGS`, `COVERAGE_SOURCE` and `COVERAGE_THRESHOLD`. So two faults pass: one of those states taking the no-commit branch (which drops the coverage gate), and a changed constant.
Material-because: regression. UB-1 ("`--print-command` too") is not protected for `run_tests.py`.
Proposed-edit: replace the second test with "`test_committed_states_print_todays_command` — parametrized like `test_committed_states_list_todays_commands`: `--print-command --coverage --junit reports/junit.xml` prints today's argv". In the first test, replace "the argv from `REPORT_ARGS`, `COVERAGE_SOURCE` and `COVERAGE_THRESHOLD` as today" with "today's argv written out literally, as `expected_commands` writes `run_checks.py`'s". Name the new test in the UB-1 and AC-6.3 rows.

### B3 — AC-7.1's prohibition has no oracle
Severity: B
Location: design.md § Test plan, `test_a_missing_tool_names_its_pip_command`, `test_missing_pytest_names_its_pip_command`
Defect: both tests check that the pip command is named. Neither checks that the no-commit SKIP reason, summary and pytest message leave out `.[dev]` and "dependency manifest". Appending the pip command to today's `emit_summary` sentence ("record it in the project's dependency manifest") passes.
Material-because: AC-7.1's second clause is untested.
Proposed-edit: append "; neither the no-commit reason nor the summary holds `.[dev]` or `dependency manifest`" to the first test, and "; the no-commit message names `<sys.executable> -m pip install pytest` and not `.[dev]`" to the second.

### C findings (do not gate)
- C1 — `isolate` replaces `subprocess.run` with `refuse_subprocess`, but `install_mode.Clone.at` runs git through `framework_update_check.common_git_dir` (`subprocess.run`). So the existing UB-1 and UB-3 tests (`test_a_checkout_without_a_root_record_lists_todays_relative_text`, `test_configured_run_starts_every_check_on_the_framework_files_under_the_root`) would raise AssertionError. Edit for the preamble: "`isolate` installs the `Clone.at` stand-in, so existing tests read `make_checkout`'s `.git` as committed, assertions unchanged; reuse `isolate`, `CallRecorder`, `listing`, `mismatches`, `names_path`."
- C2 — E2E: the `--- RUN` line and the `=== FAILED CHECKS` block print the command (`readable`), with its `--extend-exclude=scripts/...` tokens and file list. Edit: "no path under `scripts/`" and "no other framework file" are checked "in the tool's own lines, the `--- RUN` line excluded, a path matched in either form (`names_path`)".
- C3 — `test_the_mode_is_read_once_before_any_check`: a count cannot show order under `--summary-from`. Edit: "...and nothing was printed or recorded before the call".
- C4 — `test_target_halves_take_the_target_configuration`: add a near-miss header case (`[tool.ruffx]`, `# [tool.ruff]`) that configures nothing.
- C5 — AC-2.3: `mypy src` excludes no hidden path, but D2 counts an operator's own anchored entry as one. The install writes nothing under `src` (D4), so no test is owed. Residual for the design lane.
- C6 — E2E: state that the children's home directory lies outside the target repository.
- C7 — state the oracles of `test_no_commit_e2e_keeps_the_target_pytest_options` (the row is exactly `PY <framework>/scripts/run_tests.py test/e2e`), `test_a_root_record_keeps_..._in_no_commit` and `test_a_failing_no_commit_check_stops_no_other` (every check recorded, exit 1).

E2E runnability: COVERED. No credential is read. The child slot lives under `<home>/.claude/suite-semaphore` (`suite_semaphore.default_lock_dir`, from `Path.home()`: `USERPROFILE` on Windows, `HOME` elsewhere, both set), so the child never waits on the enclosing suite's slot. It is a committed module under `testpaths`, run by the `tests` entry of `verify`'s matrix. `fix = true` with a fixable F401 makes the byte-identical `mod.py` oracle falsifiable.

## Coverage

| Id | Tests | Oracle | Status |
|---|---|---|---|
| AC-1.1 | no_framework_section, E2E | no framework section option; halves are notes | COVERED |
| AC-1.2 | never_write, baseline copy, E2E | `--no-fix`; tracked baseline and `mod.py` byte-identical | COVERED |
| AC-2.1 | target_configuration, E2E | exact command per D3 file; E501 at target length, no I001 | COVERED |
| AC-2.2 | unconfigured_note, E2E | PASS naming the files looked for | COVERED |
| AC-2.3 | exclude_hidden, hidden_paths property, E2E | `--extend-exclude=`/`-x` per H(P) | COVERED (C5) |
| AC-3.1 | framework_halves, batches, E2E | `--isolated` and pairs, F(P); only the seeded file fails | COVERED |
| AC-3.2 | profile_agreement x2 | pairs equal `src/hooks/ruff.toml`; skips equal `[tool.bandit]` | COVERED |
| AC-4.1 | ignores_hidden, keeps_reporting, E2E | `--ignore=` present; absence untested | GAP (B1) |
| AC-4.2 | no_coverage_option, note_to_stderr, E2E | no `--cov*`; `tests/pytest` passes | COVERED |
| AC-4.3 | e2e_keeps_target_options | no `-o addopts=` | COVERED (C7) |
| AC-5.1 | reports_under_reports, E2E | every report under R; porcelain empty | COVERED |
| AC-6.1 | mode_read_once x2 | stand-in called once | COVERED (C3) |
| AC-6.2 | unreadable_state x2 | exit non-zero, reason, nothing recorded | COVERED |
| AC-6.3 | committed_states_list, absent_or_no_clone | `CHECKS` listing; one stderr line | COVERED |
| AC-7.1 | missing_tool_pip, missing_pytest_pip | pip named; prohibition untested | GAP (B3) |
| AC-7.2 | rule_8 rows, one branch | rows `untracked only`; 180 not in `SKIP_ISSUES` | COVERED |
| UB-1 | committed_states_list, committed_command, without_root_record | run_checks literal; run_tests from constants, 2 of 5 states | GAP (B2) |
| UB-2 | stops_no_other, fail_fast both modes, E2E | FAILED lists exactly the two ruff-check halves | COVERED |
| UB-3 | root_record_no_commit, configured_run | paths under the root | COVERED (C1) |

Verdict: NOT-READY (0 A, 3 B; 16 COVERED, 3 GAP)
