# Design — Issue #107: the keeper core (`fleet.py keep|tick|status`, the tick loop, rebuildable state)

Tier: L. Kind: feature. Requirements: `requirements.md` (AC-1.1 to AC-5.8, UB-1 to UB-6). Facts relied on:
`research/codebase.md`.

## User Prompts

2026-12-30, the operator:

> /auto-work

The issue's ask, filed at the operator's request:

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

## Overview

A new entry script `src/payload/scripts/fleet.py` and a new package `src/payload/scripts/fleet_keeper/` beside it.
`fleet.py` imports `hooklib` and `supervisor` from the hooks directory of its own copy, then hands over to the
package's command line. `keep` and `tick` read the host config, register the current checkout, defer to the
newest installed copy, take the host lock and run the tick loop; `status` only reads. The loop runs on the main
thread and runs each tick's stages on a worker thread it can abandon at the deadline. Stages, OS adapters, forge
clients, worker runtimes and subcommands are modules of five sub-packages, discovered at start. K1 ships one stage
(the per-project issue cache), the POSIX and null adapters, the GitHub forge client, the WorkerRuntime interface
with no runtime, and the `keep`, `tick` and `status` verbs.

```
fleet.py ─ installed_hooks.load ─ cli.main ─┬─ status: heartbeat.json, status.json, STOP/DRAIN/PAUSE (read only)
                                            └─ keep | tick: config → registry → release (delegate?) → HostLock
                                                 → loop.Keeper (main thread)
Keeper, each tick: conditions, projects, heartbeat → tick thread: stages in order → status.json
  stages/project_state (observe): run files (read) + forge client (wrapper `issue list`) → issues.json, events.jsonl
  legs.LegTable watcher threads → Keeper.leg_exited → wake → forge-pass tick
```

## Design

### Components

| Module (under `src/payload/scripts/`) | Role | ACs |
|---|---|---|
| `fleet.py` | entry: own directory on `sys.path`, `installed_hooks.load`, `cli.main` | AC-5.2 |
| `fleet_keeper/installed_hooks.py` | find, import and verify `hooklib` and `supervisor` | AC-5.2 |
| `fleet_keeper/discovery.py` | `discover`, `Discovered`, `DiscoveryFailure` | AC-5.3 |
| `fleet_keeper/cli.py` | parser from discovered commands, `CommandContext`, exit codes, `main` | AC-1, AC-2.7 |
| `fleet_keeper/paths.py` | `HostPaths`, `project_state_dir` | AC-1.1, AC-4 |
| `fleet_keeper/config.py` | `KeeperConfig`, `load_config` | AC-3.4 |
| `fleet_keeper/registry.py` | `Project`, `register`, `projects` | AC-1.3, AC-4.4 |
| `fleet_keeper/host_lock.py` | `HostLock` over `suite_semaphore.try_lock` | AC-1.1, AC-1.2 |
| `fleet_keeper/release.py` | `Copy`, `copy_of`, `highest`, `delegate` | AC-1.4, AC-1.5 |
| `fleet_keeper/interpreter.py` | `TEST_MARKER_OPTION`, `marker_options` | AC-5.5 |
| `fleet_keeper/schedule.py` | `TickDecision`, `next_tick` (pure) | AC-2.1 to AC-2.3 |
| `fleet_keeper/stage.py` | stage classes, conditions, `runnable`, `TickContext`, `check_stage_module` | AC-2.5, AC-3.2 |
| `fleet_keeper/safe_mode.py` | `SafeMode` (pure) | AC-3.1 to AC-3.3 |
| `fleet_keeper/loop.py` | `Keeper`, `Clock`, `SystemClock`, `install_stop_handlers` | AC-2 |
| `fleet_keeper/adapter.py` | `OsAdapter`, `LegProcess`, `LegCommand`, `select_adapter` | AC-5.4 |
| `fleet_keeper/legs.py` | `LegTable`, `LegExit` | AC-2.2 |
| `fleet_keeper/runtime.py` | `WorkerRuntime`, `LegResult` | AC-5.6 |
| `fleet_keeper/forge.py` | `ForgeClient`, `IssueRecord`, `select_forge` | AC-5.5 |
| `fleet_keeper/state.py` | `IssueCache`, `FleetRun`, `load_cache`, `write_cache`, `append_event`, `fleet_runs` | AC-4 |
| `fleet_keeper/snapshot.py` | `write_status`, `read_status`, `liveness` | AC-2.7, AC-2.8 |
| `fleet_keeper/errors.py` | `KeeperError` and its subclasses | all |
| `fleet_keeper/commands/` | `keep.py`, `tick.py`, `status.py`, private `_start.py` | AC-1, AC-2.7 to AC-2.9 |
| `fleet_keeper/stages/` | `project_state.py` | AC-4 |
| `fleet_keeper/adapters/` | `posix.py`, `null.py` | AC-5.4 |
| `fleet_keeper/forges/` | `github.py` | AC-5.5 |
| `fleet_keeper/runtimes/` | `__init__.py` only | AC-5.6 |

Every module is standard library, Python 3.9, typed so `mypy src` stays clean (`test/test_mypy_baseline.py`),
with JSON fields as constants, named arguments, `pathlib` and `logging` (`coding-standards.md`). `errors.py`:
`KeeperError(Exception)` takes `message` and `details=None`; `HooksImportError`, `ConfigError`,
`HostLockBusyError`, `StageError`, `ForgeCallError`, `ForgeAnswerError`, `CacheMissingError`,
`CacheUnreadableError`, `StateWriteError` and `NoAdapterError` derive from it.

### D1 — The package and the entry point

The package is `fleet_keeper`, not the report's `fleet/` (§5.7): a package `fleet/` beside `fleet.py` would win
`import fleet` (peps.python.org/pep-0420, Specification). The layout follows `github_wrapper.py` + `github_api/`
and `framework_install.py` + `framework_installer/`.

`fleet.py` puts `Path(__file__).resolve().parent` (`SCRIPTS_DIR`) first on `sys.path`, calls
`fleet_keeper.installed_hooks.load(scripts_dir=SCRIPTS_DIR)` (D3), configures `logging` to standard error, and
exits with `fleet_keeper.cli.main(argv=sys.argv[1:], hooks=..., scripts_dir=SCRIPTS_DIR)`. A `HooksImportError` is
logged with its directory and exits `EXIT_FAILED`.

### D2 — Discovery

`discovery.discover(*, package, check) -> Discovered` imports `package`, calls `importlib.invalidate_caches()`,
lists `pkgutil.iter_modules(package.__path__)`, skips every name starting with `_` (precedent `github_wrapper.py`
`PRIVATE_MODULE_PREFIX`), imports the rest in name order and calls `check(module)` on each. An `Exception` raised
by the import or the check becomes `DiscoveryFailure(package, module, reason)` with the exception's type and
message, and the module is skipped (precedent `hooks.py` `discover_gates`). A second module claiming a key a
module earlier in name order holds fails with the reason `duplicate`. `Discovered` carries `modules` and
`failures`.

| Package | Module contract (`check`) | Used by | A skipped module |
|---|---|---|---|
| `fleet_keeper.commands` | `COMMAND: str`; `register(*, subparsers)` adds the verb with `handler=run`; `run(*, context, args) -> int` | `cli.main` | verb absent, failure logged |
| `fleet_keeper.stages` | `STAGE: str`; `CLASS` one of `stage.STAGE_CLASSES`; `ORDER: int`; `run(*, tick) -> None` | `loop.Keeper`, sorted by (`ORDER`, `STAGE`) | every tick failing (AC-5.3) |
| `fleet_keeper.adapters` | `ADAPTER` subclass of `adapter.OsAdapter`; `PLATFORMS`, `OS_NAMES` tuples of str | `adapter.select_adapter` | not a candidate |
| `fleet_keeper.forges` | `FORGE: str`; `WRAPPER: str` (a wrapper file name); `CLIENT` subclass of `forge.ForgeClient` | `forge.select_forge` | its projects unsupported (AC-4.4) |
| `fleet_keeper.runtimes` | `CLIENT: str`; `RUNTIME` subclass of `runtime.WorkerRuntime` | `TickContext.runtimes` | runtime absent |

Keys: `COMMAND`, `STAGE`, `ADAPTER.NAME`, `FORGE` and `WRAPPER`, `CLIENT`. Every failure is listed in the status
snapshot (D15); a command failure is also logged when the parser is built. A later issue adds its module to one
of these packages and edits no core module: K2 #110 `runtimes/claude.py`, K3 #112 and K4 #113 stages, A1 #111
`adapters/windows.py`, GL #129 `forges/gitlab.py`, K6 #117 and K7 #118 commands, #167 a stage.

### D3 — The installed hooks (AC-5.2)

`installed_hooks.load(*, scripts_dir) -> InstalledHooks` looks for the hooks directory of the copy whose
`scripts/` holds the running `fleet.py`, with copy root `scripts_dir.parent`:

1. `<copy root>/.claude/hooks`, then `<copy root>/.kiro/hooks-bin` (`HOOKS_CANDIDATES`; the `hooks_dir` of
   `hooklib.CLAUDE` and `hooklib.KIRO`, repeated as constants because `hooklib` is not importable yet; a unit
   test pins them equal);
2. `src/hooks` of the repository when `scripts_dir` is `<repo>/src/payload/scripts` (the product layout, used by
   the unit tests and by a run from this repository's sources).

The first candidate holding both `hooklib.py` and `supervisor.py` is inserted into `sys.path` right after
`SCRIPTS_DIR`; `importlib.import_module` loads `hooklib` and then `supervisor`. Each module's `__file__` must
resolve into that directory, `hooklib` must carry every name of `REQUIRED_HOOKLIB_NAMES` (the names the core uses)
and `supervisor` must carry `judge`; otherwise `HooksImportError` names the directory (or every candidate when
none qualified). `InstalledHooks(directory, hooklib, supervisor)` reaches stages as `TickContext.hooks`. Core
modules import `hooklib` by name after `fleet.py` placed it.

The keeper's code and its hooks so come from one copy, which D6 makes the newest. `supervisor.project_dir` reads
`CLAUDE_PROJECT_DIR`, so no keeper module calls it; a stage calls `supervisor.judge(..., project_dir=...,
host_root=...)` with both by name.

### D4 — Host paths, config and the project registry

The host root is `--host-root PATH` (an absolute path; a relative one is a usage error) or
`hooklib.default_host_root()`; `HostRootUnavailableError` exits `EXIT_FAILED`. `paths.HostPaths(root)` builds
every host path from `hooklib.FLEET_DIRNAME` and `FLEET_HOST_DIRNAME`, so H1's layout keeps one definition:

| Path under the host root | Symbol | Written by |
|---|---|---|
| `fleet/host/heartbeat.json` | `hooklib.fleet_heartbeat_path` | the keeper, at each tick start |
| `fleet/host/keeper.lock` | `HostPaths.lock` | locked by the keeper; never read or written |
| `fleet/host/status.json` | `HostPaths.status` | the keeper, at start, after each tick, at stop |
| `fleet/host/config.json` | `HostPaths.config` | the operator or K9 #114; the keeper reads it at start |
| `fleet/host/STOP`, `DRAIN`, `PAUSE` | `HostPaths.condition_file(name)` | the operator or a later stage |
| `fleet/projects/<key>.json` | `HostPaths.project_record(directory)` | `keep` and `tick` (D14), K9 #114 |

**Config.** `config.load_config(*, path) -> KeeperConfig`. The file is optional; its shape is
`{"safe_mode": {"enter_after_failing_ticks": n, "leave_after_healthy_ticks": n}}`. A member the file does not set
takes `DEFAULT_ENTER_AFTER_FAILING_TICKS` (three, the report's §2 "three failing ticks") or
`DEFAULT_LEAVE_AFTER_HEALTHY_TICKS` (three, an assumption X3 #119 calibrates). A file that is not a JSON object, a
`safe_mode` that is not an object, or a number that is a `bool`, not an `int` or below one raises `ConfigError`
naming the file and the member. Other members are left to their owners (K9 #114).

**Registry.** A record is `{"project": "<absolute path>"}` at `fleet/projects/<sha256 hex of the path string>.json`,
written with `hooklib.write_json_atomic` only when absent. `registry.register(*, paths, directory)` records
`directory.resolve()`. `registry.projects(*, paths)` reads every record, keeps those whose `project` is a string
naming an absolute path, sorted by path, and lists the rest as skipped records in the status snapshot. `Project`
carries `directory`, `framework_root` (`hooklib.framework_root(project_dir=directory)`) and `available`
(`directory` is a directory and `directory / ".git"` exists). The registry is re-read at every tick start, so a
project K9 registers later joins without a restart.

### D5 — The host lock (AC-1.1, AC-1.2)

`host_lock.HostLock(path)` is a context manager: it creates the parent directory, opens the file with
`os.open(path, os.O_RDWR | os.O_CREAT, 0o600)` and calls `suite_semaphore.try_lock(fd=...)`; False closes the
descriptor and raises `HostLockBusyError`. Exit calls `suite_semaphore.unlock(fd=...)` and closes. The lock file
is dedicated and no process reads it ("lock only a dedicated lock file, never a file another process reads",
`suite_semaphore.try_lock`); the kernel releases it when the holder exits (`suite_semaphore` module docstring and
`selftest`). `keep` and `tick` map `HostLockBusyError` to one log line naming the lock file and `EXIT_BUSY`, the
value of `suite_semaphore.EXIT_BUSY`. Before the lock nothing is written but the registry record (D14).

### D6 — Release skew: the newest copy is the keeper (AC-1.4, AC-1.5)

`release.copy_of(*, root) -> Optional[Copy]` answers a `Copy(root, scripts_dir, release)` when
`root / "scripts" / "fleet.py"` is a file; `release` is the greatest `hooklib.release_tag_key(
hooklib.marker_tag(hooklib.local_marker(project_dir=root, host=host)))` over `hooklib.HOSTS` that is not None
(precedent `framework_update_check.installed_tag`), else None. The own copy is `copy_of(root=scripts_dir.parent)`
with a fallback `Copy` of release None for the product layout. The candidates are the copies of the available
registered projects' framework roots. `release.highest(*, own, candidates)` orders by release with None lowest
and answers `own` on every tie.

When `highest` is another copy and `--delegated` is absent, `release.delegate(*, copy, argv) -> int` runs
`[sys.executable, *interpreter.marker_options(), <copy>/scripts/fleet.py, "--delegated", *argv]` with inherited
standard streams and waits for it. While it waits it ignores SIGINT and, where defined, SIGBREAK — the child shares
its console and receives them itself — and on POSIX forwards SIGTERM with `Popen.send_signal` ("On Windows, SIGTERM
is an alias for terminate()", docs.python.org/3.9/library/subprocess.html, so it is not forwarded there). The
parent takes no lock and writes nothing; it exits with the child's exit code. A `--delegated` run never
delegates, so a registry that changes between the two starts cannot loop.

### D7 — The tick loop and its cadence (AC-2.1 to AC-2.4)

`loop.Keeper(*, context, config, clock, adapter, stages, deadline_seconds=hooklib.FLEET_TICK_DEADLINE_SECONDS)`.
`run() -> int` loops on the main thread until `request_stop()`; `run_one() -> TickOutcome` is the `tick` verb's
single forge-pass tick. `Clock` gives `monotonic()`, `utc_stamp()` and `wait(*, event, timeout) -> bool`;
`SystemClock` uses `time.monotonic`, `hooklib.utc_stamp` and `threading.Event.wait`; tests inject a fake.

`schedule.next_tick(*, now, last_tick_started, last_forge_pass_started, exit_pending) -> TickDecision` is pure:

| Inputs | Decision |
|---|---|
| no tick yet | due, forge pass |
| `exit_pending` | due, forge pass |
| `now - last_tick_started >= TICK_INTERVAL_SECONDS` (one minute) | due; forge pass when `now - last_forge_pass_started >= FORGE_PASS_INTERVAL_SECONDS` (five minutes) |
| otherwise | not due; wait the rest of the interval |

The loop starts a tick only after the previous tick's thread has ended, so ticks never overlap; an exit that
arrives during a tick sets `exit_pending` and the next tick starts as soon as this one ends. Waits are slices of at
most `WAIT_SLICE_SECONDS` on the wake event, because "Lock acquisition can now be interrupted by signals on POSIX"
only (docs.python.org/3.9/library/threading.html) and a stop handler runs only when the main thread returns to
Python ("Python signal handlers are always executed in the main Python thread", docs.python.org/3.9/library/signal.html).

At each tick start the main thread: drains the pending leg exits into the tick; reads the host conditions (D9);
re-reads the registry (D4); and writes the heartbeat with `hooklib.write_json_atomic` to
`hooklib.fleet_heartbeat_path(host_root=...)`: `keeper_id` (`uuid.uuid4().hex`, drawn once per start, "the token
the keeper draws once at each start", #104 design), `beat_at` (`hooklib.utc_stamp()`, `hooklib.HEARTBEAT_FORMAT`),
and `pid`, `copy` and `release`, which `hooklib` ignores. A False answer is an error of the tick; its stages still
run.

`TickContext` (one per tick) carries `keeper_id`, `started_at`, `forge_pass`, `conditions`, `projects`,
`leg_exits`, `legs` (the `LegTable`), `adapter`, `forges` (discovered), `runtimes` (by `CLIENT`), `hooks`,
`host_paths`, `expired` (a `threading.Event`) and `remaining() -> float`, the seconds left before the deadline.

### D8 — The deadline and abandoning a tick (AC-2.6)

The stages run on `threading.Thread(name="fleet-tick", daemon=True)`. Before each stage the runner returns when
`tick.expired` is set; otherwise it asks `stage.runnable` (D9) and either records the stage `held` or calls
`run(tick=tick)`, recording an `Exception` as the stage's error. The main thread joins the thread in slices
until it ends or `deadline_seconds` have passed since the tick started. At the deadline it sets `tick.expired`,
records the tick `abandoned` (failing) and keeps the thread as `Keeper.abandoned`.

Python cannot stop a thread ("threads cannot be destroyed, stopped, suspended, resumed, or interrupted",
docs.python.org/3.9/library/threading.html), so abandoning is cooperative at stage boundaries, and the forge client
bounds each call by `tick.remaining()`: "If the timeout expires, the child process will be killed and waited for"
(docs.python.org/3.9/library/subprocess.html). While `Keeper.abandoned` is alive, every due tick is recorded
`skipped` (failing): no stage runs and no heartbeat is written, so the heartbeat ages past
`hooklib.FLEET_HEARTBEAT_STALE_SECONDS` and the H1 gates stop treating the keeper as live. The daemon flag lets the
process exit with such a thread ("Daemon threads are abruptly stopped at shutdown", threading docs).

### D9 — Stage classes, host conditions and safe mode (AC-2.5, AC-3)

Conditions are `stage.CONDITION_STOP`, `CONDITION_DRAIN`, `CONDITION_PAUSE` (the file exists when the tick starts)
and `CONDITION_SAFE_MODE`. `stage.runnable(*, stage_class, conditions, earlier_failure) -> bool`:

| Class | Runs unless |
|---|---|
| `observe` | never held |
| `act` | safe mode, or an earlier stage of this tick failed |
| `admit` | safe mode, STOP, DRAIN or PAUSE, or an earlier stage of this tick failed |

What each file does beyond holding admission belongs to the stage that reads `tick.conditions`: K5 #115 for
PAUSE, K6 #117 for STOP and DRAIN. The keeper reads the files and never writes them.

`safe_mode.SafeMode(*, enter_after, leave_after)` holds `active`, `failing_streak` and `healthy_streak`;
`record(*, healthy)`:

| State | Healthy tick | Failing tick |
|---|---|---|
| normal | failing streak reset | failing streak + 1; at `enter_after`, safe mode with streaks reset |
| safe | healthy streak + 1; at `leave_after`, normal with streaks reset | healthy streak reset |

A tick is failing when a stage raised, `Discovered.failures` of `fleet_keeper.stages` is not empty, it was
abandoned or skipped, or its heartbeat write failed; a failed status write (D15) is an error of the next tick. The
streaks live in memory: a restarted keeper starts outside safe mode and re-derives everything. Safe mode is "status
only": `observe` stages, the heartbeat and the status snapshot go on.

### D10 — Per-project state and its rebuild (AC-4)

`stages/project_state.py`: `STAGE = "project-state"`, `CLASS = observe`, the lowest `ORDER`, so later stages read
`tick.projects[...].cache`. For each available project the stage resolves a forge client (D11); an unavailable or
unsupported project is marked and skipped (AC-4.4). For each remaining project:

1. `state_dir = hooklib.agent_state_dir(directory=project.framework_root) / "fleet"` (`paths.project_state_dir`),
   the `Context.state_base` of the gates plus `fleet`.
2. `state.fleet_runs(*, base)` reads `base / hooklib.ORCHESTRATOR_DIRNAME / hooklib.RUNS_DIRNAME / */
   hooklib.RESUME_FILENAME` with one `hooklib.StateCache` per tick, keeps the runs whose `MODE` passes
   `hooklib.mode_is_fleet`, and answers `FleetRun(session, issue, phase, parked_on)` from `SESSION_ID`,
   `CURRENT_ISSUE`, `PHASE` and `PARKED_ON`, sorted by session. It opens no run file for writing.
3. `state.load_cache(*, path)` raises `CacheMissingError` or `CacheUnreadableError`; a missing `events.jsonl` is a
   rebuild too. Each sets the cause `missing`, `unreadable` or `events-missing`.
4. On a rebuild or a forge pass, `issues` is the forge client's `open_issues(project=..., timeout=tick.remaining())`
   and `read_at` is now; otherwise both come from the loaded cache.
5. The new `IssueCache` is written with `state.write_cache` (`hooklib.write_json_atomic`) when it differs from the
   loaded one; False raises `StateWriteError`.
6. On a rebuild, `state.append_event` appends `{"at", "kind": "rebuilt", "keeper_id", "cause"}` as one line to
   `events.jsonl`, opened in binary append mode (precedent `suite_semaphore._append_wait_record`) and created when
   absent.

The stage finishes every project before it raises one `StageError` naming each project that failed.

`issues.json` (sorted keys):

```
{"format": 1, "forge": "github", "read_at": "<utc_stamp>",
 "issues": [{"number": 7, "labels": ["<name>"], "assignees": ["<login>"], "updated_at": "<as answered>"}],
 "runs": [{"session": "<SESSION_ID>", "issue": "<CURRENT_ISSUE>", "phase": "<PHASE>", "parked_on": "<PARKED_ON>"}]}
```

Issues sorted by number, labels and assignees sorted; no title, body or comment is kept. `load_cache` accepts only
an object with `format` equal to `CACHE_FORMAT`, `issues` and `runs` lists whose entries carry exactly the typed
fields above. `events.jsonl` is JSON Lines; every record has `at`, `kind` and `keeper_id`; K1 writes only `rebuilt`;
a reader skips a line that is not a JSON object. No keeper decision reads the event log (report D7: a
deterministic patrol, a rebuildable log), so deleting it loses history and nothing else.

A rebuild changes no claim: its only tracker call is `issue list --state open` (D11), it writes only `issues.json`
and `events.jsonl`, and it neither writes a run file nor a leg record nor a label.

### D11 — The forge client (AC-5.5)

`forge.ForgeClient` (abstract): `FORGE: ClassVar[str]`; `__init__(*, wrapper: Path)`; `open_issues(*, project:
Path, timeout: float) -> Tuple[IssueRecord, ...]`. `IssueRecord(number, labels, assignees, updated_at)` is frozen.
`forge.select_forge(*, discovered, project) -> Optional[ForgeClient]` takes `wrapper =
hooklib.project_wrapper(project_dir=project.framework_root)` (the gates' choice: `delivery.host`, else the first of
`gitlab_wrapper.py`, `github_wrapper.py`) and answers the discovered `CLIENT(wrapper=wrapper)` whose `WRAPPER`
equals `wrapper.name`; no wrapper or no matching module makes the project unsupported, which K1's GitLab
projects are until GL #129.

`forges/github.py`: `FORGE = "github"`, `WRAPPER = "github_wrapper.py"`, `CLIENT = GitHubForgeClient`. It runs
`[sys.executable, *interpreter.marker_options(), str(wrapper), "issue", "list", "--state", "open"]` with
`subprocess.run(cwd=project.directory, stdin=DEVNULL, capture_output=True, encoding="utf-8", timeout=timeout,
check=False)`. `TimeoutExpired` or a non-zero exit raises `ForgeCallError` carrying the exit code and standard
error. Standard output must be a JSON list of objects, each with an `int` (not `bool`) `number`, `labels` objects
with a string `name`, `assignees` objects with a string `login`, and a string `updated_at`
(docs.github.com/en/rest/issues/issues#list-repository-issues); anything else raises `ForgeAnswerError`.

The wrapper is the project's own: it binds that project's framework root, reads its `credentials/github-pat.txt`
and detects its `origin` (`github_wrapper.py` `_bind_framework_root`, `_load_token`, `_detect_repo`). The keeper
reads no credential and passes no `env=`. `issue list` has shipped since #93 (`_issue_list.py`), so every copy that
ships `fleet.py` has it. `interpreter.TEST_MARKER_OPTION` is the keeper's own copy of the wrappers' marker name
(each family defines its own, `github_api/commands/_common.py`, `gitlab_api/commands/_common.py`); a unit test
pins all three equal. `marker_options()` answers `("-X", TEST_MARKER_OPTION)` when `sys._xoptions` holds it, so
under the e2e and forge suites the wrapper refuses any origin but `sff-test-*` (`_refuse_unless_ephemeral`). No
keeper module imports `github_api`: a GitLab-only copy installs none (`layout.json` `group`).

### D12 — The OS adapter and the leg table (AC-5.4, AC-2.2)

`adapter.LegCommand(argv, cwd, stream_path)`; `adapter.LegProcess` (abstract): `pid`, `wait() -> int`,
`poll() -> Optional[int]`; `adapter.OsAdapter` (abstract): `NAME`, `spawn(*, command) -> LegProcess`,
`terminate(*, process) -> None`. `select_adapter(*, discovered, platform=sys.platform, os_name=os.name)` answers
the first module in name order whose `PLATFORMS` holds `platform`, else the first whose `OS_NAMES` holds `os_name`,
else None. K1's modules name no `sys.platform`; on Windows (`os.name` `nt`) there is no adapter until A1 #111 adds
`adapters/windows.py`, the status shows none, and `LegTable.start` raises `NoAdapterError`.

`adapters/posix.py` (`PLATFORMS = ()`, `OS_NAMES = ("posix",)`): `spawn` opens `stream_path` for binary writing and
calls `subprocess.Popen(list(argv), cwd=cwd, stdin=DEVNULL, stdout=<stream>, stderr=STDOUT,
start_new_session=True)`: "the setsid() system call will be made in the child process" (subprocess docs), and
after `setsid` "its process group ID is made the same as its process ID" (man7.org/linux/man-pages/man2/setsid.2.html).
`terminate` calls `os.killpg(process.pid, signal.SIGKILL)` ("Send the signal sig to the process group pgid",
docs.python.org/3.9/library/os.html), both looked up with `getattr` when called, so the module imports on Windows;
`ProcessLookupError` means the group is gone. `adapters/null.py` (`PLATFORMS = ()`, `OS_NAMES = ()`): `NullAdapter`
records each `spawn` and `terminate` in order and starts nothing; `NullProcess.complete(*, exit_code)` ends its
`wait`. Tests construct it directly.

`legs.LegTable(*, adapter, on_exit)`: `start(*, session_id, project, command) -> LegProcess` spawns through the
adapter and starts a daemon watcher thread that waits for the process, removes the entry and calls
`on_exit(LegExit(session_id, project, exit_code, ended_at))`; `running()` lists the entries; `terminate(*,
session_id)` goes through the adapter. `Keeper` passes `on_exit=Keeper.leg_exited`, which queues the exit and sets
the wake event. K1 starts no leg and writes no leg record; K2 #110 and K3 #112 call `tick.legs.start`.

### D13 — The WorkerRuntime interface (AC-5.6)

`runtime.WorkerRuntime` (abstract, `CLIENT: ClassVar[str]`), from the report's §8 need 3:

| Method | Answers |
|---|---|
| `start_command(*, project, issue, session_id, stream_path)` | the `LegCommand` that starts a leg |
| `resume_command(*, project, session_id, event, stream_path)` | the `LegCommand` that resumes a leg |
| `read_result(*, exit_code, stream_path)` | `LegResult(error_category, usage, model, client_version)`: the parsed stream, its error class, its usage |
| `hooks_live(*, project, session_id)` | whether the leg's hooks left their side effect |

K1 ships `runtimes/__init__.py` alone; the runtime of each client is its own issue's module (K2 #110 first).

### D14 — Commands, start-up, exit codes and the clean stop (AC-1, AC-2.7 to AC-2.9)

`cli.main(*, argv, hooks, scripts_dir) -> int` discovers `fleet_keeper.commands`, builds
`fleet.py [--host-root PATH] {keep,tick,status} ...` with a hidden (`argparse.SUPPRESS`) `--delegated`, and calls
the chosen `run(context=CommandContext(...), args=...)`. Exit codes: `EXIT_OK` 0, `EXIT_FAILED` 1, `EXIT_USAGE` 2
(argparse's), `EXIT_BUSY` 75.

`keep.py` and `tick.py` share `commands/_start.py` (private, so not a command), in this order:

1. the host root (D4) — unavailable exits 1;
2. `load_config` (D4) — `ConfigError` exits 1 before any lock (AC-3.4);
3. when `Path.cwd() / ".git"` is a directory (a main checkout, not a linked worktree), `registry.register` (AC-1.3);
4. the release skew (D6) — a delegation exits with the child's code;
5. discovery of stages, adapters, forges and runtimes; `select_adapter`;
6. `HostLock` — busy exits 75 (AC-1.1);
7. `Keeper`, the status snapshot `mode: running`, `install_stop_handlers(*, keeper, signal_module=signal)`, which
   registers `keeper.request_stop` for SIGINT, SIGTERM and, where `signal` defines it, SIGBREAK — the signals
   `signal.signal` accepts on Windows include SIGINT, SIGTERM and SIGBREAK (signal docs);
8. `keep` calls `keeper.run()`, `tick` calls `keeper.run_one()`;
9. the stop path: set `expired` on a running tick and join its thread for at most the tick's remaining deadline;
   unlink the heartbeat; write the status snapshot `mode: stopped`; leave the `HostLock`. `keep` exits 0;
   `tick` exits 0 for a healthy tick and 1 otherwise. An exception that escapes the loop is logged and takes the
   same stop path with exit 1.

`status.py` (`--json`) takes no lock, discovers nothing, starts no process and writes nothing. It reads the
heartbeat, `status.json` and the three condition files. `snapshot.liveness(*, heartbeat, status, now)` answers
`running` for a heartbeat whose `beat_at` parses with `hooklib.HEARTBEAT_FORMAT` and is younger than
`hooklib.FLEET_HEARTBEAT_STALE_SECONDS`, `stale` for an older or unparseable one, `stopped` with no heartbeat and a
snapshot in `mode: stopped`, else `absent`. Plain output is one `Name: value` line per item (keeper, mode,
conditions, last tick, idle) and one line per project; `--json` prints `{"keeper", "heartbeat", "conditions",
"status"}`. It exits 0, and 1 when the host root is unavailable.

### D15 — The status snapshot

`<host root>/fleet/host/status.json`, written by the main thread with `hooklib.write_json_atomic` at start, after
every tick and at stop:

| Field | Content |
|---|---|
| `format`, `keeper_id`, `pid`, `copy`, `release`, `started_at` | identity |
| `mode` | `running`, `safe` or `stopped` |
| `failing_ticks`, `healthy_ticks` | the `SafeMode` streaks |
| `conditions` | the conditions held at the last tick start |
| `last_tick` | `started_at`, `ended_at`, `forge_pass`, `outcome` (`healthy`, `failing`, `abandoned`, `skipped`), `stages` (each `stage`, `class`, `result`: `ran`, `held`, `error`, `not-started`), `errors` |
| `last_forge_pass_at` | the start of the last forge pass |
| `adapter` | the adapter's `NAME`, or null |
| `discovery_failures`, `skipped_records` | from D2 and D4 |
| `projects` | each `directory`, `available`, `forge`, `state` (`ok`, `rebuilt`, `unavailable`, `unsupported`, `error`), `open_issues`, `fleet_runs`, `reason` |
| `legs` | each running leg's `session_id`, `project`, `pid` |
| `idle` | true when no leg runs and no available project's cache lists an open issue |

### D16 — The client-contract trigger (AC-5.8)

`.github/workflows/client-contract.yml` `on.pull_request.paths` gains `src/payload/scripts/fleet.py` and
`src/payload/scripts/fleet_keeper/**`; `test/test_client_contract_layout.py` `SUITE_PATHS` gains the same two, and
the docstring of `test_the_workflow_runs_on_suite_pull_requests_and_weekly_only` names the keeper. Nothing else in
the workflow changes (UB-6). `config/toolchain.json` lists no workflow, so the file is the project's own.

### Files

New: `src/payload/scripts/fleet.py`; `src/payload/scripts/fleet_keeper/` with `__init__.py`, `errors.py`,
`installed_hooks.py`, `discovery.py`, `cli.py`, `paths.py`, `config.py`, `registry.py`, `host_lock.py`,
`release.py`, `interpreter.py`, `schedule.py`, `stage.py`, `safe_mode.py`, `loop.py`, `adapter.py`, `legs.py`,
`runtime.py`, `forge.py`, `state.py`, `snapshot.py`, `commands/` (`__init__.py`, `_start.py`, `keep.py`, `tick.py`,
`status.py`), `stages/` (`__init__.py`, `project_state.py`), `adapters/` (`__init__.py`, `posix.py`, `null.py`),
`forges/` (`__init__.py`, `github.py`), `runtimes/__init__.py`; `src/payload/test/test_fleet_keeper.py`;
`src/payload/test/fleet_keeper_fixtures.py`; `test/e2e/e2e_keeper.py`.
Changed: `.github/workflows/client-contract.yml`, `test/test_client_contract_layout.py`, `docs/forLLMConsumption.md`
(one pointer to `fleet.py`).

## Testing Strategy

**Unit tests** — `src/payload/test/test_fleet_keeper.py`, with `src/payload/test/fleet_keeper_fixtures.py`
(precedent `github_wrapper_fixtures.py`): `src/payload/scripts` and `src/hooks` go on `sys.path` before
`fleet_keeper` is imported. No network: the forge is `FakeForge`, a `ForgeClient` that records each call and answers
a given issue list or raises; legs use `NullAdapter`; time is `FakeClock`, whose `wait` advances its monotonic time;
stages are fake modules meeting the D2 contract, handed to `Keeper` directly; discovery cases build throwaway
packages under `tmp_path`; every host root is `tmp_path`. Example tests cover a single behaviour; Hypothesis covers
`SafeMode`, `next_tick`, `release.highest`, the cache round trip and the forge-answer parser, which quantify over
input domains. Three tests run `fleet.py` as a real process with `--host-root tmp_path`, bounded by a timeout:
the busy exit (a helper process holds the lock with `suite_semaphore.try_lock`), the hooks check (a copy root whose
hooks directory lacks `supervisor.py`), and the `tick` verb in a directory that is not a checkout. The delegation
test points the registry at a temporary copy whose `fleet.py` is a stub that records its arguments and exits with a
chosen code. The import rule is an AST walk of `fleet.py` and every `fleet_keeper` module against
`sys.stdlib_module_names`, after asserting the interpreter has it (precedent `test/test_framework_settings_readers.py`;
CI runs Python 3.10). The POSIX adapter is tested with injected `Popen` and `killpg` doubles on every platform.

**End-to-end check** — `test/e2e/e2e_keeper.py`, `test_the_keeper_starts_ticks_reports_and_stops(installed_clone)`,
run by F6's `e2e` job in `.github/workflows/ci.yml` (`python scripts/run_checks.py --group e2e`, unchanged, UB-4):

1. copy what a GitHub project's install holds of the keeper into `<clone>/scripts/`: `fleet.py`, `fleet_keeper/`,
   `suite_semaphore.py`, `framework_settings.py`, `github_wrapper.py` and `github_api/`, tracked files only, by the
   install rule `src/payload/<path>` to `<path>` — no `gitlab_wrapper.py`, which `hooklib.project_wrapper` would
   prefer when no `delivery.host` is set;
2. start `fleet.py --host-root <workspace>/host-root keep` with this interpreter and the test marker (the name the
   product wrapper defines as `TEST_MARKER_OPTION`), in the clone, in its own process group
   (`start_new_session` on POSIX, `CREATE_NEW_PROCESS_GROUP` on Windows), its output to a file in the workspace;
3. wait, bounded, for `status.json` to record a healthy forge-pass tick;
4. run `fleet.py --host-root ... status --json`: exit 0, keeper `running`, `idle` true, one project — the clone —
   with no open issue and state `rebuilt`; the clone's `issues.json` and `events.jsonl` exist; the keeper is still
   running;
5. stop it — SIGTERM on POSIX, `CTRL_BREAK_EVENT` on Windows ("CTRL_C_EVENT and CTRL_BREAK_EVENT can be sent to
   processes started with a creationflags parameter which includes CREATE_NEW_PROCESS_GROUP", subprocess docs) —
   and wait, bounded: exit 0, `status.json` `mode: stopped`, no heartbeat.

Problems are collected and asserted once (precedent `e2e_session_hooks.py`); a `finally` kills a keeper still
running. The scenario calls neither `provision` nor `installed_clone` and names no credential (`test/test_e2e_layout.py`).

## Correctness Properties

| Id | Property | Test | Oracle |
|---|---|---|---|
| P-1.1 | a second `keep` or `tick` while the lock is held exits 75 and writes no heartbeat or snapshot | example, real processes | exit code; both files absent |
| P-1.2 | while `keep` runs, `try_lock` on the lock file from another process fails | example | `try_lock` answer |
| P-1.3 | `keep` in a main checkout writes one record naming it; a linked worktree or plain directory writes none | example | record files |
| P-1.4 | the copy run is the highest release, None lowest, own on a tie; a delegation passes `--delegated` and the arguments and returns the child's code | Hypothesis over tag sets; example with a stub copy | `max` by `release_tag_key`; stub's recorded argv, exit code |
| P-1.5 | a `--delegated` run never delegates | example | no child started |
| P-2.1 | ticks start one interval apart and never overlap | Hypothesis over timelines for `next_tick`; example loop with `FakeClock` | the D7 table; one tick thread at a time |
| P-2.2 | a `NullProcess` completing wakes the loop into a forge-pass tick whose `leg_exits` holds the exit | example | recorded `TickContext` |
| P-2.3 | the first tick and the first tick five minutes after the last forge pass are forge passes, no other is (no exit) | Hypothesis over timelines | the D7 table |
| P-2.4 | every tick that runs stages writes a heartbeat `hooklib` parses with this start's `keeper_id` | example | `json` + `HEARTBEAT_FORMAT` |
| P-2.5 | `runnable` matches the D9 table for every class × condition subset × earlier failure | exhaustive example over the finite domain | the D9 table |
| P-2.6 | a stage blocked past a small injected deadline makes the tick `abandoned`, the next stage `not-started`, later due ticks `skipped` with no heartbeat until it returns | example | snapshot; heartbeat mtime |
| P-2.7 | `status` writes nothing, takes no lock and starts no process, and its liveness follows the heartbeat age | example (directory snapshot before and after; `subprocess` and `try_lock` doubles) | unchanged tree; `liveness` cases |
| P-2.8 | `request_stop` ends the loop with the heartbeat removed, `mode: stopped`, the lock free, exit 0; the handlers register SIGINT, SIGTERM and SIGBREAK where defined | example (fake `signal` module) | files; `try_lock`; registrations |
| P-2.9 | `tick` runs one forge pass and exits 0 healthy, 1 failing | example, real process and in-process | exit code; snapshot |
| P-3.1/3.3 | `SafeMode` agrees with a reference model for every sequence and thresholds | Hypothesis | reference model |
| P-3.2 | in safe mode only `observe` stages run and heartbeat and status are written | example | stage results |
| P-3.4 | absent members take the defaults; each invalid shape raises `ConfigError` naming the member, before the lock | example per shape | exception; lock free |
| P-4.1 | deleting the fleet state, or corrupting `issues.json`, makes the next tick rebuild both | example; Hypothesis round trip `load_cache(write_cache(c)) == c` | files; `rebuilt` record |
| P-4.2 | a rebuild calls only the forge's list and leaves run files and leg records untouched | example | `FakeForge` calls; byte-equal run files and leg records |
| P-4.3 | the cache holds exactly the AC-4.3 fields of the answer | Hypothesis over issue lists | field sets |
| P-4.4 | an unavailable or unsupported project is skipped, shown, and leaves the tick healthy | example | snapshot |
| P-5.1 | every import is stdlib, `fleet_keeper`, `hooklib`, `supervisor` or `suite_semaphore`; no `urllib`, `http`, `socket`, `ssl`; no `environ`, `getenv`, `putenv`, `env=`, `supervisor.project_dir`; `subprocess` only in `adapters/posix.py`, `forges/github.py`, `release.py` | example, AST | the rule |
| P-5.2 | hooks load from the copy's own directory; a missing `supervisor.py` or a foreign `hooklib` exits 1 naming the directory; `HOOKS_CANDIDATES` equal the hosts' `hooks_dir` | example | exit code, message, constants |
| P-5.3 | discovery imports non-private modules in name order, skips and reports a failing or duplicate one, and a skipped stage makes ticks failing | example with throwaway packages | `Discovered` |
| P-5.4 | adapter choice by platform then `os.name`; the POSIX adapter passes `start_new_session=True` and kills the group; the null adapter starts nothing | example with doubles | recorded calls |
| P-5.5 | the GitHub client runs the project's wrapper with exactly the list argv, the project as cwd, the marker when set, no `env`; bad answers raise `ForgeAnswerError` | example; Hypothesis over answers | recorded argv; exceptions |
| P-5.6 | `WorkerRuntime` lacking any D13 method cannot be instantiated | example | `TypeError` |
| P-5.7 | the e2e scenario | e2e | the five steps |
| P-5.8 | `client-contract.yml` paths equal `SUITE_PATHS` with the keeper paths | example (the existing layout test) | `SUITE_PATHS` |
| P-UB-1..3 | the hook runtime, the wrappers, the settings and the install layout behave as before | the existing suites pass unchanged: `src/hooks/tests/`, the wrapper and settings suites, `test/test_framework_install_layout.py`, `test/test_toolchain_integrity.py` | CI |
| P-UB-4 | the F6 harness files and `ci.yml` are unchanged | the existing `test/test_e2e_layout.py` and diff | CI |
| P-UB-5 | after a keeper run the only new files lie under the host root's `fleet/` and the projects' fleet state | example (tree snapshot) | file set |
| P-UB-6 | the client-contract jobs and schedule are unchanged | the existing layout tests | CI |

## Security Considerations

- **Tracker data is untrusted input.** The forge answer is parsed as JSON and only the typed fields of D10 are
  kept; no title, body or comment is stored; issue numbers are integers and no forge value becomes a path, a
  command argument or a log format string.
- **No credential, no environment variable.** The keeper never opens `credentials/`; the project's own wrapper
  reads its token. No module reads or sets an environment variable or passes `env=` (P-5.1); `supervisor.project_dir`
  is never called.
- **No network module, no shell.** Every process is an argv list without a shell, started only by the POSIX
  adapter, the GitHub client and the delegation (P-5.1).
- **Test isolation.** The test marker is passed to the wrapper and to a delegated copy, so the e2e and forge suites
  reach only `sff-test-*` repositories (`_refuse_unless_ephemeral`).
- **Trust of the host root.** The registry, the config and the condition files lie in the user's home; any process
  of that user could already run code as that user, so the keeper running a registered project's newer `fleet.py`
  (D6) or its `framework_settings.py` through `hooklib.project_wrapper` grants nothing new. A record must name an
  absolute path and a candidate copy must be a git checkout's framework root holding `scripts/fleet.py`.
- **Kill scope.** `os.killpg` is called only with the pid of a child the POSIX adapter started in a new session.
- **Lock file.** Dedicated, created owner-only on POSIX, never read (Windows locks are mandatory for other handles).
- The heartbeat and status hold ids, paths, counts and stamps, no secret; the project state lies under
  `.claude/agent-state/`, which is gitignored.

## Operability

- **Run:** `python scripts/fleet.py keep` in a project; `python scripts/fleet.py status [--json]`; one pass with
  `python scripts/fleet.py tick`. Stop with Ctrl+C or SIGTERM; `fleet.py stop|drain` are K6 #117's.
- **Ships:** in `src/payload/scripts/`; it reaches a project only when S1 #125 adds the install rows, and this
  repository's toolchain only on promotion (`project-specific.md`).
- **Logs:** `logging` to standard error: start and stop at INFO, every failing tick, discovery failure, busy lock and
  delegation at WARNING. The snapshot is the durable view; K8 #109 renders it on the board.
- **State:** all of it can be deleted while the keeper is stopped; the per-project state also while it runs (AC-4).
- **Rollback:** remove the files; nothing migrates and nothing outside the host root and the fleet state directories
  is written.

## Acceptance Criteria Mapping

| AC / UB | Design | Property |
|---|---|---|
| AC-1.1, AC-1.2 | D5, D14 | P-1.1, P-1.2 |
| AC-1.3 | D4, D14 | P-1.3 |
| AC-1.4, AC-1.5 | D6 | P-1.4, P-1.5 |
| AC-2.1 to AC-2.4 | D7, D12 | P-2.1 to P-2.4 |
| AC-2.5 | D9 | P-2.5 |
| AC-2.6 | D8 | P-2.6 |
| AC-2.7 | D14, D15 | P-2.7 |
| AC-2.8, AC-2.9 | D14 | P-2.8, P-2.9 |
| AC-3.1 to AC-3.3 | D9 | P-3.1/3.3, P-3.2 |
| AC-3.4 | D4, D14 | P-3.4 |
| AC-4.1 to AC-4.4 | D10, D11 | P-4.1 to P-4.4 |
| AC-5.1 | D1, D11, D12 | P-5.1 |
| AC-5.2 | D3 | P-5.2 |
| AC-5.3 | D2 | P-5.3 |
| AC-5.4 | D12 | P-5.4 |
| AC-5.5 | D11 | P-5.5 |
| AC-5.6 | D13 | P-5.6 |
| AC-5.7 | Testing Strategy | P-5.7 |
| AC-5.8 | D16 | P-5.8 |
| UB-1 to UB-6 | Files | P-UB-1 to P-UB-6 |

## Residuals

The requirements' Residuals stand. The design adds one: `events.jsonl` has no retention bound; K1 appends only
`rebuilt` records, and the first stage that appends per tick owns the bound.
