# Decision Log

## DL-001 — 2026-12-29T11:25:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The rest of #99 (work items 1, 2's CI job, 3 and 4) is tier M in its own spec directory, beside the runner's spec `issue-99-cdk-codebuild-runner`, which is merged and closed.
**Driver:** #99 body `Tier: M`; the runner spec's Residuals name "the client-contract workflow and its label X1's".
**Alternatives considered:** reopen the runner spec — rejected: its acceptance criteria were frozen and delivered by PR 189 and PR 202.
**Evidence:** `.claude/specs/issue-99-cdk-codebuild-runner/requirements.md` `## Residuals`; #99 checklist (0 of 4 ticked, 2026-12-29).
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-99-client-contract-suite/prompt.md`, `qa_log.md`, this log

## DL-002 — 2026-12-29T11:30:55Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Every contract session is launched as a keeper leg is: `claude -p`, stream-json, `--settings`, `--max-turns`, `--session-id` or `--resume`, never `--bare`, `--permission-mode` or `--dangerously-skip-permissions`; a default-suite test asserts it.
**Driver:** design note §2 Leg row ("no `--permission-mode` … never `--bare`"); a contract test that runs in another mode proves nothing about the leg.
**Alternatives considered:** bypass mode as a non-root user (plan §11 "The job") — not needed when no scenario uses bypass, and it carries the credential-passing hazard plan §11 names.
**Evidence:** `docs/reports/fleet-keeper-design-2026-12-04.md` §2 table, row "Leg"; `tmp`-held research (headless-stream Q5: "`--dangerously-skip-permissions cannot be used with root/sudo privileges`").
**Supersedes:** none
**Artifacts touched:** `requirements.md` (pending)

## DL-003 — 2026-12-29T11:39:53Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** The suite runs as the runner build's own user (root); the job creates no suite user and passes no AWS variable between users.
**Driver:** DL-002 uses no bypass mode, and the only documented root restriction is bypass mode's; plan §11's non-root user existed for bypass mode alone.
**Alternatives considered:** a `useradd -m` user reached through `runuser` keeping the `AWS_CONTAINER_` variables — rejected: no AWS page documents those variables reaching another user, and no scenario needs it.
**Evidence:** code.claude.com/docs/en/permission-modes, "Skip all checks with bypassPermissions mode" (refused "as root or under `sudo`"); docs.aws.amazon.com/codebuild/latest/userguide/troubleshooting.html ("AWS CodeBuild runs your build commands as the root user"); plan §11 "The job (X1's work)", the bullet "Builds run as root".
**Supersedes:** none
**Artifacts touched:** none yet (design.md)

## DL-004 — 2026-12-29T11:41:39Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Each verdict is one prefixed JSON line in the job log (pytest `log_cli`), read through the wrapper's `ci grep`; no artifact upload.
**Driver:** requirements AC-4.1 (verdicts read from the run, never from a person); `test/forge/pytest.ini` already sets `log_cli = true`.
**Alternatives considered:** an uploaded verdict artifact — needs a download path the wrapper does not have; a job summary — not readable through `ci grep`.
**Evidence:** `test/forge/pytest.ini` `log_cli`; `scripts/github_wrapper.py` `ci grep` (used for run 52477451147's forge log).
**Supersedes:** none
**Artifacts touched:** `design.md` (pending)

## DL-005 — 2026-12-29T11:41:39Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The workflow serialises its runs (`concurrency: client-contract`, no cancel): one job per run and one run at a time stay within the runner's concurrent-build limit.
**Driver:** plan §11 step 7 ("X1 states its jobs per run … and how many runs can overlap"); requirements Residuals first line.
**Alternatives considered:** raising `CONCURRENT_BUILD_LIMIT` — a `cdk/` change UB-5 excludes; letting a weekly run and a PR run overlap — two of the limit's four, with no need.
**Evidence:** `cdk/settings.py` `CONCURRENT_BUILD_LIMIT`; plan §11 step 7, "Set 4 now. X1 states its jobs per run".
**Supersedes:** none
**Artifacts touched:** `design.md` (pending)
