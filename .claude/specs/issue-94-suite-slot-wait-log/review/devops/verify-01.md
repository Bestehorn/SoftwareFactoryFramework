READY — CLEAN (0 A, 0 B)

# DevOps / IaC verify review — issue #94, PR 150, head 748e386b56cc00d782f36c38178a13126e7e2694

Not applicable still holds: no CDK, IAM, account, region or deploy stage. `git diff --stat origin/main...HEAD` touches
`src/payload/scripts/suite_semaphore.py`, `src/payload/test/test_suite_semaphore.py` and the spec directory only. The
same command restricted to `prompts clients templates config scripts .github pyproject.toml` prints nothing.

## Checked and clean

- **The run is this SHA's, and it is green.** `wait-run 51285847687` returned
  `{"run_id": 51285847687, "status": "completed", "conclusion": "success", ...}` with exit 0. `ci runs --sha 748e386b...`
  returned `"id": 51285847687 ... "head_sha": "748e386b56cc00d782f36c38178a13126e7e2694", "event": "pull_request", <!-- pragma: allowlist secret -->
  "status": "success"`. `get-jobs` returned all seven jobs `completed success`, `verify (tests)` among them
  (`158424484380`).
- **The end-to-end row ran and passed in `verify (tests)`.** These lines come from `ci grep` on that job:
  - `run_tests: ... -m pytest -ra --tb=short --continue-on-collection-errors -n auto --cov=src --cov-report=term-missing
    ... --junitxml=reports/junit.xml`. No path is given, so the whole testpaths set runs, and `-ra` reports skips.
  - `======================= 6234 passed in 140.61s (0:02:20) =======================`. Nothing failed, was skipped or
    xfailed. A search for `SKIPPED|XFAIL` found no hit.
  - The merge-base main run 51282890758 (fe38c71, the PR's base) has `6202 passed in 137.39s`. The difference, 32, is
    the 32 items the new module collects locally (`evidence/green/wave-3.txt`: `2 workers [32 items]`, `32 passed`).
  - `src/payload/test/test_suite_semaphore.py  991  9  99%  413, 505, 611-612, 654, 685, 706, 854, 902`. The
    end-to-end function and its final asserts are not in the missing list, so its body ran through to the last
    assert. Line 505 (`pytest.fail` in `_wait_until`) and line 685 (`child.kill()` in `_spawned`) did not run: no
    wait timed out, and no child had to be killed. Main has not changed since the merge base, so the PR merge ref's
    test file is the head's, and these line numbers match it.
- **Every child is bounded and reaped.**
  - `_child` is `subprocess.run(..., timeout=CHILD_TIMEOUT_SECONDS)`.
  - `_spawned` kills a child that is still running in its `finally` (`if child.poll() is None: child.kill()`), then
    reaps it with `child.wait(timeout=CHILD_TIMEOUT_SECONDS)`.
  - In the end-to-end row, the holder runs `run --timeout 60`. Its command, `HOLD_UNTIL_RELEASED`, raises
    `SystemExit` once its own deadline passes, which covers the grandchild that a kill of `run` does not reach. The
    waiter runs `run --timeout 60`.
  - The AC-4.1 probe (`HELD_LOCK_PROBE`) polls the release file only `while ... time.monotonic() < deadline`.
  - Every `_wait_until` is bounded by its deadline.
  - So the iteration-1 B1 fix is in the code, not only in the spec.
- **The verify job did not slow down.**
  - `get-jobs --timing`: `verify (tests)` `[wall=172s]` on this run, against `[wall=173s]` on 51282890758 and
    `[wall=199s]` on 51267095954. Inside the job, pytest went from 137.39 s to 140.61 s.
  - `verify (security)` took `243s` here, against `207s` and `138s` on those two runs. It runs only `bandit` and
    `detect-secrets` (`scripts/run_checks.py` `CHECKS`), never pytest, and this diff changes neither its command nor
    its configuration.
- **Reaching projects is unchanged.** `prompts/update.txt` is not in the diff. Its item 7 still says "Install
  `scripts/suite_semaphore.py` from its template ... `python scripts/suite_semaphore.py selftest` proves the slots work
  there". `selftest` still passes:
  - `evidence/green/wave-3.txt` has `suite_semaphore selftest: 6 passed, 0 failed`.
  - `test_selftest_passes` is among the 6234 that passed.

  The only importer of the module is `run_tests.py`, which takes only `suite_slot`
  (`from suite_semaphore import suite_slot`). A search of all `*.py` files for `_try_lock` or `_unlock` finds only the
  installed toolchain copy (still the old module) and the test's `PRIVATE_LOCK_PAIR` assertion, so the rename breaks
  no caller in this tree. No setup or update prompt installs the new test file into projects.
- **A failed log write is observable.**
  - `_append_wait_record` logs `logger.warning("suite_semaphore: could not append a wait record to %s: %s", ...)`.
    `_rotate_wait_log` logs `"could not rotate the wait log"`. Neither raises.
  - Neither `src/payload/scripts/suite_semaphore.py` (whose `main` and `cmd_run` configure nothing) nor
    `src/payload/scripts/run_tests.py` configures logging: a search for `logging|basicConfig` hits only the import and
    `getLogger` in `suite_semaphore.py`. So Python's `logging.lastResort` handler writes the WARNING to `sys.stderr`
    (docs.python.org/3/library/logging.html#logging.lastResort).
  - CI coverage of `suite_semaphore.py` lists `116-120, 237, 282, 288-289, 309-310, 342-343, 427, 438, 454-456,
    462-522, 544, 548` as missing. Nothing in `_take_log_lock`, `_append_wait_record` or `_rotate_wait_log` is in that
    list, so both warning paths ran in-process. The two failure rows assert exactly one WARNING that names
    `waits.jsonl` and nothing on stdout.
  - `try_lock` and `unlock` swallow every `OSError`. `_rotate_wait_log` catches `OSError`, and the append's `OSError`
    becomes the warning. So the `acquired` record, which sits outside the `try`, cannot make `acquire` raise with the
    slot held.
- **Disk use is bounded.** The log is rotated at or over `WAIT_LOG_MAX_BYTES = 1024 * 1024` into the single
  generation `waits.jsonl.1`, under `waits.lock`. Without the log lock, a record is appended without rotation, and on
  Windows a held handle can stop a rotation. design § Residuals already states that growth. CI's own `run_tests.py`
  takes a free slot on its first pass, and a first-pass slot writes nothing (`_record_wait` returns when
  `wait.started is None`), so the runner gains no file.
- **Rollback is a revert.** The change is two product files. The reverted module reads only `cap`, `slot-<n>.lock` and
  `slot-<n>.info`, and ignores `waits.jsonl`, `waits.jsonl.1` and `waits.lock`. Neither the installed toolchain copy
  nor any other file imports `try_lock` or `unlock`. A revert therefore needs no data migration, and it reaches the
  toolchain the way the change does, by release and promotion (design § Operability).

## Findings

### C1 — T6's "reported passed" for the end-to-end row can only be shown indirectly in the CI log
Severity: C
Location: tasks.md T6 (closing checks)
Defect: Under `-n auto` without `-v`, the `verify (tests)` log names no row. The wrapper has no artefact download, so
the uploaded `checks-tests` junit file cannot be quoted. The row's pass is therefore shown by the log's aggregate
lines, not by its name.
Proposed-edit: T6's evidence capture quotes the three lines above: `6234 passed` with no skip, the delta of 32 against
run 51282890758, and the coverage line on which the end-to-end function is not missing. No task text changes.
