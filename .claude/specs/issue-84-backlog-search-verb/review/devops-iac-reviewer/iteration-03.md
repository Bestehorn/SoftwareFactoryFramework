# DevOps / IaC review — design iteration 03, delta b74ea62..affd6c6 (issue #84)

## Iteration-2 finding at its fix site

- C1 (cite the source for the qualifier D4 sends): resolved as the panel restated it under B3. D4 now cites
  github.com/symfony/flex/issues/974 together with symfony/flex commit f96b8bf. That commit's message is
  "fix(recipes:update): github api now requires is:pull-request parameter". Its one change in `src/GithubApi.php`
  appends `+is:pull-request` to the `search/issues` `q`, so the citation supports the spelling D4 now sends.

## Changed regions checked

- `is:pull-request` (D4 first paragraph and `q` item, AC-1.1, AC-1.2, AC-3.2's GitHub case, requirements AC-1.2).
  - It is the spelling that the REST Note and the 422 text name.
  - It narrows to pull requests. The GitHub CLI's `pkg/cmd/issue/list/http.go` `pullRequestSearchQualifierRE`
    groups `is:pr`, `type:pr`, `is:pull-request` and `type:pull-request` as one pull-request qualifier, and
    `gh issue list` refuses all of them because together with its own `type:issue` they return nothing.
  - So the D10 case `issue search <PR word> --kind pr` sends a query that GitHub accepts for the suite's fine-grained
    token and that answers the run's PR. The bounded wait is unchanged, and `--kind pr` and the `pr` hit kind are
    unchanged.
- D2's searches as iterators over pages (one list of hits per page, possibly empty), with D6 unchanged.
  - The driver still reads a page only when the previous page is used up, and asks for a page beyond the first only
    while it holds fewer than `limit + 1` hits.
  - A page whose answers all drop therefore costs one search request and no more. The worst case is unchanged: a
    widened GitHub query read up to `SEARCH_RESULT_CAP`. That case still goes through `Transport._send`'s rate-limit
    wait and then `GitHubRateLimitError`, exit 1.
  - No request is added and no failure mode is new.
- `Filters.admits(fold_labels=)`: true on GitHub, false on GitLab. It is a local comparison, with no request and no
  new exit.
  - D10's `--label forge-search-label` passes the label as the fixture creates it, so the GitLab forge case still
    gives AC-6.1's comment hit under the exact comparison.
  - The changed AC-1.4 entry ("prints no hit on GitLab" for a label in another case) lives in the fake-host suites,
    not in the forge jobs.
- D10's GitHub `push_branch`, with the file and the commit message now named from the branch as in GitLab's
  `_branch_file` and `BRANCH_COMMIT_MESSAGE` (`test/forge_gitlab/ephemeral.py`).
  - The file becomes `forge/<branch>.txt`. That is outside `.github/workflows/` and `credentials/`, so D10's
    no-workflow paragraph and the `_push_branch` docstring's "not under `credentials/`" still hold.
  - No assertion in `test/forge/forge_subcommands.py` reads `BRANCH_FILE`, `BRANCH_FILE_TEXT` or `COMMIT_MESSAGE`. Its
    `_push_branch` assertions (the clone restored to `seed_sha`, the pushed commit not the seed) compare SHAs only.
  - `test/forge/forge_issue_search.py` is collected before `forge_subcommands.py` merges `forge-pull-request`. The
    commit case asserts only that some hit has the `sha` `seed_sha`, so the renamed commit messages cannot displace
    it.
  - The Testing Strategy forge row now names both helper files (`test/forge/ephemeral.py` and
    `forge_subcommands.py`), so the CI `forge` job (`python scripts/run_tests.py --workers 1 test/forge`) covers the
    moved steps.
- Requirements: the change history line and AC-2.5's restated form touch no deploy, CI or runtime path. The E2E
  paragraph (the `forge` and `forge-gitlab` jobs, no human step) is unchanged.

No IaC, deploy stage or workflow file is touched by the delta.

CLEAN
