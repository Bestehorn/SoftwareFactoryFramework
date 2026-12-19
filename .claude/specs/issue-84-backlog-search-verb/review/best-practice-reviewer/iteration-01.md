# Best-practice review — iteration 01

Lane: best-practice-reviewer. Draft: 873eba2. Subject: the design's use of GitHub REST search (issues and pull
requests, commits, the text-match media type, qualifiers, result cap, `incomplete_results`, search rate limit) and
GitLab project search (scopes `issues`, `merge_requests`, `notes`, `commits`; paging; result fields).

No MCP documentation server for GitHub or GitLab is installed; the local `docs/api-reference/` copies were read first,
then docs.github.com and docs.gitlab.com, fetched 2026-12-19.

## Checked and consistent with the documentation

- `search/issues-and-pull-requests`: `q`, `per_page` (max 100), `page`; `advanced_search` is an opt-in `true` flag and
  `search_type` is lexical when omitted (docs.github.com/en/rest/search/search). D4's omissions match.
- Text match: `application/vnd.github.text-match+json` adds `text_matches` for the issue title, body and comment body;
  the docs' example carries `object_type` `IssueComment` with `object_url`
  `https://api.github.com/repositories/215335/issues/comments/25688`, so D4's citation is accurate.
- Qualifiers: `created:` with `THH:MM:SS+00:00` and `..` ranges, quoted multi-word `label:"…"` (docs.github.com
  "Understanding the search syntax"); `github_api/transport.py` `_api_url` encodes `+` as `%2B`.
- The 1,000-result cap, `incomplete_results` on a timeout, the required keys `total_count`, `incomplete_results` and
  `items`, the 256-character bound without qualifiers, 30 search requests per minute authenticated
  (`docs/api-reference/github/rest/search.md`; `github/conventions.md` "Result caps", "Rate limits").
- `search/commits`: default branch only; items carry `sha`, `html_url`, `commit.message`.
- GitLab `analytics#search-a-project`: `ref` defaults to the default branch; `state` omitted is every state;
  offset pagination; `gitlab_api/transport.py` follows `rel="next"` or `x-next-page` and never reads totals
  (`gitlab/conventions.md` "When totals are missing"). Project-level basic search covers Comments and Commits
  (docs.gitlab.com/user/search); the "available only when advanced search is enabled" lines on
  docs.gitlab.com/api/search sit under the instance and group endpoints, not the project one.
- The notes result carries `noteable_type`, `noteable_iid`, `system` and no URL; the commits result carries `id` and
  `message` and no `web_url`, so D5's parent and commit reads are needed as designed. `iids[]` is sent as an array by
  the registry's ARRAY kind (`gitlab_api/families/plan.py`).

## Findings

### B1 — The GitLab searches do not pin basic search, so a paid namespace gets advanced search and its silent result window

- Severity: B
- Location: design.md D5, the request ("Nothing else is sent") and the `GitLabSearchForge.forge_cuts()` paragraph.
- Defect: D5 sends no `search_type`. docs.gitlab.com/api/search: "When advanced search or exact code search is
  enabled, additional scopes are available for global search, group search, and project search operations. If you
  want to use basic search instead, see specify a search type", and "With advanced search, you can retrieve up to
  10,000 results (page multiplied by per_page). Requests past that limit return an empty page with no next link, so a
  client that pages until it gets an empty response stops at the limit. Basic search and exact code search are not
  affected." docs.gitlab.com/user/search/advanced_search: "For GitLab.com and GitLab Dedicated, advanced search is
  enabled by default in paid subscriptions." On a paid gitlab.com namespace, or a self-managed instance with advanced
  search, the verb therefore runs advanced search, which requirements.md `## Residuals` excludes and AC-1.4's
  rationale does not assume, and D5's premise "GitLab's search documents no result cap" does not hold there.
- Material-because: AC-3.2. With a `--limit` above the window, a scope's read ends on the empty page while the forge
  holds more; D6 then holds no more than `limit` hits, `forge_cuts()` is empty, and the output states no cut, so a
  short answer is presented as complete (Requirement 3's failure class).
- Proposed-edit: restate D5's request as four values: the project, `scope`, `search`, and `search_type` = `basic`
  (the documented value: `docs/api-reference/gitlab/rest/analytics.md` "Search a project"; docs.gitlab.com/user/search
  "Specify a search type"). Restate the GitLab request assertions of the AC-1.1 and AC-4.1 cases to match. Restate the
  `forge_cuts()` sentence as "GitLab's basic search documents no result cap and no partial answer". This fixes the
  request to the search type the requirements already assume and adds no criterion. If the conductor rules the value an
  addition, the alternative restatement is that D5's sentence names advanced search's 10,000-result window and the
  case goes to `## Residuals`.

### C1 — D5 misstates where GitLab's `label_name` and `author_username` apply

- Severity: C
- Location: design.md D5, "Basic search takes no date, and takes `label_name` and `author_username` on Premium and
  Ultimate only".
- Defect: docs.gitlab.com/api/search documents both as "Supports the issues, merge_requests, and work_items scopes
  with advanced search. Premium and Ultimate only. Introduced in GitLab 19.5." Basic search takes neither. The local
  reference table records only "Premium+Ultimate only".
- Material-because: the stated reason is wrong. Behaviour does not change, because all three filters run locally on
  every tier either way.
- Proposed-edit: restate as "Basic search takes no date, label or author filter (`label_name` and `author_username`
  are advanced-search filters, Premium and Ultimate)". AC-1.4 has the same phrase. Whether to restate it under the
  scope freeze is for the conductor to decide.

## Verdict

NOT-CLEAN (0 A, 1 B)
