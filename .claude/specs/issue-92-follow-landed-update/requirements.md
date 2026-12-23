# Requirements — issue #92: machines follow a landed framework update

Tier: M (DL-001). Kind: FEATURE. The issue's open questions are settled in DL-002 (the contract-change marker),
DL-007, DL-012 and DL-013 (live and parked runs) and DL-004 (the update-issue report); the reviews in DL-006 to
DL-013. The design is `design.md`, D1 to D10.

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — operator
>
> > /auto-work
> >
> > The five non-negotiables: never ask which issue to do next; never stop until done; claim every issue
> > immediately; always work on the latest code; one worktree per issue and leave git clean.
>
> ## 2026-12-23 — orchestrator
>
> Selected #92 after #91 closed: it is unblocked, and it fixes an observed defect (`CONTRACT_VERSION` has been
> unchanged at every release tag since v2026.11.09, so no machine has ever been told about a release). Claimed at
> 2026-12-23T17:50:10Z, tier M. The issue's open questions are settled in DL-002 to DL-004.

## Overview

Today `hooklib.framework_stale` calls a checkout stale only when a fetched trunk's `CONTRACT_VERSION` is newer, and
that file has not changed across the release tags, so no release has reached a machine. After this change the
freshness check also compares the release tag of the marker, `<config dir>/FRAMEWORK_COMMIT`. When the checkout is
stale, the hooks compute one verdict (FOLLOW, HOLD, BLOCKED, DIVERGED, or UNCHECKED when git cannot tell, DL-011)
and tell the agent what to do. The agent
fast-forwards the checkout at once, except that a release that changes `CONTRACT_VERSION` waits while another
registered run of the clone is live and not parked. A checkout that cannot follow is reported and never forced.
Claude and Kiro behave alike.

## Glossary

- **Checkout** — the main checkout: `Context.project_dir` when `<project_dir>/.git` is a directory (DL-008). In a
  linked worktree the freshness check still runs and the session start prints only the lag line of AC-5.2; no
  verdict is computed, and the loop gate never refuses on account of a release.
- **Marker** — `<config dir>/FRAMEWORK_COMMIT`, one line `<sha> <YYYY-MM-DD> <release tag>`.
- **Release tag** — `vYYYY.MM.DD` or `vYYYY.MM.DD.N`, the marker's third field.
- **Trunk ref** — for each remote, the tracking ref `framework_stale` picks today (the `HEAD` symref target, else
  `main`, else `master`). Every command names it by its full ref, `refs/remotes/<remote>/<branch>` (DL-009).
- **Stale** — a trunk ref's marker names a newer release tag than the checkout's, or its `CONTRACT_VERSION` is newer.
- **Contract change** — the trunk's `<hooks dir>/CONTRACT_VERSION` differs from the checkout's (DL-002).
- **Touched path** — a path that `git diff --no-renames --name-only HEAD <trunk ref>` lists.
- **Registered run** — an entry of either host's registry, `<project dir>/<config dir>/agent-state/
  issue-work-orchestrator/registry.json` for `.claude` and for `.kiro` (DL-007).
- **Live**, **parked** — Requirement 3.
- **Update issue** — the issue titled `Framework update to <release tag>`, open or closed.
- **Loop gate** — `gate_issue_loop` (Stop). **Session start** — `gate_reinject` (SessionStart; Kiro `agentSpawn`).

## Requirements

### Requirement 1 — a newer release makes the checkout stale (issue AC-1)

- **AC-1.1** WHEN a trunk ref's marker names a release tag newer than the checkout's marker, THE freshness check
  SHALL report the checkout stale, whatever either `CONTRACT_VERSION` holds.
- **AC-1.2** THE freshness check SHALL compare release tags as integer tuples (year, month, day, N), an absent N
  being 0, so that `v2026.12.21.10` is newer than `v2026.12.21.2`.
- **AC-1.3** A checkout marker that is missing, or whose third field is not a release tag, SHALL count as older than
  any tagged trunk. A trunk marker whose third field is not a release tag SHALL be ignored.
- **AC-1.4** THE freshness check SHALL read the checkout's marker from the working tree, and every trunk ref's marker
  and `CONTRACT_VERSION` in its one `git cat-file --batch` call.
- **AC-1.5** WHEN the checkout is stale, THE check SHALL return the trunk ref, the trunk's and the checkout's release
  tags, the trunk's and the checkout's `CONTRACT_VERSION`, and whether the release is a contract change.

### Requirement 2 — a checkout that can follow is told to fast-forward (issue AC-2)

- **AC-2.1** WHEN the checkout is stale, HEAD is an ancestor of the trunk ref, no touched path is modified, staged or
  untracked, and no run holds the release (AC-3.2), THE verdict SHALL be FOLLOW.
- **AC-2.2** WHEN the verdict is FOLLOW, the session start SHALL print the command
  `git -C "<checkout>" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<remote>/<branch>`, followed
  by the instruction to read `<hooks dir>/REVISION_NOTICE.md`.
- **AC-2.3** WHEN the verdict is FOLLOW, BLOCKED or DIVERGED, THE loop gate SHALL refuse the stop of a run that has
  claimed unfinished work, once per run and trunk release. The acknowledgement file SHALL be keyed on the trunk's
  release tag, or on the trunk's `CONTRACT_VERSION` when the trunk has no tag.
- **AC-2.4** These texts SHALL state the precondition of AC-2.1 and AC-3.2 in the same words:
  `clients/claude/rules/keep-git-clean.md` "The one sanctioned move"; its Kiro copy in `prompts/setup-kiro.txt`
  8.29; Remote Sync step 1b of `clients/claude/agents/issue-work-orchestrator.md` and
  `clients/kiro/agents/issue-work-orchestrator.md`; `src/hooks/MIGRATION.md` §3b; `prompts/setup-claude.txt`
  Part 12.1 and Part 12.2b; and `prompts/update.txt` step 9.
- **AC-2.5** Remote Sync step 1b SHALL detect a release by comparing the marker and `CONTRACT_VERSION` of HEAD and the
  trunk with `git diff --quiet HEAD refs/remotes/<remote>/<main> -- <paths>`, never with a `ref:path` argument.

### Requirement 3 — a contract change waits for the other runs (issue AC-3)

- **AC-3.1** A stale release SHALL be a contract change exactly when the trunk holds a `CONTRACT_VERSION` that
  differs from the checkout's.
- **AC-3.2** WHILE the release is a contract change and another registered run of the clone, or a single-run spec
  state (AC-3.4), is live and not parked, THE verdict SHALL be HOLD, unless it is DIVERGED or BLOCKED.
- **AC-3.3** A registered run SHALL be live when the newest of its registry `last_heartbeat` and the modification
  times of its `resume_state.md` and `workflow_state.md` lies within `LIVE_WINDOW_SECONDS` of now. Its registry
  `status` SHALL NOT be read, and a run with no `resume_state.md` SHALL hold nothing.
- **AC-3.4** A registered run SHALL be parked when `hooklib.run_is_released` holds for each of its state files that
  exists, `resume_state.md` and `workflow_state.md`, or either records `Phase: PARKED` (DL-012). Each host's
  single-run spec state, `<config dir>/agent-state/spec-conductor/workflow_state.md`, SHALL hold as one run named
  `spec-conductor` while `run_is_released` does not hold for it, it does not record `Phase: PARKED`, and its
  modification time lies within `LIVE_WINDOW_SECONDS` of now (DL-013).
- **AC-3.5** The registered run of the current session SHALL never hold the release. Nor SHALL a single-run spec
  state whose `SESSION_ID` field names the current session; one without a `SESSION_ID` line is judged by AC-3.4.
- **AC-3.6** WHEN the verdict is HOLD, the session start SHALL say that there is nothing to do and name the run ids
  that hold the release. THE loop gate SHALL NOT refuse the stop on account of the release, and SHALL write one
  decision-log line per Stop event.
- **AC-3.7** `src/hooks/MIGRATION.md` §3 SHALL state that a release that changes the contract bumps
  `CONTRACT_VERSION`, and that its release notes say so.

### Requirement 4 — a checkout that cannot follow is reported, never forced (issue AC-4)

- **AC-4.1** IF HEAD is not an ancestor of the trunk ref, THEN the verdict SHALL be DIVERGED.
- **AC-4.2** IF a touched path is modified, staged or untracked, THEN the verdict SHALL be BLOCKED, and the report
  SHALL name those paths, at most `BLOCKED_PATH_LIMIT` of them.
- **AC-4.3** The verdict SHALL be decided in the order DIVERGED, BLOCKED, HOLD, FOLLOW. It SHALL be computed only
  for a stale checkout, and never cached.
- **AC-4.4** WHEN the verdict is BLOCKED or DIVERGED, the report SHALL say what blocks the move, that nothing is
  forced, and that the agent asks the operator in five lines. WHERE the trunk has a release tag, the report SHALL
  also tell the agent to search the update issue, open or closed, through the project wrapper's `issue search`; on
  an issue of exactly that title, to post one comment naming this host and the verdict, unless a comment naming
  this host and tag is already there; and with no such issue, to do nothing. The report SHALL print the host name,
  `socket.gethostname()`. The comment SHALL NOT name the blocking paths (DL-010).

### Requirement 5 — both clients, and each machine reports its own lag (issue AC-5)

- **AC-5.1** Every path the freshness check, the verdict and the messages use SHALL come from a `Host`
  (`config_dir`, `hooks_dir`): the session's own, and for the registries both (Glossary). Under the Kiro host,
  `kiro_hooks.py agentSpawn` and `kiro_hooks.py stop` SHALL report and refuse as the Claude events do, in Kiro's
  block form.
- **AC-5.2** Every stale report at session start SHALL name the trunk's release tag and the checkout's, and both
  `CONTRACT_VERSION` values when they differ.
- **AC-5.3** `prompts/update.txt` step 9 SHALL state that the update issue closes when its PR has landed, and that
  every other machine follows on its own and reports its own lag at session start.

### Requirement 6 — the end-to-end proof (issue E2E)

- **AC-6.1** `src/hooks/tests/test_framework_follow_e2e.py`, run in CI's `verify` job (`tests` leg), SHALL run the
  dispatcher `hooks.py` (`kiro_hooks.py` for Kiro) as a child process with session-start and Stop payloads, in a
  machine clone of a local bare remote to which a publisher clone pushes a release. It SHALL cover FOLLOW (then the
  printed command, then a session start that reports nothing stale), HOLD, BLOCKED, DIVERGED and one Kiro scenario.

## Unchanged behaviour

- **UB-1** THE freshness check SHALL CONTINUE TO read local tracking refs only, make no network call, and start at
  most three git processes whatever the number of remotes.
- **UB-2** A trunk whose `CONTRACT_VERSION` is newer than the checkout's SHALL CONTINUE TO make the checkout stale.
- **UB-3** THE cached check SHALL CONTINUE TO answer without starting git while the tracking refs, the checkout's
  `CONTRACT_VERSION`, its marker and the host are unchanged.
- **UB-4** THE loop gate SHALL CONTINUE TO refuse a run at most once per trunk release, and at the block cap SHALL
  CONTINUE TO write the acknowledgement itself and fall through to the brake.
- **UB-5** The hooks SHALL CONTINUE TO leave the checkout where it is: the agent runs the printed command.

## Residuals

Out of scope per `prompt.md`: detecting a release on the framework's remote (#90), the update issue and its lock
(#93), the update run and its command (#95). Further residuals are listed in `design.md` § Residuals.
