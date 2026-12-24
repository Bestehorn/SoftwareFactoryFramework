# Verifier report: issue #90, PR 153, head fe66359

Verdict: REFUTED F-1 F-2 F-3. Graded: `git diff 189a43d..fe66359`. Every mutant ran in a detached worktree
of fe66359 (`tmp/issue-90-mutation`), now removed. Captures are in this directory.

Paired sets (each run is `python scripts/run_tests.py <set>`):
- W1 = `src/payload/test/test_framework_settings.py src/payload/test/test_framework_update_check.py`
- W2 = `src/hooks/tests/test_framework_update_line.py src/payload/test/test_framework_update_check_e2e.py
  src/payload/test/test_framework_update_check.py::test_the_hook_and_the_check_name_one_result_file`
- W3 = `test/test_framework_update_check_texts.py`

## 1. Whole-suite verdict

- CI run 51493689915 (workflow `ci`, event `pull_request`, PR 153): `head_sha` fe66359ff606165b5ac343af31d21823b548bacd
  is the worktree's HEAD. Status `completed`, conclusion `success` (`wait-run` exit 0).
- Jobs, all `completed success`: verify (tests), verify (security), verify (lint), verify (types), forge, forge-gitlab,
  report.
- verify (tests): `6795 passed in 165.91s`; hook suite `1055 passed`. Nothing skipped, xfailed or deselected.
- `test_framework_update_check_e2e.py` is in that leg's coverage table (456 statements, 99%), so it ran there.
- Capture: `full-suite.txt`.

## 2. Mutants and probes

| Claim | Mutation | Command | Result | Capture |
|---|---|---|---|---|
| AC-4.4 wave 1 | `decide`: `today < until` changed to `<=` | W1 | 2 failed, 233 passed (`test_the_decision[the-day-the-age-is-reached]`, `[dated-today-with-no-minimum-age]`), AssertionError: FAILED-TO-REFUTE | `mutant-wave-1.txt` |
| AC-5.2 wave 2 | `update_line`: waiting and in-progress lines swapped | W2 | 3 failed, 39 passed (2 `test_the_line_for_each_record` rows, e2e `test_a_record_of_the_update_steps_is_kept`): FAILED-TO-REFUTE | `mutant-wave-2.txt` |
| AC-5.4 recorder | `update_report` runs `git --version` | test_framework_update_line.py | 1 failed, 32 passed (`started == []`): FAILED-TO-REFUTE | `probe-ac-5.4-process.txt` |
| AC-5.4 settings | `update_report` calls `lib.delivery_settings` | same | 1 failed, 32 passed (`reads.calls == []`): FAILED-TO-REFUTE | `probe-ac-5.4-settings.txt` |
| AC-6.1, AC-7.3 wave 3 | Kiro close-session "stops when it exits non-zero"; update step 7 uses `set update.source_url` | W3 | 2 failed, 16 passed (exactly those two sections): FAILED-TO-REFUTE | `mutant-wave-3.txt` |
| AC-2.3, AC-7.2 coverage | P1 `_is_until` returns True; P2 a `get-url` timeout returns a URL; P3 empty `get-url` output is no error | test_framework_update_check.py + e2e | 129 passed, all three survive: REFUTED (F-2, F-3) | `probe-coverage-gaps.txt` |
| restore | none (fe66359) | W1 + W2 + W3 | 294 passed, exit 0 | `restored-green.txt` |

## 3. Vacuity scan: FAILED-TO-REFUTE

- No `skip`, `xfail`, `skipif`, `importorskip`, deselect or commented-out test in the five changed test modules. The
  only marker is `parametrize`.
- Every test function reaches an assertion (an AST walk through the local helpers; 5, 23, 8, 8 and 42 functions).
- The test lines CI never executed are failure-report branches: `describe`, the forbidden-command and
  unscripted-listing assertions, and timeout handlers.
- Two helpers never fired in CI: the AC-5.4 process recorder and the settings spies. The AC-5.4 probes above show
  both of them fail the test.
- Line 1847 (the agreement property's accepting branch) never ran. AC-3.3 stays pinned: `the_key_property` asserts
  agreement with `hooklib.release_tag_key` on every calendar-dated tag.

## 4. Red-for-right-reason audit: FAILED-TO-REFUTE

- Committed `red/wave-1.txt`: 132 failed. 129 are AssertionError. 3 are `SettingsError: update.mode: unknown key`,
  the base accessor refusing the absent key, which is the red tasks.md states. No import or collection error.
- Committed `red/wave-2.txt`: 37 failed, all AssertionError. `red/wave-3.txt`: 18 failed, all AssertionError.
- I regenerated each red by reverting that wave's implementation, keeping fe66359's tests:
  - wave 1 (`framework_settings.py` at 189a43d, check removed): 133 failed, 102 passed. 130 AssertionError plus the
    same 3 SettingsError rows. The extra row is wave 2's hook-agreement row. Capture: `revert-wave-1.txt`.
  - wave 2 (hooks at 382f04c): 37 failed, 5 passed. Every failure is the `hasattr` assertion or a session-start
    assertion. The 5 passing are UB-3 and e2e scenarios 2, 4, 5 and 6, as tasks.md states. Capture:
    `revert-wave-2.txt`.
  - wave 3 (texts and docstring at ad9b4d4): 18 failed, all AssertionError. Capture: `revert-wave-3.txt`.

## 5. Coverage of the change, and the refutations

Source: the verify (tests) coverage table. `gate_reinject.py` is at 100%, and the new lines of `hooklib.py` and
`framework_settings.py` all executed.

`framework_update_check.py` lines that never executed:
- With no criterion behind them: 94, 295, 317-318, 453-454, 523, 531, 565-575, 635-636, 654-655, 703-704, 732, 739.
  These are defensive branches, unreadable-file branches and the rev-parse failure branch.
- 895-896 run only in child processes, which the coverage run does not measure.
- F-2 and F-3 below.

**F-1: REFUTED AC-5.3 (and AC-5.1's "for a release tag").** The Glossary defines a release tag as having a
calendar date, and AC-5.3 says "in every other case" the session start prints no line. On fe66359, before any
mutation, from `src/hooks`:

```
python -c "import gate_reinject; print(gate_reinject.update_line(record={'state': 'available', 'tag': 'v2026.13.45', 'installed': 'v2026.01.05'}, local='v2026.01.05'))"
FRAMEWORK UPDATE: release v2026.13.45 is available; this checkout runs v2026.01.05.
```

`v2026.02.30` gives the same kind of line. Cause: `update_line` uses `lib.release_tag_key`, which checks no
calendar date. D7 step 3 names that function, while Security Considerations says "The hook checks the tag the same
way" as the check does. No `SILENT_CASES` row holds a tag without a calendar date.

**F-2: REFUTED AC-7.2 ("On any failure it SHALL write nothing and exit EXIT_ERROR").** The failure branches of
`_origin_text` and `_origin_url` never executed: lines 818-819 (not UTF-8), 823 (empty output), 840-842 (timeout)
and 843-845 (OSError). Probes P2 and P3 make a `get-url` timeout record a URL and exit 0, and empty output record
`""` and exit 0. Both survive. Only the non-zero `get-url` exit is tested (`test_a_failed_get_url_records_nothing`).

**F-3: REFUTED AC-2.3 ("an invalid result file SHALL make the stamp stale"), and through it AC-4.1.** Lines 401 and
404, `_is_until` rejecting an `until` that is not a string or not a `YYYY-MM-DD` date, never executed. Probe P1
(accept any `until`) survives. So a `held` `cooldown` record with an invalid `until` answers a throttled call
instead of making the stamp stale, and no test shows it.

## 6. Tree restored

- Every mutation was undone with `git checkout` before the next. The restored tree passed 294 tests.
- `git worktree remove --force tmp/issue-90-mutation` was followed by `git worktree list`, which shows only
  the main checkout (dfdfd12) and `.claude/worktrees/issue-90` (fe66359). The directory is gone.
- In the issue-90 worktree I only added `evidence/verify/`. Its uncommitted edits to `design.md`,
  `docs/findings-ledger.md` and `src/payload/test/test_framework_update_check.py` (5 insertions, 4 deletions) and the
  untracked `review/*/verify-01.md` and `evidence/ci-verdict.txt` came from other writers. They are not part of
  fe66359 and are not graded.

REFUTED F-1 F-2 F-3
