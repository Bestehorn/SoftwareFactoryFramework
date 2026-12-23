REFUTED

# Refutation report, round 2: issue #94, PR 150, head fbd358ee3a5d8b1906e37426c144ebf5101a179a

Scope: the diff 748e386..fbd358e (the VERIFY rework, DL-006 and DL-007). Round 1 is not repeated. Mutants ran in
`.claude/worktrees/issue-94-verify` at fbd358e. Every row ran
`python scripts/run_tests.py src/payload/test/test_suite_semaphore.py`, and the file was restored after it.
Capture: mutant-round-2.txt (baseline 32 passed, restored 32 passed).

## CI verdict

`ci runs --sha fbd358ee3a5d8b1906e37426c144ebf5101a179a` returns run 51292626076 (`ci`, pull_request). Its head_sha
equals the verify worktree HEAD. `wait-run 51292626076` gives completed, conclusion success, and all 7 jobs succeeded.
verify (tests): `4 workers [6234 items]`, `6234 passed in 108.78s`, with no failed, skipped, xfail or error count and
no SKIPPED, XFAIL or deselected hit. Coverage of the test module:
`src/payload/test/test_suite_semaphore.py 1033 9 99% 424, 530, 636-637, 679, 710, 734, 885, 938` (helper lines only).
Coverage of the module: `src/payload/scripts/suite_semaphore.py 320 55 83% 115-119, 242, 287, 293-294, 314-315, 347-348,
399-400, 435, 446, 462-464, 470-530, 552, 556`. Capture: full-suite-round-2.txt.

## Row 1: the round-1 survivors, against the new tests

| Mutant (round 1) | Result | Killed by | Failure |
|---|---|---|---|
| M3-6 (R1) waited from before the first pass | KILLED | test_a_wait_that_takes_the_slot_writes_one_acquired_record | `assert 7.0 == 6.0` (SlowFirstPass) |
| M3-52 (R2) `at` stamped at the first refusal; `__slots__` widened so the oracle decides | KILLED | test_a_wait_that_takes_the_slot_writes_one_acquired_record | `'...04:05:07Z' == '...04:05:13Z'` (ClockedDatetime) |
| M3-36 (R3) OSError from os.write raised | KILLED | test_a_failed_append_is_a_warning_and_the_slot_is_still_taken | `OSError: the os proxy refuses this write` escapes acquire |
| M3-32 (R4) rotation warning names only waits.jsonl.1 | KILLED | test_a_failed_rotation_is_a_warning_and_the_record_is_kept | `the warning does not name waits.jsonl` (CURRENT_LOG_PATTERN) |
| M3-42 (R5) reader-order sentence removed | KILLED | test_the_docstring_states_the_wait_log_contract | READER_ORDER_PATTERN finds nothing |
| M3-49 (R6) `at` field removed from the docstring | KILLED | test_the_docstring_states_the_wait_log_contract | `the field list has no at line` |
| M3-45 (round 1: equivalent) append warning names waits.jsonl.1 | KILLED | test_a_failed_append_is_a_warning_and_the_slot_is_still_taken | the write case's message carries no OSError filename |

R1 to R6 are closed: FAILED-TO-REFUTE.

## Row 2: mutants of the rework

| id | Mutation | Result | Assessment |
|---|---|---|---|
| R2-1 | `_Wait` is a `@dataclass` again (the 748e386 class, import restored) | SURVIVED | Not equivalent for a loader that runs the file without a `sys.modules` entry: there `@dataclass` raises AttributeError (best-practice verify-01 C1). No test loads the file that way. No acceptance criterion or unchanged-behaviour clause requires it, and every current loader registers the module first. So this is not a refutation, but the rationale DL-006 records has no test. |
| R2-2 | the try/except around `os.close(fd=lock_fd)` removed | SURVIVED | REFUTED, R7 |
| R2-3 | `OsProxy.refuse_write_to` never fires (test seam) | KILLED | test_a_failed_append_is_a_warning_and_the_slot_is_still_taken: `assert [] == [30]` (no warning). The seam carries the R3 oracle. |
| R2-4 | the E2E test's `finally: release.touch()` removed | SURVIVED | Equivalent for every verdict. On the pass path, `release.touch()` has already run inside the block, so the second touch changes nothing. On a failure path, the test fails before the finally runs, and the finally decides only whether the holder's command (the grandchild that `cmd_run` starts) ends at once or at its own `CHILD_TIMEOUT_SECONDS` deadline. No assertion observes a process that outlives the test. It is cleanup, not an oracle. |
| (M3-42) | the reader-order statement removed | - | duplicate of row 1, not repeated |

The rest of the diff is behaviour-neutral: the `default_cap(cpu_count=...)` keywords, the test-side keyword calls and the
`__slots__` choice. CI coverage shows that `configured_cap`'s fallback lines are exercised.

## R7: AC-1.8, the guard on the log-lock close is unexercised

- **The criterion.** AC-1.8 ends: "The result of acquire (the slot index it returns or the exception it raises) SHALL
  be the same as it would be without the log".
- **What the rework added.** A `try`/`except OSError` around `os.close(fd=lock_fd)` in `_append_wait_record`, which
  logs a warning instead of raising.
- **The surviving mutant.** R2-2 removes that guard. With it removed, an OSError from that close leaves `acquire`. On
  the `acquired` path the slot is then held, and in the timeout and interrupted handlers it replaces the re-raised
  exception. All 32 tests pass anyway.
- **The CI evidence.** Coverage misses lines 399-400, the new `except` branch and its warning (step 5: a new line that
  no test exercises).
- **The seam that could catch it.** The OsProxy already refuses `write` on a path. A `close` refusal on the
  `waits.lock` descriptor, with a waited `acquire` that still returns slot 0 and exactly one warning, would kill R2-2.

## Vacuity scan of the diff

`git diff 748e386..fbd358e -- src/ pyproject.toml` adds no skip, xfail, importorskip, `pytest.mark`, deselection,
`collect_ignore` or addopts. pyproject.toml and conftest are unchanged. Every new assertion can fail, and a mutant
proves each one does:

| New assertion | Mutant that makes it fail |
|---|---|
| `clock.now == CLOCK_START + FIRST_PASS_SECONDS + waited` | runs inside the M3-6 row |
| `record[RECORD_AT] == EXPECTED_END_AT` | M3-52 |
| the CURRENT_LOG_PATTERN warning check | M3-32, M3-45 |
| the write-case warning, one write and an empty log | M3-36, R2-3 |
| FIELD_LINE_PATTERN_TEMPLATE | M3-49 |
| READER_ORDER_PATTERN | M3-42 |

The field-line pattern `^[ \t]+{field}[ \t]` matches only the indented field list: no prose line of the WAIT LOG
section starts with a field name.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite green on fbd358e | ci runs --sha, wait-run, get-jobs, ci grep 51292626076 | FAILED-TO-REFUTE | full-suite-round-2.txt |
| R1 to R6 closed | M3-6, M3-52, M3-36, M3-32, M3-42, M3-49 | FAILED-TO-REFUTE | mutant-round-2.txt |
| Write-refusal seam load-bearing | R2-3 | FAILED-TO-REFUTE | mutant-round-2.txt |
| E2E finally | R2-4 | equivalent (cleanup) | mutant-round-2.txt |
| Close guard keeps acquire's result (AC-1.8) | R2-2, CI coverage 399-400 | REFUTED R7 | mutant-round-2.txt, full-suite-round-2.txt |
| No vacuous or dodged assertion in the diff | git diff grep, mutants above | FAILED-TO-REFUTE | mutant-round-2.txt |

Tree restored: `git -C .claude/worktrees/issue-94-verify status --porcelain` is empty, and HEAD is fbd358e. In the
issue worktree I wrote only evidence/verify/refutation-report-02.md, mutant-round-2.txt and full-suite-round-2.txt.

REFUTED R7
