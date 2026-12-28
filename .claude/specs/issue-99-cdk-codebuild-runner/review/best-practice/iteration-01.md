# Best-practice review, iteration 01

No AWS documentation MCP server is installed in this session. I read the official web documentation on 2026-12-27 and
introspected the installed bindings (aws-cdk-lib 2.279.0, read-only) and CDK CLI 2.1152.0. The sources confirm
D0.1 to D0.5, D0.7, D0.9 and DL-006's self-referential extra. The documentation contradicts one statement only, the
one in C1. The dev account has no GitHub source credential, no CodeBuild project and no `CDKToolkit` stack yet
(read-only `list-source-credentials`, `list-projects`, `describe-stacks`), so the default bootstrap and the one
credential conflict with nothing that already exists.

### B1 — Termination protection blocks the deploy command after a failed first create
Severity: B
Location: requirements.md § AC-2.2; design.md § D3 (`termination_protection=True`), § Operability "Change and rollback"
Defect: CLI 2.1152.0 turns termination protection on for a new stack after it creates the CREATE change set and before
  it executes it. A first create that fails therefore leaves the stack in ROLLBACK_COMPLETE with protection on. The
  next `cdk deploy` must delete that stack before it can re-create it, and CloudFormation refuses to delete a protected
  stack. From then on, every `python -m cdk.deploy deploy` fails at that entry's `token-stack` or `runner-stack` step.
Material-because: wrong-behaviour. Only a by-hand `update-termination-protection` can recover the entry, and that is a
  manual AWS change the ask excludes ("All changes happen through CDK"). Operability says only that a failed create
  is rolled back.
Proposed-edit: delete "termination protection," from AC-2.2, "`termination_protection=True`" from D3, "termination
  protection" from the AC-2.2 example of Correctness Properties, and "(termination protection)" from Operability.
  `deploy` rebuilds every resource of both stacks from the accounts file and the token file. If the conductor keeps
  the protection instead, Operability must state the by-hand recovery.
Source: CLI `node_modules/aws-cdk/lib/index.js`, the function `changeSetDeployment`: `createChangeSet`, then
  `updateTerminationProtection`, then `checkAndExecuteChangeSet`. In the same file, the `isCreationFailure` branch
  ("Found existing stack ... that had previously failed creation. Deleting it before attempting to re-create it.")
  calls `deleteStack`. CloudFormation User Guide, "Protect CloudFormation stacks from being deleted": "If a user attempts
  to delete a stack with termination protection enabled, the deletion fails and the stack, including its status,
  remains unchanged" (https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-protect-stacks.html).

### B2 — The stack tag puts `Tags` on the secret, so the AC-3.1 test fails
Severity: B
Location: design.md § Correctness Properties AC-3.1 ("its properties exactly `Name` and `Description`"); § D3
  (`Tags.of(scope=stack).add`)
Defect: `Tags.add` "Add[s] tags to the node of a construct and all its the taggable children", and `CfnSecret`
  implements `aws-cdk-lib.ITaggable`. The synthesized secret therefore carries `Tags` with `sff:component`. The AC-3.1
  example as written cannot pass against D3 and D4 as written.
Material-because: as specified, the AC-3.1 test cannot pass while AC-2.2 holds, so the spec contradicts itself.
Proposed-edit: in the AC-3.1 example, replace "its properties exactly `Name` and `Description`" with "its properties
  exactly `Name`, `Description` and `Tags`, the tags exactly `sff:component` = `codebuild-runner`".
Source: the aws-cdk-lib 2.279.0 jsii manifest (`.jsii.gz` in the installed package): the docs of `Tags.add`, and the
  interfaces of `aws_secretsmanager.CfnSecret`, `aws_iam.CfnRole`, `aws_logs.CfnLogGroup` and
  `aws_codebuild.CfnProject` (all `ITaggable`; `CfnSourceCredential` is not).

### C1 — The tests' in-process `App()` adds no `AWS::CDK::Metadata`
Severity: C
Location: design.md § D1 (the `cdk.json` paragraph, last sentence)
Defect: aws-cdk-lib 2.279.0 sets `_versionReportingEnabled` from `analyticsReporting` or the context
  `aws:cdk:version-reporting` (`core/lib/stack.js`). Only the CLI sets that context (`contextFromSettings`, CLI
  2.1152.0), and `App()` sets it only when given `analyticsReporting` or `runtimeInfo` (`core/lib/app.js`). The tests'
  `App()` sets neither, so their templates hold no metadata resource.
Proposed-edit: replace "the in-process `App()` of the tests still adds one, which the template tests set aside" with
  "the tests' in-process `App()` adds none either". The "besides `AWS::CDK::Metadata`" clauses (AC-3.1 example, D5,
  UB-4) do no harm and may stay.

### C2 — The bootstrap's execution role resolves the dynamic reference, not the operator
Severity: C
Location: design.md § Security Considerations "The token"; § Residuals, first bullet
Defect: with the default bootstrap, CloudFormation deploys as the execution role ("the deployment role assumed by AWS
  CloudFormation during deployment of your stacks"). The `{{resolve:secretsmanager:...}}` in `Token` is therefore read
  with that role's permissions ("you must have permission to call GetSecretValue for the secret"), so D0.3's
  "deploying caller" is that role.
Proposed-edit: in Security Considerations, replace "CloudFormation resolves the reference as the deploying principal"
  with "CloudFormation resolves the reference as the bootstrap's execution role". In the first Residuals bullet,
  append "; such a policy must keep `secretsmanager:GetSecretValue` on `sff/codebuild/github-token`".
Source: CDK CLI reference, `cdk bootstrap` `--cloudformation-execution-policies`
  (https://docs.aws.amazon.com/cdk/v2/guide/ref-cli-cmd-bootstrap.html); CloudFormation, "Get a secret or secret value
  from Secrets Manager", Permissions
  (https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/dynamic-references-secretsmanager.html).

### C3 — Residual: the jsii kernel leaves its temp directory behind on the operator's host
Severity: C
Location: design.md § Testing Strategy, "Runtime"
Defect: observed 2026-12-27 on the Windows host (Node.js 26.14.0, jsii 1.145.0). A Python process that loads `aws_cdk`
  exits 0, but at exit it prints `Error: ENOTEMPTY, Directory not empty: '...jsii-kernel-<id>'` and leaves that
  directory in the OS temp. Each local `test/cdk` worker and each `python -m cdk.app` run will add one.
Proposed-edit: none in this change. Add one findings-ledger row; the scoped temp and `scripts/reap_agent_temp.py`
  collect the directory.

The sources confirm the following without contradiction:
- the versioned dynamic reference and CloudFormation's re-read only on a modified resource (dynamic-references page,
  Considerations);
- the empty `CfnSecret` (AWS::SecretsManager::Secret, `SecretString`);
- `Token` "No interruption" and `ServerType` "Replacement", and the GitHub example's `DependsOn: MySourceCreds`
  (AWS::CodeBuild::SourceCredential);
- `WORKFLOW_NAME` "Works with `WORKFLOW_JOB_QUEUED` events only", with `ACTOR_ACCOUNT_ID` unrestricted (WebhookFilter);
- no workflow-name condition on the L2 `FilterGroup`, and the L2 rendering `Triggers.FilterGroups`, which the override
  replaces (`aws-codebuild/lib/source.js`);
- `--exclusively` and `--require-approval never` (`cdk deploy --help`);
- `AdministratorAccess` as the bootstrap default;
- Node.js 22.x or later (CDK prerequisites), and Node.js 22.23.5 on the Ubuntu 24.04 image 20261129.29.1;
- self-referential extras (pip, Requirement Specifiers);
- the AC-8.4 token permissions (CodeBuild, "GitHub and GitHub Enterprise Server access token");
- `standard:7.0` still listed (CodeBuild EC2 compute images);
- the dev account's Linux/Small quota (L-9D07B6EF) of 300, at least 4.

Verdict: NOT-READY (A+B = 2: 0 A, 2 B)
