# DevOps / IaC review — issue #102, design iteration 02 (delta)

## Iteration-01 findings

- B1 — RESOLVED. D1's meaning, D13's `delivery.md` §3 sentence and Operability "CI cost" each say that the runs of a
  batch abandoned while they still go are not cancelled and hold their runners beside the runs of its rebuild. The
  cancellation is listed in design.md § Residuals. The fact still holds: `Steward.delete_trains` only pushes
  `:refs/heads/<branch>` and `merge_steward.py` makes no cancel call. GitLab's "Auto-cancel redundant pipelines" acts
  only on a new push to the same branch, and a rebuild never reuses a branch name (`_fresh_batch`, UB-5).
- C1 — RESOLVED. D9's last bullet and D13's THE TRAINS text say that each trunk push starts its own trunk pipeline, and
  AC-2.6 now reads "dispatch at most one deploy (`trigger_deploy`)". "Verification by ancestry losing no verdict"
  matches the template's DEPLOY SUPERSESSION ("the dropped deploy loses no verdict") and `delivery-verdict` ("an
  outdated (superseded) deployment job … -> no verdict at all").
- C2 — RESOLVED. D6's abandon line now names the PRs.
- C3 — RESOLVED. D13 says "a train run takes one per job of the CI workflow it runs at once".
- C4 — RESOLVED. The update-time note is in design.md § Residuals.
- D1 — RESOLVED. D13 restates both phrases of the GitHub header and THE TICK phrase of the GitLab template. All three
  exist in the current templates.
- D2 — RESOLVED. D2's `Flight` sentence now agrees with Operability "Dry run".

## Delta check

There is no new A, B or C:
- **Turning stacking off.** DL-010 makes `batches_in_flight: 1` exactly today's queue (the D3 loop condition, AC-4.2).
  If the setting drops to 1 while two batches are in flight, D6 still walks and lands the stack, and no new batch is
  planned until the stack is empty.
- **Deploys.** D9 now clears `_landed_tip` whenever `land` returns False, so it never dispatches a deploy that
  `deploy_guard` would refuse. The next tick's completion deploys the tip by ancestry, which covers the earlier landing.

### D1 — P3 and D9 still say an incomplete landing "deploys nothing"; on GitLab its push has already started a deploy
Severity: D
Location: design.md § D9 (second bullet, "deploys nothing"), § Correctness Properties P3 ("starts no deploy")
Defect: The new GitLab bullet of D9 says that each trunk push starts a trunk pipeline that deploys
(`GitLabAPI.trigger_deploy` returns None). So a tick whose records are left incomplete has already started a deploy
through its push. The reworded AC-2.6 therefore uses the verb "dispatch", but these two sites still say "deploys" and
"starts". GitLab behaves this way today as well (UB-4), so nothing in the behaviour changes; only the wording is wrong.
Proposed-edit: D9 second bullet: "deploys nothing, not even a landing it noted before" → "dispatches no deploy, not even
of a landing it noted before"; P3: "starts no deploy" → "dispatches no deploy (`trigger_deploy`)".

CLEAN

Verdict: READY
A=0 B=0 C=0 D=1
