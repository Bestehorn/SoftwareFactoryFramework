# Verify 02: issue #159 (tier S), HEAD ebe80bd (rework) on 61eaf5f (impl), spec 97c0c98, base 1e43fc3

Worktree `.claude/worktrees/issue-159`. Before this run `git status --porcelain` printed nothing. Scope: V1-1 from
`verify-01.md` and the diff `61eaf5f..ebe80bd`.

## Procedure

| Claim | Command | Result |
|---|---|---|
| 1 Suite verdict | `git rev-parse HEAD`; `git ls-remote --heads origin issue-159-quoted-search-comment-hit`; `github_wrapper.py ci runs --sha ebe80bd0a6efe2d5585107ffa071a2cf7fccf7df` (main checkout) | HEAD `ebe80bd0a6ef...`. ls-remote printed nothing. The wrapper answered `{"runs": [], "cut": null}`. The branch is not pushed, so the whole-suite verdict is PENDING (the PR's CI run). Per the dispatch, the full suite was not run locally |
| 2 Rework diff | `git diff --numstat 61eaf5f ebe80bd` | `14 0` on `src/payload/test/test_github_api_issue_search.py`. The other 4 files are evidence (`REPORT.md`, `rework-01-green.txt`, `rework-01-mutant-m13.txt`, `verify/verify-01.md`), all additions only. There are 0 deleted lines and no product file, so `_issue_search.py` is byte-for-byte the code verify 01 graded |
| 3 Green | `run_tests.py` on `test_github_api_issue_search.py`, `test_github_api_issue_search_properties.py` and `test_github_api_search_contract.py` | `260 passed`, exit 0. That is 259 from verify 01 plus the new row |
| 4 M13 (V1-1) | `_ListedComment.of`: `url=_text(mapping=comment, name=FIELD_HTML_URL, what=WHAT_LISTED_COMMENT)` changed to `url=comment.get(FIELD_HTML_URL)`, then the same three modules, then `git checkout HEAD -- <file>` | `1 failed, 259 passed`, exit 1. Only `#159 UB-2/exit-1/a-listed-holder-without-an-html-url-is-unusable` failed, in `judge` on `AssertionError: ... exit 0, not 1`. The mutant printed a comment hit whose `comment_url` came from `issues/get-comment` (`...issues/93#issuecomment-991`). KILLED |
| 5 M13b (same line) | `url=str(comment.get(FIELD_HTML_URL))`, then the same run and restore | `1 failed, 259 passed`, exit 1. The same row failed on `exit 0, not 1`, with `"comment_url": "None"` printed. KILLED |
| 6 M0, new row on the base | `_issue_search.py` replaced by `git show 1e43fc3:<file>`, then the same run and restore | `8 failed, 252 passed`, exit 1. The failures are verify 01's 7 M0 rows plus the new row, which failed on `AssertionError: ... exit 0, not 1` (the item hit `title_or_body` was printed). The row is red on the base for an assertion, not a load error |
| 7 Vacuity | Read all of the diff of the test file | It adds 4 fixture constants, 2 locals and 1 `search_case` inside `_comment_read_failure_cases`. It has no `skip`, `xfail`, `pytest.mark`, deselect, `importorskip` or commented-out code. The row is collected by `test_a_failed_request_stops_the_verb_with_exit_1` (`rows_of(criteria=(AC_2_6,))`), whose `judge` asserts the exit code, that stdout is empty, that the requests sent are exactly the search page and `issues/93/comments` page 1, and that every request was routed |
| 8 Existing rows unchanged | `git diff --numstat` (0 deletions); Grep for `NO_URL_COMMENTS_ISSUE`, `COMMENT_991`, `number=93` | Each new name is defined once, and the only uses are in the new row. Issue 93 and comment 991 are used nowhere else. No existing constant, row, route or expected `sent` is edited |

## Why the row kills M13 and is not vacuous

- Fixtures:
  - `COMMENT_991` is `COMMENT_991_AS_READ` with `html_url` null, and its `body` is `HOLDER_BODY`, so it holds the
    phrase.
  - The row routes `issues/get-comment` 991 to `COMMENT_991_AS_READ`, which has a string `html_url`. It leaves that
    read out of the expected `sent`.
- With the fix, `_text` raises on the null, so the verb exits 1 and prints nothing. The run sends 2 requests.
- With M13 or M13b, the null is accepted.
  - M13: `complete` reads `issues/get-comment` and prints the hit.
  - M13b: the text `"None"` is printed as `comment_url`.
  - Either way the run exits 0, and the exit-code assertion fails first. Under M13 the `sent` assertion would fail
    next, because of the third request.
- The row fails on the base, passes on the fix and fails under both mutants. It pins UB-2's `html_url` half for a
  holder, the case verify 01 showed turning exit 1 into exit 0.

## Findings

- V1-1 FAILED-TO-REFUTE (closed): M13 is killed by the new row on an assertion (step 4). M13b on the same line is
  killed too (step 5).
- Not refuted:
  - The other 19 mutants killed in verify 01 stand, because the product code is unchanged and no test line was
    deleted (step 2).
  - O-1 (M18) and O-2 are unchanged from verify 01. The diff touches neither.
- O-3, not refuted, no criterion: the docstring of `test_a_failed_request_stops_the_verb_with_exit_1` still names only
  "a comment of it without an integer `id`" for issue #159 UB-2, while `_comment_read_failure_cases`'s docstring
  names both `id` and `html_url`. A docstring asserts nothing, so no test is weakened by it.
- Nothing in `61eaf5f..ebe80bd` weakens a test: there are 0 deletions, and the only code change is the added row.

## Tree restored

- After every mutant, `git checkout HEAD -- src/payload/scripts/github_api/commands/_issue_search.py` ran.
- After the last restore, the file was byte-identical to its pre-run bytes (`restored byte-identical=True`).
  `git diff --exit-code -- src/ test/` exited 0, and `git status --porcelain` printed nothing.
- No code or test was edited, and nothing was committed or pushed.
- The driver script and its captures were in the main checkout's `tmp/`, and they were deleted after this report was
  written.
- The only file this run adds to the worktree is this report.

Verdict: VERIFIED
