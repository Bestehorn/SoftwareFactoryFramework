# Test architect — design review, iteration 02 (delta 24483c7..dd945b8)

Iteration-01 findings at their fix sites:
- B1 (consolidated B3), the cap-page read with a next link: resolved. The AC-3.2 case now asserts no further page and `["result_cap"]`.
- C1: resolved. D9's docstring test matches the fixed constant `0 hits printed, 1 host failure, 2 usage, 10 no hit`.
- C2: resolved. AC-2.7 now fails when a kind or filter exits other than 0, or when the contract defines an exit-5 value.
- C3: resolved. D3's grammar is matched by `_search_contract.py` itself. AC-2.5 lists a week date, which Python 3.11+ `fromisoformat` reads, so the case tells the contract's grammar apart from the interpreter's.

New defects in the changed regions:

### B1 — No AC-3.2 case tells a per-search `result_cap` from the iteration-1 "last page" rule
Severity: B
Location: design.md § Correctness Properties, AC-3.2 (GitHub only), against § D4 `GitHubSearchForge.forge_cuts`
Defect: The revision changed `forge_cuts` from "the last page's `total_count` is greater than the number of items answered" to a judgment for each search, because there are now two searches when no `--kind` is given. The case "a search whose `total_count` is above the items it answered, with no next page, gives `["result_cap"]`" does not say which `--kind` it uses or what the other search answers. Run with `--kind issue` (one search), it also passes the old rule, a rule that reads only the first search, and a rule that compares one search's `total_count` with the items of both searches. With no `--kind`, each of those rules prints `[]` when the `is:pr` search hit the cap.
Material-because: AC-3.2 ("WHEN GitHub ends the read at its per-search result cap while its `total_count` names more results, THE cut SHALL name the result cap") has no case that fails on the two-search path the revision introduced (wrong-behaviour: a capped search reads as complete).
Proposed-edit: replace "- a search whose `total_count` is above the items it answered, with no next page, gives `["result_cap"]`;" with "- with no `--kind`, the `is:issue` search answered in full, and the `is:pr` search's `total_count` above the items it answered but not above the items both searches answered, with no next page, gives `["result_cap"]`;".

### B2 — The GitHub filter re-check has no case in which it must drop an item
Severity: B
Location: design.md § Correctness Properties, AC-1.4 (GitHub), against § D5 `Filters.admits` on GitHub's answered items
Defect: "An `--author` holding a space and a `--label` holding `"` print no hit, as on GitLab" names the argv and the outcome, but not what the fake answers. If the fake answers no item, the case passes even when the GitHub adapter never calls `Filters.admits`. That call is the only GitHub case for B6's re-check. Every other GitHub filter case asserts only `q`, or that an item inside the filter is admitted.
Material-because: AC-1.4 ("print only the hits whose item matches every given filter, on both forges"); security: a filter value that GitHub reads as further qualifiers (`repo:` included) widens the search past the repository, and no oracle fails on that.
Proposed-edit: replace "An `--author` holding a space and a `--label` holding `"` print no hit, as on GitLab." with "An `--author` holding a space and a `--label` holding `"`, for each of which the fake answers an item whose `user.login` or `labels[].name` is not that value, print no hit, as on GitLab."

The rest of the delta, checked with no finding:
- AC-1.1 and AC-1.2: the two GitHub `q` texts. "Both are sent even with `--limit 1`" fails on a driver that concatenates the searches.
- AC-3.1: the property and the example now hold each search's first page, as D6's restated round one does.
- AC-5.2: with no `--kind`, the GitHub round merge (`is:issue` then `is:pr`) and the GitLab scope order give the same hit order on D6's equivalent fakes.
- The GitLab `search_type` `basic` is pinned in the AC-1.1 and AC-4.1 cases through `FakeGitLab.script`'s exact URLs.
- D9's rows match the texts, checked with `test/test_wrapper_verb_instructions.py` `_collapsed` and `_phrase_re` (whitespace-folded and case-sensitive):
  - "open AND closed" already stands in the `prompts/setup-kiro.txt` Rung 2 section ("Search open AND closed issues through the wrapper").
  - The UB-4 phrases lie inside that section.
  - The per-list rows of Part 5.3 and Part 6.2 fit the lists as they are written today.
- `Transport.page_responses`: the off-origin `link` refusal is exercised by the unedited `pages` case in `test_github_api_transport.py`, through the shared generator.

## Coverage

GH `test_github_api_issue_search.py`, GL `test_gitlab_api_issue_search.py`, CC `test_github_api_search_contract.py`, PR `test/test_github_api_issue_search_properties.py`, TR `test_github_api_transport.py`, VI `test/test_wrapper_verb_instructions.py`, FG both `forge_issue_search.py` (CI jobs `forge`, `forge-gitlab`).

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | GH two `q` (`is:issue`, `is:pr`), both sent at `--limit 1`; GL three scopes, `search_type` basic | COVERED |
| AC-1.2 | GH only the kind's search; GL scope table, other-kind note | COVERED |
| AC-1.3 | PR `github_item_hits`; GH, GL comment-only and dropped-note cases | COVERED |
| AC-1.4 | GH `q` qualifiers, case-folded admits; GL local filters; PR `Filters.admits`; GH drop of an item outside a filter | GAP (B2) |
| AC-2.1 | CC parser comparison and byte identity | COVERED |
| AC-2.2 | CC cross-forge; GH, GL key order and D7 rows | COVERED |
| AC-2.3 | GH, GL exit 0 | COVERED |
| AC-2.4 | GH, GL exit 10, exact empty document | COVERED |
| AC-2.5 | GH, GL refusals (week date included); PR `searchable_query`, instants | COVERED |
| AC-2.6 | GH, GL error at first page, later page, parent list, `complete` | COVERED |
| AC-2.7 | each kind and filter exits 0 on both fakes; `EXIT_*` exactly 0, 1, 2, 10 | COVERED |
| AC-3.1 | PR driver on both copies; GH, GL multi-page case | COVERED |
| AC-3.2 | `--limit`, `[]`, cap page with a next link, `incomplete_results`; per-search `result_cap` with two searches | GAP (B1) |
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

NOT-TEST-READY (27 COVERED, 2 GAP: AC-1.4, AC-3.2)

NOT-CLEAN (0 A, 2 B)
