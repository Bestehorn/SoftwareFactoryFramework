# Evidence report — issue #159

A quoted `issue search` phrase that only a comment holds now prints that comment's hit, not the item's
`title_or_body` hit. Tier S (`change.md`, DL-001).

## What changed

GitHub answers such a phrase with a text match that names no object: `object_type` null, `object_url` the API
root, `matches` empty, and the phrase followed by `\x1f\x1e` (the probe comment on #159). The GitHub adapter
(`src/payload/scripts/github_api/commands/_issue_search.py`) now treats a text match whose `object_type` is not a
string as unattributed. For an admitted item with such a match, `GitHubSearchForge` reads the item's comments once
(`issues/list-comments`, every page), and `github_item_hits` prints a comment hit for each comment whose body holds
the phrase, comparing letters and digits only, casefolded. The listed `html_url` is the hit's `comment_url`, so no
`issues/get-comment` is sent for it. A phrase that no comment holds keeps the item hit. The shared contract and the
GitLab adapter are unchanged (DL-001, DL-003).

In passing, a shape error that read "answered a issue comment" now reads "answered a comment".

## Captures

| Step | Red | Green |
|---|---|---|
| Wave 1 (T-1 to T-3) | `red-wave-1.txt`: 7 failed (all AssertionError), 263 passed; red-for-right-reason OK | `green-wave-1.txt`: 330 passed |
| Rework 01 (V1-1) | `rework-01-mutant-m13.txt`: under the verifier's M13 (the listed `html_url` unchecked), 1 failed (the new row), 259 passed | `rework-01-green.txt`: 260 passed |

`checks.txt`: `run_checks.py --group lint --group types --group security`, 5 of 5 passed.

## Review and verification

- Combined review iteration 01: NOT-READY on B1, because an existing property test calls `github_item_hits(item=)`
  alone; the comments became a keyword with a default (DL-004). Iteration 02: READY, 0 findings (DL-005).
- Verify iteration 01 (`verify/verify-01.md`): REFUTED V1-1. 19 of 21 mutants were killed; M13, a listed comment's
  `html_url` left unchecked, survived, because no row answered a holder without one (UB-2). The rework adds the row
  `a-listed-holder-without-an-html-url-is-unusable` (exit 1, nothing printed, no `issues/get-comment`); M13 now fails
  it. The other survivor (M18) differs only on an out-of-schema `object_type` and was not refuted.
- Verify iteration 02 (`verify/verify-02.md`): VERIFIED. M13 and a second mutant on the same line fail the new row
  on its exit code; against the base `_issue_search.py` the new row fails too, and on the fix 260 rows pass.

## CI

The PR's run is the whole-suite verdict. The `forge` job runs
`test_a_quoted_comment_only_phrase_prints_its_comment_hit` against the run's `sff-test-*` repository: the
end-to-end check.
