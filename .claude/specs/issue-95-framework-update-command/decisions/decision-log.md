# Decision Log

## DL-001 — 2026-12-24T09:05:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one feature across a script's new verbs, two clients' command texts, the orchestrators' update run and a forge end-to-end check, with its design already decided.
**Driver:** Issue #95 Tier line; proportionality.md tier table.
**Alternatives considered:** L (rejected: one subsystem, decided design; re-tier up only if the caps cannot hold the ask).
**Evidence:** Issue #95 body, Tier line; docs/reports/framework-self-update-coordination-2026-12-20.md sections 3, 6, 7.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, prompt.md

## DL-002 — 2026-12-24T09:05:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** `skip` answers on the issue and closes it as won't-do; #93's `file` already reads a closed update issue for the tag as held/skipped, so nothing else is left behind.
**Driver:** Issue #95 open question 2.
**Alternatives considered:** A record in the settings file or the local result file (rejected: machine-local or a PR per skip; the forge is the shared state, section 5).
**Evidence:** Report section 5 "Skipping a release"; src/payload/scripts/framework_update_issue.py Filing (AC-5.4 of #93, its DL-008).
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2026-12-24T09:05:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The waiting label stays #93's `framework-update-awaiting-approval`; the needs-operator label is `framework-update-needs-operator`, created by `labels` beside the other three.
**Driver:** Issue #95 open question 3; continuous-work.md (naming is decided and recorded, never asked).
**Alternatives considered:** A generic `needs-operator` (rejected: the `framework-update-` prefix keeps every update label in one family and out of other workflows' label sets).
**Evidence:** src/payload/scripts/framework_update_issue.py label constants and the `labels` verb.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2026-12-24T09:05:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The shipped paths gate is put to the operator (Q-001, recommended: defer to the installer-engine work); the rest of the issue proceeds without it.
**Driver:** Issue #95 open question 1 and work item; installed projects keep no framework-file list (only this repository's config/toolchain.json), and the November report pairs the gate with the engine the issue puts out of scope.
**Alternatives considered:** Ship a list-based refusing gate now; ship a warning-only gate (both put to the operator).
**Evidence:** .claude/hooks/gate_toolchain_paths.py `_manifest`; prompts/update.txt step 7; docs/reports/framework-self-update-2026-11-29.md section 5.5 and its phase table; scripts/toolchain_manifest.py is not under src/payload.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, qa_log.md

## DL-005 — 2026-12-24T09:20:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The work item "approval accepted by a comment from the operator's account where the project has a separate fleet account" is deferred to #128 (ACC), recorded on #95 and #128 now; #95 ships the local `approve`/`skip` only.
**Driver:** No project can have a fleet account until #114 (K9 records the account mode) and #128 (the fleet token, `answerers`, the fleet login) land; ACC already owns comment answers, and the update issue is one more open question to it.
**Alternatives considered:** Ship now behind new default-off keys for approver logins and the fleet login (rejected: pre-empts ACC's unnamed settings, and an unknown-key schema makes a later rename a breaking change).
**Evidence:** docs/reports/fleet-implementation-plan-2026-12-20.md items ACC, K7, K9; docs/reports/fleet-keeper-design-2026-12-04.md decision 3 and its answer; src/payload/scripts/framework_settings.py `NAMESPACES`, `SCHEMA`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-006 — 2026-12-24T10:45:00Z — spec-author (recorded by issue-work-orchestrator) — phase:DESIGN

**Decision:** The operator's verbs are step classes under one abstract `OperatorStep` in the script; `approve`, `skip` and `fail` exit 18 when no update issue fits, and `take` refusing a needs-operator issue reuses 17 with its own line.
**Driver:** AC-2.3, AC-2.5, AC-5.3, AC-5.4; coding-standards.md items 9 and 10.
**Alternatives considered:** Ad-hoc functions per verb; a status 19; reusing 16.
**Evidence:** design.md D1, D6; src/payload/scripts/framework_update_issue.py `EXIT_WAITING`, `Taking._refusal`.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-007 — 2026-12-24T10:45:00Z — spec-author (recorded by issue-work-orchestrator) — phase:DESIGN

**Decision:** Order of writes: `approve` comments before it removes labels; `skip` closes PRs, deletes the branch, comments, closes, then records; `fail` labels and comments before it releases the claim.
**Driver:** A partial failure must leave a state the same verb can repeat, and never an open, unclaimed, takeable failed issue.
**Alternatives considered:** Labels first in `approve`; the issue closed first in `skip`; the claim released first in `fail`.
**Evidence:** design.md D4, D5, D6; #93 `Filing._skipped` (a closed update issue is a skip).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-24T10:45:00Z — spec-author (recorded by issue-work-orchestrator) — phase:DESIGN

**Decision:** `mode` pushes a detached worktree's commit to `settings-update-mode-<mode>-<UTC stamp>` with an absent-branch lease, runs the project's git hooks (bounded), opens the PR and never merges; `mode auto` in the command also approves the waiting release.
**Driver:** AC-3.1 to AC-3.3, AC-6.1; a `framework-update-*` name would read as an update PR (#93 `open_update_prs`).
**Alternatives considered:** A `framework-update-*` branch; a local branch; `--no-verify`; `mode auto` leaving the release waiting.
**Evidence:** design.md D9, D12; report section 3 "Changing a value".
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2026-12-24T10:45:00Z — spec-author (recorded by issue-work-orchestrator) — phase:DESIGN

**Decision:** The update run works in `.claude/worktrees/issue-<N>` on the fetched `framework-update-<tag>`, pins the taken tag, and re-reads its issue before the merge: closed or retitled means close the PR, delete the branch, release the claim; `hold-check` 11 or 13 means no merge, claim released, PR kept.
**Driver:** AC-4.2, AC-4.4 to AC-4.6; landing a PR that closes a retitled issue would read as a skip of the newer release (#93 AC-5.3, `Filing._skipped`); the claim-before-worktree gate checks only `issue-<N>` paths.
**Alternatives considered:** A tag-named worktree path; dropping `Refs #N`; reopening the issue after the landing; calling `fail` on a hold.
**Evidence:** design.md D11; src/hooks/gate_claim.py `ISSUE_RE`.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-010 — 2026-12-24T10:45:00Z — spec-author (recorded by issue-work-orchestrator) — phase:DESIGN

**Decision:** `/framework-update` is not a main-session command (no session rename, no `fail` subcommand); the hold issue is `Framework updates held` with `Origin: human-request`; the end-to-end check lives in new `forge_framework_update_ask.py` modules on both forges.
**Driver:** test/test_session_title.py `MAIN_SESSION_COMMANDS`; `framework-release` is the update issues' own value (#93 D1); the existing forge modules share state and skip the newest tag (#93 DL-018).
**Alternatives considered:** A main-session command; `Origin: framework-release` on the hold issue; new steps in the existing forge modules.
**Evidence:** design.md D7, D12, End-to-end check.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-24T11:40:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Round 1 applied all 12 distinct B findings; a landed update returned as `needs-rework` is returned work under delivery.md §5 (never `fail`); `fail --reason` is single-quoted with no `'`.
**Driver:** review/review-latest.md iteration 01 (devops B1, security B2, the other B groups).
**Alternatives considered:** `take` checking the trunk for the tag (kept a residual, #93's ledger row); a `--reason-file` option (a new argument).
**Evidence:** review/*/iteration-01.md; design.md D6, D11 items 7 and 8.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md, review/review-latest.md

## DL-012 — 2026-12-24T11:40:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Three C findings are declined as new scope and kept as residuals: the `url_refusals` guard on the update run's clone (security C1, in part), deleting a settings branch after a failed PR create (standards C2, devops C4), and GitHub's `not_planned` close reason on `skip` (best-practice C2).
**Driver:** proportionality.md "Scope freeze": a finding is fixed by restating or removing, never by adding a mechanism.
**Alternatives considered:** Applying each (a new guard, a new cleanup step, a new forge operation).
**Evidence:** design.md Residuals; review/security, review/standards, review/devops, review/best-practice iteration-01.md.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2026-12-24T13:10:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The design is approved at iteration 03: every lane READY with 0 A and 0 B; devops OPS-C6 (the `reverify` route under `verification: session` is RESOLVE's) is applied as a restatement with the tasks dispatch.
**Driver:** review-latest.md iterations 01 to 03; the tier-M cap of 4 design iterations was not reached.
**Alternatives considered:** A fourth delta pass for OPS-C6 alone (a C restating AC-4.7's first clause, not owed a review).
**Evidence:** review/spec-review-agent/iteration-02.md, review/test-architect/iteration-03.md, review/standards/iteration-02.md, review/best-practice/iteration-01.md, review/security/iteration-02.md, review/devops/iteration-03.md (each "Verdict: READY").
**Supersedes:** none
**Artifacts touched:** review/review-latest.md, decisions/decision-log.md

## DL-014 — 2026-12-24T14:20:00Z — issue-work-orchestrator — phase:TASKS_REVIEW

**Decision:** tasks.md is approved at tasks iteration 02, the delta run by test-architect alone, because both lanes' iteration-01 findings were applied verbatim from their proposed edits.
**Driver:** review/test-architect/tasks-iteration-02.md "Verdict: READY", 7 of 7 resolved; the tier-M cap of 2 tasks iterations is reached and not exceeded.
**Alternatives considered:** Re-running spec-review-agent as well (its B1 equals test-architect's B1, and the delta judged its C1, C2 and D1).
**Evidence:** review/spec-review-agent/tasks-iteration-01.md; review/test-architect/tasks-iteration-01.md and tasks-iteration-02.md.
**Supersedes:** none
**Artifacts touched:** tasks.md, review/review-latest.md, decisions/decision-log.md

## DL-015 — 2026-12-24T16:30:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Verify rework 1 adds the untested `mode` failure rows (V-1) and every C the lanes raised except two, which are declined: `WorktreeError` stays raised only for the temporary directory (a failed `git worktree add` keeps #93's `GitStepError`, same exit 1), and the line-wrapping preference STD-D1 is left as is.
**Driver:** review/adversarial-verifier/verify-01.md V-1 (REFUTED); review/standards/verify-01.md STD-C2, STD-D1; the other lanes READY.
**Alternatives considered:** Re-raising a failed `worktree add` as `WorktreeError` (no behaviour change, a second run of the slow unit file); rewrapping the setup prompts (phrase tests read those lines).
**Evidence:** `framework_update_issue.py` `ModeStep`, `WorktreeError`; CI run 51597492559 coverage of `ModeStep` (verify-01.md §5).
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-016 — 2026-12-24T17:20:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** VERIFY passes on rework 1; V2-1 and V2-2 (no test fails the temporary directory's removal or the worktree prune) go to the findings ledger, not into this change.
**Driver:** review/adversarial-verifier/verify-02.md: VERIFIED, 0 A, 0 B, V2-1 and V2-2 graded C; scope freeze (`proportionality.md`).
**Alternatives considered:** A third rework for two optional rows (another slow unit run; D9 names no failure handler for either).
**Evidence:** verify-02.md §3, §4 (M8 survived; M6, M7 killed); `docs/findings-ledger.md` row "update mode clean-up".
**Supersedes:** none
**Artifacts touched:** docs/findings-ledger.md, review/review-latest.md, evidence/REPORT.md

## DL-017 — 2026-12-24T16:05:00Z — issue-work-orchestrator — phase:CI

**Decision:** CI run 51616354579 on a667dcb (3 failures across 2 jobs → 2 root causes, both forge answers) gets no code change here: both causes become findings-ledger rows, and the next push's full run is the verdict.
**Driver:** GitHub answered `HTTP 502 Server Error` to `merge-pr 20` (forge_subcommands round trip); GitLab answered `404 Project Not Found` to the first two by-path reads of a project created seconds before (forge_ci_search), and the next 47 tests passed on it. a667dcb changed only evidence files, and the same code was green in run 51614700305.
**Alternatives considered:** A readiness wait in `test/forge_gitlab/ephemeral.py` `provision` (only a forge can prove it, and it widens this change); retrying 5xx in the wrapper transport (frozen out by UB-5); `rerun --failed-only` (it would leave the merged head without one full green run).
**Evidence:** `ci grep` of run 51616354579 (forge job `test_a_pull_request_round_trip`; forge-gitlab `test_ci_runs_lists_no_pipeline_for_a_filter[--workflow]`, `[--sha]`); `src/payload/scripts/github_api/transport.py` `_send` retries rate limits only.
**Supersedes:** none
**Artifacts touched:** docs/findings-ledger.md, decisions/decision-log.md
