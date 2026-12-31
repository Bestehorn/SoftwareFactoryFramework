# The CodeBuild runner and its CDK app

The client-contract CI job calls Amazon Bedrock from a CodeBuild runner project whose service role holds the Bedrock
permissions (plan `docs/reports/fleet-implementation-plan-2026-12-20.md` §11). The CDK app in `cdk/` builds that runner
in every entry of `config/aws_accounts.json`, and `python -m cdk.deploy` deploys and checks it. Every AWS change goes
through CDK, so adding an account is one entry in the file and one command. The job is
`.github/workflows/client-contract.yml`: it runs `test/client_contract/runner_probe.py`, then the suite
`test/client_contract/` (`docs/forLLMConsumption.md`).

No identity provider, IAM user or access key exists anywhere: a build receives the service role from CodeBuild. CI
synthesizes the stacks in its default test run (`test/cdk/`) and never deploys. It holds no AWS access, so the deploy
and the end-to-end check run on the operator's machine.

Every name and value the app uses is in `cdk/settings.py`. The design and its decisions are in
`.claude/specs/issue-99-cdk-codebuild-runner/`.

## What the app creates

For each entry `<env>` (the entry's key, such as `dev`), the app creates two CloudFormation stacks in the entry's
account and region. Both carry the tag `sff:component` = `codebuild-runner`.

**The token stack `SffRunnerToken-<env>`** (`cdk/token_stack.py`) holds one Secrets Manager secret,
`sff/codebuild/github-token`, which it creates empty. The deploy command writes the GitHub token into it.

**The runner stack `SffRunner-<env>`** (`cdk/runner_stack.py`) is synthesized only after the secret holds a value. It
holds:

- The GitHub source credential, which becomes the region's default credential for GitHub (a personal access token).
  CloudFormation reads its token from the secret, at the version the deploy command stored. CodeBuild then uses the
  credential itself, so the role needs no access to it.
- The service role `sff-codebuild-runner-role-<env>`. Only `codebuild.amazonaws.com` may assume it, and only for the
  project `sff-github-actions-runner-<env>` of this account. Its one inline policy, `sff-codebuild-runner-permissions`,
  holds plan §11's four statements:
  - Anthropic models, only through the region's inference profiles
  - inference profile discovery
  - the first-use Marketplace subscription, when Bedrock is the caller

  The project's logging adds writes to the project's own log group. The role holds nothing on Secrets Manager, IAM or
  CodeBuild.
- The log group `/aws/codebuild/sff-github-actions-runner-<env>`, kept for one year and deleted with the stack.
- The runner project `sff-github-actions-runner-<env>`:
  - source: this repository on GitHub, with a webhook, and build-status reporting off
  - image `aws/codebuild/standard:7.0` on small compute, privileged mode off, no buildspec
  - build timeout 120 minutes, queued timeout 30 minutes, at most 4 concurrent builds
  - logs to the log group, and the role as its service role

  CodeBuild creates the webhook on GitHub with the stored credential.
- The webhook's one filter group: `EVENT` `WORKFLOW_JOB_QUEUED`, `ACTOR_ACCOUNT_ID` `^35574067$` (the repository
  owner's numeric GitHub id) and `WORKFLOW_NAME` `^client-contract$`. A queued job gets a build only when all three
  match. That means the job's sender is the owner and its workflow is named `client-contract` with no `run-name:`.
- The outputs `RunnerProjectName` (`sff-github-actions-runner-<env>`) and `RunnerLabelPrefix`
  (`codebuild-sff-github-actions-runner-<env>`).

A workflow job runs on an entry's runner when it names this label:

```yaml
runs-on: codebuild-sff-github-actions-runner-<env>-${{ github.run_id }}-${{ github.run_attempt }}
```

A label that does not name the project leaves the job queued. Every name ends in `-<env>` because every account's
webhook receives the same queued job, and the label decides which account's project runs it.

## Prerequisites

On the machine that deploys:

- **The venv, on Python 3.10 or later**, with the development extra installed. That extra includes the `cdk` extra
  (aws-cdk-lib, constructs, boto3). The app and `test/cdk/` need Python 3.10 or later, and on Python 3.9 the `cdk`
  extra installs nothing.

  ```
  python -m pip install -e ".[dev]"
  ```

  In a linked worktree, use that worktree's own venv and call its interpreter by absolute path
  (`.claude/rules/per-worktree-venv.md`). Every `python` in this guide means that interpreter.
- **Node.js 22 or later** (`node --version`), which every CDK app needs.
- **The CDK CLI on `PATH`** (`npm install -g aws-cdk`, then `cdk --version` to check). The deploy command looks it up
  with `shutil.which("cdk")`. Without it, `synth`, `diff` and `deploy` refuse to start.
- **The entry's AWS CLI profile** (the entry's `profile`), signed in, with rights to bootstrap the account and deploy
  its stacks. Plan §11's setup uses an administrator. The command passes the profile to the CDK CLI as `--profile` and
  to boto3, and it sets no environment variable.

## The GitHub token (once)

The GitHub token is the one manual step: only the operator can create it. On GitHub, go to Settings, Developer
settings, Personal access tokens, Fine-grained tokens, and choose Generate new token:

- **Resource owner:** `Bestehorn`, the owner of this repository.
- **Repository access:** only this repository.
- **Repository permissions:**

  | Permission | Access | Needed for |
  |---|---|---|
  | Administration | Read and write | registering the runners |
  | Webhooks | Read and write | the webhook CodeBuild creates |
  | Commit statuses | Read and write | the status a webhook-started build reports, even with build-status reporting off |
  | Contents | Read-only | reading the repository |

- **Expiration:** choose a date on purpose and write it down. The form defaults to 30 days. An expired token shows up
  only as jobs waiting for a runner, and nothing in this repository warns before it expires.

If the fine-grained token cannot register runners, a build fails in `DOWNLOAD_SOURCE` with "GitHub runner JIT
configuration unavailable". The fallback is a classic token with the `repo` scope. That token reaches every repository
of the account and of every organization the account belongs to, so the account's security contact has to accept it
again (plan §11 "Not verified").

**Save the token once**, as the only line of `credentials/codebuild-github-token.txt` in the main checkout: copy
`credentials/codebuild-github-token.txt.template` to that name and replace its line with the token. Git ignores the
file. A linked worktree's `credentials/` holds only tracked files, so a run there that finds no token file of its own
reads the main checkout's file.

The deploy command refuses the file if it:

- is missing or empty
- holds more than one line
- still holds the template's placeholder
- does not match `^(github_pat_|ghp_)[A-Za-z0-9_]+$`

The refusal names the file and the reason, never the file's content. The token goes from the file into the secret
through the AWS SDK. It never appears on a command line, in a log or in an error.

## Deploy

Run from an up-to-date checkout of main, or from a linked worktree of merged main, at the repository root:

```
python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy
```

`scripts/suite_semaphore.py` holds one of the machine's suite slots while the CDK CLI synthesizes. Without `--env` the
command deploys every entry. `--env <name>` deploys only the named entry and can be repeated. An unknown name is
refused before any step, and the refusal lists the known names.

The command runs these steps for each entry, in file order:

| Step | What it does |
|---|---|
| `identity` | checks that the entry's profile is signed in to the entry's account |
| `bootstrap` | `cdk bootstrap aws://<account>/<region>`, the CDK's default bootstrap stack `CDKToolkit`, whose CloudFormation execution role holds `AdministratorAccess` |
| `token-stack` | deploys `SffRunnerToken-<env>` |
| `token-store` | checks the account again, writes the token file's token into the secret if it differs from the stored value, and reads the current version's id |
| `runner-stack` | deploys `SffRunner-<env>`, with that version id in the context key `sff:github-token-version-id:<env>` |
| `verify` | runs the read-only verifier (see Verify) |

Every `cdk` call gets `--app` (this interpreter with `-m cdk.app`) and `--profile`. Every stack is deployed with
`--exclusively --require-approval never`. Call the CDK CLI only through this command: a bare `cdk deploy` passes no
version id, so it synthesizes only the token stacks. The CLI's own output appears on the console as it runs.

If a step fails, the command logs `entry '<env>' failed at step '<step>'` and stops that entry. It goes on with the next
entry, and exits 1 if any entry failed.

An entry's first deploy creates:

- the bootstrap stack
- the token stack
- the secret's first version
- the runner stack, during which CodeBuild creates the webhook

Deploy before any workflow names the entry's label: a job queued before the webhook existed never gets a build. Later
deploys with the same token store nothing and keep the version id, so the runner stack changes only when the code
changes.

## Preview a change

```
python scripts/suite_semaphore.py run -- python -m cdk.deploy diff
python scripts/suite_semaphore.py run -- python -m cdk.deploy synth
```

`diff` shows what a deploy would change. `synth` writes the templates to the `output` directory named in `cdk.json`.
Both read the secret's current version id with `describe_secret`, never its value. If the secret does not exist yet,
or has no value, both handle only the token stack and log that the runner stack is waiting for the token.

A token changed in the file but not yet deployed shows no difference in the runner stack, because `deploy` stores the
token before it deploys the runner stack.

## Verify

```
python -m cdk.deploy verify
python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts=
```

`verify` runs the verifier in `cdk/verify.py` for each selected entry (`--env` works as above). It makes read-only
calls and compares the deployed runner with the app's settings:

- the project: its service role, its limits, its filter group, and whether the webhook has a URL
- the region's GitHub source credential: exactly one, and a personal access token
- the role's trust policy
- the log group and its retention

It raises one error that lists every mismatch, and it never prints the webhook's URL or secret.

The second command is the end-to-end check of the deployed runner. It runs `test/e2e/verify_deployed_runner.py`, the
same verifier as a test for every entry of `config/aws_accounts.json`, each test's id the entry's name. No
`python_files` pattern matches that file's name, so neither the default test run nor `--group e2e` collects it; pytest
collects a file named on the command line, so only this command runs it. Run it from merged main after the deploy.

`python scripts/run_checks.py --group e2e` runs the fleet harness instead: the `test/e2e/e2e_*.py` scenarios, which
start the fake client `test/e2e/fake_claude.py` in an installed clone on an ephemeral `sff-test-*` repository. CI's
`e2e` job runs it on every run, with no AWS access.

The verifier checks the configuration, not whether jobs get builds. When a job waits for a runner (an expired token, a
filter miss, a refusal at the concurrent-build limit), the webhook's delivery log shows the cause. Find the hook's id on
its page under the repository's Settings, Webhooks, then read the log through the wrapper:

```
python scripts/github_wrapper.py call repos/list-webhook-deliveries --path hook_id=<id>
```

Never copy the webhook's URL anywhere: it carries a secret.

## Add an account

1. In the new entry's region, raise the AWS CodeBuild quota "Concurrently running builds for Linux/Small environment"
   (L-9D07B6EF) in Service Quotas to at least 4. The project's limit of 4 cannot exceed it.
2. Check that the region holds no GitHub source credential. A region holds only one per account, and the runner stack
   declares its own.

   ```
   aws codebuild list-source-credentials --region <region> --profile <profile>
   ```

   The output must list no entry whose `serverType` is `GITHUB`. If it lists one, pick another region.
3. Add the entry to `config/aws_accounts.json` through a pull request:

   ```json
   "<name>": {
     "account_id": "<the 12-digit account id>",
     "profile": "<the AWS CLI profile>",
     "region": "<the region>",
     "description": "<what the account is for>"
   }
   ```

   The rules for an entry:

   - The name: lowercase letters, digits and hyphens, starting with a letter, at most 16 characters.
   - The profile: letters, digits, `.`, `_` and `-` only, at most 64 characters.
   - No two entries may share an account and a region.

   The app refuses a malformed entry before it synthesizes anything.
4. After the merge, from main:

   ```
   python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy --env <name>
   ```

   The same token file serves every account.

The app does not cover the rest of plan §11's setup for an account (steps 2, 3 and 5: the data-retention choice, the
security contact's acceptance, Bedrock's preparation). Do those for a new account as for the first.

## Rotate the token

Before the expiry date:

1. Create a new token as described under "The GitHub token".
2. Replace the line of `credentials/codebuild-github-token.txt` in the main checkout with it.
3. Deploy:

   ```
   python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy
   ```

   The token store writes the new token as a new version of each entry's secret. The new version id changes the
   credential's `Token`, so CloudFormation reads the secret again and updates the credential.
4. Delete the old token on GitHub. The secret keeps the old value as its previous version (`AWSPREVIOUS`). Any
   principal in the account allowed `secretsmanager:GetSecretValue` on the secret can read it, so the old token stays
   usable until GitHub revokes it.

## What stays outside CDK

- **The token's value.** The operator creates it on GitHub and saves it in the token file. The token store writes it
  into the secret with `put_secret_value`, the one AWS write that does not go through a `cdk` command.
- **The fork-approval setting** (plan §11 "Who gets a runner", item 2). On GitHub, under Settings, Actions, General,
  "Approval for running fork pull request workflows from contributors", require approval for all external
  contributors, and never approve a fork's run of `client-contract`. Every job on the runner holds the service role.
  This setting and the filter group are what keep other people's jobs off the runner.
- **The Linux/Small quota** L-9D07B6EF, set per account and region (plan §11 step 1).

## Failure, rollback and removal

- CloudFormation rolls back a failed create or update. Neither stack has termination protection, so if a stack's first
  create rolls back, the next `deploy` deletes it and creates it again without any manual step.
- To revert a change, deploy the earlier commit.
- Deleting the runner stack deletes the account's GitHub source credential and the webhook. Deleting the token stack
  deletes the secret. Removing an entry from `config/aws_accounts.json` leaves its stacks deployed.
- The bootstrap's execution role holds `AdministratorAccess`, the CDK's default. A least-privilege bootstrap policy is
  still open (listed under the spec's residuals).
