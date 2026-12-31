# Requirements — Issue #107: the keeper core (`fleet.py keep|tick|status`, the tick loop, rebuildable state)

Tier: L. Kind: feature. Scope: issue #107 (K1 of parent #89): the keeper process, its host lock, tick loop, safe
mode, the rebuildable per-project state, and the seams later issues fill with their own modules. The stages,
adapters, runtimes and verbs that fill those seams belong to the sibling issues named under Residuals.

## User Prompts

2026-12-30, the operator:

> /auto-work

The issue's ask, filed at the operator's request:

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

## Overview

`python scripts/fleet.py keep` runs one standard-library keeper per host for all of the host's projects. It holds
the host lock, ticks every minute and at once after a leg exits, runs a forge pass on the first tick, every five
minutes and after a leg exit, writes its heartbeat every tick, honours the host STOP, DRAIN and PAUSE files,
abandons a tick that passes its internal deadline, and falls back to safe mode after repeated failing ticks. Every
decision is re-derived from the tracker and the run files; the per-project state it keeps is a cache it can
rebuild. OS work, the client and the forge sit behind discovered modules, and the keeper calls no model.

## Glossary

- **Host root** — `hooklib.default_host_root()`, or the directory `--host-root` names.
- **Host lock** — the dedicated lock file `<host root>/fleet/host/keeper.lock`, taken with
  `suite_semaphore.try_lock`.
- **Copy** — a directory `<framework root>/scripts/` that holds `fleet.py`; its **release** is the greater
  `hooklib.release_tag_key` of the project's `FRAMEWORK_COMMIT` markers, and a copy without one has the lowest
  release.
- **Registered project** — a project whose record lies under `<host root>/fleet/projects/`; it is **available**
  while its directory exists and is the top of a git checkout.
- **Tick** — one run of the discovered stages in order. A **forge pass** is a tick `schedule.next_tick` marks as
  one (design D7); a rebuild (AC-4.1) also reads the tracker and is not a forge pass.
- **Stage class** — `observe` (changes nothing outside the keeper's own state), `act` (changes work in flight: a
  run, a leg or a label) or `admit` (starts or resumes a leg).
- **Host condition** — the existence of `<host root>/fleet/host/STOP`, `DRAIN` or `PAUSE`, or safe mode.
- **Failing tick** — a tick in which a stage raised, a stage module failed discovery, the deadline passed, or
  the heartbeat or status write failed, and a tick that falls due while an abandoned tick's stage still runs. Any
  other tick is **healthy**.
- **Leg** — a client session the keeper starts through its OS adapter.
- **Fleet state** — a project's `<framework root>/.claude/agent-state/fleet/` directory: the issue cache
  `issues.json` and the event log `events.jsonl`.
- **Claim** — an issue's labels and assignees on the tracker, the project's run files, and the host's leg records.

## Requirements

### Requirement 1 — One keeper per host for all its projects (AC-1)

**User story:** As the operator, I want exactly one keeper per host, running the newest installed copy, so that two
keepers never act on the same projects and a project on a newer release is not served by older code.

- **AC-1.1** When `fleet.py keep` or `fleet.py tick` starts while another process holds the host lock, the command
  shall exit with the busy code without running a tick, writing a heartbeat or writing a status snapshot.
- **AC-1.2** While `fleet.py keep` runs, it shall hold the host lock until it exits.
- **AC-1.3** When `fleet.py keep` or `fleet.py tick` starts in the top directory of a main git checkout (not a
  linked worktree), it shall record that checkout as a registered project of the host.
- **AC-1.4** When `fleet.py keep` or `fleet.py tick` starts from a copy whose release is lower than the highest
  release among the copies of the available registered projects, it shall run the highest-release copy's
  `fleet.py` with the same arguments, take no lock itself, and exit with that run's exit code.
- **AC-1.5** When the starting copy's release equals the highest release, the starting copy shall be the keeper.

### Requirement 2 — The tick loop (AC-2)

**User story:** As the operator, I want the keeper to tick on a fixed cadence, react at once to a leg exit, show
it is alive and obey the host files, so that work is picked up promptly and stopped when I say so.

- **AC-2.1** While `fleet.py keep` runs, the keeper shall start a tick every minute, measured from the start of the
  previous tick, and shall never run two ticks at once.
- **AC-2.2** When a leg the keeper started exits, the keeper shall start a tick at once, or as soon as the running
  tick ends, and that tick shall be a forge pass that receives the exit.
- **AC-2.3** The keeper shall make its first tick a forge pass, and any tick that starts five minutes or more after
  the previous forge pass started.
- **AC-2.4** When a tick starts, the keeper shall write its heartbeat with `keeper_id` and `beat_at` in the format
  `hooklib` reads.
- **AC-2.5** While the host STOP, DRAIN or PAUSE file exists, the keeper shall run no `admit` stage and shall
  report the condition in its status.
- **AC-2.6** If a tick runs past `hooklib.FLEET_TICK_DEADLINE_SECONDS`, then the keeper shall abandon it: start
  none of its remaining stages, count it as a failing tick, and start no further tick while the abandoned
  tick's stage is still running.
- **AC-2.7** When `fleet.py status` runs, it shall print whether a keeper is live, its mode, the host conditions,
  its last tick and the state of each project its last tick recorded, without taking the host lock, starting a
  process or writing a file.
- **AC-2.8** When the keeper receives an interrupt or termination signal, it shall start no further stage, remove
  its heartbeat, record that it stopped in its status snapshot, release the host lock and exit with success.
- **AC-2.9** When `fleet.py tick` runs, it shall run one forge-pass tick under the host lock, then stop as in
  AC-2.8, and exit with success when the tick was healthy and with failure otherwise.

### Requirement 3 — Safe mode (AC-3)

**User story:** As the operator, I want a keeper whose ticks keep failing to stop acting and only report, until it
is healthy again, so that a broken install or a forge outage cannot make it act on bad information.

- **AC-3.1** If the configured number of consecutive ticks fail, then the keeper shall enter safe mode.
- **AC-3.2** While in safe mode, the keeper shall run only `observe` stages and keep writing its heartbeat and
  status.
- **AC-3.3** While in safe mode, when the configured number of consecutive ticks are healthy, the keeper shall
  leave safe mode.
- **AC-3.4** The keeper shall read both numbers from the host config file `<host root>/fleet/host/config.json` at
  start, use its defaults for a number the file does not set, and, if the file sets either number to anything
  but a positive integer, exit with failure naming the file and the member before taking the host lock.

### Requirement 4 — Rebuildable per-project state (AC-4)

**User story:** As the operator, I want the keeper's per-project state to be a cache, so that deleting it costs
nothing and can never change who holds an issue.

- **AC-4.1** When a registered project's issue cache or event log is missing or unreadable, the next tick shall
  rebuild the issue cache from the project's tracker and run files and append a rebuild record to the event log.
- **AC-4.2** The keeper shall read the tracker only to list open issues, and shall write no label, assignee, run
  file or leg record, so that a rebuild changes no claim.
- **AC-4.3** The issue cache shall hold, per open issue, its number, label names, assignee logins and update time,
  and per fleet run of the project its session, issue, phase and parked-on value, and no issue text.
- **AC-4.4** If a registered project is unavailable or has no forge client, then the keeper shall skip it, show it
  as such in its status, and not count the tick as failing on its account.

### Requirement 5 — Imports, discovery, interfaces and the end-to-end check (AC-5)

**User story:** As a maintainer of a later fleet issue, I want to add my subcommand, stage, adapter, runtime or
forge client as a module of its own, so that I edit no module another open issue owns.

- **AC-5.1** Every keeper module shall import only the standard library, the keeper package, `hooklib`,
  `supervisor` and `suite_semaphore`; shall import no network module; shall read or set no
  environment variable; and shall start a process only through the OS adapter, the forge client or the release
  delegation.
- **AC-5.2** When `fleet.py` starts, it shall import `hooklib` and `supervisor` from the first hooks directory of
  its own copy that holds both (design D3's order) and, when none does or a module loads from elsewhere, exit with
  failure naming the directories.
- **AC-5.3** The keeper shall discover its subcommands, tick stages, OS adapters, forge clients and worker runtimes
  as the non-private modules of their packages, report a module that fails to import or to meet its contract and
  skip it, and count every tick as failing while a stage module is skipped.
- **AC-5.4** The keeper shall choose its OS adapter by `sys.platform`, fall back to the POSIX baseline on any
  POSIX platform no adapter names, start each leg of the POSIX baseline in its own process group and terminate
  a leg by signalling its whole group; the null adapter shall start no process and serve the tests.
- **AC-5.5** The GitHub forge client shall read the tracker only by running the project's own wrapper with its
  `issue list` verb in the project directory, read no credential, and pass on the interpreter's test marker.
- **AC-5.6** The keeper shall define a WorkerRuntime interface that a runtime module implements to start a leg,
  resume it, parse its stream, classify its errors, report its usage and prove its hooks live.
- **AC-5.7** The e2e harness shall start the keeper in an installed clone, observe a forge-pass tick, print
  `fleet.py status` showing the keeper live and idle on the clone's empty backlog, and stop it.
- **AC-5.8** The client-contract workflow shall run on a pull request that changes `fleet.py` or the keeper
  package.

## Unchanged behaviour

- **UB-1** No file under `src/hooks/` changes, and every gate decides as before.
- **UB-2** `suite_semaphore.py`, `github_wrapper.py`, `github_api/` and `framework_settings.py` are unchanged.
- **UB-3** `framework_installer/layout.json`, the setup and update prompts and `config/toolchain.json` are
  unchanged: the keeper ships to no project in this change.
- **UB-4** The F6 harness (`test/fleet_support/installed_clone.py`, `test/forge/ephemeral.py`,
  `test/e2e/conftest.py`, `test/e2e/e2e_session_hooks.py`) and `.github/workflows/ci.yml` are unchanged.
- **UB-5** The keeper writes only under `<host root>/fleet/` and the registered projects' fleet state
  directories.
- **UB-6** The client-contract workflow's jobs, schedule and other triggers are unchanged.

## Residuals

- A running keeper handing over to a copy promoted after it started: K6 #117 (upgrade).
- Install rows for `fleet.py` and `fleet_keeper/` and the operator doc: S1 #125.
- Orphan reaping at start, keep-awake, samplers, autostart and the Windows adapter: A1 #111, A2 #120, A3 #123;
  restarting a keeper whose abandoned tick never returns is the autostart's.
- Per-project fleet state for Kiro and client-neutral run state: N2 #139.
- #104's residual naming K1 for `FleetOwnership.reason` in the gates' decision log and a size bound on the
  gates' JSON reads is not this Ask: a findings-ledger row.
- The leave-safe-mode default is an assumption; X3 #119 calibrates both thresholds.
