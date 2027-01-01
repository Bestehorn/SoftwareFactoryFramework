# DevOps / IaC review — design iteration 01 — issue #191

- Infrastructure, IaC, workflow: CLEAN. No CDK, AWS or workflow edit. `.github/workflows/ci.yml` `forge` and
  `forge-gitlab` run `scripts/run_tests.py --workers 1 test/forge` / `test/forge_gitlab`. Each directory's `pytest.ini`
  collects `forge_*.py`, so the new test in each `forge_claim_race.py` runs with no edit. `config/toolchain.json`
  records `ci.yml` as the project's own file, not a `templates/ci/` copy.
- No human step: CLEAN. The check runs in both forge jobs on every push and pull request, and `report` fails unless
  both jobs succeed.
- Leaks and quota: CLEAN. A claims place left behind by a failed teardown or a cancelled run carries the `sff-test-`
  prefix, so a later run's `sweep_leftovers` deletes it once `LEFTOVER_AGE` has passed (`is_leftover`, both forges).
  A run adds one creation and one deletion. GitHub's documented content-creation limit is 80 per minute and 500 per
  hour (docs.github.com "Rate limits for the REST API"). gitlab.com keeps a deleted project for 30 days
  (docs.gitlab.com "Delete a project"), so a run now leaves two marked projects instead of one. The sweep skips
  marked projects (`ProjectRecord.scheduled`).

### C1 — Steps 6 and 7 read the list verb only once, right after a label write
Severity: C
Location: design.md § C8 "The test", steps 6 and 7 (AC-7.1)
Defect: Step 6 reads the list verb (a REST list, `GET /repos/{owner}/{repo}/labels`) once, right after the create,
and asserts the winner's entry. Step 7 reads it once, right after the last release, and asserts there is no entry.
The forge suite waits, with a bound, for every GitHub list that has to show a write, because GitHub lists were seen
to lag behind writes: CI run 51536975747, #93 DL-024, and "REST lists lag writes" in #101 DL-001.
`forge_merge_steward.py` waits for its label list, and `forge_no_commit_session.py` reads a list once only where a
lagging list could only show "nothing". If the labels list lags, the `forge` job goes red on a correct change.
Proposed-edit: Step 6: "… and the list verb, read again at the pause and deadline of `_comments_once_recorded` until
it lists an entry for N, lists exactly one entry for N, naming the winner's host and run." Step 7: "… the list verb,
read again within the same bound until it lists no entry for N."

### C2 — The design does not say what the claims context manager's `try` covers
Severity: C
Location: design.md § C8 "The claims place of a run"
Defect: The design describes `claims_repository` and `claims_project` as "create, the yield, and in its finally the
deletion". That leaves two cases outside the `try`. First, a creation that `create_ephemeral` refuses after the forge
already made the repository or project: one that is not private raises `ForgeSetupError` with the record in
`details[DETAIL_CREATED]`. Second, on GitLab, a `wait_until_served` that passes its deadline. `provision` handles both
by setting `created` from `_kept_record` inside its `try`. Without that, the place stays until the sweep a day later,
and on GitHub it stays public.
Proposed-edit: "`create_ephemeral` of that name inside the `try`, a refused creation's kept record (`_kept_record`)
taken as the record, then (GitLab) `wait_until_served`, the yield, and in the `finally` `_delete_owned` of the record,
where `None` deletes nothing, as `provision` does."

### C3 — The unreadable-claims-place residual leaves out the outcome the operator sees
Severity: C
Location: design.md § Operability; § Residuals, "A claims place that does not exist or the token cannot read"
Defect: The residual gives the outcome of the check (exit 3), the release (exit 0) and the start (exit 1), but not
the list verb's, and the list verb is how an operator sees the fault. GitHub: `registry.pages` sends through
`transport._send`, which raises `_http_failure` on a 404. The list verb therefore exits 1 with
`GitHub API GET … failed: HTTP 404`, naming the place. GitLab: `Transport._send` raises the same way ("… answered
404"). The release is the only silent case: it exits 0 with `claimed: false`, because `_read_claim_label` reads every
404 as no label (`claim.py`, `issue.py`).
Proposed-edit: Residual: "… a start exits 1 on the create, and the list verb exits 1 naming the 404, which is how the
operator checks the place → ledger." Operability: "… and the list verb shows who holds what, or exits 1 naming the
forge's answer where the token cannot read the place."

## Residual candidates

- `install_mode.py set --claims` records the place without asking the forge, so a place the token cannot write shows
  up only at the first start or list. A check at setup time would be a new mechanism, so it goes to the ledger.

CLEAN

Verdict: READY
A: 0 B: 0 C: 3 D: 0
