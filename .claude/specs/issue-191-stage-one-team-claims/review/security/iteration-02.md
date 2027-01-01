# Security review — iteration 02 (delta) — issue #191 (design, tier M)

Files reviewed: `requirements.md` AC-2.5 and AC-6.3, `design.md` C3 steps 1 and 6, C3 and C4 team branches (retire hint,
GitLab `409`), C7, Security Considerations, Deviations, the AC-2.x and UB-1 test rows; DL-014, DL-015.

## Iteration-01 findings

- **B1 — RESOLVED.** C7 and AC-6.3 now say that one fine-grained token covers a claims repository with the target's
  owner, and that another owner needs a classic token, which "can access every repository that you can access". The
  Credential bullet says the token gains write on the place and no longer claims "No new permission". Both quotes
  match the token page verbatim: "Each token is limited to access resources owned by a single user or organization."
  and "Your personal access token (classic) can access every repository that you can access."
- **C1 — RESOLVED.** The Fail direction bullet names both allow cases: a bad claims member read as no place by the
  hooks, and a claim check refused with exit 2.
- **C2 — RESOLVED (DL-015).** Step 6 compares the `id`s that `repos/get` returns. `repos/get` declares `301`
  (`docs/api-reference/github/rest/repos.md` "Get a repository"), and `conventions.md` "Redirects in general" names a
  renamed repository as its cause. `CredentialStrippingRedirectHandler.redirect_request` drops `Authorization` only
  when the redirect leaves the request's origin. So the same-host `301` of a former name is read with the token, and a
  former name on either side yields the target's `id`. The check then refuses.
- **C3 — RESOLVED.** `_refuse_the_target_as_claims` refuses when the member it compares is not an integer `id` or a
  string `path_with_namespace`.
- **C4 — RESOLVED.** In team mode, both wrappers' retire hint for a label naming no claimer names the claims place and
  no `call`. The AC-2.2 and AC-2.3 test rows assert it.
- **C5 — RESOLVED, by a different fix.** Step 1 now returns None for `CLAIMS_READ` on a failing import, so the claim
  check reads the target as it does today. `CLAIMS_WRITE` refuses, as `REFUSED` does today:
  `github_wrapper._install_mode_module` raises for every non-None kind. The UB-1 row gains the claim check and the list
  verb.

## The changed text

No new A or B finding:

- **DL-015's reads cannot be steered into a write on the target.**
  - The marker (step 4) and the form check (step 5) run before the reads, so AC-5.1 still sends nothing.
  - Equal `id`s refuse, and a read that raises or answers no integer `id` refuses. Both happen before any write.
  - The only way to make the place's name reach the target between the read and the write is to rename or transfer
    the target at that moment, which needs admin on the target.
- **The GitLab `409` refusal (DL-014) leaks nothing.**
  - It names `sff-claim-<N>` and an unknown holder, without the create's answer.
  - A `409` caused by an ancestor-group label of that title, which the `include_ancestor_groups=false` re-read does
    not see, refuses the start (exit 1). That is fail-closed, and nothing is written to the target.
- **The step 6 message** carries the transport's `GitHubAPIError`. Its module docstring says no credential reaches
  stderr and the token is never logged.
- **The AC-6.3 role statements match the docs.**
  - GitHub's org repository roles table marks "Delete issue labels" for Write, Maintain and Admin, and not for
    Moderate.
  - GitLab's labels page requires "the Planner, Reporter, Developer, Maintainer, or Owner role" to create, edit and
    delete a project label.

### C1 — On GitLab, team mode moves a project access token to a wider token, and the design does not say so
Severity: C
Location: design.md § Security Considerations "Credential"

Defect: The GitLab wrapper accepts "a personal, project or group access token" (`gitlab_wrapper.py` help text). GitLab
says "You cannot use project access tokens to access resources in other projects"
(docs.gitlab.com/user/project/settings/project_access_tokens/). So an install whose token is limited to the target
cannot write the claims project, and its start exits 1 on the create. The token an operator reaches for instead is a
personal access token, whose `api` scope "Grants complete read and write access to the API for the token's scope"
(docs.gitlab.com/security/tokens/access_token_scopes/), or a group access token. The Credential bullet describes this
widening only for GitHub.

Proposed-edit: After "…reaches every repository the user can access (C7, AC-6.3).", add "On GitLab, a project access
token cannot reach another project, so a team needs a group access token covering both projects or a personal access
token, which reaches every project the user can access."

Rule 8 itself naming this adds to AC-6.3, so it goes to the Residuals (ledger): Rule 8 names no GitLab token
prerequisite of a team answer.

CLEAN
Verdict: READY
A: 0 B: 0 C: 1 D: 0
