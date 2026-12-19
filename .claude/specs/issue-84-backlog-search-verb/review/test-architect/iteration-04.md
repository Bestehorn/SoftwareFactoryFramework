# Test architect — design review, iteration 04 (delta cdc3c73..a597891, design.md only)

Iteration-03 findings at their fix sites:
- B1 (consolidated B1), the all-dropped page: resolved. The AC-3.1 example now holds the GitLab case with no `--kind`
  and `--limit 1`. `issues` and `merge_requests` answer one hit each, and the `notes` first page is full, names a next
  page and holds only system notes. The oracle is "exactly those three pages". Here is how it runs against D5's unit,
  checked on `gitlab_api/transport.py` `Transport.pages`, which runs `yield from _page_items(...)` and sends the next
  page only when the consumer asks for an item after the last one. A correct adapter yields chunk one as an empty list.
  The driver already holds `limit + 1` = 2 hits, so D6 step 1 asks for nothing more, and the requests are exactly the
  three pages. An adapter that skips empty lists, or iterates hits, pulls a second chunk. That needs page 2, which is
  an unscripted request on `FakeGitLab.script`, so the case fails. The page is full, so a correct chunker (one taking
  `MAX_PER_PAGE` items in answer order) never touches page 2. The record `analytics#search-a-project` is
  `Paging.OFFSET` (`families/analytics.py`), so "names a next page" is a `Link` or `x-next-page` the transport follows.
- D1, the `Filters.admits` property: resolved. It now reads "for both `fold_labels` values".

### C1 — Whether a dropped note's parent is listed is fixed by two oracles, not by D5's text
Severity: C
Location: design.md § D5, Notes, the `gitlab_note_chunk_hits` bullet "with `iids` set to the chunk's distinct
`noteable_iid` values of that kind"
Defect: The bullet does not say the drops above it run before the parent lists are built. Two oracles decide it
instead. One is the new AC-3.1 example: an all-system chunk sends no parent list, because the requests are "exactly
those three pages". The other is AC-1.2's "no parent list is sent for it". An implementer who takes the bullet
literally lists the system notes' parents and finds out only when those cases fail.
Proposed-edit: replace "with `iids` set to the chunk's distinct `noteable_iid` values of that kind" with "with `iids`
set to the distinct `noteable_iid` values of that kind among the chunk's notes the drops above keep, and no list for a
kind with none".

The rest of the delta, checked with no finding:
- D2's bullet "(… D5 gives GitLab's lists)" and D5's "one list per answered item" agree with D6. D6 step 1's round takes
  one hit per search, so the size of the list changes neither the merge order nor the AC-3.1 property's reference.
  That property generates pages of hits for the driver directly. A list per item is finer than an HTTP page, so for
  the GitLab item scopes, "no page after the one holding the extra hit" holds at the HTTP level: the driver stops
  pulling, and `Transport.pages` sends nothing more. The AC-1.1 GitLab case, with all three scopes sent at
  `--limit 1`, keeps its three first pages.
- The notes chunks are now `MAX_PER_PAGE` at a time from the item stream, where before each page was one chunk.
  `Transport.pages` adds `per_page` = `MAX_PER_PAGE`, so on full pages the chunks still line up with the pages. The AC-1.3
  GitLab drop cases, the AC-1.2 other-kind note case and the AC-2.6 parent-list error case keep their oracles.
- D3's `--author` row without the `[bot]` parenthesis: no case used an app author. The new Residuals line adds no
  criterion and needs no test. `requirements.md` is unchanged, and its AC-1.4 still reads "every given filter".
- `issue.py` `_verify_claim` exists and compares `label in labels`, exactly. `_named_user_id` casefolds. Both match
  D5's two rules and the AC-1.4 case per forge.

## Coverage

GH `test_github_api_issue_search.py`, GL `test_gitlab_api_issue_search.py`, CC `test_github_api_search_contract.py`,
PR `test/test_github_api_issue_search_properties.py`, TR `test_github_api_transport.py`, VI
`test/test_wrapper_verb_instructions.py`, FG both `forge_issue_search.py` (CI jobs `forge`, `forge-gitlab`).

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | GH two `q` (`is:issue`, `is:pull-request`), both sent at `--limit 1`; GL three scopes, `search_type` basic | COVERED |
| AC-1.2 | GH only the kind's search; GL scope table, other-kind note, no parent list | COVERED |
| AC-1.3 | PR `github_item_hits`; GH, GL comment-only and dropped-note cases | COVERED |
| AC-1.4 | GH `q` qualifiers, re-check drops; label case per forge; GL local filters; PR `Filters.admits`, both `fold_labels` | COVERED |
| AC-2.1 | CC parser comparison and byte identity | COVERED |
| AC-2.2 | CC cross-forge; GH, GL key order and D7 rows | COVERED |
| AC-2.3 | GH, GL exit 0 | COVERED |
| AC-2.4 | GH, GL exit 10, exact empty document | COVERED |
| AC-2.5 | GH, GL refusals (week date included); PR `searchable_query`, instants | COVERED |
| AC-2.6 | GH, GL error at first page, later page, parent list, `complete` | COVERED |
| AC-2.7 | each kind and filter exits 0 on both fakes; `EXIT_*` exactly 0, 1, 2, 10 | COVERED |
| AC-3.1 | PR driver on both copies; GH, GL multi-page case; GL all-system full `notes` page, exactly three requests | COVERED |
| AC-3.2 | `--limit`, `[]`, cap page with a next link, `incomplete_results`, per-search `result_cap` | COVERED |
| AC-3.3 | GH, GL cut with exit 0, 10 and 1 | COVERED |
| AC-4.1 | GH `search/commits`, `ACCEPT_JSON`; GL `commits`, basic, no `ref` | COVERED |
| AC-4.2 | GH, GL two-page commit case | COVERED |
| AC-5.1 | GH, GL cases through `main` | COVERED |
| AC-5.2 | CC parsers; CC same argv on both fakes | COVERED |
| AC-6.1 | FG comment-word case, bounded wait | COVERED |
| AC-6.2 | FG closed, `--kind pr`, four filters, seed commit, absent word | COVERED |
| AC-7.1 | VI G.4 (both) and `RUNG_2_SETUP_KIRO` rows, present and absent | COVERED |
| AC-7.2 | VI per-list rows at Subcommands, Part 5.3, Part 6.2 | COVERED |
| AC-7.3 | GH, GL docstring tests, the exit-code constant | COVERED |
| AC-7.4 | VI rows; docstring tests | COVERED |
| UB-1 | fork parity, both compat suites, TR `pages` cases, unedited | COVERED |
| UB-2 | `test_github_api_search.py`, unedited | COVERED |
| UB-3 | both marker tests' `issue search xx` row | COVERED |
| UB-4 | VI branch-phrase rows at three Sections | COVERED |
| UB-5 | both standard-library scans | COVERED |

TEST-READY (29 COVERED, 0 GAP)

CLEAN
