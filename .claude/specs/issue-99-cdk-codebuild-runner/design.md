# Design — issue #99: the CodeBuild runner of plan §11, through CDK only

Tier: M. Requirements: `requirements.md` (AC-1.1 to AC-8.6, UB-1 to UB-6). Decisions: `decisions/decision-log.md`
DL-001 to DL-012, cited by id below. Values come from plan §11 (`docs/reports/fleet-implementation-plan-2026-12-20.md`).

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

## Overview

Per entry `<env>` of `config/aws_accounts.json`, in the entry's account and region:

```
credentials/codebuild-github-token.txt --(token store: boto3 put_secret_value)--> secret sff/codebuild/github-token
                                                                                  (stack SffRunnerToken-<env>)
stack SffRunner-<env>   (cdk -c sff:github-token-version-id:<env>=<version id>)
  GitHubSourceCredential   Token = {{resolve:secretsmanager:sff/codebuild/github-token:...:<version id>}}
  role sff-codebuild-runner-role-<env>   trust: CodeBuild, this project, this account; inline Bedrock policy
  log group /aws/codebuild/sff-github-actions-runner-<env>
  project sff-github-actions-runner-<env>   DependsOn the credential; webhook: the one filter group
```

`python -m cdk.deploy deploy` runs, per entry: identity check, bootstrap, token stack, token store, runner stack,
verifier. A rotated token becomes a new secret version, a new version id and so a changed `Token` property, which is
what makes CloudFormation re-read the secret (D0.3); an unchanged token keeps the version id and the runner stack
deploys no change.

Patterns followed: chess `cdk/ci_fallback/runner_project_construct.py` (`CiRunnerProject`'s project properties,
`codebuild_runner_service_role`'s trust, `_workflow_name_filter_groups`' L1 override, `GitHubSourceCredentials` over
a `SecretValue`, no Secrets Manager read on the role); the gateway's `cdk/ci_runner_stack.py` (`CiRunnerStack`: one
stack per file, the `RunnerProjectName` and `RunnerLabelPrefix` outputs, `runner_label_prefix`) and its
`cdk/deploy.py` (`build_app_command` for `--app`, `shutil.which` for the CLI). Deviations: plan §11's inline statement
`RunnerProjectLogs` is not written, because the project's logging grant gives the role the same actions on the same
group (D0.6); every physical name carries `-<env>` (DL-003); the token reaches CodeBuild through CloudFormation, not
the console (DL-002).

## D0 Facts the design rests on (each read, not recalled)

1. **Empty secret.** CloudFormation `AWS::SecretsManager::Secret`: "If you omit both `GenerateSecretString` and
   `SecretString`, you create an empty secret". The CDK `Secret` L2's `generateSecretString` defaults to a generated
   value (CDK API reference `aws_secretsmanager.Secret`, v2.279.0), so only the L1 `CfnSecret` creates an empty one.
2. **Secrets Manager API.** `GetSecretValue` with neither `VersionId` nor `VersionStage` returns `AWSCURRENT`; its
   `ResourceNotFoundException` is "Secrets Manager can't find the resource that you asked for". `PutSecretValue`
   without `VersionStages` "automatically moves the staging label `AWSCURRENT` to this version", returns its
   `VersionId`, and the SDK generates the `ClientRequestToken`. `DescribeSecret` "does not include the encrypted secret
   value" and returns `VersionIdsToStages`; its `PrimaryRegion` pattern is `^([a-z]+-)+\d+$`, the loader's region shape.
3. **Dynamic references** (CloudFormation `dynamic-references-secretsmanager.html`): the pattern is
   `{{resolve:secretsmanager:secret-id:secret-string:json-key:version-stage:version-id}}`; "CloudFormation retrieves
   the secret value only during resource creation or updates that modify the resource containing the dynamic
   reference"; the principal CloudFormation deploys as (with the default bootstrap, its execution role) "must have
   permission to call GetSecretValue". aws-cdk-lib 2.279.0
   `SecretValue.secrets_manager(secret_id, *, json_field, version_id, version_stage)`: "If you rotate the value in the
   Secret, you must also change at least one property on the resource where you are using the secret" (the installed
   bindings; DL-002).
4. **Source credential.** `AWS::CodeBuild::SourceCredential`: `ServerType` "Update requires: Replacement", `Token` "No
   interruption"; its "Import source credentials for Github" example gives the project `DependsOn: MySourceCreds`. CDK
   `GitHubSourceCredentials`: "CodeBuild only allows a single credential for GitHub to be saved in a given AWS account
   in a given region - any attempt to add more than one will result in an error". CloudFormation's replacement
   "usually creates the replacement resource first ... and then deletes the old resource" ("Update behaviors of stack
   resources"), so a new logical id or server type would declare a second credential and its cleanup would delete the
   account's one credential.
5. **Filter groups.** CDK `FilterGroup` (API reference, v2.279.0) has `inEventOf` and `and*` conditions on actor
   account, base branch, base ref, branch, commit message, file path, head ref, repository name and tag, none on the
   workflow name; chess `CiRunnerProject` therefore overrides `Triggers.FilterGroups` through
   `CfnResource.add_property_override`. CodeBuild `Webhook.filterGroups`: "For a build to be triggered, at least one
   filter group ... must pass. For a filter group to pass, each of its filters must pass." `ACTOR_ACCOUNT_ID` matches
   the payload sender's numeric id; `WORKFLOW_NAME` works with `WORKFLOW_JOB_QUEUED` only (plan §11 "Who gets a
   runner" item 1).
6. **Log grants.** With a `log_group`, `codebuild.Project` grants its role `logs:CreateLogStream` and
   `logs:PutLogEvents` on the group, beside its default `logs:CreateLogGroup`, `logs:CreateLogStream` and
   `logs:PutLogEvents` on `/aws/codebuild/<project>` and its `:*` form (chess `runner_project_construct.py` module
   docstring; chess `test/ci_fallback/test_runner_project_synth.py` `_RECORDED_LOG_WRITE_ACTIONS`,
   `_RECORDED_RUNNER_LOG_GROUP_WRITE_ACTIONS`). Here the group is `/aws/codebuild/<project>`, so both grants name it
   and together equal plan §11's `RunnerProjectLogs`. `grant_report_group_permissions=False` drops the
   `codebuild:*Report*` statements (gateway `CiRunnerStack` docstring).
7. **CDK CLI and runtime.** `cdk deploy --exclusively`: "Only deploy requested stacks and don't include dependencies";
   `--require-approval never`: "Approval is not required"; `cdk bootstrap` takes `aws://<account-id>/<region>`, and
   "By default, stacks are deployed with full administrator permissions using the `AdministratorAccess` policy" (CDK
   CLI reference; DL-005). Every CDK app needs Node.js 22.x or later (CDK prerequisites); GitHub's Ubuntu 24.04 image
   behind `ubuntu-latest` ships a Node.js 22 release (actions/runner-images `Ubuntu2404-Readme.md`).
8. **The `--app` value.** The gateway's `cdk/deploy.py` `build_app_command` quotes `[sys.executable, "-m",
   "cdk.app"]` for the host shell, `subprocess.list2cmdline` where `os.name == "nt"` and `shlex.join` elsewhere,
   having replaced a hand-built `'"<exe>" -m cdk.app'` that was "correct only for cmd.exe"; chess passes the
   interpreter double-quoted. This repository's path holds a space.
9. **CodeBuild API.** `Project` carries `serviceRole`, `concurrentBuildLimit`, `timeoutInMinutes`,
   `queuedTimeoutInMinutes`, `logsConfig` and `webhook` (`filterGroups` of `{type, pattern, excludeMatchedPattern}`,
   `url`, `payloadUrl`, `secret`, `status`); `SourceCredentialsInfo` carries `serverType` and `authType`. The quota
   "Concurrently running builds for Linux/Small environment" is adjustable and low by default (CodeBuild quotas page).
10. **Imports.** `[tool.setuptools] packages = []` installs no package, so `cdk` is imported from the repository root:
    `python -m` adds the current directory to the start of `sys.path` (Python docs, "Command line and environment",
    `-m`), and the deploy command starts the CLI with that root as its working directory. Under
    `--import-mode=importlib` (pyproject `addopts`) a test directory's module is not importable by name
    (`test/forge/conftest.py` docstring), so `test/cdk/conftest.py` and `test/e2e/conftest.py` put the root there.

## D1 Layout and conventions

`cdk/` with `__init__.py`, one stack per file, absolute imports (`from cdk.settings import ...`), JSON field names as
constants, named arguments at every call site, `logging` (never `print`), `pathlib.Path`, and the repository's ruff
profile (`ruff.toml` extending `src/hooks/ruff.toml`: py39 syntax, though the package runs only on Python 3.10 or
later, DL-006). `scripts/run_checks.py` `LINT_PATHS` already names `cdk`. The shapes in D3 to D8 are shorthand:
their keys are `cdk/settings.py` constants, and every call names its arguments except the variadic
`FilterGroup.in_event_of` and `node.add_dependency`.

| Module | Holds | Imports beyond the standard library |
|---|---|---|
| `cdk/errors.py` | `RunnerAppError(Exception)` with `__init__(self, message, details=None)`; its subclasses `AccountsFileError`, `AppContextError`, `TokenFileError`, `AccountMismatchError`, `TokenStoreError`, `UnknownEntryError`, `CdkCliMissingError`, `DeployStepError`, `VerificationError` | none |
| `cdk/settings.py` | every name and value of D2 to D8: `TOKEN_SECRET_NAME`, `GITHUB_OWNER`, `GITHUB_REPO`, `FILTER_GROUP` (type and pattern pairs, in order), `BUILD_TIMEOUT_MINUTES`, `QUEUED_TIMEOUT_MINUTES`, `CONCURRENT_BUILD_LIMIT`, `LOG_RETENTION_DAYS`, `TAG_KEY`, `TAG_VALUE`, `RUNNER_POLICY_NAME`; `token_stack_id`, `runner_stack_id`, `context_key`, `project_name`, `role_name`, `log_group_name`, `label_prefix` (each of `env`), `project_arn`, `role_arn` (each of an entry) | none <!-- pragma: allowlist secret --> |
| `cdk/accounts.py` | `AccountEntry` (frozen dataclass: `name`, `account_id`, `profile`, `region`), `ACCOUNTS_FILE`, `load_accounts` | none |
| `cdk/token_stack.py` | `SffRunnerTokenStack` | `aws_cdk` |
| `cdk/runner_stack.py` | `SffRunnerStack` | `aws_cdk`, `constructs` |
| `cdk/app.py` | `read_token_versions`, `build_app`, `main` | `aws_cdk` |
| `cdk/token_store.py` | `TOKEN_FILE_NAME`, `TOKEN_PLACEHOLDER`, `find_token_file`, `read_token`, `store_token` | `botocore` |
| `cdk/verify.py` | `verify_entry` | `botocore` |
| `cdk/deploy.py` | `app_command`, `run`, `main` | `boto3`, `botocore` |

The modules that call AWS never import `aws_cdk`, so their tests start no jsii process. Each takes its session as an
argument (a boto3 `Session`, or a fake with `client(service_name=...)`); `run` also takes a session factory and a
process runner, the seams the tests replace.

A root `cdk.json`, `{"app": "python -m cdk.app", "output": "tmp/cdk.out", "versionReporting": false}`, gives every
CLI call its `output` and `versionReporting`; an agent runs only `python -m cdk.deploy`, using the venv's absolute
interpreter (`per-worktree-venv.md` rule 2), and the deploy command always passes `--app` (D7). `tmp/cdk.out` is under
the ignored `tmp/*`. `versionReporting` false is the CLI's `--no-version-reporting` ("Disable CLI telemetry and do not
include the `AWS::CDK::Metadata` resource", `cdk --help` of CLI 2.1152.0), so deployed templates carry no metadata
resource; the tests' in-process `App()` adds none either.

## D2 The accounts loader (AC-1.1 to AC-1.4; DL-004)

`load_accounts(*, path=ACCOUNTS_FILE) -> tuple[AccountEntry, ...]`, `ACCOUNTS_FILE` = `<root>/config/aws_accounts.json`:

1. Reads the file as UTF-8 JSON with an `object_pairs_hook` that keeps key order and records a key that occurs twice
   in `accounts`. Refuses a missing file, invalid JSON, a top level that is not an object, an `accounts` that is
   absent, not an object or empty, and a twice-occurring name (AC-1.2). Top-level keys other than `accounts` (the
   file's `_comment`) are ignored.
2. Per entry, in file order: the name full-matches `[a-z][a-z0-9-]{0,15}`; the value is an object; `account_id` is a
   `str` full-matching `[0-9]{12}`; `region` is a `str` full-matching `([a-z]+-)+[0-9]+` (D0.2); `profile` is a `str`
   full-matching `[A-Za-z0-9._-]{1,64}` (AC-1.3), so no character `cmd.exe` interprets reaches the CLI's argv
   (Security Considerations, "Process launch"). Other keys are ignored. Every pattern is applied with `re.fullmatch`.
3. Refuses two entries with the same `(account_id, region)`, naming both (AC-1.4): CodeBuild holds one GitHub
   credential per account and region (D0.4, DL-003).

Every refusal is an `AccountsFileError` whose message reads `<path>: entry '<env>': field '<field>': <reason>` (the
parts that apply) and whose `details` holds `path`, `entry` and `field`.

## D3 The app (AC-2.1 to AC-2.4)

- `read_token_versions(*, app, accounts) -> dict[str, str]`: per entry, `app.node.try_get_context(context_key(env))`;
  `None` leaves the entry out; a non-empty `str` is its version id; anything else raises `AppContextError` naming the
  key (AC-2.3).
- `build_app(*, accounts, token_versions, app=None) -> App`: on `app` (a new `App()` when `None`), per entry in order,
  `SffRunnerTokenStack` with id `token_stack_id(env)`, and `SffRunnerStack` with id `runner_stack_id(env)` only when
  `token_versions` holds the entry (AC-2.1). Both get `env=Environment(account=..., region=...)` of the entry and
  `Tags.of(scope=stack).add(key=TAG_KEY, value=TAG_VALUE)` (AC-2.2; no termination protection, DL-009).
- `main()`: `app = App()`; `accounts = load_accounts()`; `build_app(accounts=accounts,
  token_versions=read_token_versions(app=app, accounts=accounts), app=app)`; `app.synth()`. The context arrives from
  the CLI's `-c` (D7).

The runner stack names the secret by string, not through a construct, so the two stacks have no CDK dependency.
Nothing in `cdk/` names an entry: a second entry's stacks come from the file alone, and no entry's templates depend on
another's (AC-2.4).

## D4 The token stack (AC-3.1; DL-002)

`SffRunnerTokenStack(scope, construct_id, *, entry, **kwargs)` holds one `secretsmanager.CfnSecret` (id `GitHubToken`,
`name=TOKEN_SECRET_NAME`, a description saying that `python -m cdk.deploy deploy` writes its value) with no
`secret_string`, no `generate_secret_string`, no KMS key, no rotation and no resource policy (D0.1). The secret starts
with no version; the runner stack is synthesized only once the token store has written one (D3, D7).

## D5 The runner stack (AC-4.1 to AC-4.8; DL-002, DL-003)

`SffRunnerStack(scope, construct_id, *, entry, token_version_id, **kwargs)`:

1. **Credential** — `codebuild.GitHubSourceCredentials` with id `CREDENTIAL_CONSTRUCT_ID = "GitHubSourceCredential"`
   and `access_token=SecretValue.secrets_manager(secret_id=TOKEN_SECRET_NAME, version_id=token_version_id)`; the L2
   renders `ServerType` `GITHUB`, `AuthType` `PERSONAL_ACCESS_TOKEN` and the `Token` dynamic reference whose
   version-id field is `token_version_id` (D0.3). The construct id and server type never change (D0.4): the
   runner-stack test pins the credential's logical id as a recorded literal.
2. **Role** — `iam.Role` with id `ServiceRole`, `role_name=role_name(env)`,
   `assumed_by=iam.ServicePrincipal(service="codebuild.amazonaws.com", conditions={"StringEquals":
   {"aws:SourceAccount": <account>}, "ArnLike": {"aws:SourceArn": project_arn(entry)}})`, and
   `inline_policies={RUNNER_POLICY_NAME: iam.PolicyDocument(statements=[...])}`. `project_arn` is the literal
   `arn:aws:codebuild:<region>:<account>:project/<project name>`, not read from the project, because the project
   references the role (chess `codebuild_runner_service_role` docstring: the reverse is a cycle). The trust follows
   plan §11 "Trust policy" (`ArnLike` for the ARN; chess uses `StringEquals` for both). The statements are plan §11
   "Permissions policy"'s `InvokeAnthropicInferenceProfiles`, `InvokeAnthropicModelsThroughProfiles`,
   `DiscoverInferenceProfiles` and `FirstUseMarketplaceSubscription`, as `iam.PolicyStatement(sid=..., actions=...,
   resources=..., conditions=...)` with the plan's actions, resources and conditions and the entry's region and account
   for `<region>` and `<account-id>`. Nothing on Secrets Manager: CloudFormation resolves the token as the bootstrap's
   execution role and CodeBuild uses its stored credential itself (D0.3; plan §11 "The GitHub credential").
3. **Log group** — `logs.LogGroup` with id `BuildLogs`, `log_group_name=log_group_name(env)`,
   `retention=logs.RetentionDays.ONE_YEAR`, `removal_policy=RemovalPolicy.DESTROY`. It exists before the first build,
   so plan §11 step 8's retention step is gone.
4. **Project** — `codebuild.Project` with id `RunnerProject`, `project_name=project_name(env)`, `role=` the role,
   `source=codebuild.Source.git_hub(owner=GITHUB_OWNER, repo=GITHUB_REPO, webhook=True,
   webhook_filters=[codebuild.FilterGroup.in_event_of(codebuild.EventAction.WORKFLOW_JOB_QUEUED)],
   report_build_status=False)`, `environment=codebuild.BuildEnvironment(
   build_image=codebuild.LinuxBuildImage.STANDARD_7_0, compute_type=codebuild.ComputeType.SMALL, privileged=False)`,
   `timeout` `BUILD_TIMEOUT_MINUTES` (120), `queued_timeout` `QUEUED_TIMEOUT_MINUTES` (30),
   `concurrent_build_limit=CONCURRENT_BUILD_LIMIT` (4, plan §11 step 7), `grant_report_group_permissions=False`,
   `badge=False`,
   `logging=codebuild.LoggingOptions(cloud_watch=codebuild.CloudWatchLoggingOptions(log_group=` the group `))`, and no
   `build_spec`, which a runner build ignores (gateway `CiRunnerStack` docstring).
5. **Filter group** — `cast(codebuild.CfnProject, project.node.default_child).add_property_override(
   property_path="Triggers.FilterGroups", value=[[{"Type": t, "Pattern": p} for t, p in FILTER_GROUP]])`, replacing
   the event-only group the L2 renders (D0.5): one group, so a job matches only when all three filters hold.
6. **Dependency** — `project.node.add_dependency(credential)`: CDK adds none, and CodeBuild creates the webhook with the
   stored credential (D0.4).
7. **Outputs** — `CfnOutput` `RunnerProjectName` = `project_name(env)` and `RunnerLabelPrefix` = `label_prefix(env)`
   = `"codebuild-" + project_name(env)`; a workflow appends `-${{ github.run_id }}-${{ github.run_attempt }}`
   (gateway `runner_label_prefix`).

The stack's resource types: `AWS::CodeBuild::SourceCredential`, `AWS::IAM::Role`, `AWS::IAM::Policy` (the project's
grants to the role), `AWS::Logs::LogGroup`, `AWS::CodeBuild::Project`, and nothing else (UB-4).

## D6 The token store (AC-5.1 to AC-5.4; DL-002)

`TOKEN_FILE_NAME = Path("credentials/codebuild-github-token.txt")`, relative to a working tree.
`find_token_file(*, checkout) -> Path` returns `checkout / TOKEN_FILE_NAME` when it is a file; else the main working
tree's (the parent of `git rev-parse --path-format=absolute --git-common-dir` run in `checkout`), whether or not it
is a file, so AC-5.1's "missing" refusal names the file the operator saves (in the main working tree the two paths are
one); when git cannot run or exits non-zero, the checkout's own path (DL-011, DL-012; precedent
`test/forge/ephemeral.py` `find_test_credential`). `TOKEN_PLACEHOLDER` is a plain phrase that is not token-shaped;
`credentials/codebuild-github-token.txt.template` holds it as its one line (a test holds the two equal).

`read_token(*, path) -> str` reads UTF-8, strips surrounding whitespace and refuses, in this order: missing, empty,
more than one line, the placeholder, not full-matching `(github_pat_|ghp_)[A-Za-z0-9_]+`. Each refusal is a
`TokenFileError` with the message `<path>: <reason>` and `details={"path": ..., "reason": ...}`, raised `from None`
where the underlying exception could carry content; nothing of the file's content is in either (AC-5.1).

`store_token(*, session, entry, token_path) -> str` (no default, so nothing binds a live path at definition):

1. `token = read_token(path=token_path)`, before any AWS call.
2. `session.client(service_name="sts").get_caller_identity()` must name `entry.account_id`, else
   `AccountMismatchError` naming the entry, the profile and both account ids, before any Secrets Manager call (AC-5.2).
3. `get_secret_value(SecretId=TOKEN_SECRET_NAME)`: a `botocore.exceptions.ClientError` with code
   `ResourceNotFoundException` reads as "no value"; any other raises `TokenStoreError` naming the entry and the code.
4. A stored `SecretString` equal to `token` returns the response's `VersionId` and writes nothing; otherwise
   `put_secret_value(SecretId=TOKEN_SECRET_NAME, SecretString=token)` returns its `VersionId`, which now carries
   `AWSCURRENT` (D0.2; AC-5.3). A failing put raises `TokenStoreError` naming the entry and the code.

It logs one line, the entry and `stored` or `unchanged`, and never the token, the stored value or a response object
(AC-5.4). `deploy` builds the session as `boto3.session.Session(profile_name=entry.profile, region_name=entry.region)`,
so no environment variable selects the account (`no-environment-vars.md`).

## D7 The deploy command (AC-6.1 to AC-6.7)

`python -m cdk.deploy {synth,diff,deploy,verify} [--env ENV ...]` (argparse, `--env` repeatable). `main(argv=None)`
calls `run(*, command, env_names, accounts, session_factory, process_runner, cdk_executable, token_path) -> int` with
`load_accounts()`, `token_path=find_token_file(checkout=<root>)`, a factory building D6's session, a runner returning
`subprocess.run(args=argv, cwd=<root>, check=False).returncode`, and `shutil.which("cdk")`; it configures `logging` at
INFO and exits with `run`'s code.

**Before any step** (AC-6.5, AC-6.6): an `--env` naming no entry raises `UnknownEntryError` naming it and the known
entries; a `None` executable for `synth`, `diff` or `deploy` raises `CdkCliMissingError`. Each ends the command with
one logged line and exit 1.

**Every CDK argv** is `[<executable>, <verb>, <stack ids...>, "--app", app_command(), "--profile", entry.profile,
...]`. `app_command(*, os_name=os.name)` returns `subprocess.list2cmdline([sys.executable, "-m", "cdk.app"])` for
`"nt"` and `shlex.join(...)` of the same list otherwise (D0.8). The runner receives a list, never `shell=True` and no
`env=`: the CLI inherits the operator's environment, which the command does not change. A version id goes as `"-c"`,
`"<context_key(env)>=<id>"`. A version id that does not full-match `[A-Za-z0-9-]{32,64}` raises `AppContextError`
naming the key, which fails the entry at its step (the API gives `ClientRequestToken` no pattern; DL-010).

**`deploy`**, per selected entry in file order (AC-6.1, AC-6.2):

| Step | Action |
|---|---|
| `identity` | `get_caller_identity` through the entry's session names its account, else `AccountMismatchError` |
| `bootstrap` | `cdk bootstrap aws://<account>/<region>` with `--app` and `--profile` (the default bootstrap, DL-005) |
| `token-stack` | `cdk deploy SffRunnerToken-<env> --exclusively --require-approval never` with `--app` and `--profile` |
| `token-store` | `store_token(session=..., entry=..., token_path=token_path)` returns the version id |
| `runner-stack` | `cdk deploy SffRunner-<env> --exclusively --require-approval never` with `--app`, `--profile` and `-c` |
| `verify` | `verify_entry(session=..., entry=...)` |

A non-zero exit raises `DeployStepError` naming the step and the exit code. Any `RunnerAppError`, or a
`botocore.exceptions.BotoCoreError` or `ClientError` raised while building the entry's session or by a step's AWS
call, ends the entry at that step: the command logs `entry '<env>' failed at step '<step>'` (under `synth` and `diff`
the step is the verb) with the error's message (which never holds the token, D6), goes on with the next entry, and
after the last returns 1 when any entry failed, else 0 (AC-6.7). The CLI's own output goes to the console uncaptured.

**`synth` and `diff`**, per entry (AC-6.3): `describe_secret(SecretId=TOKEN_SECRET_NAME)`, the key of
`VersionIdsToStages` whose list holds `AWSCURRENT`; then `cdk <verb>` naming the token stack and, with a version id,
the runner stack and its `-c`. No version (no such key, or `ResourceNotFoundException` before the token stack exists)
names the token stack alone and logs that the runner stack waits for the token. `get_secret_value` is never called.
A token changed in the file but not yet stored shows no runner-stack difference; `deploy` stores it first.

**`verify`**, per entry (AC-6.4): `verify_entry`; a raised `VerificationError` fails the entry as above.

## D8 The verifier (AC-7.1 to AC-7.3)

`verify_entry(*, session, entry) -> None`, read-only calls only:

| Call | Expected |
|---|---|
| `codebuild.batch_get_projects(names=[project_name(env)])` | one project; `serviceRole` = `role_arn(entry)` (`arn:aws:iam::<account>:role/<role name>`); `concurrentBuildLimit`, `timeoutInMinutes`, `queuedTimeoutInMinutes` = the settings; `webhook.filterGroups` = `[FILTER_GROUP]`, each filter compared by `type`, `pattern` and `excludeMatchedPattern` (absent read as false); `webhook.url` present |
| `codebuild.list_source_credentials()` | exactly one `sourceCredentialsInfos` item with `serverType` `GITHUB`, and its `authType` `PERSONAL_ACCESS_TOKEN` |
| `iam.get_role(RoleName=role_name(env))` | `AssumeRolePolicyDocument` (a dict, or URL-decoded and parsed when a string) holds one statement: `Allow`, service principal `codebuild.amazonaws.com`, `sts:AssumeRole`, and AC-4.2's two conditions |
| `logs.describe_log_groups(logGroupNamePrefix=log_group_name(env))` | a group whose `logGroupName` equals it, with `retentionInDays` = `LOG_RETENTION_DAYS` |

Every check runs. Each deviation is one mismatch string naming the check, the expected and the found value, except the
webhook's `url`, `payloadUrl` and `secret`, which are read only for presence and appear nowhere (AC-7.3; plan §11 step
8: the URL carries a secret). A missing project is one mismatch and skips that project's other checks; a `ClientError`
is a mismatch named by its error code. Any mismatch raises one `VerificationError` naming the entry, with the list as
`details` and in the message (AC-7.2); success logs one line.

## D9 The end-to-end check (AC-7.4; DL-007)

- `test/e2e/pytest.ini`: `[pytest]` with its one key, `python_files = e2e_*.py`.
- `test/e2e/conftest.py` puts the repository root on `sys.path` (D0.10).
- `test/e2e/e2e_runner_deployed.py`: one test parametrized over `load_accounts()` (ids: entry names) calling
  `verify_entry(session=boto3.session.Session(profile_name=..., region_name=...), entry=...)`.
- `python scripts/run_checks.py --group e2e` runs `scripts/run_tests.py test/e2e -o addopts=` (`e2e_argv`), and pytest
  takes `test/e2e/pytest.ini`, the configuration nearest its argument, as it does for `test/forge`. The default run
  (`pyproject.toml` sets no `python_files`, so `test_*.py`) collects no `e2e_*.py` module.
- It runs on the operator's machine from merged main after `python -m cdk.deploy deploy`, whose last step is the same
  verifier; CI holds no AWS access.

## D10 Repository integration (AC-8.1 to AC-8.6)

- `pyproject.toml` `[project.optional-dependencies]`: `cdk = ["aws-cdk-lib>=2.279.0,<3; python_version >= '3.10'",
  "constructs>=10.5.0,<11; python_version >= '3.10'", "boto3>=1.35; python_version >= '3.10'"]`; `dev` gains
  `"software-factory-framework[cdk]"` (DL-006). `[tool.setuptools] packages = []` stays (D0.10).
- `test/test_layout.py` `test_python_lives_only_in_src_test_and_scripts`: `allowed` gains `"cdk/"`; the message reads
  "Python outside src/, test/, scripts/, cdk/ and .claude/hooks/".
- `.claude/rules/file-organization.md` rule 2 gains "`cdk/` — this repository's own AWS infrastructure (the CodeBuild
  runner app, `docs/aws-runner.md`); not shipped". `config/toolchain.json` does not list the file.
- `docs/forLLMConsumption.md`: "Layout" gains `cdk/` and `cdk.json`, and its `config/aws_accounts.json` entry names
  the app; "Invariants" adds `cdk/` to where Python lives; "Testing" gains `test/cdk/` (needs Python 3.10 or later
  and Node.js 22 or later, DL-006) and `test/e2e/`; "Common commands" gains `python -m cdk.deploy deploy`. It stays
  under its cap.
- `docs/aws-runner.md` (new): what the app creates per entry (D4, D5); prerequisites (the venv with `.[dev]`, Node.js
  22 or later, the CDK CLI on `PATH`, the entry's AWS CLI profile); the one-time token of AC-8.4, saved once in
  `credentials/codebuild-github-token.txt` of the operator's checkout, which a run in a linked worktree reads (DL-011);
  deploy (`python -m cdk.deploy deploy`), add an account (in the entry's
  region raise quota L-9D07B6EF to at least 4 and check that `aws codebuild list-source-credentials` lists no GITHUB
  entry, plan §11 "The GitHub credential"; then the entry in `config/aws_accounts.json` through a PR; after the merge
  `python -m cdk.deploy deploy --env <name>`), rotate (the new token in the file, then `deploy`, then delete the old
  token on GitHub), preview (`diff`), verify (`verify`, or `python scripts/run_checks.py --group e2e`); outside CDK: the
  token's value, the fork-approval setting (plan §11 "Who gets a runner" item 2) and the Linux/Small quota (plan §11
  step 1).
- Plan §11: a paragraph dated 2026-12-27 after "The account": steps 6 to 8, with step 8's log-group retention, are now
  `python -m cdk.deploy deploy` (`docs/aws-runner.md`), named `sff-codebuild-runner-role-<env>`,
  `sff-github-actions-runner-<env>` and `/aws/codebuild/sff-github-actions-runner-<env>`, with the label
  `codebuild-sff-github-actions-runner-<env>-${{ github.run_id }}-${{ github.run_attempt }}` (DL-003); the token goes
  from `credentials/codebuild-github-token.txt` into the secret `sff/codebuild/github-token`, not through the console.
- `credentials/codebuild-github-token.txt.template` (tracked through `!credentials/*.template`): `TOKEN_PLACEHOLDER`.
  `credentials/README.md`'s `| File | Used by | Content |` table gains the row for `codebuild-github-token.txt`: used
  by `python -m cdk.deploy deploy` (`cdk/token_store.py`), holding the runner credential's GitHub token
  (`docs/aws-runner.md`).

## Files

Created: `cdk/__init__.py`, `cdk/errors.py`, `cdk/settings.py`, `cdk/accounts.py`, `cdk/token_stack.py`,
`cdk/runner_stack.py`, `cdk/app.py`, `cdk/token_store.py`, `cdk/verify.py`, `cdk/deploy.py`, `cdk.json`;
`test/cdk/conftest.py`, `test/cdk/test_accounts.py`, `test/cdk/test_app.py`, `test/cdk/test_token_stack.py`,
`test/cdk/test_runner_stack.py`, `test/cdk/test_token_store.py`, `test/cdk/test_deploy.py`, `test/cdk/test_verify.py`,
`test/cdk/test_boundaries.py`, `test/test_e2e_layout.py`; `test/e2e/pytest.ini`, `test/e2e/conftest.py`,
`test/e2e/e2e_runner_deployed.py`; `docs/aws-runner.md`; `credentials/codebuild-github-token.txt.template`.

Edited: `pyproject.toml`, `test/test_layout.py`, `.claude/rules/file-organization.md`, `docs/forLLMConsumption.md`,
`docs/reports/fleet-implementation-plan-2026-12-20.md` (§11), `credentials/README.md`.

Not edited: `.github/workflows/`, `scripts/`, `src/`, `config/aws_accounts.json`, every file `config/toolchain.json`
lists.

## Testing Strategy

- **Unit and template tests** in `test/cdk/`, part of the default run: CI's `verify` job (`python scripts/run_checks.py
  --group tests`); locally `python scripts/run_tests.py test/cdk`. `test/cdk/conftest.py` puts the root on `sys.path`
  and holds a session fixture that writes a one-entry and a two-entry accounts file under `tmp_path_factory`, builds
  both apps with `build_app` and one fixed fake version id per entry, and returns, per app, its stacks and
  `aws_cdk.assertions.Template`s by stack id, so each worker synthesizes once.
- **Oracles.** Each test writes as a literal every value a criterion spells (the filter group, names, AC-4.5's values,
  the tag). It never uses a `cdk/settings.py` constant or helper.
- **Fakes.** `test_token_store`, `test_deploy` and `test_verify` use a fake session whose clients record every
  operation and answer canned responses or `ClientError`s, and a fake process runner recording argv and returning
  chosen exit codes; both append to one ordered journal. No network, no CLI, no jsii. Every test passes a token file
  under `tmp_path` (to `main` through a replaced `cdk.deploy.find_token_file`), and no test reads or writes the live
  token file; every fake `VersionId` is UUID-shaped.
- **Property-based** (Hypothesis) only where a criterion quantifies over inputs: AC-1.3 and AC-5.1 (Correctness
  Properties). The rest are example tests.
- **Layout.** `test/cdk/` holds no `__init__.py`. `test/test_layout.py` (edited) and `test/test_e2e_layout.py`, which
  collects `test/e2e` with `--collect-only` under the default configuration and under `test/e2e/pytest.ini` and reads
  the ini with `configparser` (AC-7.4's oracles), as `test/test_forge_suite_layout.py` does for `test/forge`.
- **Runtime.** `test/cdk/` needs Python 3.10 or later and Node.js 22 or later (D0.7, DL-006); CI's
  `actions/setup-python` `3.10` on `ubuntu-latest` provides both.
- **End-to-end.** D9: `test/e2e/e2e_runner_deployed.py` through `python scripts/run_checks.py --group e2e`, on the
  operator's machine from merged main after the deploy; CI holds no AWS access (DL-007).

## Correctness Properties

Example tests unless marked property; template checks read the `Template` the fixture built.

- **AC-1.1** two entries come back in file order. **AC-1.2** one example per defect, naming path and defect.
  **AC-1.3** property: a generated name, account id, region or profile is accepted exactly when it full-matches
  AC-1.3's pattern, written in the test, and a refusal names entry and field; examples for a trailing newline, a
  non-ASCII digit, `&`, `"` or a space in a profile, and a number as `account_id`, `region` or `profile`. **AC-1.4**
  same account and region refused naming both; same account in two regions accepted.
- **AC-2.1** with a version id both stacks, without it the token stack alone; one example goes from `App(context=...)`
  through `read_token_versions` into `build_app`. **AC-2.2** both stacks' account, region and tag. **AC-2.3**
  `read_token_versions` over `App(context=...)` refuses `""` and a number naming the key, and returns a string.
  **AC-2.4** the two-entry app holds the one-entry app's stacks plus two, and the first entry's `Template.to_json()` is
  equal in both.
- **AC-3.1** the token template's one resource, its properties exactly `Name`, `Description` and `Tags`, the tags
  exactly `sff:component` = `codebuild-runner`.
- **AC-4.1** `ServerType`, `AuthType`, and a `Token` reference naming the secret with the fixture's version id; the
  logical id equals the recorded literal. **AC-4.2** `RoleName` and the one trust statement. **AC-4.3** the inline
  policy equals plan §11's four statements, built in the test from the plan's JSON with the fixture's region and
  account; the actions over the role's policies and every `AWS::IAM::Policy` attached to it equal the expected set;
  every `logs:` statement names only the group's ARN and its `:*` form; no `secretsmanager:` action; the role has no
  `ManagedPolicyArns`. **AC-4.4 to AC-4.8** each property the criterion lists, plus no `BuildSpec` and no `codebuild:`
  action on the role (AC-4.5), `Triggers.FilterGroups` exactly the glossary's group, written in the test (AC-4.6),
  and the credential's logical id in the project's `DependsOn` (AC-4.7).
- **AC-5.1** one example per refusal, and the property that generated contents, drawn to occur in neither the path nor a
  reason, that are not token-shaped are refused and appear in neither message nor details; `find_token_file` over a real
  repository and a linked worktree under `tmp_path` (`git init`, `git worktree add`, as `test/test_forge_support.py`
  does): the own file is preferred, the main tree's is found from the linked worktree, with neither the main tree's path
  is returned from the linked worktree, and with `subprocess.run` (D6's git call) replaced so that it once returns exit
  code 128 and once raises `FileNotFoundError`, the checkout's own path is returned. **AC-5.2** another account's
  identity refuses with no Secrets Manager call recorded. **AC-5.3** an equal value gives no put and the get's id; a
  different value or `ResourceNotFoundException` one put and its id, the token file ending in a newline and the put's
  `SecretString` equal to the stripped token; another code `TokenStoreError` naming it. **AC-5.4** a token sentinel and
  a stored-`SecretString` sentinel; a full `deploy` once succeeding, and once each with `get_secret_value` answering
  `AccessDeniedException`, `put_secret_value` answering a `ClientError`, and the runner-stack CDK call exiting 1; with
  `caplog` at DEBUG neither sentinel is in any record or any recorded argv; the token appears only in the put's
  `SecretString`; the same failing get and put through `store_token` directly, under `pytest.raises`, give an error
  whose text and `details` hold neither sentinel.
- **AC-6.1** recorded operations and argv are the step table's sequence in the one journal, two entries in file
  order. **AC-6.2** every CDK argv starts with the executable and holds `--app app_command()` and `--profile`; deploys
  hold `--exclusively` and `--require-approval never`; `app_command` for `"nt"` and `"posix"`, with a
  `sys.executable` holding a space. **AC-6.3** with an `AWSCURRENT` version listed after an `AWSPREVIOUS` one, both
  stacks and `-c` with the current id; without one, or on `ResourceNotFoundException`, the token stack alone and the
  log line; no `get_secret_value`. **AC-6.4** the verifier per entry and no process. **AC-6.5** no `--env` selects
  all, `--env b` selects b, `--env b --env a` runs a then b; an unknown name, alone or in `--env a --env x`, is
  refused with nothing recorded. **AC-6.6** under `synth`, `diff` and `deploy`, no executable is refused with nothing
  recorded; the default runner, `subprocess.run` replaced, gets a list, the root as `cwd`, neither `shell` nor `env`;
  under `synth`, a 36-character version id holding `&` fails the entry before any process starts;
  `main(argv=["verify"])`, with `cdk.deploy.load_accounts`, `cdk.deploy.find_token_file` (returning a path under
  `tmp_path`), `subprocess.run`, `shutil.which` and
  `boto3.session.Session` replaced, gives the factory each entry's profile and region; `os.environ` is equal before
  and after and at each fake process call. **AC-6.7** a failed bootstrap of the first of two
  entries stops it, the second runs every step, the command returns 1 and logs entry and step; with three entries,
  `AccountMismatchError` at `identity` for the 1st and `VerificationError` at `verify` for the 2nd: the 3rd runs every
  step, `run` returns 1, and the log names both failed entries and their steps.
- **AC-7.1** a matching fake account passes, and each single deviation yields exactly its mismatch. **AC-7.2** three
  deviations, one error listing three. **AC-7.3** sentinel `url`, `payloadUrl` and `secret` in a fake whose webhook
  also holds a wrong filter group; the raised error's text and `details` and every `caplog` record at DEBUG hold none
  of them. **AC-7.4** the layout test: the default collection exits `NO_TESTS_COLLECTED` with no collection errors,
  the ini collection exits 0 with one id per entry, and the ini holds exactly `[pytest]` and its one key
  `python_files`; the module itself through `--group e2e` after the deploy.
- **AC-8.1** CI's `verify` job installs `.[dev]` and `test/cdk/` imports `aws_cdk`, `constructs` and `boto3`; the
  markers and the self-reference by the verifier. **AC-8.2** `cdk.json` parses to exactly its three keys and values.
  **AC-8.3** `test/test_layout.py` passes with `cdk/` tracked; the rule and map lines by inspection. **AC-8.4,
  AC-8.5** inspection against the criterion; `test/test_layout.py`
  `test_every_framework_path_named_in_a_live_file_exists` resolves the framework paths `docs/aws-runner.md` names.
  **AC-8.6** the template's line equals `TOKEN_PLACEHOLDER` and `read_token` refuses it; the README row by the
  verifier.
- **UB-1** an `ast` walk finds no import of `cdk`, `aws_cdk`, `constructs` or `boto3` under `src/hooks/` or
  `src/payload/`. **UB-2** every `runs-on:` of `ci.yml` is `ubuntu-latest`; the diff touches no workflow (verifier).
  **UB-3** every AWS operation the deploy tests record is a read named in D6 to D8 or `put_secret_value` on
  `sff/codebuild/github-token`. **UB-4** each stack's resource types are exactly D4's and D5's. **UB-5**
  `test/test_toolchain_integrity.py`. **UB-6** the diff names neither file (verifier).

## Security Considerations

- **The token** lives in the gitignored token file, the token secret and CodeBuild's stored credential. The store
  reads, compares and writes it through boto3, so it is never in argv, a log record or an error (AC-5.4); a refusal
  names the path and a reason only (AC-5.1); the tracked template holds a placeholder. CloudFormation resolves the
  reference as the bootstrap's execution role (D0.3); templates and the cloud assembly hold the reference, and the
  version id in it is not secret. Every account principal allowed `secretsmanager:GetSecretValue` on the secret can
  read the token, and after a rotation the replaced token stays readable as `AWSPREVIOUS`; the rotation in
  `docs/aws-runner.md` therefore ends with deleting the old token on GitHub.
- **The role** is trusted by CodeBuild for this project of this account only (plan §11 "Trust policy"). It may invoke
  Anthropic models only through the region's inference profiles, discover profiles, take the first-use Marketplace
  subscription when Bedrock calls, and write its own log group; nothing on Secrets Manager, IAM or CodeBuild (AC-4.3).
  Every job on the runner holds it (plan §11 "The route"), which is why the filter group admits only the owner's
  `client-contract` jobs; the fork-approval setting, the other half of that boundary, stays the operator's.
- **The wrong account.** `deploy` and the token store each check the caller identity before any write (AC-5.2,
  AC-6.1), and the loader refuses two entries sharing an account and region (AC-1.4).
- **The webhook's** URL and secret are never printed or logged (AC-7.3).
- **Process launch.** A fixed argv, no shell, no environment change (AC-6.6). The argv's values are constants, the
  pattern-checked name, account, region and profile, the version id Secrets Manager returned, pattern-checked as in
  D7, and `sys.executable`.
  On Windows the npm-installed CLI is a command script that `cmd.exe` parses (the gateway's `cdk/deploy.py` resolves
  it with `shutil.which` because a bare `cdk` fails with `WinError 2`), which is why the profile's pattern admits no
  character `cmd.exe` interprets; the accounts file is still trusted as code is: tracked, and changed through
  reviewed PRs.
- **Bootstrap** uses the default execution role with `AdministratorAccess` (D0.7, DL-005; Residuals). No identity
  provider, IAM user or access key exists anywhere (UB-4). bandit, mypy and the coverage gate omit `cdk/` (Residuals).

## Operability

- **Deploy.** From merged main, in the venv, with Node.js 22 or later, the CDK CLI and the entry's profile on the
  machine: once the operator has saved the token once in `credentials/codebuild-github-token.txt` of their checkout
  (the one manual act; a run in a linked worktree reads that file, DL-011), the run executes
  `python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy` and then
  `python scripts/run_checks.py --group e2e`. The run never opens the token file and learns of a missing or
  placeholder token only from the command's refusal, which names the path and a reason (AC-5.1). A first deploy
  creates the bootstrap stack, the token stack, the token's first version and the runner stack (CodeBuild creates the
  webhook with the credential), and ends in the verifier. It precedes X1's workflow: a job queued before the webhook
  existed never gets a build (plan §11 step 7).
- **Logs.** One line per step per entry and one per failure naming the entry and step; the CLI's own output streams to
  the console; nothing logs the token or the webhook's URL. The verifier proves the configuration, not dispatch. A job
  waiting for a runner (expired token, filter miss, refusal at the concurrency limit) is diagnosed from the webhook's
  delivery log through the wrapper (plan §11 "Not verified").
- **Change and rollback.** CloudFormation rolls back a failed create or update (`cdk deploy`'s default `--rollback`);
  a change is reverted by deploying the earlier commit; a rotated token is the same `deploy`. A stack whose first
  create rolled back is deleted and re-created by the next `deploy` (the CDK CLI deletes a stack whose creation
  failed). Neither stack is termination-protected (DL-009): removing the runner stack (`cdk destroy`) deletes the
  account's GitHub credential and the webhook; removing the token stack deletes the secret.
- **A new account.** In the entry's region, raise quota L-9D07B6EF to at least 4 and check that
  `aws codebuild list-source-credentials` lists no GITHUB entry (plan §11 "The GitHub credential"); then the entry in
  `config/aws_accounts.json` through a PR; after the merge, `python -m cdk.deploy deploy --env <name>`.
- **CI** synthesizes the stacks in the default run; it never deploys and holds no AWS access.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 to AC-1.4 | `cdk/accounts.py` (D2) | `test/cdk/test_accounts.py` |
| AC-2.1 to AC-2.4 | `cdk/app.py` (D3) | `test/cdk/test_app.py` |
| AC-3.1 | `cdk/token_stack.py` (D4) | `test/cdk/test_token_stack.py` |
| AC-4.1 to AC-4.8 | `cdk/runner_stack.py` (D5) | `test/cdk/test_runner_stack.py` |
| AC-5.1 to AC-5.3 | `cdk/token_store.py` (D6) | `test/cdk/test_token_store.py` |
| AC-5.4 | D6, D7 | `test/cdk/test_token_store.py`, `test/cdk/test_deploy.py` |
| AC-6.1 to AC-6.7 | `cdk/deploy.py` (D7) | `test/cdk/test_deploy.py` |
| AC-7.1 to AC-7.3 | `cdk/verify.py` (D8) | `test/cdk/test_verify.py` |
| AC-7.4 | `test/e2e/` (D9) | `test/test_e2e_layout.py`; `run_checks.py --group e2e` |
| AC-8.1 | `pyproject.toml` (D10) | CI `verify` job; verifier |
| AC-8.2 | `cdk.json` (D1) | `test/cdk/test_app.py` |
| AC-8.3 | layout test, rule, map (D10) | `test/test_layout.py`; verifier |
| AC-8.4, AC-8.5 | `docs/aws-runner.md`, plan §11 (D10) | verifier; `test/test_layout.py` |
| AC-8.6 | credentials template (D6, D10) | `test/cdk/test_token_store.py`; verifier |
| UB-1, UB-2 | shipped code, workflows | `test/cdk/test_boundaries.py`; verifier |
| UB-3 | D6 to D8 | `test/cdk/test_deploy.py` |
| UB-4 | D4, D5 | `test/cdk/test_token_stack.py`, `test/cdk/test_runner_stack.py` |
| UB-5 | toolchain | `test/test_toolchain_integrity.py` |
| UB-6 | accounts file, product module | verifier |

E2E: `test/e2e/e2e_runner_deployed.py` through `python scripts/run_checks.py --group e2e`, on the operator's machine
from merged main after `python -m cdk.deploy deploy` (DL-007).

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
