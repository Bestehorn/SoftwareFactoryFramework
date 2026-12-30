# Prompts — issue #99, the client-contract suite

The earlier conversation of #99 (the AWS route, the account, the CDK ruling, the token walkthrough) is recorded in
`.claude/specs/issue-99-cdk-codebuild-runner/prompts.md`. This file continues it for the suite.

## 2026-12-20 — the operator's line in the issue body (verbatim, #99)

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

## 2026-12-27 — the CDK ruling (verbatim, #99 comment 8123716714)

> "Shall I create the runner role and the webhook filter group with the dev profile?" - yes, but make sure that this
> is done using CDK. Generally, we do not want to make manual changes to AWS infrastructure (this is one of the rules
> in our framework). All changes happen through CDK, so that if we decide later on add additional accounts to
> aws_accounts.json, then this will only be one single addition to this file and not a bunch of follow-up
> configurations.

## 2026-12-29 — the token check (verbatim, session)

> The token is now in the file. Check if this works and if it has the necessary access rights.

The assistant deployed the runner stack to the `dev` account, ran the read-only verifier as the end-to-end check, and
reported Webhooks and repository read proven, Administration and Commit statuses not yet exercised; it asked whether to
prove those two with a one-off runner job.

## 2026-12-29 — the probe (verbatim, session and #99 comment 8183364003)

> Run the probe job

The assistant ran the probe workflow `client-contract` on a throwaway branch (run 52507659211, success): Administration
proven by the runner's registration, Commit statuses write missing (a 403 in the build's FINALIZING phase, the job
unaffected). It posted the verdict and the question on #99 (comment 8183623666) and started this spec for the rest of
the issue, which does not depend on the answer.
