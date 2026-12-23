# Tasks — issue #94: log suite-slot waits and export the slot lock primitive

Tier: M. Inputs: `requirements.md` and `design.md`. A TEST task writes, by test name, the rows of design
§ Acceptance Criteria Mapping that it names, with the oracles given in § Correctness Properties. The expected strings
(file names, field names, outcomes, the announce and timeout templates, the status lines) are the test module's own
literals, held in module constants (`coding-standards.md` rule 1).

These conventions apply to every wave:

- **One module.** All tests go in `src/payload/test/test_suite_semaphore.py`. It is loaded as design § Testing
  Strategy states (`ROOT` is `src/payload`) and has these helpers:
  - the autouse fixture that guards `default_lock_dir`
  - the fake clock
  - the scripted `try_acquire`
  - the `os` proxy
  - the fake `msvcrt` and `fcntl`
  - `_child`: a `sys.executable` child with a bounded `timeout` and `check=False`
  - `_wait_until`: a bounded poll in test code
- **Red for the right reason.** The test module reads a name the change adds only inside a test function, after an
  `assert hasattr(...)` that names it. Those names are `try_lock`, `unlock`, the `WAIT_LOG_*`, `FIELD_*` and
  `OUTCOME_*` constants, `BINARY_FLAG`, `_append_wait_record` and `_rotate_wait_log`. A subprocess row is red on its
  exit code or its output. No red run fails on collection, and every row from an earlier wave stays green in it.
- **No skip and no xfail.** The module is mypy-clean, because `mypy src` covers `src/payload/test/`.
- **One commit per wave.**

## Wave 1 — pin today's behaviour (characterization)

Capture, green only: `python scripts/run_tests.py src/payload/test/test_suite_semaphore.py`, run against the
UNCHANGED `src/payload/scripts/suite_semaphore.py`.

These rows are characterization tests. They describe today's behaviour, so they pass at once and this wave has no red
run. A row that fails is a wrong pin: fix the test, never the module. The capture is `evidence/green/wave-1.txt`, and
it is committed before the module is edited at all.

- [ ] T1 TEST: the pins (each row below)
  - `test_run_returns_the_command_exit_code`: in-process `main(argv=[...])`, with a command that exits with a chosen
    code, with and without `--label`.
  - `test_run_without_a_command_exits_2`: `run` and `run --` both exit 2, and stderr names "no command given after
    `--`".
  - `test_a_busy_slot_exits_75_and_runs_nothing`: an in-process holder holds the slot. A child `run --timeout 0`
    exits 75. Its stderr is today's timeout line naming the holder, and the marker file its command would create
    does not exist.
  - `test_status_names_each_holder_and_each_free_slot`: cap 2, with slot 0 held in-process. A child `status` prints
    today's header, held line and free line.
  - `test_help_lists_exactly_status_run_and_selftest`: `main(argv=["--help"])` exits 0 with `{status,run,selftest}`
    in its usage.
  - `test_the_waiter_announces_then_polls_and_reannounces`: the fake clock, with scripted refusals that span more
    than `ANNOUNCE_EVERY_SECONDS`.
  - `test_a_slot_writes_its_info_file_and_release_removes_it`.
  - `test_the_cap_file_overrides_the_default_within_bounds`.
  - `test_the_public_surface_keeps_its_signatures`.
  - `test_selftest_passes`: a child `selftest` exits 0, every check line is PASS, and the summary says "0 failed".
  - `test_run_tests_imports_suite_slot`.

  Files: `src/payload/test/test_suite_semaphore.py`. Depends: none. Validates: AC-5.1, AC-5.2, UB-1, UB-2, UB-3,
  UB-4, UB-5.

## Wave 2 — the public lock pair

Capture, red then green: `python scripts/run_tests.py src/payload/test/test_suite_semaphore.py`. In the red run the
T2 rows fail on their `hasattr` assertions or on a child's exit code, and every T1 row passes.

- [ ] T2 TEST: the lock-pair rows
  - `test_the_lock_pair_is_public_and_keyword_only`.
  - `test_try_lock_on_windows_uses_msvcrt_locking` and `test_try_lock_elsewhere_uses_fcntl_flock`: both run on every
    platform, with the fake module injected as design § Testing Strategy states.
  - `test_the_slots_holders_and_log_lock_through_the_pair`: the spies see `try_acquire`, `release` and `holders`,
    plus the AST scan of `SCRIPT`.
  - `test_a_held_lock_refuses_another_process_at_once`: a subprocess row, measured against the test constant
    `NON_BLOCKING_BOUND_SECONDS`.

  Files: `src/payload/test/test_suite_semaphore.py`. Depends: T1. Validates: AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-4.1,
  AC-5.4 (the injected platform branches).
- [ ] T3 IMPL: design D1
  - `try_lock(*, fd)` and `unlock(*, fd)`, with today's bodies, reading `sys.platform` at each call.
  - `_try_lock` and `_unlock` deleted.
  - `SuiteSlot.try_acquire`, `SuiteSlot.release` and `holders` call the pair with `fd=`.
  - the docstring's `USAGE` line, with the dedicated-lock-file sentence.

  Files: `src/payload/scripts/suite_semaphore.py`. Depends: T2. Validates: AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-4.1.

## Wave 3 — the wait log

Capture, red then green: `python scripts/run_tests.py src/payload/test/test_suite_semaphore.py`. The green capture
also runs `python src/payload/scripts/suite_semaphore.py selftest`. In the red run every T4 row fails: on a `hasattr`
assertion, on a missing `waits.jsonl` or warning, on the absent `WAIT LOG` section, or (subprocess rows) on a missing
record. The AC-2.1 and AC-2.2 rows fail on their positive control. Every T1 and T2 row passes.

- [ ] T4 TEST: the wait-log rows and the end-to-end row
  - `test_a_wait_that_takes_the_slot_writes_one_acquired_record`.
  - `test_a_timeout_writes_a_timeout_record_and_still_raises`.
  - `test_a_cli_timeout_leaves_a_timeout_record` (subprocess).
  - `test_an_escaping_exception_writes_an_interrupted_record`.
  - `test_a_record_is_one_lf_terminated_json_line`: the label cases listed in design § Testing Strategy.
  - `test_appends_lock_waits_lock_and_never_the_log`: also asserts `unlock` on the `waits.lock` descriptor (AC-3.4).
  - `test_a_busy_log_lock_is_retried_then_skipped`.
  - `test_a_log_at_the_cap_is_rotated_before_the_append`.
  - `test_a_failed_append_is_a_warning_and_the_slot_is_still_taken`: uses `caplog` and `capsys`.
  - `test_a_failed_rotation_is_a_warning_and_the_record_is_kept`.
  - `test_the_docstring_states_the_wait_log_contract`.
  - `test_a_first_pass_slot_writes_nothing`: in-process, and through a child `run`.
  - `test_an_exception_before_any_refusal_writes_nothing`.
  - the end-to-end row `test_two_run_processes_contending_for_one_slot_leave_one_wait_record`, as design
    § End-to-end check describes it. A signal file releases the holder. `_wait_until` waits for the waiter's
    announce line in its stderr file. The record's `pid` is asserted to be an integer and is not compared with
    `Popen.pid`. Every child is bounded and reaped as design § Testing Strategy states.

  Files: `src/payload/test/test_suite_semaphore.py`. Depends: T3. Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4,
  AC-1.5, AC-1.6, AC-1.7, AC-1.8, AC-1.9, AC-2.1, AC-2.2, AC-3.4, AC-5.3.
- [ ] T5 IMPL: design D2 to D5
  - the constants, `BINARY_FLAG` and `logger`.
  - `acquire` times a wait and records each of its three outcomes.
  - `_record_wait`, `_append_wait_record` and `_rotate_wait_log`.
  - the `WAIT LOG` section of the module docstring.

  Files: `src/payload/scripts/suite_semaphore.py`. Depends: T4. Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.5,
  AC-1.6, AC-1.7, AC-1.8, AC-1.9, AC-2.1, AC-2.2, AC-3.4, AC-5.2, AC-5.3.

## Final — E2E and verify

- [ ] T6 VERIFY: the end-to-end evidence and the closing checks
  - `python scripts/run_checks.py --group lint --group types --group security` passes clean.
  - Push and open the PR. The PR's `ci` run for the head SHA is green in every job. In the `verify` job's `tests`
    leg, every test of `test_suite_semaphore.py` is reported passed and none skipped, including the end-to-end row
    (E2E: design § End-to-end check).
  - `git diff origin/main -- src/payload/scripts/run_tests.py config/toolchain.json` is empty (UB-5, design D6).
  - `adversarial-verifier` and the review lanes run on the diff.
  - `evidence/REPORT.md` is written.
  - design § Residuals is posted as a note on #94.

  Files: `evidence/REPORT.md`. Depends: T1, T2, T3, T4, T5. Validates: AC-5.4, UB-5.
