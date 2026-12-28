# DevOps / IaC review — issue #99 design, iteration 01

### B1 — Termination protection makes a failed first create of the runner stack undeployable by the command
Severity: B
Location: requirements.md § AC-2.2; design.md § D3, § Correctness Properties AC-2.2, § Operability "Change and rollback"
Defect: The installed CDK CLI 2.1152.0 (`aws-cdk/lib/index.js`, `changeSetDeployment` calling
`updateTerminationProtection`) turns termination protection on after it creates the change set and before it runs
it. On the next `deploy` it first deletes a stack "that had previously failed creation". CloudFormation refuses that
delete while protection is on ("the deletion fails and the stack, including its status, remains unchanged",
CloudFormation User Guide, using-cfn-protect-stacks.html). So a runner stack whose first create rolled back stays in
ROLLBACK_COMPLETE, and every re-run of `deploy` fails at `runner-stack` until someone runs
`aws cloudformation update-termination-protection` by hand.
Material-because: wrong-behaviour — the ask ("a new account is one entry plus the deploy command") and AC-6.1 fail on
the first-create failures a new account will plausibly hit. CodeBuild refuses a project limit above the account's
("This limit cannot be greater than the concurrent build limit set for the account", CodeBuild
create-project-console.html). The AWS default of quota L-9D07B6EF is 1 (`service-quotas
get-aws-default-service-quota`, eu-central-1), against `CONCURRENT_BUILD_LIMIT` 4. A region may already hold a GitHub
credential (D0.4), or the token may lack the Webhooks permission. In each case the only way out is a manual AWS change
outside CDK, which the operator ruled out.
Proposed-edit: AC-2.2: "THE app SHALL give both stacks the entry's account and region as their environment and the
tag `sff:component` = `codebuild-runner`, and the token stack termination protection." D3: "`termination_protection=True`
on the token stack only". Correctness Properties AC-2.2: "... the token stack's `termination_protection` true and the
runner stack's false". Operability "Change and rollback": replace the sentence from "Removing a stack is a by-hand act"
to its end with "A runner stack whose first create rolled back is deleted and re-created by the next `deploy` (the CDK
CLI deletes a stack whose creation failed). The token stack is termination-protected. Removing the runner stack
(`cdk destroy`) deletes the account's GitHub credential and the webhook; removing the token stack deletes the secret."
(Precedent: chess protects only its hardened stage and prod stacks, `cdk/deployment/termination_protection.py`, never
its dev runner stacks.)

### C1 — "Add an account" leaves out the two preconditions without which a new account's first create fails
Severity: C
Location: design.md § D10 (`docs/aws-runner.md`), § Operability "A new account"; requirements.md § AC-8.4
Defect: The steps are an entry plus `deploy --env <name>`. But the runner stack's create fails unless two things hold.
First, quota L-9D07B6EF in the region is at least `CONCURRENT_BUILD_LIMIT`: the AWS default is 1, while the dev
account's applied value is 300. Second, `aws codebuild list-source-credentials` lists no GITHUB entry (plan §11
step 1; D0.4). That includes a credential held by this app's own stack under an earlier entry name, because renaming
an entry creates a new stack id. D10 lists the quota under "outside CDK" without saying it must come before the deploy.
Proposed-edit: D10 "add an account" and Operability "A new account": "In the entry's region, raise L-9D07B6EF to at
least 4 and check that `aws codebuild list-source-credentials` lists no GITHUB entry; then add the entry in
`config/aws_accounts.json` through a PR; after the merge, run `python -m cdk.deploy deploy --env <name>`."

### C2 — The verifier passes with a dead token or a refusing webhook, and the design names no place to look
Severity: C
Location: design.md § D8, § Operability "Logs"; requirements.md § AC-7.1
Defect: `list_source_credentials` reports only `serverType` and `authType` (D0.9). So the verifier passes with an
expired, revoked or under-scoped token, and with HTTP 400 refusals at the concurrency limit. Plan §11 records that each
of these shows only as a job waiting for a runner, and that the cause is in the webhook's delivery log
(`python scripts/github_wrapper.py call repos/list-webhook-deliveries --path hook_id=<id>`).
Proposed-edit: append to Operability "Logs": "The verifier proves the configuration, not dispatch. A job waiting for a
runner (expired token, filter miss, refusal at the concurrency limit) is diagnosed from the webhook's delivery log
through the wrapper (plan §11 'Not verified')." A probe or an alarm would be new scope: see Residuals.

### D1 — `diff` does not preview a token rotation
Severity: D
Location: design.md § D7 "synth and diff"
Defect: `diff` reads the stored `AWSCURRENT` version. So a new token in the file shows no runner-stack difference until
`deploy` stores it.
Proposed-edit: append to D7's `synth`/`diff` paragraph: "A token changed in the file but not yet stored shows no
runner-stack difference; `deploy` stores it first."

## Residuals (C, outside the ask)

- Removing an account: the entry's stacks stay deployed and its runner keeps serving its label. Removing the token
  stack needs termination protection lifted by hand (chess does this in `cdk/deploy.py`
  `_lift_termination_protection`).
- `cdk bootstrap` replaces an existing bootstrap template unless that template's version is higher than the CLI's
  (the CLI's "Not downgrading" branch). An account bootstrapped with a custom template at or below the CLI's version
  would therefore lose it. The dev region has no CDKToolkit stack yet (`describe-stacks`: does not exist).
- Runtime alarms or a dispatch probe for the C2 failure modes; DL-007 gives the first dispatch to X1's probe.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY — A+B: 1
