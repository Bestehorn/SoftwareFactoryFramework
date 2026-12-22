# DevOps / IaC review — design iteration 02 (delta)

Scope: the delta `fc81e98..5856347` of `requirements.md` and `design.md`, read against `.github/workflows/ci.yml`,
`test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py`, `templates/ci/` and the wrapper sources. Still no IaC,
CDK or AWS in the change.

## Iteration-01 findings

- B1 — RESOLVED. Operability "Rollout and breaking changes" now cites `design-principles.md` §3 and states both
  directions: a pre-change wrapper takes a post-change claim as its own (`_claim_is_held_by_another`; GitLab
  `start_issue`) and its release leaves `sff-claim-<N>` live; a post-change start refuses a pre-change (legacy) claim
  (D6). It also states the rollback: the labels stay, do nothing under the old release and are live again after the
  roll-forward. Both cited release paths still write only to the issue, never to a label: `cmd_release_issue`
  (`github_api/commands/claim.py`) removes `in-progress` and the login's assignment; `release_issue`
  (`gitlab_api/commands/issue.py`) sends one `PUT`. R7 records when the lag ends.
- B2 — RESOLVED. D10 now takes over according to the kind of claim. A claim label is retired by host. A legacy claim
  is taken with `start-issue <X> --force --run-id <run id>` on GitHub, or a plain `issue release` and then the start on
  GitLab. Operability names the deletion route for a label that names no claimer. Traced through D3: on GitHub,
  `--force` passes step 3 and the table row "Absent / carries a legacy claim" to step 5, while the row "Names another
  claimer, or none" ignores `--force`, so the legacy route can never override a live claim. On GitLab, a plain release
  with no label is the issue step alone (D4 row 3); after it, an issue held by the shared login carries neither mark,
  so D3 reaches step 5. `issues/delete-label` (`github_api/families/issues.py`) and `plan#delete-a-project-label`
  (`gitlab_api/families/plan.py`) exist, and neither is a key of `DESTRUCTIVE_OPERATIONS` in either `call.py`.
  Neither release verb checks the issue's state, so the release D10 runs after the close goes through.
- C1 — RESOLVED. D9 Concurrency states:
  - the bound: `SUBPROCESS_TIMEOUT_SECONDS`, defined in `test/forge/ephemeral.py` and taken by GitLab through
    `_REUSED`;
  - the kill-and-wait of every process started, then `ForgeCommandError`;
  - bytes capture, which each runner decodes as its own `run` does: GitHub's `_invoke` with `text=True` and
    `TEXT_ENCODING`, GitLab's `run` with `STDOUT_ERRORS` and `STDERR_ERRORS`.

  Testing Strategy adds the recorder test. One gap remains, D2 below.
- C2 — RESOLVED. D9 requires every losing claimer's error to be a claim refusal, so a claimer stopped by a rate limit
  fails the test by name. Before, it counted as a loser, because `transport._rate_limit_of` retries only on
  `retry-after` or `x-ratelimit-remaining` 0. A real loser is always refused because of the label, at D3 step 4 or at
  step 5's re-read. A legacy refusal would need the label absent while the issue carries marks, and the winner's step
  order (create at 5, marks at 7) rules that out, so the test's refusal predicate cannot misfire on an honest loser.
- C3 — RESOLVED. R7.
- D1 — RESOLVED. D7 is restated; `http_json` (`merge_steward.py`) returns `{}` for a `DELETE` answering `404`.

## Changed text, in this lens

Checked and clean:

- **Workflow triggers (D1 Side effects).** GitHub's `label` event "Runs your workflow when a label in your workflow's
  repository is created or modified", with types `created`, `edited` and `deleted`
  (docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows). No workflow under
  `templates/ci/` or `.github/workflows/` declares `label:`.
- **A `404` on the retire (D4).** The release exits 0 and writes nothing more. A release interrupted at that point
  leaves a legacy claim, which the B2 route clears.
- **CI.** `forge` and `forge-gitlab` run on `pull_request` and on pushes to `main`, each over its whole directory, and
  `report` fails unless both succeed. `forge_*.py` modules do not match pytest's default file pattern, so they run
  only in those jobs. The new and changed `test/` modules (the properties module, `test_forge_support.py`,
  `test_forge_gitlab_support.py`) are in the `testpaths` of `pyproject.toml`, so `verify`'s `tests` leg runs them.
  `hypothesis` is in the dev extras.
- **End-to-end check.** It is the forge race tests, run by CI, with no human step.
- **Rollback.** No step is destructive. Any label a rollback strands shows in the label list, and the stuck-claim
  route clears it.

### D2 — The support test omits the cannot-start branch that D9 states
Severity: D
Location: design.md § Testing Strategy (`test/test_forge_support.py`)
Defect: D9 says `_invoke_together` kills and waits for every process it started "when one cannot start or outlives
it". The test bullet covers only "when one outlives the bound". That leaves one branch unproven: a later `Popen`
raising while earlier claimers are already writing to the repository that teardown deletes.
Proposed-edit: replace "and kills and waits for every process when one outlives the bound" with "and kills and waits
for every process it started when one cannot start or outlives the bound".

CLEAN

Verdict: READY
A: 0 B: 0 C: 0 D: 1
