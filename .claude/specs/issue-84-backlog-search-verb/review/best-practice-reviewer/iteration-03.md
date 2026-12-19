# Best-practice review — iteration 03 (delta)

Lane: best-practice-reviewer. Delta: b74ea62..affd6c6, `requirements.md` and `design.md`. No GitHub or GitLab
documentation MCP server is installed. I read `docs/api-reference/` first, then fetched github.com and gitlab.com on
2026-12-19.

## Iteration-2 findings at their fix sites

- B1 (`is:pull-request`): resolved. D4's opening paragraph sends `is:issue`, then `is:pull-request`. The `q` bullet
  names `<kind>` as `issue` or `pull-request`. The Testing Strategy AC-1.1 and AC-1.2 (GitHub) entries and
  requirements.md AC-1.2 use the same spelling. A grep of `requirements.md` and `design.md` finds no `is:pr` left.
  `--kind pr` and the `pr` hit kind (D4 `github_item_hits` step 1) are unchanged, as proposed. The new citation checks
  out. github.com/symfony/flex/commit/f96b8bf (full SHA f96b8bf5390bb073aff773ee2aa39c64fb60e59d, PR #1005) is titled
  "fix(recipes:update): github api now requires is:pull-request parameter". It changes `src/GithubApi.php` from
  `search/issues?q='.$commit` to `search/issues?q='.$commit.'+is:pull-request'`.
- C1 (`--author` login form): resolved. The D3 table gives "a GitHub login as `user.login` spells it (`<slug>[bot]` for
  an app)". D5's sentence is narrowed to `author:<login>`.

## Changed regions checked and consistent

- Per-forge label comparison in `Filters.admits` (D2, D5):
  - GitHub, casefolded: this matches "Search is not case sensitive" (docs.github.com "Searching issues and pull
    requests"), which iteration 2 already checked. The local check runs only on items GitHub answered, and a casefolded
    equality admits every pair that a plain lowercase equality admits. So it drops no item that GitHub's `label:`
    answered.
  - GitLab, exact: the cited source holds. gitlab.com/gitlab-org/gitlab `app/models/label.rb` has
    `scope :with_title, ->(title) { where(title: title) }`, a plain equality. `validates :title, uniqueness: { scope:
    [:group_id, :project_id] }` sets no `case_sensitive` option. An exact comparison against the `labels` titles of
    the item scopes therefore matches how GitLab itself resolves a label title. The AC-1.4 entry follows the per-forge
    rule: a label in another case is admitted on GitHub and prints no hit on GitLab.
- Searches as lazy iterators over pages (D2), with D6 unchanged. Each GitHub search still reads its pages through
  `Transport.page_responses`, which follows the `link` header's `rel="next"` target. GitHub documents this as the way
  to page (`docs/api-reference/github/conventions.md` "Pagination"). GitLab still pages through `registry.pages`. The
  only change is the unit each search yields, which is a page's hit list and may be empty. No forge request changes
  in form or count, so this restatement leaves nothing for this lane to judge.
- AC-3.2's new GitHub case, `result_cap` judged on the `is:pull-request` search alone, matches "up to 1,000 results for
  each search" (docs.github.com/en/rest/search/search), checked in iteration 2.
- D10's GitHub `push_branch` uses only local git (`checkout` restored in a `finally`). No external API is involved.

## Findings

None.

## Verdict

CLEAN
