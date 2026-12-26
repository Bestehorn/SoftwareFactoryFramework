# Best-practice review — issue #102, design iteration 01

Sources read 2026-12-26: no MCP documentation server covers git, GitHub or GitLab, so the vendor pages named in each
finding plus `docs/api-reference/github/rest/actions.md` were used. The D13 quotes of "Actions limits" ("Total concurrent
jobs"), of the GitLab runner `concurrent` and `[[runners]]` `limit` texts, and the git operations the design relies on
(`merge --no-ff`, `merge-base --is-ancestor`, a plain push, `worktree add --detach`, the `{base}..{head}` range) match
their documentation; no deprecated API or construct is used.

### B1 — AC-2.6's one deploy per tick does not hold on GitLab, where each trunk push starts its own deploying pipeline
Severity: B
Location: requirements.md § AC-2.6; design.md § D9, § D13 (`templates/ci/gitlab-delivery.gitlab-ci.yml.template`),
§ Correctness Properties (the AC-2.1, AC-2.2, AC-2.6, AC-5.1 row)
Defect: D9 makes AC-2.6 true by calling `trigger_deploy` once per tick, but `GitLabAPI.trigger_deploy` dispatches
nothing ("the fast-forward push of the trunk starts the trunk pipeline, which deploys") and D6 pushes the trunk once
per landed batch. A GitLab tick that lands two stacked batches therefore starts two trunk pipelines, each with its
deploy jobs and `delivery-verdict` (template rule `$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_PIPELINE_SOURCE ==
"push"`). GitLab's "Prevent outdated deployment jobs" only stops "older deployment jobs from executing when a newer one
has started", and "Job age is determined by the job start time" (docs.gitlab.com/ci/environments/deployment_safety/),
so the lower commit's deploy still runs when its job starts first. The AC-2.6 row's "both hosts" are `FakeHost` and
`MarkingHost` (`HOST_CLASSES`), which both record `trigger_deploy` as a call, so no test exercises the GitLab path.
Today a tick pushes the trunk at most once, so the gap is new with stacking.
Material-because: AC-2.6 ("THE steward SHALL start one deploy, of the last commit it landed, once that landing's
records are written") is contradicted on GitLab, where the steward starts up to `batches_in_flight` deploys per tick,
each before that landing's records are written.
Proposed-edit: AC-2.6 → "WHEN a tick lands one batch or several under `verification: watcher`, THE steward SHALL
dispatch at most one deploy (`trigger_deploy`), of the last commit it landed, once that landing's records are
written." D9, a last bullet: "On GitLab `trigger_deploy` dispatches nothing: each trunk push of the walk starts its
own trunk pipeline, so a tick that lands k batches starts k of them; the template's deploy supersession
(`resource_group: deploy-<env>`, 'Prevent outdated deployment jobs') serializes their deploys, and verification by
ancestry loses no verdict." D13, the GitLab THE TRAINS bullet: add the same sentence to the comment's text.

### C1 — D13's GitHub concurrency sentence states the default as the only behaviour
Severity: C
Location: design.md § D13 (`templates/ci/github-merge-steward.yml.template` paragraph)
Defect: the sentence says a `concurrency:` group not keyed by the ref "cancels pending train runs", unconditionally.
The page it quotes qualifies this: "By default, any existing pending job or workflow in the same concurrency group
will be canceled", and documents the `queue` property, whose `max` value lets "Up to 100 jobs or workflow runs ... be
pending in the concurrency group" (docs.github.com "Control the concurrency of workflows and jobs"). Under `queue: max`
the train runs are not cancelled; they run one at a time, and their wait counts toward `train_timeout_minutes`.
Material-because: a clarification of a vendor fact in shipped comment text.
Proposed-edit: replace "cancels pending train runs — "any existing `pending` job or workflow in the same concurrency
group will be canceled" (…) — which the steward reads as a train that could not run" with "lets one train run at a
time: by default it cancels the pending ones — "By default, any existing `pending` job or workflow in the same
concurrency group will be canceled" (docs.github.com "Control the concurrency of workflows and jobs") — which the
steward reads as a train that could not run; with `queue: max` they wait instead, toward `train_timeout_minutes`".

### C2 — The documented train-run load leaves out the runs of abandoned batches
Severity: C
Location: design.md § D13 (`delivery.md` §3, the load sentence), § Operability "CI cost"
Defect: D6 abandons a stacked batch without reading its states, and `delete_trains` is the whole abandon, with no run
cancelled. So after a partial landing, the abandoned batch's runs can still be running when D7's same-tick rebuild
starts their replacements, and the documented "Up to `batches_in_flight × batch_size` train runs … in flight at once"
counts only trains whose branches exist. GitLab merge trains, the prior art Decision 9 names, cancel the pipeline they
replace: "The pipeline for `C` is canceled, and a new pipeline starts" (docs.gitlab.com/ci/pipelines/merge_trains/).
GitHub documents cancelling a run through the UI and `POST /repos/{owner}/{repo}/actions/runs/{run_id}/cancel`
(`actions/cancel-workflow-run`, docs/api-reference/github/rest/actions.md); the cancellation pages read
(docs.github.com "Cancel a workflow run", "Workflow cancellation reference") name no cancellation on a branch's
deletion.
Material-because: a clarification of the load the operator is told to size `batches_in_flight` against.
Proposed-edit: append to the load sentence in D13 §3 and in Operability "CI cost": "; after a partial landing, the
runs of the batches abandoned above it are not cancelled and run beside their rebuild". Cancelling them is a mechanism
the ask does not call for: record it under `## Residuals`.

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
A=0 B=1 C=2 D=0
