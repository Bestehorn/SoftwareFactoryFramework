# Verifier report 03 (delta, last cycle): issue #236, branch issue-236-create-post-5xx-recovery, HEAD 741675c (PR #237)

Scope: rework commit 741675c against cycle 2's F-5 (`verifier-report-02.md`, f056799). `git diff ca203e1 741675c --
src/payload/scripts` is empty (`reverify-03-restored-green.txt`), so `pulls.py` is unchanged. Outside the spec
directory, 741675c changes only `src/payload/test/test_github_api_create_pr_recovery.py` (R: 51 -> 61 rows, 11 -> 13
test functions). Every mutant run was `python scripts/run_tests.py --workers 1
src/payload/test/test_github_api_create_pr_recovery.py` (61 collected), and every mutation was reverted with
`git checkout -- src/payload/scripts/github_api/commands/pulls.py`.

## 1. Mutants

| Id | Claim attacked | Mutation | Result | Killing rows: failure line | Capture |
|---|---|---|---|---|---|
| N2 | F-5: "every page" keeps every page's records | `read_back` reads every page through `transport.page_responses`, and each page REPLACES the previous page's records. Byte-identical to cycle 2 (`index a924694..2de0580`) | FAILED-TO-REFUTE, killed 10/61 | `..._keeps_the_first_page_after_reading_the_next[*]`: `AC-2/one-listed-on-the-first-page-of-two: exit code 1, the golden is 0; stdout ''` (the log shows POSTs 1-3, then the bound error: #77 on page 1 is lost). `..._listing_one_on_each_page_raises_naming_the_count[*]`: `exit code 0, the golden is 1; stdout '{ "number": 78 ...'` (only page 2 is kept) | reverify-03-mutant-N2.txt |
| P20 | "every page" (cycle 1's F-3), a regression check of the helper refactor | `registry.pages` -> `registry.call`, the first page only (`index a924694..6e898e3`, as in cycles 1 and 2) | FAILED-TO-REFUTE, killed 15/61 | `test_the_read_back_reads_every_page[*]`: `exit code 1, the golden is 0; stdout ''`, the same failure line as cycle 2. First-page row: the timeline `Right contains one more item: Sent(method='GET', ... 'page': ['2'])`. Each-page row: `exit code 0, the golden is 1; stdout '{ "number": 77 ...'` | reverify-03-mutant-P20.txt |
| N5 | AC-2 across pages: a later page's records count | Pages are accumulated, but paging STOPS at the first page that lists any pull request (`index a924694..e7f1919`) | FAILED-TO-REFUTE, killed 10/61 | First-page row: the timeline `Right contains one more item: Sent(method='GET', ... 'page': ['2'])`. Each-page row: `exit code 0, the golden is 1; stdout '{ "number": 77 ...'` | reverify-03-mutant-N5.txt |
| N6 | "every page" past the second | Pages are accumulated, but at most TWO pages are read (`index a924694..9454b2d`) | Survives, 61 passed, exit=0. Not a finding (below) | none | reverify-03-mutant-N6.txt |

In the N2, P20 and N5 runs every other row passes, and every failure is an `AssertionError` at `assert_outcome` (exit
code) or at `_run`'s timeline assertion, which is the mutated behaviour.

N6 is not a finding, for two reasons:

1. Nothing in the diff can be mutated into N6. The change's read-back is `list(registry.pages(...))`: it has no page
   loop, counter or bound. Its one paging choice is `pages` over `call`, and P20 is that choice's mutant, killed. The
   loop that follows `rel="next"` is `transport._page_responses` (`while next_url is not None`). No branch commit
   touches `transport.py` or `registry.py` (`git log origin/main..HEAD` on both paths is empty; UB-1). That loop's
   third page is asserted by `test_github_api_transport.py` `test_link_pages_are_followed_as_given`, over the
   `LINK_CASES` rows "page-numbers" and "next-among-prev-first-last", three pages each.
2. N6 is the k=2 member of the family "at most k pages". For any finite set of rows, the member whose k equals the
   largest row survives, so a third-page row would leave "at most three" alive. Its survival is a property-stress
   question beyond the configured examples, not a gap in this suite.

N2 and N5 are different: each is a single wrong implementation, and a two-page row kills it. Both are killed.

A read-back that deduplicates by `number` was not graded. It differs only when the same pull request is listed on two
pages, and change.md AC-2 ("lists exactly one pull request ... more than one") states no count for that case.

## 2. Vacuity scan of 741675c: FAILED-TO-REFUTE

- R has no `skip`, `xfail`, `importorskip` or `deselect`, and no commented-out `assert`, `def test_` or `_run(`
  (Grep: no matches). `git diff --name-only 741675c~1 741675c -- . ':!.claude/specs'` returns R only, so no
  `pyproject.toml` or `conftest.py` changed.
- The removed code lines have value-equal replacements:
  - `FIRST_PAGE_NAMING_THE_NEXT = fx.Reply(body=[], headers={fx.HEADER_LINK: NEXT_PAGE_LINK})` became
    `_first_page_naming_the_next(pulls=())`, which is `fx.Reply(body=list(()), headers={fx.HEADER_LINK: NEXT_PAGE_LINK})`.
  - In `test_the_read_back_reads_every_page`, `fx.StaticRouteSpec(method=fx.METHOD_GET, url=fx.PULLS_PATH,
    replies=(ONE_LISTED,), query=SECOND_PAGE_VALUES)` became `_second_page(pulls=(LISTED_PULL,))`. That is the same
    spec with `replies=(_listing(pulls=(LISTED_PULL,)),)`, and `ONE_LISTED` is defined as exactly that `_listing` call.
  - That row's name, creations, read_backs, exit code, stdout and timeline are unchanged in the diff, and P20 kills it
    with cycle 2's failure line.
  - The other removed lines are module docstring text.
- The two new functions each run `_run`, which asserts exit code, stdout, POSTs and timeline. The each-page row also
  asserts that an `ERROR:` line names 2. No assertion was removed or loosened.

## 3. Whole-suite verdict: FAILED-TO-REFUTE

CI run 53278907630 (`ci`, pull_request, PR #237, run_number 393):

- Found with `ci runs --sha`. `wait-run` exited 0 with `completed`/`success`.
- `get-run`: `completed`/`success`, `head_sha` 741675c6f56b4fd8ad6d6b91742e389bb0a047a9, which equals the worktree's
  `git rev-parse HEAD`.
- `get-jobs`: all 10 jobs `completed success`: forge, installer-e2e (ubuntu-latest), verify (tests),
  installer-e2e (windows-latest), e2e, verify (security), forge-gitlab, verify (lint), verify (types), report.

Capture: reverify-03-full-suite.txt.

## 4. Red for the right reason and coverage (delta)

- The rework adds rows against an unchanged `pulls.py`, so the N2 run is the new rows' red run. It collected 61 items,
  and all 10 failures are `AssertionError`s at `assert_outcome`, none a load error.
- 741675c changes no implementation line, so it adds no line to cover.

## Findings

- F-5: closed. N2 is killed at the mutated behaviour in both new rows: #77 on page 1 is lost and resent to the bound,
  and #78 alone is printed.
- P20 (cycle 1's F-3) is still killed after the helper refactor, now in 15 rows.
- New mutant N5 is killed.
- N6 survives and is not a finding (§1).
- No claim is refuted.

## Tree restored

- Each mutation (N2, P20, N5, N6) was reverted with `git checkout -- src/payload/scripts/github_api/commands/pulls.py`.
  `git status --porcelain --untracked-files=no` was empty after each revert and in reverify-03-restored-green.txt.
- On the restored tree, R plus `test/test_forge_support.py` give 137 passed, exit=0 (reverify-03-restored-green.txt).
- Nothing was committed, and nothing was written outside evidence/verify/.

Verdict: VERIFIED
