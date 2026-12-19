# DevOps / IaC review — design iteration 02, delta 24483c7..dd945b8 (issue #84)

## Iteration-1 findings at their fix sites

- A1 (two GitHub searches): resolved. D4's first sentence, the `q` item (`is:<kind>`, the search's `issue` or `pr`),
  `forge_cuts`' per-search `result_cap`, D6 step 1 ("on GitHub, D4's order"; round one sends every search), D10's
  pause sentence ("two per try without `--kind`"), Correctness AC-1.1 and AC-1.2 all carry the proposed text, and the
  Residuals "GitHub refuses (422)" line is gone.
- C1 (GitHub branch push): resolved through the panel's B4. The steps move into `test/forge/ephemeral.py`
  `push_branch(*, git=, default_branch=, branch=)` with `git checkout <default branch>` in a `finally`. That module is
  the one `test/forge/conftest.py` loads by path as `sys.modules["forge_ephemeral"]` for the forge modules (DL-005), so
  the search module can reach it under `--import-mode=importlib`. It already holds `GitRunner` and `_run_git(*, git=,
  arguments=, authenticated=)`. The signature matches `test/forge_gitlab/ephemeral.py` `push_branch(*, git: GitRunner,
  default_branch: str, branch: str)`, which already restores the checkout in a `finally`.
- C2 (no-workflow claim on GitHub): resolved. D10's last paragraph now rests the GitHub claim on the seed check in
  `test/forge/forge_fixture.py` and the GitLab claim on `test_no_pipeline_has_run`, which is collected after the
  module.

## Changed regions checked

- Neither search is refused for lacking a kind. GitHub's 422 names `is:pull-request` while D4 sends `is:pr`.
  Homebrew/brew#14584 (merged 2023-02-10) fixed that same 422 for fine-grained tokens (Homebrew/brew#14582) by
  appending `is:pr` to its query, and its author confirmed the fix on a live run. GitHub's GraphQL `search` reference
  says "use the is:issue or is:pull-request filters and their equivalents". The author's flag therefore holds no
  defect (see C1).
- B5 deploys: `search_type` is a query `Param` of `analytics#search-a-project` in
  `src/payload/scripts/gitlab_api/families/analytics.py`, so `registry.pages`' query-name check accepts `basic`.
  `docs/api-reference/gitlab/rest/analytics.md` "Search a project" lists `basic`, `advanced` and `zoekt`.
- The deviation that GitHub searches skip `registry.pages`' query-name check sends only `q` and `per_page`. Both are
  in the `search/issues-and-pull-requests` record's `query_params` (`src/payload/scripts/github_api/families/
  search.py`), so nothing the record does not name is sent.
- `Filters.admits` on GitHub's answered items is a local check on keys the search item requires. It adds no request
  and no failure mode. Its inclusive ends accept D10's `--created-from`/`--created-to` case, where both ends are A's
  own `created_at`, so the previously passed case is not contradicted.
- Rate limits: two searches per try fit within the documented 30 search requests per minute for authenticated callers
  (docs.github.com/en/rest/search/search, "Rate limit") under D10's pause. Exhaustion still goes through
  `Transport._send`'s wait and then `GitHubRateLimitError`, exit 1 (D4, unchanged). The extra `issues/get-comment`
  reads count against the core limit.
- No IaC, deploy stage or workflow file is touched. The E2E check stays the D10 forge modules that the existing
  `forge` CI jobs run, with no human step.

### C1 — D4 asserts the 422 but does not cite why `is:pr` satisfies it
Severity: C
Location: design.md § D4, first paragraph (the sentence after "GitHub answers 422 to a query that names neither kind")
Defect: GitHub's error text and the REST docs Note both spell the qualifier `is:pull-request`. D4 sends `is:pr` with
no source saying `is:pr` meets the check, and the author flagged this gap at revision. The evidence exists
(Homebrew/brew#14584). Without it, a later reader has a reason to doubt the spelling.
Proposed-edit: append to that sentence: "`is:pr` meets the check: Homebrew/brew#14584 cleared the same 422 for a
fine-grained token by adding `is:pr` to its query."

CLEAN
