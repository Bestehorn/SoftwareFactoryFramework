# Combined review — issue-159-quoted-search-comment-hit — iteration 01

### B1 — The design lets `github_item_hits` take a required argument that an unlisted property test does not pass
Severity: B
Location: change.md § Design (second bullet); § Tests (UB-1, UB-4); § Files
Spec text: "`github_item_hits` stays pure: the comments read, or the attribution a second pure function makes from them,
reach it as an argument"
Defect: `test/test_github_api_issue_search_properties.py`
`test_an_item_gives_its_item_hit_unless_only_comments_matched_and_one_hit_per_matched_comment` calls
`github_item_hits(item=item)` with no other argument. It is in neither § Files nor § Tests. So the obvious
implementation, a required `comments` keyword, makes it raise `TypeError`, while § Tasks says every other test passes
before and after.
Evidence: that test's body, `hits = list(github_item_hits(item=item))`. Its `item_cases` strategy draws only `Issue` or
`IssueComment` as `object_type` (`_comment_match`, `_item_match`, `_non_id_comment_match`,
`_issue_at_comment_url_match`), so no drawn item has an unattributed match, and its reference `_reference_hits` holds
once the argument is optional. `pyproject.toml` `testpaths` includes `test`, so CI's `tests` group runs it.
Material-because: regression. An existing test that protects UB-1 and UB-4 goes red, and `tests-must-not-fail.md`
forbids editing it outside the Files list.
Proposed-edit: replace "reach it as an argument" with "reach it as a keyword argument whose default is no comments
read, so `github_item_hits(item=)` gives today's hits". Add to § Tests: "- UB-1, UB-4:
`test/test_github_api_issue_search_properties.py`
`test_an_item_gives_its_item_hit_unless_only_comments_matched_and_one_hit_per_matched_comment`, unedited (every drawn
`object_type` is a string)."

### C1 — No phrase is defined for a match without a string `fragment`
Severity: C
Location: change.md § Acceptance criteria, Terms
Spec text: "An unattributed match's *phrase* is its `fragment` up to the first U+001F U+001E (`\x1f\x1e`), all of it
without one"
Defect: The response schema does not require `fragment`, and the Terms give no phrase for a match that lacks one. One
implementation would read it with `_text` and exit 1 ("an answer it cannot read", UB-2); another would keep the item
hit (UB-3). Today such an item prints its item hit and exits 0, because `github_item_hits` reads no `fragment`.
Evidence: docs.github.com/en/rest/search/search "Search issues and pull requests" response schema:
`text_matches[].fragment` is a string and is not required. `_issue_search.py` `_text`, `github_item_hits`.
Proposed-edit: append to that sentence: ", and empty when `fragment` is not a string". Its key is then empty, so no
comment holds it, which matches "a non-string `body` holds no key".

### C2 — `_await_hit` returns the hit, not the document the forge case asserts on
Severity: C
Location: change.md § Tests, forge case
Spec text: "through `_await_hit`'s bounded wait: exit 0 with `search_backlog.comment_hit`, and that document holds no hit
of A with `matched` `title_or_body`"
Defect: `_await_hit` returns only `found[0]`, the hit, and `_assert_found` uses it for the other cases. The case can
reach "that document" only through a change to `_await_hit` that the spec does not name, or through a second search,
which is a different document.
Evidence: `test/forge/forge_issue_search.py` `_await_hit` (`-> Mapping[str, Any]`, `return found[0]`), `_assert_found`.
Proposed-edit: "through `_await_hit`'s bounded wait, `_await_hit` returning the document it found the hit in as well:
exit 0 with …".

### D1 — The residual says GitHub documents none of the shape, but its schema allows a null `object_type`
Severity: D
Location: change.md § Residuals, last bullet
Spec text: "GitHub documents none of the unattributed shape"
Evidence: docs.github.com/en/rest/search/search "Search issues and pull requests" response schema: `object_type` is
"string or null"; "Text match metadata" gives `object_type` only as "The name for the type of resource that exists at
the given `object_url`".
Proposed-edit: "GitHub's schema allows a null `object_type` but gives no meaning for it, for an API-root `object_url`
or for an empty `matches` (docs.github.com/en/rest/search/search "Text match metadata"); if the shape changes, the verb
falls back to today's item hit."

## Coverage (tier S, combined)

| Criterion | Test(s) | Fails today | Status |
|---|---|---|---|
| AC-1 | `an-unattributed-match-prints-the-comment-holding-its-phrase`; forge `test_a_quoted_comment_only_phrase_prints_its_comment_hit` | yes (item hit printed) | COVERED |
| AC-2 | the AC-1 row; `every-holder-on-every-page-in-answer-order`; `a-comment-named-both-ways-prints-once`; forge case | yes | COVERED |
| AC-3 | `test_the_two_contract_copies_are_one_text`; neither copy is in § Files | on any one-sided edit | COVERED |
| UB-1 | existing AC-1.3 rows; `a-comment-named-both-ways-prints-once` | regression guard | COVERED once B1 is applied |
| UB-2 | `an-issues-list-comments-read-fails`; `an-issues-list-comments-answer-is-unusable`; existing AC-2.6 rows | yes (exit 0 today) | COVERED |
| UB-3 | `a-phrase-no-comment-holds-keeps-the-item-hit`; `a-phrase-of-no-letter-or-digit-keeps-the-item-hit`; forge case | yes (`sent`) | COVERED |
| UB-4 | every existing row; `a-dropped-item-reads-no-comments` | regression guard | COVERED once B1 is applied |
| UB-5 | `test_gitlab_api_issue_search.py`, unedited | regression guard | COVERED |

Security lens (forge answers as input): no finding. `issues/list-comments` follows `link` targets only on `API_ROOT`'s
origin (`Transport._page_responses` `allowed_origin`). `issue_number` is percent-encoded, and dot segments are refused
(`registry._encode_path_value`). Comment bodies are compared and never printed, and `html_url` is printed exactly as
`issues/get-comment` gave it before.

Verdict: NOT-READY
A=0 B=1 C=2 D=1
