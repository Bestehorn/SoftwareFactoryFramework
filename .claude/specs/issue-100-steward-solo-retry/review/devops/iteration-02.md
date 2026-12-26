# DevOps / IaC review — issue #100 design, iteration 02 (delta)

## Iteration-01 findings

- **OPS-B1 — RESOLVED.** Operability "Turning it off": "A downgrade mid-flight is safe (D8) only when the same change
  removes `delivery.steward.overlap_exempt_paths` from `config/framework.json`: the previous release refuses the key as
  unknown (exit 2), and its steward then lands nothing, the PR that would remove the key included." D8 agrees: "Mixed
  versions, once `delivery.steward.overlap_exempt_paths` is removed (Operability)".
- **OPS-B2 — RESOLVED.** D6, moved-trunk branch: "else: green -> _end_retry(...) / any other state (failure, error,
  cancelled) -> after_red_train(..., solo=True, errored=state in (error, cancelled))". `GitHubAPI.ci_state` and
  `GitLabAPI.ci_state` return only `success`, `failure`, `cancelled`, `pending` and `missing`, and `_train_states` turns
  `missing` into `pending` or `error`. The `pending` arm comes first, so every terminal state of a solo train is judged.
- **OPS-C1 — RESOLVED**, with one wording slip in the parenthesis I proposed (OPS-D1). D9: "only when its train and
  every train of the ordinary batch beside it have finished CI".
- **OPS-C2 — RESOLVED as routed.** Residuals: "it needs that organization's GitHub-hosted Actions usage for private
  repositories (an operator-side setting, noted on Q-001)". qa_log.md Q-001: "Note added 2026-12-24 from design review
  (devops OPS-C2), to be posted with the spec note". The conductor still has to post it on the issue.
- **OPS-C3 — MOOT.** D13 "Merging (DL-009). Parts 1 and 2 merge together, so the steward's new behaviour ships with its
  end-to-end check". Part 1 merges alone only if the operator answers Q-001 that way, and AC-5 then stays open on the
  issue.

## Fix-round changes checked, clean

- **D6 with SR-B1 (solo states read while the batch runs).** The re-dispatch is today's `finish` path applied to the
  solo train: `_start_ci` goes through `_do`, which runs `Report.say` ("train <branch>: no CI run yet — dispatching
  again"), and a failed dispatch says "CI could not be started". The wait is bounded. The batch is built in the same
  `plan` as the solo train and stops being `pending` at `train_timeout_minutes` (pending) or twice
  `dispatch_grace_minutes` (missing), both counted from the train commit's age (`train_age_minutes`). If a batch's
  landing records are incomplete, `land` returns False and the solo train waits one more tick. That tick completes the
  records (`_landed_upto`) and judges the solo train on the moved trunk. Every waiting tick prints "the solo retry of
  PR #n waits for the batch beside it".
- **D6 `trunk = fetch()`.** `Steward.fetch` fetches the trunk and the train refs with `--prune` and returns
  `git.rev(trunk_ref)`, so the solo judgement sees this tick's landing. `Steward.tick` fetches again before `plan`, so
  the plan that follows a judged solo train is built on the landed trunk.
- **Wake-ups.** Every completion order has an event. If the solo train finishes first, its `steward-wake` tick reports
  the wait. When the batch finishes, its tick judges both trains, or leaves a pending solo train in flight, and the solo
  train's own `steward-wake` starts the tick that judges it. `github-merge-steward.yml.template`'s `schedule` (`7,37 * *
  * *`) and the GitLab pipeline schedule cover a lost wake.
- **D9.** For the PR's batch, `_landing_due` returns `all(state not in ("pending", "missing"))`. D9 applies the same test
  across the solo train and the batch beside it. A missing solo train is never due, just as a missing ordinary train is
  not today. The next tick's `_train_states` re-dispatches it. UB-8 is unchanged.
- **D13.** The `on:` block of `.github/workflows/ci.yml` is `push` with `branches: [main]`, `pull_request` and
  `workflow_dispatch`. So part 2 on a pushed branch with no PR starts no run, and nothing probes the token (DL-009
  verified). If part 1's PR is opened, it runs the existing `forge` and `forge-gitlab` jobs, and part 1 touches neither.
  This repository merges directly (no `config/delivery.json`), so "merge together" involves no steward step.
- **Operability and Residuals.** Rollout, logs, turning it off and CI cost agree with the revised D6 and D8. The new
  residual (a flaky PR that passed on a moved trunk can head a later batch and fail again) has a signal each time: the
  retry comment with `RETRY_MARK` and the solo-passed comment with `SOLO_PASSED_MARK`. Its recovery is `dequeue`, and it
  lies outside the ask.

## Findings

### OPS-D1 — D9's parenthesis is narrower than its main clause
Severity: D
Location: design.md § D9
Defect: "Finished CI" in `_landing_due`'s docstring and code excludes `pending` and `missing`, but the parenthesis "(no
train of an ordinary batch is still pending)" names only `pending`. Read alone, it would make a solo PR due beside a
batch whose run is missing, and one `wait-landed` call would then nudge a tick that judges nothing.
Proposed-edit: replace "(no train of an ordinary batch is still pending)" with "(no train of either is `pending` or
`missing`)".

CLEAN

A: 0, B: 0, C: 0, D: 1
Verdict: READY
