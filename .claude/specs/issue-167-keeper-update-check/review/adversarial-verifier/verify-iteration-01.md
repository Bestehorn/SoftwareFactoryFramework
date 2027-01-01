# Verification iteration 01: issue #167 (tier S, one wave)

HEAD fa3569a, unpushed (`git rev-parse @{u}`: no upstream configured). Captures under `evidence/verify/`. U = `python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_framework_update.py src/payload/test/test_fleet_keeper.py`; E = `python scripts/run_tests.py --workers 1 test/e2e/e2e_keeper_update.py -o addopts=`. Each of 59 mutants: one targeted edit, U (or E), the saved bytes written back, the sha256 compared. Mutant k's diff, its complete output and its restore line are in `mutant-k.txt`.

## 1. Whole-suite verdict

Not graded. No CI run exists for an unpushed SHA, and the dispatch leaves the suite to CI after the push. Baselines on the unmutated tree: U 73 passed before and after the mutants (`baseline-unit-before.txt`, `baseline-unit-after.txt`); E 1 passed (`baseline-e2e.txt`).

## 2. Mutants, by claim

| Claim | Command | Mutants killed (owning row) / survived | Result | Capture |
|---|---|---|---|---|
| AC-1 | U | 18 text=True, 19 stdin, 20 env (also `test_keeper_imports_and_calls_only_what_it_may`), 21 check=True, 22 shell, 23 no marker, 24 cwd, 25 script path, 26 unavailable served, 27 no script served, 57 stderr not piped: `test_only_an_available_project_with_the_script_is_checked`; 28 forge pass only, 29 own cadence: `test_every_tick_runs_the_check`; 31 CLASS observe: `test_the_stage_is_held_after_a_failure_and_in_safe_mode`; 32 ORDER -1: `test_the_stage_meets_the_contract`; 30 reversed order: call order in the AC-3 rows | killed; coverage gap R5 | mutant-18..32, 57; coverage.txt |
| AC-2 | U | 1 file after any exit: `test_no_other_exit_runs_the_file_step`; 3 no file on 10, 34 no `file` argument, 45 adapter called: `test_available_files_the_update_issue_in_the_same_tick`; 33 EXIT_AVAILABLE 11: `test_exit_available_is_the_checks` | FAILED-TO-REFUTE | mutant-1, 3, 33, 34, 45 |
| AC-3 | U | 4, 5 (timeouts `[150, 140.625, ...]`, `[150.0]*4` vs `[150, 131.25, 112.5, 93.75]`), 7 `time.monotonic`: `test_each_timeout_is_what_is_left_of_the_limit`; 8: `..._tick_has_expired`; 9, 11: `..._limit_is_spent`; 12-17, 35-40 (WARNING missing, at INFO, without stderr, without full path; strict decode makes the tick `failing` with UnicodeDecodeError; OSError, TimeoutExpired or exit 1 raised; -1 for a raised step; cause or status unnamed): `test_a_failing_step_leaves_the_tick_healthy`. Survived: 6, 10 | REFUTED (R1, R2) | mutant-4..17, 35..40 |
| AC-4 | U, E | 2 file on 13: `test_off_runs_no_file_step`; 58 TIME_SHARE 0.0001 survives U and dies in E (`update_check ... 'the check step did not end within 0.0295713 s: TimeoutExpired'`, not exit 13 and the off line) | FAILED-TO-REFUTE | mutant-2, 58, 58-e2e |
| AC-5 | U | 41 last line: `test_the_snapshot_and_status_show_the_outcome`; 43 wall-clock `at`, 44 check outcome kept, 48 member missing, 49 extra member, 50 `{}` for unserved: snapshot assertions of the AC-1/AC-2/AC-5 rows; 52-55 update line after all, before, for null, without step: `test_status_writes_an_update_line_per_outcome` | FAILED-TO-REFUTE | mutant-41..55 |
| DL-013 | U | survived: 42 (literal first line, DL-013's rejected alternative) | REFUTED (R4) | mutant-42 |
| UB-1, UB-3 | diff | no change to `framework_update_check.py`, `framework_update_issue.py`, `clients/`, `prompts/`, `test_framework_update_*`; the `docs/framework-update-check.md` hunk is under "## Cadence" and adds the stage's name and path | FAILED-TO-REFUTE | §5 |
| UB-2 | U | 45 adapter called: AC-2 row | FAILED-TO-REFUTE | mutant-45 |
| UB-4 | U | 46 file in the project: `test_a_tick_writes_only_fleet_state`, `test_a_keeper_run_writes_only_fleet_state`; survived: 47 (file under `fleet/`) | REFUTED (R3) | mutant-46, 47 |
| UB-5 | U, diff | 56 project line dropped: status rows; diff adds to `snapshot_entry` and `StatusReport.lines` and removes nothing; `loop.py`, `runnable`, `--json` untouched. 51 (`reason` dropped) survives, but that line is outside the diff | FAILED-TO-REFUTE | mutant-51, 56 |

## Refutations

- R1 AC-3 ("TIME_SHARE of `tick.remaining()` at the stage's start"): mutant-6, `ends_at = tick.monotonic() + TIME_SHARE * 300.0`, gives 73 passed. No row moves the clock before the stage starts, so `remaining()` there always equals the whole deadline. A step limit taken from the whole tick passes every row.
- R2 AC-3/DL-012 ("a project left without a step has no outcome"): mutant-10 records an outcome when a check finds no time left, and gives 73 passed. coverage.txt shows `framework_update.py` line 209 (`serve`: `return False` after `checked is None`) never runs. In both rows that spend the time, the first project's check exits 10, so the stage stops at the file step and never reaches a check that cannot start.
- R3 UB-4 ("the stage writes no file"): mutant-47 writes `<host root>/fleet/host/update-check.json` every tick and gives 73 passed. The UB-4 row accepts any change under `fleet/`.
- R4 DL-013 (first line holding more than white space): mutant-42 gives 73 passed. No row prints a blank first line. The arc `136->134` (`first_line`'s `if stripped:` false path) is unreachable, because `stream_text` strips the stream before splitting it.
- R5 AC-1 coverage: `checkable`'s `except OSError: return False` (148-149) and `stream_text`'s `str` branch (127) run in no row (coverage.txt). With bytes capture the `str` branch is unreachable. The new lines of `stage.py` and `status.py` all run; their missing lines (`stage.py` 136, 146-147; `status.py` 152-153, 208) are outside the diff.

## 3. Vacuity

There is no skip, xfail, importorskip, mark, deselect or commented-out test in the new files. `pyproject.toml`, `test/e2e/pytest.ini` and the conftests are not in the diff. `pytest.ini` collects `e2e_*.py`, and CI's `e2e` job runs `run_checks.py --group e2e`. Every one of the 15 rows, the e2e and `test_keeper_imports_and_calls_only_what_it_may` failed under at least one mutant (mutants 31/32, 33, 1, 2, 3, 4, 8, 9, 13, 28, 41, 46, 52, 58-e2e, 20), so no row is unable to fail. FAILED-TO-REFUTE.

## 4. Red for the right reason

`evidence/red/wave-1.txt` (e10b1e0) has 16 failed and 57 passed, and the e2e 1 failed. The tests are unchanged at HEAD: `git diff --stat e10b1e0 fa3569a -- src/payload/test test/e2e` is empty. Every failure is an AssertionError. Fourteen fail in `fleet_keeper_fixtures.import_checked`'s "framework_update.py is not a file ... not written yet", the missing-module assertion that the test module docstring names. The status row fails on "update lines at [] ... at [6, 9]", the module-list row on "framework_update.py are missing", and the e2e on "no `update_check`". None is an ImportError, a collection error or a fixture error. FAILED-TO-REFUTE.

## 4b. The `# nosec` markers and DL-013 against the spec

nosec.txt: with the markers bandit reports no issues and 2 skipped. With `--ignore-nosec` it reports exactly B404 (line 41) and B603 (line 175), both Low. The markers are targeted, each carries a reason, and there is no blanket `# nosec`. This matches DL-002 (a fixed argv, no shell) and DL-013. ruff: All checks passed. DL-013's rule agrees with AC-5: it settles the blank-first-line case that AC-5's "first line" leaves open and adds no criterion. No test pins it (R4).

## 5. Diff against change.md § Files

`git diff --name-only origin/main...HEAD` lists the nine files of § Files plus the spec directory, and nothing else. The `test_fleet_keeper.py` diff touches only the two module lists and the docstring that names them (UB-5).

## Tree

Every capture records "restored byte for byte: True", and the harness ended with "all files equal their saved bytes". `stage.py` and `status.py` are CRLF in the working tree (LF in the index), so the saved bytes were written back; `git -c core.autocrlf=false checkout` would have made them LF. `git diff --stat` is empty, `git ls-files --eol` is unchanged, nothing was committed, `tmp/` is empty and `.coverage` was removed.

Verdict: REFUTED AC-1 AC-3 UB-4 DL-013
