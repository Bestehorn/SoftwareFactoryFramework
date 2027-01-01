# Verification iteration 02: issue #167 (tier S, one wave)

HEAD b4bfb23, unpushed. U = `python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_framework_update.py src/payload/test/test_fleet_keeper.py`; E = `python scripts/run_tests.py --workers 1 test/e2e/e2e_keeper_update.py -o addopts=`. Each mutant is one targeted edit of `stages/framework_update.py`, then U (survivors also E), then the saved bytes written back and the sha256 compared. `evidence/verify/iteration-02-mutant-<id>.txt` holds the diff, the complete output and the restore line. `iteration-02-mutant-<id>-e2e.txt` holds the E run.

## 1. Whole-suite verdict

Not graded. No CI run exists for an unpushed SHA, and the dispatch leaves the suite to the PR's CI. Baselines on the unmutated tree: U gave 78 passed both before and after the mutants (`iteration-02-baseline-unit-before.txt`, `-after.txt`), and E gave 1 passed (`iteration-02-baseline-e2e.txt`).

## 2. Mutants, by claim

| Claim | Command | Mutants killed (owning row) / survived | Result | Capture |
|---|---|---|---|---|
| AC-3 share at the stage's start (R1) | U | m06 (timeouts `[150.0, 135.9375]`, not `[112.5, 98.4375]`): `test_the_limit_is_a_share_of_what_remains_at_the_stage_start` | FAILED-TO-REFUTE | m06 |
| AC-3/DL-012 no outcome without a step (R2) | U | m10, u1 (branch removed: AttributeError, tick failing): `test_no_check_starts_once_an_earlier_check_spent_the_limit`; l2 (a step starts with 0 s left): that row, `..._the_limit_is_spent`, `..._the_tick_has_expired` | FAILED-TO-REFUTE | m10, u1, l2 |
| AC-5/DL-013 first line (R4) | U | m42 adapted (literal first line), s1 (stream unstripped), f1 (line unstripped), f2 (last line; also `test_the_snapshot_and_status_show_the_outcome`): `test_the_line_is_the_first_line_holding_more_than_white_space` | FAILED-TO-REFUTE | m42, s1, f1, f2 |
| AC-1/DL-007 untold script (R5) | U | r5a (`except OSError` answers True), r5b (try removed: PermissionError, tick failing): `test_a_script_whose_existence_cannot_be_told_is_not_checked`. The `str` branch is removed, so that question is moot | FAILED-TO-REFUTE | r5a, r5b |
| AC-3/DL-011 decoding, no line | U | s2 strict (UnicodeDecodeError), s3 latin-1 (the WARNING lacks the replaced stderr), s4 None branch removed (AttributeError): `test_a_failing_step_leaves_the_tick_healthy`; f3 (own text for an empty stdout): that row and `test_no_other_exit_runs_the_file_step` | FAILED-TO-REFUTE | s2, s3, s4, f3 |
| UB-4 the stage writes no file (R3) | U, E | m47 adds `fleet/host/update-check.json`, w1 rewrites `.claude/agent-state/fleet/events.jsonl`, w2 removes `.../fleet/issues.json`: all killed by `test_the_stage_writes_no_file`. Survived: w3, w4 | REFUTED (R8) | m47, w1-w4, w3-e2e, w4-e2e |
| AC-3 the limit of every tick | U, E | survived: l1 | REFUTED (R6) | l1, l1-e2e |
| AC-3 WARNING names the stderr of a timed-out step | U, E | survived: t1 | REFUTED (R7) | t1, t1-e2e |

Every kill fails on the row's `assert not problems` with an `AssertionError` that names the clause (the `E   AssertionError:` lines of each capture).

## Refutations

- R6 AC-3 ("`TIME_SHARE` of `tick.remaining()` at the stage's start", in each tick) and AC-1 ("keeping no ... record of its own"): mutant l1 keeps the first tick's `ends_at` in a module-level list and reuses it in every later tick. It gives U 78 passed and E 1 passed. `test_every_tick_runs_the_check` is the only row with two ticks that run a check. It bounds each timeout only through `timeout_problems` (0 < timeout <= limit) and calls no `timeouts_problems`. So the second tick's timeout passes as what is left of the first tick's limit. In a `keep` run, no check starts once the first tick's limit has passed. E runs each `fleet.py tick` in a process of its own, so every tick there is a first tick.
- R7 AC-3 ("a step that printed no line is logged at WARNING naming ... its standard error"), for a step that outlives its timeout: mutant t1 passes `stderr=None` in place of `error.stderr`. It gives U 78 passed and E 1 passed. The double's `timeout_expired` raises `subprocess.TimeoutExpired(cmd=..., timeout=...)` with no `stderr`, and the case `h-check-timed-out` expects an empty `WarnedStep.stderr`. No row gives a timed-out step a standard error. The installed Python 3.14 `Lib/subprocess.py` `run` sets `exc.stdout, exc.stderr = process.communicate()` on Windows before it re-raises, so a real timed-out step does carry one.
- R8 UB-4 ("the keeper ... write[s] only under `<host root>/fleet/` and the projects' fleet state directories; the stage writes no file"):
  - Mutant w4 writes a file outside `tmp_path` on every tick. Its capture records that the file existed after the run; it was then deleted.
  - Mutant w3 writes `<host root>/fleet/host/update-check.tmp` and removes it within the stage.
  - Each gives U 78 passed and E 1 passed. Both UB-4 rows compare `fx.tree_bytes(root=tmp_path)` at two instants, so a write outside `tmp_path`, or a write the stage undoes before the later reading, passes both rows.
  - The rework's row does kill a persistent file under `tmp_path` that is added (m47), rewritten (w1) or removed (w2).

## 2b. The rework's test diff

`git diff f889e72 b4bfb23 -- src/payload/test` shows 321 insertions and 10 deletions. The deletions are six docstring lines, each restated (DL-013's rule, the `OSError` row, "writes no file"), and the old `limit_of`. Its replacement `limit_of(spent=0.0)` answers the same value at its default. No assertion and no checking helper was removed or weakened.

## 3. Vacuity

A Grep of `test_fleet_framework_update.py` for `pytest.mark`, `pytest.skip`, `xfail`, `importorskip`, a commented-out `def test_`, `deselect` and `collect_ignore` finds no match. `git diff --stat f889e72 b4bfb23` lists only `change.md`, `decision-log.md`, `rework-1.txt`, the stage and the test module, so no config and no conftest changed. Each of the five new rows ends in `assert not problems` and fails under at least one mutant: r5a, m06, m10, m42, m47. FAILED-TO-REFUTE.

## 4. Red for the right reason

Iteration 01 graded `evidence/red/wave-1.txt`: every failure there is an AssertionError. The rework's five rows have no red capture because they pin behaviour the stage already had. Their falsification is the set of mutant runs in section 2, and every one of those fails on an assertion. None is an ImportError, a collection error or a fixture error. FAILED-TO-REFUTE.

## 5. Coverage of the change

`iteration-02-coverage.txt` (branch coverage from U): `stages/framework_update.py` has 106 statements with 0 missed and 20 branches with 0 partial, so it is at 100%. `checkable`'s `except OSError` now runs. The unreachable `str` branch and the `if stripped:` false path are gone. `stage.py` misses 136 and 146-147, and `commands/status.py` misses 152-153 and 208. These are the same lines as in iteration 01, and all of them are outside the diff. FAILED-TO-REFUTE for line and branch coverage. R6 to R8 are lines that do run but whose values no row asserts.

## Tree

Every mutant capture records "restored byte for byte: True", with sha256 `f257f778...` both before and after. Only `framework_update.py` (LF in tree and index) was mutated; the CRLF files `stage.py` and `status.py` were not touched. After the runs:

- `git diff --stat` is empty and `git ls-files --eol` is unchanged.
- `tmp/` is removed; it did not exist before.
- No `.coverage` remains: the harness removed the one the coverage run wrote.
- The w4 file is deleted.
- Nothing was committed. The only new files are the `iteration-02-*.txt` captures and this report.

Verdict: REFUTED R6 R7 R8
