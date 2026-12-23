VERIFIED

# Refutation report, round 3: issue #94, the R7 fix (local commit 4e15497)

Scope: the diff fbd358e..4e15497 only. I skipped the CI step at the coordinator's instruction: the push that carries
this commit has its CI run read before the merge. The mutants ran in `.claude/worktrees/issue-94-verify` at 4e15497.
Every row ran `python scripts/run_tests.py src/payload/test/test_suite_semaphore.py`, and the file was restored after
it. Capture: mutant-round-3.txt. The unmutated module passed 34 of 34, before the mutants and again after them.

## Mutants

| id | Mutation | Result | Killed by | Failure |
|---|---|---|---|---|
| R2-2 | the try/except around `os.close(fd=lock_fd)` removed | KILLED | test_a_failed_log_lock_close_is_a_warning_and_the_slot_is_still_taken | `OSError: the os proxy closes this descriptor, then reports an error` escapes acquire |
| R2-1 | `_Wait` is a `@dataclass` again (import restored) | KILLED | test_the_module_loads_without_a_sys_modules_entry | `AttributeError: 'NoneType' object has no attribute '__dict__'` at exec_module |
| R3-1 | the close warning names `lock_dir`, not `lock_dir / WAIT_LOG_LOCK_FILENAME` | KILLED | test_a_failed_log_lock_close_is_a_warning_and_the_slot_is_still_taken | `the warning does not name waits.lock` |
| R3-2 | `OsProxy.close` never raises (test seam) | KILLED | test_a_failed_log_lock_close_is_a_warning_and_the_slot_is_still_taken | `assert [] == [30]` (no warning) |

R7 is closed. The close guard and its warning now have a test that fails without them. The unregistered-loader
rationale from round 2 (R2-1) is now pinned by a test.

## Vacuity scan of the diff

- **No skips or deselection.** `git diff fbd358e..4e15497 -- src/ pyproject.toml` adds no skip, xfail, importorskip,
  `pytest.mark`, deselection, `collect_ignore` or addopts (grep exit 1).
- **`_assert_one_warning_naming_the_file` with `LOG_LOCK_PATTERN`** fails under R3-1 and R3-2.
- **The default case of the renamed helper** still uses `CURRENT_LOG_PATTERN`, so the round-2 kills of M3-32, M3-36
  and M3-45 rest on the same check.
- **The close test's record assertion** checks that the record survives a close error. The R2-2 row reaches the
  failure at `acquire`.
- **`exec_module` completing is the load test's oracle**, and R2-1 makes it fail. `module._Wait().started is None`
  fails if a new `_Wait` starts with a value.
- **`UNREGISTERED_MODULE_NAME not in sys.modules` is a premise guard, not an oracle.** It fails only if loading the
  file put it into `sys.modules`, which is the case where the test would no longer exercise the unregistered path.
- **No vacuous assertion found.**

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Close guard keeps the result of acquire (AC-1.8) | R2-2 | FAILED-TO-REFUTE | mutant-round-3.txt |
| Close warning names waits.lock | R3-1 | FAILED-TO-REFUTE | mutant-round-3.txt |
| Close-refusal seam is load-bearing | R3-2 | FAILED-TO-REFUTE | mutant-round-3.txt |
| Module loads without a sys.modules entry | R2-1 | FAILED-TO-REFUTE | mutant-round-3.txt |
| No vacuous or dodged assertion in the diff | git diff grep, mutants above | FAILED-TO-REFUTE | mutant-round-3.txt |

Tree restored: `git -C .claude/worktrees/issue-94-verify status --porcelain` is empty, and HEAD is 4e15497. In the
issue worktree I wrote only evidence/verify/refutation-report-03.md and mutant-round-3.txt.

VERIFIED
