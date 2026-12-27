# Requirements — issue #99: the CodeBuild runner of plan §11, through CDK only

Tier: M. Kind: FEATURE. Scope: a new top-level package `cdk/` (the CDK app, its deploy command, a token store and a
read-only verifier), a root `cdk.json`, tests under `test/cdk/` and `test/e2e/`, and `test/test_e2e_layout.py`, the
`cdk` extra in `pyproject.toml`, `test/test_layout.py`, `.claude/rules/file-organization.md`,
`docs/forLLMConsumption.md`, a new `docs/aws-runner.md`, a dated note in plan §11, and a credentials template with its
`credentials/README.md` row. Decisions: `decisions/decision-log.md` DL-001 to DL-011.

## User Prompts

The operator's ruling on the AWS route (verbatim, #99, 2026-12-21, `prompts.md`):

> We CANNOT use github as an identity provider. This will cause issues with the security scanning on these AWS
> accounts. The project "AWSBedrockGateway" already has a mechanism in place to run CI on CodeBuild and also how to
> access AWS resources such as Bedrock. Investigate how we can do this.

The account (verbatim, #99 comment of 2026-12-26 10:28), answering "Issue 99 needs an AWS CodeBuild runner whose
service role can call Bedrock, with no GitHub identity provider. You create it in the AWS console. Which AWS account
should host it?":

> We should set this up properly. I have added a file aws_accounts.json in the "config" file with an entry for a dev
> account. This account and CLI profile should be used to run the CodeBuild pieces. What configurations do we need to
> make, so that the github-hosted CI uses the CodeBuild infrastructure on this account? Include the JSON file with the
> account data in the repo.

The answer that started this spec (verbatim, #99 comment 8123716714, 2026-12-27):

> "Shall I create the runner role and the webhook filter group with the dev profile?" - yes, but make sure that this
> is done using CDK. Generally, we do not want to make manual changes to AWS infrastructure (this is one of the rules
> in our framework). All changes happen through CDK, so that if we decide later on add additional accounts to
> aws_accounts.json, then this will only be one single addition to this file and not a bunch of follow-up
> configurations.

## Introduction

Plan §11 (`docs/reports/fleet-implementation-plan-2026-12-20.md`) builds a CodeBuild runner project whose service role
calls Bedrock by hand, in its operator steps 6 to 8. After this change `python -m cdk.deploy deploy` builds it for
every entry of `config/aws_accounts.json`: an empty token secret in its own stack, then a runner stack with the GitHub
source credential, the service role with plan §11's trust and Bedrock permissions, the log group, the runner project
and its one webhook filter group. The one manual act left is the GitHub token, which only the operator can create:
they put it in the token file, and the command writes it into the account's secret, whose version the credential
references. Adding an account is one entry in the file and the same command, once its region meets plan §11 step 1
(`docs/aws-runner.md`). A read-only verifier checks the deployed result. It is the deploy's last step and the
end-to-end check.

## Glossary

- **Accounts file** — `config/aws_accounts.json`; its `accounts` object maps an entry name to `account_id`, `profile`
  and `region` (its `description` is read by nothing).
- **Entry `<env>`** — one key of `accounts` with its fields; `<env>` is the key.
- **Token file** — `credentials/codebuild-github-token.txt`, gitignored by the existing `credentials/*` rule.
- **Token secret** — the Secrets Manager secret `sff/codebuild/github-token` in an entry's account and region.
- **Version id** — the id of the token secret's version that carries the staging label `AWSCURRENT`.
- **Version context key** — the CDK context key `sff:github-token-version-id:<env>`.
- **Token stack, runner stack** — `SffRunnerToken-<env>`, `SffRunner-<env>`.
- **The filter group** — `EVENT` `WORKFLOW_JOB_QUEUED`, `ACTOR_ACCOUNT_ID` `^35574067$`, `WORKFLOW_NAME`
  `^client-contract$`, in that order (plan §11 "Who gets a runner" item 1).
- **Deploy command** — `python -m cdk.deploy {synth,diff,deploy,verify} [--env ENV ...]`.

## Requirements

### Requirement 1 — the accounts file is validated before it becomes names (DL-004)

As the operator, I want a malformed entry refused before anything is synthesized or deployed, so that no physical name
or stack environment is built from it.

- **AC-1.1** WHEN every entry of the accounts file is valid, THE loader `cdk/accounts.py` SHALL return one entry per
  key of `accounts`, in file order, with its name, account id, profile and region.
- **AC-1.2** IF the file is missing or not JSON, or its `accounts` is absent, not an object or empty, or a name occurs
  twice in it, THEN THE loader SHALL raise an error naming the file and the defect.
- **AC-1.3** IF an entry's name does not match `^[a-z][a-z0-9-]{0,15}$` in full, its `account_id` is not a string
  matching `^[0-9]{12}$` in full, its `region` is not a string matching `^([a-z]+-)+[0-9]+$` in full, or its
  `profile` is not a string matching `^[A-Za-z0-9._-]{1,64}$` in full, THEN THE loader SHALL raise an error naming the
  entry and the field.
- **AC-1.4** IF two entries share an account id and a region, THEN THE loader SHALL raise an error naming both.

### Requirement 2 — every entry becomes the same stacks (DL-003)

As the operator, I want each entry's stacks built from the entry alone, so that adding an account is one entry.

- **AC-2.1** THE app `cdk/app.py` SHALL add the token stack for every entry, and SHALL add the runner stack of an
  entry only WHEN its version context key is set.
- **AC-2.2** THE app SHALL give both stacks the entry's account and region as their environment and the tag
  `sff:component` = `codebuild-runner` (DL-009).
- **AC-2.3** IF a version context key is set to anything but a non-empty string, THEN THE app SHALL raise an error
  naming the key.
- **AC-2.4** WHEN a second entry is appended to the accounts file and both entries' version context keys are set,
  THE app SHALL synthesize exactly two more stacks, that entry's, with no other file changed, and the first entry's
  templates SHALL stay as they were.

### Requirement 3 — the token stack holds an empty secret (DL-002)

- **AC-3.1** THE token stack SHALL hold one resource, an `AWS::SecretsManager::Secret` named
  `sff/codebuild/github-token` with a description and with neither `SecretString` nor `GenerateSecretString`.

### Requirement 4 — the runner stack is plan §11's runner (DL-002, DL-003)

As the operator, I want the credential, role, project and filter group made by CloudFormation, so that no console or
CLI step of plan §11 steps 6 to 8 remains.

- **AC-4.1** THE runner stack SHALL declare, under the construct id `GitHubSourceCredential`, a GitHub source
  credential (`ServerType` `GITHUB`, `AuthType` `PERSONAL_ACCESS_TOKEN`) whose `Token` is a Secrets Manager dynamic
  reference to the token secret with the version context key's value as its version id.
- **AC-4.2** THE runner stack SHALL declare the role `sff-codebuild-runner-role-<env>`, assumable only by
  `codebuild.amazonaws.com` under `StringEquals` `aws:SourceAccount` = the entry's account and `ArnLike`
  `aws:SourceArn` = `arn:aws:codebuild:<region>:<account>:project/sff-github-actions-runner-<env>`.
- **AC-4.3** THE role SHALL carry one inline policy holding plan §11's statements `InvokeAnthropicInferenceProfiles`,
  `InvokeAnthropicModelsThroughProfiles`, `DiscoverInferenceProfiles` and `FirstUseMarketplaceSubscription`, with the
  entry's region and account in place of `<region>` and `<account-id>`; across all the role's policies the actions
  SHALL be exactly theirs plus `logs:CreateLogGroup`, `logs:CreateLogStream` and `logs:PutLogEvents` on the project's
  log group, and none SHALL be a `secretsmanager:` action.
- **AC-4.4** THE runner stack SHALL declare the log group `/aws/codebuild/sff-github-actions-runner-<env>`, retention
  one year, removal policy DESTROY.
- **AC-4.5** THE runner stack SHALL declare the project `sff-github-actions-runner-<env>`: GitHub source
  `Bestehorn/SoftwareFactoryFramework` with a webhook and build-status reporting off, image
  `aws/codebuild/standard:7.0` on `BUILD_GENERAL1_SMALL`, privileged mode off, no buildspec, build timeout 120
  minutes, queued timeout 30 minutes, concurrent-build limit 4 (plan §11 step 7), no badge, no report-group
  permissions, CloudWatch logs to the log group, and the role as its service role.
- **AC-4.6** THE project's webhook SHALL hold exactly one filter group, the filter group.
- **AC-4.7** THE project SHALL depend on the source credential (`DependsOn`).
- **AC-4.8** THE runner stack SHALL output `RunnerProjectName` = `sff-github-actions-runner-<env>` and
  `RunnerLabelPrefix` = `codebuild-sff-github-actions-runner-<env>`.

### Requirement 5 — the token reaches the secret and nowhere else (DL-002)

As the operator, I want my token written to the account's secret only when it changed, so that the credential follows
a rotated token and the token appears in no log, message or command line.

- **AC-5.1** IF the token file is missing, empty, holds more than one line once surrounding whitespace is stripped,
  holds the template's placeholder, or holds a value not matching `^(github_pat_|ghp_)[A-Za-z0-9_]+$`, THEN THE token
  store `cdk/token_store.py` SHALL raise an error whose message and details name only the file's path and the reason.
- **AC-5.2** WHEN the token store runs for an entry, THE store SHALL check that `sts.get_caller_identity` through a
  boto3 session of the entry's profile and region names the entry's account, and IF it does not, THEN SHALL raise
  before any write.
- **AC-5.3** WHEN the token secret's current value equals the file's stripped token, THE store SHALL write nothing and
  return the version id; WHEN it differs or the secret has no value (`ResourceNotFoundException`), THE store SHALL call
  `put_secret_value` once and return the new version's id.
- **AC-5.4** THE token store and the deploy command SHALL never put the token or the secret's value into a log record,
  an exception's message or details, or a process's argv.

### Requirement 6 — one command deploys every entry

- **AC-6.1** WHEN `deploy` runs, THE deploy command SHALL, per selected entry in file order: check the caller identity;
  run `cdk bootstrap aws://<account>/<region>` (DL-005); deploy the token stack; run the token store; deploy the
  runner stack with the version context key set to the store's version id; run the verifier (DL-007).
- **AC-6.2** THE command SHALL deploy each stack with `--exclusively --require-approval never`, and SHALL pass every
  CDK CLI call `--app` running the current interpreter with `-m cdk.app`, and `--profile` with the entry's profile.
- **AC-6.3** WHEN `synth` or `diff` runs, THE command SHALL read the version id with `describe_secret`, never the
  secret's value, and pass it in the version context key; WHEN the secret does not exist or has no `AWSCURRENT`
  version, THE command SHALL name only the token stack and log that the runner stack waits for the token.
- **AC-6.4** WHEN `verify` runs, THE command SHALL run the verifier for every selected entry.
- **AC-6.5** THE command SHALL select every entry by default and the named ones with `--env`; IF `--env` names no
  entry, THEN THE command SHALL refuse before any step, naming the known entries.
- **AC-6.6** IF `synth`, `diff` or `deploy` runs and `shutil.which("cdk")` finds no CDK CLI, THEN THE command SHALL
  refuse before any step; THE command SHALL run the CLI from the repository root with a fixed argv, no shell and no
  environment variable set.
- **AC-6.7** IF a step fails for an entry, THEN THE command SHALL stop that entry, go on with the next, and exit
  non-zero naming every failed entry and its step.

### Requirement 7 — a read-only verifier is the end-to-end check (DL-007)

- **AC-7.1** THE verifier `cdk/verify.py` SHALL, per entry and through read-only calls, report a mismatch when the
  project is missing; its service role is not the entry's role; its concurrent-build limit, build timeout or queued
  timeout differ from AC-4.5; its webhook's filter groups are not exactly the filter group; its webhook has no `url`;
  `list_source_credentials` lists no `GITHUB` credential, more than one, or one whose `authType` is not
  `PERSONAL_ACCESS_TOKEN`; the role's trust does not hold AC-4.2's principal and conditions; or the log group is
  missing or its retention differs from AC-4.4.
- **AC-7.2** WHEN an entry has mismatches, THE verifier SHALL raise one error listing every one of them.
- **AC-7.3** THE verifier SHALL never put the webhook's `url`, `payloadUrl` or `secret` into a log record or an error.
- **AC-7.4** `test/e2e/e2e_runner_deployed.py` SHALL run the verifier for every entry against its account;
  `test/e2e/pytest.ini` (`python_files = e2e_*.py`) SHALL collect it for `python scripts/run_checks.py --group e2e`;
  and the default test configuration SHALL collect no test under `test/e2e/`.

### Requirement 8 — the repository knows the app

- **AC-8.1** `pyproject.toml` SHALL hold the extra `cdk` (aws-cdk-lib, constructs and boto3, each marked
  `python_version >= '3.10'`), and `dev` SHALL include `software-factory-framework[cdk]` (DL-006).
- **AC-8.2** `cdk.json` SHALL be `{"app": "python -m cdk.app", "output": "tmp/cdk.out", "versionReporting": false}`,
  so the CLI adds no `AWS::CDK::Metadata` resource and reports no version.
- **AC-8.3** `test/test_layout.py` `test_python_lives_only_in_src_test_and_scripts` SHALL allow `cdk/` and name it in
  its message; `.claude/rules/file-organization.md` rule 2 and `docs/forLLMConsumption.md` SHALL list `cdk/`, and the
  latter `cdk.json` and the deploy command too.
- **AC-8.4** `docs/aws-runner.md` SHALL state what the app creates per entry; the one-time token creation (a
  fine-grained token, resource owner Bestehorn, only this repository, Administration, Webhooks and Commit statuses
  read and write, Contents read, an expiry date; a classic token with `repo` if runner registration fails); the
  commands to deploy, add an account, rotate the token and verify; and what stays outside CDK (the token's value, the
  GitHub fork-approval setting).
- **AC-8.5** Plan §11 SHALL carry a dated note that its steps 6 to 8 are now this app, with the per-entry names.
- **AC-8.6** `credentials/codebuild-github-token.txt.template` SHALL hold the placeholder the token store refuses, and
  `credentials/README.md` SHALL gain the token file's row.

E2E: `test/e2e/e2e_runner_deployed.py`, the verifier for every entry against its live account, run by
`python scripts/run_checks.py --group e2e` on the operator's machine from merged main after `python -m cdk.deploy
deploy`, whose last step runs the same verifier; CI holds no AWS access (DL-007).

## Unchanged behaviour

- **UB-1** Shipped code (`src/hooks/`, `src/payload/`) SHALL CONTINUE TO be standard library only and SHALL import
  nothing from `cdk`, `aws_cdk`, `constructs` or `boto3`.
- **UB-2** No file under `.github/workflows/` SHALL change, and every job of `.github/workflows/ci.yml` SHALL CONTINUE
  TO run on `ubuntu-latest`.
- **UB-3** The Python under `cdk/` SHALL make no AWS write but `put_secret_value` on the token secret; every other
  AWS change SHALL CONTINUE TO go through CDK (`cdk bootstrap`, `cdk deploy`).
- **UB-4** No stack SHALL declare an identity provider, an IAM user or an access key.
- **UB-5** Every file `config/toolchain.json` lists SHALL CONTINUE TO match its release
  (`test/test_toolchain_integrity.py`).
- **UB-6** `config/aws_accounts.json` and `src/payload/src/aws_config.py` SHALL CONTINUE TO read as today (DL-004).

## Out of scope

Plan §11 steps 1 to 5, 9 and 10: the region and quota check, the data-retention choice, the security contact, the
fork approval, Bedrock's preparation, a budget and the issue note.

## Residuals

- A least-privilege bootstrap execution policy (DL-005), keeping `GetSecretValue` on the token secret; `cdk bootstrap`
  replaces a custom bootstrap template that keeps the default `BootstrapVariant` and is at or below the CLI's version.
- The token secret: no resource policy limits its readers; Security Hub SecretsManager.1, .3 and .4 flag it where
  enabled; a GitHub token has no automatic rotation, and no test tracks its expiry (X1 may add chess's reminder).
- `cdk/` is outside bandit (`scripts/run_checks.py` `BANDIT_PATHS`; the pre-commit hook's `files: ^src/`), mypy
  (`mypy src`) and the coverage gate (`scripts/run_tests.py` `COVERAGE_SOURCE`); setup-claude's `cdk-rules.md`,
  `cdk-deployment-only.md` and `aws-config.md` are not installed here, nor do `tech-stack.md` "Not shipped" and
  `dependencies.md` rule 2 name `cdk/` or its extra; the next promotion decides them (DL-004 for `aws-config.md`).
- Removing an account leaves its stacks deployed; no alarm or dispatch probe watches the runner (DL-007: X1's probe);
  the Linux/Small quota and fork approval are the operator's, the client-contract workflow and its label X1's.
