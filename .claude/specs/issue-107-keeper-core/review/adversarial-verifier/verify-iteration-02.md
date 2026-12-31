# Adversarial verification, issue 107 (keeper core), iteration 02 (delta)

Branch issue-107-keeper-core, HEAD b444a1cdfd9ed9a3e9399c90e8d9c180ddcdb2a2, platform win32 (`os.name` nt). Scope: the
four survivors of iteration 01 (R1 to R3) and the rows commit b444a1c adds. Captures: `evidence/verify/reverify-02-*`.

## 1. Whole-suite verdict: PENDING
`git ls-remote --heads origin issue-107-keeper-core` printed nothing (exit 0): the branch is not pushed, so no CI run
exists; the full suite was not run locally. The CI verdict on the pushed SHA is pending.

## 2. The four survivors, re-applied as iteration 01 recorded them
Each mutation was applied alone, `python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_keeper.py` was
run (58 rows), and the file was restored with `git -c core.autocrlf=false checkout -- <file>`; each restored SHA-256
equals the original iteration 01 recorded (capture tail). Every kill is an `AssertionError`.

|claim|mutation|command result|failing row|capture|result|
|---|---|---|---|---|---|
|R1 AC-5.2 (D3)|W1-m6 `import_checked`: location check removed|2 failed, 56 passed|hooks_from_another_location_are_refused, fleet_py_refuses_shadowed_hooks|reverify-02-r1.txt|FAILED-TO-REFUTE|
|R2 AC-1.4 (D6)|W2-m5 `forwarder.forward`: `return None`|1 failed, 57 passed|a_delegation_ignores_interrupts_and_forwards_sigterm|reverify-02-r2-m5.txt|FAILED-TO-REFUTE|
|R2 AC-1.4 (D6)|W2-m6 `handed_over`: SIG_IGN to `default_int_handler`|1 failed, 57 passed|ditto|reverify-02-r2-m6.txt|FAILED-TO-REFUTE|
|R3 AC-3.1 (D9, D10)|W4-m12 `project_state.run`: `if failures` to `if False`|1 failed, 57 passed|a_failed_project_fails_the_stage_and_the_tick|reverify-02-r3.txt|FAILED-TO-REFUTE|

Green on the restored tree: 58 passed, exit 0 (`reverify-02-green-after-restore.txt`).

## 3. The new rows: what kills, and on which platform
- `test_hooks_from_another_location_are_refused` asserts a `HooksImportError` whose message names `.claude/hooks` and
  the `scripts/<module>.py` the import found. Under W1-m6 both cases report `load accepted hooklib from
  ...\scripts\hooklib.py, which is not the chosen ...\.claude\hooks` (and the same for `supervisor`).
- `test_fleet_py_refuses_shadowed_hooks`: `cli.EXIT_FAILED` is 1, the status a traceback also exits with, and under
  W1-m6 its exit-status assertion did not fire. The row fails on its other assertions: the standard error names neither
  `.claude/hooks` nor `scripts\hooklib.py`, and it is a traceback (`ModuleNotFoundError: No module named
  'suite_semaphore'`: the accepted copy runs on and the copy root holds no `suite_semaphore.py`). The row asserts the
  logged refusal and its naming, so it is not vacuous; the exit status alone would not distinguish the mutant.
- `test_a_delegation_ignores_interrupts_and_forwards_sigterm` on Windows: its fourth case, this platform's `signal`
  module with `os.name` nt, takes the nt branch and cannot see W2-m5. W2-m5 is killed on Windows by the two doubled
  cases `posix, SIGBREAK defined` and `posix, SIGBREAK undefined`: `release.os` is an `OsNameDouble` of `posix`, so
  `handed_over` installs the forwarder, `DelegatedChild.wait` calls it, and `sent` is `[]`, not `[15]`. The row is not
  a platform no-op. W2-m6 is killed by all four cases, the real Windows module included (`SIGINT was handled by
  <built-in function default_int_handler>, not SIG_IGN`, and SIGBREAK the same).
- `test_a_failed_project_fails_the_stage_and_the_tick`: under W4-m12 five assertions fire: `run_one` answered
  `healthy`, the mode is `running` not `safe`, the stage result is `ran` not `error`, the tick's errors are `[]`, and
  the stage raised nothing. Each is the behaviour AC-3.1 and D10 distinguish, not an exit status.

## 4. The rework diff (`git diff 1c73bbe..b444a1c -- src/payload/test`)
The removed lines are docstring text, the signatures of `ForgeScript.__init__` and `fake_forge`, and
`if self.failure is not None:`, replaced by `if self.failure is not None and self.refuses(project=project):`, which is
the same condition when `failing` is None; the one caller passing `failing=` is the new row
(`test_fleet_keeper.py` `outage_host`). `RecordingSignal` gains `default_int_handler` and nothing else changes in it.
No skip, xfail, `pytest.mark`, `importorskip` or `collect_ignore` was added (grep over the added lines: no match), and
`test_fleet_keeper.py` holds no skip or xfail marker. No assertion was removed or relaxed. The source is untouched:
`git diff --stat 1c73bbe..b444a1c -- src/payload/scripts src/hooks` printed nothing.

## 5. Iteration 01's unexecuted lines under R1 to R3
`reverify-02-coverage.txt` (`run_tests.py --workers 1 --coverage src/payload/test/test_fleet_keeper.py --cov-branch`,
58 passed; its exit 1 is the `--cov-fail-under=80` gate on the total over `src`, 76, not a test):
- `release.py` 100%, no partial branch: `forwarder.forward`'s body and `handed_over`'s POSIX branch now run.
- `stages/project_state.py` 100%: `run`'s failure path now runs.
- `installed_hooks.py`: the foreign-location refusal of `import_checked` now runs. Still missing: 146->145, 148,
  156-158, 173->175, 179 (`path_position` with no `sys.path` entry, an import that raises, `undo_load`'s restore
  branches): the lines iteration 01 recorded and classed as defensive; none was listed under R1 to R3.

No line iteration 01 named under R1 to R3 is still unexecuted.

## Tree restored
`git diff --stat -- src test .github` printed nothing (exit 0), after the last restore and the green run. `git status
--porcelain` lists the six `reverify-02-*` captures and `.claude/specs/issue-107-keeper-core/evidence/REPORT.md`, an
untracked file this verifier did not write: it appeared during this run; it was read, not used for grading, and not changed.
`tmp/` is empty; `.kiro/` was not touched; nothing was committed.

Refuted ids: none. CI verdict: pending the first push.

Verdict: VERIFIED
