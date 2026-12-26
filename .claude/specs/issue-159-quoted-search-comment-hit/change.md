# Change: a quoted `issue search` phrase only a comment holds prints its comment hit

Tier: S. Kind: BUGFIX.

## User Prompts

> Is the quoted-phrase comment label in issue search filed as an issue on the backlog? If not, then use the issue intake
> agent to file it.

Operator, 2026-12-26: the request issue #159 quotes.

> /auto-work

Operator, 2026-12-26: started this run.

## Ask

`issue search '"Deferral recorded at design time"' --kind issue` prints #85 as `matched` `title_or_body`, though only
a comment of #85 holds the phrase: GitHub's text match for a quoted phrase only a comment holds has `object_type` null,
`object_url` the API root and `matches` empty (issue #159 probe comment), so `_comment_id` names no comment. Name the
comment (DL-002), keeping the shared `matched` vocabulary (DL-001); GitLab is unchanged (DL-003).

## Acceptance criteria

Terms (DL-002). A *comment match* is a text match `_comment_id` reads an id from; an *unattributed match* is one whose
`object_type` is not a string; any other is a *title/body match*. An unattributed match's *phrase* is its `fragment` up
to the first `\x1f\x1e` (all of it without one; empty for a non-string `fragment`); its *key* is the phrase's letters
and digits (`str.isalnum`), casefolded. A comment *holds* a non-empty key when its `body`, reduced alike, contains it.

- AC-1: WHEN an admitted item has an unattributed match, and each of its text matches is a comment match or an
  unattributed match some comment of the item holds, THE search verb SHALL print no hit of that item with `matched`
  `title_or_body`.
- AC-2: WHEN comments of an admitted item hold an unattributed match's key, THE search verb SHALL print a comment hit
  for each, `comment_id` its `id` and `comment_url` its `html_url` as `issues/list-comments` answered them, reading no
  `issues/get-comment` for it; one hit per distinct comment id, in the order the text matches first name them, an
  unattributed match naming its holders in answer order.
- AC-3: THE GitHub and GitLab wrappers SHALL keep one `matched` vocabulary: both `_search_contract.py` copies unchanged
  and one text.

## Unchanged behaviour

- UB-1: THE search verb SHALL CONTINUE TO print a `comment` hit for each distinct comment a comment match names.
- UB-2: THE search verb SHALL CONTINUE TO exit 0 with a hit, 1 on a failed request or an answer it cannot read (an
  `issues/list-comments` read included: nothing printed, no later request), 2 on usage, 10 with no hit.
- UB-3: THE search verb SHALL CONTINUE TO print the item of a comment-only match: as AC-2's comment hits, or as its
  item hit when one of its unattributed matches is held by no comment.
- UB-4: WHEN no admitted item has an unattributed match, THE search verb SHALL CONTINUE TO send exactly today's
  requests; an item the filters drop SHALL CONTINUE TO send no request of its own.
- UB-5: THE GitLab adapter and its tests SHALL CONTINUE TO be as today.

## Design

- `GitHubSearchForge._page_hits`, building the hits of an admitted item with an unattributed match, reads every page of
  `issues/list-comments` of the item's `number` once (`registry.pages`, `per_page` the largest page); the record serves
  a pull request's comments too and answers by ascending id (docs.github.com/en/rest/issues/comments). A comment
  that is not an object holding an integer `id` and a string `html_url` (required by its schema) is a
  `GitHubAPIError`; a non-string `body` holds no key.
- `github_item_hits` stays pure: the comments read reach it as a keyword argument defaulting to none, so
  `github_item_hits(item=)` gives today's hits; each holder counts as a comment the matches name, with its `html_url`.
- `complete` reads `issues/get-comment` only for a comment hit whose `comment_url` is unset.

## Files

`src/payload/scripts/github_api/commands/_issue_search.py`, `src/payload/test/test_github_api_issue_search.py`,
`test/forge/forge_issue_search.py`.

## Tests

Rows of `test_github_api_issue_search.py`, judged by `judge` through `test_the_hits_of_an_item_and_its_comments`
unless named otherwise. `unattributed_match(phrase=)` gives the probe's shape (`object_type` null, `object_url` the API
root, `matches` empty, the fragment the phrase, `\x1f\x1e`, more text); each `issues/list-comments` page has a route
and a `Sent`, `per_page` `LARGEST_PAGE`, later pages by `link`.

- AC-1, AC-2: `an-unattributed-match-prints-the-comment-holding-its-phrase`: of two comments the second holds the
  phrase re-wrapped, in another case, with Markdown and an apostrophe: its comment hit alone, `comment_url` the
  answered `html_url`; sent the search page and `issues/list-comments`, no `issues/get-comment`.
- AC-2: `every-holder-on-every-page-in-answer-order`: two comment pages, a holder on each: both hits in answer order.
- AC-2, UB-1: `a-comment-named-both-ways-prints-once`: a title match, a comment match, an unattributed match that
  comment and another hold: the item hit, then the two comment hits with their answered `html_url`, no
  `issues/get-comment`.
- AC-3: `test_github_api_search_contract.py` `test_the_two_contract_copies_are_one_text`, unedited.
- UB-1, UB-4: every existing row, and `test/test_github_api_issue_search_properties.py` (`github_item_hits(item=)`
  alone), unedited.
- UB-2 (through `test_a_failed_request_stops_the_verb_with_exit_1`): `an-issues-list-comments-read-fails` (no
  `--kind`, a 404: exit 1, nothing printed, the pull-request search not sent) and
  `an-issues-list-comments-answer-is-unusable` (a comment without an integer `id`: exit 1).
- UB-3: `a-phrase-no-comment-holds-keeps-the-item-hit` (one comment's `body` null) and
  `a-phrase-of-no-letter-or-digit-keeps-the-item-hit`: the item hit, `issues/list-comments` sent.
- UB-4 (also through `test_the_filters_narrow_the_query_and_every_answered_item`): `a-dropped-item-reads-no-comments`:
  `--label`, an unattributed item outside it: exit 10, no `issues/list-comments`.
- UB-5: `test_gitlab_api_issue_search.py`, unedited.

Forge case, after `test_a_comment_only_match_prints_its_comment_hit` on the same `search_backlog`:
`test_a_quoted_comment_only_phrase_prints_its_comment_hit`, `issue search '"comment <COMMENT_WORD>"'` (two words of
`COMMENT_BODY` that A's title and body do not hold together), through `_await_hit`'s bounded wait, which also
returns the document it found the hit in: exit 0 with `search_backlog.comment_hit`, and that document holds no hit of A
with `matched` `title_or_body` (AC-1, AC-2, UB-3).

## E2E

The `forge` job of `.github/workflows/ci.yml` (`python scripts/run_tests.py --workers 1 test/forge`) runs the forge
case against the run's `sff-test-*` repository, on the PR and the merged trunk run.

## Tasks

Wave 1 (red: T-1, T-2; then green: T-3; one commit). Red: the AC-1, AC-2, UB-2 and UB-3 rows fail on an assertion
(today the item hit prints and no `issues/list-comments` is sent); the other rows pass before and after.

- [x] T-1 TEST: the fakes, the unit rows, the module docstring's row account. Files:
  `src/payload/test/test_github_api_issue_search.py`. Validates: AC-1 to AC-3, UB-1 to UB-5.
- [x] T-2 TEST: the forge case, the module docstring's case list. Files: `test/forge/forge_issue_search.py`.
  Validates: AC-1, AC-2, UB-3.
- [x] T-3 IMPL: the read, the attribution, `complete`, the module docstring. Files:
  `src/payload/scripts/github_api/commands/_issue_search.py`. Validates: AC-1 to AC-3, UB-1 to UB-5.

## Residuals

- A phrase no comment holds (an edited or deleted comment, or a normalisation GitHub applies that the key does not)
  keeps the item hit.
- A comment holding the key only after the reduction (words run together) is a holder.
- Each item with an unattributed match costs `issues/list-comments` reads on the core REST limit, printed or not.
- GitHub's schema allows a null `object_type` but gives it no meaning (docs.github.com/en/rest/search/search "Text
  match metadata"); a change in the shape falls back to today's item hit.
