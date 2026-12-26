# DevOps / IaC review — issue #102, design iteration 01

### B1 — The documented train-run load leaves out the runs of an abandoned batch, which keep running beside its rebuild
Severity: B
Location: design.md § D1 (the row's meaning), § D13 (`delivery.md` §3; the GitHub paragraph takes "the load of
`delivery.md` §3", the GitLab comment "the same load"), § Operability "CI cost"
Defect: D6 and D7 abandon a stacked batch in the tick that judges the batch below, while its own runs may still be
pending, and `Steward.delete_trains` only pushes `:refs/heads/<branch>` (`merge_steward.py` holds no cancel call), so
those runs hold their runners to their end — GitHub documents no cancel on branch deletion, and a user asks how to
cancel runs still going after their branch is deleted (stackoverflow.com/questions/72715402) — while AC-3.4's
rebuild starts its own runs in the same tick: the stated bound "up to `batches_in_flight × batch_size` train runs …
and one solo train run" is exceeded on every rebuild.
Material-because: wrong-behaviour — the sizing rule the design gives for the ask's "bounded by the project's CI
concurrency" (DL-007) oversubscribes the runners exactly when a rebuild happens, and the rebuilt trains' queue wait
counts toward `train_timeout_minutes` (`Steward._train_states`, `train_age_minutes` reads the train commit's time),
past which a train is `error` and its PR is retried, then returned (`delivery.md` §4 "could not run CI" row).
Proposed-edit: in D1's meaning, in D13's `delivery.md` §3 sentence and in Operability "CI cost", after "and one solo
train run … in flight at once" insert: ", besides the runs of a batch abandoned while they still go: the steward
deletes its train branches and cancels no run, so those runs hold their runners until they end, beside the runs of
its rebuild".

### C1 — On GitLab a tick that lands two batches starts two deploys; AC-2.6 and D9 describe GitHub's dispatch only
Severity: C
Location: requirements.md § AC-2.6; design.md § D9, § Operability
Defect: `GitLabAPI.trigger_deploy` starts nothing ("the fast-forward push of the trunk starts the trunk pipeline"), so
each landing's push starts a trunk pipeline, and "Prevent outdated deployment jobs" stops an older deploy job only
"when a newer deployment job is started" (docs.gitlab.com/ci/environments/deployment_safety/), so both deploys run,
one after the other under `resource_group`, whenever the older one starts first.
Proposed-edit: append to D9: "On GitLab `trigger_deploy` starts nothing: each landing's trunk push starts its own
trunk pipeline, so a tick that lands two batches starts two, whose deploys `resource_group` runs one at a time;
verification stays by ancestry."

### C2 — The abandon line names no PR, and it is the only record of an abandonment
Severity: C
Location: design.md § D6 (the abandon report), § D12
Defect: AC-3.3 adds no label or comment and `delete_trains` removes the trailers, so the tick log is the one trace of
an abandonment, and its line names only the batch id and base; the PRs appear only in the `start CI (PRs …)` line of
the run that built the batch.
Proposed-edit: D6's abandon report reads "batch X (PRs #a #b …): its base … is neither the trunk nor a train in
flight — abandoned; its PRs stay queued".

### C3 — The GitHub concurrency limit counts jobs; the load formula counts runs
Severity: C
Location: design.md § D13 (the `templates/ci/github-merge-steward.yml.template` paragraph)
Defect: "Total concurrent jobs" (docs.github.com/en/actions/reference/limits) counts every job of a train run, while
the paragraph sets it against a count of train runs.
Proposed-edit: after "the plan's concurrent-job limit" insert "(a train run takes one per job of the CI workflow it
runs at once)".

### C4 — Residual: the default reaches every steward project at its update, with no update-time note
Severity: C
Location: design.md § Operability "Rollout"
Defect: `prompts/update.txt` names no steward setting (#100's `overlap_exempt_paths` neither), so an update takes a
project that sets nothing from one ordinary batch in flight to two, and its operator learns it only from
`delivery.md` §3 and the template comments.
Proposed-edit: none in this change; an update-time note is outside the ask (Residuals).

### D1 — The steward templates' headers still describe one batch per tick
Severity: D
Location: design.md § D13 (`github-merge-steward.yml.template`, `gitlab-delivery.gitlab-ci.yml.template`)
Defect: The GitHub header's "finish the batch in flight (…), then build and start the next batch" and both templates'
"exactly when a landing becomes possible" stay, while a stacked train's verdict makes no landing possible as long as
the batch below runs.
Proposed-edit: D13 also restates them: "finish the batches in flight from the bottom up (…), then build into every
free slot of `batches_in_flight`" and "when a landing may have become possible".

### D2 — D2's dry-run sentence contradicts Operability
Severity: D
Location: design.md § D2 (`Flight`), § Operability "Dry run"
Defect: D2 says a dry run "plans as a real tick does"; Operability says it reports the batches above a landing as
abandoned, and its fill (D3, D5) then plans their PRs again.
Proposed-edit: D2: "so a dry run, which pushes nothing, plans on the flight it read (after a landing it reads the trunk
unmoved, Operability)".

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
A=0 B=1 C=4 D=2
