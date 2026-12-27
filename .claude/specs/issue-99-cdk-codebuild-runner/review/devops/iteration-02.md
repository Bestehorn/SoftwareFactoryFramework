# DevOps / IaC review — issue #99 design, iteration 02 (delta)

## Iteration-01 findings

- **B1 RESOLVED.** AC-2.2 ends "the tag `sff:component` = `codebuild-runner` (DL-009)". D3 reads "(AC-2.2; no
  termination protection, DL-009)". Operability "Change and rollback" reads "A stack whose first create rolled back is
  deleted and re-created by the next `deploy` (the CDK CLI deletes a stack whose creation failed). Neither stack is
  termination-protected (DL-009)". In CLI 2.1152.0 `aws-cdk/lib/index.js`, `isCreationFailure` is `ROLLBACK_COMPLETE`
  or `ROLLBACK_FAILED`, and the deploy path then calls `deleteStack` ("that had previously failed creation").
  DL-009's rejection of my token-stack-only edit is accepted.
- **C1 RESOLVED.** Operability "A new account" reads "In the entry's region, raise quota L-9D07B6EF to at least 4 and
  check that `aws codebuild list-source-credentials` lists no GITHUB entry ...; then the entry in
  `config/aws_accounts.json` through a PR; after the merge, `python -m cdk.deploy deploy --env <name>`". D10 says the
  same. boto3 on profile `bestehorn-learning` in eu-central-1 confirms L-9D07B6EF is "Concurrently running builds for
  Linux/Small environment", default 1, applied 300, and the region lists no source credential.
- **C2 RESOLVED.** Operability "Logs" reads "The verifier proves the configuration, not dispatch. A job waiting for a
  runner (expired token, filter miss, refusal at the concurrency limit) is diagnosed from the webhook's delivery log
  through the wrapper".
- **D1 RESOLVED.** D7 "synth and diff" reads "A token changed in the file but not yet stored shows no runner-stack
  difference; `deploy` stores it first."

Fix sites with no defect:
- "Change and rollback": `cdk deploy --help` says `--rollback` "Defaults to 'true' for non-express mode deployments".
- D7 `DeployStepError`: `cdk diff --help` exits 1 only under `--fail`/`--fail-on`, so a `diff` that finds changes
  does not fail its entry.
- "Deploy.": the entry's profile answers `get_caller_identity` with the entry's account and needs no person.

### B1 — The run's deploy reads a token file that its linked worktree does not hold
Severity: B
Location: design.md § Operability "Deploy.", § D6 `TOKEN_FILE`, § D10 (`docs/aws-runner.md`)
Defect: After G6 the run executes `python -m cdk.deploy deploy` "from merged main". It does this from a linked
worktree, because "a run never checks out or fast-forwards local `main`" (`keep-git-clean.md`). The token file is not
there: `TOKEN_FILE` is `<root>/credentials/codebuild-github-token.txt` of the checkout that holds `cdk/` (D0.10, D6),
and a linked worktree's `credentials/` holds only what `.gitignore` re-includes (`credentials/*`,
`!credentials/*.template`, `!credentials/README.md`). The repository records this twice: `test/forge/ephemeral.py`
`find_test_credential` ("a linked worktree holds no git-ignored file") and issue 159's
`evidence/verify/verify-01.md` ("the worktree has no `credentials/`"). So an operator who saves the token where
`docs/aws-runner.md` says ("saved to `credentials/codebuild-github-token.txt`"), beside `github-pat.txt` in the main
checkout, makes `read_token` raise "missing" at `token-store` for every entry. `deploy` returns 1 without a runner
stack, and `--group e2e` then reports the project missing.
Material-because: wrong-behaviour — the fix introduced this (before G6 the operator ran the deploy from their own
checkout), and as written the deploy and the end-to-end evidence that G6 gives the run (AC-6.1, AC-7.4) fail.
Proposed-edit: Operability "Deploy.", first sentence: "From merged main, in the venv, with Node.js 22 or later, the
CDK CLI and the entry's profile on the machine, the run deploys from its linked worktree, whose `credentials/` holds
only the tracked templates (`.gitignore` `credentials/*`). Once the operator has put the token in that worktree's
`credentials/codebuild-github-token.txt`, at the absolute path the run names (the one manual act), the run executes
`python -m cdk.deploy deploy` there and then `python scripts/run_checks.py --group e2e`." D10, `docs/aws-runner.md`:
"saved to `credentials/codebuild-github-token.txt` of the working tree that runs `deploy` (a linked worktree does not
see the main checkout's)".

### C1 — The run's deploy synthesizes without taking a suite slot
Severity: C
Location: design.md § Operability "Deploy."
Defect: Every `cdk bootstrap` and `cdk deploy` that the command starts synthesizes the app. `ci-owns-the-test-suite.md`
says "A CDK synth ... takes a slot the same way: `python scripts/suite_semaphore.py run -- <command>`", but the bullet
gives the run the bare command. Before G6 the operator ran it.
Proposed-edit: in that sentence, "`python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy`".

### C2 — A botocore error at `identity` ends the whole command, not the entry (predates the fixes; non-gating)
Severity: C
Location: design.md § D7 "Any `RunnerAppError` ends the entry at that step"
Defect: `boto3.session.Session(profile_name=<unconfigured>)` raises `botocore.exceptions.ProfileNotFound`. With an
expired credential, `get_caller_identity` raises `NoCredentialsError` or `TokenRetrievalError` (both `BotoCoreError`)
or a `ClientError`. None of these is a `RunnerAppError` (checked in the venv), and D6 wraps only the Secrets Manager
calls. So the error escapes `run`, and the later entries never deploy, against AC-6.7. The iteration-01 text was "a
`RunnerAppError`"; standards C4 only added the `DeployStepError` clause.
Proposed-edit: "Any `RunnerAppError`, or a `botocore.exceptions.BotoCoreError` or `ClientError` raised while building
the entry's session or by a step's AWS call, ends the entry at that step: ..."

### D1 — The version-id refusal names no error class
Severity: D
Location: design.md § D7 "Every CDK argv" (DL-010)
Proposed-edit: "fails the entry at its step, naming the key" becomes "raises `AppContextError` naming the key, which
fails the entry at its step".

## Residuals

None new.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY — A+B: 1
