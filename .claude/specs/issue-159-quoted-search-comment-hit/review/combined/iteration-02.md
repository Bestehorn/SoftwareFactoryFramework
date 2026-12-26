# Combined review — issue-159-quoted-search-comment-hit — iteration 02 (delta)

## Iteration 01 findings

- B1 RESOLVED. § Design now says the comments reach `github_item_hits` "as a keyword argument defaulting to none, so
  `github_item_hits(item=)` gives today's hits". § Tests lists `test/test_github_api_issue_search_properties.py`
  (`github_item_hits(item=)` alone) as unedited under UB-1 and UB-4. That test's only call is
  `list(github_item_hits(item=item))`. Every match it draws has a string `object_type` (`TextMatch.object_type: str`,
  drawn as `IssueComment` or `Issue`), so no drawn match is unattributed and `_reference_hits` still holds.
- C1 RESOLVED. The Terms now say the phrase is "empty for a non-string `fragment`". The key is then empty, and only a
  non-empty key can be held ("holds a non-empty key"), so such an item keeps its item hit (UB-3). This is the
  empty-key path that `a-phrase-of-no-letter-or-digit-keeps-the-item-hit` exercises.
- C2 RESOLVED. The forge case now reads "through `_await_hit`'s bounded wait, which also returns the document it found
  the hit in". `_await_hit` and its only caller, `_assert_found`, are both in `test/forge/forge_issue_search.py`, and
  that file belongs to § Files and to T-2.
- D1 RESOLVED. § Residuals now says "GitHub's schema allows a null `object_type` but gives it no meaning
  (docs.github.com/en/rest/search/search "Text match metadata")".

## Delta check

No new finding. I checked the fix sites against the code:

- Every existing text match fixture carries a string `object_type`: `_text_match` through `title_match` and
  `comment_match` in `src/payload/test/test_github_api_issue_search.py`, and `_github_text_match` in
  `test_github_api_search_contract.py`. So no existing row has an unattributed match, and UB-4's "exactly today's
  requests" holds for those rows unedited.
- `registry.pages` exists with the signature § Design uses. `issues/list-comments` is a registered record
  (`families/issues.py`), and `commands/issues.py` `get-issue-comments` already pages it.
- DL-004 notes that the two-word forge phrase may already pass before the fix. § Tasks claims red only for the unit
  rows of AC-1, AC-2, UB-2 and UB-3, so the spec is consistent with that note. The forge phrase `comment quokka` is
  held by `COMMENT_BODY` and is not held together by `ISSUE_TITLE` or `ISSUE_BODY`.
- The criterion ids are still AC-1 to AC-3 and UB-1 to UB-5, the same as in iteration 01, so the pass added no
  requirement.
- `change.md` is 7,989 bytes with LF line ends and no CR, and no line is over 120 columns.

## Coverage (the rows that changed since iteration 01)

| Criterion | Test(s) | Status |
|---|---|---|
| UB-1 | existing AC-1.3 rows; property test unedited; `a-comment-named-both-ways-prints-once` | COVERED |
| UB-4 | every existing row; property test unedited; `a-dropped-item-reads-no-comments` | COVERED |

The other rows are unchanged from iteration 01 and all read COVERED. The security lens finds nothing new: the delta
touches no request, no link-following and no printed field.

Verdict: READY
A=0 B=0 C=0 D=0
