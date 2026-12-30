# Delta re-verification of AC-8.6: issue #99 client-contract suite, PR 205, head a238b6c0a9b9738eacd39815c2df462131ad43e6

Scope: AC-8.6 (earlier REFUTED, mutant M3f survived `66 passed`) and a regression check of 4a16576 and a238b6c. Every
local run is `venv/Scripts/python.exe scripts/run_tests.py test/test_client_contract_layout.py -k probe` from the
worktree, 19 items. No live scenario, forge suite or full suite ran locally; `claude` was not started; AWS was not
touched. Each mutant was applied by an anchor-counting applier (refuses unless each anchor occurs exactly as expected)
and reverted with `git checkout -- test/client_contract/runner_probe.py` in the same call that ran it.

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| CI | The head SHA is green in both workflows | wrapper `get-run`, `wait-run`, `ci grep` on 52573038315 and 52573038403 | FAILED-TO-REFUTE: `ci` 52573038315 `completed`/`success`, `client-contract` 52573038403 `completed`/`success`, both `head_sha` a238b6c = worktree HEAD; `verify (tests)` 8575 passed (8565 at 7da61f4, +10 = the new cases) and 1273 passed, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`; forge 53, forge-gitlab 50, installer-e2e 8+8, lint `All checks passed!`; probe step logs the runner-role identity, the `runner-probe` session `no error`, `The runner probe found no problem`, no `Probe problem` line; suite `4 passed`, 11 `CONTRACT-VERDICT` lines | reverify-ci.txt |
| BASE | The probe tests are green on the clean head | `-k probe` | FAILED-TO-REFUTE: `19 passed` | reverify-baseline.txt |
| M3f | AC-8.6: a probe whose three `except` branches `pass` fails a test | M3f re-applied | FAILED-TO-REFUTE: `10 failed, 9 passed`; each of the 10 new cases reports `main exited 0, not 1` and the missing error | reverify-mutants.txt |
| M3f-v/i/s | Each branch is guarded alone | one branch `pass` at a time (version, identity, session) | FAILED-TO-REFUTE: `4 failed`, `5 failed`, `3 failed`; every one of the 10 cases fails under at least one single-branch mutant | reverify-mutants.txt |
| M6a | `aws` exiting non-zero is a problem | `_aws` drops its `returncode != 0` raise | FAILED-TO-REFUTE: `2 failed` (version and identity exits-non-zero) | reverify-mutants.txt |
| M6b | An identity that is no JSON is a problem, not an empty identity | `_caller_identity` returns `{}` on `ValueError` | FAILED-TO-REFUTE: `1 failed` (the-identity-is-no-json: exit 0, no error, `identity_problem` called 1 times, not 0) | reverify-mutants.txt |
| M6c | No check is skipped because an earlier one gave a problem | `main` returns before the session when `problems` is non-empty | FAILED-TO-REFUTE: `10 failed` (8 new cases, 2 of the older exit test): `session_builder.start was called 0 times` | reverify-mutants.txt |
| M6d | The identity check is made after `aws --version` failed | `main` returns before the identity when `problems` is non-empty | FAILED-TO-REFUTE: `4 failed`: `the probe ran [['aws', '--version']]` | reverify-mutants.txt |
| M6e | `aws` that cannot start is a problem | `_aws` answers `OSError` with an empty exit-0 run | FAILED-TO-REFUTE: `2 failed` (aws-cannot-start-for-its-version, no-input-can-be-had) | reverify-mutants.txt |
| M6f | `aws` that outlives its bound is a problem | `_aws` answers `TimeoutExpired` with an empty exit-0 run | FAILED-TO-REFUTE: `1 failed` (aws-version-outlives-its-bound) | reverify-mutants.txt |
| M6g | Each problem is logged as an error | `_exit_code` logs each problem at DEBUG | FAILED-TO-REFUTE: `10 failed`; only the summary line is at ERROR | reverify-mutants.txt |
| M6h | The logged error names what failed | each `except` appends a fixed text | FAILED-TO-REFUTE: `10 failed`: no error holds the command or the session's message | reverify-mutants.txt |
| VAC | The new test is not vacuous | Read `test_the_probe_exits_1_when_an_input_of_a_check_cannot_be_had`, `ProbeInputFailure`, `PROBE_INPUT_FAILURES`; Grep skip/xfail/deselect/`collect_ignore`/commented tests | FAILED-TO-REFUTE: every case asserts unconditionally the exit (`_exit_problems(expected=EXIT_FAILURE)`), a non-empty `logged` tuple against ERROR-level records only, `aws_runs == PROBE_AWS_RUNS`, one `start`, and both check counts; no case has an empty `logged`; no skip, xfail or deselection. M3f-v/i/s show that no case passes with its failure ignored, M6g that the ERROR-level filter applies, M6h that the named-text check applies | reverify-mutants.txt |
| FID | The fakes fail the way the probe's inputs fail | Grep `session_builder.py` for the raises | FAILED-TO-REFUTE: the recorder raises `FileNotFoundError` (an `OSError`), `subprocess.TimeoutExpired` and `ContractSessionError`; `session_builder` raises `ContractSessionError` (a `ContractSuiteError`) for a start that fails and for a session killed at its deadline | n/a (Grep) |
| COV | The probe lines my earlier report found unexecuted are exercised | the mutants above | FAILED-TO-REFUTE: the `OSError`, `TimeoutExpired`, non-zero, no-JSON and the three `main` `except` paths are each the target of a killed mutant (M6e, M6f, M6a, M6b, M3f-v/i/s), so each runs in an offline test and a test fails without its behaviour | reverify-mutants.txt |
| REG1 | 4a16576 weakens no existing assertion | `git show 4a16576 -- test/test_client_contract_layout.py`, removed lines | FAILED-TO-REFUTE: the removed lines are docstrings, `ProbeRecorder.run`'s `stderr`/`return` lines and `start`'s `return RecordedSession(run=run)`; with the new defaults (`aws_failures={}`, `session_failure=None`, `error=None`) they give the same values as before; no `assert` or `pytest.fail` line is removed; the older exit test is unchanged | n/a (git) |
| REG2 | No code changed after 7da61f4 except the test file; a238b6c is docs only | `git diff 7da61f4 HEAD -- test/client_contract/ test/fleet_support/ cdk/ .github/ scripts/ src/`; `--name-only` on code globs; `git diff --name-only 4a16576 a238b6c` | FAILED-TO-REFUTE: the first diff is empty (`runner_probe.py` byte-identical); the only code file changed is `test/test_client_contract_layout.py`; a238b6c touches `docs/aws-runner.md`, `docs/forLLMConsumption.md`, `docs/reports/fleet-keeper-design-2026-12-04.md` and `evidence/ci-verdict.txt` only | n/a (git) |

Refuted ids: none. The AC-8.6 refutation is cleared: a probe that ignores a missing `aws`, a failed or timed-out `aws`
run, an identity that is no JSON, or a session that cannot start or outlives its bound now fails
`test_the_probe_exits_1_when_an_input_of_a_check_cannot_be_had`. So does a probe that skips a later check, logs the
problem below ERROR, or logs a problem that does not name the failure.

Tree restored: after each of the 12 mutants, `git status --porcelain -- test/` printed nothing (`restored: []` in
reverify-mutants.txt). The tmp/ applier is deleted. `git status --porcelain` was empty at a238b6c when I started. While
this ran, another writer committed 4d81378 on top of a238b6c. That commit holds DL-017, `evidence/ci-verdict.txt`,
`tasks.md` and this verification's four files, including a first version of this report, which wrongly said no tracked
file was modified. 4d81378 changes no code: `git diff --name-only a238b6c HEAD -- test/ cdk/ scripts/ src/ .github/`
prints nothing. The only working-tree change left is this paragraph, corrected after that commit. Every line of
reverify-ci.txt that quotes a 40-hex SHA in double quotes carries the allowlist pragma (10 of 10).

VERIFIED AC-8.6
