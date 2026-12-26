# Verify 02: issue #161 (tier S), delta pass on V1-1 and V1-2

Worktree `.claude/worktrees/issue-161`. HEAD is 5c88394 = 66fc4dc plus one ledger row (`docs/findings-ledger.md`); `git diff 66fc4dc..5c88394 -- src/` is empty, so the code graded is 66fc4dc's. `git status --porcelain` printed nothing before the work.

Scope as dispatched:
- No CI run exists yet (nothing is pushed), so the whole-suite verdict is the PR's CI run.
- No full suite was run, and no forge suite.
- Every run below is `python scripts/run_tests.py src/payload/test/test_github_api_transport.py src/payload/test/test_gitlab_api_transport.py`.
- The mutants ran one at a time, under `scripts/suite_semaphore.py run`, from a throwaway driver in `tmp/`. For each mutant the driver:
  1. checks that the target text occurs exactly once;
  2. applies the mutant;
  3. runs the two modules;
  4. restores the file with `git checkout HEAD -- <file>`;
  5. checks that `git diff --quiet HEAD -- <file>` exits 0.

## Procedure

| Claim | Command | Result | Capture (read in full) |
|---|---|---|---|
| Baseline green at HEAD | run_tests, both modules | `495 passed` | m00-baseline |
| V1-2 fixed (GitHub), literal | M01: `git checkout 19013e9 -- github_api/transport.py`, run_tests | KILLED: `3 failed, 492 passed` | M01 |
| V1-1 fixed (GitHub) | M06, run_tests | KILLED: `6 failed` | M06 |
| GitLab equivalents pinned | G01 to G06, run_tests | all KILLED | G01..G06 |
| Red for the right reason | `.claude/hooks/red_for_right_reason.py` on `evidence/red-rework-1.txt` and on M01 | both `OK: failure is a genuine assertion/property falsification.` (exit 0) | red-rework-1, M01 |
| New rows not vacuous | Grep both modules for `mark.skip`, `pytest.skip`, `xfail`, `deselect`, `importorskip`, commented-out `def test_` or `assert` | No match | n/a |
| No behaviour change beyond the count | `git diff 19013e9..66fc4dc -- src/`, `--numstat` | FAILED-TO-REFUTE (see below) | n/a |
| Restored and green | run_tests after every mutant | `495 passed`; `porcelain=''` after each driver run and at the end | m99-final |

## Mutants (both modules, 495 rows each run)

GitHub, `src/payload/scripts/github_api/transport.py`:

| Mutant | Result | Killing rows (each failure an `AssertionError`) |
|---|---|---|
| M01 transport reverted to 19013e9 (V1-2 as found) | 3 failed | `test_a_fourth_502_after_a_rate_limit_raises_naming_every_request_sent` x3: `the message names 5: ... after 4 requests` |
| M02 spent message names `TRANSIENT_MAX_RETRIES + 1` (V1-2 at HEAD) | 3 failed | the same 3, same message |
| M03 `sent` = `1 + transient` (no rate-limit resends) | 3 failed | the same 3, `after 4 requests` |
| M04 `sent` = `rate_limit + transient` (no first request) | 6 failed | the same 3, plus `test_a_fourth_502_503_or_504_raises_naming_the_requests_sent` x3 (`after 3 requests`) |
| M05 `sent` counts rate limits twice | 3 failed | the same 3, `after 6 requests` |
| M06 a 5xx resend resets `retries.rate_limit` (V1-1) | 6 failed | `test_a_rate_limit_past_its_retries_raises_whatever_502s_came_between` x3 on `no resend after the last limit`, plus the 3 count rows |
| M07 a 5xx resend also advances the limit count (V1-1, shared) | 12 failed | the AC-6 row x3, the past-its-retries row x3, the 6 count rows |
| M08 the limit bound counts 5xx resends (shared) | 6 failed | the AC-6 row x3 (`HTTP 429 ... still applied after 3 retries`), the past-its-retries row x3 |
| M09 a rate limit resets the 5xx count | 5 failed | the AC-6 row x2 and the past-its-retries row x3, on the waits |

GitLab, `src/payload/scripts/gitlab_api/transport.py`:

| Mutant | Result | Killing rows |
|---|---|---|
| G01 a 5xx resets the 429 count | 3 failed | `test_a_429_past_its_retries_raises_whatever_transient_5xx_came_between` (request count), the AC-6 row x2 (waits) |
| G02 spent message names `TRANSIENT_MAX_RETRIES + 1` | 1 failed | `test_a_fourth_transient_5xx_after_a_429_raises_naming_every_request_sent`: `... the 5 requests sent ... on the last of 4 requests sent` |
| G03 `sent=transient_retries + 1` | 1 failed | the same row, same message |
| G04 `sent=sent - 1` | 7 failed | the same row, plus `test_a_fourth_transient_5xx_raises_naming_the_requests_sent` x6 |
| G05 a 429 resets the transient count | 3 failed | the AC-6 row x2 and the past-its-retries row, on the waits |
| G06 a 5xx also advances the 429 count | 3 failed | the AC-6 row x2 and the past-its-retries row, on the request count |

Survivors: none (15 applied, 15 killed).

The kills that matter most:
- V1-1 is now killed on GitHub by the new past-its-retries row through its own request-count assertion. It does not depend on the message.
- G02 and G03 are killed only by the new GitLab after-a-429 row, so that row is what pins GitLab's count.

## Red audit

- `evidence/red-rework-1.txt` (`3 failed, 492 passed`) and my regenerated M01 list the same three test ids.
- Each fails at `_assert_names` with `AssertionError: the message names 5: ... after 4 requests`. That is an assertion on the named message, not an import or collection error.
- The other new rows (the GitHub past-its-retries row and both GitLab rows) pass against 19013e9. They pin behaviour the original implementation already had, and the M06, G01, G02 and G03 kills show they are not vacuous.

The number checks match digits as whole numbers: GitHub `_names_number` uses `(?<!\d)N(?!\d)` and GitLab uses `stands_alone`, both run on the message with the URL removed. So the `5` inside `502` does not satisfy a check for 5.

## Rework diff (19013e9..66fc4dc)

- The diff changes 15 lines added and 8 removed in `github_api/transport.py`, and nothing in `gitlab_api/transport.py`.
- The test changes are all new rows, except one module-docstring reflow in the GitLab test module (4 lines). No existing test line was edited or removed.
- `_Retries.sent` is a read-only property, not a dataclass field. `__init__`, `__eq__` and `__repr__` are unchanged.
- `_transient_failure` has one caller, `_transient_wait`, which passes `sent=retries.sent`. The class, `status_code`, `details` and `from error` are unchanged.
- The raise happens at `retries.transient == TRANSIENT_MAX_RETRIES`, so `sent = 4 + retries.rate_limit`. When no rate limit came first, the message is the same as at 19013e9.
- M01 confirms it: the 19013e9 transport passes 492 of 495 rows at HEAD and fails only the three count rows.
- No behaviour changed beyond the number in the message.

Tree restored: every mutant was restored by `git checkout HEAD -- <file>` and checked with `git diff --quiet HEAD`. The final run was `495 passed`. Afterwards `git diff --exit-code HEAD -- src/` exited 0, and `git status --porcelain` printed only `?? .../evidence/verify/verify-02.md`, this report. The `tmp/` captures and the driver were deleted. Nothing was committed or pushed.

Verdict: VERIFIED
