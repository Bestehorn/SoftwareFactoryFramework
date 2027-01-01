# Best-practice review — issue #172 design, iteration 03 (delta)

Lane: best-practice. Subject: the delta d613ee6..1a1fdd9 of `requirements.md` and `design.md`, with DL-020 and
`review-latest.md` row S4. Sources fetched 2027-01-01. No documentation MCP server covers GitHub or GitLab, so I used
official web documentation, GitLab's source on gitlab.com, and the product code in this worktree.

## Iteration-02 findings

| Id | Status | Evidence |
|---|---|---|
| B3 | FIXED | design.md § C5 CI bullet: "GitLab `mr checks <iid>`, the newest pipeline of each `ref` awaited with `pipeline wait <id> --timeout-seconds 540`, a listing taken after a push leaving out every pipeline that a listing taken before that push held". AC-5.1 and the orchestrator's PR step 6 say the same. The old head's pipelines that the listings before the fix push held are left out, so the listing after the push does not pick the old head's concluded red pipeline as the newest of its `ref`. DL-020 turns down a `sha` filter, and the docs back that: docs.gitlab.com/ci/pipelines/merged_results_pipelines: "Merged results pipelines test a temporary merged commit that combines code from the source and target branches. This commit doesn't exist in either branch". |
| C4 | FIXED | The first sub-bullet now reads "(GitLab: the failed jobs of pipeline `<id>` read with `ci grep <pattern> <id> --failed-only`, not with `pipeline log`, which reads the project's newest pipeline)". |

## Changed claims checked, no finding

- **`ci grep` syntax.** `gitlab_api/commands/ci.py` docstring: `ci grep PATTERN [RUN_ID ...] [RUN FILTERS] ...
  [--failed-only]`. `_ci_contract.add_grep_arguments` adds `ARG_PATTERN`, then `ARG_RUN_IDS` (`nargs` any), then
  `OPTION_FAILED_ONLY`. `--failed-only` is not a field of `RunFilters`, so `_refuse_before_any_request` does not refuse
  a run id given with it. `GitLabCiForge.jobs` sends `scope[]=failed` and no `include_retried`, so it reads the latest
  attempt of each job.
- **`pipeline log`.** `pipeline.register` gives `log` no argument. `log_pipeline` reads
  `_newest_pipelines(count=1)`, which sends `order_by=id`, `sort=desc`, `per_page` and no `ref`. So the claim "reads the
  project's newest pipeline" is correct.
- **The empty listing after a push.** The new exclusion means a listing taken right after a fix push can be empty
  until GitLab creates the new head's pipelines. The Residuals line "`blocked: no CI run on the head` is also the row …
  of a head whose run GitHub or GitLab has not yet created when an empty first listing is followed at once by the
  second → ledger" covers this. It was routed as devops C6, so this lane does not raise it again.
- **Quick actions in the exempt description update.** docs.gitlab.com/user/project/quick_actions: quick actions "Run
  automatically when you save descriptions or comments", and "The following quick actions are applicable to
  descriptions, discussions, and threads". In gitlab-org/gitlab `app/services/issuable_base_service.rb`, `def
  update(issuable)` calls `handle_quick_actions(issuable)` before `filter_params(issuable)`. So the Glossary's "GitLab
  runs the quick actions its description holds" is correct. The documented Availability of `/close`, `/label`,
  `/assign`, `/approve`, `/target_branch` and `/lock` each includes "Merge request". The Residuals list is right to
  leave out `/merge`: in `lib/gitlab/quick_actions/merge_request_actions.rb`, `command :merge` begins `next unless
  params[:merge_request_diff_head_sha].present?`, and the exempt update sends no attribute but `description`.
- **"Any merge request the token writes".** This matches iteration-02's check. `--path` takes only the record's path
  placeholders and does not check which merge request they name.
- **`support.CREATE_ISSUE_SUBCOMMAND`.** `test/forge/ephemeral.py` defines `CREATE_ISSUE_SUBCOMMAND = "create-issue"`,
  and the forge modules receive that module as `support`.

## New findings

### C5 — the exclusion works only if the fix waits for the listing taken after the last wait
Severity: C
Location: design.md § C5 `work-issue.md`, the CI bullet's first sub-bullet; requirements.md AC-5.1
Defect: The exclusion leaves out only the pipelines that some listing before the push held. GitLab creates a merge
request's pipeline asynchronously (iteration-02 B3: runbooks.gitlab.com/ci/pipeline-creation, "Merge request events:
`MergeRequests::CreatePipelineWorker` (asynchronous, …)"). This delta also drops "and `evidence/REPORT.md` is written",
so the first listing can come right after `mr create` and miss the old head's merge request pipeline. Suppose the fix
starts at the first wait that exits 10, before the runs are listed again. Then no listing before the push held that
pipeline. The listing after the push keeps it, and it is the newest pipeline of `refs/merge-requests/<iid>/head` until
the new head's pipeline on that ref exists. That is B3's failure again. The sub-bullet can be read either way: the
fix comes either before or after the runs are listed again.
Proposed-edit: in the first sub-bullet, replace "is fixed as Step 7 fixes a red run" with "is fixed, once a listing
taken after the last wait adds no run, as Step 7 fixes a red run". This matches `ci-owns-the-test-suite.md` "Enumerate
completely first".

Sources: https://docs.gitlab.com/user/project/quick_actions/ ;
https://docs.gitlab.com/ci/pipelines/merged_results_pipelines/ ;
https://gitlab.com/gitlab-org/gitlab/-/raw/master/app/services/issuable_base_service.rb ;
https://gitlab.com/gitlab-org/gitlab/-/raw/master/lib/gitlab/quick_actions/merge_request_actions.rb (all 2027-01-01).

Verdict: READY
