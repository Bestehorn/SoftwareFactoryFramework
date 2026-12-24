# Verifier report, round 2: issue #90, PR 153, head c7d7808

Verdict: VERIFIED. Graded: the rework `git diff fe66359..c7d7808` (commit c7d7808, DL-015) against round 1's
refutations F-1, F-2 and F-3. Every probe and mutant ran in the detached worktree `tmp/issue-90-mutation-2` at
c7d7808. Each one was undone with `git checkout` before the next, and the worktree is now removed. Captures are
`round2-*.txt` in this directory.

Paired sets (each run is `python scripts/run_tests.py <set>`):
- C = `src/payload/test/test_framework_update_check.py src/payload/test/test_framework_update_check_e2e.py` (147 items)
- W2 = `src/hooks/tests/test_framework_update_line.py src/payload/test/test_framework_update_check_e2e.py
  src/payload/test/test_framework_update_check.py::test_the_hook_and_the_check_name_one_result_file` (47 items)
- R = `src/hooks/tests/test_framework_update_line.py` + C (185 items)

## 1. Whole-suite verdict: FAILED-TO-REFUTE

- Run 51499451661 (workflow `ci`, run 199, attempt 1, event `pull_request`, PR 153). Its `head_sha`
  c7d7808ad9c2994f43a72caf1e3993a03e61976e is the worktree's HEAD. `wait-run` exit 0: `completed`, `success`.
- Jobs, all `completed success`: forge-gitlab, verify (lint), forge, verify (security), verify (tests),
  verify (types), report.
- verify (tests): `6818 passed in 141.52s`; hook suite `1055 passed`; `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`.
  forge and forge-gitlab: `34 passed` each. No skipped, xfailed or deselected test line in the run.
- Capture: `round2-full-suite.txt`.

## 2. Probes and mutants

| Claim | Mutation (c7d7808) | Set | Result | Capture |
|---|---|---|---|---|
| F-3 / AC-2.3 (probe P1) | `_is_until` returns True | R | 6 failed, 179 passed: all six `test_what_makes_the_stamp_stale[cooldown-until-*]` rows, AssertionError. FAILED-TO-REFUTE | `round2-probe-p1.txt` |
| F-2 / AC-7.2 (probe P2) | `get-url` TimeoutExpired returns a URL | C | 2 failed, 145 passed: `get-url-times-out` x2 settings rows, `assert 0 == 1` (exit code). FAILED-TO-REFUTE | `round2-probe-p2.txt` |
| F-2 / AC-7.2 (probe P2b) | `get-url` OSError returns a URL | C | 2 failed, 145 passed: `get-url-cannot-start` x2. FAILED-TO-REFUTE | `round2-probe-p2b.txt` |
| F-2 / AC-7.2 (probe P3) | `_origin_text`: `if not url` becomes `if False` | C | 8 failed, 139 passed: `prints-nothing`, `prints-an-empty-line`, `prints-whitespace-only`, `prints-text-that-is-not-utf-8`, each x2. FAILED-TO-REFUTE | `round2-probe-p3.txt` |
| F-2 / AC-7.2 (probe P4) | not-UTF-8 output decoded with `errors="replace"` | C | 2 failed, 145 passed: `get-url-prints-text-that-is-not-utf-8` x2. FAILED-TO-REFUTE | `round2-probe-p4.txt` |
| F-2 no-leak assertion (probe P5) | the timeout message quotes `expired.output` | C | 2 failed, 145 passed: `get-url-times-out` x2 on `URL_HOST not in out + err`. FAILED-TO-REFUTE | `round2-probe-p5.txt` |
| F-1 / AC-5.3 (mutant) | `update_line` back on `lib.release_tag_key` | W2 | 4 failed, 43 passed: `test_no_line_for_anything_else[available-/in-progress-for-a-tag-of-month-13-day-45 / -30-february]`, AssertionError. FAILED-TO-REFUTE | `round2-mutant-f1.txt` |
| F-1 / AC-5.1 (mutant F-1b) | `calendar_tag_key` checks the date in year 2026 | W2 | 1 failed, 46 passed: `test_the_line_for_each_record[available-for-a-leap-day-tag]`. FAILED-TO-REFUTE | `round2-mutant-f1b.txt` |
| restore | none (c7d7808) | R + `test_framework_settings.py` + `test/test_framework_update_check_texts.py` | 317 passed, exit 0 | `round2-restored-green.txt` |

Every row the rework added failed under at least one mutant: 4 F-1 silent rows, 1 leap-day row, 12
`test_a_get_url_that_names_no_url_records_nothing` rows and 6 `cooldown-until-*` rows.

## 3. Vacuity scan: FAILED-TO-REFUTE

- The rework adds no `skip`, `xfail`, `skipif`, `importorskip`, deselect, or commented-out test or assertion. A
  pattern scan of the diff's added lines in `*test*` paths hit only review prose (`review/test-architect/verify-01.md`).
- The new test `test_a_get_url_that_names_no_url_records_nothing` asserts the exit code, the single `get-url` run,
  empty stdout, `get-url` in stderr, no URL host in the output, and an unchanged or still-absent
  `config/framework.json`. P2 to P5 show that the exit-code and no-leak assertions fail when the behaviour is
  removed.
- `URL_HOST` (`example.invalid`) is the host of the fixture origin and of the bytes the timeout carries, so the
  no-leak assertion is not vacuous (P5).

## 4. Red-for-right-reason audit: FAILED-TO-REFUTE

- Committed `red/verify-rework-1.txt`: 4 failed, 181 passed. All four failures are AssertionError at
  `test_framework_update_line.py:686` on the F-1 rows. No import or collection error.
- Regenerated: `src/hooks/gate_reinject.py` at fe66359 with c7d7808's tests gives 4 failed, 181 passed, the same four
  rows, all AssertionError (`round2-red-f1.txt`).
- F-2 and F-3 had no red-first: `framework_update_check.py` was already correct and is unchanged by c7d7808. Their
  proof is the kill of P1 to P4.

## 5. Coverage of the change: FAILED-TO-REFUTE

From the verify (tests) coverage table of run 51499451661:
- `src/hooks/gate_reinject.py`: 143 statements, 0 missed, 100%. That includes `calendar_tag_key`'s `ValueError`
  branch.
- `src/payload/scripts/framework_update_check.py` (unchanged since fe66359): 26 missed, at 94, 295, 317-318, 453-454,
  523, 531, 565-569, 571-572, 575, 635-636, 654-655, 703-704, 732, 739 and 895-896. This is a subset of round 1's
  list. Round 1's F-2 lines (818-819, 823, 840-845) and F-3 lines (401, 404) are gone from it, and no line is new.
- Test modules: `test_framework_update_check.py` misses 659, 677, 888, 895, 897-898, 903, 918-920, 931, 974,
  1030-1031, 1070 and 1915. `test_framework_update_line.py` misses 559-561, 585-586, 589-590 and 733. None lies
  in a rework hunk (check +228-241, +839-849, +1252-1268, +1502-1526, +2195-2234; line +91-98, +286-290, +330-342).

## 6. No existing assertion weakened

`git diff -U0 fe66359..c7d7808 -- '*test*'` removes no `assert`. The removed lines are three docstrings and three
`pytest.raises(X)` calls, which become `pytest.raises(expected_exception=X)`. That change is equivalent: same
exception, same `as caught` binding.

## 7. Tree restored

- After each probe, `git checkout -- <file>` followed by `git status --porcelain` printed nothing. The red
  regeneration was undone with `git checkout HEAD -- src/hooks/gate_reinject.py`. The restored tree passed 317 tests.
- `git worktree remove --force tmp/issue-90-mutation-2` was followed by `git worktree list`. It shows only the main
  checkout (dfdfd12 [main]) and `.claude/worktrees/issue-90` (c7d7808). The directory is gone.
- In the issue-90 worktree I only added `evidence/verify/round2-*.txt` and this report. Two changes there came from
  another writer during this run and are not graded: the modified `tasks.md` and the untracked
  `evidence/ci-verdict-rework-1.txt`. The untracked `evidence/REPORT.md` was there when I started.
- In `round2-probe-p5.txt`, the fixture URL's user information is redacted as `<userinfo>`.

VERIFIED
