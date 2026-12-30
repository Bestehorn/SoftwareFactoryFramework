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

## DL-006 — 2026-12-29T12:10:27Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A scenario fails on an observed stream-event or hook-payload kind the shape fixtures lack; an unrecorded key of a known kind is only logged (`CONTRACT-SHAPE`).
**Driver:** requirements AC-6.2 (fixtures cover every kind observed) needs a machine check; keys change more often than kinds.
**Alternatives considered:** log unrecorded kinds only — leaves AC-6.2's coverage unchecked; fail on unrecorded keys too — reds the weekly run on every additive client field.
**Evidence:** `design.md` "The capture hook and the shapes", `compare`.
**Supersedes:** none
**Artifacts touched:** `design.md`

## DL-007 — 2026-12-29T12:10:27Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The capture hook takes its output path as a hook-command argument, not from the `--settings` env block.
**Driver:** requirements AC-5.4: the env block is the thing under test, so the capture must not depend on it.
**Alternatives considered:** an env variable for the path — a refuted AC-5.4 would then show as a broken capture instead of a `refuted` verdict.
**Evidence:** `design.md` "Sessions", `write_settings` `capture=`.
**Supersedes:** none
**Artifacts touched:** `design.md`

## DL-008 — 2026-12-29T12:10:27Z — issue-work-orchestrator — phase:DESIGN

**Decision:** No `--max-budget-usd`; spend is bounded by sessions per run, their `--max-turns`, timeouts, one run at a time (DL-005) and the runner's concurrent-build limit.
**Driver:** design-phase decision 12 of the brief; the flag is a client-side estimate.
**Alternatives considered:** pass a small budget — an estimate that "can pass the cap" adds a failure mode without bounding spend.
**Evidence:** code.claude.com/docs/en/cli-reference `--max-budget-usd` ("Spend can pass the cap"); `design.md` "Sessions".
**Supersedes:** none
**Artifacts touched:** `design.md`

## DL-009 — 2026-12-29T12:10:27Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The probe fails when `aws` is missing instead of installing a pinned AWS CLI.
**Driver:** the image ships AWS CLI v2; plan §11 "The job" asked for an install only when `command -v aws` finds none.
**Alternatives considered:** install a pinned CLI — a download step for a case the image does not have.
**Evidence:** aws-codebuild-docker-images `ubuntu/standard/7.0` Dockerfile (AWS CLI v2 in `/usr/local/bin`); `design.md` "Deviations".
**Supersedes:** none
**Artifacts touched:** `design.md`

## DL-010 — 2026-12-29T12:23:09Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** DL-002 stands; its evidence is restated to durable sources (standards C7: `tmp/` research is deleted at close-out).
**Driver:** `review/standards/iteration-01.md` C7.
**Evidence:** code.claude.com/docs/en/permission-modes, "Skip all checks with bypassPermissions mode" (refused "as root or under `sudo`"); `docs/reports/fleet-keeper-design-2026-12-04.md` §2 table, row "Leg".
**Supersedes:** DL-002 (evidence line only)
**Artifacts touched:** none

## DL-011 — 2026-12-29T13:09:03Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The design is approved at iteration 03; the remaining C/D items are applied with the tasks pass without another review round.
**Driver:** iteration 03: A+B = 0 in all six lanes and test-architect TEST-READY (exit criterion of a tier-M design loop).
**Alternatives considered:** a fourth round for the C/D items — rejected: C/D do not gate the loop and each is a restatement.
**Evidence:** review/review-latest.md (iteration 03); review/test-architect/iteration-03.md verdict line.
**Artifacts touched:** review/review-latest.md

## DL-012 — 2026-12-29T13:55:59Z — issue-work-orchestrator — phase:TASKS_REVIEW

**Decision:** tasks.md is approved as reviewed at the tasks-loop cap, with the one B both lanes raised applied verbatim by the conductor.
**Driver:** tasks iteration 02: spec-review B1 = test-architect B1 (unnamed same-wave guard); `proportionality.md` tier M caps the tasks loop at 2 iterations.
**Alternatives considered:** a third tasks round — not allowed by the cap; the fix is the lanes' own exact restatement.
**Evidence:** review/spec-review/tasks-iteration-02.md#B1; review/test-architect/tasks-iteration-02.md#B1; review/review-latest.md (tasks iteration 02).
**Artifacts touched:** tasks.md, review/review-latest.md

## DL-013 — 2026-12-29T15:15:51Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** each `contract_*.py` test ends with `assert not problems, <the plan and every problem, one per line>`; T4.1's AST rule checks the assert's test and accepts the message.
**Driver:** design "Correctness Properties" AC-4.1 (`assert not problems` last) against "A failing scenario's assertion lists every problem at once"; pytest's default repr cuts a bare assert's list at 240 characters (T4.5 report).
**Alternatives considered:** a bare `assert not problems` (truncates the list); raising through `pytest.fail` (departs from the AST rule's assert).
**Evidence:** design.md "Correctness Properties" AC-4.1 and "Recording verdicts"; `_pytest/assertion/rewrite.py` `_get_maxsize_for_saferepr`.
**Supersedes:** none
**Artifacts touched:** test/client_contract/contract_*.py (T4.2 to T4.5), test/test_client_contract_layout.py (T4.1)

## DL-014 — 2026-12-29T16:24:16Z — issue-work-orchestrator — phase:VERIFY

**Decision:** §6.5 is recorded as refuted (signal `cold-not-above-held`): `contract_cold_resume.py`'s `RELIED_ON` now holds `refuted`, the verdict computation is unchanged, and G2 #108's body is revised after the green run (AC-9.1, AC-9.3).
**Driver:** AC-9.1; the `client-contract` run 52560094417 logged `refuted` on Claude Code 2.1.358: the cold resume's quota tokens exceeded the held lower bound by two orders of magnitude, almost all of it cache creation after the gap, while the held session's step after its last wait reused the warm cache.
**Alternatives considered:** compare against the held upper bound (forbidden: AC-4.2, design "Scenario: `contract_cold_resume.py`" fixes the lower bound for a refuted line); rerun hoping for proven (the gap is the prompt-cache expiry, not noise).
**Evidence:** `ci grep CONTRACT-VERDICT 52560094417`, the `§6.5` line (`observed.cold`, `observed.held`, `observed.held_upper_bound`); design.md "Scenario: `contract_cold_resume.py`" (G2 #108 reads it: refuted means the PR CI wait stays in-session).
**Supersedes:** none
**Artifacts touched:** test/client_contract/contract_cold_resume.py

## DL-015 — 2026-12-29T16:24:16Z — issue-work-orchestrator — phase:VERIFY

**Decision:** the shape fixtures record the kinds and keys run 52560094417 observed (three new kinds, the unrecorded keys, `usage.iterations` an array), every added key optional; no comparison rule changes.
**Driver:** AC-6.2, AC-6.3: all four scenarios failed only on `usage.iterations is array, not object or null` and the unrecorded kinds `system/thinking_tokens`, `tool_progress`, `system/notification`; the seed fixture took `usage.iterations` from documentation that did not match 2.1.358.
**Alternatives considered:** treat an unrecorded kind as a logged line only (changes AC-6.3's rule; scope is frozen).
**Evidence:** run 52560094417's short test summary and its `CONTRACT-SHAPE unrecorded` lines; test/client_contract/schemas/stream_events.json.
**Supersedes:** none
**Artifacts touched:** test/client_contract/schemas/stream_events.json

## DL-016 — 2026-12-29T17:07:26Z — issue-work-orchestrator — phase:VERIFY

**Decision:** the verifier's AC-8.6 refutation is accepted: `test_the_probe_exits_1_when_an_input_of_a_check_cannot_be_had` covers `aws` that cannot start, outlives its bound or exits non-zero, an identity that is no JSON and a session that cannot start or outlives its bound; `runner_probe.py` is unchanged.
**Driver:** evidence/verify/refutation-report.md row AC-8.6 (mutant M3f survived `66 passed`); design "The probe" ("A missing `aws` is a failure"), DL-009.
**Alternatives considered:** none — the probe's code already did what the design says; only its test was missing.
**Evidence:** evidence/verify-fix-green.txt (86 passed); evidence/verify-fix-mutant-red.txt (M3f applied: 10 failed, probe restored byte-identical).
**Supersedes:** none
**Artifacts touched:** test/test_client_contract_layout.py

## DL-017 — 2026-12-29T17:29:01Z — issue-work-orchestrator — phase:DOCUMENT

**Decision:** of the issues AC-9.3 maps, only G2 #108 is revised; H1 #104, K2 #110, V1 #121, CAP #127, V2 #130 and K5 #115 keep their bodies, and AC-9.4 does not apply.
**Driver:** AC-9.3, AC-9.4: H1, V1 and V2 change only if §6.1 is refuted, CAP only if Bedrock reports no `total_cost_usd`; all proven. K2 reads the signals and shapes from the fixtures; K5's AC-2 already names `cloud_credential_error`.
**Alternatives considered:** none
**Evidence:** each body's X1 sentence (wrapper `get-issue`, 2026-12-29); `ci grep CONTRACT-VERDICT 52563430475`; #108 `update-issue` at 2026-12-29T17:27:54Z.
**Supersedes:** none
**Artifacts touched:** #108 body

## DL-018 — 2026-12-29T18:11:02Z — issue-work-orchestrator — phase:CI

**Decision:** run 52579297226's 51 failures across 2 jobs have 2 root causes, both fixed in this change: GitLab's project-not-found answer now counts as a repository not created yet, and the installer fixtures' git starts no automatic maintenance.
**Driver:** forge-gitlab: 50 setup errors, `git fetch origin` exited 128 with "The project you were looking for could not be found" right after creation; verify (tests): `test_redirecting_variables_ignored`, decoy snapshot before the install held `.git/objects/maintenance.lock`.
**Alternatives considered:** rerun the jobs (forbidden: the failures are deterministic in kind); exclude `maintenance.lock` from the snapshot (hides a real decoy change).
**Evidence:** evidence/ci-fix-red.txt (2 failed on the pre-fix sources); evidence/ci-fix-green.txt (55 passed); `test_forge_gitlab_support.py` `NOT_READY_FETCHES`; `framework_installer_fixtures.py` `NO_AUTOMATIC_MAINTENANCE`.
**Supersedes:** none
**Artifacts touched:** test/forge_gitlab/ephemeral.py, test/test_forge_gitlab_support.py, src/payload/test/framework_installer_fixtures.py, src/payload/test/test_framework_installer_git.py
