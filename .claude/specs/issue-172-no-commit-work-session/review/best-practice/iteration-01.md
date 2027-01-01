# Best-practice review — issue #172 design, iteration 01

Lane: best-practice. Subject: `design.md`, `requirements.md`, `research/forge-and-e2e.md` at 4090b8c. Sources fetched
2027-01-01. No documentation MCP server covers git, GitHub or GitLab; official web documentation was used.

### B1 — One listing taken right after the pull request opens decides "every CI run of the head"
Severity: B
Location: design.md § C5 `work-issue.md` (the "Then the CI of the head" bullet); requirements.md AC-5.1, AC-5.2, AC-5.3
Defect: The runs of the head are listed once, right after `create-pr` / `mr create` returns. That single listing
decides both "every listed run green, so DONE" and "no run listed, so blocked", but at that moment the runs of the
`pull_request` event may not exist yet.
Evidence: docs.github.com events-that-trigger-workflows, `pull_request`: `GITHUB_SHA` is the "Last merge commit on the
`GITHUB_REF` branch", `GITHUB_REF` the "PR merge branch `refs/pull/PULL_REQUEST_NUMBER/merge`".
`docs/api-reference/github/conventions.md` "Asynchronous and eventually consistent behaviour": "Fetching, creating or
editing a PR starts a background job that builds a test merge commit". The forge suites list the runs again because
"GitHub gives no figure for how soon a pushed workflow's run is listed" (`test/forge/forge_framework_release.py`,
`test/forge/forge_merge_steward.py`, their bounded waits). `.github/workflows/ci.yml` runs on `push: branches: [main]`
and `pull_request`, so pushing a feature branch there starts no run at all.
Material-because: wrong-behaviour. On a target whose CI runs on `pull_request` only (the shape of this framework's own
`ci.yml`), the listing comes back empty and the session stops at `blocked: no CI run on the head` with an
`AWAITING_USER`, although CI is about to run. Where a push run is listed and the `pull_request` run is not listed yet,
the session ends at the end state without waiting for a run of the head, which contradicts AC-5.2's "target CI green".
Proposed-edit: in C5, replace the bullet's first two sentences with "Then the CI of the head, `git -C <worktree>
rev-parse HEAD`: `ci runs --sha <full SHA>`, listed after the close-out writes that do not depend on the verdict. Each
listed run is awaited with `wait-run <id> --timeout-seconds 540` (GitLab `pipeline wait <id> --timeout-seconds 540`),
re-issued while it exits 11, and the runs are listed again after the waits; a run the new listing adds is awaited the
same way." Replace "No run listed: the row …" with "An empty listing is listed once more after that work; only a second
empty listing gives the row `blocked: no CI run on the head`, with an `AWAITING_USER` line naming the pull request."
Restate AC-5.1 as "… lists the CI runs of the head with `ci runs --sha <full SHA>`, waits for each one with the wrapper's
bounded foreground wait (…), re-issued while it exits 11, and lists them again after the waits". Restate AC-5.2's
trigger as "WHEN every run of a listing taken after the waits has concluded with success". Restate AC-5.3's clause as
"where a second listing still names no run for the head".

### B2 — GitLab: `ci runs --sha <head>` cannot list a merged results pipeline
Severity: B
Location: design.md § C5 (the CI bullet, GitLab side); requirements.md AC-5.1
Defect: On GitLab, the listing sends `sha=<head>` to `GET /projects/:id/pipelines` (`gitlab_api/commands/ci.py`
`_pipelines_query`). A merged results pipeline does not run on the head: it runs on a temporary commit.
Evidence: docs.gitlab.com/ci/pipelines/merged_results_pipelines (Tier: Premium, Ultimate): "Merged results pipelines
test a temporary merged commit that combines code from the source and target branches. This commit doesn't exist in
either branch". docs.gitlab.com/api/pipelines: `sha` "Return pipelines for the specified commit SHA"; its example
pipeline shows `"source": "merge_request_event"` and `"ref": "refs/merge-requests/14/merge"`.
`docs/api-reference/gitlab/rest/ai-coding.md` "List merge request pipelines" (`GET
/projects/:id/merge_requests/:merge_request_iid/pipelines`; docs.gitlab.com: "List all pipelines for a merge request"),
which the wrapper exposes as `mr checks <iid>` (`gitlab_api/commands/mr.py` `checks_mr`).
Material-because: wrong-behaviour. On a target that uses merged results pipelines, the merge request's pipeline is
never listed. Either the session stops at `blocked: no CI run on the head`, or it ends at "target CI green" on a branch
pipeline while the merged results pipeline fails.
Proposed-edit: in C5's CI bullet and in AC-5.1, restate the GitLab side as "GitLab: `mr checks <iid>` in place of
`ci runs --sha`, and `pipeline wait <id> --timeout-seconds 540` for the newest pipeline it lists on each `ref`". The
GitHub side stays `ci runs --sha <full SHA>`.

### C1 — The `ai-coding#update-a-merge-request` exception is wider than "sets the description"
Severity: C
Location: requirements.md § Glossary "Refused verb"; design.md § C3 step 1
Defect: The Glossary and C3 exempt the whole record. The record's documented body also sets `state_event`
(`close`, `reopen`), `labels`, `add_labels`, `assignee_ids`, `reviewer_ids`, `milestone_id` and `target_branch`
(`docs/api-reference/gitlab/rest/ai-coding.md` "Update a merge request"; docs.gitlab.com/api/merge_requests: "Change
status to "close" or "reopen""). Today no no-commit text sends those fields: the orchestrator's `state_event=close`
call is on the framework-update path, which the no-commit SELECT skips.
Proposed-edit: restate the Glossary clause as "except GitLab `ai-coding#update-a-merge-request` given only
`description`", or as "… `ai-coding#update-a-merge-request`, which updates a merge request; the work texts send it only
the description of the merge request `mr create` opened".

### C2 — The GitLab `call` classifier looks up the record without the call's `--endpoint`
Severity: C
Location: design.md § C3 step 1 ("GitLab `registry.lookup`"); § Security Considerations "Input"
Defect: `cmd_call` resolves `registry.lookup(operation_id=…, endpoint=args.endpoint)`, and one ID can declare several
endpoints (`gitlab_api/commands/call.py`, `--endpoint`). Without the endpoint, the classifier reads the base record.
None of the References in `docs/api-reference/gitlab/rest/` pairs a `GET` with a write method, so no verdict is wrong
today. But the Security line "an ID resolves to the same record in both" holds only if the classifier passes the same
endpoint.
Proposed-edit: "GitLab `registry.lookup` with the call's `--endpoint`, as `cmd_call` looks it up".

### C3 — A pull request with a merge conflict gets no `pull_request` run
Severity: C
Location: design.md § C5 (the "No run listed" clause); § Residuals
Defect: docs.github.com events-that-trigger-workflows: "Workflows will not run on `pull_request` activity if the pull
request has a merge conflict." Such a head reads as `blocked: no CI run on the head`, while the remedy is Remote Sync,
not the operator.
Proposed-edit: one Residuals line: "A head whose pull request conflicts with its base gets no `pull_request` run and
reads as `blocked: no CI run on the head`."

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
