# Test architect — design review, iteration 03 (delta b74ea62..affd6c6)

Iteration-02 findings at their fix sites:
- B1 (consolidated B1), per-search `result_cap`: resolved. The AC-3.2 case now runs with no `--kind`: `is:issue`
  answered in full, and `is:pull-request`'s `total_count` above its own items but not above both searches' items. A rule
  that reads only the first search, or that compares one `total_count` with both searches' items, prints `[]` on it.
- B2 (consolidated B2), the GitHub re-check: resolved. For the `--author` with a space and the `--label` with `"`, the
  fake answers an item whose `user.login` or `labels[].name` is not that value. An adapter that skips `Filters.admits`
  prints that item.

New in the delta:

### B1 — No case fails on an adapter that skips an all-dropped page, the reason D2 was restated
Severity: B
Location: design.md § Correctness Properties, AC-3.1 (the example), against § D2 `SearchForge.searches` as affd6c6 restates it
Defect: affd6c6 restates `searches` as an iterator over pages that yields an empty list when every answer on a page
drops, so the driver, not the adapter, decides whether a further page is read. The AC-3.1 property runs the driver on
generated pages, not an adapter. The AC-3.1 example holds no page whose answers all drop. An adapter that keeps
iteration 2's hit iterator, or that yields only non-empty pages, passes every listed case. The two differ only when
round one reaches a search after `limit + 1` hits are already held. D6 step 1 takes one hit per search per round, so
that needs three searches and `--limit 1`: GitLab with no `--kind`. GitHub sends at most two searches, so no GitHub
case can tell them apart.
Material-because: AC-3.1 ("read each forge search it sends page after page until it holds more hits than its limit");
wrong-behaviour: a hit-iterator adapter reads the `notes` scope's second page after the extra hit is held, and no oracle
fails.
Proposed-edit: replace "- Example, both: hits spread over pages, with the limit met on a later page. The recorded
requests hold each search's first page and no page after the one holding the extra hit." with "- Example, both: hits
spread over pages, with the limit met on a later page. The recorded requests hold each search's first page and no page
after the one holding the extra hit. On GitLab with no `--kind` and `--limit 1`, `issues` and `merge_requests` answer
one hit each, and the `notes` first page is full (`MAX_PER_PAGE` notes), names a next page and holds only system notes.
The recorded requests are exactly those three pages."
(The page must be full: D5 chunks notes in groups of up to `MAX_PER_PAGE` from `Transport.pages`' item stream. A short
page that names a next page would make a correct adapter fetch that page.)

### D1 — The `Filters.admits` property does not say it runs both label rules
Severity: D
Location: design.md § Correctness Properties, AC-1.4, the Property line
Defect: "a reference that takes both label rules" can be met by a property that runs `fold_labels` with only one value.
Proposed-edit: replace "equals a reference that takes both label rules, over generated label lists" with "equals a
reference, for both `fold_labels` values, over generated label lists".

The rest of the delta, checked with no finding:
- `is:pull-request`: it stands at D4's two sites, in AC-1.2, and in the AC-1.1, AC-1.2 and AC-3.2 entries. A search of
  both artefacts for `is:pr` finds nothing. The AC-1.1 and AC-1.2 cases assert `q` exactly. D10's GitHub cases with
  no `--kind` send both searches, and any exit other than 0 or 10 fails at once, so a 422 on the spelling fails the
  `forge` job.
- `Filters.admits(fold_labels=)`: the AC-1.4 entry fails if either adapter passes the other value. A label in another
  case is admitted on GitHub and prints no hit on GitLab. D10's `--label forge-search-label` is the label's exact
  name, so the GitLab forge case still holds under the exact comparison.
- D2 and D6: the round-one rule of D6 step 1 ("a page beyond its first only while the driver holds fewer than
  `limit + 1` hits") can now be applied page by page. The AC-3.1 property's "searches (each a list of pages of hits)"
  matches D2.
- AC-2.5's restated text ("the ISO 8601 calendar date or date-time form that design.md D3 fixes") now agrees with the
  week-date refusal case. The old "not ISO 8601" contradicted that case.
- D3's `--author` meaning and D10's `push_branch` naming change no oracle. The Testing Strategy forge row now names
  both edited forge modules.

## Coverage

GH `test_github_api_issue_search.py`, GL `test_gitlab_api_issue_search.py`, CC `test_github_api_search_contract.py`,
PR `test/test_github_api_issue_search_properties.py`, TR `test_github_api_transport.py`, VI
`test/test_wrapper_verb_instructions.py`, FG both `forge_issue_search.py` (CI jobs `forge`, `forge-gitlab`).

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | GH two `q` (`is:issue`, `is:pull-request`), both sent at `--limit 1`; GL three scopes, `search_type` basic | COVERED |
| AC-1.2 | GH only the kind's search; GL scope table, other-kind note | COVERED |
| AC-1.3 | PR `github_item_hits`; GH, GL comment-only and dropped-note cases | COVERED |
| AC-1.4 | GH `q` qualifiers, re-check drops; label case per forge; GL local filters; PR `Filters.admits` | COVERED |
| AC-2.1 | CC parser comparison and byte identity | COVERED |
| AC-2.2 | CC cross-forge; GH, GL key order and D7 rows | COVERED |
| AC-2.3 | GH, GL exit 0 | COVERED |
| AC-2.4 | GH, GL exit 10, exact empty document | COVERED |
| AC-2.5 | GH, GL refusals (week date included); PR `searchable_query`, instants | COVERED |
| AC-2.6 | GH, GL error at first page, later page, parent list, `complete` | COVERED |
| AC-2.7 | each kind and filter exits 0 on both fakes; `EXIT_*` exactly 0, 1, 2, 10 | COVERED |
| AC-3.1 | PR driver on both copies; GH, GL multi-page case; GL all-dropped `notes` page | GAP (B1) |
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

NOT-TEST-READY (28 COVERED, 1 GAP: AC-3.1)

NOT-CLEAN (0 A, 1 B)
