# Best-practice review — issue #191 design, iteration 01

No MCP documentation server covers GitHub or GitLab; the forges' own web documentation and the GitLab source were
consulted on 2027-01-01, after the vendored `docs/api-reference/` and `.claude/specs/issue-101-exclusive-claims/design.md`
D1.

## Findings

### C1 — The token prerequisite does not name the one token kind that can cover two owners
Severity: C
Location: requirements.md § AC-6.3; design.md § C7, "The token prerequisite"
Defect: "needs a token that covers both" leaves the operator free to build a fine-grained token, which cannot cover
  both, because the quoted page says "Each token is limited to access resources owned by a single user or
  organization", while a personal access token (classic) "will grant access to all repositories within the
  organizations that you have access to, as well as all personal repositories in your personal account"
  (https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).
Material-because: a clarification of frozen text. Nothing fails open: a token that cannot write the place makes the
  start exit 1 on the create (the design's Residuals).
Proposed-edit: in AC-6.3 and the C7 bullet, replace "so a claims repository of another owner than the target needs a
  token that covers both." with "so a claims repository of another owner than the target needs a personal access
  token (classic); a fine-grained token cannot cover both." The quote and its URL stay, so
  `test_rule_8_asks_the_team_question` is unchanged.

### C2 — "Every contributor can write" does not name the forge role that the claim label needs
Severity: C
Location: requirements.md § AC-6.2; design.md § C7, "The team question"
Defect: on GitHub, "Create and edit issue labels" needs Moderate or above and "Delete issue labels" needs Write or
  above (docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization),
  so a Triage contributor's release fails. On GitLab, creating and deleting a project label needs "the Planner,
  Reporter, Developer, Maintainer, or Owner role" (docs.gitlab.com/user/project/labels/), so a Guest, who can still
  write issues and comments, cannot claim.
Material-because: a clarification. The verbs fail closed: the create is refused and the start exits 1.
Proposed-edit: in the C7 "team question" bullet, replace "every contributor can write" with "where every contributor
  holds the Write role (GitHub) or Planner or above (GitLab)". The five-line question block stays as it is.

## Asked checks (no finding)

- Atomic arbiter on a repository that is not the issue's:
  - GitHub: a label is a repository resource that is never applied to an issue. `already_exists` is "Another resource
    already has this unique value" (`docs/api-reference/github/conventions.md` errors table; #101 D1).
  - GitLab: `validates :title, uniqueness: { scope: [:group_id, :project_id] }` (gitlab-org/gitlab
    `app/models/label.rb`) plus #101 D1's unique index.
  - In both, the claim's project or repository scope is what arbitrates the claim, not the issue's. The design
    re-reads after any create error (#101 D3, kept), so it does not depend on the status code.
- List endpoints and paging:
  - GitHub: `issues/list-labels-for-repo` is "page-based (`page`, `per_page`) … `Link` header"
    (`docs/api-reference/github/rest/issues.md`), and `registry.pages` follows `rel="next"` (`github_api/transport.py`
    `pages`). `per_page` 100 is the documented maximum (`conventions.md` "`per_page`").
  - GitLab: `plan#list-all-project-labels` is `Paging.OFFSET` (`gitlab_api/families/plan.py`). The transport adds
    `per_page`, then follows `Link` or `x-next-page` (`gitlab_api/transport.py` `pages`). The docs say "this request
    returns 20 results at a time because the API results are paginated".
  - `search` is `BaseLabel.search` → `fuzzy_search` over title and description (gitlab-org/gitlab
    `app/models/concerns/base_label.rb`). That is a superset of the claim labels, and the design filters it again by
    `issue_of_label`.
- DL-009 read:
  - `GET /projects/:id` takes "The ID or URL-encoded path of the project" and returns `id` and `path_with_namespace`
    (`docs/api-reference/gitlab/rest/tenant-scale.md` "Retrieve a project"; docs.gitlab.com/api/projects/).
  - A place that names the target by a former path cannot take a label write: `find_project!` answers "Non GET methods
    are not allowed for moved projects" (gitlab-org/gitlab `lib/api/helpers.rb`). So the design owes no GitLab twin of
    its GitHub redirect residual.
- The AC-6.3 quote matches the live page word for word.
- Case: GitHub "`owner` and `repo` are not case sensitive" (`conventions.md`). The design's casefolded target
  comparison matches this.

## Residual candidates

None.

CLEAN

Verdict: READY
A: 0 B: 0 C: 2 D: 0
