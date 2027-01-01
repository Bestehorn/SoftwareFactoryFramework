# Requirements — issue #172: work an issue in the no-commit mode: no tracker writes, end at an open pull request

Type: FEATURE. Tier: M. Binding decisions: DL-001 to DL-020 (`decisions/decision-log.md`). The ask is the body of issue
#172 and its comments: the #166 decisions, the #191 limit on AC-2, and the disclosure record carried over from #177.

## Overview

In the no-commit mode (#177) the target does not carry the framework, and a work session on it acts as an outside
contributor. Today a session claims, labels, comments on and closes the issue, commits its spec and ledger rows into
the branch, names `.gitignore` as the only remedy for an unignored file, and ends only after a merge or a landing.

This change makes a no-commit session write nothing to the target's tracker: the wrappers refuse every tracker write
and every approval, merge and enqueue, the filing gate refuses every issue creation, and the claim gate allows the
issue worktree without a claim. The spec, the evidence, the ledger rows and the lessons stay in the hidden tree; the
notes and questions go to `qa_log.md` and the run's state (DL-004). The rules and `/close-session` say where these
stay and name the clone's exclude file. The session ends when its pull request is open on the target (DL-005) and every
CI run of the head has passed; the maintainers merge. A target that requires a disclosure stops the session before the
branch push, and the install records that answer.

## Glossary

- **No-commit install** — a clone whose mode record holds `"mode": "no-commit"` (`install_mode.read_mode`, DL-002).
- **Mode record** — `<git common dir>/framework-install-mode.json`, which every worktree of the clone shares.
- **Refused verb** — a wrapper subcommand that writes to the target's tracker or lands a pull request:
  - GitHub: `start-issue`, `release-issue`, `label-add`, `label-remove`, `assign`, `issue start`, `issue release`,
    `issue label-add`, `issue label-remove`, `issue assign`, `comment-issue`, `update-issue`, `create-issue`,
    `reopen-issue`, `checklist` given a tick or untick option, `label create`, `approve-pr`, `merge-pr`,
    `enqueue-pr`, `dequeue-pr`;
  - GitLab: `issue create`, `issue comment`, `issue start`, `issue release`, `issue label-add`,
    `issue label-remove`, `issue assign`, `issue close`, `issue reopen`, `label create`, `mr approve`, `mr merge`,
    `enqueue-pr`, `dequeue-pr`;
  - on both, `call` of a record that is not a read record, except the companion creations of Rule 9 (GitHub
    `repos/create-for-authenticated-user` and `repos/create-in-org`, GitLab `tenant-scale#create-a-project`) and GitLab
    `ai-coding#update-a-merge-request` given no attribute but `description`, which the texts send only for the merge
    request `mr create` opened; the wrapper sends it for any merge request the token writes, and GitLab runs the
    quick actions its description holds.
- **Read record** — a `call` record whose REST method is `GET`, or whose GraphQL document is a query.
- **Work texts** — `clients/claude/commands/work-issue.md`, `auto-work.md`, `continue-work.md`, `close-session.md`
  and `clients/claude/agents/issue-work-orchestrator.md`.
- **Companion bound** — `python scripts/install_mode.py companion show` exits 0 (#174).
- **Disclosure answer** — the mode record's `disclosure` member, `required` or `not-required`; `unasked` when the
  record or the member is absent.
- **Head** — the last commit of the pull request's branch, named by its full SHA.
- **End state** — the verdict row whose Now cell is `pull request open — target CI green`.

## Requirements

### Requirement 1 — No tracker write from a no-commit clone (issue AC-1)

**User story:** As the operator of a no-commit install, I want a work session to leave the target's tracker as the
maintainers left it, so that the framework never appears there.

- **AC-1.1** WHILE the working directory's clone is a no-commit install, WHEN `scripts/github_wrapper.py` or
  `scripts/gitlab_wrapper.py` runs a refused verb, the wrapper SHALL exit 2 with one line on standard error naming
  the verb, the no-commit mode and the mode record, and SHALL send no request and start no merge steward.
- **AC-1.2** IF the mode record exists and `install_mode` cannot read it, THEN a refused verb SHALL exit 2 with a line
  naming the record and its problem, and SHALL send no request.
- **AC-1.3** WHILE the session's project directory is a no-commit install, the filing gate (`src/hooks/gate_filing.py`)
  SHALL block every issue-create call it finds, whatever its provenance lines, with a message that names the no-commit
  mode and the two routes left: fix the defect now, or add a findings-ledger row.
- **AC-1.4** The work texts SHALL state that in a no-commit install the session claims the issue only with the local
  lock, runs no refused verb, files no issue (the finding becomes a findings-ledger row), runs no
  `framework_update_issue.py file` (#183 owns the no-commit update), and writes every note and question that
  `issue-tracking.md` puts on the issue to the spec's `qa_log.md` and to the run's `resume_state.md`.
  `clients/claude/rules/issue-tracking.md` SHALL state the same claim and the same place of the notes.

### Requirement 2 — The claim gate allows the issue worktree (issue AC-2, as #191 limits it)

**User story:** As a worker in a no-commit install, I want to create the issue worktree without a tracker claim, so
that the one gate that demands a claim does not stop the work.

- **AC-2.1** WHILE the session's project directory is a no-commit install, WHEN the `claim-before-worktree` gate
  (`src/hooks/gate_claim.py`) sees a `git worktree add` for an issue, it SHALL allow the call without running the
  wrapper, and SHALL log the allow naming the no-commit mode.
- **AC-2.2** The hooks SHALL read the mode with a reader in `src/hooks/hooklib.py` that starts no process and never
  raises. For any bytes of the mode record it SHALL return the mode `install_mode._recorded_mode` returns for them, and
  nothing where that raises or there is no record.

### Requirement 3 — The work products stay in the hidden tree (issue AC-3)

**User story:** As a maintainer of the target, I want a contributor's pull request to carry the change and its tests
only, so that no framework file reaches my repository.

- **AC-3.1** The work texts SHALL state that in a no-commit install with no companion bound the spec directory is
  `<worktree>/.claude/specs/<slug>`, that Step 5 makes no spec commit and no spec push, and that every commit carries
  code and tests only.
- **AC-3.2** The work texts SHALL state that in a no-commit install with no companion bound the ledger rows and
  lessons `memory_compile.py` writes stay uncommitted in the hidden files of the main checkout, and that with a
  companion bound the bound branch of each step applies as written. "The findings ledger" of
  `clients/claude/rules/issue-filing-discipline.md` SHALL state that in a no-commit install the filing gate refuses
  every create, and that with no companion bound a row stays uncommitted.
- **AC-3.3** The work texts SHALL state that the pull request body names issue X with `Refs #X`, the change and its
  tests, and no path the clone's exclude file hides.

### Requirement 4 — The clean-tree checks honour the exclude file (issue AC-4)

**User story:** As a worker in a no-commit install, I want a tree whose only untracked files are the hidden install to
read as clean, so that no check tells me to edit the target's `.gitignore`.

- **AC-4.1** WHEN no tracked path of the working tree is changed and every untracked path is covered by the clone's
  exclude file, the reinjection gate (`src/hooks/gate_reinject.py`) SHALL print no uncommitted-change note.
- **AC-4.2** `clients/claude/rules/keep-git-clean.md` and Step 4 of `clients/claude/commands/close-session.md` SHALL
  name, for a no-commit install, an exclude entry written with `python scripts/install_mode.py exclude <entry>` as the
  remedy for an unignored never-commit file, in place of a `.gitignore` entry.

### Requirement 5 — The session ends at an open pull request with the target's CI green (issue AC-5)

**User story:** As the operator, I want a no-commit session to end when its pull request waits only for the
maintainers, so that I can close the session at a glance.

- **AC-5.1** The work texts SHALL state that in a no-commit install, once the pull request is open, the session lists
  the CI runs of the head (GitHub `ci runs --sha <full SHA>`, GitLab `mr checks <iid>`) and waits for each listed run
  (GitLab: the newest pipeline of each `ref`, a listing taken after a push leaving out every pipeline that a listing
  taken before that push held) with the wrapper's bounded foreground wait (`wait-run`, GitLab `pipeline wait`),
  re-issued while it exits 11. It lists the runs again after the last wait, and awaits a run the new listing adds the
  same way.
- **AC-5.2** The work texts SHALL state that WHEN every run of a listing taken after the last wait has concluded with
  success, issue X's row is the end-state row: PR `#<n> open` (GitLab `!<iid> open`), Tasks `—`, Next `maintainers`. A
  single-issue run then appends `Phase: DONE` and `Status: COMPLETED`, and a loop run goes on to its next issue.
- **AC-5.3** The work texts SHALL state that a run whose wait exits 10 and that has a failed job is fixed as Step 7
  fixes a red run; that any other run that does not conclude with success gives the row
  `blocked: CI run <id> did not pass`; and that only a second empty listing gives the row
  `blocked: no CI run on the head`. Each such row has an `AWAITING_USER` line naming the pull request.
- **AC-5.4** The work texts SHALL state that in a no-commit install the session runs none of Step 8's three delivery
  modes and not Step 7's first bullet, reads neither delivery setting, and runs no `record-landing` and no
  `check-handoff`.
- **AC-5.5** The work texts SHALL state that the close-out of a no-commit issue keeps its worktree, its local branch,
  its remote branch where one exists and its local lock, pushes nothing, and deletes its run watchdog, and
  `keep-git-clean.md` SHALL state the same but the watchdog. The work texts SHALL state that in a no-commit install no
  issue whose local lock exists is taken.
- **AC-5.6** WHILE the session's project directory is a no-commit install, the `session-verdict` gate SHALL accept
  `SESSION: CAN CLOSE` over an issue row whose Now cell starts with `pull request open`, and its refusal message SHALL
  name the end-state value among the Now values.
- **AC-5.7** WHILE the session's project directory is a no-commit install, the `issue-loop-gate` SHALL release a
  single-issue run whose Phase or Status is a completion value without asking `check-handoff`, whatever the delivery
  settings hold.
- **AC-5.8** `clients/common/docs/delivery.md` §1 and §7, `clients/claude/docs/run-identity.md` §5, the orchestrator's
  "The SESSION verdict" section, the `Issues` grammar of `close-session.md`, the `/goal` condition of `auto-work.md`
  and the definition of done of `continue-work.md` SHALL each name the end state for a no-commit install.

### Requirement 6 — A target that requires a disclosure stops the session before the push (#166 decision 5)

**User story:** As the operator of a target whose policy requires a disclosure, I want the session to stop before its
branch reaches the target, so that I can disclose by hand; the framework writes no disclosure.

- **AC-6.1** `install_mode.py set --mode no-commit --disclosure {required,not-required}` SHALL write the mode record
  holding both members. `set` without `--disclosure` SHALL write the mode only, replacing the record as today.
- **AC-6.2** IF `set --mode committed` is given `--disclosure`, THEN it SHALL exit 1, naming the option, and write
  nothing.
- **AC-6.3** `install_mode.py get --disclosure` SHALL print the disclosure answer: `required`, `not-required` or
  `unasked`. IF the member holds another value, or the record cannot be read, THEN it SHALL exit 1, naming the record.
- **AC-6.4** WHILE the working directory's clone is a no-commit install, WHEN `create-pr` or `mr create` runs and the
  disclosure answer is not `not-required`, the wrapper SHALL exit 2 with a line naming the answer and, for `unasked`,
  the `set` command the operator records it with, and SHALL send no request.
- **AC-6.5** The work texts SHALL state that in a no-commit install, before the branch is pushed for the pull request,
  the session runs `get --disclosure`. On anything but `not-required` it pushes nothing, opens no pull request and runs
  no `install_mode.py set`. Its row is `blocked: the target requires a disclosure`, or
  `blocked: no disclosure answer recorded` for `unasked`, and an `AWAITING_USER` line names the branch, the worktree
  and, for `unasked`, the `set` command the operator runs.
- **AC-6.6** `prompts/setup-claude.txt` Rule 8 SHALL hold the disclosure question in the five-line shape of
  `continuous-work.md`, with `required` first and marked `(Recommended)`. It SHALL be asked in Rule 6's one message
  with a `no-commit` answer, or, where `get` prints `no-commit` and `get --disclosure` prints `unasked`, in one message
  with the other questions that run asks. The answer SHALL be recorded with
  `install_mode.py set --mode no-commit --disclosure <answer>`.
- **AC-6.7** Rule 8's list of capabilities the no-commit mode lacks SHALL NOT name the work session's tracker writes
  and merge.

## Unchanged behaviour

- **UB-1** WHILE the mode record is absent or holds `committed`, every wrapper subcommand, the claim, filing,
  reinjection, session-verdict and issue-loop gates, and the committed steps of the work texts SHALL CONTINUE TO behave
  as today, and the end-state row SHALL CONTINUE TO be refused under `SESSION: CAN CLOSE`.
- **UB-2** The reinjection gate SHALL CONTINUE TO report an untracked file that no exclude or `.gitignore` covers.
- **UB-3** In a no-commit install every subcommand that is not a refused verb SHALL CONTINUE TO run as today, subject
  to AC-6.4 for `create-pr` and `mr create`.
- **UB-4** `install_mode.read_mode`, `setup_hooks.recorded_mode` and the git hooks' `recorded_mode` SHALL CONTINUE TO
  read `mode` and ignore every other member, so a `disclosure` member changes no mode they read.
- **UB-5** The test marker's refusal (`_refuse_unless_ephemeral`) SHALL CONTINUE TO run before the no-commit refusal.
- **UB-6** Rule 6 of `prompts/setup-claude.txt`, Rule 8's table rows, `hooklib.SESSION_TEMPLATE` and the
  `hooks.py selftest` result SHALL CONTINUE unchanged.
- **UB-7** The pre-push leak guard (#176) SHALL CONTINUE TO refuse a push whose new commits add or change a path an
  anchored entry of the exclude file names, unless a remote-tracking ref or the pushed line's remote commit holds it.

## Residuals

`design.md` § Residuals lists what this change leaves to other issues and to the findings ledger.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, the answers on #166 that bind this issue:

> Companion CI, local runs in stage 1

> No, the operator discloses by hand

> Team from stage 1

2026-12-31, the backlog run that picked #172:

> /auto-work
