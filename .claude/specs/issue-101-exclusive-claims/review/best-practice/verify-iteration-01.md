# Best-practice verify — issue #101, implemented diff 9e52239..9b0d08a, iteration 01

No forge documentation server is installed. Sources: the repository's `docs/api-reference/`, the vendors' web pages
and the GitLab sources named below, all fetched 2026-12-23. Code was read at HEAD 9b0d08a with `git show`.

Scope: the claim label in `github_api/commands/claim.py` (`_create_claim_label`, `_read_claim_label`,
`_retire_claim_label`, `_acquire_claim_label`), `gitlab_api/commands/issue.py` (`_create_claim_label`,
`_read_claim_label`, `_retire_claim_label`, `_acquire`), the shared `claim_label.py` caps, and the steward's
`issue_release_claim` delete in `merge_steward.py`.

## Findings

### BPV-C1 — GitLab's create looks up ancestor-group titles, which the read and the delete leave out

Severity: C
Location: design.md § D1 (the GitLab "Evidence that the create is exclusive" bullet, its last sentence);
  `gitlab_api/commands/issue.py` `_acquire`
Defect: D1 says "A project label may share its title with an ancestor group's label (merge request 274391), hence
  `include_ancestor_groups=false`." The REST create does not allow that order. `create_label` runs
  `available_labels_for(parent).find_by_title(params[:name])` and then `conflict!('Label already exists') if label`
  (`lib/api/helpers/label_helpers.rb`). `available_labels_for` defaults to
  `params = { include_ancestor_groups: true, only_group_labels: true }` (`lib/api/helpers.rb`). The project-only read
  (`find_label(..., include_ancestor_groups: false)` for delete, and the read's `include_ancestor_groups=false` query,
  docs.gitlab.com/api/labels/ "Defaults to `true`") does not see a group label. So if an ancestor group has a label
  `sff-claim-<N>`, every create answers 409, the re-read answers 404, and `_acquire` raises the create's error.
Material-because: the outcome is fail-closed. That issue cannot be started in any project under that group: the start
  exits 1 with "Label already exists" while no claim label is readable. No second holder can arise. The framework
  never creates group labels, so only an operator triggers this, by making a group label of that title or by
  promoting a live claim label (`plan.md` "Promote a project label to a group label").
Proposed-edit: in D1, after "hence `include_ancestor_groups=false`", add: "The create's own title lookup includes
  ancestor groups (`available_labels_for` defaults `include_ancestor_groups: true`). So a group label
  `sff-claim-<N>` refuses every create with 409 while the read answers 404, and the start exits 1 with the create's
  error."

## Checked, no finding

- Colour format. GitHub: "The hexadecimal color code for the label, without the leading `#`"
  (docs.github.com/en/rest/issues/labels "Create a label"). `CLAIM_LABEL_COLOR = "ededed"` matches. GitLab: "6-digit
  hex notation with leading '#' sign (for example, #FFAABB)" (docs.gitlab.com/api/labels/ "Create a new label").
  `CLAIM_LABEL_COLOR = "#ededed"` matches. Both fields are declared in the families (`issues/create-label` body
  `name`, `color`, `description`; `plan#create-a-project-label` body `name` (required), `color` (required),
  `description`), as in `docs/api-reference/github/rest/issues.md` and `docs/api-reference/gitlab/rest/plan.md`
  "Project labels API".
- Description length. GitHub says "Must be 100 characters or fewer". `"host="`, `" run="`,
  `CLAIMER_HOST_MAX_LENGTH` and `CLAIMER_RUN_MAX_LENGTH` sum to `LABEL_DESCRIPTION_MAX_LENGTH`, which is 100.
  `CLAIMER_ID_RE` admits ASCII only, so characters equal bytes. GitLab's API page states no limit. The model has
  `DESCRIPTION_LENGTH_MAX = 512.kilobytes` (`app/models/label.rb`), so the GitHub cap binds on both forges.
- Status codes. Neither acquire function keys on 422 or 409: each re-reads on any `GitHubAPIError` /
  `GitLabAPIError`. This is correct against the sources:
  - The GitLab 409 is only the lookup's `conflict!`. A concurrent loser that passes the lookup is refused by the
    uniqueness validation (`validates :title, uniqueness: { scope: [:group_id, :project_id] }`, `app/models/label.rb`)
    or by the unique index (MR 21384), with 400 or 500.
  - Every transport failure is a subclass of the base error: `GitLabRateLimitError(GitLabAPIError)`,
    `GitHubRateLimitError(GitHubAPIError)`, and a missing response is a `GitLabAPIError` with status 0. So a lost
    answer reaches the re-read, and a create whose answer was lost resolves to "acquired".
  - Read: GitHub "Get a label" answers 200 or 404, and 404 is mapped to no claim. GitLab's read 404 is
    `not_found!('Label')` (`find_label`).
  - Retire: GitHub "Delete a label" answers 204. GitLab's delete is `destroy_conditionally!`. A 404 on retire is
    treated as "already retired" on both forges.
- URL encoding. The label name goes into `{name}` / `:label_id` as one path segment. Both registries percent-encode a
  segment with no safe characters. The name is `sff-claim-<N>`, unreserved characters only, so no encoding question
  arises. The GitLab project id is encoded as the API page requires ("The ID or URL-encoded path of the project").
- Lookup by title or id. GitLab `label_id`: "The ID or title of a project's label" (docs.gitlab.com/api/labels/).
  `find_label` tries `find_by_id` and then `find_by_title`. The read passes the title, and the retire passes the
  integer `id` the read answered, so it can never retire a different same-titled label. The steward's
  `DELETE /labels/sff-claim-<N>` by title goes through `delete_label`, which uses `include_ancestor_groups: false`, so
  it can never delete a group label. GitHub has no delete by id, and retiring by name is the design's accepted
  Residual R1.
- Case. GitHub's labels page says nothing on case. The one statement found is "Label names are case-insensitive for
  matching purposes, but the API preserves the original casing" (github/awesome-copilot,
  `skills/issue-fields-migration/references/labels-api.md`). Take the worst case, an operator-made
  `SFF-CLAIM-<N>`:
  - If the create and the read both match case-insensitively, the re-read returns a label naming no claimer, and the
    start is refused.
  - If only the create does, the start exits 1 with the create's error.
  - Either way the claim fails closed, and no two claimers can both hold it.
  GitLab's uniqueness and `find_by_title` compare exactly, and the code only generates lowercase names, so case
  plays no part there.
- Atomic per name. GitHub: `already_exists`, "resources that must have some unique key (such as label names)"
  (docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api), and the errors table of
  `docs/api-reference/github/conventions.md`. GitLab: the unique index on (project, title) of MR 21384, which closed
  issue 30390 "Race condition that makes it possible to create duplicated labels", plus the model's scoped uniqueness
  validation. The design cites both, and the code uses no other primitive.
- Deprecation. None of the six endpoints is marked deprecated on the vendors' pages or in the reference files.
  GitLab's delete is rate-limited ("500 requests per minute per user", docs.gitlab.com/api/labels/), and the
  transport's 429 retry covers it.

CLEAN

Verdict: READY
A: 0 B: 0 C: 1 D: 0
