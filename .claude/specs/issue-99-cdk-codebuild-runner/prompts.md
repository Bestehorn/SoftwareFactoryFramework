# Prompts — issue #99, the CDK app for the CodeBuild runner

## 2026-12-21 — the operator's ruling on the AWS route (verbatim, #99)

> We CANNOT use github as an identity provider. This will cause issues with the security scanning on these AWS
> accounts. The project "AWSBedrockGateway" already has a mechanism in place to run CI on CodeBuild and also how to
> access AWS resources such as Bedrock. Investigate how we can do this.

## 2026-12-26 — the account (verbatim, #99 comment of 2026-12-26 10:28)

Question: "Issue 99 needs an AWS CodeBuild runner whose service role can call Bedrock, with no GitHub identity
provider. You create it in the AWS console. Which AWS account should host it?"

> We should set this up properly. I have added a file aws_accounts.json in the "config" file with an entry for a dev
> account. This account and CLI profile should be used to run the CodeBuild pieces. What configurations do we need to
> make, so that the github-hosted CI uses the CodeBuild infrastructure on this account? Include the JSON file with the
> account data in the repo.

The assistant answered with the configuration list, verbatim below, and asked: "Shall I create the runner role and
the webhook filter group with the dev profile?"

#99 comment of 2026-12-26 10:49:

> The configuration for the runner in the `dev` account, answering the question in the note above. The account is 000121429557, the profile `bestehorn-learning`, the region eu-central-1. The steps refer to plan §11 (`docs/reports/fleet-implementation-plan-2026-12-20.md`); PR #158 adds the account section to it and commits `config/aws_accounts.json`.
>
> **Already true.** Read through the profile on 2026-12-26:
> - eu-central-1 has no CodeBuild source credential and no CodeBuild project, so the GitHub credential can be the region's default.
> - `eu.anthropic.claude-opus-5-5` and `eu.anthropic.claude-sonnet-4-5-20250929-v1:0` are ACTIVE. Both models answer AUTHORIZED, with entitlement and agreement AVAILABLE, so no model-access form is outstanding.
> - `sff-codebuild-runner-role` does not exist yet.
>
> **To configure, in this order:**
> 1. **The account owner's acceptance.** The account will hold a CodeBuild GitHub source credential and a CodeBuild service role that may invoke Anthropic models.
> 2. **GitHub token (operator only, a secret).** A fine-grained personal access token with:
>    - resource owner `Bestehorn`;
>    - "Only select repositories": `SoftwareFactoryFramework`;
>    - repository permissions Contents read, Commit statuses read and write, Webhooks read and write, Administration read and write;
>    - an expiry date.
>
>    Store it in the CodeBuild console of eu-central-1 (Developer Tools → CodeBuild → Settings → Source credentials, or the project form's "Connect to GitHub") as the default source credential for GitHub, of the type personal access token. Never store it with the CLI, which leaves it in the shell history.
> 3. **IAM role `sff-codebuild-runner-role`.** Use the trust policy and the inline permissions policy of plan §11, with `000121429557` for `<account-id>` and `eu-central-1` for `<region>`.
> 4. **CodeBuild runner project `sff-github-actions-runner` in eu-central-1, after step 2.** CodeBuild creates the repository's webhook with the stored credential. Its settings:
>    - provider GitHub, this repository, the default source credential;
>    - image `aws/codebuild/standard:7.0`, small compute, privileged mode off;
>    - no buildspec, build-status reporting off;
>    - build timeout 120 minutes, queued timeout 30 minutes, a concurrent-build limit of 4;
>    - the role from step 3, logs to `/aws/codebuild/sff-github-actions-runner`;
>    - one webhook filter group: `EVENT` = `WORKFLOW_JOB_QUEUED`, `ACTOR_ACCOUNT_ID` = `^35574067$`, `WORKFLOW_NAME` = `^client-contract$`.
> 5. **GitHub settings.** Settings → Webhooks lists the CodeBuild webhook delivering "Workflow jobs". Settings → Actions → General → "Require approval for all external contributors".
> 6. **Optional:** an AWS Budgets alarm on the account's Bedrock spend.
>
> Steps 3 and 4 take no secret and can be made with the profile. Then X1 (this issue) adds the workflow:
> - `.github/workflows/client-contract.yml`, named `client-contract` with no `run-name:`;
> - `runs-on: codebuild-sff-github-actions-runner-${{ github.run_id }}-${{ github.run_attempt }}`;
> - `AWS_REGION=eu-central-1` and `CLAUDE_CODE_USE_BEDROCK=1` in its settings file.
>
> The other GitHub-hosted jobs stay on `ubuntu-latest`. Only the job whose label names the runner project runs in the account.

#99 comment of 2026-12-26 11:37:

> Correction to the 10:49 note above: it followed plan §11 as it is on main and missed the re-checked operator list posted at 10:20. Follow the re-checked list. For the `dev` account of `config/aws_accounts.json` (profile `bestehorn-learning`) its steps resolve as below, read through the profile on 2026-12-26.
>
> - **Step 1, region:** eu-central-1, as the file records. It has no CodeBuild source credential. us-east-1 is out, because it already holds a `GITHUB` source credential. The quota "Concurrently running builds for Linux/Small environment" is 300 in eu-central-1, so no increase is needed.
> - **The eu-* caveat does not hold in this account.** `eu.anthropic.claude-opus-5-5`, `eu.anthropic.claude-sonnet-5-5` and `eu.anthropic.claude-haiku-5-5` are ACTIVE. Each routes to eu-central-1, eu-west-1, eu-west-3, eu-north-1, eu-south-1 and eu-south-2. Opus 5.6 and Sonnet 5.6 exist in eu-central-1 only as `global.` profiles.
> - **Step 2, decided: pin.** The job's settings file pins `eu.anthropic.claude-opus-5-5` and `eu.anthropic.claude-sonnet-5-5`. No account setting changes and no data-retention mode is set. The pin is one line in one settings file, so it can be reverted. `aws_review` would matter only for Opus 5.6, which has no `eu.` profile.
> - **Step 3, the security contact:** as listed, except that the SCP destinations to allow are the six EU regions above, not the us-* ones.
> - **Step 5:** already true. `get-foundation-model-availability` in eu-central-1 answers AUTHORIZED, with agreement and entitlement AVAILABLE, for `anthropic.claude-opus-5-5`, `anthropic.claude-sonnet-5-5` and `anthropic.claude-haiku-5-5`.
> - **Steps 6 (the role) and 8 (the filter group):** neither needs a secret. They can be made with the profile once the operator says go, with eu-central-1 as `<region>`.
> - **The operator's:** steps 3, 4, 7 (the token and the project, together), the optional 9, and 10.

## 2026-12-27 — the answer that started this spec (verbatim, #99 comment 8123716714)

> "Shall I create the runner role and the webhook filter group with the dev profile?" - yes, but make sure that this
> is done using CDK. Generally, we do not want to make manual changes to AWS infrastructure (this is one of the rules
> in our framework). All changes happen through CDK, so that if we decide later on add additional accounts to
> aws_accounts.json, then this will only be one single addition to this file and not a bunch of follow-up
> configurations.

The assistant claimed #99 on the branch `issue-99-cdk-codebuild-runner` (worktree `.claude/worktrees/issue-99`, cut
from `origin/main`), posted the answer on the issue, and opened this spec at tier M: a CDK app that reads
`config/aws_accounts.json` and deploys the runner of plan §11 into every account the file lists.

## Exchanges in this spec

- 2026-12-27 15:29Z: tier M, kind FEATURE (DL-001).
- 2026-12-27, between 15:29Z and 15:38Z: two research bursts on the CloudFormation source credential, the dynamic reference, the CDK
  filter-group API, the fine-grained token's permissions and the dev account's state; their findings are design.md D0.
- 2026-12-27 15:38Z: the token transport, per-entry names, the own loader, the bootstrap, the extras and the
  end-to-end check decided (DL-002 to DL-007); requirements.md and design.md written by the spec author.
- 2026-12-27 16:05Z: the profile pattern and `versionReporting` decided (DL-008).
- 2026-12-27 16:19Z: design review iteration 01, six lanes: 0 A, 13 B, grouped in review/review-latest.md;
  termination protection removed from both stacks (DL-009) and the version-id pattern check kept (DL-010).
- 2026-12-27 16:37Z: design review iteration 02 (delta, five lanes): four READY, devops 1 B — the run deploys from a
  linked worktree that holds no token file; the token file is now found as the forge tests find their credential
  (DL-011). The spec author applies it with the remaining C items and writes tasks.md.
- 2026-12-27 16:57Z: design review iteration 03: security ready; devops 1 B, a "missing" refusal that pointed into
  the run's worktree (DL-012). Iteration 04: one test example restated; the design approved at the tier's cap
  (DL-013). Tasks review 01: five B findings, all applied as proposed.
- 2026-12-27, from 17:05Z: implementation in four waves, each red on assertions and then green, captured under
  evidence/: the loader, errors and settings (4545023); the stacks, the token store and the verifier (7a6ed7e); the
  deploy command and the end-to-end check (d5c3bdd); the operator page, the map, plan section 11 and the credentials
  README (62a5941).
- 2026-12-27 18:38Z: lint, types and security in one pass: 5 passed, 0 failed.
- 2026-12-27 19:08Z: PR 189 opened; CI run 52154800370 green. The verifier refuted five coverage gaps (R1 to R5),
  three with surviving mutants; tests were added for each (DL-014), and all five mutants now fail their tests
  (evidence/verify-fix-mutants.txt). The credentials README row of T4.1 was graded from the committed file.
- 2026-12-27 19:36Z: CI run 52159116377 red in the forge job: the merge steward re-planned a PR it had just landed
  because the queued list lagged the label removal; fixed here with a unit test, red then green (DL-015). The second
  verification closed R1 to R5 and found one more surviving mutant in the app entry, now killed.
- 2026-12-27 20:45Z: CI run 52167670660 on 5581374 green, all seven jobs (evidence/ci-run-3.txt); V.3 ticked. A third,
  delta verification started.
- 2026-12-28, the operator (verbatim): "The app was quit while you were working. Please continue from where you left
  off." The stopped verifier had left its two mutants applied; both files were restored to the commit and the
  verification resumed.
- 2026-12-28: PR 189 merged as 4d451ed; trunk CI green. The deploy waited for the token file.
- 2026-12-28, the operator (verbatim): "Walk me step by step through the creation of the token and which access rights
  are required." Answered from docs/aws-runner.md "The GitHub token (once)", GitHub's fine-grained token steps and
  CodeBuild's permission list: Administration, Webhooks and Commit statuses read and write, Contents read-only.
- 2026-12-29, the operator (verbatim): "The token is now in the file. Check if this works and if it has the necessary
  access rights." The file passed the deploy's own checks as a fine-grained token; the deploy of `dev` from eca28d7
  exited 0, its verifier step included (evidence/f1-deploy-dev.txt), and the e2e group passed (evidence/f1-e2e-dev.txt);
  F.1 ticked. CodeBuild creating the webhook proves the Webhooks right; Administration and Commit statuses are first
  used when a queued `client-contract` job gets a build.
