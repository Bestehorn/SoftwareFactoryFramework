# Verifier report 02 (delta): issue #236, branch issue-236-create-post-5xx-recovery, HEAD f056799 (PR #237)

Scope: rework commit f056799 against cycle 1's F-1..F-4 (`verifier-report.md`, ca203e1). `git diff ca203e1 f056799 --
src/payload/scripts` is empty (`reverify-02-restored-green.txt`): `pulls.py` is unchanged; outside the spec directory
only `src/payload/test/test_github_api_create_pr_recovery.py` (R, 36 -> 51 rows) changed. Every run:
`python scripts/run_tests.py --workers 1 src/payload/test/test_github_api_create_pr_recovery.py`; every mutation
reverted with `git checkout -- src/payload/scripts/github_api/commands/pulls.py`.

## 1. Cycle-1 survivors re-applied

Byte-identical to cycle 1: each capture's `index a924694..<blob>` line equals the cycle-1 capture's.

| Id | Finding | Result | Killing row: failure line | Capture |
|---|---|---|---|---|
| P8 | F-1 | FAILED-TO-REFUTE, killed 5/51 | `test_a_resend_answered_422_and_read_back_two_raises_naming_the_count[*]`: `exit code 0, the golden is 1; stdout '{ ... "number": 77 ...'` | reverify-02-mutant-P8.txt |
| P11 | F-2 | FAILED-TO-REFUTE, killed 5 | `test_every_post_a_server_error_raises_at_the_bound[*]`: `no line holding 'GitHub API POST "https://api.github.com/repos/o/r/pulls" failed: HTTP 500' names the count 3` | reverify-02-mutant-P11.txt |
| P12 | F-2 | FAILED-TO-REFUTE, killed 5 | same row: `no line of the raised error holds the last answer's '... failed: HTTP 500': ['ERROR: 3 POSTs of create-pr ...', 'ERROR: Details: {']` | reverify-02-mutant-P12.txt |
| P13 | F-2 | FAILED-TO-REFUTE, killed 5 | same row: `... holds the last answer's '... failed: HTTP 500': ['ERROR: create-pr failed']` | reverify-02-mutant-P13.txt |
| P20 | F-3 | FAILED-TO-REFUTE, killed 5 | `test_the_read_back_reads_every_page[*]`: `exit code 1, the golden is 0; stdout ''` (page 2 never requested; log shows POST 2 and 3, then the bound error) | reverify-02-mutant-P20.txt |
| P21 | F-4 | FAILED-TO-REFUTE, killed 5 | `test_a_head_holding_the_separator_is_read_back_as_given[*]`: `the fake GitHub host has no route for GET https://api.github.com/repos/o/r/pulls?head=o%3Asomeone%3Aissue-17-wrapper&base=main&state=open&per_page=100` | reverify-02-mutant-P21.txt |

In every run the other 46 rows pass, and the failures sit at the mutated behaviour.

## 2. New mutants at the new rows' weak spots

| Id | Claim attacked | Mutation | Result | Capture |
|---|---|---|---|---|
| N1 | AC-4 count, supplied by the `ERROR: Details:` line | `_server_errors_spent`: message `str(error)` alone; count moved into a one-line string `details` (logged `Details: "3 POSTs of create-pr ..."`) | FAILED-TO-REFUTE, killed 5: `no line holding '... HTTP 500' names the count 3: ['ERROR: GitHub API POST ... failed: HTTP 500']`. The count is searched only in lines that hold the failure text; an indented-JSON details record's `ERROR:` line is `ERROR: Details: {` (P12 capture) | reverify-02-mutant-N1.txt |
| N2 | AC preamble "`pulls/list`, every page": every page's records | `read_back`: every page requested through `transport.page_responses`, each page's records REPLACE the previous page's, so only the last page's are returned | **REFUTED: 51 passed, exit=0** | reverify-02-mutant-N2.txt |
| N3 | qualified-head row; AC-3 "the same POST" | `post()`: body `head` `someone:issue-17-wrapper` -> `issue-17-wrapper`; read-back head still as given | FAILED-TO-REFUTE, killed 5: `AC-2/head-holding-the-separator/HTTP-500: the requests other than GET differ from the golden` | reverify-02-mutant-N3.txt |
| N4 | the F-1 row's count check (P8 stopped at the exit code) | a resend-422 re-read listing more than one re-raises the 422 as it came (exit 1, no count) | FAILED-TO-REFUTE, killed 5: `no line of the raised error names the 2 pull requests listed: ['ERROR: GitHub API POST ... failed: HTTP 422', 'ERROR: Details: {']` | reverify-02-mutant-N4.txt |

## 3. Vacuity scan of the rework: FAILED-TO-REFUTE

- A search of R for `skip|xfail|importorskip|deselect` and for commented-out `assert`, `def test_` or `_run(` finds
  nothing. No `pyproject.toml` or `conftest.py` changed (`git diff --name-only ca203e1 f056799 -- . ':!.claude/specs'`
  = R only).
- Every removed code line has a value-equal replacement for the 36 original rows: `ARGV` -> `_argv(head=fx.FEATURE_BRANCH)`
  (same tuple); `POST_BODY`/`POST_SENT` -> `_post_sent(head=...)` (same dict); `HEAD_FILTER` same value through
  `HEAD_SEPARATOR = ":"`; `READ_BACK_VALUES` -> `_read_back_values(head=HEAD_FILTER)` (same four pairs);
  `RecoveryRow.case` with the defaults `head`, `read_back_head`, `further_routes=()` builds the same argv, routes,
  route query and writes. All 8 original test functions remain. Only the AC-4 body changed: `holding` narrowed from
  every stderr line to the `ERROR:` lines (a subset, so stricter), and `counted` is unchanged.

## 4. Whole-suite verdict: FAILED-TO-REFUTE

CI run 53276866405 (`ci`, pull_request, PR #237), from `ci runs --sha`, `wait-run` (exit 0) and `get-run`:
`completed`/`success`, `head_sha` f05679963238cbc114b302678030a6bd4e4301ef = `git rev-parse HEAD` of the worktree.
`get-jobs`: all 10 jobs `success`: installer-e2e (ubuntu-latest), installer-e2e (windows-latest), e2e, verify (lint),
verify (types), verify (security), verify (tests), forge, forge-gitlab, report. Capture: reverify-02-full-suite.txt.

## 5. Red for the right reason and coverage (delta)

The rework adds rows against an unchanged implementation, so the mutant runs above are their red runs. Every run
collected 51 items, and every failure is an `AssertionError` or the fake host's refusal of an unrouted request; none is
a load error. The `HEAD_SEPARATOR` branch of `read_back_head` (cycle-1 §5) now runs (P21 killed), and the message of
`_server_errors_spent` is asserted (P11, P12, P13 and N1 killed). AC-4 does not name `status_code` or `details`, so
they are not graded. REFUTED for "every page" (F-5).

## Findings

- F-1, F-2, F-3 (as stated in cycle 1: the first page only) and F-4: closed. P8, P11, P12, P13, P20 and P21 are each
  killed at the mutated behaviour.
- F-5 (AC preamble: "The read-back is `pulls/list`, every page"; `_PullRequestCreation.read_back`: "every page's open
  pull requests ... in page order"): `test_the_read_back_reads_every_page` puts the one pull request on the LAST page
  only, with page 1 empty. A read-back that follows every `rel="next"` but keeps only the last page's records (N2)
  therefore passes 51/51. Suppose page 1 lists #77 and names a next page, and page 2 lists none. The implementation
  returns [#77]. N2 returns [], so `_create_recovering` skips its `if listed:` branch and, with `sent < CREATE_ATTEMPTS`,
  resends the POST. N2 is not an equivalent mutant. No row holds a record on a page other than the last, and no row
  holds records on two pages.

## Tree restored

Each mutation was reverted with `git checkout -- src/payload/scripts/github_api/commands/pulls.py`, and
`git status --porcelain --untracked-files=no` was empty after each revert and at the end. On the restored tree, R plus
`test/test_forge_support.py` give 127 passed (reverify-02-restored-green.txt). Nothing was committed, and nothing was
written outside evidence/verify/.

Verdict: REFUTED F-5
