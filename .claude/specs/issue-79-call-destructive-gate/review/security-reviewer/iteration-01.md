# Security review — issue #79 design, iteration 01

### B1 — The map's `call` text names refusals that the GitLab class, and part of the GitHub class, does not perform
Severity: B
Location: design.md § D6, third bullet (AC-5.2)
Defect: D6 gives both `call` bullets one sentence ("deletes its branches, tags, releases, webhooks, comments or runs,
  writes its secrets"), but GitLab's D1 table holds no comment, run or secret record (`plan#delete-an-issue-note`,
  `create#delete-an-issue-thread-note` and `verify#delete-a-pipeline` are declared and stay sent; no GitLab secret or
  variable record is gated), and GitHub's holds only issue comments (`pulls/delete-review-comment` and
  `repos/delete-commit-comment` stay sent).
Material-because: security — AC-5.2 requires the bullets to name the refusal `call` performs, and an agent that reads
  the map first (`pre-work.md` step 1) is told a GitLab comment or pipeline delete is refused, then sends it.
Proposed-edit: in D6 replace "each `call` bullet: `call` refuses, exit 2 and nothing sent, a record that deletes,
  moves or exposes the repository or project, deletes its branches, tags, releases, webhooks, comments or runs, writes
  its secrets, or replaces an issue's label set (`commands/call.py` `DESTRUCTIVE_OPERATIONS`)" with "the GitHub
  bullet: `call` refuses, exit 2 and nothing sent, a record that deletes, moves or changes the visibility of the
  repository, deletes a branch, tag, release, webhook, issue comment or workflow run, writes a repository secret, or
  replaces an issue's label set; the GitLab bullet: a record that deletes, moves or changes the visibility of the
  project, deletes a branch, tag, release or project webhook, moves an issue, or replaces its label set (each
  `commands/call.py` `DESTRUCTIVE_OPERATIONS`)". Keep the marker sentence after it.

### C1 — The marker residual is stated for GitHub's owner only
Severity: C
Location: design.md § Security Considerations, "The marker is no credential"
Defect: The bullet leaves out three things. GitLab's namespace is not judged either: `id=<any namespace>/sff-test-*`
  passes `is_ephemeral_project`. A move or transfer record is judged only by its source: under the marker,
  `plan#move-an-issue -f to_project_id=<any project>` writes an issue into a project that is not a test project, and
  `repos/transfer` and `tenant-scale#transfer-a-project-to-a-new-namespace` move the throwaway to any owner or
  namespace. And GitLab's entry guard (`gitlab_wrapper.py` `_run` calling `_refuse_unless_ephemeral` on the configured
  `project_id`) is the counterpart of the GitHub origin check.
Proposed-edit: replace the bullet's text after "Any process can pass `-X sff_test_marker`." with "Under it the entry
  guard requires the origin (GitHub) or the configured project (GitLab) to be `sff-test-*`, and a class call passes
  only when its `repo` (GitHub) or `id` (GitLab) names an `sff-test-*` repository or project. The owner and the
  namespace are not judged, so an `sff-test-*` repository or project of any owner or namespace the token reaches can
  be deleted. A move or transfer record is judged by its source alone, so `plan#move-an-issue` can write an issue into
  any project and a transfer can move the throwaway to any owner or namespace. This is the residual of Q1's
  exception; the token's scopes bound it."

### C2 — On GitHub the judged `repo` can be a former name, which the transport follows for `DELETE` and `PATCH`
Severity: C
Location: design.md § D3 "The target" (GitHub); § Security Considerations
Defect: `marker_exception` judges the `repo` text the call gives. GitHub answers a `POST`, `PATCH`, `PUT` or `DELETE`
  on a renamed or transferred repository's former name with a `307` to `/repositories/<id>` (GitHub's "Repository
  Redirects" preview notes, gist.github.com/jasonrudolph/56388a4ff51b4f721cac; `docs/api-reference/github/rest/repos.md`
  lists `307` for "Update a repository" and "Delete a repository"). `github_api/transport.py`
  `CredentialStrippingRedirectHandler` sends a same-origin `307` again for `PATCH` and `DELETE` (`RESENT_METHODS`).
  Under the marker, `call repos/delete --path repo=sff-test-<old>` therefore deletes whichever repository once had
  that name. GitLab is not affected: `lib/api/helpers.rb` `find_project!` answers a moved project with "Non GET
  methods are not allowed for moved projects".
Proposed-edit: append to the Security Considerations marker bullet "On GitHub the name judged can be a former one: a
  renamed or transferred repository's old name answers `DELETE` and `PATCH` with a `307` that the transport sends
  again, so a repository that was once named `sff-test-*` can be reached under the marker." Turning that re-send off
  under the marker would be a new mechanism, so it belongs in Residuals and not in this change.

### C3 — Residuals leave out access grants and the GitLab counterparts of GitHub Where records
Severity: C
Location: requirements.md § Residuals
Defect: Residuals name records that remove access but none that grant it. Each of these lets a new principal see a
  private repository or project (D1's reason "changes who can see"): GitHub `repos/add-collaborator` and
  `repos/create-deploy-key`; GitLab `runtime#add-a-member-to-a-project`, `tenant-scale#add-a-member-to-a-group-or-project`,
  `tenant-scale#share-a-project-with-a-group`, `verify#add-a-deploy-key-for-a-project` and
  `software-supply-chain-security#create-a-project-access-token`. Residuals also leave out the GitLab counterparts of
  `issues/delete-comment` and `actions/delete-workflow-run`, and the other GitHub comment deletes. All of these stay
  callable.
Proposed-edit: add two bullets to requirements.md § Residuals: "Records that grant a principal access: GitHub
  `repos/add-collaborator`, `repos/create-deploy-key`; GitLab `runtime#add-a-member-to-a-project`,
  `tenant-scale#add-a-member-to-a-group-or-project`, `tenant-scale#share-a-project-with-a-group`,
  `verify#add-a-deploy-key-for-a-project`, `software-supply-chain-security#create-a-project-access-token`." and
  "Comment, issue and run deletes outside the Where list: GitHub `pulls/delete-review-comment`,
  `repos/delete-commit-comment`; GitLab `plan#delete-an-issue-note`, `create#delete-an-issue-thread-note`,
  `plan#delete-an-issue`, `verify#delete-a-pipeline`."

### D1 — The Overview describes one class for both forges
Severity: D
Location: requirements.md § Overview
Defect: The sentence "delete its branches, tags, releases, webhooks, comments or runs, write its secrets" reads as a
  description of both forges, but only GitHub's AC-1.1 list holds comment, run and secret records.
Proposed-edit: replace that phrase with "delete its branches, tags, releases or webhooks (on GitHub also its issue
  comments, workflow runs and secrets)".

NOT-CLEAN (0 A, 1 B)
