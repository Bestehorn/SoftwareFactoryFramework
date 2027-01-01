# The framework update check and its call contract

`python scripts/framework_update_check.py`, installed from `src/payload/scripts/framework_update_check.py`, is the
daily framework update check of one clone (issue #90). It lists the framework's release tags at most about once a day
for the clone, decides whether a newer release may be installed, records the answer in the clone's shared git
directory and prints one line. It asks nothing of the agent that runs it.

This page states the call contract for its reader, the fleet keeper's tick, and for the update steps of #93 and #95,
which consume and write the result file. The script's module docstring states the same contract in the copy every
project installs. The session start reads the result file and shows one `FRAMEWORK UPDATE` line for a release newer
than the session's own (`src/hooks/gate_reinject.py` `update_report`); it never runs the check.

## Command

`python scripts/framework_update_check.py` (`python3` on a host without `python`), with the project root as the
working directory and no argument.

## Exit status

| Exit | Constant | Meaning | Network |
|---|---|---|---|
| 0 | `EXIT_CURRENT` | current: the newest tag is not newer than the installed tag | at most one listing |
| 10 | `EXIT_AVAILABLE` | available `<tag>`: the update steps (#93) may run | at most one listing |
| 11 | `EXIT_HELD` | held, or an update in progress: nothing to start | at most one listing |
| 12 | `EXIT_BUSY` | another check of this clone is running: nothing decided | none |
| 13 | `EXIT_OFF` | `update.mode` is `off`: nothing checked, nothing written | none |
| 14 | `EXIT_NOT_CONFIGURED` | `update.source_url` is empty: not configured | none |
| 1 | `EXIT_ERROR` | error: settings refused, git failed or timed out, or a write failed | at most one listing |
| 2 | `EXIT_USAGE` | usage; also Python's own exit when `scripts/framework_update_check.py` is not installed | none |

0, 10 and 11 come from a listing or, while the stamp is fresh, from the record judged against this working tree's
installed tag: the greater release tag of `.claude/FRAMEWORK_COMMIT` and `.kiro/FRAMEWORK_COMMIT`. An error writes no
stamp.

## Output

One line on standard output; an error prints nothing there and its details go to standard error.

| Outcome | Line |
|---|---|
| `current` | `current <tag> (<source>)` |
| `available` | `available <tag>; installed <installed, or "no release tag"> (<source>)` |
| `held` | `held <tag>: <reason>`, plus ` until <until>` for `cooldown`, then ` (<source>)` |
| `in-progress` | `in-progress <tag>: issue #<issue> (<source>)` |
| `EXIT_BUSY` | `busy: another check of this clone is running` |
| `EXIT_OFF` | `off: update.mode is off; nothing checked` |
| `EXIT_NOT_CONFIGURED` | `not configured: update.source_url is empty` |

`<source>` is `listed` after a listing and `recorded <stamp time>` when the record answered.

## Files

The three files lie in the clone's shared git directory, the one `git rev-parse --git-common-dir` names, beside
`ci-outage-mode`: they are never committed, and the main checkout and every linked worktree share them.

| File | Holds |
|---|---|
| `framework-update-stamp` | the stamp: one line, the UTC time of the last successful listing, `YYYY-MM-DDTHH:MM:SSZ` |
| `framework-update.json` | the result file, below |
| `framework-update.lock` | the lock file: nothing; a writer locks it, the check in one non-blocking attempt |

The result file is a JSON object, written with an indent of 2 and an LF, whose `state` is one of four:

| `state` | Members | Written by |
|---|---|---|
| `current` | `tag` (the newest tag), `installed` | the check |
| `available` | `tag`, `installed` | the check |
| `held` | `tag`, `installed`, `reason` `cooldown` and `until` (`YYYY-MM-DD`) | the check |
| `held` | `tag`, `reason` `skipped`, `hold` or `rolled-back` | the update steps (#93, #95): `scripts/framework_update_issue.py`, `skipped` at `file` and `skip`, `hold` at `take`, `rolled-back` at `file` and by the check |
| `in-progress` | `tag`, `issue`, `waiting_for_approval` | the update steps (#93, #95): `scripts/framework_update_issue.py` `file`, `take` and `approve` |

`tag` is a release tag, `vYYYY.MM.DD` or `vYYYY.MM.DD.N` on a calendar date; `installed` is `""` when no marker holds
a release tag; `until` is the tag's date plus `update.minimum_release_age_days`, the first UTC date on which the check
answers `available`. `skipped`: the update issue was closed as "won't do"; `hold`: a hold label; `rolled-back`: the
release an installer lock's `held_releases` holds (#171), where a lock absent, or one without that list, holds none.
`issue` is a positive integer and `waiting_for_approval` a boolean. A file of any other shape is no record: the check
lists again.

## Writers

The check writes `current`, `available`, `held` `cooldown` and, when the working tree's installer lock,
`config/framework-lock.json`, holds the newest tag in `held_releases`, `held` `rolled-back`; the update steps,
`scripts/framework_update_issue.py`, write `in-progress` (`file`, `take`, and `approve` with `waiting_for_approval`
`false`) and `held` `skipped` (`file` and `skip`), `hold` (`take`) or `rolled-back` (`file`, when the trunk's installer
lock holds the tag). Every writer replaces the file atomically while it holds the lock file. The check never keeps a
`held` `rolled-back` record: it reads the working tree's installer lock on every call; while the newest tag is newer
than the installed tag and the lock holds it, the answer is `held` `rolled-back` whatever the record and the cooldown,
and a newer release is answered as any release. The check keeps any other record of the update steps while the newest
tag is the tag it names and is newer than the calling working tree's installed tag. From a working tree whose
installed tag is not older than the record's tag, a throttled call, and a listing whose newest tag is the record's own,
answer `current`, and such a listing replaces the record with `current`; #93 owns keeping its record until the update
lands. The check writes the result file before the stamp, so a failure between them leaves a stale stamp and the next
call lists again.

## Cadence

A caller may run the check as often as it likes: while the stamp is younger than `update.check_interval_hours` hours
plus this host's fixed offset of less than an hour, it answers from the record, with no network call and no write.
Otherwise it takes the lock and runs one listing,
`git -c credential.helper= -c core.askPass= ls-remote --tags --refs <update.source_url> refs/tags/v*`, which offers
no credential and fetches nothing. The keeper's tick, through its `framework-update` stage
(`src/payload/scripts/fleet_keeper/stages/framework_update.py`, issue #167), calls it on every tick and runs the update
steps on exit 10. The session callers (Remote Sync of the issue-work orchestrator, step 2 of `/continue-work`, Step 3 of `/close-session`)
run it once after their own network step and continue whatever it exits; it is never re-issued, since its 11 is a
held release, not a wait's timeout.

The settings are project keys of `config/framework.json`: `update.mode` (`ask`, the default, `auto` or `off`),
`update.check_interval_hours` (24), `update.minimum_release_age_days` (2) and `update.source_url` (empty).

## The second form: record-source

`python scripts/framework_update_check.py record-source --framework <path>` records `update.source_url` from
`git -C <path> remote get-url origin`, the user information of an `http`, `https`, `ftp` or `ftps` URL removed. It
prints `update.source_url recorded`, never the URL, and exits 0; a failure writes nothing and exits 1, its message
naming the step and never the URL; a usage error exits 2. Setup (Part 5.3, Kiro Part 6.2) and `prompts/update.txt`
step 7 run it, and `remote get-url origin` is never run on its own.
