REFUTED

# Refutation report: issue #94, PR 150, head 748e386b56cc00d782f36c38178a13126e7e2694

Graded: the committed head SHA only. The uncommitted VERIFY rework in the issue worktree is not graded here.
Mutants: `.claude/worktrees/issue-94-verify`, detached at the head. Every row ran
`python scripts/run_tests.py src/payload/test/test_suite_semaphore.py`, and the file was restored after it.

## CI verdict

Run 51285847687 (`ci`, pull_request, PR 150), head_sha 748e386b56cc00d782f36c38178a13126e7e2694, which equals the
issue worktree HEAD. Status completed, conclusion success. All 7 jobs succeeded. In verify (tests): `4 workers [6234 items]`
and `6234 passed in 140.61s`: no failed, skipped, xfail or error count, and no SKIPPED/XFAIL/deselected hit.
test_suite_semaphore.py: 991 statements, 99% (missed only helper lines 413, 505, 611-612, 654, 685, 706, 854,
902; no test body). Locally on win32: 32 passed, 0 skipped, before and after the mutants.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite green | wrapper wait-run, get-jobs, ci grep 51285847687 | FAILED-TO-REFUTE | full-suite.txt |
| Pins AC-5.1, UB-1..UB-5 | M1-1..M1-8 | FAILED-TO-REFUTE | mutant-wave-1.txt |
| Cap fix (DL-005) | MC-R, MC-1 | FAILED-TO-REFUTE | mutant-cap-file.txt |
| AC-3.1..3.4, AC-4.1, AC-5.4 | M2-R, M2-1..M2-12 | FAILED-TO-REFUTE | mutant-wave-2.txt |
| AC-1.1-1.3, 1.5-1.7, 2.1, 2.2, 5.2, 5.3 | M3-R and M3 rows marked K | FAILED-TO-REFUTE | mutant-wave-3.txt |
| AC-1.4 | M3-6, M3-52 | REFUTED R1, R2 | mutant-wave-3.txt |
| AC-1.8 | M3-36, M3-32 | REFUTED R3, R4 | mutant-wave-3.txt |
| AC-1.9 | M3-42, M3-49 | REFUTED R5, R6 | mutant-wave-3.txt |
| Red for the right reason | RED-CAP, RED-2, RED-3 regenerated | FAILED-TO-REFUTE | red-regenerated.txt |
| No vacuous or dodged test | grep for skip/xfail/mark; check conftest and pyproject | REFUTED R6 only | - |
| Changed lines exercised | CI coverage of suite_semaphore.py | FAILED-TO-REFUTE | full-suite.txt |

## Mutants (K = killed; test names abbreviated)

| id | mutation | killed by |
|---|---|---|
| M1-1 | EXIT_BUSY 74 | busy_slot_exits_75, cli_timeout |
| M1-2 | announce text | announces_then_polls, e2e |
| M1-3 | release keeps .info | info_file |
| M1-4 | no-command exit 1 | without_a_command |
| M1-5 | status free line | status, cap_file_overrides |
| M1-6 | POLL_SECONDS 1.0 | announces_then_polls, acquired_record, interrupted x2 |
| M1-7 | .info without cwd | info_file, status |
| M1-8 | cap bound exclusive | cap_file_overrides |
| MC-R | isdigit (revert) | non_decimal_digit |
| MC-1 | isnumeric | non_decimal_digit |
| M2-R | module at 7df0734 | 5 pair rows + 15 wait-log rows |
| M2-1 / M2-5 | win32 try_lock / unlock without seek 0 | msvcrt_locking |
| M2-2 | LK_LOCK (blocking) | msvcrt_locking, held_lock_refuses |
| M2-3 / M2-6 | flock without LOCK_NB / unlock raises | fcntl_flock |
| M2-4 | win32 try_lock True on OSError | 10 rows incl. held_lock, e2e, selftest |
| M2-7 / M2-8 | unlock fd positional / `_try_lock` alias kept | public_and_keyword_only |
| M2-9 / M2-10 | holders / release skip unlock | through_the_pair (+lock_waits_lock) |
| M2-11 | try_acquire locks inline, outside the pair | through_the_pair (AST), lock_waits_lock |
| M2-12 | pair reads `_IS_WINDOWS` | fcntl_flock |
| M3-R | module at efb2395 | all 15 wait-log rows |
| M3-1 | no acquired record | 8 rows incl. acquired_record, e2e |
| M3-2 / M3-3 / M3-4 | timeout as interrupted / no BaseException handler / `except Exception` | timeout rows / interrupted x2 / interrupted[keyboard] |
| M3-5 | start noted after deadline check | timeout, cli_timeout, failed_append |
| M3-6 | waited_seconds from BEFORE the first pass | SURVIVED (R1) |
| M3-7 | start re-noted every refusal | acquired_record, timeout |
| M3-8 / M3-9 / M3-10 / M3-11 / M3-12 | local `at` / isoformat / int seconds / extra field / getppid | acquired_record (+e2e, timeout, interrupted) |
| M3-13 / M3-14 / M3-15 / M3-17 | ensure_ascii=False / CRLF / no BINARY_FLAG / two writes | lf_terminated_json_line |
| M3-16 | no O_APPEND | lf_line, busy_log_lock, rotated, failed_rotation |
| M3-18 / M3-19 / M3-38 | lock the log / lock never unlocked / mode 0o644 | lock_waits_lock (M3-18: 13 rows) |
| M3-20 / M3-21 / M3-22 / M3-23 / M3-24 | attempts-1 / sleep first / POLL_SECONDS / rotate unlocked / no unlocked append | busy_log_lock |
| M3-25 / M3-26 / M3-27 / M3-28 | rotate over cap only / after append / 2nd generation / missing log warns | rotated_before_the_append |
| M3-29 / M3-30 / M3-31 | rotation raises / drops record / silent | failed_rotation |
| M3-32 | rotation warning names only waits.jsonl.1 | SURVIVED (R4) |
| M3-33 / M3-34 / M3-35 / M3-37 | open OSError raised / logger.error / print / log-lock open raises | failed_append |
| M3-36 | OSError from os.write raised (only open guarded) | SURVIVED (R3) |
| M3-39 | first-pass slot records | first_pass, before_any_refusal, cli_timeout, e2e |
| M3-40 / M3-41 | docstring skip->ignore / no WAIT LOG heading | docstring |
| M3-42 | reader-order sentence removed | SURVIVED (R5) |
| M3-43 / M3-44 | exception replaced / timeout text | interrupted, before_any_refusal / 4 rows |
| M3-45 | append warning names waits.jsonl.1 | SURVIVED, equivalent: the OSError text names waits.jsonl |
| M3-46 / M3-47 | warnings omit the error | SURVIVED, no criterion requires the error |
| M3-49 | docstring drops the `at` field | SURVIVED (R6) |
| M3-52 | `at` stamped at wait start | SURVIVED (R2) |

## Refutations

- **R1 (AC-1.4, waited_seconds start).** M3-6 measures from before the first pass and all 32 tests pass. Under
  FakeClock a pass takes no time, and no scripted pass advances the clock.
- **R2 (AC-1.4, `at` = when the wait ended).** M3-52 stamps `at` at the first refusal and all tests pass.
  `FakeDatetime.now` returns `UTC_INSTANT` on every call, so a start stamp and an end stamp cannot differ.
- **R3 (AC-1.8, OSError while appending).** M3-36 lets an OSError from `os.write` leave `acquire`, with the slot
  held, and all tests pass. Every failed-append case fails at `os.open`. The OsProxy's `write` never raises.
- **R4 (AC-1.8, rotation warning names waits.jsonl).** M3-32 passes. `WAIT_LOG_NAME in message` is a substring test
  that `waits.jsonl.1` satisfies. That is weaker than the design property "one warning naming waits.jsonl". The
  module's own `CURRENT_LOG_PATTERN` is the stricter oracle.
- **R5 (AC-1.9, reader reads waits.jsonl.1 then waits.jsonl).** M3-42 deletes that statement and passes. The test checks
  names, fields, outcomes and `skip`, never the order.
- **R6 (AC-1.9, field `at` named; vacuous assertion).** M3-49 deletes both `at` mentions and passes. `\bat\b` matches
  the English "at or over WAIT_LOG_MAX_BYTES".

## Other steps

- Vacuity: no skip, xfail, importorskip, deselection, conftest hook or commented-out test. The only mark is
  `parametrize`. Pins unchanged since 17c9d19 (only imports and the fixture's `pytest.fail` -> `raise`). R6 is the
  one assertion that cannot fail.
- Red audit: RED-CAP fails with `ValueError` raised in `configured_cap`, which is the defect itself. RED-2 fails 5/17 and
  RED-3 fails 15/32, all on `AssertionError` (hasattr, missing log, spy order, missing section). There is no
  collection error. These match evidence/red/*.
- E2E (AC-5.3): the row Popens `suite_semaphore.py --lock-dir --cap 1 run` twice. It releases the holder only after
  the waiter's announce line, then asserts that waits.jsonl holds exactly `[(waiter, acquired)]`. 7 mutants are
  killed through it.
- Coverage: the only changed line CI misses is 237, the defensive `raise RuntimeError`, moved unchanged. It is
  unreachable while `try_acquire` sets the index, and no criterion names it.

Tree restored: `git -C .claude/worktrees/issue-94-verify status --porcelain` was empty after both batches, and the
restored run passed 32/32. I wrote only evidence/verify/ in the issue worktree.

REFUTED R1 R2 R3 R4 R5 R6
