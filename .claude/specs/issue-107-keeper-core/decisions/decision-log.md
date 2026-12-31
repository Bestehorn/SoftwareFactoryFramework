# Decision Log

## DL-001 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The keeper package is `src/payload/scripts/fleet_keeper/` beside the entry `fleet.py`, with sub-packages `commands`, `stages`, `adapters`, `forges`, `runtimes`.
**Driver:** issue #107 Where ("new keeper package: named by the spec"); AC-5.3.
**Alternatives considered:** `fleet/` (report §5.7) — a regular package beats `fleet.py` in one directory, so `import fleet` would name the package; one file (report §8) — the Ask requires discovered modules.
**Evidence:** peps.python.org/pep-0420 Specification; `github_wrapper.py` + `github_api/`, `framework_install.py` + `framework_installer/`.
**Supersedes:** none
**Artifacts touched:** design.md D1

## DL-002 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** Discovery imports every non-`_` module of a package in name order, reports and skips a module that fails to import, to meet its contract or to hold a unique key, and makes every tick failing while a stage module is skipped.
**Driver:** AC-5.3; Ask "as `hooks.py` `discover_gates` discovers gate_*.py".
**Alternatives considered:** a registry module each issue edits — breaks "edits no module another open issue owns"; aborting start on any failure — one bad adapter would stop every host.
**Evidence:** `src/hooks/hooks.py` `discover_gates`; `src/payload/scripts/github_wrapper.py` `_discover_command_modules`, `PRIVATE_MODULE_PREFIX`.
**Supersedes:** none
**Artifacts touched:** design.md D2

## DL-003 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** `fleet.py` imports `hooklib` and `supervisor` from its own copy's hooks directory (`.claude/hooks`, `.kiro/hooks-bin`, or `src/hooks` in the product layout) and verifies both loaded from there.
**Driver:** issue #107 Ask "how it imports hooklib and supervisor from the installed hooks"; AC-5.2.
**Alternatives considered:** each project's hooks — one process holds one `hooklib`; a fixed host-wide hooks copy — none exists and it would drift from the keeper's code.
**Evidence:** `src/hooks/hooklib.py` `CLAUDE`, `KIRO` `hooks_dir`; `src/hooks/supervisor.py` module head (own directory on `sys.path`, `import hooklib as lib`).
**Supersedes:** none
**Artifacts touched:** design.md D3

## DL-004 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The host lock is `<host root>/fleet/host/keeper.lock` under H1's `.sff` host root, taken with `suite_semaphore.try_lock`; a busy lock exits 75 before any tick.
**Driver:** AC-1.1; Ask "behind the host lock (F1's primitive, at H1's host root)".
**Alternatives considered:** `~/.claude/fleet/host/keeper.lock` (report §2) — H1 moved the host root to `~/.sff`.
**Evidence:** `hooklib.HOST_ROOT_DIRNAME`, `FLEET_HOST_DIRNAME`; `suite_semaphore.try_lock`, `EXIT_BUSY`, module docstring (kernel releases on exit).
**Supersedes:** none
**Artifacts touched:** design.md D5

## DL-005 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The host's keeper is the highest-release copy among the registered projects' copies; `keep` or `tick` from a lower copy runs that copy with `--delegated` and exits with its code; the own copy wins ties and a copy without a marker is lowest.
**Driver:** issue #107 Ask "which installed copy is the host's keeper when projects sit on different releases"; AC-1.4, AC-1.5.
**Alternatives considered:** a fixed keeper home — stays on whatever release installed it; the first copy to take the lock — the winner depends on start order.
**Evidence:** `hooklib.release_tag_key`, `marker_tag`, `local_marker`, `HOSTS`; `framework_update_check.installed_tag`.
**Supersedes:** none
**Artifacts touched:** design.md D6

## DL-006 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** Each tick's stages run on a daemon worker thread; at the deadline the main thread sets `expired`, records the tick abandoned, and records every tick that falls due while that thread lives as skipped, with no stage and no heartbeat.
**Driver:** AC-2.6; Ask "an internal deadline".
**Alternatives considered:** a subprocess per tick — legs must stay children of the keeper and the leg table, streaks and exits live in its memory; starting new ticks beside a live abandoned one — two ticks would act on the same state.
**Evidence:** docs.python.org/3.9/library/threading.html ("threads cannot be destroyed, stopped…"; daemon threads); docs.python.org/3.9/library/subprocess.html (`run` timeout kills the child).
**Supersedes:** none
**Artifacts touched:** design.md D8

## DL-007 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** Stages declare a class `observe`, `act` or `admit`; safe mode holds `act` and `admit`, STOP, DRAIN and PAUSE hold `admit`, an earlier failure in the tick holds `act` and `admit`; what each file does beyond that is the reading stage's.
**Driver:** AC-2.5, AC-3.2 ("safe mode (status only)").
**Alternatives considered:** a per-stage `HELD_BY` set — every later stage would set its own policy and could forget admission; the core acting on the files itself — that is K5 #115's and K6 #117's work.
**Evidence:** docs/reports/fleet-keeper-design-2026-12-04.md §3 (DRAIN "no admissions"; PAUSE and STOP kinds).
**Supersedes:** none
**Artifacts touched:** design.md D9

## DL-008 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The safe-mode thresholds are read at start from `<host root>/fleet/host/config.json` `safe_mode`, defaulting to three failing ticks to enter and three healthy ticks to leave.
**Driver:** AC-3.1, AC-3.3, AC-3.4 ("the configured number").
**Alternatives considered:** `framework_settings.py` — its settings are per project, the keeper is per host; constants only — not configured.
**Evidence:** `src/payload/scripts/framework_settings.py` (`config/framework.json` per project); report §2 Tick row ("three failing ticks"); the leave default is an assumption for X3 #119.
**Supersedes:** none
**Artifacts touched:** design.md D4, D9

## DL-009 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The host's projects are records under `<host root>/fleet/projects/`, one per path, which `keep` and `tick` write for the main checkout they start in (K9 #114 can add more); the registry is re-read every tick.
**Driver:** Ask "one keeper per host for all its projects"; AC-1.3, AC-4.4.
**Alternatives considered:** one list file — concurrent writers would race on it; scanning the disk — unbounded and guesses.
**Evidence:** `hooklib.write_json_atomic`; `hooklib.framework_root`.
**Supersedes:** none
**Artifacts touched:** design.md D4

## DL-010 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** Per-project state is `issues.json` (open issues' numbers, labels, assignees, update times and the fleet runs) and `events.jsonl` under `agent_state_dir(framework_root)/fleet`; either missing or unreadable rebuilds the cache from one `issue list` and the run files and appends a `rebuilt` record; no decision reads the event log.
**Driver:** AC-4.1 to AC-4.3; report D7 (deterministic patrol, rebuildable log).
**Alternatives considered:** caching issue text — not needed and untrusted; rebuilding only on a forge pass — AC-4.1 says the next tick.
**Evidence:** `hooklib.agent_state_dir`, `Context.state_base`, `StateCache.field`, `mode_is_fleet`.
**Supersedes:** none
**Artifacts touched:** design.md D10

## DL-011 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The GitHub forge client runs the project's own wrapper (`hooklib.project_wrapper`) with `issue list --state open` in the project directory, bounded by the tick's remaining deadline.
**Driver:** AC-5.5; conductor brief "through the product wrapper's transport or subcommands — never a direct API call, never an environment variable".
**Alternatives considered:** importing `github_api.transport.Transport` — the keeper would read the token, one process cannot hold two releases' `github_api`, and GitLab-only projects install none.
**Evidence:** `github_api/commands/_issue_list.py` `cmd_issue_list`; `github_wrapper.py` `_load_token`, `_detect_repo`; `layout.json` `group`.
**Supersedes:** none
**Artifacts touched:** design.md D11

## DL-012 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The adapter is chosen by an exact `sys.platform` in `PLATFORMS`, else `os.name` in `OS_NAMES`; K1's POSIX baseline names `posix` and puts each leg in a new session; the null adapter names neither and tests build it directly.
**Driver:** AC-5.4; Ask "an OS adapter chosen by `sys.platform` (a POSIX process-group baseline and a null adapter for tests)".
**Alternatives considered:** a `sys.platform` table in the core — A1 #111 would edit a core module.
**Evidence:** docs.python.org/3.9/library/subprocess.html (`start_new_session`); man7.org setsid(2); docs.python.org/3.9/library/os.html `killpg`.
**Supersedes:** none
**Artifacts touched:** design.md D12

## DL-013 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The keeper defines its own `TEST_MARKER_OPTION` in `fleet_keeper/interpreter.py`, pinned equal to both wrapper families' by a unit test, and imports no `github_api`.
**Driver:** AC-5.1; a GitLab-only copy has no `github_api/`.
**Alternatives considered:** importing `github_api.commands._common` — fails on GitLab-only copies.
**Evidence:** `github_api/commands/_common.py`, `gitlab_api/commands/_common.py` `TEST_MARKER_OPTION`; `layout.json` `group`.
**Supersedes:** none
**Artifacts touched:** design.md D11, Components

## DL-014 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** SIGINT, SIGTERM and SIGBREAK stop the keeper cleanly: no further stage, heartbeat removed, snapshot `stopped`, lock released, exit 0.
**Driver:** AC-2.8; issue E2E "idles on an empty backlog until stopped".
**Alternatives considered:** leaving the heartbeat to go stale — the gates would see a live keeper after it stopped.
**Evidence:** docs.python.org/3.9/library/signal.html (Windows `signal()` signals; handlers in the main thread).
**Supersedes:** none
**Artifacts touched:** design.md D14

## DL-015 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** The e2e scenario copies the keeper and GitHub wrapper scripts into the installed clone itself; the shared fixture `installed_clone.py` stays unchanged.
**Driver:** AC-5.7; UB-4; `hooklib.project_wrapper` prefers `gitlab_wrapper.py` when both exist and no host is set.
**Alternatives considered:** adding scripts to `installed_clone.py` — changes the fixture the client-contract suite also uses.
**Evidence:** `test/fleet_support/installed_clone.py` (installs `src/hooks/` only); `hooklib.project_wrapper`; `test/test_e2e_layout.py`.
**Supersedes:** none
**Artifacts touched:** design.md Testing Strategy

## DL-016 — 2026-12-31T03:33:22Z — spec-author — phase:DESIGN

**Decision:** `fleet.py status` reads the heartbeat, a status snapshot the keeper writes after every tick, and the condition files; it talks to no running keeper.
**Driver:** AC-2.7 (no lock, no process, no write).
**Alternatives considered:** a socket or pipe to the keeper — a network module (AC-5.1) and a second channel to secure.
**Evidence:** `hooklib.write_json_atomic`; `hooklib.FLEET_HEARTBEAT_STALE_SECONDS`, `HEARTBEAT_FORMAT`.
**Supersedes:** none
**Artifacts touched:** design.md D14, D15

## DL-017 — 2026-12-31T04:07:57Z — spec-author — phase:DESIGN_REVIEW

**Decision:** A skipped tick sets `last_tick_started` and leaves queued exits for the first tick that runs, so skipped ticks come one per interval.
**Driver:** review/spec-review/iteration-01.md#B1; AC-2.6, AC-3.1.
**Alternatives considered:** `exit_pending` true while abandoned — every loop pass would be due again.
**Evidence:** design.md D7 `next_tick` table.
**Artifacts touched:** design.md D7, D8, P-2.6

## DL-018 — 2026-12-31T04:07:57Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The deadline join slices `Thread.join` by `WAIT_SLICE_SECONDS` and judges the deadline by the injected `clock.monotonic()`; `FakeClock` time moves only in `wait` and `advance`.
**Driver:** review/test-architect/iteration-01.md#B3, #B4; AC-2.2, AC-2.6.
**Alternatives considered:** joining through `Clock.wait` — fake time passes a fast stage's deadline before its thread runs.
**Evidence:** docs.python.org/3.9/library/threading.html `Thread.join`.
**Artifacts touched:** design.md D8, Testing Strategy, P-2.2, P-2.6

## DL-019 — 2026-12-31T04:07:57Z — spec-author — phase:DESIGN_REVIEW

**Decision:** `request_stop` only sets a stop flag, read by the loop after each slice and by the tick runner before each stage.
**Driver:** review/best-practice/iteration-01.md#C1; review/test-architect/iteration-01.md#B5; AC-2.8.
**Alternatives considered:** setting the wake event or `tick.expired` in the handler — both take a lock the main thread can hold.
**Evidence:** docs.python.org/3/library/signal.html "Signals and threads".
**Artifacts touched:** design.md D7, D8, P-2.8

## DL-020 — 2026-12-31T04:07:57Z — spec-author — phase:DESIGN_REVIEW

**Decision:** An `events.jsonl` that cannot be opened for reading is the rebuild cause `events-unreadable`, and that rebuild writes the log anew.
**Driver:** review/test-architect/iteration-01.md#B6; review/devops/iteration-01.md#C6; AC-4.1.
**Alternatives considered:** appending to the unreadable file — its cause never clears and every tick rebuilds.
**Evidence:** design.md D10 steps 3 and 6.
**Artifacts touched:** design.md D10, P-4.1

## DL-021 — 2026-12-31T04:07:57Z — spec-author — phase:DESIGN_REVIEW

**Decision:** `keep` and `tick` create the host directories one level at a time with `mode=0o700`; `status` creates none.
**Driver:** review/security/iteration-01.md#C2.
**Alternatives considered:** `write_json_atomic`'s `mkdir(parents=True)` — parents get the umask's mode.
**Evidence:** docs.python.org/3.9/library/pathlib.html `Path.mkdir`; `hooklib.write_json_atomic`.
**Artifacts touched:** design.md D4, D5, D14

## DL-022 — 2026-12-31T04:07:57Z — spec-author — phase:DESIGN_REVIEW

**Decision:** devops C5 is applied as its outage statement only; how an acting stage judges `read_at` goes to Residuals for X3 #119.
**Driver:** review/devops/iteration-01.md#C5; proportionality.md scope freeze (K1 ships no acting stage).
**Evidence:** design.md D9, Residuals.
**Artifacts touched:** design.md D9, Residuals

## DL-023 — 2026-12-31T04:07:57Z — spec-author — phase:DESIGN_REVIEW

**Decision:** AC-2.7 reports the projects the last tick served; AC-5.2 loads from the first hooks directory holding both modules.
**Driver:** review/spec-review/iteration-01.md#C2, #C3.
**Alternatives considered:** `status` reading the registry — it would list projects no tick has judged.
**Evidence:** design.md D3 candidate order; D14 `status.py` inputs.
**Artifacts touched:** requirements.md AC-2.7, AC-5.2

## DL-024 — 2026-12-31T04:27:02Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The heartbeat's `beat_at` comes from the injected `clock.utc_stamp()`, which `SystemClock` answers with `hooklib.utc_stamp()`, so P-2.6's heartbeat-bytes oracle can fail.
**Driver:** review/spec-review/iteration-02.md#C1; review/test-architect/iteration-02.md#B1; AC-2.4, AC-2.6.
**Alternatives considered:** keep `hooklib.utc_stamp()` and change the oracle — a skipped tick's wrong heartbeat would still match within one real second.
**Evidence:** `hooklib.utc_stamp` formats with `HEARTBEAT_FORMAT`; design.md D7 `Clock`.
**Artifacts touched:** design.md D7

## DL-025 — 2026-12-31T04:27:02Z — spec-author — phase:DESIGN_REVIEW

**Decision:** Whenever `events.jsonl` cannot be opened for reading, whatever the cause, the rebuild replaces it through a temporary file and `os.replace`; P-4.1 makes it unreadable with a first-tick `PermissionError` double, not `os.chmod`.
**Driver:** review/spec-review/iteration-02.md#C3; review/test-architect/iteration-02.md#B2; AC-4.1.
**Alternatives considered:** rewriting in place — a write-only or mode-0 log keeps its cause; `os.chmod` — sets only the read-only flag on Windows.
**Evidence:** `hooklib.write_json_atomic` (temporary file, `os.replace`); `src/hooks/tests/test_framework_root.py` `refuse_reading`; docs.python.org/3.9/library/os.html `os.chmod`.
**Supersedes:** DL-020
**Artifacts touched:** design.md D10 step 6, P-4.1

## DL-026 — 2026-12-31T04:27:02Z — spec-author — phase:DESIGN_REVIEW

**Decision:** P-3.2 fails the heartbeat write with a non-empty directory at `heartbeat.json`, correcting test-architect C3's "a directory".
**Driver:** review/test-architect/iteration-02.md#C3; AC-3.1.
**Alternatives considered:** an empty directory — the `os.replace` documentation names no failure for it.
**Evidence:** docs.python.org/3.9/library/os.html `os.replace` ("If dst is a non-empty directory, OSError will be raised"); `hooklib.write_json_atomic` returns False on `OSError`.
**Artifacts touched:** design.md P-3.2

## DL-027 — 2026-12-31T04:27:02Z — spec-author — phase:DESIGN_REVIEW

**Decision:** D9's outage sentence names a missing or unreadable event log beside the issue cache, correcting spec-review C5's "cache" alone.
**Driver:** review/spec-review/iteration-02.md#C5; AC-3.1, AC-4.1.
**Evidence:** design.md D10 steps 3 and 4 (an `events-missing` or `events-unreadable` rebuild calls the forge; a failed call writes neither file).
**Artifacts touched:** design.md D9

## DL-028 — 2026-12-31T04:27:02Z — spec-author — phase:DESIGN_REVIEW

**Decision:** P-2.6's "the second stage recorded no call" is scoped to the abandoned tick, and the blocking stage blocks on its first call only, correcting test-architect B1's proposal.
**Driver:** review/test-architect/iteration-02.md#B1; AC-2.6.
**Alternatives considered:** as written — contradicts the same oracle's "the first tick after the release runs its stages".
**Evidence:** design.md D8 (the runner returns before each stage once `tick.expired` is set).
**Artifacts touched:** design.md P-2.6

## DL-029 — 2026-12-31T04:35:45Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** iteration 03's findings are applied verbatim as their lanes propose (test-architect B1, C1, C2; spec-review C1, C2, D1), by the conductor; a one-lane test-architect delta (iteration 04) confirms B1 before approval.
**Driver:** review/test-architect/iteration-03.md#B1 (the only gating finding, a Test-column restatement); review/spec-review/iteration-03.md READY.
**Alternatives considered:** another spec-author round (the edits are the reviewers' own sentences; nothing to author).
**Evidence:** design.md P-4.1 Test, P-2.6 property, P-5.2, D10 step 6, D9 last paragraph.
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-030 — 2026-12-31T04:40:58Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** design approved at iteration 04: every lane READY with 0 A and 0 B; test-architect iteration-04 C1 and C2 applied as proposed (P-4.1 oracle "exactly one line", P-5.2 restores an absent `sys.modules` name).
**Driver:** review/test-architect/iteration-04.md (READY, 36 COVERED, 0 GAP); review/spec-review/iteration-03.md (READY); standards, best-practice, security, devops READY at iteration 01.
**Alternatives considered:** none
**Evidence:** review/review-latest.md (iteration 04); design.md P-4.1, P-5.2.
**Supersedes:** none
**Artifacts touched:** design.md, review/review-latest.md, decisions/decision-log.md

## DL-031 — 2026-12-31T04:55:05Z — spec-author — phase:TASKS

**Decision:** Five waves layered by import (leaves and pure deciders; host-side modules, adapters, forge; stage, cache, command line with `status`; loop and project-state stage; start-up with `keep`, `tick`, the e2e check), a chain inside one task, one TEST task per wave owning both `test_fleet_keeper.py` and its fixtures, each property split into a unit part in its module's wave and a start-up part in wave 5.
**Driver:** design.md § Files (one unit module, one fixtures module); conductor brief "tasks of a wave own disjoint files and depend only on earlier waves"; parallel-by-default.md waves.
**Alternatives considered:** one wave per design section — `adapter.py`, `legs.py` and `runtime.py`, or `cli.py` and `commands/status.py`, would import a module of their own wave; all start-up properties in the module waves — `_start.py` imports `loop.py`, so they cannot go green before wave 5.
**Evidence:** design.md D2, D7, D12, D13, D14 (`loop.Keeper(*, context, ...)`, `commands/_start.py` steps 1 to 9); `src/payload/test/test_framework_installer_lock.py` `_load_fixtures`.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-032 — 2026-12-31T04:55:05Z — spec-author — phase:TASKS

**Decision:** Task 1.7 edits `.github/workflows/client-contract.yml` although the brief's path list excludes `.github/workflows/`, because design D16 names that file and AC-5.8 needs it.
**Driver:** AC-5.8; design.md D16 and § Files "Changed".
**Alternatives considered:** leaving the trigger out — AC-5.8 would have no implementation and P-5.8 no green run.
**Evidence:** `config/toolchain.json` `files` holds no workflow key and `not_installed` calls `ci.yml` "the project's own"; `.claude/rules/project-specific.md` rule 1.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-033 — 2026-12-31T05:19:49Z — spec-author — phase:TASKS

**Decision:** The client-contract trigger pair moves from wave 1 (1.2, 1.7) to wave 3 (3.2 TEST, 3.4 IMPL), the wave whose 3.3 creates `fleet.py`, and no file of waves 1 and 2 names that path.
**Driver:** review/spec-review/tasks-iteration-01.md#A1; AC-5.8.
**Alternatives considered:** wave 4 or 5 — also green, but the trigger would land after the wave that creates the path it names, and wave 3's red run loses `test_layout.py`'s failure on that path.
**Evidence:** `test/test_layout.py` `tracked` (`--others --exclude-standard`), `HISTORICAL`, `FRAMEWORK_PATH`, `resolves`, `test_every_framework_path_named_in_a_live_file_exists`.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-034 — 2026-12-31T05:19:49Z — spec-author — phase:TASKS

**Decision:** One wave-3 IMPL task, numbered 3.3, owns `stage.py` with `TickContext` and the entry of its `projects`, `state.py`, `cli.py`, `commands/__init__.py`, `commands/status.py` and `fleet.py`; 4.2 and 4.3 name 3.3's entries.
**Driver:** review/spec-review/tasks-iteration-01.md#B1, #C1; parallel-by-default.md waves.
**Alternatives considered:** the lanes' number 3.2 — the trigger's TEST would follow an IMPL of its wave.
**Evidence:** design.md D7 `TickContext`, D9 `CONDITION_STOP`, D10 `tick.projects[...].cache`, D15 `projects`; `.claude/specs/_workflow/phases/spec-phase-tasks.md` "Test-first inside each wave".
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-035 — 2026-12-31T05:19:49Z — spec-author — phase:TASKS

**Decision:** `registry.py` moves from 2.2 to 2.6 with AC-1.3 and AC-4.4, beside `forge.py`, whose `select_forge` reads `project.framework_root`.
**Driver:** review/spec-review/tasks-iteration-01.md#C1.
**Alternatives considered:** a structural type in `forge.py` — a type design.md does not name.
**Evidence:** design.md D4 Registry `Project`, D11 `select_forge`.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-036 — 2026-12-31T05:19:49Z — spec-author — phase:TASKS

**Decision:** P-4.3's stage part is its own 4.1 row, `test_a_rebuild_caches_the_runs_and_the_answer`, not an extension of `test_each_cause_rebuilds_once`.
**Driver:** review/test-architect/tasks-iteration-01.md#B1; AC-4.1, AC-4.3; conductor brief "add a wave-4 row".
**Alternatives considered:** the lane's extension — one row would carry the oracles of P-4.1 and P-4.3.
**Evidence:** design.md P-4.3, D10 steps 2 and 5.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-037 — 2026-12-31T05:19:49Z — spec-author — phase:TASKS

**Decision:** 5.3's `Validates:` gains AC-5.1 and the sentence giving it the earlier waves' refused files sits in 5.3, correcting test-architect C1's placement in 5.1.
**Driver:** review/test-architect/tasks-iteration-01.md#C1.
**Alternatives considered:** as proposed — the Coverage row would name 5.3 while 5.3's `Validates:` omits AC-5.1, the gap C1 reports.
**Evidence:** tasks.md 5.3 `Validates:` at 52d5de6 (no AC-5.1).
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-038 — 2026-12-31T05:29:46Z — issue-work-orchestrator — phase:TASKS

**Decision:** tasks approved at tasks iteration 02 (both lanes READY, 0 A, 0 B; 36 COVERED); test-architect C1 and C2 applied as proposed, spec-review D1's reflow left to the wave that next edits those lines.
**Driver:** review/spec-review/tasks-iteration-02.md (READY, D1); review/test-architect/tasks-iteration-02.md#C1,C2 (READY).
**Alternatives considered:** a tasks iteration 03 (nothing gating; both edits are the lane's own wording; L cap is 3).
**Evidence:** tasks.md § Every wave "Layered", 4.1 `test_a_rebuild_caches_the_runs_and_the_answer`; `hooklib.agent_state_dir`, `hooklib.ORCHESTRATOR_DIRNAME`, `hooklib.FLEET_MODE` exist in src/hooks/hooklib.py.
**Supersedes:** none
**Artifacts touched:** tasks.md, review/review-latest.md, decisions/decision-log.md

## DL-039 — 2026-12-31T06:55:07Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** wave 2 follows task 2.1's readings: `open_issues(project=)` takes the project directory as a `Path` and runs there (D11's `cwd` restated to match its signature), the delegated copy's marker is read from its `sys._xoptions`, and `delegate` restores the signal handlers it replaced.
**Driver:** task 2.1's report: D11 named `project.directory` beside a `project: Path` signature; `-X` options never reach the child's `sys.argv`.
**Alternatives considered:** pass a `registry.Project` to `open_issues` (the signature and the rows say `Path`).
**Evidence:** src/payload/test/test_fleet_keeper.py `test_github_client_runs_the_project_wrapper`, `test_delegate_runs_the_copy`; evidence/red/wave-2.txt (17 failed, 7 passed).
**Supersedes:** none
**Artifacts touched:** design.md D11, decisions/decision-log.md

## DL-040 — 2026-12-31T07:12:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** wave 2 keeps the reasoned `# nosec B404`/`B603` pair on each `subprocess` use (release, posix adapter, GitHub client), `ForgeModuleError` local to `forge.py`, and `legs` calling `on_exit(leg_exit=...)`, which 4.2's `Keeper.leg_exited` takes by keyword.
**Driver:** bandit's B404/B603 on `adapters/posix.py` (Low, High confidence); tasks 2.5 and 2.6's reports.
**Alternatives considered:** a shared contract error in `errors.py` (a task 1.2 file; wave 3's stage and command checks may promote it).
**Evidence:** `framework_installer/git.py` and `framework_update_check.py` carry the same pair; evidence/green/wave-2.txt (24 passed, 132 passed).
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/fleet_keeper/adapters/posix.py, decisions/decision-log.md

## DL-041 — 2026-12-31T09:08:07Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `Keeper` takes the discovered `forges` and `runtimes` and a `deadline_seconds` (default `hooklib.FLEET_TICK_DEADLINE_SECONDS`) as keywords beside D7's, since `TickContext` carries them and D7's signature names no source for them.
**Driver:** task 4.1's report (D7 gap); the wave-4 rows build `Keeper(..., forges=, runtimes=, deadline_seconds=)`.
**Alternatives considered:** discover forges and runtimes inside `Keeper` (no seam for the rows' fakes; D7 hands the stages in already).
**Evidence:** src/payload/test/test_fleet_keeper.py module docstring; evidence/red/wave-4.txt (13 failed, 31 passed; 132 passed).
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-042 — 2026-12-31T09:25:33Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `loop.py` exposes `Keeper.write_snapshot(*, mode=None)` and `Keeper.shut_down()` for 5.3's start-up and stop path (D14 steps 7 and 9), records a stage cut off by the deadline as `error`, and names the forge-pass field constants `FIELD_FORGE_READ*` (values unchanged).
**Driver:** task 4.2's report: 5.3 may not edit `loop.py`; D15 has no running result; bandit B105 judged the `*_PASS*` constant names.
**Alternatives considered:** a `# nosec B105` on the two constants (a suppression for a false positive the rename removes).
**Evidence:** src/payload/scripts/fleet_keeper/loop.py `Keeper.shut_down`, `Keeper.write_snapshot`; evidence/green/wave-4.txt (44 passed; 132 passed).
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/fleet_keeper/loop.py, decisions/decision-log.md

## DL-043 — 2026-12-31T10:17:20Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `_start.start` discovers the modules before taking the host lock (D14's step order), logs a busy lock once at WARNING and returns `EXIT_BUSY`, and turns a failed host-directory create, lock-file open or newer-copy start into a `KeeperError` naming the path.
**Driver:** task 5.3's report; design D14 steps 5 and 6, § Operability; P-1.1 (no heartbeat or snapshot on a busy lock).
**Alternatives considered:** the busy lock left to `cli.run_verb` (logged at ERROR, not § Operability's level).
**Evidence:** src/payload/scripts/fleet_keeper/commands/_start.py `start`; evidence/green/wave-5.txt (53 passed; 155 passed; e2e 1 passed).
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/fleet_keeper/commands/_start.py, decisions/decision-log.md

## DL-044 — 2026-12-31T10:28:02Z — issue-work-orchestrator — phase:VERIFY

**Decision:** the trunk merge's one map conflict keeps issue 180's rewritten `install_mode.py` bullet verbatim and puts this change's fleet keeper bullet after it; the requirements', design's and security lane's residuals each take one ledger row.
**Driver:** `git merge origin/main` (678a13c) conflict in docs/forLLMConsumption.md; tasks.md F.1; review/security/iteration-01.md Residuals.
**Alternatives considered:** none (each side changed different text of one hunk).
**Evidence:** merge 0e20fe9 (409 passed over the map-reading tests, 53 passed in test_fleet_keeper.py); docs/findings-ledger.md rows of 2026-12-31 citing issue-107.
**Supersedes:** none
**Artifacts touched:** docs/forLLMConsumption.md, docs/findings-ledger.md, decisions/decision-log.md

## DL-045 — 2026-12-31T11:15:03Z — issue-work-orchestrator — phase:VERIFY

**Decision:** the verify lanes' B findings are fixed in place: tests pin the abandoned-tick count and the leave threshold (test-architect B1, B2), forge.py reuses adapter.py's contract helpers and github.py registry's JSON kinds (standards B1), and calls use named arguments (standards B2); the C wording findings are applied, security C2 and devops C2 take ledger rows, best-practice C1 goes on #111, and standards C1, D1 are not taken.
**Driver:** review/test-architect/verify-iteration-01.md B1, B2; review/standards/verify-iteration-01.md B1, B2, C1, D1; review/security C1, C2; review/devops C1, C2; review/best-practice C1.
**Alternatives considered:** posix stream file at 0o600 now — rejected: no exposure seen and no Windows-runnable test for it; snapshot field names moved out of commands/status.py (standards C1) — not material, both modules are the keeper's own.
**Evidence:** evidence/verify/rework-1-ta-b1.txt, rework-1-ta-b2.txt (each mutant now fails 2 rows); issue 111 comment 8252392065; docs/findings-ledger.md rows "client-contract concurrency", "fleet keeper posix stream".
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/fleet_keeper/forge.py, forges/github.py, installed_hooks.py, snapshot.py, paths.py, loop.py, src/payload/test/test_fleet_keeper.py, test/e2e/e2e_keeper.py, design.md, docs/findings-ledger.md, decisions/decision-log.md

## DL-046 — 2026-12-31T12:14:51Z — issue-work-orchestrator — phase:VERIFY

**Decision:** verification iteration 01's R1 to R3 (54 of 58 mutants killed) are accepted as test gaps and closed by test rows only — a fully named hooks module from another location, the hand-over's ignored and forwarded signals, a project failing inside the project-state stage — each proven to kill its mutant; PROOF_GATE cycle 1 of 3.
**Driver:** review/adversarial-verifier/verify-iteration-01.md R1 (AC-5.2), R2 (AC-1.4, D6), R3 (AC-3.1, D9/D10).
**Alternatives considered:** none (each surviving mutant also passed the whole keeper module).
**Evidence:** evidence/verify/mutant-wave-1-m6.txt, mutant-wave-2-m5.txt, mutant-wave-2-m6.txt, mutant-wave-4-m12.txt.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_fleet_keeper.py, src/payload/test/fleet_keeper_fixtures.py, decisions/decision-log.md

## DL-047 — 2026-12-31T13:07:33Z — code-merge-reviewer — phase:VERIFY

**Decision:** the merge of origin/main 32b910c (issue 209, base 678a13c) has no textual conflict; docs/findings-ledger.md, the one file both sides changed, keeps the union driver's result: all 170 rows (153 base, 5 ours, 12 theirs), no duplicate, no row moved, and every other trunk change is taken as merged.
**Driver:** `git merge --no-commit origin/main` exit 0, "Auto-merging docs/findings-ledger.md"; .gitattributes `docs/findings-ledger.md merge=union`; the caller's merge brief for PR 219.
**Alternatives considered:** re-sorting the ledger by date was rejected: its five date inversions are the trunk's own rows, also on origin/main, and moving them invites duplicate rows in later union merges.
**Evidence:** `memory_compile.py reconcile` dry run moves 0 rows (36,993 B, cap 60,000 B); 58 passed in test_fleet_keeper.py; 409 passed over the layout, map- and ledger-reading tests; 1 passed in e2e_keeper.py; 93 passed in the trunk's test_hook_interpreter.py, test_setup_hooks.py and test_git_hooks_texts.py.
**Supersedes:** none
**Artifacts touched:** docs/findings-ledger.md, decisions/decision-log.md
