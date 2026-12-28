# Decision Log

## DL-001 — 2026-12-27T15:29:09Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, kind FEATURE: a top-level `cdk/` app that deploys plan §11's runner (role, project, filter group, log group, GitHub source credential) into every entry of `config/aws_accounts.json`, landed through its own PR (`Refs #99`) before the client-contract suite.
**Driver:** The operator's answer of 2026-12-27 (`prompts.md`): every AWS change through CDK, a new account is one entry in the file. The ask is a new subsystem across several components (app, stacks, deploy script, repository layout, dependencies), so not S; it is one app, so not L.
**Alternatives considered:** Tier S — refused, the ask carries design choices (token transport, stack split, bootstrap policy). Console or CLI steps of the #99 notes of 2026-12-26 — refused by the operator's answer.
**Evidence:** #99 comment 8123716714; `docs/reports/fleet-implementation-plan-2026-12-20.md` §11 "Operator setup"; `.claude/rules/proportionality.md` "Tiers".
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-99-cdk-codebuild-runner/prompts.md`, this file

## DL-002 — 2026-12-27T15:38:54Z — issue-work-orchestrator — phase:SPEC

**Decision:** The token reaches CloudFormation through a CDK-owned, initially empty Secrets Manager secret per account (its own stack); the deploy command writes the operator's token file into it through boto3, and the runner stack's `GitHubSourceCredentials` references the secret by name with the version id the deploy command passes, so a changed token changes the template.
**Driver:** The operator's answer (every AWS change through CDK, one entry per account); CloudFormation re-reads a secret only when the referencing property changes (research burst: "Secrets Manager dynamic references" page); CodeBuild documents no check of the token at import, so a placeholder must never reach the credential.
**Alternatives considered:** A script-created secret with its ARN as context (chess `scripts/provision_ci_runner_secret.py`) — infrastructure outside CDK. The console import (plan §11 step 7) — refused by the operator. A NoEcho parameter — CloudFormation recommends dynamic references for credentials. `ssm-secure` — not supported for `AWS::CodeBuild::SourceCredential`. A version id derived from a hash of the token — puts token-derived material in the template.
**Evidence:** research burst 1, sections 1–2 (AWS::CodeBuild::SourceCredential page; dynamic-references-secretsmanager page); aws-cdk-lib 2.279.0 `SecretValue.secrets_manager(secret_id, *, json_field, version_id, version_stage)`; `D:/Code Workspace/chess/cdk/ci_fallback/runner_project_construct.py` `CiRunnerProject`.
**Supersedes:** none
**Artifacts touched:** this file

## DL-003 — 2026-12-27T15:38:54Z — issue-work-orchestrator — phase:SPEC

**Decision:** Every physical name carries the entry's name (`sff-github-actions-runner-<env>`, `sff-codebuild-runner-role-<env>`, `/aws/codebuild/sff-github-actions-runner-<env>`, the stacks), and the loader refuses two entries with the same account and region.
**Driver:** Every account's webhook receives the same queued job, and CodeBuild starts a build wherever the label names the project, so a shared project name would start one build per account for one job; a region holds one default GitHub credential per account; IAM role names are per account, not per region.
**Alternatives considered:** Plan §11's unsuffixed names — correct for one account only, and the label is not yet used by any workflow (X1 has not landed).
**Evidence:** research burst 1, section 4 (runner tutorial: the label must name the project); `docs/reports/fleet-implementation-plan-2026-12-20.md` §11 "The GitHub credential"; aws-cdk-lib `GitHubSourceCredentials` docstring ("only allows a single credential for GitHub").
**Supersedes:** none
**Artifacts touched:** this file

## DL-004 — 2026-12-27T15:38:54Z — issue-work-orchestrator — phase:SPEC

**Decision:** The app reads `config/aws_accounts.json` through its own validating loader `cdk/accounts.py`, not the product module `src/payload/src/aws_config.py`.
**Driver:** `src/` holds only shipped Python (`file-organization.md`); the product module is the template for projects where the file is gitignored, loads a CWD-relative path at import and validates nothing, while this app needs the account id, region and entry name checked before they become physical names and stack environments.
**Alternatives considered:** Importing the product module by path — couples this repository's infrastructure to a shipped template's contract and leaves the checks to be added elsewhere.
**Evidence:** `src/payload/src/aws_config.py` `_AWSConfig._load`; `.claude/rules/file-organization.md` rule 2; `config/aws_accounts.json` (committed by PR #158 at the operator's request).
**Supersedes:** none
**Artifacts touched:** this file

## DL-005 — 2026-12-27T15:38:54Z — issue-work-orchestrator — phase:SPEC

**Decision:** The deploy command bootstraps each account with the CDK's default bootstrap (default qualifier, AdministratorAccess execution role); a least-privilege execution policy is a residual.
**Driver:** AWS documents no CDK-only least-privilege bootstrap that needs no pre-existing policy ARN; chess's dev account runs AdministratorAccess too; Security Hub is not enabled in the dev account.
**Alternatives considered:** Chess's custom bootstrap template with an embedded scoped policy (`cdk/deployment/project_bootstrap.py`) — a PyYAML render and a drift test, larger than this ask.
**Evidence:** research burst 2, section 2 (bootstrapping-customizing.html); research burst 1, section 5 (`securityhub describe-hub`: "not subscribed").
**Supersedes:** none
**Artifacts touched:** this file

## DL-006 — 2026-12-27T15:38:54Z — issue-work-orchestrator — phase:SPEC

**Decision:** A `cdk` optional extra (aws-cdk-lib, constructs, boto3, each marked `python_version >= "3.10"`) that the `dev` extra includes by self-reference, so CI's `pip install -e ".[dev]"` synthesizes the stacks in the default test run with no workflow change.
**Driver:** aws-cdk-lib 2.279.0 requires Python >= 3.10 while the project allows 3.9; CI runs Python 3.10; `.github/workflows/ci.yml` is toolchain and installs `.[dev]` only.
**Alternatives considered:** The packages directly in `dev` — loses the framework's `.[dev,cdk]` convention (`prompts/setup-kiro.txt` §8.31); a CI job of its own — a toolchain change.
**Evidence:** `pip show` / `importlib.metadata` on the venv (aws-cdk-lib 2.279.0 Requires-Python >=3.10); research burst 2, section 4 (pip: self-referential extras supported).
**Supersedes:** none
**Artifacts touched:** this file

## DL-007 — 2026-12-27T15:38:54Z — issue-work-orchestrator — phase:SPEC

**Decision:** The end-to-end check is a read-only verifier of the deployed account, shared by the deploy command's last step and `test/e2e/e2e_*.py`, which a `test/e2e/pytest.ini` keeps out of the default run and `run_checks.py --group e2e` runs; the first runner job is X1's probe.
**Driver:** `always-test-e2e.md` ("A local-only project: `python scripts/run_checks.py --group e2e`"); the deploy runs from the operator's machine, and CI holds no AWS access.
**Alternatives considered:** A smoke workflow on the runner — a toolchain file, and the filter group admits only `client-contract`.
**Evidence:** `scripts/run_checks.py` `e2e_argv`; `test/forge/pytest.ini` (the forge suite's separate configfile, issue #10 D1).
**Supersedes:** none
**Artifacts touched:** this file

## DL-008 — 2026-12-27T16:05:00Z — issue-work-orchestrator — phase:SPEC

**Decision:** The loader admits a profile only when it full-matches `[A-Za-z0-9._-]{1,64}`, and `cdk.json` sets `"versionReporting": false`.
**Driver:** On Windows the CDK CLI is a `.cmd` script whose arguments `cmd.exe` parses, so a profile is the one argv value not otherwise pattern-checked; the CLI's `--no-version-reporting` "Disable[s] CLI telemetry and do[es] not include the `AWS::CDK::Metadata` resource" (`cdk cli-telemetry --help`, CLI 2.1152.0), and the CLI printed "AI agent detected" on the first synth probe.
**Alternatives considered:** A non-empty profile only — leaves `cmd.exe` metacharacters to reach the argv; the CLI's defaults — telemetry and a metadata resource in every deployed template.
**Evidence:** `cdk cli-telemetry --help` output (CLI 2.1152.0); the AWSBedrockGateway `cdk/deploy.py` `build_app_command` note on `cmd.exe` quoting; `config/aws_accounts.json` profile `bestehorn-learning` matches.
**Supersedes:** none
**Artifacts touched:** `requirements.md` AC-1.3, AC-8.2; `design.md` D1, D2, Security Considerations

## DL-009 — 2026-12-27T16:19:18Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** Neither stack is termination-protected; AC-2.2 loses the clause.
**Driver:** best-practice B1, devops B1: CLI 2.1152.0 protects a new stack before executing its change set, so a failed first create needs a by-hand `update-termination-protection` — a manual AWS change the ask rules out.
**Alternatives considered:** protect the token stack only (devops B1) — rejected: its first create can fail too (a secret of the same name still in its recovery window) and would need the same by-hand lift.
**Evidence:** review/best-practice/iteration-01.md#B1; review/devops/iteration-01.md#B1 (CLI `changeSetDeployment`, CloudFormation using-cfn-protect-stacks.html); chess `cdk/deployment/termination_protection.py` protects stage and prod only.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-010 — 2026-12-27T16:19:18Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** The deploy command checks a version id against `[A-Za-z0-9-]{32,64}` before it enters a CDK argv, as part of AC-6.6's fixed-argv safety, not as a new criterion.
**Driver:** security C1: `ClientRequestToken` has no API pattern, `list2cmdline` quotes only whitespace, and `cdk.cmd` runs under cmd.exe.
**Alternatives considered:** trust the account's Secrets Manager writers and list the check as a residual — rejected: AC-1.3 already pattern-checks every other argv value for the same reason.
**Evidence:** review/security/iteration-01.md#C1 (botocore `secretsmanager/2017-10-17/service-2.json` `ClientRequestTokenType`).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-27T16:37:09Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** `main` reads the token from the checkout's own `credentials/codebuild-github-token.txt`, else from the main working tree's (`git rev-parse --path-format=absolute --git-common-dir`, its parent), else names the checkout's own path in AC-5.1's "missing" refusal.
**Driver:** devops iteration-02 B1: after G6 the run deploys from a linked worktree, whose `credentials/` holds only tracked files, so a token saved in the main checkout is never found.
**Alternatives considered:** the operator saves the token into the run's worktree at a path the run names (devops' wording) — rejected: the worktree is removed after the deploy, every rotation would need a new copy, and the operator was already asked to save it in `credentials/` of their checkout.
**Evidence:** review/devops/iteration-02.md#B1; precedent `test/forge/ephemeral.py` `find_test_credential` and `main_working_tree`; `.gitignore` `credentials/*`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2026-12-27T16:57:36Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** With no token file in either tree, `find_token_file` returns the main working tree's path; when git cannot run or exits non-zero, the checkout's own path.
**Driver:** devops iteration-03 B1: returning the linked worktree's own path made the "missing" refusal send the operator's one manual act into the run's worktree, which is removed after the run; devops C1 (git failure unspecified).
**Alternatives considered:** none beyond devops' proposed edit, applied as written.
**Evidence:** review/devops/iteration-03.md#B1, #C1; design.md § D6 `find_token_file`.
**Supersedes:** DL-011 (its last clause only: "else names the checkout's own path")
**Artifacts touched:** design.md

## DL-013 — 2026-12-27T17:04:12Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** The design is approved as reviewed after iteration 04, with devops iteration-04 B2 applied as proposed and no fifth iteration; the tasks fixes of tasks review 01 are applied as proposed, and a tasks delta review (iteration 02) runs beside wave 1.
**Driver:** proportionality.md tier M: at most 4 design iterations; devops iteration-04 B2 is a restatement of one test example (D6's git call replaced instead of a real non-repository directory), which T2.3's tests prove.
**Alternatives considered:** a fifth design iteration — refused by the tier cap.
**Evidence:** review/devops/iteration-04.md#B2; review/test-architect/tasks-iteration-01.md; review/spec-review/tasks-iteration-01.md.
**Supersedes:** none
**Artifacts touched:** design.md, tasks.md

## DL-014 — 2026-12-27T19:09:59Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept the verifier's refutations R1-R5 and close them with tests only; production code changes only if a new test fails.
**Driver:** evidence/verifier-report.md R1-R5: mutants S1 (app main drops its stacks), S2 (non-UTF-8 token bytes in the error), S3 (_canonical keeps a list's first element) survive the whole test set.
**Alternatives considered:** treat the uncovered lines as trivial and merge (rejected: S2 is a token-leak path and S3 a trust-check hole).
**Evidence:** evidence/verifier-report.md#R1 to #R5; coverage TOTAL 97% with the missing lines listed there.
**Supersedes:** none
**Artifacts touched:** test/cdk/test_app.py, test/cdk/test_accounts.py, test/cdk/test_token_store.py, test/cdk/test_verify.py, test/cdk/test_deploy.py

## DL-015 — 2026-12-27T19:36:57Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Fix the merge steward inside this change: _choose passes over a queued PR whose head is already on the fetched trunk.
**Driver:** CI run 52159116377 forge job: test_two_stacked_batches_land left a train at the trunk SHA be32d6c; the queued list still named PR #4 after it landed (ledger row 2026-12-24, merge_steward queue list).
**Alternatives considered:** re-check the queue label on the fresh /pulls read in GitHubHost.queued_prs (rejected: GitHub only; GitLab lists without a fresh read); re-run the job (forbidden).
**Evidence:** CI run 52159116377 job forge log: push trains steward/train-20261227193128be32d6c-1 / start CI (PRs #4) after PR #4: -label queue; src/payload/scripts/merge_steward.py _choose, build.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/merge_steward.py, src/payload/test/test_merge_steward.py, docs/findings-ledger.md
