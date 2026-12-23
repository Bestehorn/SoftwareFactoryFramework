READY (0 A, 0 B) - 25 COVERED, 0 GAP

VERIFY of PR 150, head 748e386, against design § Correctness Properties and § Acceptance Criteria Mapping.

## Findings

### C1 — the AC-1.9 oracle for the field `at` is met by prose
Severity: C
Location: `src/payload/test/test_suite_semaphore.py` § `test_the_docstring_states_the_wait_log_contract` (AC-1.9)
Defect: `WORD_PATTERN_TEMPLATE = r"\b{word}\b"` matches `at` in the WAIT LOG prose: "`at` orders them by when each wait ended" and "waits.jsonl at or over WAIT_LOG_MAX_BYTES". So a section without the `at` field line still passes. The other four field checks are sound, and so are the outcome checks, the three file names and `skip`, because each of those words appears only in its own line.
Material-because: none (C). This is a documentation criterion, and the weakness affects one of its five field names.
Proposed-edit: for `RECORD_FIELDS`, search `FIELD_LINE_PATTERN_TEMPLATE = r"^\s+{word}\s"` with `flags=re.MULTILINE`, which is the field list's indented-line form. Keep `WORD_PATTERN_TEMPLATE` for `OUTCOMES`.

### C2 — the CI half of AC-5.4 is not captured yet
Severity: C
Location: tasks.md § T6; design § Correctness Properties AC-5.4
Defect: the AC-5.4 property says "the CI run reports the module passed with no skip". No capture of that exists yet: `python scripts/github_wrapper.py ci runs --sha 748e386b56cc00d782f36c38178a13126e7e2694` returned run `51285847687`, `"status": "queued"`.
Material-because: none (C). This is an open T6 item, not a test defect. The module has no skip, no xfail and no platform guard (a Grep for `skip|xfail|importorskip|skipif|sys\.platform` finds only the `SKIP_PATTERN` regex, a test name and comments).
Proposed-edit: none to the tests. In T6, quote the `verify` job's `tests` leg of run 51285847687, showing every `test_suite_semaphore.py` item passed and none skipped, under `evidence/`.

## Verified

- Local run in the worktree, `python scripts/run_tests.py src/payload/test/test_suite_semaphore.py -v`: `32 passed in 8.68s`, exit 0, nothing SKIPPED or XFAIL (win32, Python 3.14.2).
- No pin was weakened. `git diff 17c9d19 HEAD` on the test module removes only two import lines and the autouse guard's `pytest.fail(reason=PER_USER_LOCK_DIR_REACHED)`. Commit 748e386 replaces that call with `raise AssertionError(PER_USER_LOCK_DIR_REACHED)`, which fails the test the same way.
- The captures match the tasks they declare:
  - wave-1 green, `11 passed`, committed in 17c9d19, before the module's first edit in 7df0734
  - wave-2 red, `5 failed, 12 passed`: the T2 rows fail on `hasattr`
  - wave-3 red, `15 failed, 17 passed`: the 15 T4 items fail, and AC-2.1 and AC-2.2 fail on their positive-control lines
  - wave-3 green, `32 passed`, plus `selftest`: 6 PASS, `0 failed`
  - cap-file red and green, per DL-005
- Subprocesses are bounded and cleaned up:
  - `_child` is `subprocess.run(timeout=CHILD_TIMEOUT_SECONDS)`.
  - `_spawned` kills a running child and reaps it with `wait(timeout=CHILD_TIMEOUT_SECONDS)` in a `finally`.
  - The AC-4.1 probe and the E2E holder give up at the bound, and the waiter runs `run --timeout 60`.
  - The parent lock fd is closed in an outer `finally`.
- Both platform branches run on every platform. `_inject_lock_modules` places `FakeMsvcrt` and `FakeFcntl` in `sys.modules` and patches `sys.platform` for each call. The fake flag values differ from the real ones, so a literal written in place of a constant fails.
- Unchanged files: `git diff origin/main...HEAD -- src/payload/scripts/run_tests.py config/toolchain.json` is empty (UB-5, D6).

## Coverage

| Criterion | Test (task) | Oracle in the committed test | Status |
|---|---|---|---|
| AC-1.1 | `a_wait_that_takes_the_slot_writes_one_acquired_record` (T4) | `len(records) == 1`, `outcome == ACQUIRED` | COVERED |
| AC-1.2 | `a_timeout_writes_a_timeout_record_and_still_raises`, `a_cli_timeout_leaves_a_timeout_record` (T4) | today's message at 0 s and 4 s; one `timeout` record, `waited == timeout`; CLI exit 75, `pid != os.getpid()` | COVERED |
| AC-1.3 | `an_escaping_exception_writes_an_interrupted_record` x2 (T4) | `raised.value is error`; one `interrupted` record, `waited == POLL` | COVERED |
| AC-1.4 | as AC-1.1 | `sorted(record) == sorted(RECORD_FIELDS)`; float `waited == sum(_sleeps) == 3 * POLL`; `at == EXPECTED_AT` under `FakeDatetime`; the nine constants | COVERED |
| AC-1.5 | `a_record_is_one_lf_terminated_json_line` (T4) | 7 labels including `'\udcff'`; no CR; one line per append; one `os.write` per record; `O_APPEND` and the spare-bit `BINARY_FLAG` | COVERED |
| AC-1.6 | `appends_lock_waits_lock_and_never_the_log`, `a_busy_log_lock_is_retried_then_skipped` (T4) | exact sequence: slot lock, `waits.lock`, `waits.lock`, slot unlock; one `waits.lock` fd; mode 0o600; `WAIT_LOG_LOCK_ATTEMPTS` tries with N-1 sleeps; appended, not rotated | COVERED |
| AC-1.7 | `a_log_at_the_cap_is_rotated_before_the_append` (T4) | below-cap log kept; at the cap, `.1 == seed` and the log holds only the new line; `.1` replaced; only the three files exist | COVERED |
| AC-1.8 | `a_failed_append_is_a_warning_...`, `a_failed_rotation_is_a_warning_...` (T4) | slot 0 or today's timeout; exactly one WARNING naming `waits.jsonl`; stdout empty; a directory at `waits.lock` still appends; a refused `replace` keeps the record | COVERED |
| AC-1.9 | `the_docstring_states_the_wait_log_contract` (T4) | section, three files, fields, outcomes, `skip` | COVERED (C1) |
| AC-2.1 | `a_first_pass_slot_writes_nothing` (T4) | no `waits.*`, in-process and through the CLI; positive control | COVERED |
| AC-2.2 | `an_exception_before_any_refusal_writes_nothing` (T4) | the same `OSError`; empty lock directory; no warning; positive control | COVERED |
| AC-3.1 | `the_lock_pair_is_public_and_keyword_only` (T2) | `(fd, KEYWORD_ONLY, EMPTY)`; type hints; `_try_lock` and `_unlock` absent | COVERED |
| AC-3.2 | `try_lock_on_windows_uses_msvcrt_locking` (T2) | `[lock, lock, unlock, unlock]`, each at position 0; results `(True, False, None, None)`; `fcntl.calls == []` | COVERED |
| AC-3.3 | `try_lock_elsewhere_uses_fcntl_flock` (T2) | linux, darwin and cygwin; `LOCK_EX\|LOCK_NB`, then `LOCK_UN`; `msvcrt.calls == []` | COVERED |
| AC-3.4 | `the_slots_and_holders_lock_through_the_pair` (T2), `appends_lock_...` (T4) | AST owners `==` the pair x {`locking`, `flock`}; spy per caller; same fd unlocked | COVERED |
| AC-4.1 | `a_held_lock_refuses_another_process_at_once` (T2) | child prints `False` in under `NON_BLOCKING_BOUND_SECONDS`, then `True` after `unlock` | COVERED |
| AC-5.1 | the T1 rows; `evidence/green/wave-1.txt` | 11 passed, committed before the module changed | COVERED |
| AC-5.2 | `selftest_passes` (T1) | exit 0; every check line `  PASS  `; summary `N passed, 0 failed` | COVERED |
| AC-5.3 | `two_run_processes_contending_for_one_slot_leave_one_wait_record` (T4) | records `== [(waiter, acquired)]`; `waited > 0`; integer `pid` | COVERED |
| AC-5.4 | injected rows (T2); CI (T6) | both branches assert on win32; no skip mechanism in the module | COVERED (C2) |
| UB-1 | `the_public_surface_keeps_its_signatures`, `a_slot_writes_its_info_file_...` (T1) | six signatures; `RuntimeError`; timeout text; `suite_slot` takes slot 0 | COVERED |
| UB-2 | the 5 CLI pins (T1) | exit code passed through; exit 2 with the message; exit 75, today's line, no marker, positive control; status lines; `{status,run,selftest}` | COVERED |
| UB-3 | `the_cap_file_overrides_...`, `the_waiter_announces_...` (T1) | default and file cap cases; `MAX_CAP`, `POLL_SECONDS`, `ANNOUNCE_EVERY_SECONDS`; exact event list | COVERED |
| UB-4 | `a_slot_writes_its_info_file_...`, `selftest_passes` (T1) | four keys; `started_at` parses; held slot refuses; file removed and slot freed at release; death-release check PASS | COVERED |
| UB-5 | `run_tests_imports_suite_slot` (T1); T6 diff | empty `SLOT_IMPORT_ERROR`, same function, source `== SCRIPT`; diff empty | COVERED |
