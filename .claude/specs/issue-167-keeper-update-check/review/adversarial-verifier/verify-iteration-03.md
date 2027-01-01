# Verification iteration 03: issue #167 (tier S, one wave)

HEAD beb7b20, unpushed. U = `python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_framework_update.py src/payload/test/test_fleet_keeper.py`; E = `python scripts/run_tests.py --workers 1 test/e2e/e2e_keeper_update.py -o addopts=`. Per mutant: the stage's working bytes checked equal to HEAD's blob, exact text edits, U (E too for a U survivor and for n2), the saved bytes written back and the sha256 compared, the stage's `.pyc` deleted around the run, and the failed rows re-run on the restored tree. Captures: `evidence/verify/iteration-03-*.txt`.

## 1. Whole-suite verdict

Not graded. `git rev-parse @{u}` gives "no upstream configured", and there is no `refs/remotes/origin/issue-167-keeper-update-check`, so no CI run exists for this SHA. F.1 records it after the push. Baselines on the unmutated tree: U 80 passed before and after the mutants (`baseline-unit-before`, `-after`), and E 1 passed (`baseline-e2e`).

## 2. R6-R8: the iteration-02 mutants re-applied byte for byte

| Id | Iteration 02 | Now: failing row and assertion | Restored | Result |
|---|---|---|---|---|
| l1 (R6) | U 78 passed | `test_every_tick_runs_the_check` "timeouts are [150.0, 90.0], not ... [150.0, 150.0]"; `test_each_tick_takes_a_limit_of_its_own` "[112.5, 52.5], not ... [112.5, 150.0]" | 2 passed | FAILED-TO-REFUTE |
| t1 (R7) | U 78 passed | `test_a_failing_step_leaves_the_tick_healthy` "no WARNING record names ...h-check-timed-out ... and the standard error" | 1 passed | FAILED-TO-REFUTE |
| w3 (R8) | U 78 passed | `test_the_stage_makes_no_write_while_it_runs` "while the stage ran it made the writes [FileWrite(... 'Path.write_text' ... fleet\host\update-check.tmp ...)]" | 1 passed | FAILED-TO-REFUTE |
| w4 (R8) | U 78 passed | the same row: `Path.write_text` of `tmp/verify-w4-outside.json`, outside `tmp_path` | 1 passed | FAILED-TO-REFUTE |

Every failure is an `AssertionError`. R6, R7 and R8 are closed.

## 3. Fresh mutants, by criterion

Each mutant edits an expression or statement that `run(tick=...)` reaches, or adds a write there through an API this package writes with: `Path.write_text`, `open`, `tempfile`, `hooklib.write_json_atomic` or `mkdir`. Every kill is an `AssertionError`, and every killed row passes again on the restored tree.

| Claim | Mutant: killed by | Result |
|---|---|---|
| AC-1 | a1, marker options read at import: `test_only_an_available_project_with_the_script_is_checked` (the argv lacks `-X` and the marker). a2, `exists()` for `is_file()`: `test_a_script_whose_existence_cannot_be_told_is_not_checked` ("no Path.is_file ... was asked"). a4, only the first checkable entry served: 4 rows ("the steps run were ...") | FAILED-TO-REFUTE |
| AC-3 | l3, the first tick's span reused: `test_each_tick_takes_a_limit_of_its_own` ("[112.5, 112.5], not ... [112.5, 150.0]"). t2, the WARNING names `error.output`; o3, serving stops after a check that raised; n1, `errors="ignore"`: all three by `test_a_failing_step_leaves_the_tick_healthy` | FAILED-TO-REFUTE |
| AC-3, equivalent | a5 (the early `return` in `run` removed) survives U and E. It is equivalent: `TimeLimit.left()` is `max(0, ends_at - tick.monotonic())`, and 0 once `expired` is set; `tick.monotonic` is `time.monotonic()` (`loop.py`, the running keeper's clock); `run_step` starts nothing when `left()` is 0. Once one step is refused, every later step is refused and no outcome is recorded | FAILED-TO-REFUTE |
| AC-5 | t3, standard error in the timed-out line: failing-step row ("the line ... holds the step's standard error"). e1, standard error's first line as the line: `test_no_other_exit_runs_the_file_step` and the failing-step row | FAILED-TO-REFUTE |
| AC-1/AC-3, double fidelity | n2, `input=b""` beside `stdin=DEVNULL`: U 80 passed, because `RunDouble` accepts any keyword. E 1 failed: "stage framework-update: ValueError: stdin and input arguments may not both be used.", the tick `failing` and `update_check` null | FAILED-TO-REFUTE (E) |
| UB-4 | w5, builtin `open(..., "w")` outside `tmp_path`, then unlinked; w6, `NamedTemporaryFile` under `fleet/host`, deleted on close; w7, `hooklib.write_json_atomic` outside `tmp_path`; w8, `mkdir` of `fleet/host/update-check`, which no tree reading sees; w9, a write on the WARNING path alone. All five are killed by `test_the_stage_makes_no_write_while_it_runs` | FAILED-TO-REFUTE |
| UB-1, UB-3, UB-5 | The diff holds no `framework_update_check.py`, `framework_update_issue.py`, `clients/` or `prompts/` file. The `test_fleet_keeper.py` hunk is the two module lists and the docstring that names them | FAILED-TO-REFUTE |

## 4. Scan of the new rows

- `test_each_tick_takes_a_limit_of_its_own` and `test_every_tick_runs_the_check` pin exact timeouts through `timeouts_problems`. l1 and l3 fail them.
- The double `timeout_expired` raises `TimeoutExpired(output=b"", stderr=<bytes>)`. This matches Python 3.14.2 `Lib/subprocess.py` `run`, which on Windows runs `exc.stdout, exc.stderr = process.communicate()` after `process.kill()` and then re-raises. POSIX can carry None there; `stream_text` answers "" for None, and that branch runs in the `OSError` case.
- The write spy arms around `module.run`. `loop.py` `run_stage` looks up `module.run(tick=tick)` when it calls it, so the wrapper takes effect. The row asserts that the spy recorded the project-state stage's writes, and w3 to w9 show that it records the stage's own writes.
- `RunDouble` validates no arguments and keeps no time, unlike `subprocess.run`; n2 shows that E closes that gap.
- Neither `test_fleet_framework_update.py` nor `e2e_keeper_update.py` holds `pytest.mark`, a skip, `xfail`, `importorskip`, a deselect, `collect_ignore` or a commented-out `def test_` (Grep). No config, conftest or workflow file is in the diff. The module has 22 rows: 21 end in `assert not problems`, and `test_exit_available_is_the_checks` asserts directly twice.
- Rework 2's deleted lines (`git diff b4bfb23 beb7b20`): restated docstrings, the stderr-less timeout double, one re-issued `calls_problems`. No assertion weakened. FAILED-TO-REFUTE.

## 5. Red for the right reason

Rework 2 changed no stage code: `git diff --stat b4bfb23 beb7b20` lists only the test module and spec files. So its rows have no red capture, and their falsification is section 2. Each re-applied mutant fails its row on an `AssertionError`, and none fails on an import, collection or fixture error. FAILED-TO-REFUTE.

## 6. Coverage of the change

From `iteration-03-coverage.txt`:

- `stages/framework_update.py`: 106 statements with 0 missed and 20 branches with 0 partial, so it is at 100%.
- `stage.py` misses 136 and 146-147. Its diff hunks are new lines 38-44, 114-119, 179-194, 198-199, 206 and 238.
- `commands/status.py` misses 152-153 and 208. Its diff hunks are 19-23, 76, 87, 137-142 and 217-232.

Every missed line is outside the diff. The run's exit 1 is the `--cov-fail-under=80` gate over all of `src` (78.04%). FAILED-TO-REFUTE.

## Observation outside the diff (not graded)

In the first w3 run (its capture was regenerated), `test_fleet_keeper.py::test_status_snapshot_round_trips` failed once: "second: write_status answered False, not True", logged as "status snapshot ...\status.json not written". That row calls `snapshot.write_status` and runs no stage. It passed on the immediate re-run and in the 27 other U runs of this iteration. The orchestrator routes it (`issue-filing-discipline.md`).

## Tree

- Every capture records "restored byte for byte: True", with sha256 `f257f778...` both before and after.
- Only `framework_update.py` (LF in tree and index) was mutated; the CRLF files `stage.py` and `status.py` were not touched.
- `git diff --stat` is empty.
- `tmp/` and the `.coverage` my run wrote are removed.
- The files w4, w7 and w9 wrote are deleted; w5 unlinked its own.
- Nothing was committed. `git status --porcelain` shows only the 26 `iteration-03-*.txt` captures and this report.

VERIFIED
