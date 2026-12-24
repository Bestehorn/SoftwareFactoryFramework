# Requirements — issue #90: daily framework update check per machine

Tier: M (DL-001). Kind: FEATURE. The issue's open questions are settled in DL-002 (the URL key), DL-003 (the states
and their writers), DL-004 (the cooldown default) and DL-005 (the offset). The design is `design.md`, D1 to D10.

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## User
>
> /auto-work — work the whole open backlog autonomously, end to end, under five non-negotiables: never ask which
> issue to do next; never stop until done; claim every issue immediately; always work on the latest code; one
> worktree per issue and leave git clean.
>
> ## The issue's own prompt (from its body)
>
> > Use the issue intake agent to file the issues for the update mechanism
>
> ## Assistant
>
> Selected #90 after #92 closed: it opens the remaining update batch (#93 and #95 depend on it). Claimed
> 2026-12-23T23:05:44Z; tier M as filed. No question was put to the user: the issue's three open questions are
> settled from the design report and the code and recorded in the decision log.

## Overview

A project learns of a new framework release only when someone runs `prompts/update.txt`. After this change a
standard-library script, `scripts/framework_update_check.py`, asks the framework's remote for its release tags at
most about once a day per clone, compares the newest with the installed release, and records the answer in the
clone's shared git directory. The steps that already use the network call it. The session-start hook reads that
record, with no process and no network, and prints one line when an update is available or under way. The setup
prompts ask the update mode once and record the framework's URL; the update prompt records the URL too.

## Glossary

- **Check** — `scripts/framework_update_check.py` run with no argument from the project root; product source
  `src/payload/scripts/framework_update_check.py`. Its second form, `record-source` (AC-7.2), is not the check.
- **Shared git directory** — what `git rev-parse --git-common-dir` names for the project root; the same directory
  from the main checkout and every linked worktree (`ci_outage_mode.py`, "WHERE THE MARKER LIVES").
- **Stamp**, **result file**, **lock file** — the check's three files in the shared git directory, beside
  `ci-outage-mode`.
- **Release tag** — a tag name that fully matches `vYYYY.MM.DD` or `vYYYY.MM.DD.N` and whose date is a calendar date.
  Release tags order as integer tuples (year, month, day, N), an absent N being 0.
- **Marker** — `<config dir>/FRAMEWORK_COMMIT`, one line `<sha> <YYYY-MM-DD> <release tag>`.
- **Installed tag** — the greater release tag of the third fields of `.claude/FRAMEWORK_COMMIT` and
  `.kiro/FRAMEWORK_COMMIT` in the project root's working tree; absent when neither holds one.
- **Newest tag** — the greatest release tag the framework's remote lists.
- **Offset** — this host's whole number of seconds, at least 0 and less than one hour (DL-005).
- **Update steps** — the script steps of #93 and #95 that write `in-progress` and the held reasons `skipped` and
  `hold`.
- **Session start** — `gate_reinject` (SessionStart; Kiro `agentSpawn`).

## Requirements

### Requirement 1 — the settings and the off switch (issue AC-1)

- **AC-1.1** THE settings schema SHALL define these project-scoped keys in the namespace `update`:
  `update.mode` (string; `auto`, `ask` or `off`; default `ask`), `update.check_interval_hours` (integer, default 24),
  `update.minimum_release_age_days` (integer, default 2, DL-004) and `update.source_url` (string, default empty,
  DL-002).
- **AC-1.2** THE settings accessor SHALL refuse an `update.*` key in `config/framework.local.json`.
- **AC-1.3** WHERE `update.mode` is `off`, THE check SHALL make no network call, write no file and exit
  `EXIT_OFF`.
- **AC-1.4** WHERE `update.mode` is not `off` and `update.source_url` is empty, THE check SHALL make no network call,
  write no file and exit `EXIT_NOT_CONFIGURED`.
- **AC-1.5** IF a settings file is refused, THEN THE check SHALL exit `EXIT_ERROR` with a message naming the file,
  make no network call and write no file. WHERE `update.mode` is not `off` and `update.source_url` is not empty, IF
  `update.check_interval_hours` or `update.minimum_release_age_days` is negative, or `update.source_url` starts with
  `-`, holds `::` or is an `http://`, `https://`, `ftp://` or `ftps://` URL, its scheme matched without regard to
  case, holding user information (`<user>[:<password>]@`), THEN THE check SHALL do the same, its message naming the
  key and never the URL.

### Requirement 2 — the throttle and the lock (issue AC-2)

- **AC-2.1** THE threshold SHALL be `update.check_interval_hours` hours plus the offset. THE offset SHALL be derived
  from the SHA-256 digest of `socket.gethostname()`, so that every call on one host uses the same offset.
- **AC-2.2** WHEN the stamp names a time that is not later than now and lies less than the threshold before now, and
  the result file holds a valid record, THE check SHALL make no network call and write no file, and SHALL exit with
  the status (AC-4.5) of the state that AC-4.2 to AC-4.4 decide with the record's tag as the newest tag, the record's
  own state where AC-4.3 keeps it.
- **AC-2.3** A missing or unparseable stamp, a stamp later than now, and a missing or invalid result file SHALL make
  the stamp stale.
- **AC-2.4** WHEN the stamp is stale and another process holds the lock file, THE check SHALL exit `EXIT_BUSY` at
  once, with no network call and no write.
- **AC-2.5** After it takes the lock, THE check SHALL judge the stamp again by AC-2.2, and SHALL release the lock
  before it exits.

### Requirement 3 — one credential-free listing (issue AC-3)

- **AC-3.1** WHEN the stamp is stale and the check holds the lock, THE check SHALL run exactly one
  `git -c credential.helper= -c core.askPass= ls-remote --tags --refs <update.source_url> refs/tags/v*`. Its standard
  input SHALL be the null device, its environment SHALL be `framework_settings.isolated_git_env()` without
  `GIT_ASKPASS` and `SSH_ASKPASS` and with `GIT_TERMINAL_PROMPT` set to `0`, and it SHALL be bounded by
  `framework_settings.GIT_TIMEOUT_SECONDS`.
- **AC-3.2** THE check SHALL read no file under `credentials/`, call no forge API, fetch nothing and write no file
  outside the shared git directory.
- **AC-3.3** THE newest tag SHALL be the greatest release tag among the listed `refs/tags/<name>` lines. A listed name
  that is not a release tag SHALL be ignored.
- **AC-3.4** IF the listing cannot start, does not finish within its bound, exits non-zero or lists no release tag,
  THEN THE check SHALL write neither the stamp nor the result file and SHALL exit `EXIT_ERROR`.
- **AC-3.5** WHEN the listing succeeds, THE check SHALL write the result file as Requirement 4 decides, and then the
  stamp, holding the current UTC time. Each file SHALL be replaced atomically.

### Requirement 4 — the result file (issue AC-4)

- **AC-4.1** THE result file SHALL hold one JSON object whose `state` is exactly one of `current`, `available`,
  `held` or `in-progress`, with the fields design D3 gives that state.
- **AC-4.2** WHEN the newest tag is not newer than the installed tag, THE check SHALL record `current`.
- **AC-4.3** WHEN the newest tag is newer than the installed tag and the result file holds `in-progress`, or `held`
  with reason `skipped` or `hold`, for the newest tag, THE check SHALL leave the result file unchanged (DL-003).
- **AC-4.4** Otherwise, WHEN the UTC date of today is earlier than the newest tag's date plus
  `update.minimum_release_age_days` days, THE check SHALL record `held` with reason `cooldown` and that date; and
  otherwise `available`.
- **AC-4.5** THE check SHALL exit `EXIT_CURRENT` for `current`, `EXIT_AVAILABLE` for `available` and `EXIT_HELD` for
  `held` and `in-progress`, whether it listed the tags or answered from the record (AC-2.2), and SHALL print one line
  naming the state, the tag and whether the tags were listed or the record was read.

### Requirement 5 — the session-start line (issue AC-5)

- **AC-5.1** WHEN the result file holds `available` for a release tag newer than the release tag of the session's
  marker (`<host.config_dir>/FRAMEWORK_COMMIT`), THE session start SHALL print one line naming that tag and the
  session's release.
- **AC-5.2** WHEN the result file holds `in-progress` for such a tag, THE session start SHALL print one line naming
  the tag and the issue number, saying that the update waits for approval when `waiting_for_approval` is true, else
  that it is in progress.
- **AC-5.3** The line SHALL follow the framework report and precede `## Your recorded place in the work`, and SHALL
  say that it is information only. In every other case the session start SHALL print no such line.
- **AC-5.4** For this line THE session start SHALL read only the result file and the session's marker: it SHALL start
  no process, load no settings, make no network call and never refuse or block. A file it cannot read or parse SHALL
  read as no line.

### Requirement 6 — the callers and the call contract (issue work items)

- **AC-6.1** These steps SHALL run `python scripts/framework_update_check.py` once, after their own network call, and
  SHALL state that the step continues whatever the check's exit status: Remote Sync of
  `clients/claude/agents/issue-work-orchestrator.md` and `clients/kiro/agents/issue-work-orchestrator.md`; step 2 of
  `clients/claude/commands/continue-work.md` and `clients/kiro/prompts/continue-work.md`; Step 3 of
  `clients/claude/commands/close-session.md` and `clients/kiro/prompts/close-session.md`.
- **AC-6.2** `docs/framework-update-check.md` SHALL state the call contract the fleet keeper's tick relies on: the
  command, which takes no argument and runs from the project root; every exit status and its meaning; the three files
  and the result file's format; and its writers, the check and the update steps.

### Requirement 7 — install, update and docs (issue work items)

- **AC-7.1** `prompts/setup-claude.txt` Rule 7 and `prompts/setup-kiro.txt` Rule 6 SHALL ask the update mode once,
  at the start, in the five-line shape of `continuous-work.md`, `ask` first and marked `(Recommended)`, then `auto`
  and `off`, each with its consequence. They SHALL NOT ask it when `config/framework.json` already sets
  `update.mode`.
- **AC-7.2** `prompts/setup-claude.txt` Part 5.3 and `prompts/setup-kiro.txt` Part 6.2 SHALL copy the script to
  `scripts/framework_update_check.py`, set `update.mode` to the answer with `python scripts/framework_settings.py set`
  when the question was asked and answered, and record `update.source_url` with
  `python scripts/framework_update_check.py record-source --framework <framework>`, stating that
  `remote get-url origin` is never run on its own. That form SHALL run `git -C <framework> remote get-url origin` with
  its output captured and never printed or logged, remove the user information of an `http://`, `https://`, `ftp://`
  or `ftps://` URL, the scheme matched without regard to case, store the result with `framework_settings.set_value`,
  print one fixed line that holds no URL and exit 0. On any failure it SHALL write nothing and exit `EXIT_ERROR`, its
  message naming the step and never the URL; on a usage error it SHALL exit 2.
- **AC-7.3** `prompts/update.txt` step 7 SHALL record `update.source_url` with the same command and statement.
- **AC-7.4** The "Shipped Python" list of each setup prompt SHALL name `scripts/framework_update_check.py`, and
  `prompts/setup-claude.txt` Part 11 and `prompts/setup-kiro.txt` PART 13 SHALL verify both keys, `update.source_url`
  holding no user information.
- **AC-7.5** `docs/forLLMConsumption.md` SHALL name the check and `docs/framework-update-check.md`.

### Requirement 8 — the end-to-end proof

- **AC-8.1** `src/payload/test/test_framework_update_check_e2e.py`, run in CI's `verify` job (`tests` leg), SHALL run
  the check as a child process against a local bare repository carrying `v*` tags, and the session-start dispatcher
  as a child process, offline, covering available, throttled, current, cooldown, a kept record of the update steps,
  `off`, not configured, a held lock, a failed listing, a linked worktree and the Kiro host.

## Unchanged behaviour

- **UB-1** Hooks SHALL CONTINUE TO make no network call; the check SHALL run only from steps that already use the
  network (AC-6.1).
- **UB-2** `prompts/update.txt` step 1 SHALL CONTINUE TO pin the newest release tag that
  `git -C <framework> ls-remote --tags origin` lists.
- **UB-3** Every `delivery.*` and `gitlab.*` key SHALL CONTINUE TO hold its default, kind and scope, and
  `hooklib.delivery_settings` SHALL CONTINUE TO read the delivery namespace alone.

## Residuals

Out of scope per `prompt.md`: the update issue, its claim and the writes of `in-progress`, `skipped` and `hold`
(#93); the command, the approval and the update run (#95); the fleet keeper's tick calling the check. Further
residuals are listed in `design.md` § Residuals.
