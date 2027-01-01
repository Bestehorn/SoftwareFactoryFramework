# Best-practice review — issue #172 design, iteration 02 (delta)

Lane: best-practice. Subject: the delta 4090b8c..bb1b689 of `requirements.md` and `design.md`, with DL-013 and DL-015.
Sources fetched 2027-01-01. No documentation MCP server covers GitHub or GitLab, so I used official web documentation
and `docs/api-reference/gitlab/`.

## Iteration-01 findings

| Id | Status | Evidence |
|---|---|---|
| B1 | FIXED | C5 CI bullet: the first listing "comes after the pull request is open and `evidence/REPORT.md` is written"; "The runs are listed again after the last wait, and a run a new listing adds is awaited the same way"; "Only a second empty listing gives the row `blocked: no CI run on the head`". AC-5.1, AC-5.2 ("a listing taken after the last wait") and AC-5.3 say the same, and the orchestrator's PR step 6 maps to it. |
| B2 | FIXED | GitLab lists with `mr checks <iid>` (`gitlab_api/commands/mr.py` `checks_mr`, `ai-coding#list-merge-request-pipelines`) and waits for the newest pipeline of each `ref` with `pipeline wait`. AC-5.1 says the same. |
| C1 | applied | Narrowed by DL-015; see the check below. |
| C2 | applied | "GitLab `registry.lookup` on the call's `--endpoint`, as `call.prepare_call` looks it up" matches `prepare_call`, which calls `registry.lookup(operation_id=…, endpoint=endpoint)`. |
| C3 | applied | Added as a Residuals line. |

## Checks with no finding

- **GitLab branch pipelines are covered.** docs.gitlab.com/ci/pipelines/pipeline_types: "Multiple types of pipelines
  can run in a project, including: Branch pipelines, Tag pipelines, Merge request pipelines, Merged results pipelines,
  Merge trains … These types of pipelines all appear on the **Pipelines** tab of a merge request." docs.gitlab.com/api/
  merge_requests, "List merge request pipelines": "List all pipelines for a merge request". Its example response is a
  pipeline with `"ref": "main"`, which is a branch ref. So on a Free-tier target that runs only branch pipelines,
  `mr checks` lists the source branch's pipelines. "The newest of each `ref`" also keeps a branch pipeline apart from a
  `refs/merge-requests/<iid>/head` or `/merge` pipeline when both run.
- **The narrowed `ai-coding#update-a-merge-request` exemption holds.** `call.MEMBER_DESTINATIONS` is (`query`,
  `fields`, `files`). `-f`, `-F`, `--raw-field-file` and `--field-file` all store into `fields`, and `--file` into
  `files`. `--path` takes only the record's path placeholders (`documented_names`; `check_parameters` refuses any other
  name). `--header` takes only declared headers. So no body attribute can bypass the names the design reads. The texts'
  description write, `--path merge_request_iid=<iid> --raw-field-file description=<path>`, names `description` alone,
  so it is sent. The UPDATE path's `-f state_event=close` is refused. docs.gitlab.com/api/merge_requests, "Update a
  merge request": "Must include at least one non-required attribute other than `lock_version`", and `state_event` is
  "New state (close/reopen)". A description-only request is therefore a valid update, and a state change falls outside
  the exemption.
- **The exempt creation IDs exist**: `repos/create-for-authenticated-user` and `repos/create-in-org`
  (`github_api/families/repos.py`), and `tenant-scale#create-a-project` (`gitlab_api/families/tenant_scale.py`).

## New findings

### B3 — GitLab: after a fix push, "the newest pipeline of each `ref`" is the old head's red pipeline
Severity: B
Location: design.md § C5 `work-issue.md`, the CI bullet's first sub-bullet ("… pushed once, and the new head's runs are
listed the same way"); requirements.md AC-5.1
Defect: `mr checks <iid>` lists every pipeline of the merge request, including the old head's. GitLab creates the new
head's pipelines asynchronously after the push. So in the listing taken right after the fix push, the newest pipeline
of each `ref` is still the old head's concluded one.
Evidence: docs.gitlab.com/api/merge_requests: "List all pipelines for a merge request." runbooks.gitlab.com/ci/
pipeline-creation: "Push events: `CreatePipelineWorker` (Sidekiq queue namespace: `pipeline_creation`, urgency: high)";
"Merge request events: `MergeRequests::CreatePipelineWorker` (asynchronous, …)". The new head's branch pipeline and its
merge request pipeline have the same `ref` as the old head's. `gitlab_api/commands/pipeline.py` `pipeline_wait`
returns 10 on its first poll when the pipeline is already in a terminal status other than `success`.
Material-because: wrong-behaviour. The session waits on the old head's failed pipeline. The wait exits 10 at once and
the pipeline has a failed job, so the session takes it for the new head's pipeline. It then either "fixes" the failure
the push already fixed and pushes again, or gives `blocked: CI run <id> did not pass` while the new head's pipeline has
not been created yet. GitHub is not affected, because `ci runs --sha <full SHA>` filters on the new head.
Proposed-edit: in the sub-bullet, replace "and the new head's runs are listed the same way." with "and the new head's
runs are listed the same way, after `resume_state.md` records the red run and the fix push (`ci-owns-the-test-suite.md`);
on GitLab a pipeline that a listing taken before that push held is left out." In AC-5.1, restate "(GitLab: the newest
pipeline of each `ref`)" as "(GitLab: of each `ref`, the newest pipeline that no listing taken before the head was
pushed held)".

### C4 — GitLab: `pipeline log` does not show whether pipeline `<id>` has a failed job
Severity: C
Location: design.md § C5, the CI bullet's first two sub-bullets; requirements.md AC-5.3
Defect: Whether a run goes to "fixed as Step 7 fixes a red run" or to `blocked: CI run <id> did not pass` depends on
whether pipeline `<id>` has a failed job. The GitLab log verb that the orchestrator's verb list names for a red run,
`pipeline log`, reads the project's newest pipeline instead (`_newest_pipelines`: `order_by=id`, `sort=desc`,
`per_page=1`, no ref filter). On a target that other contributors push to, that is often not the merge request's
pipeline. `ci grep PATTERN <id> --failed-only` reads the failed jobs of the named pipeline (`gitlab_api/commands/ci.py`,
`scope[]=failed`).
Proposed-edit: add to the first sub-bullet "(GitLab: read the failed jobs of pipeline `<id>` with `ci grep <pattern>
<id> --failed-only`, not with `pipeline log`, which reads the project's newest pipeline)".

Verdict: NOT-READY (0 A, 1 B)
