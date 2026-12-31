# Requirements — issue #106: give the gates a fleet mode and add a cooperative fleet stop gate

Tier: M. Kind: FEATURE. Scope: the fleet branches of `gate_reinject`, `gate_issue_loop` and `gate_stop_failure`, the
new PreToolUse gate `gate_fleet_stop`, and the one `hooklib.Context` method they share. It reuses #104's ownership
machinery (`.claude/specs/issue-104-fleet-parked-release/`) and changes none of it.

## User Prompts

Copied from `prompts.md`; no question was put to the operator.

> ## 2026-12-30 — the session prompt
>
> The operator invoked `/auto-work` to work the open-issue backlog autonomously. The issue-work orchestrator picked
> #106 and derived `prompt.md` from the issue body. No interview took place.
>
> ## 2026-12-30 — the driving prompt (issue #106 body, the ask verbatim)
>
> Ask: For a live fleet leg, gate_reinject and gate_issue_loop tell the leg to park at its waits and that the keeper,
> not the leg, fast-forwards the checkout, and they ask for no watchdog. gate_stop_failure prints nothing and records;
> for a keeper-owned run it still records the failure but writes no supervisor resume request, because the keeper
> resumes the leg itself and two drivers must not resume one session. A new PreToolUse fleet stop gate refuses further
> tool calls with 'park now' while the keeper's stop file for the session exists, the cooperative stop channel.
> gate_claim stays as it is: under Decision 11 the leg claims its own issue, so claim-check exits 0 as it does today.

The full issue body, its draft criteria included, is in `prompts.md`.

## Overview

A fleet leg is a headless session the keeper starts for one issue and resumes itself. Today every gate speaks to it as
to a desktop session: wait in the foreground with `wait-landed`, arm a `CronCreate` watchdog, run the printed
`merge --ff-only` of a stale checkout, and queue a supervisor resume after an API error. This change gives each of
those gates a branch for a live fleet leg, and adds the cooperative stop channel: a PreToolUse gate that, while the
keeper's stop file for the session exists, refuses every shell and write call except the few that let the leg save its
work and park on `drain`. A session that is not a live fleet leg sees no difference. Nothing this change ships writes
the heartbeat, an ownership record or a stop file; the keeper does (K1 #107, K2 #110, K6 #117). The issue-loop gate
reads the ownership record of a run in the fleet mode to choose its texts, so #104's UB-9 now holds for runs outside
the fleet mode (UB-4), and #104's UB-1 and AC-2.3 for every session that is not a live fleet leg.

## Glossary

- **Valid ownership record**, **live keeper**, **host root**, **fleet mode** — as #104's `requirements.md` Glossary
  defines them; `hooklib.fleet_ownership` decides the first two.
- **Live fleet leg** — a session whose valid ownership record a live keeper holds: `hooklib.fleet_ownership` answers
  owned for the session, the gates' project directory and the host root. The run's Phase and PARKED_ON play no part.
  "Keeper-owned" in the ask means the same.
- **Desktop instructions** — the substrings `wait-landed`, `CronCreate` and `merge --ff-only`.
- **Park** — append `Phase: PARKED` and a `PARKED_ON:` value (`clients/claude/docs/run-identity.md` §5), then end the
  turn with the SESSION verdict.
- **Stop file** — `hooklib.fleet_stop_path` of the session under the host root (#104 design D1).
- **State file** — `resume_state.md` in the run directory `Context.resolve` names for the session.
- **Shell tools** — `Bash`, `shell`, `execute_bash`, `execute_cmd`, `executeBash`. **Write tools** — `Write`, `Edit`,
  `MultiEdit`, `NotebookEdit`, `fs_write`, `write`. These are the tool sets today's PreToolUse gates declare.
- **State-file write** — a call of `Write`, `Edit`, `MultiEdit`, `fs_write` or `write` with at least one target (each
  non-empty `file_path` and `path`) and every target, resolved against the project directory, the state file.
- **Drain command** — a shell-tool command that holds no backslash, backtick or `$`; whose text, read with shell
  quoting, holds no unquoted `<`, `>`, `(`, `)`, `#`, `{`, `}`, `*`, `?` or `[` and no unterminated quote; and each of
  whose simple commands (separated by unquoted `;`, `&`, `|` or a line break) is `git add …`, `git commit …`, or
  `git push <remote> <B>` or `git push <remote> HEAD:<B>` with only `-u` or `--set-upstream` as options, where `<B>` is
  the run's recorded `BRANCH` and is no placeholder; each may carry one or more `-C <dir>` after `git`.

## Requirements

### Requirement 1 — a live fleet leg is told to park, never to wait in the desktop way (issue AC-1)

As the fleet keeper, I want a leg's gate texts to tell it to park, so that a leg I resume holds no slot at a wait and
arms no watchdog of its own.

- **AC-1.1** WHILE the session is a live fleet leg, THE session-start gate SHALL inject no text containing a desktop
  instruction, whatever the source, the run verdict and the framework's freshness; it SHALL withhold the revision
  notice from the leg.
- **AC-1.2** WHILE the session is a live fleet leg whose run fields hold the fleet mode, no text with which the
  issue-loop gate refuses or allows a stop SHALL contain a desktop instruction.
- **AC-1.3** WHEN the session-start gate gives a live fleet leg, or the issue-loop gate gives a live fleet leg in the
  fleet mode, the continuous-work contract, THE contract SHALL tell the leg to park at a wait it does not hold in the
  session, and SHALL tell it to arm no watchdog.
- **AC-1.4** WHEN the issue-loop gate's brake refuses a live fleet leg in the fleet mode at `Phase: QUEUED`, or the gate
  refuses its hand-off because `check-handoff` refuses it, THE refusal SHALL tell the leg to park on the PR's landing
  with `PARKED_ON: landing #<PR>`, naming the PR's number when the run records one.
- **AC-1.5** WHEN the issue-loop gate's brake refuses a live fleet leg in the fleet mode, THE refusal SHALL list
  `Phase: PARKED` with a `PARKED_ON:` value among its ways out.

### Requirement 2 — an API error of a live fleet leg is recorded, not queued (issue AC-2)

As the fleet keeper, I want the failure of my leg recorded without a supervisor resume request, so that only I resume
it.

- **AC-2.1** WHEN StopFailure fires for a run that claimed work, has not released it and failed on a resumable error,
  WHILE the session is a live fleet leg, THE stop-failure recorder SHALL record the failure in the run's
  `stop_failure.json` as it does today, SHALL write no resume request, and SHALL log the record with the reason that
  the fleet keeper owns the run.

### Requirement 3 — the cooperative fleet stop gate (issue AC-3)

As the fleet keeper, I want a leg I asked to stop to save its work and park, so that I stop it without killing it.

- **AC-3.1** WHILE the session's stop file exists and the session is a live fleet leg, THE fleet stop gate SHALL
  refuse every shell-tool and write-tool call that is neither a state-file write nor a drain command, with a reason
  that contains `park now` and names the stop file; when the gates name a state file, names it and tells the leg to
  append `Phase: PARKED` and `PARKED_ON: drain` to it; and tells the leg to end the turn with the SESSION verdict.
- **AC-3.2** WHILE the stop file exists and the session is a live fleet leg, THE gate SHALL allow a state-file write
  and a drain command.
- **AC-3.3** IF a shell command differs from a drain command by one added simple command, a backslash, a backtick, a
  `$`, an unquoted `<`, `>`, `(`, `)`, `#`, `{`, `}`, `*`, `?` or `[`, an unterminated quote, an option on `git` other
  than `-C`, a push option other than `-u` or `--set-upstream`, or a push refspec other than `<B>` and `HEAD:<B>`, THEN
  the gate SHALL refuse it as AC-3.1 says.
- **AC-3.4** IF the session id is empty, the host root cannot be resolved, the stop file is absent, is not a file or
  cannot be read, or the session is not a live fleet leg, THEN the gate SHALL allow the call with no output.

### Requirement 4 — a stale framework is the keeper's to follow (issue AC-4)

As the fleet keeper, I want a leg told that I fast-forward the checkout, so that no leg moves the checkout under the
others.

- **AC-4.1** WHEN session start finds the checkout's framework stale for a live fleet leg, THE session-start gate SHALL
  print the lag line and, in place of the follow verdict's lines, that the fleet keeper, not the leg, fast-forwards
  the checkout and that the leg parks at its next wait; it SHALL compute no follow verdict.
- **AC-4.2** WHEN the issue-loop gate finds a main checkout's framework stale for a live fleet leg in the fleet mode
  whose run has not acknowledged the release, THE gate SHALL refuse the stop once per release, as it does today, with
  the lag, the same keeper sentences and the acknowledgement file, and SHALL compute no follow verdict.

### Requirement 5 — without a live fleet leg nothing changes (issue AC-5)

As the operator, I want every session that is not a live fleet leg to see today's gates, so that a desktop session
and a test arena are untouched by the fleet.

- **AC-5.1** IF the session is not a live fleet leg — no ownership record for it, a record that is not valid, no live
  keeper, or no host root — THEN the session-start gate, the issue-loop gate, the stop-failure recorder and the fleet
  stop gate SHALL decide exactly as today: the same exit code, standard output, standard error, files written and
  decision-log decisions, as the existing suites show unchanged.
- **AC-5.2** IF the run fields do not hold the fleet mode, THEN the issue-loop gate SHALL decide exactly as today
  whatever the ownership record says.

## Unchanged behaviour

- **UB-1** `gate_reinject.CONTRACT`, `gate_issue_loop.CONTRACT_TEXT`, and each message function of `gate_issue_loop`
  called without its fleet argument SHALL CONTINUE TO hold or return today's text.
- **UB-2** `hooklib.framework_follow_lines`, `hooklib.framework_follow_verdict` and the printed sanctioned move SHALL
  CONTINUE TO be today's for every session that is not a live fleet leg; their text stays #92's.
- **UB-3** `gate_claim` SHALL CONTINUE TO decide as today, so claim-check exits 0 for a leg that claims its own issue.
- **UB-4** No Stop gate (#104's Glossary) SHALL read under the host root for a run whose MODE is not the fleet mode,
  and `hooklib.owned_parked_leg` SHALL CONTINUE TO consult ownership only when its three field tests hold.
- **UB-5** Nothing this change ships SHALL write under the host root.
- **UB-6** `hooks.registration_block()` and `templates/framework-entries/settings.json.template` SHALL CONTINUE TO be
  today's: the new gate judges no tool beyond those today's PreToolUse gates declare.
- **UB-7** `hooks.dispatch` SHALL CONTINUE TO run every other PreToolUse gate on a call the fleet stop gate allows, and
  to skip, with a note, a PreToolUse gate that raises.
- **UB-8** The stop-failure recorder SHALL CONTINUE TO exit 0 and print nothing, and `src/hooks/supervisor.py` and
  `/supervise` SHALL CONTINUE TO be today's.

## Residuals

- K6 #117's stop-park-resume scenario in F6 #103's e2e job and X3 #119's stop bound are those issues' checks; this
  change's end-to-end check is the dispatcher-level suite in CI's `verify` job.
- Tools outside today's PreToolUse matcher — Read, Grep, Glob, Task, WebFetch, MCP tools, and PowerShell, on by default
  on Windows for claude.ai and Console accounts — are not refused, which narrows the issue's AC-3; refusing them needs a
  registration only legs load, which no open issue's criteria hold: a findings-ledger row and a comment on K2 #110,
  which writes the fleet settings template.
- Which waits a leg holds in the session and which it parks at (X1 kept the PR CI wait in-session) is G2 #108's
  `/work-issue` Fleet leg section, which the texts name.
- A release that must reach live legs cannot use the revision notice (AC-1.1); the keeper's drain is that channel
  (K6 #117).
