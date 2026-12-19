# Best-practice review — iteration 02 (delta)

Lane: best-practice-reviewer. Delta: 24483c7..dd945b8, `requirements.md` and `design.md`. No GitHub or GitLab
documentation MCP server is installed; `docs/api-reference/` was read first, then docs.github.com, docs.gitlab.com and
the GitHub issues D4 cites, fetched 2026-12-19.

## Iteration-1 findings at their fix sites

- B1 (GitLab basic search): resolved. D5 sends `search_type` = `basic`, the AC-1.1 and AC-4.1 GitLab oracles assert
  it, and `forge_cuts()` names basic search. The record accepts the name
  (`src/payload/scripts/gitlab_api/families/analytics.py`, `analytics#search-a-project` holds
  `Param(name="search_type")`), so `registry.pages` sends it.
- C1 (where `label_name` and `author_username` apply): resolved in D5 and AC-1.4.

## Changed regions checked and consistent

- Two GitHub searches when no `--kind` is given: the Note under "Search issues and pull requests" says "To get results
  for both issues and pull requests, you must send separate queries for issues and pull requests". `docs/forge-suite.md`
  names a fine-grained personal access token as the forge suite's credential. Checking `result_cap` per search matches
  "up to 1,000 results for each search" (docs.github.com/en/rest/search/search).
- `Filters.admits` on GitHub items: `user` (nullable), `labels` and `created_at` are required keys of the issue search
  result item (same page). "Search is not case sensitive", next to the `label:"in progress"` example
  (docs.github.com "Searching issues and pull requests"), supports the casefolded label and author comparison.
- D3's grammar matches the docs.python.org/3.9 `datetime.fromisoformat` text. Limiting its `*` to `T` or a space is the
  contract's own choice.

## Findings

### B1 — The PR search sends `is:pr`, but the 422 rule D4 cites names `is:pull-request`
Severity: B
Location: design.md § D4 (the opening paragraph and the `q` bullet); design.md § Testing Strategy, AC-1.1 and AC-1.2
(GitHub); requirements.md § AC-1.2 (its GitHub parenthesis).
Defect: After dd945b8, AC-1.1 on GitHub works only if each search clears GitHub's 422 kind rule for the forge suite's
token. D4 sends `is:pr`, a spelling that neither of its sources accepts as clearing that rule. The Note reads
"Requests that don't include the `is:issue` or `is:pull-request` qualifier will receive an HTTP 422 Unprocessable
Entity response" (docs.github.com/en/rest/search/search, "Search issues and pull requests"). The fine-grained-token
error D4 cites reads "Query must include 'is:issue' or 'is:pull-request'" (github.com/symfony/flex/issues/974), and
that project fixed it by appending `+is:pull-request` (github.com/symfony/flex/pull/1005). `is:pr` is documented only
as a filter ("Searching issues and pull requests", "Search only issues or pull requests": "event is:pr matches pull
requests with the word 'event.'"). No GitHub source states that `is:pr` clears the rule, and the search for one found
none. The one fine-grained-token `is:pr` query on record (github.com/orgs/community/discussions/41328, 2022) failed
with a different 422 and predates the rule's error text.
Material-because: AC-1.1 and AC-1.2. Read literally, the documented rule answers a query that holds `is:pr` but not
`is:pull-request` with 422. On the token D10 runs with, `--kind pr` and every search without `--kind` would then exit
1 through AC-2.6's path (wrong-behaviour).
Proposed-edit: in D4, restate "`is:issue`, then `is:pr`," as "`is:issue`, then `is:pull-request` (the two spellings
the Note names),". Restate "`<kind>` being the search's `issue` or `pr`" as "`<kind>` being the search's `issue` or
`pull-request`". In Testing Strategy AC-1.1, restate `QUERY repo:o/r is:pr` as `QUERY repo:o/r is:pull-request`. In
AC-1.2 (GitHub), restate "`is:issue` or `is:pr` in `q`" as "`is:issue` or `is:pull-request` in `q`". In
requirements.md AC-1.2, restate "(GitHub `is:issue` or `is:pr`;" as "(GitHub `is:issue` or `is:pull-request`;". The
`--kind` value `pr` and `github_item_hits`' `pull_request` key test stay as they are. GitHub recognises
`is:pull-request` as a query filter: docs.github.com "Inbox filters" names "the is:issue, is:pr, and is:pull-request
query filters", and symfony's search used it from #1005 onward.

### C1 — An `--author` given in GitHub's `app/<NAME>` form prints no hit
Severity: C
Location: design.md § D5, "so the check drops no item GitHub's `label:` or `author:` answered"; § D3, `--author`.
Defect: GitHub documents "author:app/robot matches issues created by the integration account named 'robot.'"
(docs.github.com "Searching issues and pull requests", "Search by author"). In REST, such an account's `user.login`
is `<slug>[bot]` (`"login": "github-actions[bot]"` for user 41898282: github.com/actions/checkout/pull/1707). Since
dd945b8, `Filters.admits` compares `app/<NAME>` against that login, so it drops every item GitHub's qualifier answered,
and the D5 sentence quoted under Location does not hold for that form.
Material-because: none of the acceptance criteria. D3 defines `--author` as a login, and `app/<NAME>` is not one.
Proposed-edit: restate D5's sentence as "so the check drops no item GitHub's `label:` or `author:<login>` answered",
and D3's `--author` meaning as "the item's author: a GitHub login as `user.login` spells it (`<slug>[bot]` for an
app), a GitLab username".

## Verdict

NOT-CLEAN (0 A, 1 B)
