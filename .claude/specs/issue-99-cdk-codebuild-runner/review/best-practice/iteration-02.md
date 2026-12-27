# Best-practice review, iteration 02 (delta)

This session has no AWS documentation MCP server. On 2026-12-27 I read the official web documentation and the installed
CDK CLI 2.1152.0 (`node_modules/aws-cdk/lib/index.js`, `lib/api/bootstrap/bootstrap-template.yaml`). I also read the
Secrets Manager model of botocore 1.45.8 and synthesized probe stacks in memory with aws-cdk-lib 2.279.0. I made no AWS
call and wrote nothing to the worktree.

## Iteration-01 findings

- **B1 — RESOLVED.** AC-2.2 now reads "the tag `sff:component` = `codebuild-runner` (DL-009)" and has no protection
  clause. D3 reads "(AC-2.2; no termination protection, DL-009)" and Correctness Properties AC-2.2 "both stacks'
  account, region and tag". Operability says "Neither stack is termination-protected (DL-009)". A probe stack artifact
  reports `termination_protection` False by default.
- **B2 — RESOLVED.** Correctness Properties AC-3.1 now reads "its properties exactly `Name`, `Description` and `Tags`,
  the tags exactly `sff:component` = `codebuild-runner`". A probe `CfnSecret` under `Tags.of(scope=stack).add(...)`
  synthesizes exactly `Description`, `Name` and `Tags: [{"Key": "sff:component", "Value": "codebuild-runner"}]`, and
  the template holds no other resource.
- **C1 — RESOLVED.** D1 now reads "the tests' in-process `App()` adds none either". The same probe template holds no
  `AWS::CDK::Metadata`.
- **C2 — RESOLVED.** Security Considerations "The token" now reads "CloudFormation resolves the reference as the
  bootstrap's execution role (D0.3)", and D5 item 2 says the same. The first Residuals bullet now ends "keeping
  `GetSecretValue` on the token secret".
- **C3 — RESOLVED.** `docs/findings-ledger.md` holds the row "cdk/ jsii | A process loading aws_cdk on Windows leaves a
  jsii-kernel-* dir in OS temp".

## Changed text checked against its sources

No changed statement contradicts its source.

- **Failed create, no protection.** The CLI's `deployStack` deletes a stack in `ROLLBACK_COMPLETE` or `ROLLBACK_FAILED`
  before it re-creates it (`isCreationFailure`; "had previously failed creation. Deleting it before attempting to
  re-create it."). The bootstrap deploy role holds `cloudformation:DeleteStack` (`CliPermissions`). `cdk deploy --help`
  says `--rollback` "Defaults to 'true' for non-express mode deployments". Operability "Change and rollback" therefore
  holds as written.
- **`[A-Za-z0-9-]{32,64}`.** In botocore, `SecretVersionIdType` and `ClientRequestTokenType` are `min` 32, `max` 64
  with no pattern. Only `RotationTokenType` has a pattern, `^[a-zA-Z0-9\-]+$`. The `PutSecretValue` documentation of
  `ClientRequestToken` says: "The CLI or SDK generates a random UUID for you ... This value becomes the `VersionId`". A
  UUID matches the check, so every version the store writes passes it. The check also excludes `:`, which the
  reference's `version-id` segment "may not include".
- **AC-3.1 `Tags`.** The probe above confirms it. The CloudFormation reference for `AWS::SecretsManager::Secret` `Tags`
  allows `:` in a key. It also states that "Stack-level tags ... are also attached to the secret", which here are the
  same key and value.
- **The execution role resolves the reference.** The CLI deploys with
  `roleArn: options.roleArn ?? options.stack.cloudFormationExecutionRoleArn`. The probe artifact's value is
  `cdk-hnb659fds-cfn-exec-role-<account>-<region>`. The CloudFormation page "CloudFormation service role" says: "If you
  specify a service role, CloudFormation uses that role's credentials", and that CloudFormation "always uses that role
  for all operations that are performed on that stack". The bootstrap's `DeploymentActionRole` grants no
  `secretsmanager:` action at all.
- **Other statements.** The botocore `PutSecretValue` documentation confirms `AWSPREVIOUS` after a rotation. The
  Security Hub controls page confirms SecretsManager.1, .3 and .4: rotation enabled, unused for 90 days, and rotated
  within 90 days.

Not a finding, and outside the delta: the "Best practices" section of the dynamic-references page prefers versionless
references with automatic rotation. The design's versioned reference rests on the same page's statement that
"CloudFormation retrieves the secret value only during resource creation or updates that modify the resource". Also, a
GitHub token has no Secrets Manager rotation (Residuals).

## Findings

### C1 — The bootstrap residual overstates what `cdk bootstrap` replaces
Severity: C
Location: requirements.md § Residuals, first bullet; design.md § Residuals, first bullet
Defect: the bootstrap `update` in CLI 2.1152.0 compares the template variant before the version. If the deployed
  template's `BootstrapVariant` differs from the CLI's, it ends as a no-op with the message "Bootstrap stack already
  exists, containing '<variant>'. Not overwriting it". So the CLI replaces a custom template only when that template
  keeps the default variant.
Proposed-edit: in both, replace "`cdk bootstrap` replaces a custom bootstrap template at or below the CLI's version"
  with "`cdk bootstrap` replaces a custom bootstrap template that keeps the default `BootstrapVariant` and is at or
  below the CLI's version".
Source: `node_modules/aws-cdk/lib/index.js`, bootstrap stack `update`: the `currentVariant !== newVariant` branch
  returns `noOp: true` before the `newVersion < currentVersion` branch.

### D1 — D0.3 still names "the deploying caller"
Severity: D
Location: design.md § D0 item 3
Defect: D0.3 renders the Permissions sentence as the deploying caller "must have permission to call GetSecretValue".
  Security Considerations and D5 item 2 now name the bootstrap's execution role. The page itself says "you must have
  permission".
Proposed-edit: replace "the deploying caller "must have permission to call GetSecretValue"" with "the principal
  CloudFormation deploys as (with the default bootstrap, its execution role) "must have permission to call
  GetSecretValue"".

Sources (read 2026-12-27):
https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/dynamic-references-secretsmanager.html;
https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-iam-servicerole.html;
https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-secretsmanager-secret.html;
https://docs.aws.amazon.com/securityhub/latest/userguide/secretsmanager-controls.html.

CLEAN (0 A, 0 B)

Verdict: READY (A+B = 0)
