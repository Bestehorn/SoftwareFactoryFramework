# Fleet keeper: implementation plan (2026-12-20)

**Scope.** The issue plan for implementing `docs/reports/fleet-keeper-design-2026-12-04.md`, whose §9 records the
operator's 16 decisions. All 49 issues were filed on 2026-12-20 (#89 is P; §10 maps every key). Method: three
independent breakdowns (dependency-first, risk-first, smallest usable release), one synthesis, two adversarial checks
(coverage and dependencies; tiers and repository facts), one revision that handled every finding of both checks (§8),
and a final adversarial check of the revision whose eleven findings are applied in place (§9).
Keys (P, SEL, X1, F1, …) are plan keys; an issue gets its tracker number when it is filed (§10).

**Filing all at once.** On 2026-12-20 the operator asked for every issue to be filed now through issue-intake, to be
picked up by a separate worker ("File ALL issues using the issue intake agent. They will be picked up separately by a
worker."). This supersedes filing in waves. No selection code this repository runs reads blocked-by links until SEL is
released and promoted here (`issue-work-orchestrator` SELECT steps 0-2), so the order is carried three ways: every body
opens with a `Blocked-by:` line naming the issues it waits for, which SELECT step 2 weighs when it judges dependencies
from the issue text; the native blocked-by edges, which SEL makes binding; and P's assignment to the operator, which
SELECT step 1 discards. The waves in §3 remain the work order, and their start conditions from wave 4 on are filed as
blocked-by edges (§10). Until SEL is promoted, the text line is the only guard selection reads (a residual).

## 1. How the issues are filed (all at once, 2026-12-20)

- Through issue-intake, one dispatch per issue: issue-filing-discipline.md makes intake the filing path, and the
  issue-filing-gate refuses a create call whose body lacks the provenance lines. Each dispatch has its own state
  directory (.claude/agent-state/issue-intake-agent/runs/fleet-<key>/), because parallel intakes once overwrote one
  shared resume_state.md (findings-ledger row 'issue-intake state'), and is given its section of this plan.
- Every body carries 'Origin: human-request', its 'Subject:' from this plan and 'Filing-rationale: HUMAN-REQUEST — the
  operator asked to file the implementation plan of docs/reports/fleet-keeper-design-2026-12-04.md'. There is no
  Spawned-from line. Each body also has a Tier line (P: 'Tier: n/a (tracking only)'), a 'Parent:' line naming P, a
  'Blocked-by:' line naming the issues it waits for, at most five WHERE citations (remaining areas go on the work
  items), at most five acceptance criteria and the plan's E2E line, all in at most 4,000 bytes.
- P is filed first and assigned to the operator, because SELECT step 1 discards an assigned issue. Every other issue is
  filed once every issue it is blocked by has a number, so its Blocked-by line names real numbers. Right after each
  create, before that dispatch ends, the issue gets its milestone, its sub-issue link to P and every blocked-by edge,
  through the wrapper's call verb (issues/update with milestone, issues/add-sub-issue, issues/add-blocked-by-dependency;
  the last two take the REST id, not the number).
- When every issue is filed, P's checklist lines are rewritten from '(filing)' to '#N', the questions and answers of §2
  are commented on P verbatim, and every body, milestone, parent link and edge is re-read and checked against §10.
- When an experiment's verdict changes a filed issue (X1: H1, G2, K2, CAP and the placement of V1 and V2; X3: K10's seed
  and the defaults; KR1: whether V1 applies to Kiro legs, stated in KR3), the experiment's worker records the verdict on
  P and revises those issues' bodies and edges before they are started; the experiment issues carry that as a work
  item.
- This repository merges directly, and Decision 8 limits only fleet workers. After S1 closes, tag the first fleet
  release, promote it here, and adopt the merge steward here before raising L above one.

## 2. Questions for the operator

**Q1.** The client-contract CI job (X1, later X3, KR1 and CX1) needs Amazon Bedrock model access to run a real claude
-p. How should it get that access?
- (Recommended) A repository secret that the job writes into a credentials file, never exported as a shell variable, the
  way the forge jobs handle SFF_TEST_TOKEN. The suite then runs on every PR that touches it and once a week.
- Run the contract suite only on a host where the standalone Claude Code CLI has its own Bedrock access, and never in
  CI. A client release that breaks the fleet is then caught only when someone runs the suite there, and X1's acceptance
  criteria change to match.
- Needed by: Before X1 starts (wave 1). Until the answer is in, X1 waits, and so does everything that depends on it (H1,
  F6, then K1 onward).

**Q2.** Must any project that runs the fleet in its first release live on GitLab?
- (Recommended) No. The first release supports GitHub projects, and GitLab support (GL) follows in the milestone after
  it.
- Yes. GL moves into the first release (wave 4, M2) and S1 waits for it, so the release lands later.
- Needed by: Before wave 4 (the first-release issues) is filed, which happens when X3 closes.

**The operator's answers (2026-12-20, verbatim):**

> 1. (I assume this refers to this project and not a project that uses this framework) Yes, we will need to set this up
> for this project. You will need to walk me through this once issues are filed. If I am not mistaken, the CI should
> run on AWS CodeBuild, so we should not have a lot of trouble accessing Bedrock.
> 2. No, generally gitlab, github as well as other git hosters should be possible. Ideally, we are agnostic to this
> except for the wrapper scripts. We support other hosters by offering different wrappers.

What follows from them. Q1: the client-contract job is this repository's own; every job of `.github/workflows/ci.yml`
runs on GitHub-hosted `ubuntu-latest` today, and the CodeBuild runner is the documented fallback
(`docs/codebuild-ci-backup-mechanism.md`), not this repository's runner. On 2026-12-21 the operator ruled out GitHub as
an identity provider on the AWS accounts, so X1's job runs on a CodeBuild runner project of its own and reaches Bedrock
through that project's service role, with no stored key (§11). Q2: GL stays after S1 (M3), and every keeper and
fleet-watch call reaches a forge through the project's wrapper, so a further git host is a further wrapper.

## 3. Work order (waves)

All issues are filed at once (§1); this table is the order of work. Each wave's condition from wave 4 on is filed as
blocked-by edges (§10); the wave 1 to 3 conditions were filing-safety conditions and need no edge.

| Wave | Issues | Originally filed when |
|---|---|---|
| Wave 1 | P, SEL, X1, F1, F2, F4 | Now. No issue in it depends on another, so nothing in it is selectable before a dependency lands, even though today's selection reads no blocked-by edges. Ask both operator questions in the same message; X1 is filed now and starts once the model-credential answer is in. |
| Wave 2 | F3, ST1, H1, F6 | Each line as soon as its own dependencies close: F3 when F2 and SEL close, ST1 when F2 closes, H1 when X1 and F4 close, F6 when X1 closes. No edge runs between them, so this wave does not rely on SEL being installed. Revise H1 from X1's verdicts before filing it. |
| Wave 3 | ST2, F5, G1, G2, K1, K2, K8, A1, K3, K4, K5, K6, K7, K9, C1, X3 | When every wave-1 and wave-2 issue is closed and a release carrying SEL has been tagged and promoted here with prompts/update.txt on a framework-update-* branch. Only then do the installed orchestrator and /work-issue skip an issue blocked by an open one, because a product change takes effect here only after promotion (project-specific.md rule 2); from then on the in-wave edges keep every blocked line unselectable. Before filing, revise G2 and K2 from X1's verdicts, and move V1 and V2 into this wave, with S1 then depending on V2, if X1 showed that a blocking Stop hook does not hold a claude -p turn (Decision 15 ships verify-on-exit and the server-side rules together in the first release that admits a partial-hook client). |
| Wave 4 | K10, W1, A2, A3, S1, V1 | When X3 and K7 have closed. M1 is then complete, and every wave-3 dependency of this wave is closed. Take K10's footprint seed and any corrected default from X3's results. If the operator's GitLab answer is yes, add GL here ahead of S1. |
| Wave 5 | CAP, ACC, GL, A4, V2, KR1 | When S1 closes. S1 closes M2, so the first fleet release can be tagged. GL is absent here if it moved into wave 4, and V1 and V2 are absent if X1 moved them into wave 3. |
| Wave 6 | KR2, KR3 | When KR1, V2 and V1 close; KR1's contract verdict sets Kiro's gate coverage, and so whether V1 applies to Kiro legs, before KR3's body is final. |
| Wave 7 | R1, R2, R3, R4 | When KR3 closes, so the Kiro texts R1 to R3 move are final and no issue still edits a rule, an agent, a command or a setup prompt. |
| Wave 8 | N1, N2, CX1, CX2, CX3 | When R4 and CAP close (Decision 16: Codex work starts after the shared source lands; N1 and CX3 extend CAP's runtime changes and caps). |

## 4. Milestones

**Tracking** (P). The backlog holds the plan in one place: P, assigned to the operator and marked 'Tier: n/a (tracking
only)', lists every child as '#N' once filed or '(wave k)' until then; filed children are its sub-issues with their
blocked-by edges, and no backlog loop selects P.

**M0 Proof and primitives** (SEL, X1, F1, F2, F3, F4, F5, F6, H1). No fleet code runs yet, but today's interactive
sessions gain the fleet's preconditions. Selection in both clients and /work-issue skips an issue with an open blocked-
by dependency or open sub-issues (effective here once a release carrying SEL is promoted). Claims are exclusive across
hosts and runs that share one login, on both forges, and framework comments carry a marker. Reviewed specs are pushed at
approval, siblings' in-flight specs are read, and every Remote Sync test-merges against sibling branches. Hooks start on
python3-only hosts, suite-slot waits are logged, and every Stop gate knows PARKED, with the host paths and one run-id
derivation in hooklib. The client-contract suite has pinned or refuted the headless Claude Code behaviour the keeper
rests on, and the e2e harness runs in CI. Order: SEL, X1, F1, F2 and F4 start at once; F3 follows F2 and SEL; H1 follows
X1 and F4; F6 follows X1; F5 follows F3, F4 and ST2.

**Steward throughput** (ST1, ST2). A failing PR no longer blocks the merge queue: it is retried alone beside the next
batch and leaves the queue on a second failure. Append-only shared files no longer serialise batches, the steward has
its first forge test, and several stacked batches land in flight. ST1 follows F2 (both edit merge_steward.py), and F5
waits for ST2 (both edit delivery.md).

**M1 One headless worker on one Windows host** (G1, G2, K1, K2, K3, K4, K5, K6, K7, K8, K9, A1, C1, X3). On the
operator's Windows host, /auto-work in a fleet-enabled sff-test project installs and starts the keeper. The keeper works
the backlog one issue at a time (L = 1) through headless Claude Code legs that claim their own issues. It admits
deterministically, parks every wait at no slot cost and resumes on the event, and takes answers through fleet.py answer.
It pauses the host on outages and stops, drains and hands over cooperatively. On a framework upgrade it fast-forwards
and restarts itself; it returns at sign-in and publishes the board. The e2e scenarios are green in CI, and the real-
client pilot X3 has exercised the leg texts and calibrated the stop bound and the footprint seed. This is an internal
checkpoint, not a release. Critical path: X1, H1, K1, K2, K3, K4, K6, X3.

**M2 First fleet release: several workers on several hosts** (K10, W1, A2, A3, S1). Each host sizes L from its spare
capacity, and a merge: direct project runs one worker across every host (Decision 8). Several hosts on Windows, Linux
and macOS share one backlog through rendezvous ordering, board leases and the fleet watch. The setup and update prompts
install all of it. The first fleet release is tagged and promoted into this repository with prompts/update.txt; this
repository runs one worker until it adopts the merge steward.

**M3 Spending controls, answers by comment and reach** (CAP, ACC, GL, A4). A project can switch on per-issue and daily
caps and the stop-all label, all off by default. With a fleet account, the operator answers questions by issue comment
from any device. The fleet runs on GitLab (GL moves into M2 if the operator's answer requires it), and the keeper runs
under WSL2 or in a container.

**M4 Kiro CLI worker** (V1, V2, KR1, KR2, KR3). Kiro CLI legs run beside Claude Code legs under a deterministic run
identity and V3 hooks, through a Kiro work-issue skill. Every release by a client that lacks a gate is corroborated on
the tracker before it counts. Filing provenance, required checks and CI rerunning every check bind every client on the
server side (Decision 15).

**M5 Shared instruction source** (R1, R2, R3, R4). Rules (with the CLAUDE.md template), agents and commands are written
once under clients/common/ and rendered into the Claude, Kiro and AGENTS.md/.agents layouts, with commands as Agent
Skills, so a rule change is one edit (Decision 16). Codex work may start.

**M6 Codex CLI worker** (N1, N2, CX1, CX2, CX3). Codex CLI legs join the fleet. They get run ids from the whole session
id, a client-neutral per-project state directory, managed Codex hooks proven by a contract test, a Codex setup prompt,
token-based caps and verify-on-exit.

## 5. The issues

### P — Track the fleet keeper implementation from first primitives to the Codex worker

Tier n/a (Tracking only: never specified or implemented itself; each child carries its own tier.) · Subject product ·
Tracking · Wave 1 · Depends on: none.

Track every child of the fleet keeper design as one checklist line per child key under milestone headings ('- [ ] F3
#N'); titles live in the sub-issues and in the plan. All children are filed at once through issue-intake (operator,
2026-12-20), each with a Blocked-by line and blocked-by edges that carry the work order, and are linked as
sub-issues. P is assigned to the operator at filing and carries 'Tier: n/a (tracking only)',
so SELECT step 1 discards it and no session specifies it. It records every experiment verdict that changes a child (X1,
X3, KR1) and the two operator questions with their answers verbatim. It also records why the §6 experiments that need a
built piece run inside their builds: §6.3 and §6.4 in A1, §6.4's stop bound, §6.5's ownership half and §6.7's peak
memory in X3; the automatic-restart-sign-on half of §6.3 cannot be staged by a test and is a residual the board reports
as observed or not.

Implements: §1; §9 (all 16 decisions).

Where:

- docs/reports/fleet-keeper-design-2026-12-04.md (the authority; §9 decisions)

Acceptance criteria:

- The parent shall carry one checklist line per child key under milestone headings, written '- [ ] <key> #<number>'.
- Every child shall be a sub-issue of the parent with its blocked-by edges, and its Blocked-by line shall name the same
  issues.
- When an experiment's verdict changes a child, the parent shall record the verdict and the lines or issues it changed.
- While the parent is open, it shall stay assigned to the operator and carry 'Tier: n/a (tracking only)'.
- The parent shall close only when every child is closed, or a line is recorded on it as dropped with its reason and its
  routing (fixed, one gated issue, or a findings-ledger row) at the time that decision is taken.

E2E: not applicable: tracking issue; it changes no file.

### SEL — Skip issues with an open blocked-by dependency or open sub-issues in backlog selection

Tier S (A bounded change of one component's selection instructions plus one text test; no new interface.) · Subject
product · M0 Proof and primitives · Wave 1 · Depends on: none.

SELECT in both clients' issue-work-orchestrator skips only in-progress, locked, queued and awaiting-verification issues
and judges dependencies from the issue text, so a filed issue blocked by an open one, or a tracking parent, can be
selected. For the shortlist only, read each candidate's blocked-by dependencies (GitHub `call issues/list-dependencies-
blocked-by`; GitLab `call plan#list-all-issue-links`, links of type is_blocked_by) and its sub-issues (GitHub `call
issues/list-sub-issues`), and skip a candidate with an open blocker or an open sub-issue. GitLab is settled here so SEL
stays tier S: links only, because the GitLab wrapper has no hierarchy query, and a GitLab tracking parent is kept out by
its assignment to the operator, as P is. /work-issue Step 1, and the named-issue path of /auto-work and /issues-work
(both clients), stop on such an issue with the SESSION verdict, naming the blocker, and never claim it. This serves
today's parallel interactive sessions and the fleet: K3 reuses the rule. It takes effect in this repository only after a
release carrying it is promoted, which is wave 3's filing trigger.

Implements: §3 Steady state (blocked-by edges read for the shortlist only); research §2 item 4 (LOAD_ISSUES fetches no
dependency edges).

Where:

- clients/claude/agents/issue-work-orchestrator.md (## SELECT)
- clients/kiro/agents/issue-work-orchestrator.md (## SELECT)
- clients/claude/commands/work-issue.md (Step 1)
- clients/claude/commands/auto-work.md, clients/claude/commands/issues-work.md and clients/kiro/prompts/auto-work.md
  (the named-issue path)
- test/test_selection_dependencies.py (new)

Acceptance criteria:

- When SELECT builds its shortlist, the orchestrator of each client shall read each shortlisted candidate's blocked-by
  dependencies and sub-issues through the wrapper, and no other issue's.
- If a shortlisted candidate has an open blocked-by dependency, then SELECT shall skip it and name the blocker in its DL
  entry.
- If a shortlisted candidate has an open sub-issue, then SELECT shall skip it as a tracking parent.
- When /work-issue N, or /auto-work or /issues-work given an issue number, reads an issue with an open blocked-by
  dependency or an open sub-issue, it shall not claim it and shall report it as a 'not started: blocked by #M' or 'not
  started: tracking parent' row of the SESSION verdict.
- A text test shall pin these rules in both orchestrators, in work-issue.md and in the three named-issue paths.

E2E: not applicable: instruction text only, pinned by test/test_selection_dependencies.py (K3's e2e scenario covers the
keeper's own use of the rule, not this text).

### X1 — Pin the headless Claude Code behaviour the keeper relies on with a client-contract suite

Tier M (A new committed suite, the shared installed-clone fixture and a CI job covering several assumptions; each
refutation is a plan change.) · Subject process · M0 Proof and primitives · Wave 1 · Depends on: none.

Before the Claude runtime is built, prove or refute the client behaviour it rests on with committed tests that drive a
real `claude -p` (never `--bare`) in a clone of an ephemeral sff-test-* repository with the framework installed by one
shared fixture: src/hooks/ copied to the clone's .claude/hooks/ and `hooks.py registration` written into its settings.
F6 reuses the fixture. The suite lives under its own pytest.ini with contract_*.py files, as test/forge does, because
pyproject's testpaths include test/. Its CI job reaches Amazon Bedrock through an AWS role and no stored AWS key (the
operator's 2026-12-20 answer: this project sets it up, walked through with the operator; on 2026-12-21 the operator
ruled out GitHub as an identity provider): the job runs on a CodeBuild runner project whose service role reaches the
steps through the container-credential variable the platform sets, which the workflow never sets, and the client's
Bedrock settings come from its `--settings` file (§11). The job runs on every PR touching test/client_contract/ or the
keeper package and on a weekly schedule, because Decision 10 leaves the client version floating. As the first issue to
add a workflow, X1 also reconciles project-specific.md's toolchain row with the manifest. A refuted assumption is
recorded in the decision log, appended to
the design note's §6 and commented on P with the lines it changes (H1, G2, K2, CAP, V1). The test is then rewritten to
assert what the amended plan relies on, never skipped.

Implements: §6.1; §6.2; §2 Hook check; §6.5 (token half); §6.7 (cost, usage, broken AWS profile); §8 client Claude Code
CLI.

Where:

- test/client_contract/ (new: pytest.ini collecting contract_*.py, conftest.py, schema fixtures)
- test/fleet_support/installed_clone.py (new: the shared installed-clone fixture F6 reuses; test/forge/ephemeral.py
  reused)
- .github/workflows/client-contract.yml (new: the client-contract job on the CodeBuild runner project, §11)
- .claude/rules/project-specific.md (its table names .github/workflows/ as toolchain while config/toolchain.json's
  not_installed note calls ci.yml the project's own; neither file is in the manifest)
- docs/reports/fleet-keeper-design-2026-12-04.md (dated results appended to §6)

Acceptance criteria:

- When a registered SINGLE_ISSUE run's Stop gate blocks under `claude -p`, the suite shall assert whether the turn
  continued (§6.1), and when a session started with `--session-id S` is resumed with `--resume S`, it shall assert that
  every hook saw S, that `runs/<S[:8]>/` was seeded once and not reseeded, and that `--settings` passed again took
  effect (§6.2).
- When a headless session starts without `--bare`, the suite shall record which hook-liveness signals appear
  (SessionStart hook events before `system/init`, the new run directory, the `.hook-decisions` line) and commit the
  stream and hook-payload shapes as schema fixtures, never raw transcripts.
- When a session runs on Amazon Bedrock, the suite shall assert whether the result carries `total_cost_usd` and usage,
  whether a resumed run reports the conversation's cumulative total, the quota tokens of a cold resume against a session
  that held the same wait, and the error category that broken AWS credentials produce.
- Every contract scenario shall run in a clone of its own ephemeral sff-test-* repository that the shared fixture
  installs the framework into, and delete that repository whether it passes or fails.
- If an assertion refutes the design, then the verdict shall be recorded in the decision log, the design note and on P
  before the issue closes, and the rewritten test shall keep running in the client-contract CI job.

E2E: The suite is itself the end-to-end check: real `claude -p` sessions against ephemeral sff-test-* repositories in
the new client-contract CI job, whose Bedrock role the operator sets up (answer recorded on P).

### F1 — Log suite-slot waits and export the slot lock primitive

Tier M (One shipped script, but two new interfaces other issues consume (the public lock pair K1 imports, the wait-
record format K10 reads) and its first test file.) · Subject product · M0 Proof and primitives · Wave 1 · Depends on:
none.

The capacity rule reads every wait for a suite slot, and the keeper's host lock and admit.lock should reuse the cross-
platform lock suite_semaphore.py already has. Append one host-local record per slot wait, and export the private
`_try_lock`/`_unlock` pair as a public primitive that `SuiteSlot` uses. Existing callers see no change. No test of
suite_semaphore exists today, so the new test file first pins today's behaviour.

Implements: §5.1; §4 Signals (suite-slot waits).

Where:

- src/payload/scripts/suite_semaphore.py (_try_lock, _unlock, SuiteSlot)
- src/payload/test/test_suite_semaphore.py (new)

Acceptance criteria:

- When a caller acquires a suite slot after waiting, suite_semaphore shall append one record with the label, the wait
  time and the outcome to its host-local wait log.
- When a slot is taken without waiting, suite_semaphore shall write no wait record.
- The module shall export a public lock and unlock pair that uses `msvcrt.locking` on Windows and `fcntl.flock`
  elsewhere, and `SuiteSlot` shall use it.
- While one process holds the exported lock on a file, another process's attempt to take it shall fail without blocking.
- The new test_suite_semaphore.py shall pin the run, status and selftest behaviour before the change, and
  `suite_semaphore.py selftest` shall pass after it.

E2E: test_suite_semaphore.py drives `suite_semaphore.py run` as two real processes contending for one slot and reads the
wait record (the CLI end to end, in CI's verify job).

### F2 — Mark every comment the framework writes with a hidden marker

Tier M (Three components post comments independently (the GitHub wrapper, the GitLab wrapper, the steward's own
GitHubAPI and GitLabAPI clients), and a new public reader per wrapper package is consumed by F3, K8 and ACC.) · Subject
product · M0 Proof and primitives · Wave 1 · Depends on: none.

Claim records and the board must tell a framework-written comment from a person's, even when both use one login. Add one
hidden marker (an HTML comment naming the framework, the same on both forges) to every issue, PR and MR comment the
wrappers and the merge steward post or edit, and give each wrapper package one reader for it. Answer detection does not
use the marker: under Decision 3 the author login decides, and a marked comment from an agent session the operator
steers still counts (ACC).

Implements: §5.3; D3.

Where:

- src/payload/scripts/github_api/transport.py, src/payload/scripts/gitlab_api/transport.py
- src/payload/scripts/github_api/commands/issues.py (cmd_comment_issue),
  src/payload/scripts/gitlab_api/commands/issue.py (comment_issue)
- src/payload/scripts/merge_steward.py (GitHubAPI and GitLabAPI pr_comment, issue_comment; last_landing, claim_started)
- src/payload/test/test_github_api_transport.py, src/payload/test/test_gitlab_api_transport.py,
  src/payload/test/test_merge_steward.py
- test/forge/, test/forge_gitlab/ (new marker tests)

Acceptance criteria:

- When either wrapper or the merge steward posts or edits a comment, the text shall carry the hidden marker exactly
  once.
- When a comment already carries the marker, the writer shall not add another.
- Each wrapper package shall expose one function that reports whether a comment body carries the marker.
- The steward's comment readers (`last_landing`, `claim_started`) shall parse marked comments as they parse unmarked
  ones, as test_merge_steward.py shows.
- The forge suites shall prove on an ephemeral sff-test-* repository and project that a posted comment keeps the marker
  and that the forge does not render it.

E2E: The forge suites post and read back a marked comment on ephemeral sff-test-* repositories and projects in the forge
and forge-gitlab CI jobs.

### F4 — Start every gate on hosts that have only python3

Tier M (Two hook registrations (the Claude exec-form one and the Kiro command strings) and the setup prompts, with a
design choice in where a per-host interpreter is recorded when the settings file is shared by every host.) · Subject
product · M0 Proof and primitives · Wave 1 · Depends on: none.

`registration_block` writes `"command": "python"`, only selftest falls back to python3, and the Kiro agents' hook
command strings and the setup prompts carry `python`, so on a macOS or Linux host with only python3 no gate starts. Mac
and Linux hosts are fleet hosts from the first release. Make the registered hooks start on such a host, resolved one way
for selftest, the Claude registration and the Kiro strings, and keep the Claude registration exec-form.
.claude/settings.json is tracked and shared by every host while settings.local.json is gitignored, so the spec settles
where the per-host interpreter is recorded. H1 follows F4 because both edit hooks.py.

Implements: §8 need 8.

Where:

- src/hooks/hooks.py (registration_block, _selftest_checks), src/hooks/hooklib.py (python_interpreter)
- clients/kiro/agents/*.json (hook command strings)
- prompts/setup-claude.txt, prompts/setup-kiro.txt (the hook command they install)
- src/hooks/tests/test_dispatcher.py

Acceptance criteria:

- When the project's registered hooks run on a host whose PATH holds only python3, every gate shall start.
- When the host has python on PATH, the registered hooks shall start exactly as they do today.
- Registration and selftest shall resolve the interpreter through one shared function, the Claude registration shall
  stay exec-form with no shell and no bash dependency, and the Kiro command strings shall use the same resolution.
- The setup prompts shall install hook commands that follow the same rule.
- The dispatcher suite shall run a registered gate with a PATH holding only python3 and with one holding only python.

E2E: test_dispatcher.py launches a registered gate as a real subprocess under a python3-only PATH and a python-only
PATH, in CI's verify job.

### F3 — Make issue claims exclusive across hosts with an ordered claim record

Tier M (Both wrappers' claim verbs, a new retire-by-host form and their forge tests, with a design choice in the record
format and the fallback primitive.) · Subject product · M0 Proof and primitives · Wave 2 · Depends on: F2, SEL.

Today GitHub's start-issue treats any claim by the same login as 'mine' and GitLab's issue release unassigns everyone,
so two hosts on one token can both hold an issue (findings-ledger row 'gitlab_api issue claim', promoted here). Make
each claim post a marked claim record (host, run id, time); a claim holds only while its record is the earliest live
one, and a release retires only its own record, by an edit or a dedicated verb, because `call` refuses `issues/delete-
comment` (DESTRUCTIVE_OPERATIONS in github_api/commands/call.py). Add a retire-by-host form (for example `release-issue
N --claim-host H`) that retires only the named host's records, for W1's fleet watch. Prove it with a concurrent race
test on both forges; if readers can disagree on the earliest record, switch to a forge-atomic primitive and record the
change on P. Follows F2 (marker reader, gitlab issue.py) and SEL (work-issue.md and the orchestrators).

Implements: §5.9 (ordered claim record); §2 Tracker (claim record); §3 A second host (exclusive claim); D3; D12;
findings-ledger row 'gitlab_api issue claim'.

Where:

- src/payload/scripts/github_api/commands/claim.py (cmd_start_issue, cmd_release_issue, cmd_claim_check)
- src/payload/scripts/gitlab_api/commands/issue.py (start_issue, release_issue, claim_check_issue)
- src/payload/test/test_github_wrapper_compat.py, src/payload/test/test_gitlab_wrapper_compat.py
- test/forge/forge_claim_race.py (new), test/forge_gitlab/forge_claim_race.py (new)
- clients/claude/commands/work-issue.md (Step 2), clients/claude/agents/issue-work-orchestrator.md and
  clients/kiro/agents/issue-work-orchestrator.md (SELECT claim)

Acceptance criteria:

- When several claimers sharing one login claim one issue concurrently, exactly one shall hold it, on GitHub and on
  GitLab, over repeated races in a forge test on ephemeral sff-test-* repositories.
- If an earlier live claim record of another host or run exists, then start-issue and issue start shall exit non-zero
  and leave that record, label and assignee untouched.
- When a claimer releases, the wrapper shall retire only that claimer's record, and the retire-by-host form shall retire
  only the named host's records, keeping every other claimant's record, label and assignee, and removing the in-progress
  label and the shared login's assignment when no live record remains, as the race test shows.
- claim-check shall exit 3 only when the issue is open with no live claim record, in-progress label or assignee, so the
  claim gate's contract is unchanged.
- The work-issue and orchestrator texts of both clients shall pass the host and the run id when they claim.

E2E: The new forge race tests run concurrent claimers and a retire-by-host release on ephemeral sff-test-* repositories
and projects in the forge and forge-gitlab CI jobs.

### ST1 — Stop a failing PR and append-only files from stalling the merge steward

Tier M (Planning and retry semantics of one component plus its first forge test, with a design choice in the exempt
set.) · Subject product · Steward throughput · Wave 2 · Depends on: F2.

Today a failed PR is re-queued with its original queue time (`after_red_train`, `retry_culprit_once`), so `plan` puts it
at the head of the next batch and a deterministic failure costs a whole round in which nothing lands. Retry a failed PR
alone in its own train beside the next batch, never at its head, drop it from the queue on a second failure, and stop
counting changes to append-only shared files as overlap in `plan`. The exempt set is a setting whose default is the
paths the project merges with git's union driver (.gitattributes: docs/findings-ledger.md, docs/lessons-learned.md,
docs/archive/*.md). The Decision 9 clarification also names the docs map, which is edited in place rather than appended,
so ST1's spec decides whether the default includes docs/forLLMConsumption.md and records that decision in its decision
log. The steward gets its first forge test (findings-ledger row 'forge S4 scope', promoted here). Follows F2, which
edits merge_steward.py's comment posting that the needs-rework return uses.

Implements: §5.10 (append-only files, failed PR retried alone); D9; findings-ledger row 'forge S4 scope'.

Where:

- src/payload/scripts/merge_steward.py (Steward.plan, Steward.after_red_train, STEWARD_DEFAULTS)
- src/payload/test/test_merge_steward.py
- templates/config/delivery.json.template
- clients/common/docs/delivery.md
- test/forge/forge_merge_steward.py (new)

Acceptance criteria:

- When plan builds a batch, changes to the configured append-only shared files shall not count as overlap.
- When a PR fails a train, the steward shall retry it alone in its own train beside the next batch, never at its head,
  while the other queued PRs keep landing.
- If a PR fails its solo retry, then the steward shall remove it from the queue and return it to its issue as needs-
  rework with the reason.
- The steward suite shall cover a deterministic culprit, a flaky culprit and a batch whose only overlap is an append-
  only file.
- A forge test on an ephemeral sff-test-* repository shall land a batch past a failing PR.

E2E: The new test/forge/forge_merge_steward.py lands a batch past a failing PR on an ephemeral sff-test-* repository in
the forge CI job.

### H1 — Release a parked fleet leg only while a live keeper owns it, and define the fleet's host paths in hooklib

Tier M (hooklib's release predicate, its callers, gate_issue_loop's own sequence and the run-identity contract, with a
design choice in how ownership is proven.) · Subject product · M0 Proof and primitives · Wave 2 · Depends on: X1, F4.

Let `Phase: PARKED` with a `PARKED_ON:` value release a turn only for a `MODE: SINGLE_ISSUE_FLEET` run whose session a
live keeper records as its own; QUEUED stays a non-release. Add the rule both to `run_is_released` (called by
gate_session_verdict, gate_stop_failure and supervisor `judge`) and to gate_issue_loop's own release sequence
(status_is_idle, is_substantive_escalation, phase_is_terminal, phase_is_handoff), preferably by making gate_issue_loop
call the shared predicate, and make gate_spec_stop and gate_no_idle_wait release the same leg. Put the fleet's host
paths in hooklib once, under a client-neutral host root rather than `~/.claude/fleet/` (§8 need 1): the ownership
record, the per-session stop file and the keeper heartbeat. Route every run-directory and counter derivation
(gate_session_register, resolve_run_dir, counter_path, those in hooks.py, supervisor's, and the `RUN_ID: {sid[:8]}`
repair text in gate_issue_loop) through one run-id function, so N1 is one edit. X1's verdicts shape it (if §6.1 is
refuted, H1 shrinks to the vocabulary and the ownership contract); it follows F4 because both edit hooks.py.

Implements: §5.4; §3 A leg parks and resumes (release rule); §6.5 (ownership half, adversarial); §8 need 1 (host half);
§8 need 2 (one derivation point); research §2 item 6 (one derivation point).

Where:

- src/hooks/hooklib.py (run_is_released, resolve_run_dir, counter_path; new host paths and run-id derivation)
- src/hooks/gate_issue_loop.py (its own release sequence), src/hooks/gate_session_verdict.py,
  src/hooks/gate_spec_stop.py, src/hooks/gate_no_idle_wait.py (the Stop gates)
- src/hooks/gate_stop_failure.py and src/hooks/supervisor.py (run_is_released callers),
  src/hooks/gate_session_register.py and src/hooks/hooks.py (run-directory derivations)
- clients/claude/docs/run-identity.md (§5)
- src/hooks/tests/test_stop_gates.py, test_hook_state_lib.py, test_session_verdict.py, test_no_idle_wait.py

Acceptance criteria:

- While a run's MODE is SINGLE_ISSUE_FLEET, its last Phase is PARKED with a PARKED_ON value, and a live keeper's
  ownership record names its session, every Stop gate (gate_issue_loop, gate_session_verdict, gate_spec_stop,
  gate_no_idle_wait) shall release the turn.
- If Phase is PARKED and the MODE is not SINGLE_ISSUE_FLEET, or the ownership record is absent, names another session,
  or its keeper's heartbeat is stale, then every Stop gate shall treat the run as unfinished.
- hooklib shall provide the host state root, the ownership-record, stop-file and heartbeat paths and one run-id
  derivation that every run-directory and counter derivation uses (gate_session_register, resolve_run_dir, counter_path,
  hooks.py, the supervisor, gate_issue_loop's broken-identity repair text), and none of them shall build these paths
  or slice a session id for them itself.
- run-identity.md §5 shall list PARKED, the PARKED_ON values and the fleet mode with the rule that releases them, and
  keep QUEUED a non-release.
- Adversarial gate tests shall refuse a forged or stale ownership record, a foreign session, a placeholder PARKED_ON, a
  bold-spelled field and a field inside a fenced block.

E2E: E2E: through K4's harness scenario (a fake leg parks and its real Stop gates release it while the keeper owns it,
in F6's e2e job) and X3 (the same with the real client); H1's own tests run the real gates through the dispatcher.

### F6 — Build the fleet end-to-end harness: a fake claude, ephemeral repositories and a CI job

Tier M (New test infrastructure (a fake client, scenarios and a CI job) with a design choice in how the fake runs the
real hooks.) · Subject process · M0 Proof and primitives · Wave 2 · Depends on: X1.

Every keeper issue adds its end-to-end scenario to this harness (always-test-e2e.md). Build a standard-library fake
`claude` that accepts the leg's flags, writes stream-json, runs the project's real registered hooks and follows a per-
test script, in a clone that X1's shared fixture installs the framework into. Scenarios live under their own pytest.ini
with e2e_*.py files, so pyproject's testpaths do not pull them into the default suite, and `run_checks.py --group e2e`
runs them in a new ubuntu-latest CI job. The job writes both forge test credentials (the GitHub one the forge job uses
and the GitLab one the forge-gitlab job uses) into credentials files, so later GitHub and GitLab scenarios need no
workflow edit. Follows X1, which builds the fixture; X1's job is its own workflow, so F6 is the first issue to edit
ci.yml.

Implements: §5.8.

Where:

- test/e2e/ (new: pytest.ini collecting e2e_*.py, conftest.py, fake_claude.py)
- test/fleet_support/installed_clone.py (X1's fixture, reused)
- src/payload/scripts/run_checks.py (existing e2e group, which runs test/e2e; unchanged)
- .github/workflows/ci.yml (new e2e job beside them)

Acceptance criteria:

- The fake client shall accept `-p`, `--session-id`, `--resume`, `--output-format stream-json`, `--verbose`,
  `--settings` and `--max-turns`, write stream-json events, and run the project's registered SessionStart, PreToolUse
  and Stop hooks with the documented payload shapes.
- The fake shall follow a per-test script: finish, park on an event, ask a question, hang, exit with a given API-error
  category, or run with its Stop gate disabled.
- Each e2e scenario shall create its own sff-test-* repository with X1's installed-clone fixture and delete it whether
  it passes or fails.
- The default test run shall not collect the e2e scenarios, and `run_checks.py --group e2e` shall run them.
- CI shall run the e2e group in its own job with both forge test credentials, and the report job shall fail unless that
  job succeeded.

E2E: The harness is the end-to-end check: its first scenario starts the fake client in an installed clone and asserts
that the real SessionStart and Stop hooks ran, in the new e2e CI job.

### ST2 — Run several stacked merge-steward batches in flight

Tier M (Batch scheduling of one component, with design choices in stacking and rebuild.) · Subject product · Steward
throughput · Wave 3 · Depends on: ST1.

`tick` plans a new batch only when `finish` reports none in flight, so one batch runs at a time. Let several batches run
in flight, each built on the previous batch's last train (speculative stacking), so every landed state is still a state
CI tested, and rebuild a batch whose predecessor lands only in part. The number in flight is a setting, default two
(Decision 9), bounded by the project's CI concurrency. F5 waits for ST2 because both edit delivery.md.

Implements: §5.10 (several stacked batches); D9.

Where:

- src/payload/scripts/merge_steward.py (Steward.tick, Steward.finish, Steward.plan, STEWARD_DEFAULTS)
- src/payload/test/test_merge_steward.py
- templates/config/delivery.json.template, templates/ci/github-merge-steward.yml.template, templates/ci/gitlab-
  delivery.gitlab-ci.yml.template
- clients/common/docs/delivery.md
- test/forge/forge_merge_steward.py

Acceptance criteria:

- While fewer batches than the in-flight setting are running, the steward shall plan the next batch on top of the newest
  batch's last train.
- When all trains of a batch are green and its predecessor landed in full, the steward shall land it, and it shall land
  only commits CI tested exactly.
- If a predecessor batch lands only in part, then the steward shall rebuild every batch stacked on it before landing any
  of them.
- When the in-flight setting is one, the steward shall behave as it does today.
- The steward suite shall cover two stacked batches landing in full and a partial landing that forces a rebuild, and a
  forge test shall land two stacked batches.

E2E: test/forge/forge_merge_steward.py lands two stacked batches on an ephemeral sff-test-* repository in the forge CI
job.

### F5 — Push the reviewed spec at approval, read sibling specs and test-merge against sibling branches at every Remote Sync

Tier M (Command, agent and rule texts of both clients and their setup-prompt copies, with design choices in how sibling
branches are found and a conflict handled.) · Subject product · M0 Proof and primitives · Wave 3 · Depends on: F3, F4,
ST2.

At spec approval a worker pushes its issue branch with the reviewed spec and opens no PR, replacing Step 5's 'Do NOT
push it on its own' (Decision 4). While CI-OUTAGE MODE is declared the early push is skipped and the spec rides the
batch push, because the pre-push hook would run the full suite for it. While writing its spec and design the worker
reads the specs on pushed in-flight issue branches whose footprint overlaps its own (Decision 4: other workers read in-
flight specs from the remote branches). Every Remote Sync runs `git merge-tree --write-tree` against each other pushed
in-flight issue branch and deals with a conflict before the branch is queued or merged (Decision 5). Today's parallel
interactive sessions gain this as much as fleet legs. The push-once rule and remote-ci-must-pass name the spec push as
their one exception. Follows F3 (work-issue.md, the orchestrators), F4 (setup prompts) and ST2 (delivery.md).

Implements: §5.6 (Step 5 early push, Remote Sync merge-tree); §3 A second host (in-flight specs read); D4; D5 (worker
side); D12.

Where:

- clients/claude/commands/work-issue.md (Step 5, Remote Sync)
- clients/claude/commands/auto-work.md, clients/kiro/prompts/auto-work.md, clients/claude/agents/issue-work-
  orchestrator.md, clients/kiro/agents/issue-work-orchestrator.md (Remote Sync)
- clients/claude/rules/ci-owns-the-test-suite.md
- prompts/setup-claude.txt and prompts/setup-kiro.txt (their Remote Sync passages, the Kiro ci-owns steering copy and
  the remote-ci-must-pass copies)
- clients/common/docs/delivery.md; test/test_remote_sync_texts.py (new)

Acceptance criteria:

- When a spec passes review at Step 5, the worker shall commit it and push the issue branch without opening a PR or MR,
  except while CI-OUTAGE MODE is declared, when it shall push nothing until the batch push.
- While a worker writes its spec and design, it shall read the specs on pushed in-flight issue branches whose footprint
  overlaps its own and record the relevant ones in its spec's decision log.
- When a worker runs Remote Sync, it shall run `git merge-tree --write-tree` of its branch against the pushed branch of
  every other open claimed issue, record each result in its run state, and resolve a conflict through code-merge-
  reviewer or re-sequence before its branch is queued or merged, noting it on its issue.
- The push-once rule and remote-ci-must-pass, in the client rule file and every copy in both setup prompts, shall name
  the spec-approval push as the one push that is not a batch boundary and starts no CI wait, and the delivery doc shall
  state that on GitLab whether that push starts a branch pipeline is a per-project setting.
- A text test shall pin the early push, the sibling-spec reading and the merge-tree check in every Claude and Kiro text,
  setup prompts included, that describes Step 5 or Remote Sync.

E2E: E2E: through X3 (the real-client pilot asserts the spec-approval push and a recorded Remote Sync test-merge on an
sff-test issue).

### G1 — Give the gates a fleet mode and add a cooperative fleet stop gate

Tier M (Three gates of the hook runtime gain fleet branches and one gate is new, with a design choice in what the stop
gate still allows.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on: H1.

For a live fleet leg, gate_reinject and gate_issue_loop tell the leg to park at its waits and that the keeper, not the
leg, fast-forwards the checkout, and they ask for no watchdog. gate_stop_failure prints nothing and records; for a
keeper-owned run it still records the failure but writes no supervisor resume request, because the keeper resumes the
leg itself and two drivers must not resume one session. A new PreToolUse fleet stop gate refuses further tool calls with
'park now' while the keeper's stop file for the session exists, the cooperative stop channel. gate_claim stays as it is:
under Decision 11 the leg claims its own issue, so claim-check exits 0 as it does today.

Implements: §5.5 (gate branches and their texts test; the gate_claim branch is superseded by Decision 11); §5.2
(/supervise stays for desktop sessions); §3 Stopping a leg (stop gate); §3 A framework upgrade (gate texts); §3 API
errors and outages (failure recorded for the keeper).

Where:

- src/hooks/gate_reinject.py, src/hooks/gate_issue_loop.py (injected and refusal texts)
- src/hooks/gate_stop_failure.py (resume request)
- src/hooks/gate_fleet_stop.py (new)
- src/hooks/tests/test_reinject.py, src/hooks/tests/test_stop_gates.py
- src/hooks/tests/test_fleet_gates.py (new)

Acceptance criteria:

- While a run is a live fleet leg, no text that gate_reinject or gate_issue_loop injects or refuses with shall contain
  `wait-landed`, `CronCreate` or `merge --ff-only`, as a test asserts.
- While a keeper's ownership record names the session, gate_stop_failure shall record the failure in the run's
  stop_failure.json and write no supervisor resume request.
- While the stop file for a fleet session exists, the fleet stop gate shall refuse every tool call except writing the
  run's own state file and the commit and push of its issue branch, with a reason that tells the leg to park on drain.
- When the checkout's framework is stale during a fleet leg, gate_reinject and gate_issue_loop shall tell the leg to
  park at its next wait instead of fast-forwarding.
- If no fleet ownership record names the session, then every gate shall decide exactly as it does today, as the existing
  tests show.

E2E: E2E: K6's stop-park-resume scenario in F6's e2e job runs the real fleet stop gate under the fake client, and X3
asserts a real leg parks within the stop bound.

### G2 — Write the fleet leg into /work-issue and /continue-work

Tier M (Two commands, the orchestrators' lock rule, the always-loaded rules and their setup-prompt copies, with a design
choice in the rule carve-outs.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on:
H1, X1, F5.

Add a 'Fleet leg' section for `/work-issue N --fleet`: the leg claims N itself under its own run id through Step 2
(Decision 11); at the PR CI, merge-queue, trunk and approval waits it appends `Phase: PARKED` and `PARKED_ON:` and ends
with its SESSION verdict; a question goes on the issue; and it makes no watchdog, session-title or archive call.
`/continue-work` accepts `[fleet] <event>` and resumes the parked step. A parked leg has no live process, so Step 2 and
the orchestrator's lock rules treat the lock of a PARKED leg that a live keeper owns as live. Each always-loaded rule
that prescribes a wait, in clients/ and in both setup prompts (remote-ci-must-pass and the Kiro steering copies
included), gets a one-line fleet carve-out pointing at the park. X1's verdicts shape it: if a cold resume costs more
than holding the wait, the PR CI wait stays in-session. Follows F5 on the shared texts.

Implements: §5.6 (Fleet leg, continue-work [fleet]); §5.5 (command texts test); §3 A leg parks and resumes (leg side);
§3 A worker needs an answer (leg side); D11.

Where:

- clients/claude/commands/work-issue.md (new Fleet leg section; Step 2 lock liveness), clients/claude/commands/continue-
  work.md
- clients/claude/agents/issue-work-orchestrator.md, clients/kiro/agents/issue-work-orchestrator.md (lock liveness of a
  parked fleet leg)
- clients/claude/rules/continuous-work.md, parallel-by-default.md, native-tools-over-shell.md, ci-owns-the-test-suite.md
- prompts/setup-claude.txt and prompts/setup-kiro.txt (the copies of those rules, the Kiro steering copies and remote-
  ci-must-pass); clients/common/docs/delivery.md
- test/test_fleet_leg_texts.py (new), test/test_session_title.py

Acceptance criteria:

- When `/work-issue N --fleet` reaches a PR CI, landing, trunk or approval wait, the leg shall append `Phase: PARKED`
  with the matching `PARKED_ON:` value and end its turn with its SESSION verdict.
- When a fleet leg needs an answer, it shall post the question on its issue, add needs-answer, record AWAITING_USER,
  keep its claim and branch, and park on answer.
- When `/continue-work [fleet] <event>` resumes a parked leg, the leg shall continue from the step recorded for that
  event.
- While a lock's run is a PARKED fleet leg that a live keeper's ownership record names, Step 2 and the orchestrator's
  SELECT shall treat that lock as live and never reclaim it.
- A text test shall assert that the Fleet leg names no `wait-landed`, `CronCreate`, `merge --ff-only`, session-title or
  archive call, that every always-loaded rule that prescribes a wait and each of its setup-prompt copies names the fleet
  park, and that `/work-issue N` without `--fleet` keeps its steps, test_session_title.py included.

E2E: E2E: through X3 (the real-client pilot parks a leg on its PR's CI and resumes it with `/continue-work [fleet]`).

### K1 — Build the keeper core: fleet.py keep, the tick loop and its rebuildable state

Tier L (The foundation of a new subsystem (proportionality L): the tick loop and rebuildable state, three interfaces (OS
adapter, WorkerRuntime, forge client) and the release-skew and import decision its spec settles.) · Subject product · M1
One headless worker on one Windows host · Wave 3 · Depends on: F1, H1, F6.

Build `python scripts/fleet.py keep|tick|status`: one keeper per host for all its projects behind the host lock (F1's
primitive, at H1's host root), a heartbeat every tick, a tick every minute and at each leg exit, a forge pass on the
design's cadence or at once after a leg exits (§3 Steady state), an internal deadline, and a safe mode after repeated
failing ticks. Every decision is re-derived from the tracker and the run files; per-project state (an issue cache and
events.jsonl) is rebuildable; the STOP, DRAIN and PAUSE files are honoured. OS work, the client and the forge sit behind
interfaces: an OS adapter chosen by `sys.platform` (a POSIX process-group baseline and a null adapter for tests), a
WorkerRuntime, and a forge client with GitHub first. The keeper calls no model. Subcommands, tick stages, adapters and
forge clients are modules the core discovers, as hooks.py discovers gate_*.py, so a later issue adds its own module and
edits no module another open issue owns. The spec settles which installed copy is the host's keeper when projects sit on
different releases, and how it imports hooklib and supervisor from the installed hooks.

Implements: §1; §2 Keeper; §2 Tick; §3 Steady state (forge-pass cadence); §5.7 (keep, tick, status); §8 The keeper is
not a Windows program; §8 adapter Process tree (POSIX process-group baseline); §8 need 3 (WorkerRuntime interface); D1;
D7 (deterministic patrol, rebuildable log).

Where:

- src/payload/scripts/fleet.py (new entry point)
- src/payload/scripts/ (new keeper package; its name is settled by the spec, with github_wrapper.py beside github_api/
  as the precedent)
- src/payload/test/test_fleet_keeper.py (new)
- test/e2e/ (keeper scenario)

Acceptance criteria:

- When `fleet.py keep` starts while another keeper holds the host lock, it shall exit without running a tick.
- While running, the keeper shall tick every minute and at each leg exit, run a forge pass on the design's cadence or at
  once after a leg exits, write its heartbeat every tick, honour the host STOP, DRAIN and PAUSE files, and abandon a
  tick that passes its internal deadline.
- If ticks fail repeatedly, then the keeper shall enter safe mode (status only) and leave it after the configured number
  of healthy ticks.
- When a project's fleet state is deleted, the next tick shall rebuild it from the tracker and the run files and change
  no claim.
- The keeper shall import only the standard library and the framework's own modules and discover its subcommands, tick
  stages, adapters and forge clients as modules, and the e2e harness shall show it start, tick, print `fleet.py status`
  and stop on an empty backlog.

E2E: F6's e2e job: the keeper starts in an installed clone, ticks, prints `fleet.py status` and stops on an empty
backlog.

### K2 — Launch and resume Claude Code legs headless through the WorkerRuntime

Tier M (The reference client runtime and its settings template, with design choices in stream parsing and the hook
check.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on: K1, X1.

Implement the Claude WorkerRuntime from the stream and hook shapes X1 recorded: start a leg as `claude -p '/work-issue N
--fleet'` in the main checkout with a uuid4 `--session-id` (redrawn while its run directory exists), resume it with
`--resume S`, and parse stream-json. Every launch passes `--output-format stream-json --verbose --settings <fleet
settings> --max-turns <cap>` and never `--model`, `--permission-mode`, `--permission-prompts` or `--bare`, so the
client's own configuration decides model and permissions (Decisions 10 and 13). The fleet settings carry the retry
watchdog, its per-request bound, a lowered output-token limit and a transcript retention past the longest park (§8
Claude Code CLI row), which is not a permission key. The keeper writes H1's ownership record for the leg, holds a per-
session lock, aborts a leg whose hooks did not load, and records the model, client version and cumulative cost each run
reports.

Implements: §2 Leg; §2 Fleet settings; §2 Hook check; §2 Session ids; §4 Accounting (recording); §8 need 3 (Claude); §8
client Claude Code CLI (transcript retention past the longest park); D2; D10; D13; research §2 item 6.

Where:

- src/payload/scripts/ keeper package (Claude runtime module, new)
- templates/fleet/ (new: Claude fleet settings template)
- src/payload/test/test_fleet_runtime_claude.py (new)
- test/e2e/fake_claude.py (aligned with X1's schema fixtures)

Acceptance criteria:

- When the keeper starts or resumes a leg, the command line shall carry `--session-id S` or `--resume S`, `--output-
  format stream-json`, `--verbose`, `--settings` with the fleet settings and `--max-turns`, and none of `--model`,
  `--permission-mode`, `--permission-prompts` or `--bare`, and the fleet settings shall hold the retry watchdog, its
  per-request bound, a lowered output-token limit and a transcript retention past the longest park, and no permission
  key.
- If a leg shows none of the hook-liveness signals X1 established or no new run directory appears, then the keeper shall
  stop the leg and report its hooks as not loaded.
- While a session's lock is held, the keeper shall start no second process for that session, and it shall write the
  ownership record before the leg's first turn.
- When a leg exits, the runtime shall report its result class (finished, error by category, stopped on permission
  denials), the cumulative cost and usage, and the model and client version, and the keeper shall report, without
  changing it, a configured model that cannot run unattended in the configured permission mode.
- The e2e harness shall start a fake leg with `--session-id`, resume it with `--resume`, and abort a fake leg whose
  hooks are disabled, with the fake emitting the shapes X1 recorded.

E2E: F6's e2e job: start, resume and hooks-not-loaded abort of a fake leg in an installed clone; X3 repeats the launch
with the real client.

### K8 — Publish the fleet-status board and the fleet labels

Tier M (A new tracker surface with a per-host lease that other hosts and the fleet watch read, and a row-registration
interface.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on: K1, F2.

Create the needs-answer and fleet-drain labels and the fleet-status board issue once per project through the wrapper.
Each pass, each host edits only its own marked board comment, whose heartbeat is that host's lease. The board shows the
keeper's own state (running, safe mode, STOP, DRAIN, PAUSE) and the rows other keeper modules register, each added by
the issue that produces its data: legs and phases and legs blocked by client settings (K4), a host pause (K5), open
questions (K7), client coverage and version (K9), L and its reason (K10), and each OS's reboot guarantee (A1, A2, A3). A
producer adds its row without editing the board module.

Implements: §2 Tracker (board, labels); §3 A second host (own board comment as lease); §8 reboot guarantee stated on the
board (row mechanism); D12; D15 (client coverage row mechanism).

Where:

- src/payload/scripts/ keeper package (board module, new)
- src/payload/test/test_fleet_board.py (new)
- test/e2e/ (board scenario)

Acceptance criteria:

- When the board is ensured, the keeper shall create, once, the needs-answer and fleet-drain labels and the fleet-status
  board issue, and reuse them afterwards.
- Each pass, a host shall edit only the board comment that carries the marker and its host id, and that comment's
  heartbeat shall be the host's lease.
- The host comment shall show the keeper's state (running, safe mode, STOP, DRAIN, PAUSE) and every row another keeper
  module registers, with no change to the board module when a row is added.
- If an update would touch another host's comment, then the keeper shall refuse it.
- The e2e harness shall show a pass publishing the board.

E2E: F6's e2e job: one pass creates the labels and the board on the scenario's ephemeral repository and edits only its
own host comment.

### A1 — Run the keeper on Windows: logon task, Job Object, keep-awake, console and sampler

Tier M (One OS's four adapters and a task template behind K1's interfaces.) · Subject product · M1 One headless worker
on one Windows host · Wave 3 · Depends on: K1, K8.

Implement the four adapters for Windows: one logon task (InteractiveToken, at sign-in and on a periodic heartbeat check
that starts or replaces a dead or hung keeper, WakeToRun, battery starts) that needs no administrator and stores no
password; a Job Object with KILL_ON_JOB_CLOSE per leg; an execution state that blocks idle sleep while any issue is in
flight; a console of the keeper's own; and a ctypes sampler that also reads each leg's peaks from its job (the numbers
K10 learns from). Experiment §6.3 becomes a selftest check that runs the task on demand. The automatic sign-on after a
Windows Update restart, which no test can stage, is recorded through the keeper's start trigger, and the board row says
whether it has been observed, beside the Windows reboot guarantee.

Implements: §2 Logon task; §2 Keeper (Job Object, execution state, owns a console); §3 Reboot and sleep (WakeToRun,
battery starts); §4 Signals (Windows); §6.3; §6.4 (job kill); §8 adapter Autostart (Windows); §8 adapter Keep awake
(Windows); §8 adapter Process tree (Windows); §8 adapter Host sampler (Windows); §8 reboot guarantee (Windows row); D14.

Where:

- src/payload/scripts/ keeper package (Windows adapter module, new)
- templates/fleet/ (new: logon task definition)
- src/payload/test/test_fleet_windows.py (new)
- .github/workflows/ci.yml (new windows-latest job, after F6's)

Acceptance criteria:

- When install registers autostart on Windows, it shall create exactly one logon task with an interactive token, a sign-
  in trigger, a periodic heartbeat check, WakeToRun and battery starts, and no stored password, no boot trigger and no
  administrator right.
- When selftest runs the registered task on demand, it shall fail unless Git Bash, the AWS profile and the project's
  credentials/ were reachable from inside the task (§6.3).
- When a leg's Job Object is closed, no process of its tree shall survive, as a test on a Windows CI runner shows
  (§6.4).
- While any issue is in flight, active or parked, the keeper shall hold an execution state that prevents idle sleep and
  release it when none is, and it shall run with a console of its own.
- The keeper shall record its start trigger and the host's boot time and show on the board the Windows reboot guarantee
  and whether an unattended restart start has been observed, and the sampler shall read CPU, available memory and commit
  through GetSystemTimes, GlobalMemoryStatusEx and GetPerformanceInfo, and each leg's peak memory, CPU seconds and
  process count from its job.

E2E: The new windows-latest CI job runs the adapter tests, including a Job Object kill of a real process tree (§6.4);
the Windows Update restart start cannot be staged by a test and is a residual the board reports.

### K3 — Admit issues deterministically in the design's order

Tier M (The keeper's selection and reconciliation, with a design choice in the overlap test and a filter-registration
interface.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on: K2, F3, F5, SEL.

Each forge pass, read STOP, the project's labels and `call rate-limit/get`, reconcile, and admit in a fixed order: due
resumes, then needs-rework and needs-closeout, then at most one new issue chosen by priority labels and age. A candidate
waits while its named paths overlap the changed files of pushed in-flight branches or the paths the in-flight issues'
bodies name (append-only files excluded, as in the steward), or while SEL's rule skips it (an open blocked-by dependency
or open sub-issues, read for the shortlist only). Under Decision 11 the keeper selects and passes only the issue number
and ids to the leg, never issue text, and the leg claims the issue itself through the ordered claim record under its own
run id; a lost claim sends the keeper to the next candidate. Admission filters and orderings are discovered modules, so
K10, W1 and CAP add theirs without editing this one.

Implements: §3 Steady state (admission order); §3 Reboot and sleep (reconcile before admission); D5 (keeper side:
overlapping issues wait); D11.

Where:

- src/payload/scripts/ keeper package (admission module, new)
- src/payload/test/test_fleet_admission.py (new)
- test/e2e/ (admission scenario)

Acceptance criteria:

- When a forge pass runs, the keeper shall admit due resumes first, then needs-rework and needs-closeout issues, then at
  most one new issue chosen by priority labels and age.
- When a candidate's named paths overlap the changed files of an in-flight issue's pushed branch or the paths that
  issue's body names, or it has an open blocked-by dependency or open sub-issues, the keeper shall not admit it while
  that holds.
- The keeper shall put only the issue number and ids into a leg's prompt and leave the claim to the leg, and when a leg
  reports its claim lost, the keeper shall admit the next candidate.
- When the keeper starts after a reboot, a sign-out or a crash, it shall admit nothing until the tracker's claims match
  its local records.
- The e2e harness shall show one issue admitted and started as a fake leg that claims it, while an overlapping candidate
  and a blocked candidate are held back.

E2E: F6's e2e job: one admission, the fake leg's own claim, and an overlapping and a blocked candidate held back, on an
ephemeral repository.

### K4 — Act on every leg exit and resume parked legs when their event arrives

Tier M (The keeper's exit and watch paths, reusing supervisor.judge, with a design choice in batching the watches and a
handler-registration interface.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on:
K3, G2, K8.

At each leg exit read the run's last fields by the hooklib rules: DONE or HANDED_OFF closes the record, PARKED records a
watch on its PARKED_ON event and frees the slot, and an unreleased exit schedules a resume with `supervisor.py`
`judge`'s backoff, called with H1's new arguments. A leg stopped on permission denials is shown on the board as blocked
by the client's settings and not retried; repeated clean exits without progress become needs-answer. Each forge pass
checks the watches (CI and trunk runs through the wrapper; parked PRs with one batched check-landed where the project
runs the merge steward, since merge_steward.py is not installed in a merge: direct project; approvals) and resumes due
legs with `/continue-work [fleet] <event>`. Park kinds and exit classes dispatch through handlers other modules register
(K5, K6, K7, V1), and the board's legs-and-phases row is K4's.

Implements: §3 A worker finishes; §3 A leg parks and resumes (keeper side); §3 Steady state (batched check-landed); §3
Reboot and sleep (interrupted legs); §5.2; D2 (resume by session id); D13 (denials shown as blocked, not retried); D14
(a sign-out is an interruption).

Where:

- src/payload/scripts/ keeper package (exit and watch modules, new)
- src/hooks/supervisor.py (judge, called with H1's new arguments; not edited)
- src/payload/test/test_fleet_exits.py (new)
- test/e2e/ (park, resume and landing scenarios)

Acceptance criteria:

- When a leg exits, the keeper shall close the record on DONE or HANDED_OFF, record the watch and free the slot on
  PARKED, and schedule a resume with judge's backoff when the run is unreleased, and the board shall list each leg's
  issue and phase.
- If a leg stopped on permission denials, then the keeper shall show it on the board as blocked by the client's settings
  and not retry it; if it repeatedly exits cleanly without progress, then the keeper shall add needs-answer.
- When the event a leg parked on appears on the tracker, the keeper shall resume that session with `/continue-work
  [fleet] <event>` in the next forge pass, checking a merge: steward project's parked PRs with one batched check-landed.
- When a leg was interrupted by a reboot, a sign-out or a keeper restart, the keeper shall resume it without counting a
  failed attempt.
- The e2e harness shall show a leg parked on its PR's CI, resumed when the run ends and closed on DONE, and, in a clone
  with the merge steward installed, a leg parked on landing #PR resumed once check-landed reports it landed.

E2E: F6's e2e job: park on CI, resume, close on DONE, and park on landing resumed through check-landed in a steward
clone.

### K5 — Pause the host on shared failures and back off per issue

Tier M (The keeper's error policy across several failure categories, with a design choice in pause kinds.) · Subject
product · M1 One headless worker on one Windows host · Wave 3 · Depends on: K4, K8, K9 (its `--bare` probe; added
2026-12-22).

Map the runtime's error classes to the §3 policy through an exit handler registered with K4. Two legs failing in one
category, or a failing `--bare` credential probe, set a host PAUSE that probes with a capped backoff and consumes no
per-issue attempt. Authentication and cloud-credential failures, including the broken-profile shape X1 recorded, pause
the host until the credential works again, and billing_error or account_on_hold stop the fleet. Push and forge
credential failures pause the host and are shown once on the board (K5's row), and per-issue backoff counts only while
other legs succeed.

Implements: §3 API errors and outages; §5.2 (judge's backoff per issue); §6.7 (broken-profile path, policy).

Where:

- src/payload/scripts/ keeper package (errors module, new)
- src/payload/test/test_fleet_errors.py (new)
- test/e2e/ (pause scenario)

Acceptance criteria:

- When two legs fail in one error category, or the credential probe fails, the keeper shall set a host PAUSE that probes
  with a capped backoff and consumes no per-issue attempt.
- When a leg reports authentication_failed or cloud_credential_error, the keeper shall pause the host and open no
  session until the probe succeeds.
- When a leg reports billing_error or account_on_hold, the keeper shall stop the fleet.
- When a push or forge credential fails, the keeper shall pause the host and show the cause once on the board, not once
  per issue, and it shall count a per-issue backoff only while other legs succeed.
- The e2e harness shall show a host pause entered and left through the fake client's error categories.

E2E: F6's e2e job: a host pause entered and left through the fake client's error categories.

### K6 — Stop, drain, hand over and upgrade the fleet without killing work

Tier M (Stop, drain, adopt and upgrade paths of the keeper that rely on the stop gate and the resume path, with a design
choice in worktree repair.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on: G1,
K4, K8.

`fleet.py stop` writes the session's stop file so G1's gate parks the leg; only a leg still running after the stop bound
is killed through its process tree, and a resume after a kill first repairs the worktree. `fleet.py drain`, the DRAIN
file and the fleet-drain label (created by K8) stop admissions. On a newer framework (`hooklib.framework_stale_cached`)
the keeper drains and, once no leg is active, runs the sanctioned `git merge --ff-only` of the clean, strictly-behind
main checkout, then exits cleanly when that changed its own files, so the autostart restarts it on the new code. keep-
git-clean.md and its Kiro steering copy gain one clause naming this as the sanctioned move for a fleet checkout.
`fleet.py adopt N` hands a parked leg to a person resuming it from a desktop app or IDE, so two processes never write
one session.

Implements: §3 Stopping a leg (keeper side); §3 A framework upgrade; §5.7 (stop, drain, adopt); §6.4 (cooperative half);
§8 client Claude desktop app, VS Code, JetBrains (adopt).

Where:

- src/payload/scripts/ keeper package (stop, drain, adopt and upgrade modules, new)
- clients/claude/rules/keep-git-clean.md and its Kiro steering copy in prompts/setup-kiro.txt (one fleet clause on the
  sanctioned fast-forward)
- src/payload/test/test_fleet_stop.py (new)
- test/e2e/ (stop and kill scenarios)

Acceptance criteria:

- When `fleet.py stop` targets a leg, the keeper shall write its stop file, and only after the stop bound shall it kill
  the leg's process tree.
- When a killed leg resumes, the keeper shall first repair its worktree (a stale index.lock, an unfinished rebase).
- When the trunk carries a newer framework, the keeper shall set DRAIN, fast-forward the main checkout once no leg is
  active and only if it is clean and strictly behind the trunk, and exit cleanly when the fast-forward changed its own
  files so the autostart restarts it on the new code.
- If the fast-forward precondition still fails at drain_max_hours, then the keeper shall lift DRAIN, keep running on the
  old toolchain and post the blocker once.
- When `fleet.py adopt N` runs, the keeper shall release its ownership of that leg and not resume it while adopted, and
  the e2e harness shall show stop-park-resume and kill-repair-resume.

E2E: F6's e2e job: stop-park-resume through the real fleet stop gate and kill-repair-resume of a fake leg.

### K7 — Hold a parked question and resume the leg on a local answer

Tier M (A new subcommand and an answer record that the keeper and later ACC consume, plus the answer-hold release: new
interfaces, so M.) · Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on: K4, K8.

`fleet.py answer N '<text>'`, on the host holding the leg or from an agent session there, records the answer, and the
keeper resumes the leg parked on answer with it; until then the board lists the open question (K7's row). Without a
fleet account's token no issue comment ever counts as an answer, because a shared login cannot tell the operator's
comment from the fleet's. After answer_hold_hours the claim is released while the question, the needs-answer label and
the branch stay, and a fresh leg takes the issue first once the answer arrives.

Implements: §3 A worker needs an answer (local mode); §5.7 (answer); D3 (without a fleet account, local answers only).

Where:

- src/payload/scripts/ keeper package (answers module and `answer` subcommand, new)
- src/payload/test/test_fleet_answers.py (new)
- test/e2e/ (answer scenario)

Acceptance criteria:

- When `fleet.py answer N` records an answer for a leg parked on answer, the keeper shall resume that leg with the
  answer on its next pass, and until then the board shall list the open question.
- While the project has no fleet account's token, the keeper shall take no issue comment as an answer.
- When answer_hold_hours pass without an answer, the keeper shall release the claim and keep the question, the needs-
  answer label and the branch.
- When an answer is recorded for an issue whose claim was released, the keeper shall admit that issue before any new
  issue.
- The e2e harness shall show a question asked, answered with `fleet.py answer` and the leg resumed.

E2E: F6's e2e job: a fake leg asks, `fleet.py answer` records the answer, the leg resumes.

### K9 — Install the fleet on a host with fleet.py install and selftest

Tier M (Install and self-test across the keeper, the OS adapter and the client runtime, reading but not changing them.)
· Subject product · M1 One headless worker on one Windows host · Wave 3 · Depends on: K2, K8, A1.

`fleet.py install` writes host-local config under H1's host state root, never into the checkout, records the project's
account mode (Decision 3; default no fleet account), ensures labels and board, registers the OS autostart, runs selftest
and starts the keeper with L at one. selftest proves the locks exclude each other and a kill takes the whole client
tree, probes the client's model access with `--bare`, and reports the power plan's sleep settings, the gates live in
each worker client's headless run, transcript retention against the longest park, and the configured permission mode and
model, changing none of them; the board shows each client's coverage and version (K9's row). Install prerequisites and
selftest checks are registered by the runtime and adapter modules, so KR3 and CX3 add theirs without editing this one.

Implements: §3 Install once; §5.7 (install, selftest); §8 need 7 (client login check); D3 (account mode recorded at
install); D13 (permission mode reported); D15 (selftest per client, coverage row).

Where:

- src/payload/scripts/ keeper package (install and selftest modules, new)
- src/payload/test/test_fleet_install.py (new)
- test/e2e/ (install scenario)

Acceptance criteria:

- When `fleet.py install` completes, the checkout's `git status --porcelain` output shall be unchanged, the host config
  shall live under the host state root, and the project's account mode shall be recorded there, defaulting to no fleet
  account, for the keeper to read.
- If the worker client's command-line program is missing or its probe cannot reach the model, then install shall name
  the missing prerequisite and start no legs.
- When selftest runs, it shall report every check named in the ask and which framework gates fired in a headless run of
  each installed worker client, and the board shall show each client's coverage and version.
- If the configured model cannot run unattended in the configured permission mode, or the host's effective user-level
  transcript retention (`cleanupPeriodDays`, which any other session's cleanup applies to every project) is shorter than
  the longest park, then selftest shall report it and change nothing, and the keeper shall cap a park at that retention.
- When install runs a second time, the result shall equal that of a single run, and the e2e harness shall install on a
  fresh installed clone and then run selftest and status.

E2E: F6's e2e job: install on a fresh installed clone leaves `git status --porcelain` unchanged, then selftest and
status run (null OS adapter, fake client).

### C1 — Make /auto-work the fleet's front door in a fleet-enabled project

Tier S (One command text that calls existing fleet.py verbs; no new interface.) · Subject product · M1 One headless
worker on one Windows host · Wave 3 · Depends on: K9, F5.

In a fleet-enabled project, /auto-work ensures the keeper is installed and running (starting it through the installed
autostart, or running `fleet.py install` when the project is not yet installed on this host), prints `fleet.py status`
and ends without claiming an issue. In any other project today's backlog loop is unchanged. A project is fleet-enabled
when its committed project settings switch the fleet on (off by default; a `fleet.*` key of config/framework.json once
#91 lands, until then beside the delivery settings), so the operator enables it by a commit, as config/delivery.json
selects the steward.

Implements: §1 (one entry point); §5.6 (auto-work fleet mode); D1.

Where:

- clients/claude/commands/auto-work.md (after F5, which edits its Remote Sync passage)
- test/test_auto_work_fleet.py (new)

Acceptance criteria:

- When /auto-work runs in a project a live keeper serves, the session shall print the fleet status and end without
  claiming an issue.
- When the keeper is not running, the session shall start it through the installed autostart and then print the status.
- If a fleet-enabled project is not installed on this host, then the session shall run `fleet.py install` and print the
  selftest result.
- When the project's committed settings do not switch the fleet on, /auto-work shall run today's backlog loop
  unchanged, as a text test pins.

E2E: E2E: through X3 (the pilot runs /auto-work in a fleet-enabled clone and asserts it prints the status and claims
nothing).

### X3 — Pilot the keeper with the real Claude Code CLI and calibrate its defaults

Tier M (A real-client mode for the e2e scenarios plus a calibration of one default; no new interface.) · Subject product
· M1 One headless worker on one Windows host · Wave 3 · Depends on: K5, K6, K9, C1.

Run the keeper's e2e scenarios with the real `claude -p` in place of the fake, as client-contract tests on an sff-test-*
repository, and drive the command texts the fake never executes: a leg parked on its PR's CI and resumed with
`/continue-work [fleet]` (G2), the spec-approval push and a Remote Sync test-merge (F5), and /auto-work as the front
door (C1). Measure what the fake cannot show: a job kill of a real claude tree, whether the stop gate parks a leg within
the stop bound, PARKED released only while the keeper owns the leg, a full issue's peak memory (K10's footprint seed)
and the pause path for a broken AWS profile. Correct the stop bound in the same change if the results contradict it.

Implements: §6.4 (real claude tree, stop bound); §6.5 (released only while owned, real session); §6.7 (peak memory of a
full issue, broken-profile pause path); §4 Learned peak (the seed); §5.6 (leg texts end to end).

Where:

- test/client_contract/ (new real-client fleet scenarios; X1's job already runs the directory, so no workflow change)
- test/e2e/ (scenarios reused with the real client)
- docs/reports/fleet-keeper-design-2026-12-04.md (dated results appended to §6)
- src/payload/scripts/ keeper package (the stop bound, where contradicted)

Acceptance criteria:

- The pilot shall assert that a job kill ends the whole real claude tree and record whether the stop gate parks a real
  leg within the stop bound.
- The pilot shall assert that a real headless leg parked on its PR's CI releases its turn only while the keeper's
  ownership record names it, and that `/continue-work [fleet] <event>` resumes it at the parked step.
- The pilot shall assert that a real leg pushes its issue branch at spec approval and records a Remote Sync test-merge,
  and that /auto-work in the fleet-enabled clone prints the fleet status and claims nothing.
- The pilot shall record a full issue's peak memory for K10's footprint seed and assert that a broken AWS profile takes
  the host-pause path.
- The results shall be appended to the design note's §6, a contradicted stop bound shall be corrected in the same
  change, and the real-client scenarios shall run in the client-contract CI job, never in the default collection.

E2E: The pilot is the end-to-end check: real `claude -p` legs on ephemeral sff-test-* repositories in X1's client-
contract CI job.

### K10 — Size each host's worker limit from its spare capacity

Tier M (The capacity controller of the keeper: several signals, a decision table and admission control, with design
choices in the learned footprint and the ceiling.) · Subject product · M2 First fleet release: several workers on
several hosts · Wave 4 · Depends on: K6, A1, X3, F3, K8.

Decide one L per host, shared by its projects, on each forge pass from the window of host samples the OS adapters
report, the legs' learned footprint (seeded from X3's measured peak), stream throttles, F1's suite-slot waits and the
forge budget, by the Red, Yellow and Green rules. Admit under a host-wide admit.lock held until the new leg owns its
slot, one new issue per pass and the next only after the newest leg's first model reply. A project in merge: direct gets
at most one leg across every host (Decision 8). Because the leg claims its issue only after it starts (Decision 11), a
check for live claims would let two hosts admit in the same window, so the host first posts a project-level ordered
record on the board issue (F3's record format, keyed by project) and launches only while that record is the earliest
live one; the record is retired with the leg's claim. When L drops, legs drain rather than die; only under the memory
floor is the youngest leg stopped cooperatively. Until A2 and A3 land, K10 runs on the Windows adapter and the null
adapter behind the same sampler interface. Capacity is an admission filter (K3) and a board row (K8).

Implements: §4 Signals (consumer); §4 Learned peak; §4 Decision; §4 Admission (admit.lock); §4 Ceiling; §4 WIP limit; §3
Capacity drops; §3 Reboot and sleep (L after a restart); D7 (multiplicative cut, memory reserve, learned footprint, one-
at-a-time admission); D8 (one worker per direct-mode project, across hosts).

Where:

- src/payload/scripts/ keeper package (capacity module and admission filter, new)
- src/payload/test/test_fleet_capacity.py (new)
- test/e2e/ (capacity scenarios)

Acceptance criteria:

- Each forge pass, the keeper shall decide one L per host over its window by the Red, Yellow and Green rules, from the
  adapters' samples and a footprint learned from measured job peaks and seeded from X3's peak, under the least of the
  cap file, the memory ceiling and the forge budget, and after a restart L shall start at no more than the lesser of its
  previous value and two.
- The keeper shall admit under a host-wide admit.lock held until the new leg owns its slot, at most one new issue per
  pass, and none while machine-event parks reach wip_limit or the steward queue exceeds its bound.
- While a project has no config/delivery.json or names merge: direct, a host shall launch a leg for it only while its
  own project-level record on the board issue is the earliest live one, posted before the launch and retired with the
  leg's claim, so two hosts that pass the check in the same window cannot both admit.
- When available memory stays under the shedding floor, the keeper shall stop the youngest leg cooperatively, preferring
  one in a wait, and resume it first when L rises.
- The e2e harness shall show a merge: direct project with two ready issues running one leg, and a forced Red sample
  cutting L multiplicatively.

E2E: F6's e2e job: one leg for a direct-mode project with two ready issues, and L cut by a forced Red sample; W1's two-
keeper scenario proves the cross-host half.

### W1 — Coordinate several hosts with rendezvous ordering, transcript-host resume and a fleet-watch workflow

Tier M (Cross-host ordering in the keeper plus a new scheduled workflow template and its subcommand.) · Subject product
· M2 First fleet release: several workers on several hosts · Wave 4 · Depends on: K8, K4, F3, K10.

Decision 12 puts several hosts in the first release. Order candidates by a rendezvous hash of issue and host (an
ordering module K3's admission discovers) so hosts try different issues first, and resume a parked issue only on the
host that holds its transcript. Ship `fleet.py watch` with a scheduled workflow template that flags a host whose board
heartbeat is stale and, after lease_hours, releases that host's claim records, and only those, through F3's retire-by-
host form, in one forge pass through the project's wrapper with no state kept. Its two-keeper scenario also proves K10's
one-leg rule for a merge: direct project across hosts.

Implements: §2 Fleet watch; §3 A second host; §5.7 (fleet-watch workflow template); D8 (proved across hosts); D12.

Where:

- templates/ci/github-fleet-watch.yml.template (new)
- src/payload/scripts/ keeper package (rendezvous ordering module, `watch` subcommand, new)
- src/payload/test/test_fleet_watch.py (new)
- test/forge/forge_fleet_watch.py (new)
- test/e2e/ (two-keeper scenario)

Acceptance criteria:

- When two hosts read one backlog, the rendezvous ordering shall make them try different issues first.
- A parked issue shall resume only on the host that holds its transcript.
- When a host's board heartbeat is older than its lease, the fleet watch shall flag it on the board, and after
  lease_hours it shall release that host's claim records and project-level records through F3's retire-by-host form and
  no other, which also clears the in-progress label and the assignment of every issue left with no live record.
- The workflow shall run on a schedule, reach the forge only through the wrapper and keep no state between runs.
- The e2e harness shall run two keepers with two host identities against one ephemeral repository and show that no issue
  is held twice and that a merge: direct fixture project runs one leg across both even when both hosts admit in the same
  pass, and a forge test shall show a dead host's claims released, a live host's kept, and the second host admitting the
  dead host's issue after the lease expires.

E2E: F6's e2e job runs two keepers against one ephemeral repository; test/forge/forge_fleet_watch.py releases a dead
host's claims in the forge CI job.

### A2 — Run the keeper on Linux: systemd user unit, scoped legs, inhibitor and /proc sampler

Tier M (One OS's four adapters and unit templates behind K1's interfaces, with fallbacks where systemd is absent.) ·
Subject product · M2 First fleet release: several workers on several hosts · Wave 4 · Depends on: K1, A1.

Implement the four adapters for Linux: a systemd user unit with `loginctl enable-linger`, so the keeper starts at boot
without a login and restarts when it dies; each leg in its own `systemd-run --user --scope`, killed with cgroup.kill,
with the process-group baseline where systemd is absent; a systemd-inhibit sleep lock where policy allows; and a sampler
on /proc/stat, MemAvailable, /proc/pressure/* and the leg cgroup's memory.peak. Whether the hosted ubuntu runner has a
systemd user manager is not established, so the CI job states which kill path it proved. Follows A1 on ci.yml.

Implements: §8 adapter Autostart (Linux); §8 adapter Keep awake (Linux); §8 adapter Process tree (Linux); §8 adapter
Host sampler (Linux); §8 reboot guarantee (Linux row); §4 Signals (Linux); §5.7 (systemd units).

Where:

- src/payload/scripts/ keeper package (Linux adapter module, new)
- templates/fleet/ (new: systemd user unit)
- src/payload/test/test_fleet_linux.py (new)
- .github/workflows/ci.yml (Linux adapter job, after A1's)

Acceptance criteria:

- When install registers autostart on Linux, it shall install a systemd user unit that restarts the keeper and enable
  lingering so the keeper starts at boot without a login.
- The keeper shall start each leg in its own user scope and kill it with cgroup.kill, falling back to the process-group
  tree where systemd is absent, and a test on the Linux CI runner shall show a whole tree ended by the fallback, and by
  the scope when the job provides a systemd user manager, the job stating which path it proved.
- While issues are in flight, the keeper shall hold a systemd-inhibit sleep lock where policy allows, and the board
  shall show when policy refuses it and the Linux reboot guarantee.
- The sampler shall read /proc/stat, MemAvailable, /proc/pressure/* and the leg's cgroup memory.peak using only the
  standard library.

E2E: The Linux CI job's whole-tree kill test of a real process tree (process-group fallback always, user scope where the
runner provides a user manager).

### A3 — Run the keeper on macOS: LaunchAgent, process groups, caffeinate and sampler

Tier M (One OS's four adapters and a LaunchAgent template, plus a macOS CI runner.) · Subject product · M2 First fleet
release: several workers on several hosts · Wave 4 · Depends on: K1, A2.

Implement the four adapters for macOS: a LaunchAgent with RunAtLoad, KeepAlive and ProcessType Interactive that starts
the keeper at login; each leg in its own process group, killed with os.killpg, with orphaned legs reaped at keeper
start; a `caffeinate -i -w` assertion while issues are in flight; and a sysctl and vm_stat sampler that reports memory
pressure as none. The board states the macOS guarantee: back at login only. Follows A2 on ci.yml.

Implements: §8 adapter Autostart (macOS); §8 adapter Keep awake (macOS); §8 adapter Process tree (macOS); §8 adapter
Host sampler (macOS); §8 reboot guarantee (macOS row).

Where:

- src/payload/scripts/ keeper package (macOS adapter module, new)
- templates/fleet/ (new: LaunchAgent plist)
- src/payload/test/test_fleet_macos.py (new)
- .github/workflows/ci.yml (new macos-latest job, after A2's)

Acceptance criteria:

- When install registers autostart on macOS, it shall install a LaunchAgent with RunAtLoad, KeepAlive and ProcessType
  Interactive that starts the keeper at login.
- The keeper shall run each leg in its own process group, kill it with os.killpg, and reap orphaned legs when it starts.
- While issues are in flight, the keeper shall hold a `caffeinate -i -w` assertion tied to its own process.
- The sampler shall read sysctl and vm_stat and report memory pressure as none, and the board shall state the macOS
  guarantee: back at login only.
- CI shall run the macOS adapter's tests on a macOS runner.

E2E: The new macos-latest CI job runs the adapter tests, including an os.killpg kill of a real process group.

### S1 — Ship the fleet through the setup and update prompts with an operator doc

Tier S (Prompt, documentation and install-test changes only.) · Subject product · M2 First fleet release: several
workers on several hosts · Wave 4 · Depends on: K9, W1, A2, A3.

Make setup-claude.txt and update.txt install the fleet entry point, its package and tests, the fleet templates
(settings, logon task, systemd and LaunchAgent units), the fleet-watch workflow and the fleet stop gate, without
registering any project with a keeper or starting anything. Add a client-neutral operator doc covering install, status,
answer, stop, drain and adopt, each OS's reboot guarantee, and the prerequisites: a standalone client CLI with stored
model access and, for more than one worker, the merge steward. Later features (CAP, ACC, GL, A4) document themselves in
sibling pages fleet-<topic>.md that the doc points to by pattern, so no later issue edits this one. If GL moves into M2,
S1 also depends on GL.

Implements: §3 Install once (shipping); §5.7 (templates installed); §8 reboot guarantee (operator doc).

Where:

- prompts/setup-claude.txt
- prompts/update.txt
- clients/common/docs/fleet.md (new; installed beside delivery.md)
- test/test_release_install_instructions.py
- test/test_setup_prompts_github_wrapper.py

Acceptance criteria:

- When a project is set up or updated from a release that contains the fleet, the prompts shall install every fleet file
  and name the check that proves each.
- When a project is updated, the update shall register no project with a keeper and start nothing.
- The operator doc shall state each supported OS's reboot guarantee and every install prerequisite.
- fleet.md shall point to its siblings by the pattern fleet-*.md, and the prompts shall install
  clients/common/docs/fleet*.md by that pattern, so a later feature adds its own page and edits no shared doc.
- The install-instruction tests shall find every fleet path the prompts name.

E2E: not applicable: prompt and documentation text; the install-instruction tests pin every fleet path the prompts name.

### V1 — Verify on exit every release by a client whose gates are partial

Tier M (A corroboration step in the keeper's exit path driven by per-client selftest coverage.) · Subject product · M4
Kiro CLI worker · Wave 4 · Depends on: K4, K9.

For a leg whose client lacks a gate according to its latest selftest, the keeper re-reads the run's state file with
hooklib on exit and counts a release only when the tracker corroborates it: check-handoff, check-landed and the
checklist count, or in direct mode the merged PR and the closed issue. A result that does not hold up is not counted and
its issue goes back to the queue. This ships in the first release that admits such a client, together with V2, and both
move into M1 (wave 3, with S1 then depending on V2) if X1 shows a blocking Stop hook does not hold a `claude -p` turn.

Implements: §8 need 5 (verify-on-exit); §5.9 (verify-on-exit); §3 A worker finishes (corroboration); D7 (code-checked
acceptance); D15.

Where:

- src/payload/scripts/ keeper package (verify module, new; an exit handler registered with K4)
- src/payload/test/test_fleet_verify.py (new)
- test/e2e/ (false-release scenario)

Acceptance criteria:

- When a leg of a client whose selftest shows a missing gate exits released, the keeper shall re-read its state with
  hooklib and corroborate the release on the tracker before counting it.
- If the corroboration fails, then the keeper shall not count the result and shall return the issue to the queue.
- Where the project merges direct, corroboration shall use the merged PR, the closed issue and the checklist count.
- While a client's selftest shows every gate live, the keeper shall handle its exits as K4 does.
- The e2e harness shall show a fake client with its Stop gate disabled whose false release is caught and requeued.

E2E: F6's e2e job: a fake client with its Stop gate disabled releases falsely and the keeper requeues the issue.

### CAP — Add per-issue and daily caps and a stop-all switch, all off by default

Tier M (A budget module of the keeper that touches the launch flags, the ceiling and a forge-wide label.) · Subject
product · M3 Spending controls, answers by comment and reach · Wave 5 · Depends on: K10, S1.

Implement per-issue caps, daily token and dollar caps and a stop-all switch on the fleet-stop label, all off unless a
project switches them on, so by default the provider's own limits bound spending (Decision 6). An issue's spend is the
latest cumulative `total_cost_usd` of its conversation, never a sum, taken from the transcript for a killed leg, and
quota tokens follow §4 Accounting. If X1 found no `total_cost_usd` on Bedrock, the caps count quota tokens.

Implements: §4 Accounting; §4 Ceiling (daily budgets); §2 Fleet settings (caps off by default); §2 Tracker (fleet-stop
label); D6; D7 (per-item budgets).

Where:

- src/payload/scripts/ keeper package (budget module and admission filter, new; launch flag in K2's Claude runtime;
  ceiling in K10's capacity module)
- src/payload/test/test_fleet_budget.py (new)
- clients/common/docs/fleet-caps.md (new)
- test/e2e/ (cap scenario)

Acceptance criteria:

- While a project has not switched them on, the keeper shall pass no budget flag, apply no daily cap and ignore the
  fleet-stop label.
- When a project switches per-issue caps on, the keeper shall start each leg with `--max-budget-usd` set to the issue's
  remaining budget and stop admitting the issue once it is spent.
- When a project switches daily caps on, the keeper shall admit no new work once the day's quota tokens or dollars reach
  the cap.
- When a project has stop-all switched on and the fleet-stop label is set, every host shall stop that project's legs
  cooperatively at its next pass.
- The e2e harness shall show a per-issue cap ending an issue's admissions.

E2E: F6's e2e job: a per-issue cap ends an issue's admissions.

### ACC — Accept answers by issue comment where a project adds a fleet account

Tier M (A second account mode across install, credential selection and the forge pass.) · Subject product · M3 Spending
controls, answers by comment and reach · Wave 5 · Depends on: K7, K9, S1.

At install a project may add a fleet account's token for each owner; its legs then use that token, loaded where the
wrappers and the steward read credentials today (the transports only take a token), and one `call issues/list-comments-
for-repo --query since=<oldest open question>` per pass finds answers. A comment counts only when it is on the
question's issue and its author is a login in answerers other than the fleet's login, whether or not it carries the
framework marker, because an operator-steered agent session posts marked comments that still count (Decision 3). Whether
a comment counts depends on configuration, so the forge test needs one login: it exercises acceptance and refusal by
configuring that login as an answerer or as the fleet's login.

Implements: §3 A worker needs an answer (fleet-account mode); §6.6; D3.

Where:

- src/payload/scripts/ keeper package (account mode, comment scan)
- src/payload/scripts/github_wrapper.py, src/payload/scripts/gitlab_wrapper.py, src/payload/scripts/merge_steward.py
  (token loading, so legs use the fleet account's token)
- src/payload/test/test_fleet_account.py (new)
- test/forge/forge_answer_since.py (new)
- clients/common/docs/fleet-account.md (new); test/e2e/ (comment scenario)

Acceptance criteria:

- While a project has a fleet account's token, its legs shall call the forge with that token and the keeper shall find
  answers with one since-query per pass.
- When a login in answerers other than the fleet's login comments on an issue with an open question, the keeper shall
  resume that issue's leg with the comment within one pass, whether or not the comment carries the marker.
- If a comment's author is the fleet's login or is not in answerers, then the keeper shall not take it as an answer.
- While a project has no fleet account's token, the keeper shall accept answers only locally.
- A forge test with the one test login shall show the since-query finding a new comment within one pass and accepting or
  refusing it by the configured answerers and fleet login (§6.6), and the e2e harness shall show a leg resumed by a
  comment.

E2E: test/forge/forge_answer_since.py in the forge CI job, and F6's e2e job resuming a fake leg on a comment.

### GL — Run the keeper and the fleet watch against GitLab projects

Tier M (A second forge client for the keeper's tracker calls plus a scheduled GitLab pipeline job.) · Subject product ·
M3 Spending controls, answers by comment and reach · Wave 5 · Depends on: W1, S1.

The design's tracker calls are GitHub's. Give the keeper a GitLab forge client through gitlab_wrapper.py covering
labels, the board, watches on pipelines and merge requests, dependencies and the rate limit (claims already work through
F3), and ship the fleet watch as a scheduled GitLab pipeline job, so a GitLab project runs the same fleet. The operator
answered (2026-12-20) that no first-release project must live on GitLab, so GL stays after S1, and that the framework
stays host-agnostic except for the wrappers: the keeper reaches any forge only through a forge-client interface the
project's wrapper backs, so a further git host needs a wrapper and its client, and no keeper change.

Implements: §2 Fleet watch (GitLab pipeline); D3 (GitLab tokens and bot users); D4 (GitLab branch pipelines).

Where:

- src/payload/scripts/ keeper package (GitLab forge client module, new)
- templates/ci/gitlab-delivery.gitlab-ci.yml.template (scheduled fleet-watch job)
- clients/common/docs/delivery.md, clients/common/docs/fleet-gitlab.md (new)
- test/forge_gitlab/ (fleet-watch test, new)
- test/e2e/ (GitLab scenarios; F6's job already holds the GitLab test credential)

Acceptance criteria:

- When a fleet-enabled project is on GitLab, the keeper shall make every tracker call through the GitLab wrapper and
  reach the same decisions as on GitHub.
- The fleet watch shall run as a scheduled GitLab pipeline job and release only a dead host's claim records.
- The e2e harness shall run its admit, park and land scenarios against an ephemeral sff-test-* GitLab project.

E2E: F6's e2e job runs admit, park and land against an ephemeral sff-test-* GitLab project.

### A4 — Run the keeper under WSL2 and in containers

Tier M (A feature with design choices (WSL2 start through a Windows task, a container subreaper, marked sampler values)
over two adapters.) · Subject product · M3 Spending controls, answers by comment and reach · Wave 5 · Depends on: A1,
A2, S1.

Inside WSL2, start the keeper from a Windows logon task, because a systemd service does not keep the WSL instance alive.
In a container, act as a process-group subreaper and document --init and a restart policy. Report the VM's or cgroup's
numbers marked as such, and leave keep-awake to the host. The WSL2 start path is unit-tested at its detection boundary;
a WSL2 end-to-end run needs a Windows host with WSL2, which the spec records as a residual if CI cannot provide one.

Implements: §8 adapter Autostart (WSL2 / container); §8 adapter Keep awake (WSL2 / container); §8 adapter Process tree
(WSL2 / container); §8 adapter Host sampler (WSL2 / container); §8 reboot guarantee (containers).

Where:

- src/payload/scripts/ keeper package (WSL2 and container detection; variants of the Windows and Linux adapters)
- templates/fleet/
- src/payload/test/test_fleet_wsl_container.py (new)
- test/e2e/ (container scenario)
- clients/common/docs/fleet-containers.md (new)

Acceptance criteria:

- When the keeper runs inside WSL2, install shall register its start through a Windows logon task rather than a systemd
  service.
- When the keeper runs in a container, it shall act as a process-group subreaper, and the operator doc shall name --init
  and a restart policy.
- The sampler shall report the VM's or cgroup's numbers and the board shall mark them as such.
- Keep-awake shall be reported as the host's responsibility.
- The e2e harness shall run the keeper in a container on the Linux runner and show it reap an orphaned leg and report
  the cgroup's numbers marked as such.

E2E: F6's e2e job (ubuntu-latest) runs the container scenario; the WSL2 path is unit-tested at its detection boundary,
with any end-to-end gap recorded as a residual.

### V2 — Enforce filing provenance, required checks and full CI reruns on the server side

Tier M (Both wrappers' create-issue plus the setup and update prompts, with a design choice in sharing the provenance
rules with the gate.) · Subject product · M4 Kiro CLI worker · Wave 5 · Depends on: F3, S1.

Rules that must bind every client move where no client can skip them (Decision 15). Both wrappers' create-issue refuse a
body that lacks the provenance lines gate_filing.py checks today, before any request is sent; the setup and update
prompts configure branch protection on the default branch that requires the CI checks, through the wrapper; and the CI
workflow they install reruns every check group. gate_filing.py stays for the clients that run it. Follows F3 (gitlab
issue.py) and S1 (setup and update prompts). Its placement follows V1's (Decision 15 ships them together): if X1 moves
V1 into wave 3, V2 moves with it, depends on F3 only, and S1 depends on V2, so the setup-prompt edits are ordered.

Implements: §8 need 5 (rules moved server-side: branch protection, CI rerunning every check, filing provenance); D15.

Where:

- src/payload/scripts/github_api/commands/issues.py (cmd_create_issue), src/payload/scripts/gitlab_api/commands/issue.py
  (create_issue)
- src/hooks/gate_filing.py (the rules' source), src/hooks/tests/test_gate_filing.py
- prompts/setup-claude.txt, prompts/setup-kiro.txt, prompts/update.txt (branch protection; the CI workflow they install)
- test/forge/, test/forge_gitlab/ (filing tests, new)

Acceptance criteria:

- When create-issue or issue create receives a body missing a required provenance line, the wrapper shall refuse it
  before any request and name the missing line.
- The wrappers and gate_filing.py shall accept and refuse the same bodies, as one shared table of cases shows.
- When a project is set up or updated, the prompts shall configure branch protection on the default branch requiring the
  CI checks, through the wrapper.
- The CI workflow the setup prompts install shall run every check group through run_checks.py with no fail-fast, as a
  text test asserts.
- The forge suites shall prove a refused and an accepted filing on ephemeral repositories.

E2E: The forge suites refuse and accept a filing on ephemeral repositories and projects in the forge and forge-gitlab CI
jobs.

### KR1 — Give Kiro a deterministic run identity and V3 hooks, and test its headless Stop hook

Tier M (Kiro's hook adapter, the session-register gate and the Kiro agents' hook configuration, with a design choice in
where the session id comes from.) · Subject product · M4 Kiro CLI worker · Wave 5 · Depends on: H1, F4, X1, V2.

Kiro resolves its run as the newest `starting` registry entry with a matching cwd, which collides when several sessions
start in one clone (research §2 item 7). Derive Kiro's run from the session itself through H1's derivation function,
convert the framework's object-form V2 agent hooks to V3 and pin the V3 harness; whether Kiro's hook payload carries a
session id is settled in the spec. A client-contract test in X1's suite records whether a Stop-hook block holds a
headless V3 Kiro turn, and its verdict sets Kiro's gate coverage and so whether V1 applies to Kiro legs. It follows V2
on setup-kiro.txt and, through V2 and S1, G2 on the Kiro orchestrator. The CI runner's kiro-cli login
is operator setup, asked when KR1 starts.

Implements: §5.9 (Kiro deterministic run identity); §8 need 4 (Kiro hook adapter); §8 client Kiro CLI (pin V3, convert
object-form V2 hooks, headless V3 Stop block); research §2 item 7.

Where:

- src/hooks/kiro_hooks.py, src/hooks/gate_session_register.py, src/hooks/hooklib.py;
  src/hooks/tests/test_hook_state_lib.py
- clients/kiro/agents/*.json (hooks), clients/kiro/agents/issue-work-orchestrator.md (Run identity and registry)
- prompts/setup-kiro.txt
- test/client_contract/ (new Kiro headless contract test)
- .github/workflows/client-contract.yml (X1's; kiro-cli on its job)

Acceptance criteria:

- When several Kiro sessions start together in one clone, each shall resolve its own run, never the newest starting
  entry with a matching cwd.
- The Kiro agents' hooks shall use the V3 form, and the framework's Kiro launches shall pin the V3 harness.
- When a headless V3 Kiro run starts, the hook adapter shall create the run's directory and write a .hook-decisions
  line.
- A client-contract test shall record which gates fire in a headless V3 Kiro run, including whether a Stop-hook block
  holds the turn.
- The hook-runtime suite shall cover concurrent Kiro starts.

E2E: The new Kiro contract test runs a headless V3 kiro-cli session in an installed clone of an ephemeral sff-test-*
repository in the client-contract CI job.

### KR2 — Port /work-issue and the fleet leg to Kiro as a skill

Tier M (A new Kiro skill plus the Kiro continue-work and auto-work prompts, ported from the Claude texts.) · Subject
product · M4 Kiro CLI worker · Wave 6 · Depends on: KR1, G2, C1, F5.

Kiro has no work-issue prompt today. Port /work-issue with its Fleet leg as a Kiro skill (Kiro skills take $ARGUMENTS in
the CLI), including Step 5's spec-approval push, the sibling-spec reading and the Remote Sync test-merge F5 added; make
Kiro continue-work accept `[fleet] <event>`; and make @auto-work in a fleet-enabled project ensure the keeper and show
its status. The Kiro steering copies of the wait rules already carry G2's fleet carve-out. The skill is ported by hand
now and moved into the canonical source by R3.

Implements: §5.9 (Kiro work-issue prompt); §5.6 (Kiro parity); D4 (Kiro workers read in-flight specs); §8 client Kiro
CLI (work-issue as a skill, @auto-work front end); §8 client Kiro IDE (front end).

Where:

- clients/kiro/skills/work-issue/SKILL.md (new)
- clients/kiro/prompts/continue-work.md
- clients/kiro/prompts/auto-work.md
- prompts/setup-kiro.txt
- test/test_fleet_leg_texts.py

Acceptance criteria:

- Kiro shall have a work-issue skill that takes the issue number and `--fleet` as $ARGUMENTS, with the same steps as the
  Claude command, including the spec-approval push, the sibling-spec reading, the Remote Sync test-merge and the Fleet
  leg.
- Kiro continue-work shall accept `[fleet] <event>` and resume the parked step.
- When @auto-work runs in a fleet-enabled project, it shall ensure the keeper and show its status.
- The fleet-leg text test shall cover the Kiro texts.

E2E: E2E: through KR3 (its client-contract scenario runs the Kiro work-issue skill headless on an sff-test issue to its
first park).

### KR3 — Run Kiro CLI legs through a Kiro WorkerRuntime

Tier M (A second client runtime behind the existing interface, with design choices in reading the session id and proving
hooks.) · Subject product · M4 Kiro CLI worker · Wave 6 · Depends on: KR2, V1, V2.

Start a Kiro leg as `kiro-cli chat --no-interactive` with the work-issue skill, the V3 harness and stream-json; read the
session id from the stream or the exit message, because the caller cannot set it, and resume with `--resume-id`. Prove
the hooks live by side effect, classify errors and usage as the Claude runtime does, and register a selftest that runs a
headless Kiro leg, records which gates fired and the kiro-cli version, and reports a version below the floor §8 names
for V3 headless hooks. Apply verify-on-exit wherever Kiro's coverage is partial (V1), with the server-side rules of V2
in place. setup-kiro.txt installs the fleet for Kiro projects.

Implements: §8 need 3 (Kiro); §8 need 7 (kiro-cli login); §8 client Kiro CLI (headless selftest, version floor); §8
Order (Kiro second); D2; D15 (selftest per client).

Where:

- src/payload/scripts/ keeper package (Kiro runtime module, new)
- src/payload/test/test_fleet_runtime_kiro.py (new)
- test/e2e/ (new fake kiro-cli)
- test/client_contract/ (real Kiro leg scenario)
- prompts/setup-kiro.txt (installs the fleet)

Acceptance criteria:

- When the keeper starts a Kiro leg, the runtime shall run `kiro-cli chat --no-interactive` with the work-issue skill,
  the V3 harness and stream-json and read the session id from the stream or exit message, and a resume shall pass
  `--resume-id` with that id.
- The runtime shall prove the hooks live by the new run directory and .hook-decisions line, and classify errors and
  usage as the Claude runtime does.
- When selftest runs, it shall run a headless Kiro leg, record which gates fired and the kiro-cli version, and report a
  version below the floor §8 names.
- If no stored kiro-cli login exists, then install shall report it, and the keeper shall never read KIRO_API_KEY.
- Every released Kiro leg with partial coverage shall pass verify-on-exit before it counts, the e2e harness shall run a
  fake kiro-cli through admit, park and finish, and a client-contract scenario shall run the work-issue skill headless
  on an sff-test issue to its first park.

E2E: F6's e2e job runs a fake kiro-cli through admit, park and finish; the client-contract job runs a real headless Kiro
leg to its first park.

### R1 — Write the rules once and render them for each client

Tier L (Cross-cutting: introduces the canonical source format and the renderer and moves every rule of both clients.) ·
Subject product · M5 Shared instruction source · Wave 7 · Depends on: G2, F5, K6, KR3.

Decision 16, step one: move every rule into one canonical source under clients/common/ and add a standard-library
renderer that generates the Claude rule files, the CLAUDE.md template the Claude setup prompt embeds, and the Kiro
steering files from it, with per-client differences as renderer data. A test fails when a shipped rule differs from what
the renderer produces, so a rule change is made once. This fixes the source format the agents and commands follow. It
waits for every issue that edits a rule or a setup prompt before it (G2, F5, K6, the Kiro track).

Implements: §8 need 6 (rules, CLAUDE.md); D16.

Where:

- clients/common/rules/ (new canonical source)
- src/ (new standard-library renderer; its location and whether it runs at release or at install are settled in its
  spec)
- clients/claude/rules/
- prompts/setup-claude.txt (the rules and the CLAUDE.md template it embeds), prompts/setup-kiro.txt (the Kiro steering
  texts), prompts/update.txt
- src/payload/test/test_instruction_corpus_budget.py (product copy; the test/ copy is toolchain),
  test/test_rendered_clients.py (new)

Acceptance criteria:

- Every rule shall have one canonical source under clients/common/, from which the renderer generates the Claude rule
  files, the CLAUDE.md template the Claude setup prompt embeds, and the Kiro steering files.
- When the renderer runs twice on the same source, it shall produce byte-identical output.
- A test shall fail when a shipped client rule differs from what the renderer produces.
- The rendered Claude and Kiro rules shall carry the same normative text as before the move, or every difference shall
  be listed and accepted in the spec.
- The setup and update prompts shall install the rendered rules, and the instruction-corpus budget test shall measure
  the rendered output.

E2E: not applicable: generated instruction text; the render-equality and corpus-budget tests pin it, and no runtime
behaviour changes.

### R2 — Render every agent for both clients from one source

Tier L (Cross-cutting move of every agent in both client trees, including Kiro's JSON configuration.) · Subject product
· M5 Shared instruction source · Wave 7 · Depends on: R1, F3, KR1, F4.

Give every agent one canonical source under clients/common/ and render the Claude agent file and the Kiro agent's .md
and .json from it. Tool names, hook form and paths become renderer data instead of copied prose, so every later agent
change is made once. It follows every issue that edits the orchestrators or the Kiro agent JSON (F3, F4, KR1, and
through them SEL, F5, G2).

Implements: §8 need 6 (agents); D16.

Where:

- clients/common/agents/ (new canonical source)
- clients/claude/agents/
- clients/kiro/agents/ (.md and .json)
- src/ (renderer)
- test/test_rendered_clients.py, test/test_agent_rule_references.py, test/test_layout.py

Acceptance criteria:

- Every agent shall have one canonical source under clients/common/, from which the renderer generates the Claude agent
  file and the Kiro agent's .md and .json.
- Per-client differences (tool names, hook form, paths) shall be renderer data, not copied prose.
- A test shall fail when a rendered agent file differs from what the renderer produces.
- test/test_agent_rule_references.py and the agent checks of test/test_layout.py shall pass against the rendered agents.

E2E: not applicable: generated instruction text; the render-equality and layout tests pin it.

### R3 — Render the commands as Agent Skills for every client

Tier L (Cross-cutting: moves every command of both clients and migrates the installed layout to .claude/skills/ and
.agents/skills/ with a breaking-change migration.) · Subject product · M5 Shared instruction source · Wave 7 · Depends
on: R2, C1, KR2, X1.

Give every command one canonical source rendered as an Agent Skill (SKILL.md) into .claude/skills/ and .agents/skills/
and as the Kiro prompt or skill. /work-issue, /continue-work and /auto-work keep their arguments and their fleet
behaviour, and any change in how an operator invokes a command is named as a breaking change that the update prompt
migrates. Follows R2 on the renderer and KR2, which creates clients/kiro/skills/.

Implements: §8 need 6 (commands as Agent Skills); D16.

Where:

- clients/common/commands/ (new canonical source)
- clients/claude/commands/
- clients/kiro/prompts/, clients/kiro/skills/ (created by KR2)
- src/ (renderer)
- prompts/setup-claude.txt, prompts/setup-kiro.txt, prompts/update.txt; test/test_fleet_leg_texts.py,
  test/test_session_title.py

Acceptance criteria:

- Every command shall have one canonical source rendered as an Agent Skill into .claude/skills/ and .agents/skills/, and
  as the Kiro prompt or skill.
- /work-issue, /continue-work and /auto-work shall keep their arguments and behaviour, including the Fleet leg.
- When a project is updated, the update prompt shall replace the old command files with the rendered skills and name any
  changed invocation as a breaking change.
- The fleet-leg and session-title text tests shall run against the rendered output, and the client-contract launch
  scenarios (X1 for Claude Code, KR1 and KR3's for Kiro) and F6's fake-claude leg launch shall start a headless leg
  through the rendered skills.

E2E: The client-contract job reruns X1's launch scenarios (and Kiro's) against the rendered skills, and F6's e2e job
launches a fake leg through `/work-issue N --fleet` as rendered; the skills change how the keeper's leg is invoked.

### R4 — Render an AGENTS.md layout within Codex's instruction cap

Tier M (A third render target over the existing source, with a design choice in what is always loaded.) · Subject
product · M5 Shared instruction source · Wave 7 · Depends on: R3.

Add the AGENTS.md and .agents/ target to the renderer. The always-loaded part must fit Codex's default AGENTS.md cap
against a rule corpus several times larger, so everything else is rendered as skills read on demand.

Implements: §8 need 6 (AGENTS.md and .agents/); §8 client Codex CLI (AGENTS.md cap).

Where:

- src/ (renderer)
- clients/common/
- test/test_rendered_clients.py

Acceptance criteria:

- The renderer shall generate AGENTS.md and .agents/ from the canonical source, with the always-loaded part within
  Codex's default AGENTS.md cap and the rest as skills read on demand.
- A test shall fail when the rendered AGENTS.md exceeds the cap.
- Adding the target shall leave the Claude and Kiro outputs byte-identical.

E2E: not applicable: generated instruction text; the cap and byte-identity tests pin it.

### N1 — Derive the run id from the whole session id

Tier M (The hook runtime's run-id derivation and its readers, with a design choice in compatibility with existing run
directories.) · Subject product · M6 Codex CLI worker · Wave 8 · Depends on: K2, KR1, CAP.

Run ids come from `sid[:8]`, which collides for time-ordered ids: a Codex UUIDv7 repeats its leading hex digits across
sessions started close together. Because H1 routed every run-directory and counter derivation through one function, make
that function use the whole session id, keep runs registered under the old eight-character id resolvable, and drop the
keeper's redraw. Follows KR1 (hooklib, its tests) and CAP (the Claude runtime module).

Implements: §8 need 2; §8 client Codex CLI (time-ordered ids); §2 Session ids (redraw retired); research §2 item 6.

Where:

- src/hooks/hooklib.py (H1's run-id derivation, resolve_run_dir compatibility)
- clients/claude/docs/run-identity.md, src/hooks/MIGRATION.md
- src/payload/scripts/ keeper package (the Claude runtime's session-id redraw, which CAP also edits)
- src/hooks/tests/test_hook_state_lib.py
- test/e2e/ (prefix-sharing scenario)

Acceptance criteria:

- The run id shall be derived from the whole session id through hooklib's single derivation function, so two sessions
  whose ids share a prefix get different runs.
- When a session registered under an old eight-character directory resumes, its run shall still resolve.
- The keeper shall no longer redraw session ids, and no gate, hooks.py, the supervisor or the keeper shall derive a run
  directory from a slice of a session id.
- The hook-runtime suite shall cover two UUIDv7 ids created within the same second, and the e2e harness shall start two
  fake legs whose ids share their leading digits and show two run directories.

E2E: F6's e2e job: two fake legs whose UUIDv7 session ids share their leading digits get two run directories.

### N2 — Move per-project run state to a client-neutral directory

Tier L (Cross-cutting: changes the state root every gate, the supervisor, the keeper, the rendered texts and the install
prompts use.) · Subject product · M6 Codex CLI worker · Wave 8 · Depends on: N1, R2, KR1, R4, ACC, GL, A4.

Keep per-project run state, issue locks and the fleet's per-project state in one client-neutral directory instead of
.claude/agent-state/ or .kiro/agent-state/, because Codex keeps .codex read-only inside its sandbox. The update prompt
moves existing state so live runs still resolve.

Implements: §8 need 1 (project half); §8 client Codex CLI (.codex read-only in the sandbox).

Where:

- src/hooks/hooklib.py, src/hooks/gate_*.py, src/hooks/kiro_hooks.py, src/hooks/supervisor.py
- src/payload/scripts/ keeper package
- clients/common/ (canonical texts naming the state path, after R1 to R4), clients/claude/docs/run-identity.md
- prompts/setup-claude.txt, prompts/setup-kiro.txt, prompts/update.txt
- test/e2e/ (neutral-root scenarios)

Acceptance criteria:

- Every gate, the supervisor and the keeper shall keep per-project run state, issue locks and fleet state in one client-
  neutral directory.
- When a project with state in the old location is updated, the update prompt shall move the state, and existing runs
  shall still resolve.
- The neutral directory shall be gitignored and writable inside Codex's workspace-write sandbox.
- The hook-runtime suite shall pass for Claude Code and Kiro with the new root.
- The e2e harness shall run an admit, park and finish scenario under the neutral root and resume a run whose state the
  update moved from the old location.

E2E: F6's e2e job: admit, park and finish under the neutral root, and resume of a run whose state was moved.

### CX1 — Run the framework's gates in Codex through a managed hook adapter

Tier M (A new hook adapter of the size of kiro_hooks.py plus its managed-hooks installation.) · Subject product · M6
Codex CLI worker · Wave 8 · Depends on: N2, R4.

Add codex_hooks.py, one entry point that runs the framework's gates for Codex's events with its Stop-block and
PreToolUse-deny conventions. Install the hooks as managed hooks, because new or changed hooks are otherwise skipped
until trusted and a toolchain promotion would disarm the gates. Hook errors fail open in Codex, so selftest must catch a
dead gate and a contract test must show the gates firing in a real headless run. The CI runner's Codex login and, on
each Linux or macOS Codex host, the root write of /etc/codex/requirements.toml that declares the managed hooks are
operator setup, asked when CX1 starts; the CI job already runs as root (§11).

Implements: §8 need 4 (Codex); §8 client Codex CLI (managed hooks, fail-open hook errors).

Where:

- src/hooks/codex_hooks.py (new)
- src/hooks/hooklib.py (Codex host)
- templates/ (new: Codex managed-hook configuration)
- src/hooks/tests/test_codex_hooks.py (new), test/client_contract/ (Codex hook contract test)
- .github/workflows/client-contract.yml (X1's; Codex CLI on its job)

Acceptance criteria:

- One codex_hooks.py entry point shall run the framework's gates for Codex's events with Codex's Stop-block and
  PreToolUse-deny conventions.
- The hooks shall be installed as managed hooks so a toolchain promotion does not leave them skipped until trusted.
- selftest shall report a gate whose Codex hook errored as not live.
- A client-contract test shall run a headless `codex exec` with the managed hooks in an installed clone of an ephemeral
  sff-test-* repository and record which gates fired.

E2E: The Codex hook contract test runs a real headless `codex exec` in an installed clone in the client-contract CI job.

### CX2 — Set up and update Codex projects from the rendered layout

Tier M (A new setup prompt plus update-prompt support for a third client.) · Subject product · M6 Codex CLI worker ·
Wave 8 · Depends on: CX1.

Add a Codex setup prompt that installs the rendered AGENTS.md and .agents/, the Codex hook adapter as managed hooks and
the project scripts, and let the update prompt bring a Codex project to the current release.

Implements: §8 Order (Codex third); D16.

Where:

- prompts/setup-codex.txt (new)
- prompts/update.txt
- test/ (setup-prompt tests for Codex, new)

Acceptance criteria:

- A Codex setup prompt shall install the rendered AGENTS.md and .agents/, the Codex hook adapter as managed hooks, and
  the project scripts.
- The update prompt shall bring a Codex project to the current release.
- The setup-prompt tests shall cover the Codex prompt as they cover the Claude and Kiro prompts.

E2E: not applicable: prompt text; the setup-prompt tests pin it, and CX1's contract test proves the installed hooks.

### CX3 — Run Codex CLI legs through a Codex WorkerRuntime

Tier M (A third client runtime behind the existing interface, with design choices in token-only caps and sandbox
reporting.) · Subject product · M6 Codex CLI worker · Wave 8 · Depends on: V1, CX1, V2, CAP.

Start a Codex leg as `codex exec --json` with the work-issue skill, read its caller-unsettable id from the stream, and
resume it with `codex exec resume <id>`. Enforce CAP's per-issue caps in tokens, because Codex has no budget flag, and
report a sandbox that denies .git writes or the network as blocked by the client's settings. Every result with partial
coverage is verified on exit (V1), with V2's server-side rules in place.

Implements: §8 need 3 (Codex); §8 need 7 (codex login); §8 client Codex CLI; §8 Order (Codex third); D2; D13 (sandbox
reported, not changed); D15 (server-side rules for a partial-hook client).

Where:

- src/payload/scripts/ keeper package (Codex runtime module, new)
- src/payload/test/test_fleet_runtime_codex.py (new)
- test/e2e/ (new fake codex)

Acceptance criteria:

- When the keeper starts a Codex leg, the runtime shall run `codex exec --json` with the work-issue skill and read the
  session id from the stream, and a resume shall use `codex exec resume <id>`.
- When a project switches per-issue caps on, the keeper shall enforce them in tokens for Codex legs.
- If the client's sandbox settings deny writing .git or the network, then the keeper shall show the leg as blocked by
  the client's settings and not retry it.
- If no stored codex login exists, then install shall report it.
- Every released Codex leg with partial coverage shall pass verify-on-exit, and the e2e harness shall run a fake codex
  through admit, park and finish.

E2E: F6's e2e job runs a fake codex through admit, park and finish.

## 6. Not issues (operator setup, configuration, rejected options)

- Installing the standalone Claude Code CLI with its own Amazon Bedrock model access on the operator's Windows machine.
  This is operator setup. On 2026-12-19 the design found only the desktop app's bundled copy and no model access in
  ~/.claude/settings.json (§9, Decision 14 clarification). It is needed before any Claude worker runs on that host, and
  it is the alternative answer to the model-credential question; K9 checks it and reports it.
- Storing each worker client's login on each host so it survives a reboot: claude setup-token through a settings env
  block, kiro-cli login, and codex login with the file store (§8 need 7). This is per-machine operator setup; K9, KR3
  and CX3 only check it.
- Giving the client-contract CI job a kiro-cli installation and login for KR1's Kiro contract test, and a Codex CLI
  login for CX1's. This is operator setup, asked once when each issue starts. Like the Bedrock credential, each is
  written by the job into a credentials file and never exported in a shell.
- Declaring Codex's managed hooks on each Codex host: Codex reads them from its system requirements.toml and managed_dir
  (/etc/codex on Linux and macOS, which needs root; %ProgramData%\OpenAI\Codex on Windows). This is per-host operator
  setup that the Codex setup prompt names (CX1, CX2), like the per-host logins above.
- For the GitLab fleet watch (GL), per project: a project access token in a masked protected FILE variable
  (STEWARD_TOKEN where the steward already runs) and a CI/CD pipeline schedule, as the GitLab delivery template's
  header already requires for the steward. The template header, fleet-gitlab.md and the setup prompt name it.
- A second GitHub login for ACC's forge test. None is needed: whether a comment counts depends on the configured
  answerers and fleet login, so one test login exercises both acceptance and refusal (ACC acceptance 5).
- Creating the optional fleet machine account and one fine-grained token per owner (Decision 3). This is operator setup
  at fleet.py install; ACC uses the token.
- The per-project and per-machine settings filled in at install: account mode, answerers, caps on or off and their
  values, stop-all on or off, lease_hours, wip_limit, answer_hold_hours, and which machines run the fleet (the Decision
  3/6/8/10/12/14 table in §9). These are configuration, not work. The per-project switches that other hosts or the
  fleet-watch workflow read (the fleet on or off, the caps and stop-all, lease_hours) are committed project settings,
  not host-local install settings (C1, CAP and W1 as revised on 2026-12-22).
- Adopting the merge steward in this repository (config/delivery.json and the steward workflows, through the steward
  bootstrap of prompts/update.txt) before it runs more than one worker (Decision 8). This is a per-project adoption done
  at or after the first fleet release's promotion; K10 keeps a direct-mode project at one worker across hosts until
  then.
- Tagging releases (vYYYY.MM.DD[.N]) and promoting them here with prompts/update.txt on a framework-update-* branch,
  which regenerates config/toolchain.json. This is the existing release procedure. It is used once after wave 2, so the
  installed selection carries SEL before wave 3 is filed, and again after M2 and later milestones.
- The worker clients' permission mode and model: permissions.defaultMode in ~/.claude/settings.json (measured as
  bypassPermissions on the operator's machine), and Kiro's and Codex's own settings. These are client configuration
  under Decisions 10 and 13; the keeper only reports them.
- Windows automatic restart sign-on, the power plan's sleep values and staying signed in. These are machine policy;
  selftest and the board report them, and A1 records whether an unattended restart start has been observed.
- Whether the spec-approval push starts a GitLab branch pipeline (Decision 4). This is a per-project GitLab setting; F5
  documents it.
- Options the decisions rejected: pinning the model or the client version (D10), a boot task with a stored Windows
  password (D14), a dependency on Kiro Crew (D7, whose ideas live in K1, K10, CAP and V1), a model session as the
  fleet's parent (D1), and a permission mode of the framework's own (D13).
- Revert-first handling of a landed change that breaks the deploy. It is outside the 16 decisions (Decision 9
  clarification) and stays with the red-pipeline report's open option F1.
- Clients that are not workers: Claude cloud sessions and Remote Control (refused on Bedrock), Kiro cloud sessions (no
  claim), and ChatGPT and Codex cloud (they cannot park or resume), so there is nothing to build for them. Kiro IDE is a
  front end, covered by KR2's @auto-work. The other agent CLIs come on demand only (§8 Order).
- Codex running OpenAI models only, because its Bedrock provider lists only OpenAI models. This is a per-project model-
  access decision, not framework work.
- Filing and linking these issues: issue-intake dispatches, milestones, sub-issue links and blocked-by edges per
  filing_procedure. This is the filing step itself, not a backlog item.

## 7. Coverage of the design

| Design reference | Issues |
|---|---|
| §1 | K1, C1, P |
| §2 Logon task | A1 |
| §2 Keeper | K1, A1 |
| §2 Tick | K1 |
| §2 Leg | K2 |
| §2 Tracker | F3, K8, CAP |
| §2 Fleet watch | W1, GL |
| §2 Fleet settings | K2, CAP |
| §2 Hook check | X1, K2 |
| §2 Session ids | K2, N1 |
| §3 Install once | K9, S1 |
| §3 Steady state | SEL, K1, K3, K4 |
| §3 A leg parks and resumes | H1, G2, K4 |
| §3 A worker finishes | K4, V1 |
| §3 A worker needs an answer | G2, K7, ACC |
| §3 API errors and outages | K5, G1 |
| §3 Stopping a leg | G1, K6 |
| §3 Reboot and sleep | A1, K3, K4, K10 |
| §3 Capacity drops | K10 |
| §3 A framework upgrade | G1, K6 |
| §3 A second host | F3, F5, K8, K10, W1 |
| §4 Signals | F1, A1, A2, A3, A4, K10 |
| §4 Learned peak | K10, X3 |
| §4 Decision | K10 |
| §4 Admission (admit.lock) | K10 |
| §4 Ceiling | K10, CAP |
| §4 WIP limit | K10 |
| §4 Accounting | K2, CAP |
| §5.1 | F1 |
| §5.2 | K4, K5, G1 |
| §5.3 | F2 |
| §5.4 | H1 |
| §5.5 | G1, G2 |
| §5.6 | F5, G2, C1, KR2, X3 |
| §5.7 | K1, K2, K6, K7, K9, A1, A2, A3, W1, S1 |
| §5.8 | F6, K1, K2, K3, K4, K5, K6, K7, K8, K9, K10, W1, X3 |
| §5.9 ordered claim record | F3 |
| §5.9 verify-on-exit | V1 |
| §5.9 Kiro parity | KR1, KR2 |
| §5.10 | ST1, ST2 |
| §6.1 | X1 |
| §6.2 | X1 |
| §6.3 | A1, P |
| §6.4 | A1, K6, X3 |
| §6.5 | X1, H1, X3 |
| §6.6 | ACC |
| §6.7 | X1, K5, X3 |
| §8 The keeper is not a Windows program | K1 |
| §8 adapter Autostart | A1, A2, A3, A4 |
| §8 adapter Keep awake | A1, A2, A3, A4 |
| §8 adapter Process tree | K1, A1, A2, A3, A4 |
| §8 adapter Host sampler | A1, A2, A3, A4 |
| §8 reboot guarantee stated on the board | K8, A1, A2, A3, S1, A4 |
| §8 client Claude Code CLI | X1, K2, K9, C1 |
| §8 client Claude desktop app, VS Code, JetBrains | K6 |
| §8 client Claude cloud sessions, Remote Control |  |
| §8 client Kiro CLI | KR1, KR2, KR3 |
| §8 client Kiro IDE, Kiro cloud sessions | KR2 |
| §8 client Codex CLI | R4, N1, N2, CX1, CX2, CX3 |
| §8 client ChatGPT, Codex cloud |  |
| §8 client Other CLIs |  |
| §8 need 1 | H1, N2 |
| §8 need 2 | H1, N1 |
| §8 need 3 | K1, K2, KR3, CX3 |
| §8 need 4 | KR1, CX1 |
| §8 need 5 | V1, V2 |
| §8 need 6 | R1, R2, R3, R4 |
| §8 need 7 | K9, KR3, CX3 |
| §8 need 8 | F4 |
| §8 Order | K2, KR3, CX2, CX3 |
| D1 | K1, A1, C1 |
| D2 | K2, K4, KR3, CX3 |
| D3 | F2, F3, K7, K9, ACC, GL |
| D4 | F5, KR2, GL |
| D5 | F5, K3 |
| D6 | CAP |
| D7 | K1, K10, CAP, V1 |
| D8 | K10, W1 |
| D9 | ST1, ST2 |
| D10 | K2 |
| D11 | K3, G2 |
| D12 | F3, F5, K8, W1 |
| D13 | K2, K4, K9, CX3 |
| D14 | A1, K4 |
| D15 | V1, V2, K8, K9, KR3, CX3 |
| D16 | R1, R2, R3, R4, CX2 |
| research §2 item 4 (LOAD_ISSUES fetches no dependency edges) | SEL, K3 |
| research §2 item 6 (run-id width) | H1, K2, N1 |
| research §2 item 7 (Kiro identity heuristic) | KR1 |
| findings-ledger row 'gitlab_api issue claim' | F3 |
| findings-ledger row 'forge S4 scope' | ST1 |

## 8. How the checks' findings were handled

- coverage-and-dependencies #0, 'plan (Tracking milestone, notes: file now, then link)': 'The plan relies on blocked-by
  edges to keep later work out of selection.' — applied: Filing now happens in waves (operator decision 1). Wave 1 holds
  P and five independent issues. Wave 2 holds four issues whose dependencies are closed and that have no edge between
  them. In-wave edges start only in wave 3, which is filed after a release carrying the new SEL issue is promoted here
  (SEL makes both orchestrators' SELECT and /work-issue Step 1 skip an open blocked-by dependency or open sub-issues). P
  is assigned to the operator and carries 'Tier: n/a (tracking only)'.
- coverage-and-dependencies #1, 'K10 (acceptance criterion 4) and W1': 'Decision 8 limits a project to one worker per
  project, but K10 enforces it per host.' — applied: K10 acceptance 3: a host admits a new issue of a merge: direct
  project only when the tracker shows no live claim record of that project from any host. W1 now depends on K10, and its
  two-keeper e2e asserts one leg across both hosts.
- coverage-and-dependencies #2, 'H1, G2 (depends_on) and the plan notes': 'The plan says X1's verdicts gate H1 and G2,
  yet neither lists X1' — applied: X1 is added to the depends_on of H1 and G2 (and KR1). The critical path now reads X1,
  H1, K1, K2, K3, K4, K6, X3, K10, W1, S1, and the M0 text no longer says every issue starts on day one.
- coverage-and-dependencies #3, 'K3 (criterion 3), G1 (criterion 3), G2': 'In the plan the keeper takes the claim and
  the issue lock.' — applied: This follows Decision 11. In K3 acceptance 3 the keeper passes only the issue number and
  ids, and the leg claims the issue under its own run id; a lost claim sends the keeper to the next candidate. G1 drops
  gate_claim, and G2's Fleet leg claims through Step 2, with acceptance 4 keeping a parked leg's lock live.
- coverage-and-dependencies #4, 'K10 (depends_on)': 'K10 learns leg footprints from "measured job peaks"' — applied: A1
  and X3 are added to K10's depends_on (X3 supplies the footprint seed). K10's ask states that it runs on the Windows
  adapter and the null adapter behind the sampler interface until A2 and A3 land.
- coverage-and-dependencies #5, 'W1 (criterion 3) and F3': 'The fleet watch must release a dead host's claim records,
  but F3 only lets a claimer retire its own' — applied: F3 gains a retire-by-host form, proven in its race test (ask,
  acceptance 3). W1 depends on F3 and releases through that form (acceptance 3).
- coverage-and-dependencies #6, 'coverage of Decision 4 and §3 A second host': 'No issue makes a worker read its
  siblings' in-flight specs.' — applied: F5 acceptance 2: the worker reads the overlapping in-flight specs on pushed
  branches and records the relevant ones in its spec's decision log. KR2 acceptance 1 carries the same step for Kiro.
- coverage-and-dependencies #7, 'G1 (gate_stop_failure) and §5.2': 'G1's text criterion means nothing for
  gate_stop_failure' — applied: G1 acceptance 2: for a run that a keeper owns, gate_stop_failure records the failure and
  writes no supervisor resume request. This is tested in test_fleet_gates.py.
- coverage-and-dependencies #8, 'KR3 and CX3 (depends_on)': 'Decision 15 moves the every-client rules server-side' —
  applied: V2 is added to KR3 and CX3, and CAP to CX3. Wave 8's trigger includes CAP being closed.
- coverage-and-dependencies #9, 'K8 (criterion 3) and its consumers K4, K5, K6, A1, K9': 'The dependencies run the wrong
  way.' — applied: K8 now covers only the labels, the board issue, the lease, the keeper's own state and a way for other
  modules to register rows. Each row moves to the issue that produces it: K4 (legs, phases, blocked by settings), K5
  (pause), K7 (open questions), K9 (coverage), K10 (L), and A1, A2 and A3 (reboot guarantees). K4, K5, K6, K7 and A1 now
  depend on K8.
- coverage-and-dependencies #10, 'G2 (areas and criterion 5), KR2': 'G2 criterion 5 requires a fleet carve-out in every
  always-loaded rule' — applied-differently: G2's areas and acceptance 5 now cover native-tools-over-shell.md, ci-owns-
  the-test-suite.md, the remote-ci-must-pass copies and the Kiro steering copies in both setup prompts. KR2 gets no
  steering criterion: those Kiro steering copies are the same rules G2 already edits, so a second edit would only
  duplicate the first.
- coverage-and-dependencies #11, 'F5': 'F5 exempts the spec-approval push only in ci-owns-the-test-suite.md.' — applied:
  F5 acceptance 4 adds the carve-out to remote-ci-must-pass in both setup prompts (the push starts no CI wait).
  Acceptance 1 skips the early push while CI-OUTAGE MODE is declared, so no full local suite runs for it.
- coverage-and-dependencies #12, 'M0 "all start on day one" and the parallel next-steps': 'Issues that edit the same
  files have no ordering' — applied: Edges are added for every same-file pair the checks name and for the others the
  plan's file lists show: F5 after F3, F4 and ST2; G2 after F5; V2 after F3 and S1; F6 after X1; ST1 after F2; H1 after
  F4; C1 after F5; A2 after A1; A3 after A2; KR1 after V2; R1 after G2, F5, K6 and KR3; R3 after R2; N1 after KR1 and
  CAP. A dependency check run in this session over those file lists found no pair of issues that edit one file without a
  path of edges between them. X1, the first issue to edit ci.yml, reconciles project-specific.md with
  config/toolchain.json's not_installed note.
- coverage-and-dependencies #13, 'X1 (criterion 1) and F6': 'X1 asserts on a "registered fleet-mode run's Stop gate"' —
  applied: X1 acceptance 1 now names a registered SINGLE_ISSUE run. X1 builds the shared installed-clone fixture
  (acceptance 4), and F6 depends on X1 and reuses it.
- coverage-and-dependencies #14, 'KR1, KR2, R2, N2 (depends_on)': 'Several producer edges are missing.' — applied:
  Added: X1 to KR1, F5 to KR2, KR1 and F4 to R2, and KR1 to N2.
- coverage-and-dependencies #15, 'F2 (ask)': 'F2 justifies the marker by saying answer detection must tell a framework
  comment from a person's.' — applied: Answer detection is removed from F2's ask. The ask now says that the author login
  decides (Decision 3) and that a marked comment from an operator-steered session still counts.
- coverage-and-dependencies #16, 'ST1': 'Decision 9's clarification names the docs map as an append-only file exempt
  from the overlap test.' — applied-differently: Per operator decision 7, ST1's spec decides whether the default exempt
  set includes docs/forLLMConsumption.md, which is edited in place rather than appended, and records the decision in its
  decision log. No operator question is asked.
- coverage-and-dependencies #17, 'K9 (criterion 4) and K2 (fleet settings)': 'The design says fleet legs need transcript
  retention raised past the longest park.' — applied: K2's fleet settings (acceptance 1) carry a transcript retention
  past the longest park; this is not a permission key, so Decision 13 holds. K9 still reports retention.
- coverage-and-dependencies #18, 'K2 (criterion 1), K1 (criterion 2), §2 Keeper': 'Some leg and tick details from the
  design appear in no acceptance criterion.' — applied: --verbose and --max-turns are added to K2 acceptance 1, the
  forge-pass cadence to K1 acceptance 2, and the keeper's own console to A1 acceptance 4.
- coverage-and-dependencies #19, 'K9 (criteria)': 'K9's ask says install records the project's account mode, but no
  criterion requires it.' — applied: K9 acceptance 1: install records the account mode, defaulting to no fleet account,
  for the keeper to read.
- coverage-and-dependencies #20, 'R1': 'R1 renders rule files and Kiro steering files but not CLAUDE.md' — applied: R1
  acceptance 1 and its areas now include the CLAUDE.md template that the Claude setup prompt embeds.
- coverage-and-dependencies #21, 'V2': 'V2 covers branch protection and the provenance check but not "CI rerunning every
  check"' — applied: V2 acceptance 4: the CI workflow the setup prompts install runs every check group through
  run_checks.py with no fail-fast, as a text test asserts. The title says so too.
- coverage-and-dependencies #22, 'A4, K9, CX1': 'These issues change runtime behaviour but have no automated end-to-end
  check' — applied: End-to-end criteria added: A4 acceptance 5 (a container scenario in F6's ubuntu e2e job), K9
  acceptance 5 (install, selftest and status on a fresh installed clone), and CX1 acceptance 4 (a Codex hook contract
  test in the client-contract job).
- coverage-and-dependencies #23, 'K4 (criterion 3) and §5.8 "land"': 'No e2e criterion covers a leg parked on landing
  #PR' — applied: K4 acceptance 3 now applies check-landed only where the project runs the merge steward. Acceptance 5
  adds a landing scenario in a clone with the steward installed.
- coverage-and-dependencies #24, 'GL (placement and coverage refs)': 'GL cites Decision 12 for GitLab, but Decision 12
  names no forge.' — applied: An operator question is added; the recommendation keeps GL in M3. GL's implements and
  coverage drop D12, and GL's ask and wave 4's trigger say how a yes moves GL ahead of S1.
- coverage-and-dependencies #25, 'plan notes (filing mechanics)': 'The plan dispatches 34 intakes in one message, but
  all intakes write one shared top-level state file' — applied: Filing procedure: each intake dispatch gets its own
  state directory, named in its prompt. If an intake writes to the shared directory anyway, the rest of that wave is
  dispatched one at a time, and every body is re-read after filing.
- coverage-and-dependencies #26, 'P (criterion 1)': 'P's body risks exceeding intake's 4,000-byte cap' — applied: P's
  lines carry only the key and the issue number or wave, under milestone headings (P acceptance 1); titles live in the
  sub-issues and the plan.
- coverage-and-dependencies #27, 'K6 (upgrade path)': 'After the keeper fast-forwards a checkout, it keeps running its
  old code' — applied: K6 acceptance 3: when the fast-forward changed the keeper's own files, the keeper exits cleanly
  and the autostart restarts it on the new code.
- coverage-and-dependencies #28, 'H1 (ask and criterion 3) and N1': 'H1 claims its single run-id function makes N1 "one
  edit"' — applied: H1 acceptance 3 now covers every run-directory and counter derivation (gate_session_register,
  resolve_run_dir, counter_path, hooks.py, the supervisor). N1 is narrowed to that function, compatibility for old run
  directories, and dropping the redraw.
- coverage-and-dependencies #29, 'KR3': 'Nothing implements the headless Kiro selftest that sets Kiro's gate coverage' —
  applied: KR3 acceptance 3: selftest runs a headless Kiro leg, records the gates that fired and the kiro-cli version,
  and reports a version below the floor §8 names.
- coverage-and-dependencies #30, 'K3 (criterion 2)': 'The overlap test compares a candidate only against pushed
  branches.' — applied: K3 acceptance 2 now also compares a candidate against the paths each in-flight issue's body
  names.
- coverage-and-dependencies #31, 'plan (§6 sequencing) and next-steps question 1': 'Several §6 experiments run after
  building' — applied: P's ask records which §6 experiments run inside their builds (A1, X3) and why, and that the
  automatic-restart sign-on half of §6.3 is a residual the board reports. The operator question now asks for the CI
  job's model credential, with a host-only run as the alternative.
- tiers-and-repository-facts #0, 'plan (Tracking milestone, P, notes "NEXT STEPS" 3)': 'The plan says blocked-by edges
  keep later work out of selection' — applied: P is assigned to the operator at filing and carries 'Tier: n/a (tracking
  only)'. Children are filed in waves, with in-wave edges only after SEL's promotion, and the Tracking what_works_after
  is rewritten to match.
- tiers-and-repository-facts #1, 'G1': 'AC3 and the ask ("gate_claim counts a fleet-owned issue lock as live") target a
  mechanism gate_claim does not have.' — applied: G1's gate_claim criterion is dropped: under Decision 11 the leg claims
  for itself, so claim-check exits 0 as it does today. The lock-liveness rule for a parked fleet leg moves to G2
  acceptance 4 (work-issue Step 2 and the orchestrator's SELECT).
- tiers-and-repository-facts #2, 'G1 (and H1 areas)': 'gate_stop_failure is a StopFailure recorder.' — applied: G1
  acceptance 2 is worded as the finding proposes. H1 lists gate_stop_failure and the supervisor as run_is_released
  callers, and names its Stop gates as gate_issue_loop, gate_session_verdict, gate_spec_stop and gate_no_idle_wait.
- tiers-and-repository-facts #3, 'H1': 'H1's mechanism is that run_is_released gains the session and project' — applied:
  H1's ask and acceptance 1 add the release rule both to run_is_released and to gate_issue_loop's own release sequence,
  preferably by making gate_issue_loop call the shared predicate, and cover gate_spec_stop and gate_no_idle_wait. K4 now
  says 'judge's backoff, called with H1's new arguments'.
- tiers-and-repository-facts #4, 'F4': 'Tier S does not fit.' — applied: F4 is re-tiered to M, with its design choice
  and components as the reason. Acceptance 3 keeps the Claude registration exec-form and makes the Kiro command strings
  use the same resolution; hooklib.python_interpreter is added to its areas.
- tiers-and-repository-facts #5, 'F2': 'Tier S does not fit. F2 changes three components that send comments
  independently' — applied: F2 is re-tiered to M. Acceptance 4: the steward's last_landing and claim_started parse
  marked comments unchanged.
- tiers-and-repository-facts #6, 'K2, K9, K10': 'Three issues that change runtime behaviour and are filed now name no
  end-to-end scenario' — applied: End-to-end criteria added. K2 acceptance 5: start with --session-id, resume with
  --resume, and abort when hooks are disabled. K9 acceptance 5: install on a fresh clone, then selftest and status. K10
  acceptance 5: a direct-mode project with two ready issues runs one leg, and a forced Red sample cuts L
  multiplicatively.
- tiers-and-repository-facts #7, 'G2': 'AC5 requires every always-loaded rule that prescribes a wait to name the fleet
  park, but the areas list only' — applied: Added to G2's areas: native-tools-over-shell.md, ci-owns-the-test-suite.md,
  the rule and steering copies in prompts/setup-claude.txt and prompts/setup-kiro.txt, and test/test_session_title.py.
  Acceptance 5 covers them.
- tiers-and-repository-facts #8, 'F1': 'F1 has two problems.' — applied: Acceptance 5 is restated: the new
  test_suite_semaphore.py pins run, status and selftest before the change, and selftest passes after it. F1 is re-tiered
  to M, with the two new interfaces as the reason.
- tiers-and-repository-facts #9, 'K7, A4': 'Both are tiered S, but each adds a new interface or carries open design
  choices.' — applied: K7 and A4 are both re-tiered to M: K7 for its new subcommand and answer record, A4 for its
  feature-level design choices.
- tiers-and-repository-facts #10, 'R3 (and R2)': 'The tiers are inconsistent.' — applied: R3 is re-tiered to L (a cross-
  cutting move plus a layout migration). R3 now depends on KR2, which creates clients/kiro/skills/, and on R2 (both edit
  the renderer).
- tiers-and-repository-facts #11, 'P': 'P's body probably exceeds the intake cap of 4,000 bytes.' — applied: P's
  checklist lines are key plus '#N' or '(wave k)'. P acceptance 5 requires a dropped line to carry its reason and its
  routing (fixed, one gated issue, or a findings-ledger row).
- tiers-and-repository-facts #12, 'plan notes (filing step)': 'The linking calls take the issue's REST id, not its
  number.' — applied: Filing procedure: record each created issue's `id` from create-issue's printed JSON
  (cmd_create_issue prints the created issue), and pass --field sub_issue_id=<id> and --field issue_id=<id>, as
  families/issues.py declares.
- tiers-and-repository-facts #13, 'F6, X1': 'Both need "a clone of an ephemeral sff-test-* repository with the framework
  installed"' — applied-differently: The installer criterion lives in X1 (acceptance 4), not F6, because F6 now follows
  X1 for ci.yml. F6 reuses the fixture, which copies src/hooks/ into the clone's .claude/hooks/ and writes `hooks.py
  registration` into its settings.
- tiers-and-repository-facts #14, 'M0 milestone ("Every issue is independent except F3")': 'Several M0 issues meant to
  run in parallel sessions edit the same files' — applied: F6 now follows X1 (ci.yml and the fixture) and F5 follows F3
  (work-issue.md and the orchestrators), plus the other same-file edges listed under coverage-and-dependencies #12. The
  M0 text states the order.
- tiers-and-repository-facts #15, 'ACC (and K6)': 'Two smaller path and rule gaps.' — applied: In ACC's areas, the
  transports are replaced by github_wrapper.py, gitlab_wrapper.py and merge_steward.py's token loading. K6's areas gain
  clients/claude/rules/keep-git-clean.md and its Kiro steering copy (one fleet clause).
- tiers-and-repository-facts #16, 'X3': 'X3 is filed as Subject: process' — applied: X3's subject is set to product.
- tiers-and-repository-facts #17, 'not_issues (CI credentials)': 'Two automated checks need CI credentials that no
  not_issues line covers.' — applied-differently: KR1's CI kiro-cli login and CX1's CI Codex login are added to
  not_issues as operator setup, asked when each issue starts. ACC needs no second login: whether a comment counts
  depends on the configured answerers and fleet login, so one test login exercises both paths (ACC acceptance 5).
- tiers-and-repository-facts #18, 'F5': 'AC5 pins "every Claude and Kiro text that describes Step 5 or Remote Sync", but
  the areas omit prompts/setup-claude.txt' — applied: prompts/setup-claude.txt and the matching setup-kiro.txt passages
  are added to F5's areas, and acceptance 5 includes the setup prompts.
- tiers-and-repository-facts #19, 'K1': 'K1 is the foundation of a new subsystem, which proportionality.md defines as
  L.' — applied: K1 is re-tiered to L. The reason names its three interfaces and the release-skew and import decision
  its spec settles.
- tiers-and-repository-facts #20, 'A2': 'AC2 needs a test "on the Linux CI runner" that runs `systemd-run --user
  --scope` and cgroup.kill.' — applied: A2 acceptance 2: CI always proves the process-group fallback, and proves the
  user scope only when the job provides a systemd user manager; the job states which path it proved.
- tiers-and-repository-facts #21, 'F5, G2, C1 (e2e)': 'The e2e harness drives a fake claude that never executes command
  texts.' — applied: X3 acceptance 2 and 3 cover park on PR CI and resume with /continue-work [fleet] (G2), the spec-
  approval push and a Remote Sync test-merge (F5), and /auto-work as the front door (C1). X3 depends on C1, and the e2e
  field of G2, F5 and C1 reads 'E2E: through X3'.

## 9. The final check and what it changed

The final check confirmed that the revision handled every finding above, that the dependency graph has no unknown key,
no cycle, no issue filed in a wave before one it depends on and no issue without a wave, and that every path this plan
names that is not marked new exists. It found five should-fix gaps and six minor ones; all eleven are applied in place:

- Decision 15 ships verify-on-exit and the server-side rules together: V2 now moves with V1 into wave 3 if X1 refutes
  §6.1, and S1 then depends on V2 (wave table, V1, V2).
- Decision 8 across hosts: K10 no longer admits on a check for live claims, which two hosts could pass in the same
  window before either leg claims; it takes a project-level ordered record on the board issue first, and W1's
  two-keeper scenario proves it on a direct-mode fixture project (K10, W1).
- Filing: each issue gets its edges, its sub-issue link and its milestone before the next one is created, blocking
  issues first, and a wave is filed only while no backlog loop runs here (§1).
- A dead host's issues are re-admitted: the retire-by-host release also clears the in-progress label and the assignment
  when no live record remains, and W1's forge test shows a second host taking the issue after the lease (F3, W1).
- R3 changes how a leg is launched, so its e2e field now names the client-contract launch scenarios and F6's fake leg
  run through the rendered skills, and R3 depends on X1.
- Minor: SEL also covers the named-issue path of /auto-work and /issues-work in both clients and settles GitLab as links
  only, so it stays tier S; H1's derivation list includes gate_issue_loop's repair text; N2 depends on ACC, GL and A4;
  wave 4 is filed when X3 and K7 have closed; K9's selftest checks the host's user-level transcript retention, which
  any session's cleanup applies to every project, and the keeper caps a park at it.

## 10. The issues as filed (2026-12-20)

All 49 issues were filed on 2026-12-20 through issue-intake in one workflow run. Each issue was filed once every issue
it waits for had a number, which took 23 layers of the dependency graph. P is #89: it is assigned to the operator and
has no label. Every child has the `enhancement` label, its milestone, a sub-issue link to #89, and one native
blocked-by edge for each issue its Blocked-by line names. The questions and answers of §2 are on #89 verbatim, in the
comment of 2026-12-20. Numbers 90 to 93 and 95 belong to a sibling session's framework-update issues, which were filed
in the same hour.

**Verification.** A script re-read every issue through the wrapper after the corrections below. It checked the body
size (at most 4,000 bytes), the three provenance lines, the Subject, the open state, and that the Blocked-by line names
exactly the expected numbers. It also checked the Parent line, the milestone, the parent link and the native edges. The
result was 49 issues with 0 problems.

**Corrections made while filing.** The intake agents recorded 86 corrections against this plan's text, on 33 issues.
Most of them do one of three things:
- mark a path new in the issue that creates it (`test/e2e/` in F6 #103, the keeper package in K1 #107);
- replace a plan key with its issue number;
- cite a design-note heading by its real name.

A few correct a repository fact, for example: SEL's `clients/kiro/prompts/auto-work.md` reads no arguments, so it has no
named-issue path today. Where an issue and this plan differ on a repository fact, the issue is the record.

**The checkers' findings.** Five adversarial checkers compared every body with its section here. They reported 23
findings, 7 must-fix and 16 minor, and 21 of them were applied, among them:
- P regained the sentence on the two questions verbatim and the sentence on the §6 experiments.
- X1's V1/V2 contingency now names only the edge S1←V2, as the V1 and V2 sections say.
- C1 lost an added sentence that named K9 as the source of `fleet.py status`. K1 builds that verb.
- KR1's last work item now revises KR3, not V1, because V1 closes before KR1 starts.

S1's conditional "If GL moves into M2" was removed, because Q2 settled it. KR2's "R3 (plan key; not yet filed)" now
reads #136. The two title findings were rejected: H1 and F5 asked to restore the plan's longer headings, but the intake
template keeps titles to about 70 characters, and both bodies carry the full wording.

**The readiness check (2026-12-22).** Before workers start, every issue was re-read through the wrapper and compared
with this table: 49 open, 48 sub-issues of #89, every Blocked-by line equal to the native edges, every body within
4,000 bytes. Then six batch checkers, one cross-cutting checker and five adversarial verifiers judged each body against
the repository, the design note and this plan. Of 27 must-fix findings, 21 were confirmed or partly confirmed and
applied, and 6 were refuted. Of the 30 minor findings no other fix already covered, all were confirmed or partly
confirmed: 29 were applied, and the one
on SEL (#98), which a worker had already claimed, went onto that issue as a comment. The revisions touch 33 bodies. The
fixes include the stale ci.yml paths of F6, KR1 and CX1, X1's unpinned Claude Code install, the operator setup that ST1,
GL, V2, CX1 and CX2 need, K3's admission order and lost-claim signal, V1's corroboration by released phase, X3 on the
Linux runner, and the new edge K5←K9 (K9 builds the `--bare` probe K5 uses). One choice was decided rather than asked,
because it is reversible and the committed delivery and cap settings set the precedent: a project is fleet-enabled
when its committed project settings switch the fleet on, off by default (C1). Where an issue and this plan differ, the
issue is the record.

In the table, "wave start" marks the edges that carry a wave's start condition (§3) rather than a dependency of the
section.

| Key | Issue | Wave | Milestone | Blocked by (as filed) |
|---|---|---|---|---|
| P | #89 | 1 | Tracking | none |
| SEL | #98 | 1 | M0 Proof and primitives | none |
| X1 | #99 | 1 | M0 Proof and primitives | none |
| F1 | #94 | 1 | M0 Proof and primitives | none |
| F2 | #97 | 1 | M0 Proof and primitives | none |
| F4 | #96 | 1 | M0 Proof and primitives | none |
| F3 | #101 | 2 | M0 Proof and primitives | F2 #97, SEL #98 |
| ST1 | #100 | 2 | Steward throughput | F2 #97 |
| H1 | #104 | 2 | M0 Proof and primitives | X1 #99, F4 #96 |
| F6 | #103 | 2 | M0 Proof and primitives | X1 #99 |
| ST2 | #102 | 3 | Steward throughput | ST1 #100 |
| F5 | #105 | 3 | M0 Proof and primitives | F3 #101, F4 #96, ST2 #102 |
| G1 | #106 | 3 | M1 One headless worker on one Windows host | H1 #104 |
| G2 | #108 | 3 | M1 One headless worker on one Windows host | H1 #104, X1 #99, F5 #105 |
| K1 | #107 | 3 | M1 One headless worker on one Windows host | F1 #94, H1 #104, F6 #103 |
| K2 | #110 | 3 | M1 One headless worker on one Windows host | K1 #107, X1 #99 |
| K8 | #109 | 3 | M1 One headless worker on one Windows host | K1 #107, F2 #97 |
| A1 | #111 | 3 | M1 One headless worker on one Windows host | K1 #107, K8 #109 |
| K3 | #112 | 3 | M1 One headless worker on one Windows host | K2 #110, F3 #101, F5 #105, SEL #98 |
| K4 | #113 | 3 | M1 One headless worker on one Windows host | K3 #112, G2 #108, K8 #109 |
| K5 | #115 | 3 | M1 One headless worker on one Windows host | K4 #113, K8 #109, K9 #114 |
| K6 | #117 | 3 | M1 One headless worker on one Windows host | G1 #106, K4 #113, K8 #109 |
| K7 | #118 | 3 | M1 One headless worker on one Windows host | K4 #113, K8 #109 |
| K9 | #114 | 3 | M1 One headless worker on one Windows host | K2 #110, K8 #109, A1 #111 |
| C1 | #116 | 3 | M1 One headless worker on one Windows host | K9 #114, F5 #105 |
| X3 | #119 | 3 | M1 One headless worker on one Windows host | K5 #115, K6 #117, K9 #114, C1 #116 |
| K10 | #122 | 4 | M2 First fleet release: several workers on several hosts | K6 #117, A1 #111, X3 #119, F3 #101, K8 #109, K7 #118 (wave start: K7) |
| W1 | #124 | 4 | M2 First fleet release: several workers on several hosts | K8 #109, K4 #113, F3 #101, K10 #122, K7 #118 (wave start: K7) |
| A2 | #120 | 4 | M2 First fleet release: several workers on several hosts | K1 #107, A1 #111, X3 #119, K7 #118 (wave start: X3, K7) |
| A3 | #123 | 4 | M2 First fleet release: several workers on several hosts | K1 #107, A2 #120, X3 #119, K7 #118 (wave start: X3, K7) |
| S1 | #125 | 4 | M2 First fleet release: several workers on several hosts | K9 #114, W1 #124, A2 #120, A3 #123, K7 #118 (wave start: K7) |
| V1 | #121 | 4 | M4 Kiro CLI worker | K4 #113, K9 #114, X3 #119, K7 #118 (wave start: X3, K7) |
| CAP | #127 | 5 | M3 Spending controls, answers by comment and reach | K10 #122, S1 #125 |
| ACC | #128 | 5 | M3 Spending controls, answers by comment and reach | K7 #118, K9 #114, S1 #125 |
| GL | #129 | 5 | M3 Spending controls, answers by comment and reach | W1 #124, S1 #125 |
| A4 | #126 | 5 | M3 Spending controls, answers by comment and reach | A1 #111, A2 #120, S1 #125 |
| V2 | #130 | 5 | M4 Kiro CLI worker | F3 #101, S1 #125 |
| KR1 | #131 | 5 | M4 Kiro CLI worker | H1 #104, F4 #96, X1 #99, V2 #130 |
| KR2 | #132 | 6 | M4 Kiro CLI worker | KR1 #131, G2 #108, C1 #116, F5 #105, V1 #121 (wave start: V1) |
| KR3 | #133 | 6 | M4 Kiro CLI worker | KR2 #132, V1 #121, V2 #130 |
| R1 | #134 | 7 | M5 Shared instruction source | G2 #108, F5 #105, K6 #117, KR3 #133 |
| R2 | #135 | 7 | M5 Shared instruction source | R1 #134, F3 #101, KR1 #131, F4 #96 |
| R3 | #136 | 7 | M5 Shared instruction source | R2 #135, C1 #116, KR2 #132, X1 #99 |
| R4 | #137 | 7 | M5 Shared instruction source | R3 #136 |
| N1 | #138 | 8 | M6 Codex CLI worker | K2 #110, KR1 #131, CAP #127, R4 #137 (wave start: R4) |
| N2 | #139 | 8 | M6 Codex CLI worker | N1 #138, R2 #135, KR1 #131, R4 #137, ACC #128, GL #129, A4 #126 |
| CX1 | #140 | 8 | M6 Codex CLI worker | N2 #139, R4 #137 |
| CX2 | #142 | 8 | M6 Codex CLI worker | CX1 #140 |
| CX3 | #141 | 8 | M6 Codex CLI worker | V1 #121, CX1 #140, V2 #130, CAP #127 |

## 11. Bedrock access for the client-contract job (X1)

Researched on 2026-12-20 and revised on 2026-12-21, when the operator ruled GitHub out as an identity provider: "We
CANNOT use github as an identity provider. This will cause issues with the security scanning on these AWS accounts."
Each point names the source it was checked against; the points that were not checked are listed under "Not verified".

Re-checked on 2026-12-25 against the current AWS, GitHub and Claude Code documentation and the runner projects of the
gateway and chess. Three things had moved under the 2026-12-21 text. Bedrock launched Opus 5.6 and Sonnet 5.6 on
2026-12-21 (their model cards), Claude Code's unpinned Bedrock defaults are now those two models under the us. and
global. prefixes, and Bedrock refuses Opus 5.6 until the region's data-retention mode allows human review
(code.claude.com/docs/en/amazon-bedrock, "Pin model versions" and "Data retention on Amazon Bedrock"). A new runner
project gets a filter group of the event alone, which gives a runner to every queued job that names its label
(CodeBuild, action-runner.html, step 1). And CodeBuild's account quota for concurrently running Linux/Small builds is
listed with a default of 1 (CodeBuild, limits.html). The operator setup, the permissions policy, the job and "Not
verified" below follow the re-check.

**Where CI runs.** Every job of `.github/workflows/ci.yml` (verify, forge, forge-gitlab, report) declares
`runs-on: ubuntu-latest`, and run 50757271580 ran all seven of its jobs on GitHub-hosted runners. CodeBuild appears only
as the backup route in `docs/codebuild-ci-backup-mechanism.md`, and no workflow uses a runner project.

**What the AWSBedrockGateway project does** (its checkout, read on 2026-12-21).

- Its active CI is GitLab (`.gitlab-ci.yml`) on shared runners. Its GitHub repository is a dormant archive: its jobs
  stay off while `GITHUB_DEPLOY_ENABLED` is unset.
- In both pipelines it reaches AWS with the static access keys of the IAM user that `cdk/ci_user_stack.py` creates,
  written to a named profile with `aws configure set` (`.gitlab-ci.yml` `.configure_aws_profile`, the deploy-dev and
  smoke-test jobs of its `.github/workflows/ci.yml`). That user holds no Bedrock permission. CI reaches Bedrock only
  through the deployed gateway, whose smoke tests use a Cognito client-credentials token.
- `cdk/ci_runner_stack.py` defines a CodeBuild runner project for its GitHub repository: the dev account in us-west-2,
  `aws/codebuild/standard:7.0`, one webhook filter group of `WORKFLOW_JOB_QUEUED`, and a classic token as the region's
  default GitHub source credential. Its service role writes its own log group and nothing else. Its runbook records
  the runner as deployed and dispatching on 2026-08-15, and until the archive was switched off, every archive push ran
  four jobs on it (run 34131887807, its ci.yml). Its two jobs that reach AWS use the static key and have not run on the
  runner (the runbook), and `docs/ci-aws-fallback-options.md` lists giving the role AWS permissions, and retiring the
  static keys, as open.

**What the operator's chess project does** (its checkout, read on 2026-12-21; it records the same rule, "We cannot use
OIDC with the AWS accounts we have", as the reason for its design).

- Its deploy jobs run on one CodeBuild runner project per AWS account. Each project's service role is trusted by
  `codebuild.amazonaws.com` under `aws:SourceArn` and `aws:SourceAccount`, as below, and may only `sts:AssumeRole`
  into that account's deploy role. The first step writes a profile with `credential_source = EcsContainer` and the
  deploy role's ARN, and no key exists: its workflows reference no `secrets.` value and request no `id-token`.
- Deploy runs in all three of its accounts concluded success through that chain; the first, on 2026-10-04, logged the
  profile written to `/root/.aws/config`, an authenticated caller in the target account, and seven stacks deployed.
  Both botocore and the CDK CLI, a Node program on the AWS SDK for JavaScript, read the container credentials through
  that profile. Its scheduled daily checks and an Android check run on runner projects the same way.
- It gives a pull-request job AWS rights only on a project of that job's own (an Android emulator launcher); its
  shared test runner's role holds log writes only. Its other pull-request jobs that need AWS rights, and its release
  jobs, assume roles that trust a GitHub OIDC provider another workload created in its dev account: the trust the
  operator's rule above excludes.
- What it measured, and the route below takes: `WORKFLOW_NAME` matches the run's name, so a workflow with a
  `run-name:` got no runner ("No build triggered for specified payload"); at the concurrent-build limit CodeBuild
  answers the job's webhook delivery with HTTP 400 and GitHub never redelivers it (55 refusals in 19 hours), so the
  job waits with no build and no log; a run queued before its runner project existed never gets a build; and a
  refused start leaves no build and no CloudTrail `StartBuild` event, only a webhook delivery.

The gateway proves the runner half; chess proves the credential half too: a runner build's steps receive the service
role through the container credentials, as root, for botocore and the JavaScript SDK. Neither has run Claude Code's
own binary on the default chain with no profile, passed the credentials to a non-root user, called Bedrock with the
service role's own session (chess's roles only assume a second role), or served a public repository. The route below
copies chess's runner design and gives the service role the Bedrock permissions itself. The first run's probe (below)
covers the first three gaps, and the settings under "Who gets a runner" the fourth.

**The route.** A CodeBuild runner project for this repository. For each queued job whose label names the project,
CodeBuild starts one build that runs that job and ends with it, under the project's service role. The role is trusted
by `codebuild.amazonaws.com` and holds the Bedrock permissions below. There is no identity provider, no access key and
no AWS secret in the repository. CodeBuild hands the role to the build through the container-credential variable
`AWS_CONTAINER_CREDENTIALS_RELATIVE_URI` (CodeBuild troubleshooting guide, written for builds; chess's runner builds
show that the credentials arrive, not which `AWS_CONTAINER_` variable carries them), and Claude Code uses the default
AWS SDK credential chain, which reads it (code.claude.com/docs/en/amazon-bedrock). The workflow sets no variable, but
every step, every action and every claude subprocess can use the role.

**Who gets a runner.** The repository is public, and a pull request from a fork runs its own workflow files, so it can
name the runner's label. GitHub's guidance is that self-hosted runners "should almost never be used for public
repositories" (docs.github.com, secure use reference). No workflow file can hold the boundary; three settings outside
the workflows do:

1. The webhook's one filter group: `EVENT` `WORKFLOW_JOB_QUEUED`, `ACTOR_ACCOUNT_ID` `^35574067$` (the owner) and
   `WORKFLOW_NAME` `^client-contract$`. CodeBuild matches `ACTOR_ACCOUNT_ID` (`ACTOR_ID` in the console) against the
   numeric id of the webhook payload's sender, never a login, and `WORKFLOW_NAME` works with `WORKFLOW_JOB_QUEUED`
   events only. Patterns are RE2, and a build starts when any one group matches (CodeBuild, "GitHub webhook events" and
   the `WebhookFilter` API reference). A job of a fork's pull request then gets no runner, and GitHub ends it after 24
   hours. `WORKFLOW_NAME` matches the run's name (chess measured that a `workflow_job` delivery carries the run's name
   as `workflow_name`), so the workflow declares no `run-name:`, and it binds a name, not a file: any branch's workflow
   may declare `name: client-contract`. The sender is what the filter holds. Chess declined a sender filter because its
   owner's agents push as the owner, so the filter would not narrow its boundary. Here too every push comes from the
   owner's login; what the filter refuses is a job whose sender is anyone else, such as a fork's pull request author.
2. Settings → Actions → General → "Approval for running fork pull request workflows from contributors": require
   approval for all external contributors. On 2026-12-25 the repository's policy was `first_time_contributors` (the
   wrapper, `actions/get-fork-pr-contributor-approval-permissions-repository`). GitHub warns that on a self-hosted
   runner an approved fork run executes on that runner (GitHub, "Managing GitHub Actions settings for a repository"),
   so a fork's run of client-contract is never approved.
3. A fork's commits are never pushed to a branch of this repository before its changes to `.github/` and `.claude/` are
   read: whoever pushes them becomes the sender.

Every account with write access can reach the role. Today that is the owner, whose login the fleet's workers also use.

**The GitHub credential.** CodeBuild needs a GitHub credential to create the webhook and register the runners. A
fine-grained personal access token limited to this repository needs Commit statuses read and write, Webhooks read and
write, and Administration read and write, plus Contents read for a private repository (CodeBuild, "GitHub and GitHub
Enterprise Server access token"). The console stores it from a project's credential field: Default source credential,
Manage default source credential, credential type Personal access token, service CodeBuild. The service Secrets
Manager would turn it into a secret the role must read (CodeBuild, multiple-access-tokens.html). Stored as the region's
default source credential, CodeBuild reads it itself and the service role needs no
access to it: the gateway's and chess's runner roles hold no read of their tokens, and their runners dispatched. A
project-level credential, a Secrets Manager secret or a CodeConnections connection, needs
`secretsmanager:GetSecretValue` or `codeconnections:GetConnectionToken` on the role, so every step could read a token
with administration rights on the repository. A region holds one default credential per server type: an import
replaces it (`ImportSourceCredentials` overwrites unless `shouldOverwrite` is false, CodeBuild API reference), and a
second one declared through CloudFormation fails ("any attempt to add more than one will result in an error", CDK
reference, `GitHubSourceCredentials`). The project therefore goes into a region where
`aws codebuild list-source-credentials` lists no GITHUB entry, and no token is ever imported in us-west-2, where the
gateway's credential is. If no such region suits, the token goes into a Secrets Manager secret that the project names
as its custom source credential, and the decision log records that steps can read it; such a secret also draws Security
Hub's rotation findings (SecretsManager.1 and .4), which chess's risk register accepts for its stored token.

**Operator setup (AWS console, GitHub settings).** In this order. The identity doing it needs administrator rights in
the account, the account needs a valid AWS Marketplace payment method (Bedrock, model-access.html), and the AWS CLI
is a current v2 release (the data-retention commands are recent). Since the operator's ruling of 2026-12-27, the role,
the project and the filter group of steps 6 to 8, and step 9 if wanted, belong in a CDK app; only the token of step 7
stays outside it ("The account" below). The console and CLI forms of those steps name the settings the app is to
declare.

1. Pick the account and region. One candidate is the gateway's dev account (its `config/aws_accounts.json`), where
   us-west-2 is out because the gateway's credential is there. The region needs no GITHUB entry in
   `aws codebuild list-source-credentials --region <region>`. Claude Code derives the inference-profile prefix from the
   region: us-* gives us., eu-* gives eu., ap-* gives apac., and any other region gives global. With no model pinned it
   uses Opus 5.6 as the primary model, billed at the Opus rate, and Sonnet 5.6 as the small model under the us. and
   global. prefixes; under eu., Opus 5.5 and Sonnet 4.5 stay the defaults until the account lists a 5.6 version there
   (code.claude.com/docs/en/amazon-bedrock, "Pin model versions"). The region is us-east-1, us-east-2 or us-west-1, or
   us-west-2 in another account. An eu-* region ties the small model to Sonnet 4.5, which reaches end of life on
   2027-04-08, and none of Opus 5.5, Opus 5.6, Sonnet 4.5 and Sonnet 5.6 has an apac. profile (their Bedrock model
   cards). Any other region gets global. profiles, which route to any commercial region and fail under a region-deny
   SCP that does not allow `unspecified` (Bedrock, global-cross-region-inference.html).
   `aws bedrock list-inference-profiles --region <region> --type-equals SYSTEM_DEFINED` must list
   `us.anthropic.claude-opus-5-6` and `us.anthropic.claude-sonnet-5-6`, and `us.anthropic.claude-opus-5-5` under
   option A of step 2. It shows what the region offers, not whether the account has access; step 5 checks that. Last,
   in the Service Quotas console, AWS CodeBuild's "Concurrently running builds for Linux/Small environment"
   (L-9D07B6EF, adjustable) must be at least the project limit of step 7, which cannot exceed it (CodeBuild,
   limits.html and create-project.html).
2. Decide with the security contact how CI meets Opus 5.6's data-retention gate. Unless the account is approved for
   zero retention, Bedrock refuses Opus 5.6 with a ValidationException until the region's mode is `aws_review` or the
   legacy `provider_data_share`. Under `aws_review`, AWS keeps the model's inputs and outputs for up to 30 days and may
   review flagged traffic, and the mode binds every Bedrock caller of the account in that region (Bedrock,
   data-retention.html; code.claude.com/docs/en/amazon-bedrock, "Data retention on Amazon Bedrock"). Option A
   (recommended): X1's settings file pins the primary model to the Opus 5.5 profile and pins the Sonnet model too,
   because an Opus-only pin also moves the background tasks to Opus (code.claude.com, "Pin model versions"). CI then
   runs Opus 5.5, not the default Opus 5.6, the account setting stays as it is, and the pin is moved by hand when Opus
   5.5 is retired. Decision 10 decided that the framework pins no model for its workers; this pin is this CI job's
   only. Option B: step 5 sets `aws_review`; the job pins nothing and runs the default models.
3. Ask the account's security contact to accept:
   - a CodeBuild GitHub source credential, which every CodeBuild project of the account and region shares (the chosen
     account holds none in eu-central-1: "The account" below);
   - a service role that may invoke Anthropic models, which any principal of the account allowed to start a build of
     the project can use (chess's threat model records the same exposure for its runners);
   - under option B, the `aws_review` mode;
   - the Anthropic licence, which the first invocation accepts; to approve it first, the model is denied by IAM or SCP
     until then (Bedrock, model-access.html);
   - that no SCP blocks a destination of the us. profile (us-east-1, us-east-2, us-west-2 and the source region), since
     a blocked destination fails the request (Bedrock, inference-profiles-support.html);
   - tags on the new role where the account runs the tagging standard (Security Hub IAM.24).

   For the review: Security Hub's CodeBuild.1 to CodeBuild.4 pass with this design while CloudWatch logs stay on, and
   IAM.1 and IAM.21 do not evaluate inline policies (Security Hub, codebuild-controls.html and iam-controls.html).
4. On GitHub, set the fork approval under "Who gets a runner", item 2. Do it before step 7: until step 8, the project's
   filter group gives a runner to every queued job that names its label.
5. Prepare Bedrock once per account. Under option B, read `aws bedrock get-account-data-retention --region <region>`
   first: `aws_review` or `provider_data_share` needs nothing, `none` goes back to the security contact, and otherwise
   run `aws bedrock put-account-data-retention --mode aws_review --region <region>`; there is no console page (Bedrock,
   data-retention.html). The Anthropic first-time-use form is required only for models older than Claude Opus 4.7, so
   the us. defaults and the Opus 5.5 pin need none (Bedrock, model-access.html). Invoke each model CI will use once as
   an administrator, in the Bedrock playground. The first call accepts the licence and starts the Marketplace
   subscription, which takes up to 15 minutes, and calls may succeed before it fails on a missing prerequisite. Then
   `aws bedrock get-foundation-model-availability --model-id <id> --region <region>` must report
   `agreementAvailability.status` `AVAILABLE` for each, with the model card's model id (`anthropic.claude-opus-5-5`,
   `anthropic.claude-opus-5-6`, `anthropic.claude-sonnet-5-6`), not a profile id (same page; the model cards).
6. Create the IAM role `sff-codebuild-runner-role` with the trust policy below (Roles, Create role, Custom trust
   policy; the AWS service choice for CodeBuild writes a trust with no project condition: CodeBuild,
   setting-up-service-role.html), and attach the permissions policy below as an inline policy (Permissions, Add
   permissions, Create inline policy, JSON). Whoever creates the project in step 7 needs `iam:PassRole` on it
   (CodeBuild, auth-and-access-control-iam-identity-based-access-control.html).
7. Create the CodeBuild project `sff-github-actions-runner` in the region before X1's workflow lands, because a job
   queued before the webhook existed never gets a build. Generate the token while the project form is open: GitHub
   shows it once, and the console stores it from the project's credential field. The token is made under Settings,
   Developer settings, Fine-grained tokens: resource owner the repository's owner, only this repository, the
   permissions under "The GitHub credential", and an expiry date chosen on purpose. The form defaults to 30 days
   (GitHub, "Managing your personal access tokens"), and an expired token shows only as jobs that wait for a runner,
   so X1 may record the date as chess does: in a file a test reads, failing 14 days before it. The project:
   - project type Runner project, Runner provider GitHub, Runner location Repository, this repository, and the
     credential as under "The GitHub credential";
   - image `aws/codebuild/standard:7.0` (Ubuntu, which the native Claude Code installer supports; the gateway ran
     setup-python on it) on EC2 Small, whose 4 GiB is Claude Code's minimum (code.claude.com/docs/en/setup; CodeBuild,
     build-env-ref-compute-types.html);
   - privileged mode off, and the buildspec left as it is, since a runner build ignores it;
   - build timeout 120 minutes and queued timeout 30 minutes;
   - the existing role from step 6, never a new service role;
   - CloudWatch logs to `/aws/codebuild/sff-github-actions-runner`;
   - a concurrent-build limit of 4 as the cost ceiling.

   Build-status reporting stays off, but a webhook-started build reports its status anyway, so the token keeps Commit
   statuses (CodeBuild, create-project.html). Leave CodeBuild's pull request comment approval at its default: it is not
   part of the boundary, because CodeBuild does not document whether it holds a runner job. The limit is the only hard
   bound on how many jobs call Bedrock at once. Over it a build is refused, not queued, so the queued timeout bounds
   only account-level queueing (CodeBuild, builds-working.html); GitHub never redelivers the refused delivery, and the
   job waits 24 hours. Set 4 now. X1 states its jobs per run, each matrix leg counted, and how many runs can overlap;
   if their product exceeds 4, the limit and step 1's quota are raised to it, or X1 records that the overflow is
   refused. Chess's limit, sized for one run, was hit daily until it was sized for overlapping runs (its runner
   project construct). A refused job is recovered by cancelling its run and re-running it (chess's stuck-job recovery
   workflow).
8. Replace the project's filter groups with the one group under "Who gets a runner": the tutorial's project gets a
   group of the event alone, and a build starts when any group matches (CodeBuild, "GitHub webhook events"). Write the
   group to a file and run `aws codebuild update-webhook --project-name sff-github-actions-runner --filter-groups
   file://<file> --region <region>`. `aws codebuild batch-get-projects --names sff-github-actions-runner --region
   <region> --query "projects[0].webhook.filterGroups"` must then show exactly that group. On GitHub, Settings →
   Webhooks lists the webhook CodeBuild created, Active and delivering Workflow jobs events. Its URL carries a secret
   and is copied nowhere (chess's wrapper never prints a hook URL's path or query). After the first build, give the log
   group CodeBuild created a retention period.
9. Optional: a budget on the account's Anthropic spend. Anthropic models are billed through AWS Marketplace under the
   model provider, not under Amazon Bedrock (each Claude model card, "Pricing"), so a budget filtered on the Amazon
   Bedrock service sees none of it. Filter on the product attribute Provider = Anthropic, which allows actual-cost
   alerts only (AWS Budgets, budgets-create-filters.html). It counts every caller of the account, the gateway's too in
   its dev account, so its deny action can stop CI for spend CI did not cause; only an AI cost budget filtered on the
   IAM principal sees the role alone, and it only alerts (AWS Budgets, create-ai-cost-budget.html). Classic budgets
   update up to three times a day, and Marketplace billing data can lag a day or two (AWS Budgets,
   budgets-managing-costs.html; the AWS Cost Management blog on AI cost governance). A budget action that stops calls
   attaches a customer-managed deny policy to `sff-codebuild-runner-role` through an execution role trusted by
   budgets.amazonaws.com, and runs at the threshold when set to run automatically (AWS Budgets, "Configuring a budget
   action"); the pages read document only a manual Reverse, no removal at a new period (AWS Budgets, "Reviewing and
   approving your budget action"). AI cost budgets update within minutes but block a whole account, through an SCP set
   from the Organizations management account; in the gateway's dev account that stops the gateway's calls too (AWS
   Budgets, budgets-action-block-bedrock.html).
10. Post on #99 the region, the project and role names, the token's expiry date, the quota value, option A or B, each
    model's availability and the security contact's answers. The token goes only into CodeBuild, and the webhook URL
    nowhere. The account id is not posted: it is recorded in `config/aws_accounts.json` ("The account" below), and X1
    needs only the names. AWS calls account ids not secret but to be shared carefully (AWS Account Management,
    manage-acct-identifiers.html).

**Trust policy.** Only CodeBuild may assume the role, and only for this project of this account (CodeBuild's
cross-service confused deputy guard).

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "CodeBuildRunnerProject",
      "Effect": "Allow",
      "Principal": {"Service": "codebuild.amazonaws.com"},
      "Action": "sts:AssumeRole",
      "Condition": {
        "StringEquals": {"aws:SourceAccount": "<account-id>"},
        "ArnLike": {"aws:SourceArn": "arn:aws:codebuild:<region>:<account-id>:project/sff-github-actions-runner"}
      }
    }
  ]
}
```

**Permissions policy.** It allows only Anthropic models, and only through the region's inference profiles: the
foundation-model statement holds only for a request made through such a profile, because it is conditioned on
`bedrock:InferenceProfileArn`, which Bedrock sets on the foundation-model evaluations only (Bedrock,
inference-profiles-prereq.html and global-cross-region-inference.html). Its region-less ARN is the one a global profile
is authorized against. The policy also allows profile discovery, the first-use Marketplace subscription when Bedrock
is the caller, and the writes to the project's own log group. The subscription statement holds
`aws-marketplace:Unsubscribe`, which Bedrock lists beside Subscribe and ViewSubscriptions (model-access.html). The
policy grants nothing on the GitHub credential, and no `bedrock:CountTokens`: the count-tokens API is not supported for
Opus 5.6, Sonnet 5.6 and Opus 5.5 (their model cards). The 2026-12-21 version allowed the foundation models without
the condition, which also allowed direct on-demand calls in any region.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "InvokeAnthropicInferenceProfiles",
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      "Resource": "arn:aws:bedrock:<region>:<account-id>:inference-profile/*anthropic.*"
    },
    {
      "Sid": "InvokeAnthropicModelsThroughProfiles",
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/anthropic.*",
        "arn:aws:bedrock:::foundation-model/anthropic.*"
      ],
      "Condition": {
        "StringLike": {
          "bedrock:InferenceProfileArn": "arn:aws:bedrock:<region>:<account-id>:inference-profile/*anthropic.*"
        }
      }
    },
    {
      "Sid": "DiscoverInferenceProfiles",
      "Effect": "Allow",
      "Action": ["bedrock:ListInferenceProfiles", "bedrock:GetInferenceProfile"],
      "Resource": [
        "arn:aws:bedrock:<region>:<account-id>:inference-profile/*",
        "arn:aws:bedrock:<region>:<account-id>:application-inference-profile/*"
      ]
    },
    {
      "Sid": "FirstUseMarketplaceSubscription",
      "Effect": "Allow",
      "Action": ["aws-marketplace:ViewSubscriptions", "aws-marketplace:Subscribe", "aws-marketplace:Unsubscribe"],
      "Resource": "*",
      "Condition": {"StringEquals": {"aws:CalledViaLast": "bedrock.amazonaws.com"}}
    },
    {
      "Sid": "RunnerProjectLogs",
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": [
        "arn:aws:logs:<region>:<account-id>:log-group:/aws/codebuild/sff-github-actions-runner",
        "arn:aws:logs:<region>:<account-id>:log-group:/aws/codebuild/sff-github-actions-runner:*"
      ]
    }
  ]
}
```

**The job (X1's work).**

- A workflow of its own, `.github/workflows/client-contract.yml`, named `client-contract` and with no `run-name:`,
  because the webhook's `WORKFLOW_NAME` filter matches the run's name; a test asserts both. Its triggers are X1's:
  pull requests touching test/client_contract/ or the keeper package, and the weekly schedule. The job's `if:` skips
  pull requests whose head repository is not this one, so a fork's job is skipped instead of waiting 24 hours for a
  runner. The `if:` is convenience, not protection; the protection is the three settings under "Who gets a runner".
- `runs-on: codebuild-sff-github-actions-runner-${{ github.run_id }}-${{ github.run_attempt }}`. A label that does not
  name the project leaves the job queued. `timeout-minutes: 105`, below the project's 120-minute build timeout, so
  GitHub ends the job before CodeBuild ends the build.
- `permissions: contents: read`. No AWS step: the service role reaches the build through the container-credential
  variable the platform sets. No step restores a cache (no `actions/cache`, no `cache:` input of a setup action),
  because a restored cache runs in a job that holds the role; chess's credentialed jobs follow the same rule.
- The first step is a probe that fails the job with its output: the names, never the values, of the variables that
  start with `AWS_CONTAINER_`; `id -u`; `aws --version`, installing a pinned AWS CLI when `command -v aws` finds none
  (the gateway never evidenced it on standard:7.0); `aws sts get-caller-identity`, whose ARN must be an assumed-role
  session of `sff-codebuild-runner-role`; and one `claude -p` call with the settings file below and `--max-turns 1`,
  whose `result` event must carry `is_error` false.
- Builds run as root (`id -u` prints 0), and Claude Code refuses `--dangerously-skip-permissions` as root. The suite
  therefore runs as a user the job creates, with Claude Code installed for that user (the native installer
  writes ~/.local/bin), and that one command passes through exactly the `AWS_CONTAINER_` variables the probe lists
  and `AWS_REGION`; `sudo` and `env -i` drop them unless they are named, the hazard chess guards against by keeping
  `AWS_CONTAINER_*` when it scrubs `AWS_*` from its CDK subprocesses. If one of them names a token file, that user
  must be able to read it. A scenario that needs no bypass mode may run as root instead; a test asserts the mode of
  every scenario.
- Pass a settings file with `--settings`. Its env block holds CLAUDE_CODE_USE_BEDROCK=1, AWS_REGION=<region>,
  DISABLE_AUTOUPDATER=1 and DISABLE_UPDATES=1. `--settings` takes precedence over the project's settings, so a pull
  request cannot redirect these values. Treat a pull request that changes `.claude/settings.json` as credential-bearing
  all the same, because it can add other env keys.
- The broken-credentials scenario (X1's third criterion) removes the role for its session only: its settings env sets
  every `AWS_CONTAINER_` variable the probe lists to the empty string, `AWS_EC2_METADATA_DISABLED` to true, and
  `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE` to empty files in the scenario's directory. It asserts that the
  session failed before it records the error category, so credentials that leak through fail the scenario instead of
  passing it.
- Run `actions/setup-python` before claude. The hooks in `.claude/settings.json` run `python`, and `claude -p` runs
  settings-file hooks in a folder that was never trusted (code.claude.com/docs/en/permissions).
- Install the current Claude Code release and record its version; the autoupdater stays off for the run, and no
  version is pinned (Decision 10). Judge the stream-json `result` event (`is_error` false, subtype `success`), not only
  the exit code.
- Under option A of operator step 2, the settings file's env block also pins the primary model to the region's Opus
  5.5 profile and pins the Sonnet model, with the variables of code.claude.com/docs/en/amazon-bedrock, "Pin model
  versions"; under option B it pins none. The client version floats either way.

**Not verified.**

- Four steps past what chess measured: Claude Code's own binary reading the container credentials with no profile,
  the variables' names in a runner build, a non-root user receiving them, and the service role's own session invoking
  Bedrock through the profile-only condition of the permissions policy. The probe settles all four on the first run;
  if one fails, the route fails there, before any scenario runs.
- Whether the accounts' security scanning accepts a CodeBuild GitHub source credential and a service role that may
  invoke Anthropic models (operator step 3).
- Whether and when the account lists eu. versions of Opus 5.6 and Sonnet 5.6; on 2026-12-26 eu-central-1 offered
  them only as `global.` profiles ("The account", operator steps 1 and 5).
- Whether the fine-grained token registers runners for this user-owned repository. AWS lists the token's
  Administration permission for the runner feature, and GitHub documents fine-grained tokens registering self-hosted
  runners (its Actions Runner Controller authentication page); neither names a user-owned repository, and the re:Post
  failures found are on organisations' private repositories. Chess's runners register with a broad token it inferred
  to be fine-grained, on a user-owned private repository. A refused token shows as a build failing in DOWNLOAD_SOURCE
  with "GitHub runner JIT configuration unavailable". The fallback is a classic token with `repo`, which alone covers
  the webhook (CodeBuild: `admin:repo_hook` is not needed with `repo`), reaches every repository of the account and of
  every organization it belongs to (GitHub, "Managing your personal access tokens"), and expires; it needs the
  security contact's acceptance again.
- Which sender a scheduled run's job event carries. The public aws-samples repository sample-collaborative-ai-dlc
  runs push, schedule and manual runs on a runner project filtered by `ACTOR_ACCOUNT_ID`, and reports that a fork pull
  request's job event names the pull request's author even after a maintainer approved the run (its CI runners page,
  observed 2026-12-08). Neither is GitHub documentation. A job that waits for a runner is the sign that something
  refused it, and the webhook's delivery log says what: chess read "No build triggered for specified payload" for a
  filter miss and HTTP 400 at the concurrency limit. The wrapper reads that log
  (`call repos/list-webhook-deliveries --path hook_id=<id>`). Chess's scheduled jobs do get runner builds, through
  projects with no sender filter; a weekly run may start hours late (chess measured 7 to 8).
  Chess also counted 14 of 177 schedule ticks of one workflow becoming runs since 2026-11-01, so a weekly tick can
  be dropped. GitHub keeps a webhook's deliveries for 3 days and shows them only to repository admins (GitHub,
  "Viewing webhook deliveries").
- Whether X1's workflow is a product file under templates/ci/ or this repository's own: project-specific.md's table
  names `.github/workflows/` as toolchain, and the manifest does not list it. X1 already reconciles the two.
- How this project's Stop and StopFailure gates behave in an unregistered CI session. `--max-turns` and
  `--max-budget-usd` bound the first run, but `--max-budget-usd` is a client-side estimate. The hard bound is the
  concurrent-build limit (step 7); a budget action (step 9) stops spend a day or more after a threshold, since classic
  budgets update up to three times a day and Marketplace billing data lags a day or two.
- Under option B, whether the data-retention mode must also be set in the destination regions of the region's
  profile: the Bedrock pages read on 2026-12-25 call the mode per region and per endpoint without saying. It does
  not arise in the `dev` account, whose step 2 is the pin ("The account").
- Whether a budget action attaches to a budget filtered by a product attribute. If the console refuses it, the service
  filter must name every Anthropic listing, and each new model is a new listing (operator step 9).

**The account (operator's answer, 2026-12-26).** The runner goes into the `dev` entry of `config/aws_accounts.json`:
account 000121429557, CLI profile `bestehorn-learning`, region eu-central-1. The operator's words: "This account and CLI
profile should be used to run the CodeBuild pieces". For that account the operator steps resolve as below, read through
the profile on 2026-12-26 (#99, the notes of 10:49 and 11:37 UTC); where they differ from the steps above, these hold.

- Step 1. eu-central-1 has no CodeBuild source credential and no CodeBuild project, so it can take the GitHub
  credential as its default; us-east-1 already holds a `GITHUB` one. The quota "Concurrently running builds for
  Linux/Small environment" is 300 there, so no increase is needed. `eu.anthropic.claude-opus-5-5`,
  `eu.anthropic.claude-sonnet-5-5`, `eu.anthropic.claude-haiku-5-5` and `eu.anthropic.claude-sonnet-4-5-20250929-v1:0`
  are ACTIVE; the first three each route to eu-central-1, eu-west-1, eu-west-3, eu-north-1, eu-south-1 and eu-south-2.
  Opus 5.6 and Sonnet 5.6 exist there only as `global.` profiles. Step 1's eu-* caveat does not bind this account, and
  these profiles replace its us. profile check.
- Step 2, decided: the job's settings file pins `eu.anthropic.claude-opus-5-5` and `eu.anthropic.claude-sonnet-5-5`,
  and no data-retention mode is set; `aws_review` matters only for Opus 5.6, which has no eu. profile. Unpinned, the
  eu. defaults would be Opus 5.5 and Sonnet 4.5 (step 1), so the pin moves the small model to Sonnet 5.5.
- Step 3 as listed, except that the SCP destinations to allow are the six EU regions above. The permissions policy's
  `arn:aws:bedrock:*::foundation-model/anthropic.*` covers all six.
- Step 5 already holds: `get-foundation-model-availability` answers AUTHORIZED, with agreement and entitlement
  AVAILABLE, for `anthropic.claude-opus-5-5`, `anthropic.claude-sonnet-5-5`, `anthropic.claude-haiku-5-5` and
  `anthropic.claude-sonnet-4-5-20250929-v1:0`, so no model-access form is outstanding.
- `sff-codebuild-runner-role` does not exist yet.

The operator's ruling of 2026-12-27 (#99): "All changes happen through CDK". The role, the runner project and its
filter group come from a CDK app in this repository that reads `config/aws_accounts.json` and deploys one runner stack
per account entry, so a new account is one entry and a deploy. That replaces the console and CLI forms of steps 6 to
8, whose settings the stack is to declare. The note leaves only the GitHub token's value outside CDK, so the log
group's retention and a budget of step 9, if one is wanted, belong in the CDK app too. The CDK app lands through its own
pull request and is deployed to the `dev` account from merged main before the client-contract workflow is added.

What remains for the operator, in order: step 3, the security contact's acceptance; step 4, the fork approval, before
the deploy; the token of step 7, saved as one line in `credentials/codebuild-github-token.txt` of the main checkout
before the deploy, which writes it into the secret that the runner stack's GitHub source credential is read from
("The CDK app" below; the token is never stored in the console, because eu-central-1 may hold only one GitHub source
credential and the runner stack declares it); and step 10. X1's workflow then sets `AWS_REGION=eu-central-1` in its
settings file.

**The CDK app (2026-12-27).** Steps 6 to 8, with step 8's log-group retention, are now `python -m cdk.deploy deploy`
(`docs/aws-runner.md`), run for each entry `<env>` of `config/aws_accounts.json`. Every name carries the entry's name
(DL-003 in `.claude/specs/issue-99-cdk-codebuild-runner/decisions/decision-log.md`): the role is
`sff-codebuild-runner-role-<env>`, the project `sff-github-actions-runner-<env>`, its log group
`/aws/codebuild/sff-github-actions-runner-<env>`, and X1's label
`codebuild-sff-github-actions-runner-<env>-${{ github.run_id }}-${{ github.run_attempt }}`. Where the steps, the
policies and the job above name these without the suffix, the suffixed name applies. The token goes from
`credentials/codebuild-github-token.txt` into the secret `sff/codebuild/github-token`, not through the console;
CloudFormation resolves the runner stack's default GitHub source credential from that secret, so the service role
still holds no read of the token.

**The routes not taken.**

- The gateway's own mechanism: an IAM user with an access key in a repository secret, written to a named profile with
  `aws configure set`, on GitHub-hosted runners. It needs no identity provider and no self-hosted runner on a public
  repository, but it is the stored key X1 excludes, and it needs rotation: Security Hub's IAM.3 fails a key older
  than 90 days, which chess's scan recorded on another workload's CI user. Chess's owner chose the runner route over
  this one on 2026-10-03, for chess's accounts and under the same rule.
- Calling Bedrock through the deployed gateway with a Cognito machine client. CI then holds no AWS credential, but it
  tests the gateway's path to Bedrock instead of Claude Code's, depends on the gateway being deployed, and stores the
  client's secret instead.
- The gateway's runner project. Its webhook serves one repository, and adding Bedrock to its role would widen the
  gateway's privileges.
