# Requirements — issue #95: `/framework-update` and the update run, ask or automatic

Tier: M (DL-001). Design and decisions: `docs/reports/framework-self-update-coordination-2026-12-20.md` sections 3,
5, 6, 7 and 9; the update steps of #93, `scripts/framework_update_issue.py` (product:
`src/payload/scripts/framework_update_issue.py`). Design: `design.md`. Decisions: `decisions/decision-log.md`.

## User Prompts

The run that took this issue started from the operator's message (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #95):

> Use the issue intake agent to file the issues for the update mechanism

The issue's ask (verbatim):

> Add a `/framework-update` command (Claude, and the Kiro equivalent) with `status`, `mode auto|ask|off`, `approve`,
> `skip`, `hold`, `release`, and the run that applies an update. In `ask` mode the update issue asks the operator; in
> `auto` mode it is ordinary backlog at once. The run that applies it ends in a PR.

## Overview

#93 files one update issue per release and lets one worker take it; nothing applies it, answers it or steers it. This
change adds the operator's verbs to the update steps' script (`approve`, `skip`, `hold`, `release`, `status`, `mode`)
and the update run's failure verb (`fail`), the question an update issue carries in `ask` mode, the update run that
applies a taken release in the orchestrator (Claude and Kiro) and ends in a PR, the `/framework-update` command with
its Kiro counterpart, and their install and documentation texts.

## Glossary

- **The script**: `scripts/framework_update_issue.py`, its steps run from the project root.
- **Update issue, update PR, trunk, releases crossed, result file, record, live claim**: as #93's requirements define
  them. `<tag>` is an update issue's tag, the one in its title.
- **The labels**: #93's `framework-update`, `framework-update-hold` and `framework-update-awaiting-approval` (the
  waiting label), and `framework-update-needs-operator` (the needs-operator label, DL-003): an update issue the update
  run could not finish.
- **Hold issue**: an open issue titled exactly `Framework updates held` that carries `framework-update-hold` (`hold`
  creates it with that label alone).
- **Settings PR**: the PR (GitHub) or MR (GitLab) that `mode` opens, changing `update.mode` in `config/framework.json`.
- **Update run**: the orchestrator run that holds an update issue after `take` exited 0 and applies `<tag>`.
- **No-update-issue status**: the exit status of a verb whose issue is not an open update issue, or that found none.

## Requirements

### Requirement 1 — ask mode: the issue asks (issue AC-1)

- AC-1.1 WHEN `file` creates or retargets an update issue that carries the waiting label after its write, the body
  SHALL hold, between the provenance lines and `## Releases crossed`, a `## Question` section of at most five lines:
  one line naming `<tag>`, its branch `framework-update-<tag>`, the first line of `<tag>`'s tag message and the
  trunk's installed tag, then one line each for `/framework-update approve`, `/framework-update skip` and
  `/framework-update mode auto`, each saying what that answer does.
- AC-1.2 The first line of the tag message SHALL be set in an inline code span whose backtick string is longer than
  its longest backtick run; no line of the question SHALL begin with `/`.
- AC-1.3 WHEN `file` creates or retargets an update issue that does not carry the waiting label after its write, the
  body SHALL hold #93's `## Ask` sentence and no question; WHILE `update.mode` at the trunk is `auto`, a created update
  issue SHALL carry `framework-update` alone, ordinary backlog at once. An issue labelled waiting before the mode became
  `auto` keeps the label until `approve` removes it (AC-6.1's `mode auto` runs it).
- AC-1.4 No session SHALL ask the operator about an update issue: SELECT skips a waiting issue, the update run never
  puts a question to the operator, and the session start keeps its one information line (`UPDATE_WAITING_LINE`).

### Requirement 2 — approve and skip (issue AC-2)

- AC-2.1 WHEN the operator runs `approve <N>` for an open update issue N, the script SHALL comment the approval on N,
  then remove each of the waiting label and the needs-operator label that N carries, one label per removal call, and
  record `in-progress` with N, N's tag and `waiting_for_approval: false`.
- AC-2.2 WHEN N carries neither label, `approve` SHALL write nothing on the forge and record as AC-2.1 says.
- AC-2.3 WHEN `approve` runs without N, it SHALL act on the lowest-numbered open update issue that carries either
  label; IF none does, THEN it SHALL write nothing and exit with the no-update-issue status.
- AC-2.4 WHEN the operator runs `skip <N>` for an open update issue N, the script SHALL close every open update PR
  whose head is `framework-update-<tag>`, delete that branch when the remote has it, comment the skip on N, close N, and
  record `held` with N's tag and reason `skipped`, in that order; without N it SHALL act on the lowest-numbered open
  update issue.
- AC-2.5 IF N is not an open update issue, or `skip` without N finds none, THEN `approve` and `skip` SHALL write
  nothing and exit with the no-update-issue status.
- AC-2.6 `approve` and `skip` SHALL make one non-blocking attempt on the lock file and, IF another holder has it,
  SHALL do nothing and exit busy (#93 AC-8.2).

### Requirement 3 — mode, hold, release, status (issue AC-3)

- AC-3.1 WHEN the operator runs `mode <m>`, `<m>` one of `auto`, `ask`, `off`, and `update.mode` at the trunk after
  the step's fetch is not `<m>`, the script SHALL check the trunk's tip out in a detached worktree in a temporary
  directory, set `update.mode` there with `framework_settings.set_value`, commit `config/framework.json` alone, push the
  commit to a new branch with the lease that demands the branch be absent, open a settings PR of that branch against
  `delivery.trunk` through the wrapper, remove the worktree, print the PR's number and exit 0. It SHALL never merge;
  the trunk SHALL be unchanged.
- AC-3.2 WHEN `<m>` is already `update.mode` at the trunk, `mode` SHALL commit, push and open nothing and exit 0.
- AC-3.3 IF a step of AC-3.1 fails, THEN `mode` SHALL remove the worktree, open no PR, and exit with the error status.
- AC-3.4 WHEN the operator runs `hold` and no open issue carries `framework-update-hold`, the script SHALL add the
  label to the lowest-numbered open update issue, or, when none is open, create a hold issue whose body the filing
  gate accepts; WHEN an open issue already carries it, `hold` SHALL write nothing.
- AC-3.5 WHEN the operator runs `release`, the script SHALL close every open hold issue and remove
  `framework-update-hold` from every other open issue that carries it.
- AC-3.6 `hold` and `release` SHALL change no setting and no record: every step that checks the hold reads it from the
  forge's issue list (#93 AC-4).
- AC-3.7 WHEN the operator runs `status`, the script SHALL fetch the trunk and print one line naming `update.mode` at
  the trunk, every open issue carrying `framework-update-hold`, the lowest-numbered open update issue (its number, tag,
  each of the waiting and needs-operator labels it carries, and whether the claim check shows a live claim) and this
  clone's record; it SHALL write nothing.

### Requirement 4 — the update run (issue AC-4)

- AC-4.1 WHEN `take` exits 0 in SELECT of either orchestrator, the update issue SHALL become the run's current issue,
  and the run itself SHALL apply it in its UPDATE section, never through a subagent or another session; the detecting
  worker SHALL only run `file` and continue (#93 AC-1.1).
- AC-4.2 The update run SHALL work in the worktree `.claude/worktrees/issue-<N>` on the branch `framework-update-<tag>`
  fetched from the remote, `<tag>` the one `take` printed, and SHALL follow `prompts/update.txt` from a clone of
  `update.source_url`, pinning `<tag>` at its step 1 instead of the newest release, its step 8's push, PR, merge and
  enqueue replaced by AC-4.3 to AC-4.6.
- AC-4.3 The update run SHALL open its PR against the trunk with a body naming the issue as `Refs #<N>`, fix a red CI
  run in one pass as for any PR of the run, and land it per `delivery.merge`: merge, or enqueue under the merge
  steward.
- AC-4.4 Immediately before the merge or the enqueue, the update run SHALL run `hold-check` and read its issue, and
  SHALL merge or enqueue only when `hold-check` exits 0 and the issue is open and still titled `Framework update to
  <tag>`.
- AC-4.5 IF `hold-check` exits 11 or 13 there, THEN the run SHALL not merge, SHALL comment that line on the issue,
  release its claim, keep the PR and the branch, and go on with other work.
- AC-4.6 IF the issue is closed, or its title no longer names `<tag>`, there, THEN the run SHALL not merge, SHALL
  close its PR, delete `framework-update-<tag>` and release its claim.
- AC-4.7 WHEN its PR has landed, the issue SHALL close as any issue of the run closes under `delivery.verification`;
  an update issue the merge steward or the verdict watcher returns SHALL be claimed again with `take`, never the claim
  verb (#93 AC-5.1), and worked as `.claude/docs/delivery.md` §5 works returned work.
- AC-4.8 `prompts/update.txt` step 3 SHALL name the update run's branch `framework-update-<tag>`, the one `take`
  pushed, and SHALL keep the date-named branch for a run by hand.
- AC-4.9 WHEN `/work-issue` is given an issue labelled `framework-update`, it SHALL claim it with `take` and apply it
  as the orchestrator's UPDATE section says, never with the claim verb.

### Requirement 5 — a failed update (issue AC-5)

- AC-5.1 A red update PR SHALL be fixed like any red PR (AC-4.3), and a red run alone SHALL not mark the issue.
- AC-5.2 IF the update run cannot finish — `prompts/update.txt` stops, other than at its step 2 for `<tag>` (AC-4.7),
  or the orchestrator would escalate an issue — THEN it SHALL push its commits to `framework-update-<tag>` and run
  `fail <N> --run-id <run id> --reason <text>`.
- AC-5.3 WHEN `fail` runs for an open update issue N, the script SHALL ensure the labels, add the needs-operator
  label, comment the reason set in a fenced code block, and then release the claim with the given run id and host; it
  SHALL never close N or delete the branch, and SHALL write no record; IF N is not an open update issue, THEN it SHALL
  write nothing and exit with the no-update-issue status.
- AC-5.4 IF N carries the needs-operator label, THEN `take` SHALL claim and push nothing and exit with its waiting
  status, and SELECT of both orchestrators SHALL not select N.
- AC-5.5 `labels` SHALL create the needs-operator label beside the other three, and exit 0 when all four exist.

### Requirement 6 — the command and its texts (issue work items)

- AC-6.1 `clients/claude/commands/framework-update.md` SHALL carry `description`, `argument-hint`,
  `disable-model-invocation: true` and `allowed-tools`, and SHALL map `status`, `approve [N]`, `skip [N]`, `hold`,
  `release` and `mode auto|ask|off` each to its verb of the script; empty arguments SHALL run `status`, and `mode auto`
  SHALL also run `approve` without N, its no-update-issue status no failure.
- AC-6.2 WHEN `mode` prints a settings PR, the command SHALL drive it as the orchestrator's PR section drives a PR: its
  CI awaited in the foreground, bounded, a red run fixed in one pass, then merge or enqueue per `delivery.merge`.
- AC-6.3 `clients/kiro/prompts/framework-update.md` SHALL map the same subcommands from `$ARGUMENTS`; the Kiro
  README's Contents table and Install block, `prompts/setup-kiro.txt` 8A.5 (prose and copy line), a 9.4d
  `framework-update.kiro.hook` `userTriggered` spec and its appendix SHALL name it.
- AC-6.4 `prompts/setup-claude.txt` Part 6.1 SHALL install the command (prose and copy line) and its APPENDIX SHALL
  name `/framework-update`.
- AC-6.5 `docs/framework-update-check.md` ("Files", "Writers"), `docs/forLLMConsumption.md` and the script's docstring
  SHALL name the new verbs; the docstring SHALL state every verb's statuses, lines and records.

### Requirement 7 — the end-to-end proof

- AC-7.1 A forge-facing check on each forge, in an ephemeral `sff-test-*` repository, SHALL pass only when, in order:
  an ask-mode `file` creates the update issue with the waiting label and the question; `take` exits waiting with no
  claim and no branch; `approve` from the other machine leaves neither label and a comment; `take` exits 0 with the
  branch at the trunk's tip; a commit on that branch and a PR of it are opened; the other machine's `file` for a newer
  tag records the issue with its own tag, waiting for its PR; `status` names the mode, the issue and the record; `mode
  auto` opens a settings PR, leaves the trunk and the worktree list as they were; `hold` and `release` label and
  unlabel the issue, `hold-check` following each; `fail` labels, comments and releases, after which `take` exits
  waiting; `skip` closes the PR, deletes the branch and closes the issue; `hold` with no open update issue creates a
  hold issue and `release` closes it. CI's `forge` and `forge-gitlab` jobs SHALL run it.

## Unchanged behaviour

- UB-1 `prompts/update.txt` run by hand SHALL CONTINUE TO work, including in mode `off`: its date-named branch, its
  step 1 pin of the newest release and its step 8 merge on `hold-check` 0 or 13.
- UB-2 Running work SHALL CONTINUE TO be uninterrupted by an update: SELECT acts only where a worker selects, and the
  update run writes only its own worktree, branch, PR and issue, and this machine's main checkout only through
  `prompts/update.txt` step 9's guarded fast-forward.
- UB-3 #93's steps `file`, `take`, `hold-check` and `labels` SHALL CONTINUE TO exit with the statuses and print the
  lines they do today for every case they handle today.
- UB-4 The daily check SHALL CONTINUE TO behave as #90 specifies: `framework_update_check.py` is unchanged, with its
  command, statuses, output, files and record shapes.
- UB-5 Every wrapper verb SHALL CONTINUE TO take the arguments and print the output it does today; this change adds no
  wrapper verb.
- UB-6 SELECT SHALL CONTINUE TO rank every other issue as today, and the claim, release and claim-check verbs SHALL
  CONTINUE TO behave as today.
- UB-7 No step SHALL read an issue comment as an answer: approval stays the local `approve` (DL-005).

## Out of scope

- Detection (#90), issue creation and the branch lock (#93), the fast-forward of other machines (#92), release signing
  and the installer engine.
- The shipped paths gate (Q-001) and approval by a comment (#128, DL-005): `design.md` Residuals.

## Residuals

Listed in `design.md`, section Residuals.
