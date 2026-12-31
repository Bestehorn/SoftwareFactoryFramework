"""Unit tests of the keeper core (issue #107). Wave 1, ``tasks.md`` task 1.1: AC-1.3, AC-2.1, AC-2.3, AC-3.1, AC-3.3,
AC-5.2, AC-5.3, AC-5.5, UB-5; design D2, D3, D4, D7, D9, D11 and § Correctness Properties P-2.1, P-2.3, P-3.1/3.3,
P-5.2 and P-5.3. Wave 2, task 2.1: AC-1.1 to AC-1.5, AC-2.2, AC-2.7, AC-3.4, AC-4.2, AC-4.4, AC-5.3 to AC-5.6; design
D4 to D6, D11 to D15 and P-1.2, P-1.4, P-2.7, P-3.4, P-5.3 to P-5.6. Wave 3, task 3.1: AC-2.5, AC-2.7, AC-3.2, AC-4.1
to AC-4.3, AC-5.2, AC-5.3; design D1, D2, D7, D9, D10, D14 and P-2.5, P-2.7, P-4.1, P-4.3, P-5.2, P-5.3. Wave 4, task
4.1: AC-2.1 to AC-2.6, AC-2.8, AC-3.1, AC-3.2, AC-4.1 to AC-4.4, AC-5.3; design D7 to D10, D12, D14 step 7, D15 and
P-2.1, P-2.2, P-2.4 to P-2.6, P-2.8, P-3.2, P-4.1 to P-4.4, P-5.3. Wave 5, task 5.1: AC-1.1 to AC-1.5, AC-2.8, AC-2.9,
AC-3.4, AC-5.1, UB-5; design D4 to D6, D14 and P-1.1 to P-1.5, P-2.8, P-2.9, P-3.4, P-5.1, P-UB-5. The second rework
(``review/adversarial-verifier/verify-iteration-01.md`` R1 to R3): AC-5.2, AC-1.4, AC-3.1; design D3, D6, D9, D10.

Loading (``tasks.md`` § Every wave): ``fleet_keeper_fixtures.py`` is loaded by path at import, as
``test_framework_installer_lock.py`` ``_load_fixtures`` loads its fixtures, and each row loads the keeper with
``fx.load_package(monkeypatch=...)`` in its own body, a Hypothesis row inside its ``pytest.MonkeyPatch.context()`` and
never in a ``@given`` function. Until ``fleet_keeper/__init__.py`` exists under ``src/payload/scripts`` every row fails
on that assertion; each module a row reads is then asserted by ``Package.module``, with each name it reads, before the
row reads anything else of it. Every host root and copy root lies under ``tmp_path``. The real-process rows
(``test_host_lock_excludes_another_process``, ``test_delegate_runs_the_copy``,
``test_fleet_py_refuses_incomplete_hooks``, ``test_fleet_py_refuses_shadowed_hooks``, and of wave 5
``test_a_busy_lock_refuses_keep_and_tick`` and ``test_tick_exit_follows_its_health``) run with their working directory
under ``tmp_path``; their helpers
(``fx.lock_attempt``, ``fx.holding_lock``, the ``fx.stub_copy`` that ``delegate`` runs, the ``fleet.py`` of an
``fx.copy_root`` or of this checkout) run in a directory under it, each bounded by ``fx.CHILD_TIMEOUT_SECONDS`` or
ending by itself. No other row of waves 1 to 4 starts a process: ``subprocess.run``, ``subprocess.Popen`` and
``os.killpg`` are doubles where a row reaches them. ``test_status_reports_and_writes_nothing`` runs ``cli.main`` in
process from a project directory under ``tmp_path``; it reaches no start-up, so it replaces no ``signal``. The wave-4
rows build ``loop.Keeper`` directly, with their stages, a ``NullAdapter`` and an ``fx.FakeClock``; each ``run()`` and
``run_one()`` runs through ``fx.bounded_call``, bounded by ``fx.CHILD_TIMEOUT_SECONDS``. None reaches start-up or starts
a process, so none replaces ``signal``: ``test_stop_handlers_register`` hands ``install_stop_handlers`` the
``fx.RecordingSignal`` itself. ``test_a_delegation_ignores_interrupts_and_forwards_sigterm`` runs ``release.delegate``
with ``subprocess.Popen`` a double, so it starts no process and sends no signal: in three cases ``release``'s ``signal``
and ``os`` are an ``fx.RecordingSignal`` and an ``os`` double through ``monkeypatch``, and in a fourth ``delegate``
replaces this platform's real handlers on the row's thread and puts them back, as in ``test_delegate_runs_the_copy``.

Every wave-5 row that runs ``keep`` or ``tick`` start-up in process (``cli.main``) first asserts the verb's module, runs
from a directory under ``tmp_path`` and replaces start-up's ``signal`` (``commands._start.signal``) with an
``fx.RecordingSignal`` through ``monkeypatch`` before it runs, so no real handler is registered. Each such start-up runs
through ``fx.bounded_call``, except in the two delegation rows: ``release.delegate`` replaces real signal handlers,
which only the main thread may, so their ``cli.main`` runs on the row's thread and a correct one ends by itself. The
processes the wave-5 rows start are the git commands of ``fx.main_checkout`` and ``fx.linked_worktree``, the lock
helpers, the stub copy a delegation runs, and the stub ``github_wrapper.py`` the GitHub client runs, each in a
directory under ``tmp_path`` and bounded by ``fx.CHILD_TIMEOUT_SECONDS`` or ending by itself.

What the rows read (design § Components; the interface tasks 1.2 to 1.5 build):

* ``errors``: ``KeeperError`` and its subclass ``HooksImportError``.
* ``installed_hooks``: ``HOOKS_CANDIDATES``, the copy-relative hooks directories in the order D3 tries them;
  ``load(*, scripts_dir)``, an ``InstalledHooks`` whose ``directory`` is the hooks directory it chose and whose
  ``hooklib`` and ``supervisor`` are the modules it imported from there; a refusal is a ``HooksImportError`` whose
  message names the directory, or every candidate when none holds both files.
* ``discovery``: ``discover(*, package, check)``, ``package`` the dotted name of the package. ``check(module)`` raises
  on a contract miss and otherwise answers the keys the module claims, a tuple of strings (D2's keys: ``COMMAND``,
  ``STAGE``, ``ADAPTER.NAME``, ``FORGE`` and ``WRAPPER``, ``CLIENT``). ``Discovered.modules`` is the sequence of the
  modules kept, in name order; ``Discovered.failures`` the sequence of ``DiscoveryFailure``, each with ``package``
  (the name given), ``module`` (its name, bare or dotted) and ``reason``.
* ``schedule``: ``TICK_INTERVAL_SECONDS`` (60, AC-2.1) and ``FORGE_PASS_INTERVAL_SECONDS`` (300, AC-2.3);
  ``next_tick(*, now, last_tick_started, last_forge_pass_started, exit_pending)``, both starts None before the first
  tick, answers a ``TickDecision`` with ``due``, ``forge_pass`` and ``wait_seconds``, the rest of the interval when the
  tick is not due.
* ``safe_mode``: ``SafeMode(*, enter_after, leave_after)`` with ``active``, ``failing_streak`` and ``healthy_streak``;
  ``record(*, healthy)`` changes what the cell of D9's table names and nothing else.
* ``interpreter``: ``TEST_MARKER_OPTION`` and ``marker_options()``.
* ``paths``: ``HostPaths(root=...)`` with the paths ``heartbeat``, ``lock``, ``status`` and ``config``, the methods
  ``condition_file(name=...)`` and ``project_record(directory=...)``, and ``create_directories()``, D4's creation of
  each missing host directory; ``project_state_dir(*, framework_root)``, D10 step 1's directory.

What the wave-2 rows read (the interface tasks 2.2 to 2.7 build; where the design leaves a name or a shape open, the
choice is stated here and the rows hold it):

* ``errors``: ``ConfigError``, ``HostLockBusyError``, ``ForgeCallError``, ``ForgeAnswerError`` and ``NoAdapterError``,
  each a ``KeeperError``; a row reads a refusal's text as ``str(error)`` together with its ``details``.
* ``config``: ``load_config(*, path)`` answers a ``KeeperConfig`` whose fields are the two members' names,
  ``enter_after_failing_ticks`` and ``leave_after_healthy_ticks``; ``DEFAULT_ENTER_AFTER_FAILING_TICKS`` and
  ``DEFAULT_LEAVE_AFTER_HEALTHY_TICKS`` are both three.
* ``registry``: ``register(*, paths, directory)``; ``projects(*, paths)`` answers a pair, the ``Project`` entries
  (``directory``, ``framework_root``, ``available``; built as ``Project(directory=..., framework_root=...,
  available=...)``) sorted by path, and the skipped records, each with ``path`` (the record file) and ``reason`` (a
  non-empty string).
* ``host_lock``: ``HostLock(path=...)``, a context manager whose entry raises ``HostLockBusyError`` when another
  holder has the lock.
* ``release``: ``Copy(root=..., scripts_dir=..., release=...)``, ``release`` the ``hooklib.release_tag_key`` tuple or
  None; ``copy_of(*, root)``, ``highest(*, own, candidates)``, ``delegate(*, copy, argv)``, which leaves the SIGINT,
  SIGTERM and SIGBREAK handlers as it found them once it returns.
* ``adapter``: ``OsAdapter``, ``LegProcess``, ``LegCommand(argv=..., cwd=..., stream_path=...)``,
  ``select_adapter(*, discovered, platform, os_name)``, which answers the chosen module of ``discovered.modules``
  itself, and ``check_adapter_module(*, module)``. ``adapters.posix`` and ``adapters.null``: ``ADAPTER``,
  ``PLATFORMS``, ``OS_NAMES``; an adapter is built with no argument. ``NullAdapter.calls`` lists each call in order as
  a pair, ``("spawn", command)`` or ``("terminate", process)``; ``NullProcess.complete(*, exit_code)``.
* ``legs``: ``LegTable(*, adapter, on_exit)`` with ``start``, ``running()`` (entries with ``session_id`` and
  ``project``) and ``terminate``; ``LegExit`` with ``session_id``, ``project``, ``exit_code`` and ``ended_at``, a
  stamp in ``hooklib.HEARTBEAT_FORMAT``.
* ``runtime``: ``WorkerRuntime`` (a complete subclass is built with no argument), ``LegResult(error_category=...,
  usage=..., model=..., client_version=...)``, ``check_runtime_module(*, module)``.
* ``forge``: ``ForgeClient``, ``IssueRecord`` (``number``, ``labels`` and ``assignees`` as names, ``updated_at``),
  ``select_forge(*, discovered, project)`` with a ``registry.Project``, ``check_forge_module(*, module)``.
  ``forges.github``: ``FORGE``, ``WRAPPER``, ``FORGE_CLIENT``, built ``FORGE_CLIENT(wrapper=...)``;
  ``open_issues(*, project, timeout)`` takes the project DIRECTORY, a ``Path`` (D11's signature), its ``cwd``, and
  answers a tuple. The checks answer the keys of D2 (``ADAPTER.NAME``; ``FORGE`` and ``WRAPPER``; ``CLIENT``).
* ``snapshot``: ``liveness(*, heartbeat, status, now)``: ``heartbeat`` the parsed heartbeat file, None when there is
  none, ``status`` the snapshot ``read_status`` answers, ``now`` seconds since the epoch, the answer one of
  ``running``, ``stale``, ``stopped`` and ``absent``; ``write_status(*, path, status)`` answers True once written and
  False when the write fails; ``read_status(*, path)`` answers the snapshot as written, and None when the file is
  absent or holds no JSON object.

What the wave-3 rows read (the interface task 3.3 builds; where the design leaves a name or a shape open, the choice is
stated here and the rows hold it):

* ``stage``: ``STAGE_CLASSES``, a tuple of the three class names ``observe``, ``act`` and ``admit``, the strings a
  stage's ``CLASS`` and the snapshot's ``class`` hold; ``CONDITION_STOP``, ``CONDITION_DRAIN`` and ``CONDITION_PAUSE``,
  the names of their files (``STOP``, ``DRAIN``, ``PAUSE``, design D4), and ``CONDITION_SAFE_MODE``, a fourth string;
  ``runnable(*, stage_class, conditions, earlier_failure)`` answers a ``bool``, ``conditions`` any collection of the
  condition constants held, read by membership; ``check_stage_module(*, module)`` answers ``(STAGE,)``.
* ``state``: ``CACHE_FORMAT``, the ``format`` design D10 shows (1); ``STATE_CURRENT_ISSUE``, ``CURRENT_ISSUE``;
  ``IssueCache(forge=..., read_at=..., issues=..., runs=...)``, compared by value, ``issues`` a tuple of
  ``forge.IssueRecord`` and ``runs`` a tuple of ``FleetRun(session=..., issue=..., phase=..., parked_on=...)``, each a
  string; ``write_cache(*, path, cache)`` writes ``issues.json`` as D10 shows it, every object's keys sorted, the issues
  sorted by number with their label names and logins sorted whatever order ``cache`` holds them in (``StateWriteError``
  when the write fails, D10 step 5); ``load_cache(*, path)`` answers the ``IssueCache`` of such a file, raises
  ``CacheMissingError`` when there is none and ``CacheUnreadableError`` for any file that is not such a cache (an
  ``int`` field takes no ``bool``, as D11 reads an answer's ``number``); ``fleet_runs(*, base)``, `base` a project's
  agent-state directory (``hooklib.agent_state_dir``), answers the ``FleetRun`` of every run under ``base /
  hooklib.ORCHESTRATOR_DIRNAME / hooklib.RUNS_DIRNAME`` whose ``MODE`` passes ``hooklib.mode_is_fleet``, sorted by
  session, a field its file lacks read as the empty string ``hooklib.StateCache`` answers.
* ``cli``: ``EXIT_OK`` 0, ``EXIT_FAILED`` 1, ``EXIT_USAGE`` 2, ``EXIT_BUSY`` ``suite_semaphore.EXIT_BUSY`` (75);
  ``CommandContext``; ``check_command_module(*, module)`` answers ``(COMMAND,)``; ``main(*, argv, hooks, scripts_dir)``,
  `argv` the arguments after the script and `hooks` an ``installed_hooks.InstalledHooks``, answers the exit code, a
  usage error answering ``EXIT_USAGE`` or raising argparse's ``SystemExit`` with it.
* ``commands.status``: ``COMMAND`` is ``status``. Plain, it writes ``Name: value`` lines, the names read without case
  and with ``_`` and ``-`` as spaces: one ``keeper`` (the liveness and, with a heartbeat, its ``keeper_id``), one
  ``mode`` (the snapshot's), one ``conditions`` (the names of the condition files that exist, nothing of the
  snapshot's), one ``last tick`` (the snapshot's last tick's ``outcome`` and ``started_at``), one ``idle`` (``true`` or
  ``yes``, ``false`` or ``no``) and one ``project`` per entry of the snapshot's ``projects``, in its order (its
  ``directory`` as the snapshot holds it and its ``state``). With ``--json`` it writes one JSON object of exactly
  ``keeper`` (the liveness), ``heartbeat`` (the heartbeat file's JSON, null with no file), ``conditions`` (the list of
  the existing condition files' names) and ``status`` (the snapshot as written, null with no file).
* ``fleet.py``, run as a real process, logs a ``HooksImportError`` (no traceback) and exits ``EXIT_FAILED``.

What the wave-4 rows read (the interface tasks 4.2 and 4.3 build; where the design leaves a name or a shape open, the
choice is stated here and the rows hold it):

* ``loop``: ``Keeper(*, context, config, clock, adapter, stages, forges, runtimes, deadline_seconds=...)``, the default
  ``hooklib.FLEET_TICK_DEADLINE_SECONDS``. ``context`` is a ``cli.CommandContext`` (the hooks, the host root and its
  ``HostPaths``), ``config`` a ``config.KeeperConfig``, ``adapter`` the ``OsAdapter`` (a ``NullAdapter`` here), and
  ``stages``, ``forges`` and ``runtimes`` each a ``discovery.Discovered``. D7's signature names no way in for the
  discovered forges and runtimes that ``TickContext.forges`` and ``runtimes`` carry, so the rows hand both in by these
  keywords; ``runtimes`` becomes ``{CLIENT: RUNTIME()}`` per module (D13 builds a runtime with no argument). The clock
  is any object with D7's three methods; ``fx.FakeClock`` derives from no ``Clock``.
* The keeper reads time only through its clock: a tick's start and its deadline are ``clock.monotonic()``;
  ``TickContext.started_at``, the heartbeat's ``beat_at`` (DL-024) and the snapshot's ``last_tick.started_at`` are
  ``clock.utc_stamp()`` at the tick's start; the loop waits only in ``clock.wait(event=..., timeout=...)`` on the wake
  event ``leg_exited`` sets. No fake time passes within a tick but what a stage advances (D8 joins the tick thread with
  ``Thread.join``).
* ``run()`` answers 0 once ``request_stop`` was called, no stage starting after the call; ``run_one()`` runs one forge
  pass and answers a ``TickOutcome`` whose value (an ``Enum`` member's ``value``, else the outcome itself) is
  ``healthy``, ``failing``, ``abandoned`` or ``skipped``. ``request_stop`` takes no argument, or the two a signal
  handler is given. ``abandoned`` is the tick thread kept at the deadline (D8). ``leg_exited(*, leg_exit)`` (DL-040) is
  the ``on_exit`` of the ``LegTable`` on the adapter given, which ``TickContext.legs`` is. ``WAIT_SLICE_SECONDS`` is
  above zero and at most one second (P-2.6's abandoned tick costs one slice of real time). ``install_stop_handlers(*,
  keeper, signal_module)`` calls ``signal_module.signal`` once for each of SIGINT, SIGTERM and, where the module defines
  it, SIGBREAK, with a handler that stops `keeper` when called as a signal calls it.
* A tick's stages run, in (``ORDER``, ``STAGE``) order, on one daemon thread named ``fleet-tick``. The heartbeat is a
  JSON object of ``keeper_id`` (``uuid4().hex``, 32 lowercase hex digits, the same over one keeper's ticks and its
  ``TickContext.keeper_id``), ``beat_at``, ``pid`` (``os.getpid()``), ``copy`` and ``release``. The status snapshot
  after each tick (D15) holds ``mode`` (``safe`` in safe mode), ``conditions`` (the names of the condition files that
  exist, exactly those outside safe mode), ``last_tick`` with ``started_at``, ``outcome`` (the outcome's value) and
  ``stages`` (one ``{stage, class, result}`` per stage, ``result`` one of ``ran``, ``held``, ``error``,
  ``not-started``), ``discovery_failures`` (naming each failed stage module) and ``projects`` (each
  ``ProjectEntry.snapshot_entry()``).
* ``stages.project_state``: ``STAGE`` ``project-state``, ``CLASS`` ``observe``, an ``int`` ``ORDER`` (a row's stage of
  ``ORDER + 1`` runs after it), ``run(*, tick)``, as ``stage.check_stage_module`` accepts it. Per entry of
  ``tick.projects``: an unavailable project's ``state`` is ``unavailable`` and one ``forge.select_forge`` finds no
  client for ``unsupported``, each with no forge call and no file; otherwise ``forge`` is the client's ``FORGE`` and D10
  steps 1 to 6 run, ``open_issues(project=<the project's directory>, timeout=tick.remaining())`` called on a rebuild or
  a forge pass only, each ``rebuilt`` record carrying the tick's ``keeper_id``, ``state`` ``rebuilt`` after a rebuild
  and ``ok`` otherwise. Whether ``events.jsonl`` can be opened for reading it learns by opening it through ``Path.open``
  (as ``read_bytes`` and ``read_text`` do); it starts no process.

What the wave-5 rows read (the interface task 5.3 builds; where the design leaves a name or a shape open, the choice is
stated here and the rows hold it):

* ``commands.keep`` and ``commands.tick``: ``COMMAND`` (``keep``, ``tick``), ``register`` and ``run``, as
  ``cli.check_command_module`` accepts them. ``cli.main(argv=[--host-root, <root>, <verb>], ...)``, ``--delegated``
  first in a delegated run's arguments as ``release.delegation_argv`` puts it, runs D14's start-up and answers the exit
  code, never ``SystemExit``: ``EXIT_BUSY`` while another process holds the host lock, with no heartbeat and no
  snapshot written; ``EXIT_FAILED`` for a config ``load_config`` refuses, before the lock is tried, the refusal logged
  with its ``details``; ``keep`` ``EXIT_OK`` once stopped; ``tick`` ``EXIT_OK`` after a ``healthy`` tick and
  ``EXIT_FAILED`` otherwise; a delegating run the copy's exit code.
* ``commands._start``: a module attribute ``signal``, which start-up hands ``loop.install_stop_handlers`` as
  ``signal_module``, read when it runs (D14 step 7); start-up builds its clock as ``loop.SystemClock()``, looked up on
  ``loop`` when it runs; so a row's ``monkeypatch`` of either reaches it.
* Start-up registers ``Path.cwd()`` when its ``.git`` is a directory (D14 step 3); unless ``--delegated``, it runs
  ``release.delegate`` of ``release.highest`` of its own copy (``release.copy_of`` of ``scripts_dir.parent``) and the
  copies of the available registered projects when that is not its own, and then takes no lock (D14 step 4). A
  stopped ``keep`` and a ``tick`` leave the heartbeat removed, the snapshot in ``mode`` ``stopped`` and the lock free;
  the snapshot's ``last_tick`` holds ``forge_pass`` and ``outcome``. A run writes only under the host root's ``fleet/``
  and in the fleet state directory of each project it serves.
* P-5.1's scan: ``fleet.py`` and the ``.py`` files of ``fleet_keeper/`` are exactly the modules design § Files lists.

Rows:

* ``test_hooks_load_from_the_first_complete_candidate`` (P-5.2 in process, AC-5.2, D3).
* ``test_hooks_candidates_are_the_hosts_hooks_dirs`` (P-5.2, D3).
* ``test_discovery_imports_in_name_order_and_reports_failures`` (P-5.3, AC-5.3, D2).
* ``test_next_tick_follows_the_table`` (Hypothesis over timelines, P-2.1, P-2.3; AC-2.1, AC-2.3; D7).
* ``test_safe_mode_agrees_with_a_reference_model`` (Hypothesis, P-3.1/3.3; AC-3.1, AC-3.3; D9).
* ``test_marker_option_is_the_wrappers`` (AC-5.5, D11).
* ``test_host_paths_follow_hooklib`` (AC-1.3, UB-5, D4, D10 step 1).
* ``test_config_defaults_and_refusals`` (P-3.4, AC-3.4, D4).
* ``test_registry_records_and_lists_projects`` (AC-1.3, AC-4.4, D4).
* ``test_host_lock_excludes_another_process`` (P-1.2, AC-1.1, AC-1.2, D5; real processes).
* ``test_highest_copy`` (Hypothesis over tag sets, P-1.4, AC-1.4, AC-1.5, D6).
* ``test_copy_of_reads_the_markers`` (AC-1.4, D6).
* ``test_delegate_runs_the_copy`` (P-1.4, AC-1.4, D6; a real stub copy).
* ``test_a_delegation_ignores_interrupts_and_forwards_sigterm`` (AC-1.4, D6; verify-iteration-01 R2).
* ``test_adapter_selection`` (P-5.4, AC-5.4, D12).
* ``test_posix_adapter_starts_a_group_and_kills_it`` (P-5.4, AC-5.4, D12).
* ``test_null_adapter_starts_nothing`` (P-5.4, AC-5.4, D12).
* ``test_leg_table_reports_each_exit`` (AC-2.2, D12).
* ``test_runtime_requires_every_method`` (P-5.6, AC-5.6, D13).
* ``test_github_client_runs_the_project_wrapper`` (P-5.5, AC-4.2, AC-5.5, D11).
* ``test_forge_answer_parser`` (Hypothesis over answers, P-5.5, AC-5.5, D11).
* ``test_select_forge_matches_the_wrapper`` (AC-4.4, D11).
* ``test_package_contracts_refuse_a_miss`` (P-5.3, AC-5.3, D2).
* ``test_liveness_follows_the_gates`` (P-2.7, AC-2.7, D14).
* ``test_status_snapshot_round_trips`` (AC-2.7, D15).
* ``test_runnable_matches_the_table`` (P-2.5, exhaustive; AC-2.5, AC-3.2; D9).
* ``test_stage_and_command_contracts_refuse_a_miss`` (P-5.3, AC-5.3, D2).
* ``test_cache_holds_only_the_named_fields`` (Hypothesis over issue lists, P-4.3; AC-4.3; D10).
* ``test_cache_round_trips`` (Hypothesis, P-4.1; AC-4.1; D10).
* ``test_load_cache_refuses`` (AC-4.1, D10 step 3).
* ``test_status_reports_and_writes_nothing`` (P-2.7, AC-2.7, D4, D14).
* ``test_fleet_py_refuses_incomplete_hooks`` (P-5.2, AC-5.2, D1, D3; a real process).
* ``test_hooks_from_another_location_are_refused`` (AC-5.2, D3; verify-iteration-01 R1).
* ``test_fleet_py_refuses_shadowed_hooks`` (AC-5.2, D1, D3; a real process; verify-iteration-01 R1).
* ``test_ticks_start_one_interval_apart`` (P-2.1, the loop example; AC-2.1, AC-2.3; D7, D8).
* ``test_a_leg_exit_starts_a_forge_pass`` (P-2.2, AC-2.2, D7, D12).
* ``test_heartbeat_is_the_gates`` (P-2.4, AC-2.4, D7).
* ``test_a_host_condition_holds_admission`` (P-2.5, one case per file; AC-2.5, D9, D15).
* ``test_an_overrun_tick_is_abandoned`` (P-2.6, AC-2.6, D8).
* ``test_request_stop_ends_the_loop`` (P-2.8, AC-2.8, D7, D8).
* ``test_stop_handlers_register`` (P-2.8, AC-2.8, D14 step 7).
* ``test_safe_mode_runs_only_observe`` (P-3.2, AC-3.1, AC-3.2, D9).
* ``test_a_skipped_stage_module_fails_every_tick`` (P-5.3, AC-5.3, D2, D9).
* ``test_each_cause_rebuilds_once`` (P-4.1, one case per cause; AC-4.1, D10).
* ``test_a_rebuild_caches_the_runs_and_the_answer`` (P-4.3's stage part, AC-4.3, D10).
* ``test_a_rebuild_changes_no_claim`` (P-4.2, AC-4.2, D10).
* ``test_unserved_projects_leave_the_tick_healthy`` (P-4.4, AC-4.4, D10, D15).
* ``test_a_failed_project_fails_the_stage_and_the_tick`` (AC-3.1, D9, D10; verify-iteration-01 R3).
* ``test_a_busy_lock_refuses_keep_and_tick`` (P-1.1, AC-1.1, D5, D14; real processes).
* ``test_keep_holds_the_lock_and_stops_cleanly`` (P-1.2, P-2.8, AC-1.1, AC-1.2, AC-2.8, D5, D14).
* ``test_tick_registers_only_a_main_checkout`` (P-1.3, AC-1.3, D4, D14).
* ``test_tick_defers_to_the_highest_available_copy`` (P-1.4, AC-1.4, D6, D14; a real stub copy).
* ``test_a_delegated_run_never_delegates`` (P-1.5, AC-1.5, D6, D14).
* ``test_tick_exit_follows_its_health`` (P-2.9, AC-2.9, D14; a real process and in process).
* ``test_a_bad_config_fails_before_the_lock`` (P-3.4, AC-3.4, D4, D14).
* ``test_keeper_imports_and_calls_only_what_it_may`` (P-5.1, AC-5.1, D1, D11, D12).
* ``test_a_keeper_run_writes_only_fleet_state`` (P-UB-5, UB-5, D4, D10, D14).

Run: ``python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_keeper.py``.
"""

from __future__ import annotations

import ast
import functools
import hashlib
import importlib.util
import itertools
import json
import logging
import os
import re
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePath
from types import ModuleType
from typing import Any, Callable, Collection, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple, Type

import hypothesis
import pytest
from hypothesis import strategies as st

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "fleet_keeper_fixtures.py"
FIXTURES_MODULE = "fleet_keeper_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their classes."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

TEXT_ENCODING = "utf-8"
ATTRIBUTE_FILE = "__file__"
ATTRIBUTE_NAME = "__name__"
LINE_FEED = "\n"

# --- The keeper's modules and names (design § Components) -----------------------------------------------------------
ERRORS_MODULE = "errors"
NAME_KEEPER_ERROR = "KeeperError"
NAME_HOOKS_IMPORT_ERROR = "HooksImportError"
ERROR_NAMES = (NAME_KEEPER_ERROR, NAME_HOOKS_IMPORT_ERROR)

INSTALLED_HOOKS_MODULE = "installed_hooks"
NAME_HOOKS_CANDIDATES = "HOOKS_CANDIDATES"
INSTALLED_HOOKS_NAMES = (NAME_HOOKS_CANDIDATES, "InstalledHooks", "load")
FIELD_DIRECTORY = "directory"
FIELD_HOOKLIB = "hooklib"
FIELD_SUPERVISOR = "supervisor"
INSTALLED_HOOKS_FIELDS = (FIELD_DIRECTORY, FIELD_HOOKLIB, FIELD_SUPERVISOR)
#: Each module `InstalledHooks` carries, by its field, and the module name it must have.
INSTALLED_HOOKS_MODULES: Tuple[Tuple[str, str], ...] = ((FIELD_HOOKLIB, fx.HOOKLIB), (FIELD_SUPERVISOR, fx.SUPERVISOR))

DISCOVERY_MODULE = "discovery"
DISCOVERY_NAMES = ("discover", "Discovered", "DiscoveryFailure")
DISCOVERED_FIELDS = ("modules", "failures")
FAILURE_FIELDS = ("package", "module", "reason")
DUPLICATE_REASON = "duplicate"

SCHEDULE_MODULE = "schedule"
NAME_TICK_INTERVAL = "TICK_INTERVAL_SECONDS"
NAME_FORGE_PASS_INTERVAL = "FORGE_PASS_INTERVAL_SECONDS"
SCHEDULE_NAMES = (NAME_TICK_INTERVAL, NAME_FORGE_PASS_INTERVAL, "TickDecision", "next_tick")
DECISION_FIELDS = ("due", "forge_pass", "wait_seconds")

SAFE_MODE_MODULE = "safe_mode"
SAFE_MODE_NAMES = ("SafeMode",)
SAFE_MODE_FIELDS = ("active", "failing_streak", "healthy_streak")

INTERPRETER_MODULE = "interpreter"
NAME_TEST_MARKER_OPTION = "TEST_MARKER_OPTION"
INTERPRETER_NAMES = (NAME_TEST_MARKER_OPTION, "marker_options")

PATHS_MODULE = "paths"
PATHS_NAMES = ("HostPaths", "project_state_dir")
HOST_PATHS_MEMBERS = (
    "heartbeat",
    "lock",
    "status",
    "config",
    "condition_file",
    "project_record",
    "create_directories",
)

# --- hooklib's names the rows compare with (src/hooks/hooklib.py) ---------------------------------------------------
HOOKLIB_HOST_NAMES = ("CLAUDE", "KIRO")
HOOKLIB_PATH_NAMES = ("fleet_heartbeat_path", "FLEET_DIRNAME", "FLEET_HOST_DIRNAME", "agent_state_dir")

# --- Design D3: the copies of the loading row -----------------------------------------------------------------------
#: Each copy that loads: its hooks directories with their files, and the directory the hooks must load from.
LOADING_CASES: Mapping[str, Tuple[Mapping[str, Tuple[str, ...]], str]] = {
    "claude-hooks-lack-supervisor": (
        {fx.CLAUDE_HOOKS: (fx.HOOKLIB_FILE,), fx.KIRO_HOOKS: fx.COMPLETE_HOOKS},
        fx.KIRO_HOOKS,
    ),
    "claude-hooks-lack-hooklib": (
        {fx.CLAUDE_HOOKS: (fx.SUPERVISOR_FILE,), fx.KIRO_HOOKS: fx.COMPLETE_HOOKS},
        fx.KIRO_HOOKS,
    ),
    "both-complete": (
        {fx.CLAUDE_HOOKS: fx.COMPLETE_HOOKS, fx.KIRO_HOOKS: fx.COMPLETE_HOOKS},
        fx.CLAUDE_HOOKS,
    ),
}
PRODUCT_CASE = "product-layout"
#: Each copy that is refused: its hooks directories with their files, and the directories the refusal must name.
REFUSAL_CASES: Mapping[str, Tuple[Mapping[str, Tuple[str, ...]], Tuple[str, ...]]] = {
    "none-complete": ({fx.CLAUDE_HOOKS: (fx.HOOKLIB_FILE,)}, (fx.CLAUDE_HOOKS, fx.KIRO_HOOKS)),
    "foreign-hooklib": ({fx.CLAUDE_HOOKS: (fx.FOREIGN_HOOKLIB, fx.SUPERVISOR_FILE)}, (fx.CLAUDE_HOOKS,)),
}

# --- Design D2: the discovery row's throwaway package ---------------------------------------------------------------
PROBE_PACKAGE = "keeper_discovery_probe"
PROBE_ROOT_DIRNAME = "probe-root"
PROBE_KEY = "KEY"
PROBE_RECORD = "IMPORTED"
PROBE_INIT = (
    '"""The discovery row\'s throwaway package: each module appends its name on import."""\n\n'
    f"{PROBE_RECORD}: list = []\n"
)
PROBE_RECORDING = f"from {PROBE_PACKAGE} import {PROBE_RECORD}\n\n{PROBE_RECORD}.append(__name__)\n"
MODULE_FIRST = "a_first"
MODULE_IMPORT_ERROR = "b_import_error"
MODULE_CHECK_ERROR = "c_check_error"
MODULE_DUPLICATE = "d_duplicate"
MODULE_LAST = "e_last"
MODULE_PRIVATE = "_private"
MODULE_LATER = "f_later"
KEY_ALPHA = "alpha"
KEY_EPSILON = "epsilon"
KEY_PRIVATE = "private"
KEY_PHI = "phi"
IMPORT_ERROR_TYPE = "RuntimeError"
IMPORT_ERROR_MESSAGE = "b_import_error cannot be imported"
CONTRACT_MISS = "{module} claims no {key}"
MODULE_SEPARATOR = "."


def probe_source(*, key: Optional[str] = None, raises: str = "") -> str:
    """A module of the probe package: it records its import, then claims `key` or raises `raises` (a RuntimeError)."""
    lines = [PROBE_RECORDING]
    if key is not None:
        lines.append(f"{PROBE_KEY} = {key!r}\n")
    if raises:
        lines.append(f"raise {IMPORT_ERROR_TYPE}({raises!r})\n")
    return "".join(lines)


def probe_name(*, module: str) -> str:
    """The dotted name of the probe package's module `module`."""
    return f"{PROBE_PACKAGE}{MODULE_SEPARATOR}{module}"


PROBE_MODULES: Mapping[str, str] = {
    fx.INIT_MODULE: PROBE_INIT,
    MODULE_FIRST: probe_source(key=KEY_ALPHA),
    MODULE_IMPORT_ERROR: probe_source(raises=IMPORT_ERROR_MESSAGE),
    MODULE_CHECK_ERROR: probe_source(),
    MODULE_DUPLICATE: probe_source(key=KEY_ALPHA),
    MODULE_LAST: probe_source(key=KEY_EPSILON),
    MODULE_PRIVATE: probe_source(key=KEY_PRIVATE),
}
#: Each module discovery must report, in name order, with the texts its reason must hold.
EXPECTED_FAILURES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (MODULE_IMPORT_ERROR, (IMPORT_ERROR_TYPE, IMPORT_ERROR_MESSAGE)),
    (
        MODULE_CHECK_ERROR,
        ("ContractMissError", CONTRACT_MISS.format(module=probe_name(module=MODULE_CHECK_ERROR), key=PROBE_KEY)),
    ),
    (MODULE_DUPLICATE, (DUPLICATE_REASON,)),
)

# --- Design D7: the cadence (AC-2.1 "every minute", AC-2.3 "five minutes or more") ---------------------------------
TICK_INTERVAL = 60
FORGE_PASS_INTERVAL = 300
START_SECONDS = 1000
BOUNDARY_ADVANCES = (0, 1, 59, 60, 61, 240, 299, 300, 301)
#: A leg exit is pending at one step in four, so runs of interval ticks reach the forge-pass interval.
EXIT_WEIGHTS = (False, False, False, True)
MAX_STEPS = 40
WAIT_TOLERANCE = 1e-9
PROPERTY_EXAMPLES = 300
EVERY_MINUTE: List[Tuple[int, bool]] = [(0, False)] + [(TICK_INTERVAL, False)] * 6
EXIT_DURING_INTERVAL: List[Tuple[int, bool]] = [(0, False), (30, True), (30, False), (30, False)]
JUST_SHORT: List[Tuple[int, bool]] = [(0, False), (59, False), (1, False), (239, False), (1, False), (60, False)]

# --- Design D9: safe mode -------------------------------------------------------------------------------------------
MAX_THRESHOLD = 6
MAX_TICKS = 60
FAILING = False
HEALTHY = True

# --- Design D11: the wrappers' test marker --------------------------------------------------------------------------
WRAPPER_FAMILIES = ("github_api", "gitlab_api")
COMMANDS_DIRNAME = "commands"
COMMON_FILENAME = "_common.py"
WRAPPER_COMMON_FILES: Tuple[Path, ...] = tuple(
    fx.SCRIPTS_DIR / family / COMMANDS_DIRNAME / COMMON_FILENAME for family in WRAPPER_FAMILIES
)
INTERPRETER_OPTION_FLAG = "-X"
ATTRIBUTE_XOPTIONS = "_xoptions"
#: An interpreter option other than the marker, held in `sys._xoptions` in both cases of the marker row.
OTHER_XOPTION = "utf8"

# --- Design D4: the host paths --------------------------------------------------------------------------------------
HOST_ROOT_DIRNAME = "host-root"
MISSING_ROOT_DIRNAME = "missing-host-root"
PARTIAL_ROOT_DIRNAME = "partial-host-root"
PROJECT_DIRNAME = "project"
LOCK_FILENAME = "keeper.lock"
STATUS_FILENAME = "status.json"
CONFIG_FILENAME = "config.json"
PROJECTS_DIRNAME = "projects"
RECORD_SUFFIX = ".json"
CONDITION_NAMES = ("STOP", "DRAIN", "PAUSE")
#: D10 step 1: the fleet state directory under the agent-state directory.
PROJECT_STATE_DIRNAME = "fleet"
DIRECTORY_MODE = 0o700
DEFAULT_MKDIR_MODE = 0o777
ATTRIBUTE_MKDIR = "mkdir"
CASE_MISSING_ROOT = "missing root"
CASE_SECOND_RUN = "second run"
CASE_PARTIAL = "partial root"


# --- Shared helpers -------------------------------------------------------------------------------------------------


def path_spellings(*, path: Path) -> Tuple[str, ...]:
    """The ways a message may name `path`: as given and resolved, each in the native and the POSIX spelling."""
    resolved = path.resolve()
    return tuple(dict.fromkeys((str(path), path.as_posix(), str(resolved), resolved.as_posix())))


def names_path(*, text: str, path: Path) -> bool:
    """`text` names `path` in one of its spellings."""
    return any(spelling in text for spelling in path_spellings(path=path))


def missing_members(*, value: Any, names: Sequence[str]) -> List[str]:
    """The names of `names` that `value` has no attribute for."""
    return [name for name in names if not hasattr(value, name)]


# --- Design D3: loading the hooks -----------------------------------------------------------------------------------


def load_hooks(*, installed_hooks: ModuleType, scripts_dir: Path) -> Any:
    """``installed_hooks.load(scripts_dir=...)`` as ``fleet.py`` runs it (design D1): the copy's ``scripts`` first on
    ``sys.path``, no ``hooklib`` or ``supervisor`` in ``sys.modules``; both restored afterwards (P-5.2)."""
    with pytest.MonkeyPatch.context() as patch:
        fx.set_aside_modules(monkeypatch=patch, names=fx.HOOKS_MODULES)
        patch.syspath_prepend(path=str(scripts_dir))
        return installed_hooks.load(scripts_dir=scripts_dir)


def hooks_refusal(*, installed_hooks: ModuleType, refusal: Type[BaseException], scripts_dir: Path) -> str:
    """The message of the `refusal` that ``installed_hooks.load`` raises for `scripts_dir`, run as `load_hooks` runs
    it; a load that answers fails the test."""
    with pytest.MonkeyPatch.context() as patch:
        fx.set_aside_modules(monkeypatch=patch, names=fx.HOOKS_MODULES)
        patch.syspath_prepend(path=str(scripts_dir))
        with pytest.raises(expected_exception=refusal) as raised:
            installed_hooks.load(scripts_dir=scripts_dir)
    return str(raised.value)


def hooks_problems(*, case: str, hooks: Any, expected: Path) -> List[str]:
    """How `hooks`, an answer of ``load``, differs from hooks loaded from `expected` (D3: its ``directory``, and each
    module's name and ``__file__`` in that directory)."""
    missing = missing_members(value=hooks, names=INSTALLED_HOOKS_FIELDS)
    if missing:
        return [f"{case}: the InstalledHooks {hooks!r} has no {missing} (design D3)"]
    problems: List[str] = []
    if Path(hooks.directory).resolve() != expected.resolve():
        problems.append(f"{case}: the hooks loaded from {hooks.directory}, not from {expected}")
    for field, module_name in INSTALLED_HOOKS_MODULES:
        module = getattr(hooks, field)
        name = getattr(module, ATTRIBUTE_NAME, None)
        location = Path(str(getattr(module, ATTRIBUTE_FILE, ""))).resolve()
        if name != module_name or location.parent != expected.resolve():
            problems.append(f"{case}: {field} is {name} from {location}, not {module_name} from {expected}")
    return problems


def test_hooks_load_from_the_first_complete_candidate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.2 in process (AC-5.2, design D3). Each case loads with no ``hooklib`` or ``supervisor`` in ``sys.modules``
    and restores both afterwards. A copy whose ``.claude/hooks`` lacks ``supervisor.py``, and once more one whose
    ``.claude/hooks`` lacks ``hooklib.py``, beside a complete ``.kiro/hooks-bin`` loads from ``.kiro/hooks-bin``; with
    both complete it loads from ``.claude/hooks``; ``src/payload/scripts``, the product layout, loads ``src/hooks``.
    Each answer's ``directory`` is that directory, and its ``hooklib`` and ``supervisor`` are imported from it. A copy
    whose lone ``.claude/hooks`` lacks ``supervisor.py`` raises ``HooksImportError`` naming both candidates; a
    ``.claude/hooks`` holding ``supervisor.py`` and a ``hooklib.py`` that is not this checkout's raises it naming that
    directory."""
    package = fx.load_package(monkeypatch=monkeypatch)
    errors = package.module(name=ERRORS_MODULE, names=ERROR_NAMES)
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=INSTALLED_HOOKS_NAMES)
    assert issubclass(errors.HooksImportError, errors.KeeperError), "HooksImportError is no KeeperError (§ Components)"
    problems: List[str] = []
    for case, (directories, chosen) in LOADING_CASES.items():
        root = fx.hooks_copy(root=tmp_path / case, directories=directories)
        hooks = load_hooks(installed_hooks=installed_hooks, scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME)
        problems += hooks_problems(case=case, hooks=hooks, expected=root / chosen)
    product = load_hooks(installed_hooks=installed_hooks, scripts_dir=fx.SCRIPTS_DIR)
    problems += hooks_problems(case=PRODUCT_CASE, hooks=product, expected=fx.HOOKS_DIR)
    for case, (directories, named) in REFUSAL_CASES.items():
        root = fx.hooks_copy(root=tmp_path / case, directories=directories)
        message = hooks_refusal(
            installed_hooks=installed_hooks,
            refusal=errors.HooksImportError,
            scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME,
        )
        unnamed = [relative for relative in named if not names_path(text=message, path=root / relative)]
        if unnamed:
            problems.append(f"{case}: the refusal {message!r} does not name {unnamed} under {root}")
    assert not problems, LINE_FEED.join(problems)


def test_hooks_candidates_are_the_hosts_hooks_dirs(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-5.2 (design D3): ``HOOKS_CANDIDATES``, repeated as constants because ``hooklib`` is not importable before
    ``load``, are ``hooklib.CLAUDE.hooks_dir`` and then ``hooklib.KIRO.hooks_dir``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=(NAME_HOOKS_CANDIDATES,))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=HOOKLIB_HOST_NAMES)
    candidates = [PurePath(candidate).as_posix() for candidate in installed_hooks.HOOKS_CANDIDATES]
    hosts = [hooklib.CLAUDE.hooks_dir, hooklib.KIRO.hooks_dir]
    assert candidates == hosts, f"HOOKS_CANDIDATES are {candidates}, not the hosts' hooks directories {hosts}"


# --- Design D2: discovery -------------------------------------------------------------------------------------------


class ProbeError(Exception):
    """The base of the discovery row's own exceptions."""

    def __init__(self, message: str, details: Optional[Dict[str, str]] = None) -> None:
        super().__init__(message)
        self.details = details


class ContractMissError(ProbeError):
    """The probe check's refusal of a module that claims no key."""


class ProbeCheck:
    """The `check` the discovery row hands ``discover``: it records each module it is called on, refuses a module
    without ``KEY`` and answers the one key a module claims."""

    def __init__(self) -> None:
        self.checked: List[str] = []

    def __call__(self, module: ModuleType) -> Tuple[str, ...]:
        self.checked.append(module.__name__)
        key = getattr(module, PROBE_KEY, None)
        if not isinstance(key, str):
            raise ContractMissError(message=CONTRACT_MISS.format(module=module.__name__, key=PROBE_KEY))
        return (key,)


def bare_name(*, module: object) -> str:
    """The last part of a module's name, given bare or dotted."""
    return str(module).rpartition(MODULE_SEPARATOR)[2]


def failure_problems(*, label: str, failures: Sequence[Any]) -> List[str]:
    """How `failures` differ from ``EXPECTED_FAILURES``: the failing modules in name order, each of the probe package,
    with each text its reason must hold."""
    incomplete = [failure for failure in failures if missing_members(value=failure, names=FAILURE_FIELDS)]
    if incomplete:
        return [f"{label}: the failures {incomplete} lack one of {FAILURE_FIELDS} (design D2)"]
    shown = [(bare_name(module=failure.module), failure.package, str(failure.reason)) for failure in failures]
    if [module for module, _, _ in shown] != [module for module, _ in EXPECTED_FAILURES]:
        return [f"{label}: the failures are {shown}, not of {[module for module, _ in EXPECTED_FAILURES]} in order"]
    problems: List[str] = []
    for (module, package, reason), (_, texts) in zip(shown, EXPECTED_FAILURES):
        absent = [text for text in texts if text not in reason]
        if package != PROBE_PACKAGE or absent:
            problems.append(f"{label}: {module} fails in {package!r} with {reason!r}, which lacks {absent}")
    return problems


def discovered_problems(*, label: str, discovered: Any, kept: Sequence[str]) -> List[str]:
    """How `discovered` differs from one that keeps the probe modules `kept`, in name order, and reports
    ``EXPECTED_FAILURES``."""
    missing = missing_members(value=discovered, names=DISCOVERED_FIELDS)
    if missing:
        return [f"{label}: the Discovered {discovered!r} has no {missing} (design D2)"]
    modules = [module.__name__ if isinstance(module, ModuleType) else repr(module) for module in discovered.modules]
    expected = [probe_name(module=module) for module in kept]
    problems = [] if modules == expected else [f"{label}: discovery kept {modules}, not {expected}"]
    return problems + failure_problems(label=label, failures=list(discovered.failures))


def test_discovery_imports_in_name_order_and_reports_failures(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.3 (AC-5.3, design D2), over a throwaway package whose modules record their import. ``discover`` imports the
    modules not starting with ``_`` in name order and never imports ``_private``; a module whose import raises, one
    the check refuses and one claiming the key an earlier module holds are each a ``DiscoveryFailure`` (the type and
    message of the exception; ``duplicate``) and are not kept; the check sees every imported module in name order. A
    module written after the first ``discover`` is kept by the next."""
    package = fx.load_package(monkeypatch=monkeypatch)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    root = tmp_path / PROBE_ROOT_DIRNAME
    directory = fx.throwaway_package(root=root, name=PROBE_PACKAGE, modules=PROBE_MODULES)
    package.restore_on_undo(name=PROBE_PACKAGE)
    monkeypatch.syspath_prepend(path=str(root))
    check = ProbeCheck()
    first = discovery.discover(package=PROBE_PACKAGE, check=check)
    problems = discovered_problems(label="first discover", discovered=first, kept=(MODULE_FIRST, MODULE_LAST))
    imported = list(getattr(sys.modules.get(PROBE_PACKAGE), PROBE_RECORD, ()))
    in_order = [MODULE_FIRST, MODULE_IMPORT_ERROR, MODULE_CHECK_ERROR, MODULE_DUPLICATE, MODULE_LAST]
    if imported != [probe_name(module=module) for module in in_order]:
        problems.append(f"discovery imported {imported}, not {in_order} in that order")
    checked = [MODULE_FIRST, MODULE_CHECK_ERROR, MODULE_DUPLICATE, MODULE_LAST]
    if check.checked != [probe_name(module=module) for module in checked]:
        problems.append(f"the check saw {check.checked}, not {checked} in that order")
    if probe_name(module=MODULE_PRIVATE) in sys.modules:
        problems.append(f"discovery imported {probe_name(module=MODULE_PRIVATE)}, a private module")
    fx.write_module(directory=directory, module=MODULE_LATER, source=probe_source(key=KEY_PHI))
    second = discovery.discover(package=PROBE_PACKAGE, check=ProbeCheck())
    kept = (MODULE_FIRST, MODULE_LAST, MODULE_LATER)
    problems += discovered_problems(label="second discover", discovered=second, kept=kept)
    assert not problems, LINE_FEED.join(problems)


# --- Design D7: the cadence -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TableDecision:
    """What the table of design D7 answers: due, a forge pass, and when not due the seconds left of the interval."""

    due: bool
    forge_pass: bool
    wait_seconds: Optional[float]


@dataclass(frozen=True)
class Timeline:
    """The loop's state ``next_tick`` reads: the start of the last tick and of the last forge pass, None before."""

    last_tick_started: Optional[float] = None
    last_forge_pass_started: Optional[float] = None

    def after(self, *, now: float, decision: TableDecision) -> Timeline:
        """The state after `decision` at `now`: a due tick starts then, a forge pass too when it is one."""
        if not decision.due:
            return self
        forge_pass_started = now if decision.forge_pass else self.last_forge_pass_started
        return Timeline(last_tick_started=now, last_forge_pass_started=forge_pass_started)


def table_decision(*, now: float, timeline: Timeline, exit_pending: bool) -> TableDecision:
    """Design D7's table: no tick yet or an exit pending, a forge pass at once; an interval since the last tick, due,
    and a forge pass when the forge-pass interval has passed since the last one; otherwise the rest of the interval."""
    last_tick = timeline.last_tick_started
    if last_tick is None or exit_pending:
        return TableDecision(due=True, forge_pass=True, wait_seconds=None)
    if now - last_tick >= TICK_INTERVAL:
        last_forge_pass = timeline.last_forge_pass_started
        forge_pass = last_forge_pass is None or now - last_forge_pass >= FORGE_PASS_INTERVAL
        return TableDecision(due=True, forge_pass=forge_pass, wait_seconds=None)
    return TableDecision(due=False, forge_pass=False, wait_seconds=TICK_INTERVAL - (now - last_tick))


def ask_next_tick(*, schedule: ModuleType, now: float, timeline: Timeline, exit_pending: bool) -> Any:
    """``schedule.next_tick`` at `now` for `timeline`."""
    return schedule.next_tick(
        now=now,
        last_tick_started=timeline.last_tick_started,
        last_forge_pass_started=timeline.last_forge_pass_started,
        exit_pending=exit_pending,
    )


def decision_problems(*, answer: Any, expected: TableDecision, step: str) -> List[str]:
    """How the ``TickDecision`` `answer` differs from the table: ``due``; ``forge_pass`` of a due tick; ``wait_seconds``
    of a tick not due."""
    missing = missing_members(value=answer, names=DECISION_FIELDS)
    if missing:
        return [f"{step}: the TickDecision {answer!r} has no {missing}"]
    if answer.due != expected.due:
        return [f"{step}: due is {answer.due}, the table says {expected.due}"]
    if expected.due and answer.forge_pass != expected.forge_pass:
        return [f"{step}: forge_pass is {answer.forge_pass}, the table says {expected.forge_pass}"]
    if expected.wait_seconds is not None and abs(answer.wait_seconds - expected.wait_seconds) > WAIT_TOLERANCE:
        return [f"{step}: wait_seconds is {answer.wait_seconds}, the rest of the interval is {expected.wait_seconds}"]
    return []


def timeline_problems(*, schedule: ModuleType, steps: Sequence[Tuple[int, bool]]) -> List[str]:
    """Walk `steps` (seconds to advance, an exit pending): each answer of ``next_tick`` is the table's, a tick not due
    is due once its wait has passed (one interval after the last start), and a due tick starts at once. The first
    difference ends the walk."""
    timeline = Timeline()
    now = float(START_SECONDS)
    for index, (advance, exit_pending) in enumerate(steps):
        now += advance
        expected = table_decision(now=now, timeline=timeline, exit_pending=exit_pending)
        answer = ask_next_tick(schedule=schedule, now=now, timeline=timeline, exit_pending=exit_pending)
        step = f"step {index} at {now} after {timeline}, exit pending {exit_pending}"
        problems = decision_problems(answer=answer, expected=expected, step=step)
        if not problems and expected.wait_seconds is not None:
            later = now + expected.wait_seconds
            waited = ask_next_tick(schedule=schedule, now=later, timeline=timeline, exit_pending=False)
            problems = decision_problems(
                answer=waited,
                expected=table_decision(now=later, timeline=timeline, exit_pending=False),
                step=f"{step}, asked again at {later}",
            )
        if problems:
            return problems
        timeline = timeline.after(now=now, decision=expected)
    return []


def timelines() -> st.SearchStrategy[List[Tuple[int, bool]]]:
    """Timelines of the loop: each step advances some seconds, often to an interval's edge, and may bring an exit."""
    advances = st.one_of(
        st.sampled_from(elements=BOUNDARY_ADVANCES),
        st.integers(min_value=0, max_value=2 * FORGE_PASS_INTERVAL),
    )
    step = st.tuples(advances, st.sampled_from(elements=EXIT_WEIGHTS))
    return st.lists(elements=step, min_size=1, max_size=MAX_STEPS)


def test_next_tick_follows_the_table() -> None:
    """P-2.1 and P-2.3 (AC-2.1, AC-2.3, design D7), Hypothesis over timelines: ``TICK_INTERVAL_SECONDS`` is a minute
    and ``FORGE_PASS_INTERVAL_SECONDS`` five; at every step ``next_tick`` answers the table, so the first tick and a
    tick with an exit pending are forge passes, an interval tick is one only when the forge-pass interval has passed
    since the last, and a tick is not due before an interval has passed since the last start; a tick that is not due
    waits the rest of the interval, and is due when that wait has passed."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        schedule = package.module(name=SCHEDULE_MODULE, names=SCHEDULE_NAMES)
        intervals = (schedule.TICK_INTERVAL_SECONDS, schedule.FORGE_PASS_INTERVAL_SECONDS)
        assert intervals == (TICK_INTERVAL, FORGE_PASS_INTERVAL), (
            f"the intervals are {intervals}, not a minute and five minutes (AC-2.1, AC-2.3)"
        )

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(steps=timelines())
        @hypothesis.example(steps=EVERY_MINUTE)
        @hypothesis.example(steps=EXIT_DURING_INTERVAL)
        @hypothesis.example(steps=JUST_SHORT)
        def the_table(steps: List[Tuple[int, bool]]) -> None:
            problems = timeline_problems(schedule=schedule, steps=steps)
            assert not problems, LINE_FEED.join(problems)

        the_table()


# --- Design D9: safe mode -------------------------------------------------------------------------------------------


@dataclass
class SafeModeModel:
    """The table of design D9 as a reference: each tick changes what its cell names and nothing else."""

    enter_after: int
    leave_after: int
    active: bool = False
    failing_streak: int = 0
    healthy_streak: int = 0

    def record(self, *, healthy: bool) -> None:
        if self.active:
            self.record_safe(healthy=healthy)
        else:
            self.record_normal(healthy=healthy)

    def record_normal(self, *, healthy: bool) -> None:
        """Normal: a healthy tick resets the failing streak; a failing one adds to it, and at ``enter_after`` enters
        safe mode with both streaks reset."""
        if healthy:
            self.failing_streak = 0
            return
        self.failing_streak += 1
        if self.failing_streak >= self.enter_after:
            self.reset(active=True)

    def record_safe(self, *, healthy: bool) -> None:
        """Safe: a failing tick resets the healthy streak; a healthy one adds to it, and at ``leave_after`` leaves safe
        mode with both streaks reset."""
        if not healthy:
            self.healthy_streak = 0
            return
        self.healthy_streak += 1
        if self.healthy_streak >= self.leave_after:
            self.reset(active=False)

    def reset(self, *, active: bool) -> None:
        self.active = active
        self.failing_streak = 0
        self.healthy_streak = 0

    def state(self) -> Tuple[bool, int, int]:
        return (self.active, self.failing_streak, self.healthy_streak)


def safe_mode_problems(
    *, safe_mode_module: ModuleType, enter_after: int, leave_after: int, ticks: Sequence[bool]
) -> List[str]:
    """How ``SafeMode`` differs from the reference after each of `ticks` (True healthy), and before the first; the
    first difference ends the walk."""
    actual = safe_mode_module.SafeMode(enter_after=enter_after, leave_after=leave_after)
    missing = missing_members(value=actual, names=SAFE_MODE_FIELDS)
    if missing:
        return [f"the SafeMode {actual!r} has no {missing} (design D9)"]
    model = SafeModeModel(enter_after=enter_after, leave_after=leave_after)
    for count in range(len(ticks) + 1):
        if count:
            actual.record(healthy=ticks[count - 1])
            model.record(healthy=ticks[count - 1])
        held = (actual.active, actual.failing_streak, actual.healthy_streak)
        if held != model.state():
            return [
                f"after {list(ticks[:count])} (enter_after {enter_after}, leave_after {leave_after}) SafeMode holds "
                f"(active, failing_streak, healthy_streak) {held}; the table says {model.state()}"
            ]
    return []


def test_safe_mode_agrees_with_a_reference_model() -> None:
    """P-3.1/3.3 (AC-3.1, AC-3.3, design D9), Hypothesis over thresholds and tick sequences: ``SafeMode`` starts
    normal with both streaks zero and, after every tick, holds the ``active``, ``failing_streak`` and
    ``healthy_streak`` of the reference model of D9's table."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        safe_mode_module = package.module(name=SAFE_MODE_MODULE, names=SAFE_MODE_NAMES)

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(
            enter_after=st.integers(min_value=1, max_value=MAX_THRESHOLD),
            leave_after=st.integers(min_value=1, max_value=MAX_THRESHOLD),
            ticks=st.lists(elements=st.booleans(), max_size=MAX_TICKS),
        )
        @hypothesis.example(enter_after=3, leave_after=3, ticks=[FAILING, FAILING, FAILING])
        @hypothesis.example(enter_after=3, leave_after=3, ticks=[FAILING] * 3 + [HEALTHY] * 3)
        @hypothesis.example(enter_after=3, leave_after=2, ticks=[FAILING, FAILING, HEALTHY, FAILING] + [FAILING] * 2)
        @hypothesis.example(enter_after=1, leave_after=2, ticks=[FAILING, HEALTHY, FAILING, HEALTHY, HEALTHY])
        def the_model(enter_after: int, leave_after: int, ticks: List[bool]) -> None:
            problems = safe_mode_problems(
                safe_mode_module=safe_mode_module, enter_after=enter_after, leave_after=leave_after, ticks=ticks
            )
            assert not problems, LINE_FEED.join(problems)

        the_model()


# --- Design D11: the test marker ------------------------------------------------------------------------------------


def statement_strings(*, node: ast.stmt, name: str) -> List[str]:
    """The string constant a module-level assignment `node` gives `name`, as a list of at most one."""
    targets: List[ast.expr]
    value: Optional[ast.expr]
    if isinstance(node, ast.Assign):
        targets, value = list(node.targets), node.value
    elif isinstance(node, ast.AnnAssign):
        targets, value = [node.target], node.value
    else:
        return []
    named = any(isinstance(target, ast.Name) and target.id == name for target in targets)
    if named and isinstance(value, ast.Constant) and isinstance(value.value, str):
        return [value.value]
    return []


def assigned_strings(*, path: Path, name: str) -> List[str]:
    """Every string constant a module-level statement of `path` assigns to `name`, read from its AST."""
    tree = ast.parse(source=path.read_text(encoding=TEXT_ENCODING), filename=str(path))
    return [value for node in tree.body for value in statement_strings(node=node, name=name)]


def test_marker_option_is_the_wrappers(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.5 (design D11): ``TEST_MARKER_OPTION`` is the one string each wrapper family's ``commands/_common.py``
    assigns to its own ``TEST_MARKER_OPTION``, read from the AST of ``github_api`` and ``gitlab_api``. With
    ``sys._xoptions`` holding another option only, ``marker_options()`` is empty; holding the marker too, it is
    ``("-X", TEST_MARKER_OPTION)``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    interpreter = package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES)
    marker = interpreter.TEST_MARKER_OPTION
    wrappers = {
        path.relative_to(fx.SCRIPTS_DIR).as_posix(): assigned_strings(path=path, name=NAME_TEST_MARKER_OPTION)
        for path in WRAPPER_COMMON_FILES
    }
    differing = {name: values for name, values in wrappers.items() if values != [marker]}
    assert not differing, f"the keeper's marker {marker!r} is not the one each wrapper assigns: {differing}"
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value={OTHER_XOPTION: True})
    unset = tuple(interpreter.marker_options())
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value={OTHER_XOPTION: True, marker: True})
    held = tuple(interpreter.marker_options())
    expected = ((), (INTERPRETER_OPTION_FLAG, marker))
    assert (unset, held) == expected, f"marker_options() answers {unset} without the marker and {held} with it"


# --- Design D4: the host paths --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class MkdirCall:
    """One call of the ``Path.mkdir`` double: the directory and the mode it was given."""

    path: Path
    mode: int


def record_mkdir(*, monkeypatch: pytest.MonkeyPatch, calls: List[MkdirCall]) -> None:
    """Replace ``Path.mkdir`` with a double that records each call in `calls` and makes the directory."""
    real_mkdir = Path.mkdir

    def recording_mkdir(
        self: Path, mode: int = DEFAULT_MKDIR_MODE, parents: bool = False, exist_ok: bool = False
    ) -> None:
        calls.append(MkdirCall(path=self, mode=mode))
        real_mkdir(self, mode=mode, parents=parents, exist_ok=exist_ok)

    monkeypatch.setattr(target=Path, name=ATTRIBUTE_MKDIR, value=recording_mkdir)


def record_name(*, directory: Path) -> str:
    """D4: a project record's file name, the SHA-256 hex of the path string and ``.json``."""
    hasher = hashlib.sha256()
    hasher.update(str(directory).encode(encoding=TEXT_ENCODING))
    return f"{hasher.hexdigest()}{RECORD_SUFFIX}"


def table_problems(*, host_paths: Any, hooklib: ModuleType, root: Path, project: Path) -> List[str]:
    """How `host_paths` differs from D4's table: the heartbeat is ``hooklib.fleet_heartbeat_path``'s, the lock, the
    status, the config and the condition files lie in ``fleet/host``, a project record in ``fleet/projects``."""
    missing = missing_members(value=host_paths, names=HOST_PATHS_MEMBERS)
    if missing:
        return [f"the HostPaths {host_paths!r} has no {missing} (design D4)"]
    host_dir = root / hooklib.FLEET_DIRNAME / hooklib.FLEET_HOST_DIRNAME
    expected: Dict[str, Path] = {
        "heartbeat": hooklib.fleet_heartbeat_path(host_root=root),
        "lock": host_dir / LOCK_FILENAME,
        "status": host_dir / STATUS_FILENAME,
        "config": host_dir / CONFIG_FILENAME,
        "project_record": root / hooklib.FLEET_DIRNAME / PROJECTS_DIRNAME / record_name(directory=project),
    }
    actual: Dict[str, Any] = {
        "heartbeat": host_paths.heartbeat,
        "lock": host_paths.lock,
        "status": host_paths.status,
        "config": host_paths.config,
        "project_record": host_paths.project_record(directory=project),
    }
    for name in CONDITION_NAMES:
        expected[f"condition_file({name})"] = host_dir / name
        actual[f"condition_file({name})"] = host_paths.condition_file(name=name)
    return [
        f"HostPaths {key} is {actual[key]}, not {expected[key]} (design D4)"
        for key in expected
        if actual[key] != expected[key]
    ]


def host_levels(*, root: Path, hooklib: ModuleType) -> Tuple[Path, ...]:
    """The directories D4 creates under the host root `root`, the root included."""
    fleet = root / hooklib.FLEET_DIRNAME
    return (root, fleet, fleet / hooklib.FLEET_HOST_DIRNAME, fleet / PROJECTS_DIRNAME)


def creation_problems(*, case: str, calls: Sequence[MkdirCall], expected: Collection[Path]) -> List[str]:
    """How `calls` differ from D4's creation of the missing directories `expected`: one call on each, every call with
    ``mode=0o700``, and no directory created before its parent."""
    created = [call.path for call in calls]
    problems: List[str] = []
    if sorted(created) != sorted(expected):
        problems.append(f"{case}: Path.mkdir was called on {created}, not once on each of {sorted(expected)}")
    modes = [(call.path, oct(call.mode)) for call in calls if call.mode != DIRECTORY_MODE]
    if modes:
        problems.append(f"{case}: Path.mkdir was not given mode=0o700 for {modes}")
    early = [path for index, path in enumerate(created) if path.parent in created[index + 1 :]]
    if early:
        problems.append(f"{case}: {early} were created before their parent directory")
    return problems


def directory_problems(*, paths: ModuleType, hooklib: ModuleType, tmp_path: Path) -> List[str]:
    """D4's directory creation through a ``Path.mkdir`` double: for a missing host root, each of its four levels
    once, from the root down, each ``mode=0o700``; nothing on a second run; for a root whose ``fleet/host`` exists,
    ``fleet/projects`` alone."""
    missing_root = tmp_path / MISSING_ROOT_DIRNAME
    partial_root = tmp_path / PARTIAL_ROOT_DIRNAME
    (partial_root / hooklib.FLEET_DIRNAME / hooklib.FLEET_HOST_DIRNAME).mkdir(parents=True)
    missing = paths.HostPaths(root=missing_root)
    partial = paths.HostPaths(root=partial_root)
    calls: List[MkdirCall] = []
    recorded: Dict[str, List[MkdirCall]] = {}
    with pytest.MonkeyPatch.context() as patch:
        record_mkdir(monkeypatch=patch, calls=calls)
        for case, host_paths in ((CASE_MISSING_ROOT, missing), (CASE_SECOND_RUN, missing), (CASE_PARTIAL, partial)):
            host_paths.create_directories()
            recorded[case] = list(calls)
            calls.clear()
    levels = host_levels(root=missing_root, hooklib=hooklib)
    problems = creation_problems(case=CASE_MISSING_ROOT, calls=recorded[CASE_MISSING_ROOT], expected=levels)
    problems += creation_problems(case=CASE_SECOND_RUN, calls=recorded[CASE_SECOND_RUN], expected=())
    partial_levels = host_levels(root=partial_root, hooklib=hooklib)
    problems += creation_problems(case=CASE_PARTIAL, calls=recorded[CASE_PARTIAL], expected=partial_levels[-1:])
    absent = [level for level in (*levels, *partial_levels) if not level.is_dir()]
    if absent:
        problems.append(f"after create_directories, {absent} are not directories")
    return problems


def test_host_paths_follow_hooklib(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1.3 and UB-5 (design D4, D10 step 1): ``HostPaths``' heartbeat is ``hooklib.fleet_heartbeat_path``'s; its
    lock, status, config and STOP, DRAIN and PAUSE files lie under ``hooklib.FLEET_DIRNAME`` and
    ``FLEET_HOST_DIRNAME``, and a project's record under ``fleet/projects``, named by the SHA-256 hex of the path
    string. Creating the directories calls a ``Path.mkdir`` double once per missing level, from the host root down,
    each with ``mode=0o700``, and no more. ``project_state_dir`` is ``hooklib.agent_state_dir`` of the framework root
    plus ``fleet``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=HOOKLIB_PATH_NAMES)
    root = tmp_path / HOST_ROOT_DIRNAME
    project = (tmp_path / PROJECT_DIRNAME).resolve()
    problems = table_problems(host_paths=paths.HostPaths(root=root), hooklib=hooklib, root=root, project=project)
    state_dir = paths.project_state_dir(framework_root=project)
    expected_state_dir = hooklib.agent_state_dir(directory=project) / PROJECT_STATE_DIRNAME
    if state_dir != expected_state_dir:
        problems.append(f"project_state_dir is {state_dir}, not {expected_state_dir} (design D10 step 1)")
    problems += directory_problems(paths=paths, hooklib=hooklib, tmp_path=tmp_path)
    assert not problems, LINE_FEED.join(problems)


# ====================================================================================================================
# Wave 2 (tasks.md task 2.1): the config, the registry, the host lock, the release skew, the adapters and the leg
# table, the runtime interface, the forge, liveness and the status snapshot.
# ====================================================================================================================

# --- The keeper's errors (design § Components) ----------------------------------------------------------------------
NAME_CONFIG_ERROR = "ConfigError"
NAME_HOST_LOCK_BUSY_ERROR = "HostLockBusyError"
NAME_FORGE_CALL_ERROR = "ForgeCallError"
NAME_FORGE_ANSWER_ERROR = "ForgeAnswerError"
NAME_NO_ADAPTER_ERROR = "NoAdapterError"
ATTRIBUTE_DETAILS = "details"
#: A file text that is no JSON at all.
NOT_JSON = "{not json"
#: A member the keeper does not read, beside the ones it does.
OTHER_MEMBER = "later"


def error_text(*, error: BaseException) -> str:
    """What a refusal says: its message and each of its ``details`` (``KeeperError``), one per line."""
    details = getattr(error, ATTRIBUTE_DETAILS, None) or ()
    return LINE_FEED.join([str(error), *(str(detail) for detail in details)])


def names_number(*, text: str, number: int) -> bool:
    """`text` holds `number` as a whole number, not as part of a longer one."""
    return re.search(pattern=rf"(?<![0-9]){number}(?![0-9])", string=text) is not None


def subclass_problems(*, errors: ModuleType, names: Sequence[str]) -> List[str]:
    """Each of `names` that is no ``KeeperError`` subclass (design § Components)."""
    return [
        f"{name} is no KeeperError (design § Components)"
        for name in names
        if not issubclass(getattr(errors, name), errors.KeeperError)
    ]


# --- Design D4: the host config (P-3.4) -----------------------------------------------------------------------------
CONFIG_MODULE = "config"
NAME_DEFAULT_ENTER = "DEFAULT_ENTER_AFTER_FAILING_TICKS"
NAME_DEFAULT_LEAVE = "DEFAULT_LEAVE_AFTER_HEALTHY_TICKS"
CONFIG_NAMES = ("KeeperConfig", "load_config", NAME_DEFAULT_ENTER, NAME_DEFAULT_LEAVE)
MEMBER_SAFE_MODE = "safe_mode"
FIELD_ENTER = "enter_after_failing_ticks"
FIELD_LEAVE = "leave_after_healthy_ticks"
#: The members of ``safe_mode``, which are also the fields of a ``KeeperConfig``.
CONFIG_FIELDS = (FIELD_ENTER, FIELD_LEAVE)
#: Design D4: three failing ticks enter safe mode (the report's §2), three healthy ones leave it.
DEFAULT_THRESHOLD = 3
LOADS_DIRNAME = "loads"
REFUSED_DIRNAME = "refused"
#: Each value a ``safe_mode`` member may not hold (design D4: a bool, not an int, below one), by what it is.
INVALID_THRESHOLDS: Tuple[Tuple[str, Any], ...] = (
    ("a bool", True),
    ("a string", "3"),
    ("a float", 3.0),
    ("zero", 0),
    ("negative", -2),
)


def config_text(*, value: Any) -> str:
    """A config file's text holding `value` as JSON."""
    return json.dumps(obj=value)


def threshold_config(*, member: str, value: Any) -> str:
    """A config whose ``safe_mode`` sets `member`, and only it, to `value`."""
    return config_text(value={MEMBER_SAFE_MODE: {member: value}})


def config_loads() -> Dict[str, Tuple[Optional[str], Tuple[int, int]]]:
    """Each config ``load_config`` reads: its text (None: no file) and the (enter, leave) numbers it gives."""
    defaults = (DEFAULT_THRESHOLD, DEFAULT_THRESHOLD)
    both = {OTHER_MEMBER: [1], MEMBER_SAFE_MODE: {FIELD_ENTER: 1, FIELD_LEAVE: 7, OTHER_MEMBER: True}}
    return {
        "no file": (None, defaults),
        "an empty object": (config_text(value={}), defaults),
        "an empty safe_mode": (config_text(value={MEMBER_SAFE_MODE: {}}), defaults),
        "enter alone": (threshold_config(member=FIELD_ENTER, value=5), (5, DEFAULT_THRESHOLD)),
        "leave alone": (threshold_config(member=FIELD_LEAVE, value=1), (DEFAULT_THRESHOLD, 1)),
        "both beside other members": (config_text(value=both), (1, 7)),
    }


def config_refusals() -> Dict[str, Tuple[str, Optional[str]]]:
    """Each config ``load_config`` refuses: its text and the member the refusal names (None: the file alone)."""
    refusals: Dict[str, Tuple[str, Optional[str]]] = {
        "no JSON": (NOT_JSON, None),
        "a list": (config_text(value=[MEMBER_SAFE_MODE]), None),
        "a number": (config_text(value=DEFAULT_THRESHOLD), None),
        "a safe_mode list": (config_text(value={MEMBER_SAFE_MODE: [FIELD_ENTER]}), MEMBER_SAFE_MODE),
        "a safe_mode number": (config_text(value={MEMBER_SAFE_MODE: DEFAULT_THRESHOLD}), MEMBER_SAFE_MODE),
    }
    for member in CONFIG_FIELDS:
        for label, value in INVALID_THRESHOLDS:
            refusals[f"{member} {label}"] = (threshold_config(member=member, value=value), member)
    return refusals


def config_file(*, directory: Path, text: Optional[str]) -> Path:
    """``<directory>/config.json`` holding `text`; for None, the path of a file that does not exist."""
    directory.mkdir(parents=True)
    path = directory / CONFIG_FILENAME
    if text is not None:
        path.write_text(data=text, encoding=TEXT_ENCODING)
    return path


def loaded_problems(*, case: str, config: ModuleType, path: Path, expected: Tuple[int, int]) -> List[str]:
    """How ``load_config`` of `path` differs from a ``KeeperConfig`` holding `expected` (enter, leave)."""
    try:
        loaded = config.load_config(path=path)
    except Exception as error:
        return [f"{case}: load_config raised {type(error).__name__}: {error}"]
    if not isinstance(loaded, config.KeeperConfig) or missing_members(value=loaded, names=CONFIG_FIELDS):
        return [f"{case}: load_config answered {loaded!r}, not a KeeperConfig with {CONFIG_FIELDS}"]
    numbers = (loaded.enter_after_failing_ticks, loaded.leave_after_healthy_ticks)
    return [] if numbers == expected else [f"{case}: (enter, leave) is {numbers}, not {expected} (design D4)"]


def config_refusal_problems(
    *, case: str, config: ModuleType, refusal: Type[BaseException], path: Path, member: Optional[str]
) -> List[str]:
    """How ``load_config`` of `path` differs from a `refusal` naming `path` and `member`."""
    try:
        loaded = config.load_config(path=path)
    except refusal as error:
        text = error_text(error=error)
        problems = [] if names_path(text=text, path=path) else [f"{case}: the refusal {text!r} does not name {path}"]
        if member is not None and member not in text:
            problems.append(f"{case}: the refusal {text!r} does not name the member {member}")
        return problems
    except Exception as error:
        return [f"{case}: load_config raised {type(error).__name__}: {error}, not ConfigError (design D4)"]
    return [f"{case}: load_config answered {loaded!r} for {path}, not ConfigError (design D4)"]


def test_config_defaults_and_refusals(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-3.4 (AC-3.4, design D4): both defaults are three; an absent file, an empty one and a ``safe_mode`` setting
    neither member give both defaults, a member set alone gives its value beside the other's default, and members the
    keeper does not read are left alone. A file that is no JSON object, a ``safe_mode`` that is no object, and each
    member as a bool, a string, a float, zero or below zero raise ``ConfigError`` naming the file and, below the top
    level, the member."""
    package = fx.load_package(monkeypatch=monkeypatch)
    config = package.module(name=CONFIG_MODULE, names=CONFIG_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_CONFIG_ERROR))
    problems = subclass_problems(errors=errors, names=(NAME_CONFIG_ERROR,))
    defaults = (config.DEFAULT_ENTER_AFTER_FAILING_TICKS, config.DEFAULT_LEAVE_AFTER_HEALTHY_TICKS)
    if defaults != (DEFAULT_THRESHOLD, DEFAULT_THRESHOLD):
        problems.append(f"the defaults are {defaults}, not three failing and three healthy ticks (design D4)")
    for index, (case, (text, expected)) in enumerate(config_loads().items()):
        path = config_file(directory=tmp_path / f"{LOADS_DIRNAME}-{index}", text=text)
        problems += loaded_problems(case=case, config=config, path=path, expected=expected)
    for index, (case, (text, member)) in enumerate(config_refusals().items()):
        path = config_file(directory=tmp_path / f"{REFUSED_DIRNAME}-{index}", text=text)
        problems += config_refusal_problems(
            case=case, config=config, refusal=errors.ConfigError, path=path, member=member
        )
    assert not problems, LINE_FEED.join(problems)


# --- Design D4: the project registry --------------------------------------------------------------------------------
REGISTRY_MODULE = "registry"
REGISTRY_NAMES = ("Project", "register", "projects")
RECORD_FIELD_PROJECT = "project"
PROJECT_FIELDS = ("directory", "framework_root", "available")
SKIPPED_FIELDS = ("path", "reason")
GIT_DIRNAME = ".git"
#: What a linked worktree's ``.git`` file holds.
GIT_FILE_TEXT = "gitdir: ../main/.git/worktrees/gamma\n"
REGISTER_ROOT_DIRNAME = "register-host-root"
LISTING_ROOT_DIRNAME = "listing-host-root"
CHECKOUTS_DIRNAME = "checkouts"
REGISTERED_DIRNAME = "registered"
DETOUR_DIRNAME = "detour"
PARENT_DIRNAME = ".."
LISTED_DIRNAME = "listed"
LAYOUT_GIT_DIR = "a checkout with a .git directory"
LAYOUT_GIT_FILE = "a checkout with a .git file"
LAYOUT_PLAIN = "a directory without .git"
LAYOUT_ABSENT = "no directory"
#: Each project a record names, in path order, with what its directory is.
LISTED_PROJECTS: Tuple[Tuple[str, str], ...] = (
    ("alpha", LAYOUT_GIT_DIR),
    ("beta", LAYOUT_PLAIN),
    ("delta", LAYOUT_ABSENT),
    ("gamma", LAYOUT_GIT_FILE),
)
#: Design D4: a project is available when its directory is a directory and its ``.git`` exists.
AVAILABLE_LAYOUTS = (LAYOUT_GIT_DIR, LAYOUT_GIT_FILE)
#: Each record ``projects`` lists as skipped, by file name: a relative path, a non-string, a non-object, no JSON.
SKIPPED_RECORDS: Mapping[str, str] = {
    "relative.json": json.dumps(obj={RECORD_FIELD_PROJECT: "relative/checkout"}),
    "number.json": json.dumps(obj={RECORD_FIELD_PROJECT: 7}),
    "list.json": json.dumps(obj=[RECORD_FIELD_PROJECT]),
    "garbled.json": NOT_JSON,
}


def lay_out(*, directory: Path, layout: str) -> None:
    """`directory` as `layout` names it: a checkout with a ``.git`` directory or file, a plain directory, or none."""
    if layout == LAYOUT_ABSENT:
        return
    directory.mkdir(parents=True)
    if layout == LAYOUT_GIT_DIR:
        (directory / GIT_DIRNAME).mkdir()
    elif layout == LAYOUT_GIT_FILE:
        (directory / GIT_DIRNAME).write_text(data=GIT_FILE_TEXT, encoding=TEXT_ENCODING)


def register_problems(*, registry: ModuleType, host_paths: Any, tmp_path: Path) -> List[str]:
    """D4 ``register``: a directory given through a detour is recorded once, as ``{"project": <resolved path>}`` at
    its resolved path's record; a second call leaves the record's bytes as they are and writes no other record."""
    checkout = tmp_path / CHECKOUTS_DIRNAME / REGISTERED_DIRNAME
    detour = checkout.parent / DETOUR_DIRNAME
    checkout.mkdir(parents=True)
    detour.mkdir()
    given = detour / PARENT_DIRNAME / checkout.name
    resolved = checkout.resolve()
    registry.register(paths=host_paths, directory=given)
    record = host_paths.project_record(directory=resolved)
    if not record.is_file():
        return [f"register wrote no record at {record} for {given} (design D4)"]
    content = json.loads(s=record.read_text(encoding=TEXT_ENCODING))
    expected = {RECORD_FIELD_PROJECT: str(resolved)}
    problems = [] if content == expected else [f"the record of {given} holds {content}, not {expected} (design D4)"]
    kept = json.dumps(obj={**expected, OTHER_MEMBER: True}).encode(encoding=TEXT_ENCODING)
    record.write_bytes(data=kept)
    registry.register(paths=host_paths, directory=given)
    if record.read_bytes() != kept:
        problems.append("a second register rewrote the existing record (design D4: written only when absent)")
    names = sorted(path.name for path in record.parent.iterdir())
    if names != [record.name]:
        problems.append(f"the projects directory holds {names}, not the one record {record.name}")
    return problems


def listed_problems(*, registry: ModuleType, hooklib: ModuleType, listed: Sequence[Any], tmp_path: Path) -> List[str]:
    """How the ``Project`` entries `listed` differ from ``LISTED_PROJECTS``: their directories in path order, each
    ``available`` as its layout says and each ``framework_root`` ``hooklib.framework_root``'s."""
    directories = [tmp_path / LISTED_DIRNAME / name for name, _ in LISTED_PROJECTS]
    incomplete = [project for project in listed if missing_members(value=project, names=PROJECT_FIELDS)]
    if incomplete:
        return [f"the projects {incomplete} lack one of {PROJECT_FIELDS} (design D4)"]
    shown = [Path(project.directory) for project in listed]
    if shown != directories:
        return [f"projects lists {shown}, not {directories}, sorted by path (design D4)"]
    problems = [f"{project!r} is no Project" for project in listed if not isinstance(project, registry.Project)]
    available = [project.available for project in listed]
    expected = [layout in AVAILABLE_LAYOUTS for _, layout in LISTED_PROJECTS]
    if available != expected:
        problems.append(f"available is {available} for {[layout for _, layout in LISTED_PROJECTS]}, not {expected}")
    roots = [Path(project.framework_root) for project in listed]
    expected_roots = [hooklib.framework_root(project_dir=directory) for directory in directories]
    if roots != expected_roots:
        problems.append(f"the framework roots are {roots}, not hooklib.framework_root's {expected_roots}")
    return problems


def skipped_problems(*, skipped: Sequence[Any], projects_dir: Path) -> List[str]:
    """How the skipped records differ from ``SKIPPED_RECORDS``: each record file once, each with a reason."""
    incomplete = [record for record in skipped if missing_members(value=record, names=SKIPPED_FIELDS)]
    if incomplete:
        return [f"the skipped records {incomplete} lack one of {SKIPPED_FIELDS}"]
    names = sorted(Path(record.path).name for record in skipped)
    problems = (
        [] if names == sorted(SKIPPED_RECORDS) else [f"the skipped records are {names}, not {sorted(SKIPPED_RECORDS)}"]
    )
    elsewhere = [record.path for record in skipped if Path(record.path).resolve().parent != projects_dir.resolve()]
    if elsewhere:
        problems.append(f"the skipped records {elsewhere} are not files of {projects_dir}")
    unexplained = [record.path for record in skipped if not isinstance(record.reason, str) or not record.reason]
    if unexplained:
        problems.append(f"the skipped records {unexplained} give no reason")
    return problems


def test_registry_records_and_lists_projects(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1.3 and AC-4.4 (design D4): ``register`` records a directory once, by its resolved path, and a second call
    leaves the record's bytes; ``projects`` answers the records naming an absolute path as ``Project`` entries sorted
    by path, ``available`` only for a directory holding ``.git`` (a directory or a file), ``framework_root``
    ``hooklib.framework_root``'s, and lists a relative path, a non-string, a non-object and a file that is no JSON as
    skipped records."""
    package = fx.load_package(monkeypatch=monkeypatch)
    registry = package.module(name=REGISTRY_MODULE, names=REGISTRY_NAMES)
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=("framework_root", "FLEET_DIRNAME"))
    registering = paths.HostPaths(root=tmp_path / REGISTER_ROOT_DIRNAME)
    registering.create_directories()
    problems = register_problems(registry=registry, host_paths=registering, tmp_path=tmp_path)
    listing_root = tmp_path / LISTING_ROOT_DIRNAME
    listing = paths.HostPaths(root=listing_root)
    listing.create_directories()
    projects_dir = listing_root / hooklib.FLEET_DIRNAME / PROJECTS_DIRNAME
    for name, layout in reversed(LISTED_PROJECTS):
        directory = tmp_path / LISTED_DIRNAME / name
        lay_out(directory=directory, layout=layout)
        record = json.dumps(obj={RECORD_FIELD_PROJECT: str(directory)})
        listing.project_record(directory=directory).write_text(data=record, encoding=TEXT_ENCODING)
    for name, text in SKIPPED_RECORDS.items():
        (projects_dir / name).write_text(data=text, encoding=TEXT_ENCODING)
    listed, skipped = registry.projects(paths=listing)
    problems += listed_problems(registry=registry, hooklib=hooklib, listed=list(listed), tmp_path=tmp_path)
    problems += skipped_problems(skipped=list(skipped), projects_dir=projects_dir)
    assert not problems, LINE_FEED.join(problems)


# --- Design D5: the host lock (P-1.2) -------------------------------------------------------------------------------
HOST_LOCK_MODULE = "host_lock"
HOST_LOCK_NAMES = ("HostLock",)
WORKING_DIRNAME = "cwd"


def busy_problems(*, host_lock: ModuleType, refusal: Type[BaseException], path: Path, holder: str) -> List[str]:
    """Entering a ``HostLock`` on `path` while `holder` holds it raises `refusal`; an entry that succeeds is a
    problem."""
    try:
        with host_lock.HostLock(path=path):
            return [f"a HostLock on {path} was entered while {holder} held it (design D5)"]
    except refusal:
        return []


def free_problems(*, host_lock: ModuleType, refusal: Type[BaseException], path: Path, released: str) -> List[str]:
    """Entering a ``HostLock`` on `path` succeeds once `released` let it go."""
    try:
        with host_lock.HostLock(path=path):
            return []
    except refusal:
        return [f"a HostLock on {path} was refused after {released} (design D5)"]


def test_host_lock_excludes_another_process(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-1.2 (AC-1.1, AC-1.2, design D5), with real helper processes: while a ``HostLock`` on the host lock file is
    held, another process's ``try_lock`` answers False and a second ``HostLock`` raises ``HostLockBusyError``; once it
    is released another process's answers True. While another process holds the lock, ``HostLock`` raises
    ``HostLockBusyError``; once it let go, ``HostLock`` is entered."""
    package = fx.load_package(monkeypatch=monkeypatch)
    host_lock = package.module(name=HOST_LOCK_MODULE, names=HOST_LOCK_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_HOST_LOCK_BUSY_ERROR))
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    working = tmp_path / WORKING_DIRNAME
    working.mkdir()
    monkeypatch.chdir(path=working)
    host_paths = paths.HostPaths(root=tmp_path / HOST_ROOT_DIRNAME)
    host_paths.create_directories()
    lock = host_paths.lock
    busy = errors.HostLockBusyError
    problems = subclass_problems(errors=errors, names=(NAME_HOST_LOCK_BUSY_ERROR,))
    with host_lock.HostLock(path=lock):
        if fx.lock_attempt(path=lock) is not False:
            problems.append(f"another process took the lock on {lock} while a HostLock held it (design P-1.2)")
        problems += busy_problems(host_lock=host_lock, refusal=busy, path=lock, holder="this process's HostLock")
    if fx.lock_attempt(path=lock) is not True:
        problems.append(f"another process was refused the lock on {lock} after the HostLock was left (design D5)")
    with fx.holding_lock(path=lock):
        problems += busy_problems(host_lock=host_lock, refusal=busy, path=lock, holder="another process")
    problems += free_problems(host_lock=host_lock, refusal=busy, path=lock, released="the other process")
    assert not problems, LINE_FEED.join(problems)


# --- Design D6: the release skew (P-1.4) ----------------------------------------------------------------------------
RELEASE_MODULE = "release"
NAME_COPY = "Copy"
COPY_FIELDS = ("root", "scripts_dir", "release")
NAME_RELEASE_TAG_KEY = "release_tag_key"
OWN_COPY = "own"
CANDIDATE_COPY = "candidate-{index}"
MAX_CANDIDATES = 6
#: A small tag domain, so that ties and a counter of two digits (``.10`` after ``.2``) come up often.
TAG_YEARS = (2026, 2027)
TAG_MONTHS = (11, 12)
TAG_DAYS = 3
TAG_COUNTERS = 11
#: Marker tags that are no release tag, so their copy's release is None.
UNTAGGED = ("", "main", "v2026.12", "2026.12.01")
NO_FLEET_PY_CASE = "no-fleet-py"
NO_FLEET_PY_TAG = "v2026.12.31"
#: Each copy holding ``scripts/fleet.py``: its Claude and Kiro marker tags (None: no marker) and the tag its release
#: is the key of (None: no release).
MARKER_CASES: Mapping[str, Tuple[Optional[str], Optional[str], Optional[str]]] = {
    "claude-greater": ("v2026.12.21.10", "v2026.12.21.2", "v2026.12.21.10"),
    "kiro-greater": ("v2026.11.30", "v2026.12.01", "v2026.12.01"),
    "kiro-only": (None, "v2026.12.05", "v2026.12.05"),
    "no-marker": (None, None, None),
    "no-release-tag": ("", "main", None),
}
DELEGATED_OPTION = "--delegated"
HOST_ROOT_OPTION = "--host-root"
VERB_TICK = "tick"
#: Each delegation: whether this interpreter holds the test marker, and the stub copy's exit code.
DELEGATION_CASES: Mapping[str, Tuple[bool, int]] = {"marked": (True, 37), "unmarked": (False, 0)}
#: The signals whose handlers ``delegate`` changes while it waits (design D6), where ``signal`` defines them.
DELEGATION_SIGNALS = ("SIGINT", "SIGTERM", "SIGBREAK")


def release_tag(*, year: int, month: int, day: int, counter: Optional[int]) -> str:
    """The release tag ``vYYYY.MM.DD``, with ``.N`` when `counter` is given."""
    base = f"v{year:04d}.{month:02d}.{day:02d}"
    return base if counter is None else f"{base}.{counter}"


def marker_tags() -> st.SearchStrategy[str]:
    """Marker tags: release tags of a small domain, and tags that are none."""
    tagged = st.builds(
        release_tag,
        year=st.sampled_from(elements=TAG_YEARS),
        month=st.sampled_from(elements=TAG_MONTHS),
        day=st.integers(min_value=1, max_value=TAG_DAYS),
        counter=st.one_of(st.none(), st.integers(min_value=0, max_value=TAG_COUNTERS)),
    )
    return st.one_of(tagged, st.sampled_from(elements=UNTAGGED))


def tagged_copy(*, release: ModuleType, hooklib: ModuleType, name: str, tag: str) -> Any:
    """A ``Copy`` named `name` whose release is ``hooklib.release_tag_key`` of `tag`."""
    root = Path(name)
    key = hooklib.release_tag_key(tag=tag)
    return release.Copy(root=root, scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME, release=key)


def release_rank(*, copy: Any) -> Tuple[bool, Tuple[int, ...]]:
    """How design D6 orders `copy`: by its release, None lowest."""
    return (copy.release is not None, tuple(copy.release or ()))


def highest_problems(*, own: Any, candidates: Sequence[Any], answer: Any) -> List[str]:
    """How `answer` differs from D6's choice: the highest release, None lowest, `own` on every tie with it."""
    best = max(release_rank(copy=copy) for copy in (own, *candidates))
    shown = f"own {own.release}, candidates {[candidate.release for candidate in candidates]}"
    if release_rank(copy=own) == best:
        return [] if answer is own else [f"{shown}: highest answered {answer!r}, not the own copy, which ties"]
    if not any(answer is candidate for candidate in candidates):
        return [f"{shown}: highest answered {answer!r}, none of the candidates, though one is higher"]
    if release_rank(copy=answer) != best:
        return [f"{shown}: highest answered the release {answer.release}, not the highest"]
    return []


def test_highest_copy() -> None:
    """P-1.4 and AC-1.5 (design D6), Hypothesis over tag sets: ``highest`` answers a copy of the highest release by
    ``hooklib.release_tag_key``, a copy without a release lowest, and the own copy whenever its release ties the
    highest."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        release = package.module(name=RELEASE_MODULE, names=(NAME_COPY, "highest"))
        hooklib = package.hooks_module(name=fx.HOOKLIB, names=(NAME_RELEASE_TAG_KEY,))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(
            own_tag=marker_tags(), candidate_tags=st.lists(elements=marker_tags(), max_size=MAX_CANDIDATES)
        )
        @hypothesis.example(own_tag="", candidate_tags=["", "main"])
        @hypothesis.example(own_tag="", candidate_tags=["v2026.11.01"])
        @hypothesis.example(own_tag="v2026.12.21.2", candidate_tags=["v2026.12.21.10"])
        @hypothesis.example(own_tag="v2026.12.21.10", candidate_tags=["v2026.12.21.2", "v2026.12.21.10"])
        @hypothesis.example(own_tag="v2026.12.21", candidate_tags=["v2026.12.21.0"])
        def the_order(own_tag: str, candidate_tags: List[str]) -> None:
            own = tagged_copy(release=release, hooklib=hooklib, name=OWN_COPY, tag=own_tag)
            candidates = [
                tagged_copy(release=release, hooklib=hooklib, name=CANDIDATE_COPY.format(index=index), tag=tag)
                for index, tag in enumerate(candidate_tags)
            ]
            answer = release.highest(own=own, candidates=candidates)
            problems = highest_problems(own=own, candidates=candidates, answer=answer)
            assert not problems, LINE_FEED.join(problems)

        the_order()


def marked_copy(*, root: Path, hooklib: ModuleType, tags: Tuple[Optional[str], Optional[str]]) -> Path:
    """A stub copy `root` with a Claude and a Kiro marker of the two `tags`, None leaving that marker out."""
    fx.stub_copy(root=root, exit_code=0)
    for host, tag in zip((hooklib.CLAUDE, hooklib.KIRO), tags):
        if tag is not None:
            fx.write_marker(root=root, host=host, tag=tag)
    return root


def copy_problems(*, case: str, copy: Any, root: Path, expected: Optional[Tuple[int, ...]]) -> List[str]:
    """How `copy`, ``copy_of(root=root)``, differs from the ``Copy`` of `root` with the release `expected`."""
    if copy is None or missing_members(value=copy, names=COPY_FIELDS):
        return [f"{case}: copy_of answered {copy!r}, not a Copy with {COPY_FIELDS} (design D6)"]
    problems: List[str] = []
    if Path(copy.root).resolve() != root.resolve():
        problems.append(f"{case}: the copy's root is {copy.root}, not {root}")
    scripts_dir = root / fx.COPY_SCRIPTS_DIRNAME
    if Path(copy.scripts_dir).resolve() != scripts_dir.resolve():
        problems.append(f"{case}: the copy's scripts_dir is {copy.scripts_dir}, not {scripts_dir}")
    if copy.release != expected:
        problems.append(f"{case}: the release is {copy.release}, not {expected}, the greater of the hosts' markers")
    return problems


def test_copy_of_reads_the_markers(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1.4 (design D6): ``copy_of`` answers None for a root without ``scripts/fleet.py`` even with a marker, and for
    a root holding it a ``Copy`` of that root and its ``scripts`` directory whose release is the greater
    ``hooklib.release_tag_key`` of the Claude and the Kiro marker, either one alone, and None with no marker or with
    markers holding no release tag."""
    package = fx.load_package(monkeypatch=monkeypatch)
    release = package.module(name=RELEASE_MODULE, names=(NAME_COPY, "copy_of"))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=("CLAUDE", "KIRO", NAME_RELEASE_TAG_KEY))
    bare = tmp_path / NO_FLEET_PY_CASE
    (bare / fx.COPY_SCRIPTS_DIRNAME).mkdir(parents=True)
    fx.write_marker(root=bare, host=hooklib.CLAUDE, tag=NO_FLEET_PY_TAG)
    answer = release.copy_of(root=bare)
    problems = [] if answer is None else [f"copy_of answered {answer!r} for {bare}, which holds no scripts/fleet.py"]
    for case, (claude_tag, kiro_tag, release_tag_of) in MARKER_CASES.items():
        root = marked_copy(root=tmp_path / case, hooklib=hooklib, tags=(claude_tag, kiro_tag))
        expected = None if release_tag_of is None else hooklib.release_tag_key(tag=release_tag_of)
        problems += copy_problems(case=case, copy=release.copy_of(root=root), root=root, expected=expected)
    assert not problems, LINE_FEED.join(problems)


def signal_handlers() -> Dict[str, Any]:
    """The handler of each of ``DELEGATION_SIGNALS`` that ``signal`` defines, by name."""
    return {name: signal.getsignal(getattr(signal, name)) for name in DELEGATION_SIGNALS if hasattr(signal, name)}


def delegation_problems(
    *, case: str, answer: Any, exit_code: int, root: Path, arguments: Sequence[str], marker: str, marked: bool
) -> List[str]:
    """How the one run of the stub copy `root` differs from D6's delegation: given ``--delegated`` and `arguments`
    after its own ``scripts/fleet.py``, run with the test marker exactly when `marked`, finding the host lock free, and
    its exit code `exit_code` answered."""
    calls = fx.stub_calls(root=root)
    if len(calls) != 1:
        return [f"{case}: the stub copy ran {len(calls)} times, not once: {calls}"]
    call = calls[0]
    expected = [DELEGATED_OPTION, *arguments]
    problems: List[str] = []
    if call[fx.STUB_FIELD_ARGV] != expected:
        problems.append(f"{case}: the copy got the arguments {call[fx.STUB_FIELD_ARGV]}, not {expected}")
    script = (root / fx.COPY_SCRIPTS_DIRNAME / fx.FLEET_SCRIPT).resolve()
    if Path(call[fx.STUB_FIELD_SCRIPT]).resolve() != script:
        problems.append(f"{case}: the run was {call[fx.STUB_FIELD_SCRIPT]}, not the copy's {script}")
    if (marker in call[fx.STUB_FIELD_XOPTIONS]) != marked:
        problems.append(f"{case}: the copy ran with -X options {call[fx.STUB_FIELD_XOPTIONS]}, marker set {marked}")
    if call[fx.STUB_FIELD_LOCKED] is not True:
        problems.append(
            f"{case}: the copy's own try_lock on the host lock answered {call[fx.STUB_FIELD_LOCKED]} "
            f"({call[fx.STUB_FIELD_LOCK_ERROR]}): the delegating process must hold no lock (design D6)"
        )
    if answer != exit_code:
        problems.append(f"{case}: delegate answered {answer!r}, not the copy's exit code {exit_code}")
    return problems


def test_delegate_runs_the_copy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-1.4 (AC-1.4, design D6), with a real stub copy: ``delegate`` runs the copy's ``scripts/fleet.py`` with this
    interpreter, ``-X <marker>`` exactly while this interpreter holds the test marker, then ``--delegated`` and the
    arguments; the copy finds the host lock free; ``delegate`` answers the copy's exit code and leaves the SIGINT,
    SIGTERM and SIGBREAK handlers as it found them."""
    package = fx.load_package(monkeypatch=monkeypatch)
    release = package.module(name=RELEASE_MODULE, names=(NAME_COPY, "delegate"))
    interpreter = package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES)
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    working = tmp_path / WORKING_DIRNAME
    working.mkdir()
    monkeypatch.chdir(path=working)
    host_root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = paths.HostPaths(root=host_root)
    host_paths.create_directories()
    probed = host_root.joinpath(*fx.HOST_LOCK_PARTS)
    assert host_paths.lock == probed, f"the stub copy probes {probed}, not HostPaths.lock {host_paths.lock}"
    marker = interpreter.TEST_MARKER_OPTION
    held = dict(getattr(sys, ATTRIBUTE_XOPTIONS, {}))
    others = {name: value for name, value in held.items() if name != marker}
    arguments = [HOST_ROOT_OPTION, str(host_root), VERB_TICK]
    problems: List[str] = []
    for case, (marked, exit_code) in DELEGATION_CASES.items():
        root = fx.stub_copy(root=tmp_path / case, exit_code=exit_code)
        copy = release.Copy(root=root, scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME, release=None)
        xoptions = {**others, marker: True} if marked else dict(others)
        monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value=xoptions)
        before = signal_handlers()
        answer = release.delegate(copy=copy, argv=list(arguments))
        after = signal_handlers()
        if after != before:
            problems.append(f"{case}: delegate left the signal handlers {after}, not {before} (design D6)")
        problems += delegation_problems(
            case=case, answer=answer, exit_code=exit_code, root=root, arguments=arguments, marker=marker, marked=marked
        )
    assert not problems, LINE_FEED.join(problems)


# --- Design D6: the signals while a delegation waits, no signal sent (AC-1.4, verify-iteration-01 R2) --------------
#: The members of ``release`` the double cases replace: the ``signal`` module and the ``os`` module, of which
#: ``handed_over`` reads ``name`` alone.
ATTRIBUTE_SIGNAL_MODULE = "signal"
ATTRIBUTE_OS_MODULE = "os"
OS_NAME_POSIX = "posix"
OS_NAME_WINDOWS = "nt"
NAME_SIGTERM = "SIGTERM"
#: The signals ``delegate`` ignores while it waits, where the ``signal`` module defines them (design D6).
IGNORED_WHILE_DELEGATING = ("SIGINT", "SIGBREAK")
DELEGATED_CHILD_EXIT_CODE = 41
#: Each case run with an ``fx.RecordingSignal``: whether it defines SIGBREAK, and the ``os.name`` ``release`` reads.
SIGNAL_DOUBLE_CASES: Mapping[str, Tuple[bool, str]] = {
    "posix, SIGBREAK defined": (True, OS_NAME_POSIX),
    "posix, SIGBREAK undefined": (False, OS_NAME_POSIX),
    "windows": (True, OS_NAME_WINDOWS),
}
REAL_SIGNAL_CASE = "this platform's signal module"
DELEGATION_SIGNALS_DIRNAME = "delegation-signals"


class OsNameDouble(ModuleType):
    """An ``os`` module double holding ``name`` alone, all that ``release`` reads of ``os`` (design D6)."""

    def __init__(self, *, os_name: str) -> None:
        super().__init__(name=ATTRIBUTE_OS_MODULE)
        self.name = os_name


def previous_handler(signum: int, frame: Any) -> None:
    """The handler a signal double holds for each signal before a delegation; nothing may call it."""
    raise AssertionError(f"the handler held before the delegation was called for signal {signum} (design D6)")


class DelegatedChild:
    """``subprocess.Popen`` as the signals row replaces it, so no process starts: building it records the arguments
    and answers the child itself. ``wait``, which ``delegate`` calls while it hands the run over, records the handler
    each signal of `signals` has then (``seen``) and, when ``delegate`` installed a SIGTERM handler other than the one
    held before (``before``), calls it as a signal calls it; ``send_signal`` records each signal sent on (``sent``)."""

    def __init__(self, *, signals: Any, exit_code: int, before: Mapping[int, Any]) -> None:
        self.signals = signals
        self.exit_code = exit_code
        self.before: Dict[int, Any] = dict(before)
        self.started: List[Tuple[Tuple[Any, ...], Dict[str, Any]]] = []
        self.seen: Dict[int, Any] = {}
        self.sent: List[int] = []

    def popen(self, *arguments: Any, **keywords: Any) -> DelegatedChild:
        """``Popen(...)``: the call recorded, the child answered."""
        self.started.append((arguments, keywords))
        return self

    def wait(self, timeout: Optional[float] = None) -> int:
        """``Popen.wait``: the handlers in force recorded, the SIGTERM handler ``delegate`` installed called."""
        terminate = int(self.signals.SIGTERM)
        # getsignal takes the signal number positionally (it is positional-only in the signal module).
        self.seen = {number: self.signals.getsignal(number) for number in self.before}
        handler = self.seen.get(terminate)
        if handler is not self.before.get(terminate) and callable(handler):
            handler(terminate, None)  # a signal handler is called positionally, with the signal and the frame
        return self.exit_code

    def send_signal(self, sig: int) -> None:
        """``Popen.send_signal``: the signal recorded, nothing sent."""
        self.sent.append(sig)


def defined_numbers(*, signals: Any) -> Dict[str, int]:
    """The number of each of ``DELEGATION_SIGNALS`` that `signals` defines, by name."""
    return {name: int(getattr(signals, name)) for name in DELEGATION_SIGNALS if hasattr(signals, name)}


def handled_signal_problems(*, case: str, signals: Any, child: DelegatedChild, os_name: str) -> List[str]:
    """How the handlers ``delegate`` had in force while it waited differ from design D6's: SIGINT and SIGBREAK, where
    `signals` defines them, ``SIG_IGN``; on POSIX a new SIGTERM handler that forwards SIGTERM to the child, elsewhere
    the SIGTERM handler held before and nothing forwarded."""
    numbers = defined_numbers(signals=signals)
    problems = [
        f"{case}: while delegate waited, {name} was handled by {child.seen.get(numbers[name])!r}, not SIG_IGN "
        f"(AC-1.4, design D6)"
        for name in IGNORED_WHILE_DELEGATING
        if name in numbers and child.seen.get(numbers[name]) != signals.SIG_IGN
    ]
    terminate = numbers[NAME_SIGTERM]
    installed = child.seen.get(terminate)
    forwards = os_name == OS_NAME_POSIX
    if forwards and (installed is child.before.get(terminate) or not callable(installed)):
        problems.append(f"{case}: while delegate waited on POSIX, SIGTERM was handled by {installed!r}, no forwarder")
    if not forwards and installed is not child.before.get(terminate):
        problems.append(f"{case}: delegate replaced the SIGTERM handler by {installed!r} on os.name {os_name!r}")
    expected_sent = [terminate] if forwards else []
    if child.sent != expected_sent:
        problems.append(
            f"{case}: SIGTERM, received while delegate waited, was sent on to the child as {child.sent}, not "
            f"{expected_sent} (AC-1.4, design D6: forwarded on POSIX alone)"
        )
    return problems


def delegation_signal_problems(
    *, case: str, release: ModuleType, signals: Any, os_name: str, doubled: bool, root: Path
) -> List[str]:
    """One case of the signals row: ``delegate`` run with a ``DelegatedChild`` for ``subprocess.Popen`` and, when
    `doubled`, `signals` and an ``OsNameDouble`` of `os_name` for ``release``'s ``signal`` and ``os``; how what it did
    differs from design D6, and whether every handler is back as it was once it returned."""
    numbers = defined_numbers(signals=signals)
    if doubled:
        for number in numbers.values():
            signals.handlers[number] = previous_handler
    # getsignal takes the signal number positionally (it is positional-only in the signal module).
    before = {number: signals.getsignal(number) for number in numbers.values()}
    child = DelegatedChild(signals=signals, exit_code=DELEGATED_CHILD_EXIT_CODE, before=before)
    copy = release.Copy(root=root, scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME, release=None)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=child.popen)
        if doubled:
            patch.setattr(target=release, name=ATTRIBUTE_SIGNAL_MODULE, value=signals)
            patch.setattr(target=release, name=ATTRIBUTE_OS_MODULE, value=OsNameDouble(os_name=os_name))
        answer = release.delegate(copy=copy, argv=[VERB_TICK])
    problems: List[str] = []
    if len(child.started) != 1 or answer != DELEGATED_CHILD_EXIT_CODE:
        problems.append(
            f"{case}: delegate started {len(child.started)} children and answered {answer!r}, not one child and its "
            f"exit code {DELEGATED_CHILD_EXIT_CODE}"
        )
    problems += handled_signal_problems(case=case, signals=signals, child=child, os_name=os_name)
    if doubled:
        changed = sorted({number for number, _ in signals.registered})
        ignored = [numbers[name] for name in IGNORED_WHILE_DELEGATING if name in numbers]
        expected = sorted([*ignored, *([numbers[NAME_SIGTERM]] if os_name == OS_NAME_POSIX else [])])
        if changed != expected:
            problems.append(f"{case}: delegate changed the handlers of {changed}, not of exactly {expected} (D6)")
    after = {number: signals.getsignal(number) for number in numbers.values()}
    if after != before:
        problems.append(f"{case}: delegate left the handlers {after}, not {before} as it found them (design D6)")
    return problems


def test_a_delegation_ignores_interrupts_and_forwards_sigterm(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1.4 through design D6 (verify-iteration-01 R2), with no process started and no signal sent: ``delegate``
    runs with ``subprocess.Popen`` a ``DelegatedChild``, whose ``wait`` records the handlers in force while
    ``delegate`` waits and calls the SIGTERM handler it installed as a signal calls it. With an ``fx.RecordingSignal``
    and an ``os`` double for ``release``'s ``signal`` and ``os``, on every platform: SIGINT and, where defined,
    SIGBREAK are ``SIG_IGN`` while it waits; with ``os.name`` ``posix`` SIGTERM's handler sends SIGTERM on to the child
    with ``send_signal``, with ``nt`` SIGTERM's handler is untouched and nothing is sent on; it changes no other
    handler. With this platform's own ``signal`` module the same holds for the signals it defines and its ``os.name``.
    In every case ``delegate`` answers the child's exit code and leaves each handler as it found it."""
    package = fx.load_package(monkeypatch=monkeypatch)
    release = package.module(name=RELEASE_MODULE, names=(NAME_COPY, "delegate", "handed_over", "forwarder"))
    working = tmp_path / WORKING_DIRNAME
    working.mkdir()
    monkeypatch.chdir(path=working)
    root = tmp_path / DELEGATION_SIGNALS_DIRNAME
    problems: List[str] = []
    for case, (sigbreak, os_name) in SIGNAL_DOUBLE_CASES.items():
        problems += delegation_signal_problems(
            case=case,
            release=release,
            signals=fx.RecordingSignal(sigbreak=sigbreak),
            os_name=os_name,
            doubled=True,
            root=root,
        )
    problems += delegation_signal_problems(
        case=REAL_SIGNAL_CASE, release=release, signals=signal, os_name=os.name, doubled=False, root=root
    )
    assert not problems, LINE_FEED.join(problems)


# --- Design D12: the OS adapters and the leg table (P-5.4, AC-2.2) --------------------------------------------------
ADAPTER_MODULE = "adapter"
NAME_OS_ADAPTER = "OsAdapter"
NAME_LEG_PROCESS = "LegProcess"
NAME_LEG_COMMAND = "LegCommand"
ADAPTER_NAMES = (NAME_OS_ADAPTER, NAME_LEG_PROCESS, NAME_LEG_COMMAND, "select_adapter", "check_adapter_module")
ADAPTERS_PACKAGE = f"{fx.PACKAGE}{MODULE_SEPARATOR}adapters"
POSIX_MODULE = "adapters.posix"
NULL_MODULE = "adapters.null"
NAME_ADAPTER = "ADAPTER"
NAME_PLATFORMS = "PLATFORMS"
NAME_OS_NAMES = "OS_NAMES"
NAME_ADAPTER_NAME = "NAME"
ADAPTER_MODULE_NAMES = (NAME_ADAPTER, NAME_PLATFORMS, NAME_OS_NAMES)
NULL_NAMES = (*ADAPTER_MODULE_NAMES, "NullAdapter", "NullProcess")
VERB_SPAWN = "spawn"
VERB_TERMINATE = "terminate"
POSIX_OS_NAME = "posix"
#: The modules ``select_adapter`` chooses among, in name order: each one's ``PLATFORMS`` and ``OS_NAMES``.
SELECTION_PROBE = "keeper_selection_probe"
SELECTION_MODULES: Mapping[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "probe_a_sun": (("sunos5",), (POSIX_OS_NAME,)),
    "probe_b_darwin": (("darwin", "sunos5"), (POSIX_OS_NAME, "nt")),
    "probe_c_nt": ((), ("nt",)),
}
#: Each choice: ``sys.platform``, ``os.name`` and the module chosen (None: none). A ``PLATFORMS`` match wins over an
#: earlier module's ``OS_NAMES`` match; among equal matches the first in name order wins.
SELECTION_CASES: Tuple[Tuple[str, str, Optional[str]], ...] = (
    ("sunos5", POSIX_OS_NAME, "probe_a_sun"),
    ("darwin", POSIX_OS_NAME, "probe_b_darwin"),
    ("linux", POSIX_OS_NAME, "probe_a_sun"),
    ("win32", "nt", "probe_b_darwin"),
    ("plan9", "java", None),
)
#: The shipped adapters' choice: ``sys.platform``, ``os.name`` and the module chosen (None: none until A1 #111).
SHIPPED_SELECTIONS: Tuple[Tuple[str, str, Optional[str]], ...] = (
    ("linux", POSIX_OS_NAME, POSIX_MODULE),
    ("darwin", POSIX_OS_NAME, POSIX_MODULE),
    ("win32", "nt", None),
)
ATTRIBUTE_POPEN = "Popen"
ATTRIBUTE_RUN = "run"
ATTRIBUTE_KILLPG = "killpg"
ATTRIBUTE_SIGKILL = "SIGKILL"
ATTRIBUTE_NAME_OF_FILE = "name"
ATTRIBUTE_MODE = "mode"
ATTRIBUTE_CLOSE = "close"
#: The signal number of SIGKILL on POSIX, for a platform whose ``signal`` defines none.
SIGKILL_NUMBER = 9
KEYWORD_ARGS = "args"
KEYWORD_CWD = "cwd"
KEYWORD_STDIN = "stdin"
KEYWORD_STDOUT = "stdout"
KEYWORD_STDERR = "stderr"
KEYWORD_TIMEOUT = "timeout"
KEYWORD_ENV = "env"
KEYWORD_START_NEW_SESSION = "start_new_session"
FIRST_PID = 4242
LEG_ARGV = ("probe-client", "--print", "a leg")
LEG_CWD_DIRNAME = "leg-cwd"
STREAM_FILENAME = "leg-stream.jsonl"
LEG_EXIT_CODE = 3
#: How long a ``NullProcess.wait`` that must still be blocked is given to return.
WAIT_PAUSE_SECONDS = 0.2
NULL_EXIT_CODE = 5


def adapter_double(*, adapter: ModuleType, name: str) -> Any:
    """A complete ``OsAdapter`` subclass named `name`, built from the loaded module; it starts nothing."""

    def spawn(self: Any, *, command: Any) -> Any:
        raise AssertionError(f"the double {name} was asked to spawn {command!r}")

    def terminate(self: Any, *, process: Any) -> None:
        raise AssertionError(f"the double {name} was asked to terminate {process!r}")

    return type(name, (adapter.OsAdapter,), {NAME_ADAPTER_NAME: name, VERB_SPAWN: spawn, VERB_TERMINATE: terminate})


def selection_probe(*, adapter: ModuleType, name: str, platforms: Tuple[str, ...], os_names: Tuple[str, ...]) -> Any:
    """A module of an adapters package, named `name`, whose ``ADAPTER`` is a double and which names `platforms` and
    `os_names`."""
    module = ModuleType(name=f"{SELECTION_PROBE}{MODULE_SEPARATOR}{name}")
    members = {
        NAME_ADAPTER: adapter_double(adapter=adapter, name=name),
        NAME_PLATFORMS: platforms,
        NAME_OS_NAMES: os_names,
    }
    vars(module).update(members)
    return module


def module_label(*, module: Any) -> str:
    """A module by its name, anything else as it shows."""
    return str(getattr(module, ATTRIBUTE_NAME, repr(module)))


def choice_problems(
    *, adapter: ModuleType, discovered: Any, choices: Sequence[Tuple[str, str, Any]], label: str
) -> List[str]:
    """How ``select_adapter`` over `discovered` differs from each of `choices` (platform, os name, module or None)."""
    problems: List[str] = []
    for platform, os_name, expected in choices:
        answer = adapter.select_adapter(discovered=discovered, platform=platform, os_name=os_name)
        if answer is not expected:
            problems.append(
                f"{label}: select_adapter chose {module_label(module=answer)} for ({platform!r}, {os_name!r}), "
                f"not {module_label(module=expected)} (design D12: PLATFORMS, then OS_NAMES, in name order)"
            )
    return problems


def shipped_problems(*, adapter: ModuleType, discovery: ModuleType, posix: ModuleType) -> List[str]:
    """The shipped adapters discover as ``null`` and ``posix`` with no failure, and ``posix`` is chosen by
    ``os.name`` alone."""
    discovered = discovery.discover(package=ADAPTERS_PACKAGE, check=adapter.check_adapter_module)
    names = [module_label(module=module) for module in discovered.modules]
    expected = [f"{fx.PACKAGE}{MODULE_SEPARATOR}{module}" for module in (NULL_MODULE, POSIX_MODULE)]
    problems = [] if names == expected else [f"the shipped adapters discover as {names}, not {expected}"]
    if discovered.failures:
        problems.append(f"the shipped adapters fail discovery: {list(discovered.failures)}")
    choices = [
        (platform, os_name, None if chosen is None else posix) for platform, os_name, chosen in SHIPPED_SELECTIONS
    ]
    return problems + choice_problems(adapter=adapter, discovered=discovered, choices=choices, label="shipped")


def test_adapter_selection(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-5.4 (AC-5.4, design D12): ``select_adapter`` answers the first module of ``discovered`` whose ``PLATFORMS``
    holds the platform, else the first whose ``OS_NAMES`` holds the os name, else None, and defaults to
    ``sys.platform`` and ``os.name``. The shipped ``null`` and ``posix`` adapters pass the adapter check; ``posix`` is
    chosen on every POSIX platform and nothing on Windows."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    package.module(name=NULL_MODULE, names=NULL_NAMES)
    posix = package.module(name=POSIX_MODULE, names=ADAPTER_MODULE_NAMES)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    probes = {
        name: selection_probe(adapter=adapter, name=name, platforms=platforms, os_names=os_names)
        for name, (platforms, os_names) in SELECTION_MODULES.items()
    }
    discovered = discovery.Discovered(modules=tuple(probes.values()), failures=())
    choices = [
        (platform, os_name, None if chosen is None else probes[chosen]) for platform, os_name, chosen in SELECTION_CASES
    ]
    problems = choice_problems(adapter=adapter, discovered=discovered, choices=choices, label="probes")
    nothing = discovery.Discovered(modules=(), failures=())
    problems += choice_problems(
        adapter=adapter, discovered=nothing, choices=[(sys.platform, os.name, None)], label="no adapter module"
    )
    by_default = adapter.select_adapter(discovered=discovered)
    explicit = adapter.select_adapter(discovered=discovered, platform=sys.platform, os_name=os.name)
    if by_default is not explicit:
        problems.append(
            f"select_adapter chose {by_default!r} by default, not sys.platform's and os.name's {explicit!r}"
        )
    problems += shipped_problems(adapter=adapter, discovery=discovery, posix=posix)
    assert not problems, LINE_FEED.join(problems)


@dataclass
class ProcessCall:
    """One call of a ``subprocess`` double: its positional and its keyword arguments."""

    arguments: Tuple[Any, ...]
    keywords: Dict[str, Any]

    def argv(self) -> Any:
        """The argument vector, given first or as ``args``."""
        return self.arguments[0] if self.arguments else self.keywords.get(KEYWORD_ARGS)


@dataclass
class ChildDouble:
    """What the ``Popen`` double answers: a child `pid` whose exit code is `returncode`, None while it runs."""

    pid: int
    returncode: Optional[int] = None

    def poll(self) -> Optional[int]:
        return self.returncode

    def wait(self, timeout: Optional[float] = None) -> int:
        assert self.returncode is not None, f"the double child {self.pid} was waited for while it runs"
        return self.returncode


class PopenDouble:
    """``subprocess.Popen`` replaced: records each call and answers a running ``ChildDouble`` of the next pid."""

    def __init__(self) -> None:
        self.calls: List[ProcessCall] = []
        self.children: List[ChildDouble] = []

    def __call__(self, *arguments: Any, **keywords: Any) -> ChildDouble:
        self.calls.append(ProcessCall(arguments=arguments, keywords=dict(keywords)))
        child = ChildDouble(pid=FIRST_PID + len(self.children))
        self.children.append(child)
        return child

    def close_streams(self) -> None:
        """Every standard output a call was given closed, as the test's own clean-up."""
        for call in self.calls:
            close = getattr(call.keywords.get(KEYWORD_STDOUT), ATTRIBUTE_CLOSE, None)
            if callable(close):
                close()


class KillpgDouble:
    """``os.killpg`` replaced: records each (group, signal) and raises `refusal` when one is set."""

    def __init__(self) -> None:
        self.calls: List[Tuple[Any, ...]] = []
        self.refusal: Optional[BaseException] = None

    def __call__(self, *arguments: Any, **keywords: Any) -> None:
        self.calls.append((*arguments, *keywords.values()))
        if self.refusal is not None:
            raise self.refusal


def refuse_popen(*arguments: Any, **keywords: Any) -> Any:
    """``subprocess.Popen`` for a row in which nothing may start."""
    raise AssertionError(f"a process was started: {arguments} {keywords}")


def stream_problems(*, stream: Any, path: Path) -> List[str]:
    """The standard output a leg was given is the file `path`, opened for binary writing."""
    name = getattr(stream, ATTRIBUTE_NAME_OF_FILE, None)
    if not isinstance(name, (str, PurePath)) or Path(name).resolve() != path.resolve():
        return [f"the leg's standard output is {stream!r}, not the file {path} (design D12)"]
    mode = str(getattr(stream, ATTRIBUTE_MODE, ""))
    writing = "b" in mode and ("w" in mode or "a" in mode)
    problems = [] if writing else [f"{path} is open in mode {mode!r}, not for binary writing (design D12)"]
    if not path.is_file():
        problems.append(f"{path} does not exist once the leg was spawned")
    return problems


def popen_call_problems(*, call: ProcessCall, command: Any) -> List[str]:
    """How the ``Popen`` call of a POSIX spawn differs from D12's: the argv as a list, the cwd, no standard input,
    standard error into standard output, a new session, no ``env``."""
    keywords = call.keywords
    problems: List[str] = []
    if call.argv() != list(command.argv) or not isinstance(call.argv(), list):
        problems.append(f"Popen was given {call.argv()!r}, not the list {list(command.argv)}")
    cwd = keywords.get(KEYWORD_CWD)
    if not isinstance(cwd, (str, PurePath)) or Path(cwd) != Path(command.cwd):
        problems.append(f"Popen was given the cwd {cwd!r}, not {command.cwd}")
    if keywords.get(KEYWORD_STDIN) != subprocess.DEVNULL:
        problems.append(f"Popen was given stdin {keywords.get(KEYWORD_STDIN)!r}, not subprocess.DEVNULL")
    if keywords.get(KEYWORD_STDERR) != subprocess.STDOUT:
        problems.append(f"Popen was given stderr {keywords.get(KEYWORD_STDERR)!r}, not subprocess.STDOUT")
    if keywords.get(KEYWORD_START_NEW_SESSION) is not True:
        problems.append(f"Popen was given start_new_session {keywords.get(KEYWORD_START_NEW_SESSION)!r}, not True")
    if KEYWORD_ENV in keywords:
        problems.append("Popen was given an env (design P-5.1: no env=)")
    return problems + stream_problems(stream=keywords.get(KEYWORD_STDOUT), path=Path(command.stream_path))


def leg_process_problems(*, adapter: ModuleType, process: Any, child: ChildDouble) -> List[str]:
    """The ``LegProcess`` a POSIX spawn answers carries the child's pid and answers its ``poll`` and ``wait``."""
    if not isinstance(process, adapter.LegProcess):
        return [f"spawn answered {process!r}, no LegProcess (design D12)"]
    problems = [] if process.pid == child.pid else [f"the LegProcess pid is {process.pid}, not {child.pid}"]
    if process.poll() is not None:
        problems.append(f"the LegProcess polls {process.poll()!r} while its child runs")
    child.returncode = LEG_EXIT_CODE
    if (process.poll(), process.wait()) != (LEG_EXIT_CODE, LEG_EXIT_CODE):
        problems.append(f"the LegProcess answers {process.poll()!r} and {process.wait()!r}, not {LEG_EXIT_CODE}")
    return problems


def termination_problems(*, os_adapter: Any, popen: PopenDouble, killpg: KillpgDouble, command: Any) -> List[str]:
    """``terminate`` sends SIGKILL to the leg's group only while ``poll`` answers None and absorbs a
    ``ProcessLookupError``; the first spawn's leg has exited already."""
    problems: List[str] = []
    if killpg.calls:
        problems.append(f"terminate of an exited leg called killpg {killpg.calls} (design D12: only while running)")
    running = os_adapter.spawn(command=command)
    os_adapter.terminate(process=running)
    expected = [(popen.children[-1].pid, getattr(signal, ATTRIBUTE_SIGKILL))]
    if killpg.calls != expected:
        problems.append(f"terminate of a running leg called killpg {killpg.calls}, not {expected}")
    gone = os_adapter.spawn(command=command)
    killpg.refusal = ProcessLookupError(f"no process group {popen.children[-1].pid}")
    try:
        os_adapter.terminate(process=gone)
    except ProcessLookupError as error:
        problems.append(f"terminate let {error!r} through (design D12: the group is gone)")
    if len(killpg.calls) != len(expected) + 1:
        problems.append(f"terminate of a leg whose group is gone called killpg {killpg.calls[len(expected) :]}")
    return problems


def test_posix_adapter_starts_a_group_and_kills_it(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.4 (AC-5.4, design D12), with ``Popen`` and ``killpg`` doubles on every platform: ``posix`` names no platform
    and the os name ``posix``; ``spawn`` calls ``Popen`` with the argv as a list, the cwd, ``stdin=DEVNULL``, standard
    output into the stream file opened for binary writing, ``stderr=STDOUT`` and ``start_new_session=True``, and
    answers a ``LegProcess`` of the child; ``terminate`` sends SIGKILL to the group only while ``poll`` answers None,
    and absorbs a ``ProcessLookupError``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    posix = package.module(name=POSIX_MODULE, names=ADAPTER_MODULE_NAMES)
    popen = PopenDouble()
    killpg = KillpgDouble()
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=popen)
    monkeypatch.setattr(target=os, name=ATTRIBUTE_KILLPG, value=killpg, raising=False)
    sigkill = getattr(signal, ATTRIBUTE_SIGKILL, SIGKILL_NUMBER)
    monkeypatch.setattr(target=signal, name=ATTRIBUTE_SIGKILL, value=sigkill, raising=False)
    problems: List[str] = []
    if (posix.PLATFORMS, posix.OS_NAMES) != ((), (POSIX_OS_NAME,)):
        problems.append(f"posix names {posix.PLATFORMS} and {posix.OS_NAMES}, not () and ('posix',) (design D12)")
    if not issubclass(posix.ADAPTER, adapter.OsAdapter):
        problems.append(f"posix.ADAPTER {posix.ADAPTER!r} is no OsAdapter")
    cwd = tmp_path / LEG_CWD_DIRNAME
    cwd.mkdir()
    command = adapter.LegCommand(argv=LEG_ARGV, cwd=cwd, stream_path=tmp_path / STREAM_FILENAME)
    os_adapter = posix.ADAPTER()
    try:
        process = os_adapter.spawn(command=command)
        if len(popen.calls) != 1:
            problems.append(f"spawn called Popen {len(popen.calls)} times, not once")
        else:
            problems += popen_call_problems(call=popen.calls[0], command=command)
            problems += leg_process_problems(adapter=adapter, process=process, child=popen.children[0])
        os_adapter.terminate(process=process)
        problems += termination_problems(os_adapter=os_adapter, popen=popen, killpg=killpg, command=command)
    finally:
        popen.close_streams()
    assert not problems, LINE_FEED.join(problems)


def null_calls_problems(*, calls: Sequence[Any], expected: Sequence[Tuple[str, Any]]) -> List[str]:
    """``NullAdapter.calls`` holds `expected` in order: each verb, and each command or process itself."""
    pairs = [tuple(call) for call in calls]
    matches = len(pairs) == len(expected) and all(
        len(pair) == 2 and pair[0] == verb and pair[1] is subject for pair, (verb, subject) in zip(pairs, expected)
    )
    return [] if matches else [f"NullAdapter.calls is {pairs}, not {list(expected)} in order (design D12)"]


def null_process_problems(*, adapter: ModuleType, null: ModuleType, processes: Sequence[Any]) -> List[str]:
    """Each spawn answered a distinct running ``NullProcess``, a ``LegProcess`` with an ``int`` pid."""
    problems = [
        f"spawn answered {process!r}, no running NullProcess with an int pid"
        for process in processes
        if not (isinstance(process, null.NullProcess) and isinstance(process, adapter.LegProcess))
        or not isinstance(process.pid, int)
        or process.poll() is not None
    ]
    if len({id(process) for process in processes}) != len(processes):
        problems.append("two spawns answered the same NullProcess")
    return problems


def null_wait_problems(*, process: Any) -> List[str]:
    """``wait`` of a ``NullProcess`` blocks until ``complete(exit_code=...)``, then answers that code, as ``poll``
    does."""
    results: List[Any] = []
    waiter = threading.Thread(target=lambda: results.append(process.wait()), daemon=True)
    waiter.start()
    waiter.join(timeout=WAIT_PAUSE_SECONDS)
    problems = [] if waiter.is_alive() else [f"NullProcess.wait returned {results} before complete"]
    process.complete(exit_code=NULL_EXIT_CODE)
    waiter.join(timeout=fx.CHILD_TIMEOUT_SECONDS)
    if waiter.is_alive() or results != [NULL_EXIT_CODE]:
        problems.append(f"after complete, NullProcess.wait answered {results}, not [{NULL_EXIT_CODE}]")
    if process.poll() != NULL_EXIT_CODE:
        problems.append(f"after complete, NullProcess.poll answers {process.poll()!r}, not {NULL_EXIT_CODE}")
    return problems


def test_null_adapter_starts_nothing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.4 (AC-5.4, design D12): ``null`` names no platform and no os name; ``NullAdapter`` starts no process,
    records each ``spawn`` and ``terminate`` in order and answers a running ``NullProcess`` per spawn, whose ``wait``
    ``complete(exit_code=...)`` ends."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    null = package.module(name=NULL_MODULE, names=NULL_NAMES)
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=refuse_popen)
    problems: List[str] = []
    if (null.PLATFORMS, null.OS_NAMES) != ((), ()):
        problems.append(f"null names {null.PLATFORMS} and {null.OS_NAMES}, not () and () (design D12)")
    if null.ADAPTER is not null.NullAdapter or not issubclass(null.NullAdapter, adapter.OsAdapter):
        problems.append(f"null.ADAPTER is {null.ADAPTER!r}, not NullAdapter, an OsAdapter")
    first_command = adapter.LegCommand(argv=LEG_ARGV, cwd=tmp_path, stream_path=tmp_path / STREAM_FILENAME)
    second_command = adapter.LegCommand(argv=LEG_ARGV[:1], cwd=tmp_path, stream_path=tmp_path / STREAM_FILENAME)
    null_adapter = null.NullAdapter()
    first = null_adapter.spawn(command=first_command)
    second = null_adapter.spawn(command=second_command)
    problems += null_process_problems(adapter=adapter, null=null, processes=(first, second))
    null_adapter.terminate(process=first)
    third = null_adapter.spawn(command=first_command)
    null_adapter.terminate(process=third)
    expected = [
        (VERB_SPAWN, first_command),
        (VERB_SPAWN, second_command),
        (VERB_TERMINATE, first),
        (VERB_SPAWN, first_command),
        (VERB_TERMINATE, third),
    ]
    problems += null_calls_problems(calls=list(null_adapter.calls), expected=expected)
    problems += null_wait_problems(process=second)
    assert not problems, LINE_FEED.join(problems)


LEGS_MODULE = "legs"
LEGS_NAMES = ("LegTable", "LegExit")
NAME_HEARTBEAT_FORMAT = "HEARTBEAT_FORMAT"
LEG_EXIT_FIELDS = ("session_id", "project", "exit_code", "ended_at")
RUNNING_FIELDS = ("session_id", "project")
FIRST_SESSION = "leg-session-1"
SECOND_SESSION = "leg-session-2"
FIRST_LEG_EXIT = 7
KILLED_LEG_EXIT = -9
#: A stamp is whole seconds, so the window it must lie in is widened by one each way.
STAMP_SLACK_SECONDS = 1


class ExitRecorder:
    """The ``on_exit`` of a ``LegTable``: records each ``LegExit`` given, positionally or by name."""

    def __init__(self) -> None:
        self.exits: List[Any] = []
        self.condition = threading.Condition()

    def __call__(self, *arguments: Any, **keywords: Any) -> None:
        with self.condition:
            self.exits.extend([*arguments, *keywords.values()])
            self.condition.notify_all()

    def wait_for(self, *, count: int) -> bool:
        """Whether `count` exits arrived within the bound."""
        with self.condition:
            return self.condition.wait_for(predicate=lambda: len(self.exits) >= count, timeout=fx.CHILD_TIMEOUT_SECONDS)


def running_problems(*, table: Any, expected: Sequence[Tuple[str, Path]], label: str) -> List[str]:
    """``running()`` lists exactly `expected`, each (session id, project)."""
    entries = list(table.running())
    incomplete = [entry for entry in entries if missing_members(value=entry, names=RUNNING_FIELDS)]
    if incomplete:
        return [f"{label}: the running entries {incomplete} lack one of {RUNNING_FIELDS} (design D12)"]
    shown = [(entry.session_id, Path(entry.project)) for entry in entries]
    return [] if shown == list(expected) else [f"{label}: running() lists {shown}, not {list(expected)}"]


def stamp_problems(*, stamp: Any, stamp_format: str, began: float, ended: float) -> List[str]:
    """`stamp` is a `stamp_format` stamp, read as UTC, between `began` and `ended`."""
    try:
        moment = datetime.strptime(str(stamp), stamp_format).replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return [f"ended_at {stamp!r} is no {stamp_format} stamp"]
    if not isinstance(stamp, str) or not began - STAMP_SLACK_SECONDS <= moment <= ended + STAMP_SLACK_SECONDS:
        return [f"ended_at {stamp!r} is not a stamp of the leg's exit, between {began} and {ended}"]
    return []


def exit_problems(
    *, legs: ModuleType, leg_exit: Any, expected: Tuple[str, Path, int], stamp_format: str, window: Tuple[float, float]
) -> List[str]:
    """`leg_exit` is the ``LegExit`` of `expected` (session id, project, exit code), stamped within `window`."""
    if not isinstance(leg_exit, legs.LegExit) or missing_members(value=leg_exit, names=LEG_EXIT_FIELDS):
        return [f"on_exit was given {leg_exit!r}, not a LegExit with {LEG_EXIT_FIELDS} (design D12)"]
    shown = (leg_exit.session_id, Path(leg_exit.project), leg_exit.exit_code)
    problems = [] if shown == expected else [f"the LegExit holds {shown}, not {expected}"]
    began, ended = window
    return problems + stamp_problems(stamp=leg_exit.ended_at, stamp_format=stamp_format, began=began, ended=ended)


def no_adapter_problems(*, legs: ModuleType, refusal: Type[BaseException], command: Any, project: Path) -> List[str]:
    """With no adapter, ``start`` raises ``NoAdapterError`` and lists nothing running."""
    recorder = ExitRecorder()
    table = legs.LegTable(adapter=None, on_exit=recorder)
    try:
        table.start(session_id=FIRST_SESSION, project=project, command=command)
    except refusal:
        return running_problems(table=table, expected=(), label="no adapter")
    return ["a LegTable with no adapter started a leg (design D12: NoAdapterError)"]


def test_leg_table_reports_each_exit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-2.2 (design D12), over ``NullAdapter``: ``start`` spawns through the adapter and lists the leg in
    ``running()``; a completed ``NullProcess`` leaves ``running()`` and reaches ``on_exit`` as ``LegExit(session_id,
    project, exit_code, ended_at)``, ``ended_at`` a ``hooklib.HEARTBEAT_FORMAT`` stamp of the exit; ``terminate``
    goes through the adapter with the leg's process; with no adapter ``start`` raises ``NoAdapterError``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    null = package.module(name=NULL_MODULE, names=NULL_NAMES)
    legs = package.module(name=LEGS_MODULE, names=LEGS_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_NO_ADAPTER_ERROR))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=(NAME_HEARTBEAT_FORMAT,))
    stamp_format = hooklib.HEARTBEAT_FORMAT
    project = tmp_path / PROJECT_DIRNAME
    command = adapter.LegCommand(argv=LEG_ARGV, cwd=project, stream_path=tmp_path / STREAM_FILENAME)
    null_adapter = null.NullAdapter()
    recorder = ExitRecorder()
    table = legs.LegTable(adapter=null_adapter, on_exit=recorder)
    began = time.time()
    first = table.start(session_id=FIRST_SESSION, project=project, command=command)
    problems = subclass_problems(errors=errors, names=(NAME_NO_ADAPTER_ERROR,))
    problems += null_calls_problems(calls=list(null_adapter.calls), expected=[(VERB_SPAWN, command)])
    problems += running_problems(table=table, expected=[(FIRST_SESSION, project)], label="started")
    first.complete(exit_code=FIRST_LEG_EXIT)
    arrived = recorder.wait_for(count=1)
    window = (began, time.time())
    if not arrived:
        problems.append("on_exit was not called within the bound after the first leg completed")
    else:
        problems += running_problems(table=table, expected=(), label="exited")
        problems += exit_problems(
            legs=legs,
            leg_exit=recorder.exits[0],
            expected=(FIRST_SESSION, project, FIRST_LEG_EXIT),
            stamp_format=stamp_format,
            window=window,
        )
    second = table.start(session_id=SECOND_SESSION, project=project, command=command)
    table.terminate(session_id=SECOND_SESSION)
    calls = list(null_adapter.calls)
    if not calls or tuple(calls[-1])[0] != VERB_TERMINATE or tuple(calls[-1])[1] is not second:
        problems.append(f"terminate made the adapter calls {calls}, ending without ('terminate', the second leg)")
    second.complete(exit_code=KILLED_LEG_EXIT)
    if not recorder.wait_for(count=2) or len(recorder.exits) != 2:
        problems.append(f"on_exit got {recorder.exits}, not one exit per leg")
    problems += no_adapter_problems(legs=legs, refusal=errors.NoAdapterError, command=command, project=project)
    assert not problems, LINE_FEED.join(problems)


# --- Design D13: the WorkerRuntime interface (P-5.6) ----------------------------------------------------------------
RUNTIME_MODULE = "runtime"
RUNTIME_NAMES = ("WorkerRuntime", "LegResult", "check_runtime_module")
RUNTIME_METHODS = ("start_command", "resume_command", "read_result", "hooks_live")
NAME_CLIENT = "CLIENT"
PROBE_CLIENT = "probe-client"
#: The doubles' class names, which name no method, so a ``TypeError`` naming one names the missing method.
COMPLETE_RUNTIME = "CompleteRuntime"
INCOMPLETE_RUNTIME = "IncompleteRuntime"
LEG_RESULT_VALUES: Mapping[str, Any] = {
    "error_category": "rate-limit",
    "usage": {"input_tokens": 3, "output_tokens": 5},
    "model": "probe-model",
    "client_version": "1.0.0",
}


def runtime_double(*, runtime: ModuleType, lacking: Optional[str]) -> Any:
    """A ``WorkerRuntime`` subclass built from the loaded module, defining every D13 method but `lacking`."""

    def answer(self: Any, **arguments: Any) -> Any:
        return None

    namespace: Dict[str, Any] = {NAME_CLIENT: PROBE_CLIENT}
    namespace.update({method: answer for method in RUNTIME_METHODS if method != lacking})
    name = COMPLETE_RUNTIME if lacking is None else INCOMPLETE_RUNTIME
    return type(name, (runtime.WorkerRuntime,), namespace)


def test_runtime_requires_every_method(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-5.6 (AC-5.6, design D13): a ``WorkerRuntime`` defining every D13 method is built with no argument; one lacking
    any of them raises a ``TypeError`` naming the method; ``LegResult`` carries ``error_category``, ``usage``,
    ``model`` and ``client_version``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    runtime = package.module(name=RUNTIME_MODULE, names=RUNTIME_NAMES)
    problems: List[str] = []
    try:
        runtime_double(runtime=runtime, lacking=None)()
    except TypeError as error:
        problems.append(f"a WorkerRuntime defining every method could not be built: {error}")
    for method in RUNTIME_METHODS:
        try:
            built = runtime_double(runtime=runtime, lacking=method)()
        except TypeError as error:
            if method not in str(error):
                problems.append(f"the TypeError for a runtime lacking {method} does not name it: {error}")
        else:
            problems.append(f"a WorkerRuntime lacking {method} was built: {built!r} (design P-5.6)")
    result = runtime.LegResult(**LEG_RESULT_VALUES)
    shown = {name: getattr(result, name, None) for name in LEG_RESULT_VALUES}
    if shown != dict(LEG_RESULT_VALUES):
        problems.append(f"LegResult holds {shown}, not {dict(LEG_RESULT_VALUES)}")
    assert not problems, LINE_FEED.join(problems)


# --- Design D11: the forge client (P-5.5, AC-4.2, AC-4.4) -----------------------------------------------------------
FORGE_MODULE = "forge"
FORGE_NAMES = ("ForgeClient", "IssueRecord", "select_forge", "check_forge_module")
GITHUB_MODULE = "forges.github"
NAME_FORGE = "FORGE"
NAME_WRAPPER = "WRAPPER"
NAME_FORGE_CLIENT = "FORGE_CLIENT"
GITHUB_NAMES = (NAME_FORGE, NAME_WRAPPER, NAME_FORGE_CLIENT)
FORGES_PACKAGE = f"{fx.PACKAGE}{MODULE_SEPARATOR}forges"
GITHUB_FORGE = "github"
GITHUB_WRAPPER = "github_wrapper.py"
GITLAB_WRAPPER = "gitlab_wrapper.py"
ISSUE_LIST_ARGUMENTS = ("issue", "list", "--state", "open")
FORGE_TIMEOUT = 12.5
REFUSED_EXIT = 77
REFUSED_STDERR = "the wrapper refused the origin"
ANSWER_NUMBER = "number"
ANSWER_LABELS = "labels"
ANSWER_ASSIGNEES = "assignees"
ANSWER_UPDATED_AT = "updated_at"
ANSWER_TITLE = "title"
ANSWER_BODY = "body"
LABEL_NAME = "name"
LABEL_COLOR = "color"
ASSIGNEE_LOGIN = "login"
ASSIGNEE_ID = "id"
ISSUE_RECORD_FIELDS = (ANSWER_NUMBER, ANSWER_LABELS, ANSWER_ASSIGNEES, ANSWER_UPDATED_AT)
#: What the GitHub REST API answers beyond what the cache keeps (AC-4.3), and an issue with none of it.
ISSUE_ANSWER: List[Dict[str, Any]] = [
    {
        ANSWER_NUMBER: 12,
        ANSWER_TITLE: "a title the cache never holds",
        ANSWER_BODY: "a body the cache never holds",
        ANSWER_LABELS: [{LABEL_NAME: "zeta", LABEL_COLOR: "ffffff"}, {LABEL_NAME: "alpha"}],
        ANSWER_ASSIGNEES: [{ASSIGNEE_LOGIN: "octocat", ASSIGNEE_ID: 1}, {ASSIGNEE_LOGIN: "hubot"}],
        ANSWER_UPDATED_AT: "2026-12-30T10:00:00Z",
    },
    {ANSWER_NUMBER: 7, ANSWER_LABELS: [], ANSWER_ASSIGNEES: [], ANSWER_UPDATED_AT: "2026-12-29T09:00:00Z"},
]
MARKER_CASES_OF_RUN: Mapping[str, bool] = {"marked": True, "unmarked": False}
#: Hypothesis: the strings an answer holds start with this, so a refusal that quotes one is caught.
SECRET_PREFIX = "secret-"  # pragma: allowlist secret
SECRET_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
MAX_ENTRIES = 5
MAX_NAMES = 3
MAX_ISSUE_NUMBER = 10**6

IssueSummary = Tuple[int, Tuple[str, ...], Tuple[str, ...], str]


class RunDouble:
    """``subprocess.run`` replaced: records each call and answers ``stdout``, ``stderr`` and ``returncode``, or raises
    ``failure``."""

    def __init__(self) -> None:
        self.calls: List[ProcessCall] = []
        self.stdout = ""
        self.stderr = ""
        self.returncode = 0
        self.failure: Optional[BaseException] = None

    def reset(
        self, *, stdout: str, returncode: int = 0, stderr: str = "", failure: Optional[BaseException] = None
    ) -> None:
        """No call recorded, and the next answer set."""
        self.calls = []
        self.stdout = stdout
        self.returncode = returncode
        self.stderr = stderr
        self.failure = failure

    def __call__(self, *arguments: Any, **keywords: Any) -> subprocess.CompletedProcess[str]:
        call = ProcessCall(arguments=arguments, keywords=dict(keywords))
        self.calls.append(call)
        if self.failure is not None:
            raise self.failure
        return subprocess.CompletedProcess(
            args=call.argv(), returncode=self.returncode, stdout=self.stdout, stderr=self.stderr
        )


def answer_summary(*, entry: Mapping[str, Any]) -> IssueSummary:
    """What the cache keeps of one answer entry: the number, the label names, the assignee logins, the update time."""
    labels = tuple(sorted(label[LABEL_NAME] for label in entry[ANSWER_LABELS]))
    assignees = tuple(sorted(assignee[ASSIGNEE_LOGIN] for assignee in entry[ANSWER_ASSIGNEES]))
    return (entry[ANSWER_NUMBER], labels, assignees, entry[ANSWER_UPDATED_AT])


def record_summary(*, record: Any) -> IssueSummary:
    """The same of one ``IssueRecord``, its names in sorted order."""
    return (record.number, tuple(sorted(record.labels)), tuple(sorted(record.assignees)), record.updated_at)


def records_problems(*, case: str, forge: ModuleType, records: Any, expected: Sequence[IssueSummary]) -> List[str]:
    """`records` is a tuple of frozen ``IssueRecord`` holding exactly `expected` and no title or body (AC-4.3)."""
    if not isinstance(records, tuple) or not all(isinstance(record, forge.IssueRecord) for record in records):
        return [f"{case}: open_issues answered {records!r}, not a tuple of IssueRecord (design D11)"]
    incomplete = [record for record in records if missing_members(value=record, names=ISSUE_RECORD_FIELDS)]
    if incomplete:
        return [f"{case}: the records {incomplete} lack one of {ISSUE_RECORD_FIELDS}"]
    summaries = sorted(record_summary(record=record) for record in records)
    problems = [] if summaries == sorted(expected) else [f"{case}: the records are {summaries}, not {sorted(expected)}"]
    kept = [record for record in records if hasattr(record, ANSWER_TITLE) or hasattr(record, ANSWER_BODY)]
    if kept:
        problems.append(f"{case}: the records {kept} keep a title or a body (AC-4.3)")
    for record in records[:1]:
        try:
            setattr(record, ANSWER_NUMBER, 0)
        except AttributeError:
            continue
        problems.append(f"{case}: an IssueRecord's number was set: it is not frozen (design D11)")
    return problems


def run_call_problems(*, case: str, run: RunDouble, expected: List[str], project: Path) -> List[str]:
    """The one ``subprocess.run`` call is D11's: exactly the list `expected`, the project as cwd, no standard input,
    the timeout given, no ``env``."""
    if len(run.calls) != 1:
        return [f"{case}: open_issues called subprocess.run {len(run.calls)} times, not once"]
    call = run.calls[0]
    problems = [] if call.argv() == expected else [f"{case}: the wrapper ran as {call.argv()!r}, not {expected}"]
    cwd = call.keywords.get(KEYWORD_CWD)
    if not isinstance(cwd, (str, PurePath)) or Path(cwd) != project:
        problems.append(f"{case}: the wrapper ran in {cwd!r}, not the project {project}")
    if call.keywords.get(KEYWORD_STDIN) != subprocess.DEVNULL:
        problems.append(f"{case}: the wrapper got stdin {call.keywords.get(KEYWORD_STDIN)!r}, not subprocess.DEVNULL")
    if call.keywords.get(KEYWORD_TIMEOUT) != FORGE_TIMEOUT:
        problems.append(f"{case}: the wrapper got the timeout {call.keywords.get(KEYWORD_TIMEOUT)!r}")
    if KEYWORD_ENV in call.keywords:
        problems.append(f"{case}: the wrapper was given an env (design D11: no env=)")
    return problems


def timeout_problems(*, client: Any, run: RunDouble, refusal: Type[BaseException], project: Path) -> List[str]:
    """A wrapper run that overruns its timeout raises ``ForgeCallError``."""
    expired = subprocess.TimeoutExpired(cmd=[GITHUB_WRAPPER], timeout=FORGE_TIMEOUT)
    run.reset(stdout="", failure=expired)
    try:
        answer = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
    except refusal:
        return []
    except Exception as error:
        return [f"a timed-out wrapper raised {type(error).__name__}: {error}, not ForgeCallError (design D11)"]
    return [f"a timed-out wrapper answered {answer!r}, not ForgeCallError (design D11)"]


def refused_problems(*, client: Any, run: RunDouble, refusal: Type[BaseException], project: Path) -> List[str]:
    """A wrapper exiting non-zero raises ``ForgeCallError`` carrying its exit code and standard error, even when its
    standard output is a valid answer."""
    run.reset(stdout=json.dumps(obj=ISSUE_ANSWER), returncode=REFUSED_EXIT, stderr=REFUSED_STDERR)
    try:
        answer = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
    except refusal as error:
        text = error_text(error=error)
        if names_number(text=text, number=REFUSED_EXIT) and REFUSED_STDERR in text:
            return []
        return [f"the refusal {text!r} lacks the exit code {REFUSED_EXIT} or the standard error {REFUSED_STDERR!r}"]
    except Exception as error:
        return [f"a wrapper exiting {REFUSED_EXIT} raised {type(error).__name__}: {error}, not ForgeCallError"]
    return [f"a wrapper exiting {REFUSED_EXIT} answered {answer!r}, not ForgeCallError (design D11)"]


def github_module_problems(*, forge: ModuleType, github: ModuleType) -> List[str]:
    """``forges.github`` names the GitHub forge and wrapper and a ``ForgeClient`` of that forge."""
    problems = (
        []
        if (github.FORGE, github.WRAPPER) == (GITHUB_FORGE, GITHUB_WRAPPER)
        else [
            f"forges.github names {github.FORGE!r} and {github.WRAPPER!r}, not {GITHUB_FORGE!r} and {GITHUB_WRAPPER!r}"
        ]
    )
    client_class = github.FORGE_CLIENT
    if not isinstance(client_class, type) or not issubclass(client_class, forge.ForgeClient):
        return problems + [f"forges.github.FORGE_CLIENT {client_class!r} is no ForgeClient (design D11)"]
    if getattr(client_class, NAME_FORGE, None) != GITHUB_FORGE:
        problems.append(f"FORGE_CLIENT.FORGE is {getattr(client_class, NAME_FORGE, None)!r}, not {GITHUB_FORGE!r}")
    return problems


def test_github_client_runs_the_project_wrapper(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.5 (AC-4.2, AC-5.5, design D11), with a ``subprocess.run`` double: ``open_issues`` runs the wrapper once as
    exactly ``[sys.executable, *marker_options(), <wrapper>, "issue", "list", "--state", "open"]``, the marker exactly
    while this interpreter holds it, in the project directory, with ``stdin=DEVNULL``, the timeout given and no
    ``env``, and answers a tuple of frozen ``IssueRecord`` holding each issue's number, label names, assignee logins
    and update time; a ``TimeoutExpired`` and a non-zero exit raise ``ForgeCallError``, the latter with the exit code
    and standard error."""
    package = fx.load_package(monkeypatch=monkeypatch)
    forge = package.module(name=FORGE_MODULE, names=FORGE_NAMES)
    github = package.module(name=GITHUB_MODULE, names=GITHUB_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_FORGE_CALL_ERROR))
    interpreter = package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES)
    problems = subclass_problems(errors=errors, names=(NAME_FORGE_CALL_ERROR,))
    problems += github_module_problems(forge=forge, github=github)
    project = tmp_path / PROJECT_DIRNAME
    project.mkdir()
    wrapper = project / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER
    run = RunDouble()
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=run)
    client = github.FORGE_CLIENT(wrapper=wrapper)
    marker = interpreter.TEST_MARKER_OPTION
    others = {name: value for name, value in dict(getattr(sys, ATTRIBUTE_XOPTIONS, {})).items() if name != marker}
    expected_records = [answer_summary(entry=entry) for entry in ISSUE_ANSWER]
    for case, marked in MARKER_CASES_OF_RUN.items():
        xoptions = {**others, marker: True} if marked else dict(others)
        monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value=xoptions)
        run.reset(stdout=json.dumps(obj=ISSUE_ANSWER))
        records = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
        options = [INTERPRETER_OPTION_FLAG, marker] if marked else []
        expected = [sys.executable, *options, str(wrapper), *ISSUE_LIST_ARGUMENTS]
        problems += run_call_problems(case=case, run=run, expected=expected, project=project)
        problems += records_problems(case=case, forge=forge, records=records, expected=expected_records)
    problems += timeout_problems(client=client, run=run, refusal=errors.ForgeCallError, project=project)
    problems += refused_problems(client=client, run=run, refusal=errors.ForgeCallError, project=project)
    assert not problems, LINE_FEED.join(problems)


@dataclass(frozen=True)
class AnswerCase:
    """One wrapper answer: its standard output, the summaries it parses to (None: refused), the entry index and the
    field a refusal must name (None: none to name) and every string value of the answer, which it must not name."""

    stdout: str
    expected: Optional[Tuple[IssueSummary, ...]]
    index: Optional[int]
    field: Optional[str]
    values: Tuple[str, ...]


def secret_values(*, value: Any) -> List[str]:
    """Every string of `value` that starts with ``SECRET_PREFIX``, its keys included."""
    if isinstance(value, str):
        return [value] if value.startswith(SECRET_PREFIX) else []
    if isinstance(value, dict):
        return [text for key, item in value.items() for text in secret_values(value=key) + secret_values(value=item)]
    if isinstance(value, list):
        return [text for item in value for text in secret_values(value=item)]
    return []


def valid_case(*, entries: Sequence[Mapping[str, Any]]) -> AnswerCase:
    """The answer of `entries`, all valid: it parses to their summaries."""
    summaries = tuple(sorted(answer_summary(entry=entry) for entry in entries))
    return AnswerCase(stdout=json.dumps(obj=list(entries)), expected=summaries, index=None, field=None, values=())


def refused_case(*, value: Any, index: Optional[int], field: Optional[str]) -> AnswerCase:
    """The answer of `value`, which holds one defect: the refusal names `index` and `field` where given."""
    values = tuple(secret_values(value=value))
    return AnswerCase(stdout=json.dumps(obj=value), expected=None, index=index, field=field, values=values)


def secret_texts() -> st.SearchStrategy[str]:
    """Strings no refusal may quote."""
    return st.text(alphabet=SECRET_ALPHABET, min_size=1, max_size=10).map(pack=lambda text: f"{SECRET_PREFIX}{text}")


def issue_entries() -> st.SearchStrategy[Dict[str, Any]]:
    """Valid answer entries, with and without the members the cache does not keep."""
    labels = st.fixed_dictionaries(mapping={LABEL_NAME: secret_texts()}, optional={LABEL_COLOR: secret_texts()})
    assignees = st.fixed_dictionaries(
        mapping={ASSIGNEE_LOGIN: secret_texts()},
        optional={ASSIGNEE_ID: st.integers(min_value=1, max_value=MAX_ISSUE_NUMBER)},
    )
    return st.fixed_dictionaries(
        mapping={
            ANSWER_NUMBER: st.integers(min_value=1, max_value=MAX_ISSUE_NUMBER),
            ANSWER_LABELS: st.lists(elements=labels, max_size=MAX_NAMES),
            ANSWER_ASSIGNEES: st.lists(elements=assignees, max_size=MAX_NAMES),
            ANSWER_UPDATED_AT: secret_texts(),
        },
        optional={ANSWER_TITLE: secret_texts(), ANSWER_BODY: secret_texts()},
    )


def wrong_values(*, field: str) -> st.SearchStrategy[Any]:
    """Values `field` may not hold: for ``number`` anything but an ``int`` that is no ``bool``; for ``updated_at``
    anything but a string; for ``labels`` and ``assignees`` anything but a list of objects with a string ``name`` or
    ``login``."""
    texts = secret_texts()
    if field == ANSWER_NUMBER:
        floats = st.floats(allow_nan=False, allow_infinity=False)
        return st.one_of(st.booleans(), texts, floats, st.none(), st.lists(elements=texts, max_size=2))
    if field == ANSWER_UPDATED_AT:
        return st.one_of(st.integers(), st.none(), st.booleans(), st.lists(elements=texts, max_size=2))
    member = LABEL_NAME if field == ANSWER_LABELS else ASSIGNEE_LOGIN
    return st.one_of(
        texts,
        st.none(),
        texts.map(pack=lambda text: {member: text}),
        st.lists(elements=texts, min_size=1, max_size=2),
        st.just(value=[{}]),
        st.one_of(st.integers(), st.none(), st.booleans()).map(pack=lambda value: [{member: value}]),
    )


@st.composite
def field_corrupted(draw: st.DrawFn) -> AnswerCase:
    """An answer one of whose entries lacks a field or holds a wrong value in it."""
    entries = draw(strategy=st.lists(elements=issue_entries(), min_size=1, max_size=MAX_ENTRIES))
    index = draw(strategy=st.integers(min_value=0, max_value=len(entries) - 1))
    field = draw(strategy=st.sampled_from(elements=ISSUE_RECORD_FIELDS))
    corrupted = dict(entries[index])
    if draw(strategy=st.booleans()):
        del corrupted[field]
    else:
        corrupted[field] = draw(strategy=wrong_values(field=field))
    entries[index] = corrupted
    return refused_case(value=entries, index=index, field=field)


@st.composite
def entry_corrupted(draw: st.DrawFn) -> AnswerCase:
    """An answer one of whose entries is no object."""
    entries: List[Any] = draw(strategy=st.lists(elements=issue_entries(), max_size=MAX_ENTRIES))
    index = draw(strategy=st.integers(min_value=0, max_value=len(entries)))
    texts = secret_texts()
    wrong_entries = st.one_of(texts, st.integers(), st.none(), st.lists(elements=texts, max_size=2))
    entries.insert(index, draw(strategy=wrong_entries))
    return refused_case(value=entries, index=index, field=None)


def top_corrupted() -> st.SearchStrategy[AnswerCase]:
    """An answer that is no JSON list: another JSON value, or no JSON at all."""
    texts = secret_texts()
    other_json = st.one_of(texts, st.integers(), st.none(), st.dictionaries(keys=texts, values=texts, max_size=3)).map(
        pack=lambda value: refused_case(value=value, index=None, field=None)
    )
    not_json = st.one_of(texts, st.just(value=NOT_JSON), st.just(value="")).map(
        pack=lambda text: AnswerCase(
            stdout=text, expected=None, index=None, field=None, values=tuple(secret_values(value=text))
        )
    )
    return st.one_of(other_json, not_json)


def answer_cases() -> st.SearchStrategy[AnswerCase]:
    """Valid answers and answers holding one defect."""
    entry_lists = st.lists(elements=issue_entries(), max_size=MAX_ENTRIES)
    valid = entry_lists.map(pack=lambda entries: valid_case(entries=entries))
    return st.one_of(valid, field_corrupted(), entry_corrupted(), top_corrupted())


def refusal_text_problems(*, case: AnswerCase, text: str) -> List[str]:
    """A refusal of `case` names its entry index and its field and quotes no string of the answer."""
    if case.expected is not None:
        return [f"the valid answer {case.stdout!r} was refused: {text!r}"]
    problems: List[str] = []
    if case.index is not None and not names_number(text=text, number=case.index):
        problems.append(f"the refusal {text!r} of {case.stdout!r} does not name the entry {case.index}")
    if case.field is not None and case.field not in text:
        problems.append(f"the refusal {text!r} of {case.stdout!r} does not name the field {case.field}")
    leaked = [value for value in case.values if value in text]
    if leaked:
        problems.append(f"the refusal {text!r} quotes {leaked} of the answer (design D11: never a value)")
    return problems


def answer_problems(
    *, client: Any, run: RunDouble, refusal: Type[BaseException], case: AnswerCase, project: Path
) -> List[str]:
    """How ``open_issues`` of the wrapper answer `case` differs from D11: valid parses to its summaries, any other
    raises ``ForgeAnswerError`` naming the entry's index and the field and no value."""
    run.reset(stdout=case.stdout)
    try:
        records = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
    except refusal as error:
        return refusal_text_problems(case=case, text=error_text(error=error))
    except Exception as error:
        return [f"the answer {case.stdout!r} raised {type(error).__name__}: {error}, not ForgeAnswerError"]
    if case.expected is None:
        return [f"the answer {case.stdout!r} was accepted as {records!r}, not refused with ForgeAnswerError"]
    summaries = tuple(sorted(record_summary(record=record) for record in records))
    return [] if summaries == case.expected else [f"{case.stdout!r} parsed to {summaries}, not {case.expected}"]


def test_forge_answer_parser(tmp_path: Path) -> None:
    """P-5.5 (AC-5.5, design D11), Hypothesis over wrapper answers: a JSON list of objects each with an ``int`` (not
    ``bool``) ``number``, ``labels`` objects with a string ``name``, ``assignees`` objects with a string ``login`` and a
    string ``updated_at`` parses to their summaries whatever else the entries hold; an answer with one defect — no
    JSON list, an entry that is no object, a field missing or of the wrong shape — raises ``ForgeAnswerError`` naming
    the entry's index and the field, and quoting no string of the answer."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        github = package.module(name=GITHUB_MODULE, names=GITHUB_NAMES)
        errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_FORGE_ANSWER_ERROR))
        assert issubclass(errors.ForgeAnswerError, errors.KeeperError), "ForgeAnswerError is no KeeperError"
        run = RunDouble()
        patch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=run)
        project = tmp_path / PROJECT_DIRNAME
        client = github.FORGE_CLIENT(wrapper=project / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER)
        refusal = errors.ForgeAnswerError
        secret = f"{SECRET_PREFIX}value"

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(case=answer_cases())
        @hypothesis.example(case=valid_case(entries=ISSUE_ANSWER))
        @hypothesis.example(
            case=refused_case(
                value=[ISSUE_ANSWER[1], {**ISSUE_ANSWER[0], ANSWER_NUMBER: True}], index=1, field=ANSWER_NUMBER
            )
        )
        @hypothesis.example(
            case=refused_case(
                value=[{**ISSUE_ANSWER[1], ANSWER_LABELS: [{LABEL_NAME: 7}]}], index=0, field=ANSWER_LABELS
            )
        )
        @hypothesis.example(case=refused_case(value=[ISSUE_ANSWER[1], ISSUE_ANSWER[1], secret], index=2, field=None))
        @hypothesis.example(case=refused_case(value={ANSWER_NUMBER: secret}, index=None, field=None))
        def the_parser(case: AnswerCase) -> None:
            problems = answer_problems(client=client, run=run, refusal=refusal, case=case, project=project)
            assert not problems, LINE_FEED.join(problems)

        the_parser()


#: Each framework root of ``select_forge``: the wrappers its ``scripts`` holds, and whether the GitHub client is due.
NO_WRAPPER_CASE = "no-wrapper"
FORGE_ROOTS: Mapping[str, Tuple[Tuple[str, ...], bool]] = {
    "github": ((GITHUB_WRAPPER,), True),
    NO_WRAPPER_CASE: ((), False),
    "gitlab": ((GITLAB_WRAPPER,), False),
    "both-wrappers-no-host": ((GITLAB_WRAPPER, GITHUB_WRAPPER), False),
}
CHECKOUT_ONLY_CASE = "github-in-the-checkout-only"
FORGE_ROOTS_DIRNAME = "forge-roots"
CHECKOUT_DIRNAME = "checkout"
EMPTY_ANSWER = "[]"


def chosen_problems(
    *, case: str, client: Any, github: ModuleType, run: RunDouble, wrapper: Optional[Path]
) -> List[str]:
    """`client` is None when `wrapper` is None, else a GitHub client that runs `wrapper`."""
    if wrapper is None:
        return [] if client is None else [f"{case}: select_forge chose {client!r}, though no GitHub wrapper applies"]
    if not isinstance(client, github.FORGE_CLIENT):
        return [f"{case}: select_forge chose {client!r}, not the GitHub client of {wrapper}"]
    run.reset(stdout=EMPTY_ANSWER)
    client.open_issues(project=wrapper.parent.parent, timeout=FORGE_TIMEOUT)
    argv = run.calls[0].argv() if run.calls else []
    return [] if str(wrapper) in list(argv) else [f"{case}: the chosen client ran {argv}, not the wrapper {wrapper}"]


def test_select_forge_matches_the_wrapper(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-4.4 (design D11): ``fleet_keeper.forges`` discovers ``github`` alone with no failure; ``select_forge``
    answers the GitHub client of the framework root's ``scripts/github_wrapper.py`` when ``hooklib.project_wrapper``
    chooses it, and None with no wrapper, with ``gitlab_wrapper.py`` (chosen first when no ``delivery.host`` is set)
    and with a wrapper in the checkout but not in its framework root."""
    package = fx.load_package(monkeypatch=monkeypatch)
    forge = package.module(name=FORGE_MODULE, names=FORGE_NAMES)
    github = package.module(name=GITHUB_MODULE, names=GITHUB_NAMES)
    registry = package.module(name=REGISTRY_MODULE, names=REGISTRY_NAMES)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    run = RunDouble()
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=run)
    discovered = discovery.discover(package=FORGES_PACKAGE, check=forge.check_forge_module)
    names = [module_label(module=module) for module in discovered.modules]
    expected_names = [f"{fx.PACKAGE}{MODULE_SEPARATOR}{GITHUB_MODULE}"]
    problems = [] if names == expected_names else [f"fleet_keeper.forges discovers {names}, not {expected_names}"]
    if discovered.failures:
        problems.append(f"fleet_keeper.forges fails discovery: {list(discovered.failures)}")
    for case, (wrappers, chosen) in FORGE_ROOTS.items():
        root = tmp_path / FORGE_ROOTS_DIRNAME / case
        (root / fx.COPY_SCRIPTS_DIRNAME).mkdir(parents=True)
        for wrapper_name in wrappers:
            (root / fx.COPY_SCRIPTS_DIRNAME / wrapper_name).write_text(data="", encoding=TEXT_ENCODING)
        project = registry.Project(directory=root, framework_root=root, available=True)
        client = forge.select_forge(discovered=discovered, project=project)
        wrapper = root / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER if chosen else None
        problems += chosen_problems(case=case, client=client, github=github, run=run, wrapper=wrapper)
    checkout = tmp_path / FORGE_ROOTS_DIRNAME / CHECKOUT_DIRNAME
    (checkout / fx.COPY_SCRIPTS_DIRNAME).mkdir(parents=True)
    (checkout / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER).write_text(data="", encoding=TEXT_ENCODING)
    framework_root = tmp_path / FORGE_ROOTS_DIRNAME / NO_WRAPPER_CASE
    project = registry.Project(directory=checkout, framework_root=framework_root, available=True)
    client = forge.select_forge(discovered=discovered, project=project)
    problems += chosen_problems(case=CHECKOUT_ONLY_CASE, client=client, github=github, run=run, wrapper=None)
    assert not problems, LINE_FEED.join(problems)


# --- Design D2: the adapter, forge and runtime contracts (P-5.3) ----------------------------------------------------
ADAPTER_PROBE_HEADER = '''"""A throwaway adapters module of the keeper suite."""

from fleet_keeper.adapter import OsAdapter


class ProbeAdapter(OsAdapter):
    NAME = {key!r}

    def spawn(self, *, command):
        raise NotImplementedError(command)

    def terminate(self, *, process):
        raise NotImplementedError(process)


class NotAnAdapter:
    NAME = {key!r}

'''
FORGE_PROBE_HEADER = '''"""A throwaway forges module of the keeper suite."""

from fleet_keeper.forge import ForgeClient


class ProbeForgeClient(ForgeClient):
    FORGE = {key!r}

    def open_issues(self, *, project, timeout):
        raise NotImplementedError(project)


class NotAForgeClient:
    FORGE = {key!r}

'''
RUNTIME_PROBE_HEADER = '''"""A throwaway runtimes module of the keeper suite."""

from fleet_keeper.runtime import WorkerRuntime


class ProbeRuntime(WorkerRuntime):
    CLIENT = {key!r}

    def start_command(self, *, project, issue, session_id, stream_path):
        raise NotImplementedError(project)

    def resume_command(self, *, project, session_id, event, stream_path):
        raise NotImplementedError(project)

    def read_result(self, *, exit_code, stream_path):
        raise NotImplementedError(stream_path)

    def hooks_live(self, *, project, session_id):
        raise NotImplementedError(project)


class NotARuntime:
    CLIENT = {key!r}

'''
NAME_RUNTIME = "RUNTIME"
RUNTIMES_MODULE = "runtimes"
COMPLETE_PROBE_MODULE = "a_complete"
LACKING_PROBE_MODULE = "b_lacks_{member}"
WRONG_PROBE_MODULE = "c_wrong_{member}"
PROBE_KEY_TEXT = "probe-{module}"
PROBE_WRAPPER_TEXT = "{module}_wrapper.py"
CONTRACTS_ROOT_DIRNAME = "contracts-root"


@dataclass(frozen=True)
class ContractProbe:
    """A throwaway package for one D2 contract: the check's module and name, each module's source header, the members
    of a complete module (name to source expression), a wrong expression per member, and the keys a complete module
    claims (formats of ``key`` and ``wrapper``)."""

    package: str
    module: str
    check: str
    header: str
    members: Mapping[str, str]
    wrong: Mapping[str, str]
    keys: Tuple[str, ...]


CONTRACT_PROBES: Tuple[ContractProbe, ...] = (
    ContractProbe(
        package="keeper_adapter_probe",
        module=ADAPTER_MODULE,
        check="check_adapter_module",
        header=ADAPTER_PROBE_HEADER,
        members={NAME_ADAPTER: "ProbeAdapter", NAME_PLATFORMS: "()", NAME_OS_NAMES: "('posix',)"},
        wrong={NAME_ADAPTER: "NotAnAdapter", NAME_PLATFORMS: "'posix'", NAME_OS_NAMES: "('posix', 7)"},
        keys=("{key}",),
    ),
    ContractProbe(
        package="keeper_forge_probe",
        module=FORGE_MODULE,
        check="check_forge_module",
        header=FORGE_PROBE_HEADER,
        members={NAME_FORGE: "{key!r}", NAME_WRAPPER: "{wrapper!r}", NAME_FORGE_CLIENT: "ProbeForgeClient"},
        wrong={NAME_FORGE: "7", NAME_WRAPPER: "None", NAME_FORGE_CLIENT: "NotAForgeClient"},
        keys=("{key}", "{wrapper}"),
    ),
    ContractProbe(
        package="keeper_runtime_probe",
        module=RUNTIME_MODULE,
        check="check_runtime_module",
        header=RUNTIME_PROBE_HEADER,
        members={NAME_CLIENT: "{key!r}", NAME_RUNTIME: "ProbeRuntime"},
        wrong={NAME_CLIENT: "7", NAME_RUNTIME: "NotARuntime"},
        keys=("{key}",),
    ),
)


def probe_module_source(*, probe: ContractProbe, module: str, lacking: str = "", wrong: str = "") -> str:
    """A module of `probe`'s package: the complete members, but `lacking` left out and `wrong` given its wrong
    expression."""
    key = PROBE_KEY_TEXT.format(module=module)
    wrapper = PROBE_WRAPPER_TEXT.format(module=module)
    lines = [probe.header.format(key=key)]
    for member, expression in probe.members.items():
        if member == lacking:
            continue
        chosen = probe.wrong[member] if member == wrong else expression
        lines.append(f"{member} = {chosen.format(key=key, wrapper=wrapper)}\n")
    return "".join(lines)


def probe_modules(*, probe: ContractProbe) -> Dict[str, str]:
    """The complete module, and per member one lacking it and one holding a wrong value, by module name."""
    modules = {COMPLETE_PROBE_MODULE: probe_module_source(probe=probe, module=COMPLETE_PROBE_MODULE)}
    for member in probe.members:
        lacking = LACKING_PROBE_MODULE.format(member=member.lower())
        modules[lacking] = probe_module_source(probe=probe, module=lacking, lacking=member)
        wrong = WRONG_PROBE_MODULE.format(member=member.lower())
        modules[wrong] = probe_module_source(probe=probe, module=wrong, wrong=member)
    return modules


def contract_problems(
    *, discovery: ModuleType, check: Any, probe: ContractProbe, modules: Collection[str]
) -> List[str]:
    """Discovery of `probe`'s package with its check keeps the complete module alone, fails every other with a
    reason, and the check answers the complete module's keys."""
    discovered = discovery.discover(package=probe.package, check=check)
    dotted = {module: f"{probe.package}{MODULE_SEPARATOR}{module}" for module in modules}
    kept = [module_label(module=module) for module in discovered.modules]
    complete = dotted[COMPLETE_PROBE_MODULE]
    problems = [] if kept == [complete] else [f"{probe.check} kept {kept}, not {complete} alone (design D2)"]
    failed = [str(failure.module) for failure in discovered.failures]
    misses = sorted(name for module, name in dotted.items() if module != COMPLETE_PROBE_MODULE)
    if failed != misses:
        problems.append(f"{probe.check} failed {failed}, not every module missing its contract, {misses}")
    unexplained = [str(failure.module) for failure in discovered.failures if not str(failure.reason)]
    if unexplained:
        problems.append(f"{probe.check} failed {unexplained} with no reason")
    key = PROBE_KEY_TEXT.format(module=COMPLETE_PROBE_MODULE)
    wrapper = PROBE_WRAPPER_TEXT.format(module=COMPLETE_PROBE_MODULE)
    expected = {text.format(key=key, wrapper=wrapper) for text in probe.keys}
    claimed = set(check(module=sys.modules[complete])) if complete in sys.modules else set()
    if claimed != expected:
        problems.append(f"{probe.check} answers the keys {sorted(claimed)}, not {sorted(expected)} (design D2)")
    return problems


def test_package_contracts_refuse_a_miss(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.3 (AC-5.3, design D2), over throwaway packages: ``check_adapter_module``, ``check_forge_module`` and
    ``check_runtime_module`` accept a module meeting D2's contract and answer its keys (``ADAPTER.NAME``; ``FORGE``
    and ``WRAPPER``; ``CLIENT``), and refuse, so discovery skips and reports, a module lacking any one member or
    holding a wrong one: an ``ADAPTER`` that is no ``OsAdapter``, ``PLATFORMS`` or ``OS_NAMES`` that is no tuple of
    strings, a ``FORGE`` or ``WRAPPER`` that is no string, a ``FORGE_CLIENT`` that is no ``ForgeClient``, a ``CLIENT``
    that is no string, a ``RUNTIME`` that is no ``WorkerRuntime``. The shipped ``fleet_keeper.runtimes`` holds no
    runtime and fails nothing."""
    package = fx.load_package(monkeypatch=monkeypatch)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    contracts = {probe.module: package.module(name=probe.module, names=(probe.check,)) for probe in CONTRACT_PROBES}
    runtimes = package.module(name=RUNTIMES_MODULE)
    root = tmp_path / CONTRACTS_ROOT_DIRNAME
    sources = {probe.package: probe_modules(probe=probe) for probe in CONTRACT_PROBES}
    for probe in CONTRACT_PROBES:
        fx.throwaway_package(root=root, name=probe.package, modules=sources[probe.package])
        package.restore_on_undo(name=probe.package)
    monkeypatch.syspath_prepend(path=str(root))
    problems: List[str] = []
    for probe in CONTRACT_PROBES:
        check = getattr(contracts[probe.module], probe.check)
        problems += contract_problems(discovery=discovery, check=check, probe=probe, modules=sources[probe.package])
    runtime_check = contracts[RUNTIME_MODULE].check_runtime_module
    shipped = discovery.discover(package=module_label(module=runtimes), check=runtime_check)
    if shipped.modules or shipped.failures:
        problems.append(f"fleet_keeper.runtimes holds {list(shipped.modules)} and fails {list(shipped.failures)}")
    assert not problems, LINE_FEED.join(problems)


#: A client class of a throwaway forges module that leaves ``open_issues`` abstract, so it cannot be built.
ABSTRACT_FORGE_CLIENT_SOURCE = """
class AbstractForgeClient(ForgeClient):
    FORGE = {key!r}

"""
#: D2's forges contract as the adapter, runtime, stage and command checks hold theirs (``adapter.text_member``,
#: ``adapter.class_member``): a ``FORGE`` or ``WRAPPER`` that is an empty string, or a ``FORGE_CLIENT`` that is an
#: abstract ``ForgeClient``, misses it.
FORGE_TEXT_PROBE = ContractProbe(
    package="keeper_forge_text_probe",
    module=FORGE_MODULE,
    check="check_forge_module",
    header=FORGE_PROBE_HEADER + ABSTRACT_FORGE_CLIENT_SOURCE,
    members={NAME_FORGE: "{key!r}", NAME_WRAPPER: "{wrapper!r}", NAME_FORGE_CLIENT: "ProbeForgeClient"},
    wrong={NAME_FORGE: "''", NAME_WRAPPER: "''", NAME_FORGE_CLIENT: "AbstractForgeClient"},
    keys=("{key}", "{wrapper}"),
)


def wrong_probe_modules(*, probe: ContractProbe) -> Dict[str, str]:
    """The complete module of `probe`, and per member one holding its wrong value, by module name."""
    modules = {COMPLETE_PROBE_MODULE: probe_module_source(probe=probe, module=COMPLETE_PROBE_MODULE)}
    for member in probe.members:
        wrong = WRONG_PROBE_MODULE.format(member=member.lower())
        modules[wrong] = probe_module_source(probe=probe, module=wrong, wrong=member)
    return modules


def names_whole(*, text: str, name: str) -> bool:
    """`text` holds `name` whole, not as a part of a longer identifier."""
    return re.search(pattern=rf"(?<!\w){re.escape(name)}(?!\w)", string=text) is not None


def failure_naming_problems(*, discovered: Any, probe: ContractProbe) -> List[str]:
    """The reason of each wrong module of `probe` that discovery failed names that module and its wrong member."""
    wrong_members = {
        f"{probe.package}{MODULE_SEPARATOR}{WRONG_PROBE_MODULE.format(member=member.lower())}": member
        for member in probe.wrong
    }
    problems: List[str] = []
    for failure in discovered.failures:
        module = str(failure.module)
        member = wrong_members.get(module)
        reason = str(failure.reason)
        if member is not None and not (names_whole(text=reason, name=module) and names_whole(text=reason, name=member)):
            problems.append(f"{probe.check} failed {module} with {reason!r}, which names not both it and {member}")
    return problems


def test_forge_contract_refuses_empty_names_and_an_abstract_client(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """P-5.3 (AC-5.3, design D2), over a throwaway forges package: ``check_forge_module`` holds the forges contract
    as the other D2 checks hold theirs, so discovery skips and reports a module whose ``FORGE`` or ``WRAPPER`` is an
    empty string, and one whose ``FORGE_CLIENT`` is a ``ForgeClient`` that leaves ``open_issues`` abstract and so
    cannot be built; each failure's reason names the module and the member. The complete module is kept alone and
    answers its keys."""
    package = fx.load_package(monkeypatch=monkeypatch)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    forge = package.module(name=FORGE_MODULE, names=(FORGE_TEXT_PROBE.check,))
    sources = wrong_probe_modules(probe=FORGE_TEXT_PROBE)
    fx.throwaway_package(root=tmp_path / CONTRACTS_ROOT_DIRNAME, name=FORGE_TEXT_PROBE.package, modules=sources)
    package.restore_on_undo(name=FORGE_TEXT_PROBE.package)
    monkeypatch.syspath_prepend(path=str(tmp_path / CONTRACTS_ROOT_DIRNAME))
    check = getattr(forge, FORGE_TEXT_PROBE.check)
    problems = contract_problems(discovery=discovery, check=check, probe=FORGE_TEXT_PROBE, modules=sources)
    discovered = discovery.discover(package=FORGE_TEXT_PROBE.package, check=check)
    problems += failure_naming_problems(discovered=discovered, probe=FORGE_TEXT_PROBE)
    assert not problems, LINE_FEED.join(problems)


# --- Design D14: liveness (P-2.7) -----------------------------------------------------------------------------------
SNAPSHOT_MODULE = "snapshot"
SNAPSHOT_NAMES = ("liveness", "write_status", "read_status")
LIVENESS_HOOKLIB_NAMES = (
    "FLEET_FIELD_KEEPER_ID",
    "FLEET_FIELD_BEAT_AT",
    "FLEET_HEARTBEAT_STALE_SECONDS",
    NAME_HEARTBEAT_FORMAT,
)
LIVE_RUNNING = "running"
LIVE_STALE = "stale"
LIVE_STOPPED = "stopped"
LIVE_ABSENT = "absent"
FIELD_MODE = "mode"
MODE_RUNNING = "running"
MODE_SAFE = "safe"
MODE_STOPPED = "stopped"
#: The heartbeat's fields, ``hooklib.FLEET_FIELD_KEEPER_ID`` and ``FLEET_FIELD_BEAT_AT`` (the row pins them equal).
FIELD_KEEPER_ID = "keeper_id"
FIELD_BEAT_AT = "beat_at"
FIELD_PID = "pid"
BEAT_STAMP = "2026-12-31T12:00:00Z"
KEEPER_ID = "keeper-4242-0001"


def beat(*, keeper_id: Any = KEEPER_ID, beat_at: Any = BEAT_STAMP) -> Dict[str, Any]:
    """A heartbeat's content: ``keeper_id`` and ``beat_at``."""
    return {FIELD_KEEPER_ID: keeper_id, FIELD_BEAT_AT: beat_at}


def liveness_cases(*, stale_seconds: int) -> List[Tuple[str, Any, Optional[Dict[str, Any]], int, str]]:
    """Each case: its name, the heartbeat (None: no file), the snapshot (None: none), ``now`` as seconds after the
    beat, and the liveness due (design D14, the gates' checks 8 and 9)."""
    stopped = {FIELD_MODE: MODE_STOPPED}
    return [
        ("a beat now", beat(), None, 0, LIVE_RUNNING),
        ("a beat at the bound before now", beat(), None, stale_seconds, LIVE_RUNNING),
        ("a beat at the bound after now", beat(), None, -stale_seconds, LIVE_RUNNING),
        ("a beat past the bound before now", beat(), None, stale_seconds + 1, LIVE_STALE),
        ("a beat past the bound after now", beat(), None, -stale_seconds - 1, LIVE_STALE),
        ("a beat with other members", {**beat(), FIELD_PID: FIRST_PID}, None, 0, LIVE_RUNNING),
        ("a beat beside a stopped snapshot", beat(), stopped, 0, LIVE_RUNNING),
        ("an empty keeper_id", beat(keeper_id=""), None, 0, LIVE_STALE),
        ("an empty beat_at", beat(beat_at=""), None, 0, LIVE_STALE),
        ("no keeper_id", {FIELD_BEAT_AT: BEAT_STAMP}, None, 0, LIVE_STALE),
        ("a keeper_id that is no string", beat(keeper_id=7), None, 0, LIVE_STALE),
        ("a beat_at that is no stamp", beat(beat_at="yesterday"), None, 0, LIVE_STALE),
        ("a beat_at of another format", beat(beat_at="2026-12-31 12:00:00"), None, 0, LIVE_STALE),
        ("a heartbeat that is no object", [KEEPER_ID, BEAT_STAMP], None, 0, LIVE_STALE),
        ("a stale beat beside a stopped snapshot", beat(), stopped, stale_seconds + 1, LIVE_STALE),
        ("no heartbeat, a stopped snapshot", None, stopped, 0, LIVE_STOPPED),
        ("no heartbeat, a running snapshot", None, {FIELD_MODE: MODE_RUNNING}, 0, LIVE_ABSENT),
        ("no heartbeat, a safe snapshot", None, {FIELD_MODE: MODE_SAFE}, 0, LIVE_ABSENT),
        ("no heartbeat, no snapshot", None, None, 0, LIVE_ABSENT),
    ]


def test_liveness_follows_the_gates(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-2.7 (AC-2.7, design D14): ``liveness`` answers ``running`` for a heartbeat whose ``keeper_id`` and ``beat_at``
    are non-empty strings and whose ``beat_at`` parses with ``hooklib.HEARTBEAT_FORMAT`` within
    ``hooklib.FLEET_HEARTBEAT_STALE_SECONDS`` of ``now`` either way, ``stale`` for any other heartbeat, ``stopped`` with
    no heartbeat and a ``mode: stopped`` snapshot, and ``absent`` otherwise."""
    package = fx.load_package(monkeypatch=monkeypatch)
    snapshot = package.module(name=SNAPSHOT_MODULE, names=SNAPSHOT_NAMES)
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=LIVENESS_HOOKLIB_NAMES)
    fields = (hooklib.FLEET_FIELD_KEEPER_ID, hooklib.FLEET_FIELD_BEAT_AT)
    assert fields == (FIELD_KEEPER_ID, FIELD_BEAT_AT), (
        f"the heartbeat fields are {fields}, not the ones the cases write"
    )
    beat_time = datetime.strptime(BEAT_STAMP, hooklib.HEARTBEAT_FORMAT).replace(tzinfo=timezone.utc).timestamp()
    problems: List[str] = []
    for case, heartbeat, status, offset, expected in liveness_cases(
        stale_seconds=hooklib.FLEET_HEARTBEAT_STALE_SECONDS
    ):
        answer = snapshot.liveness(heartbeat=heartbeat, status=status, now=beat_time + offset)
        if answer != expected:
            problems.append(f"{case}: liveness answered {answer!r}, not {expected!r} (design D14)")
    assert not problems, LINE_FEED.join(problems)


# --- Design D15: the status snapshot --------------------------------------------------------------------------------
SNAPSHOT_DIRNAME = "snapshots"
UNREADABLE_SNAPSHOTS: Mapping[str, str] = {
    "no JSON": NOT_JSON,
    "a list": json.dumps(obj=[MODE_RUNNING]),
    "a string": json.dumps(obj=MODE_RUNNING),
}


#: A snapshot holding every field of D15's table, as the file holds it; ``status_sample`` sets its ``mode``.
STATUS_SAMPLE_TEXT = """{
  "format": 1, "keeper_id": "keeper-4242-0001", "pid": 4242, "copy": "/copies/main", "release": "v2026.12.31",
  "started_at": "2026-12-31T12:00:00Z", "mode": "running", "failing_ticks": 0, "healthy_ticks": 2,
  "conditions": ["PAUSE"],
  "last_tick": {
    "started_at": "2026-12-31T12:00:00Z", "ended_at": "2026-12-31T12:00:07Z", "forge_pass": true,
    "outcome": "healthy", "stages": [{"stage": "forge-pass", "class": "observe", "result": "ran"}], "errors": []
  },
  "last_forge_pass_at": "2026-12-31T12:00:00Z", "adapter": null, "discovery_failures": [], "skipped_records": [],
  "projects": [
    {"directory": "/checkouts/alpha", "available": true, "forge": "github", "state": "ok", "open_issues": 2,
     "fleet_runs": 0, "reason": ""}
  ],
  "legs": [{"session_id": "leg-session-1", "project": "/checkouts/alpha", "pid": 4243}],
  "idle": false
}"""


def status_sample(*, mode: str) -> Dict[str, Any]:
    """The snapshot of ``STATUS_SAMPLE_TEXT`` in `mode`."""
    sample: Dict[str, Any] = json.loads(s=STATUS_SAMPLE_TEXT)
    sample[FIELD_MODE] = mode
    return sample


def written_problems(*, snapshot: ModuleType, path: Path, status: Dict[str, Any], label: str) -> List[str]:
    """``write_status`` writes `status` to `path` as JSON and answers True; ``read_status`` answers it back."""
    written = snapshot.write_status(path=path, status=status)
    if written is not True:
        return [f"{label}: write_status answered {written!r}, not True"]
    held = json.loads(s=path.read_text(encoding=TEXT_ENCODING)) if path.is_file() else None
    problems = [] if held == status else [f"{label}: {path} holds {held}, not {status}"]
    read = snapshot.read_status(path=path)
    if read != status:
        problems.append(f"{label}: read_status answered {read!r}, not what was written")
    return problems


def test_status_snapshot_round_trips(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """D15 (AC-2.7): ``read_status`` answers None with no file; ``write_status`` writes the snapshot as JSON, a second
    write replacing the first, and answers True, and ``read_status`` answers what was written; a file that is no JSON
    object reads as None; a write onto a non-empty directory answers False."""
    package = fx.load_package(monkeypatch=monkeypatch)
    snapshot = package.module(name=SNAPSHOT_MODULE, names=SNAPSHOT_NAMES)
    directory = tmp_path / SNAPSHOT_DIRNAME
    directory.mkdir()
    path = directory / STATUS_FILENAME
    absent = snapshot.read_status(path=path)
    problems = [] if absent is None else [f"read_status answered {absent!r} with no file, not None"]
    problems += written_problems(snapshot=snapshot, path=path, status=status_sample(mode=MODE_RUNNING), label="first")
    problems += written_problems(snapshot=snapshot, path=path, status=status_sample(mode=MODE_STOPPED), label="second")
    for case, text in UNREADABLE_SNAPSHOTS.items():
        path.write_text(data=text, encoding=TEXT_ENCODING)
        read = snapshot.read_status(path=path)
        if read is not None:
            problems.append(f"{case}: read_status answered {read!r}, not None")
    blocked = directory / CONFIG_FILENAME
    blocked.mkdir()
    (blocked / STATUS_FILENAME).write_text(data="{}", encoding=TEXT_ENCODING)
    refused = snapshot.write_status(path=blocked, status=status_sample(mode=MODE_RUNNING))
    if refused is not False:
        problems.append(f"write_status onto the non-empty directory {blocked} answered {refused!r}, not False")
    assert not problems, LINE_FEED.join(problems)


# ====================================================================================================================
# Wave 3 (tasks.md task 3.1): the stage classes and the stage contract, the issue cache and the fleet runs, the
# command line and ``status``, and the entry script's hooks check.
# ====================================================================================================================

# --- Design D9: the stage classes and the host conditions (P-2.5) ---------------------------------------------------
STAGE_MODULE = "stage"
NAME_STAGE_CLASSES = "STAGE_CLASSES"
#: The constants of the three file conditions, in the order of their files in ``CONDITION_NAMES``.
FILE_CONDITION_CONSTANTS = ("CONDITION_STOP", "CONDITION_DRAIN", "CONDITION_PAUSE")
NAME_CONDITION_SAFE_MODE = "CONDITION_SAFE_MODE"
STAGE_RUNNABLE_NAMES = (NAME_STAGE_CLASSES, *FILE_CONDITION_CONSTANTS, NAME_CONDITION_SAFE_MODE, "runnable")
CLASS_OBSERVE = "observe"
CLASS_ACT = "act"
CLASS_ADMIT = "admit"
STAGE_CLASS_NAMES = (CLASS_OBSERVE, CLASS_ACT, CLASS_ADMIT)
EARLIER_FAILURES = (False, True)


@dataclass(frozen=True)
class HostConditions:
    """The four conditions of design D9 as ``stage`` names them."""

    stop: str
    drain: str
    pause: str
    safe_mode: str

    def every(self) -> Tuple[str, ...]:
        """All four, safe mode last."""
        return (self.stop, self.drain, self.pause, self.safe_mode)

    def files(self) -> Tuple[str, ...]:
        """STOP, DRAIN and PAUSE, the conditions that hold an ``admit`` stage beside safe mode."""
        return (self.stop, self.drain, self.pause)


def table_runnable(
    *, stage_class: str, held: Collection[str], earlier_failure: bool, conditions: HostConditions
) -> bool:
    """Design D9's table: ``observe`` is never held; ``act`` runs unless safe mode is held or an earlier stage of the
    tick failed; ``admit`` runs unless safe mode, STOP, DRAIN or PAUSE is held or an earlier stage failed."""
    if stage_class == CLASS_OBSERVE:
        return True
    if earlier_failure or conditions.safe_mode in held:
        return False
    if stage_class == CLASS_ACT:
        return True
    return not any(condition in held for condition in conditions.files())


def condition_subsets(*, conditions: Sequence[str]) -> List[Tuple[str, ...]]:
    """Every subset of `conditions`, the empty one and the whole included."""
    return [
        subset for size in range(len(conditions) + 1) for subset in itertools.combinations(iterable=conditions, r=size)
    ]


def stage_constant_problems(*, stage: ModuleType) -> List[str]:
    """``STAGE_CLASSES`` is a tuple of the three class names; the file conditions are named as their files (design
    D4); safe mode is a fourth string."""
    classes = stage.STAGE_CLASSES
    problems: List[str] = []
    if not isinstance(classes, tuple) or sorted(classes) != sorted(STAGE_CLASS_NAMES):
        problems.append(f"STAGE_CLASSES is {classes!r}, not a tuple of {STAGE_CLASS_NAMES} (design D9)")
    files = tuple(getattr(stage, name) for name in FILE_CONDITION_CONSTANTS)
    if files != CONDITION_NAMES:
        problems.append(f"the file conditions are {files}, not the names of their files {CONDITION_NAMES} (design D4)")
    safe_mode = stage.CONDITION_SAFE_MODE
    if not isinstance(safe_mode, str) or safe_mode in files:
        problems.append(f"CONDITION_SAFE_MODE is {safe_mode!r}, not a string apart from {files} (design D9)")
    return problems


def test_runnable_matches_the_table(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-2.5 (AC-2.5, AC-3.2, design D9), exhaustive over every class, every subset of the four conditions and both
    earlier-failure values: ``runnable`` answers D9's table as a ``bool``, given the subset as a ``frozenset`` and as a
    tuple. ``STAGE_CLASSES`` holds ``observe``, ``act`` and ``admit``; ``CONDITION_STOP``, ``CONDITION_DRAIN`` and
    ``CONDITION_PAUSE`` are ``STOP``, ``DRAIN`` and ``PAUSE``, the names of their files; ``CONDITION_SAFE_MODE`` is a
    fourth string."""
    package = fx.load_package(monkeypatch=monkeypatch)
    stage = package.module(name=STAGE_MODULE, names=STAGE_RUNNABLE_NAMES)
    problems = stage_constant_problems(stage=stage)
    conditions = HostConditions(
        stop=stage.CONDITION_STOP,
        drain=stage.CONDITION_DRAIN,
        pause=stage.CONDITION_PAUSE,
        safe_mode=stage.CONDITION_SAFE_MODE,
    )
    domain = itertools.product(STAGE_CLASS_NAMES, condition_subsets(conditions=conditions.every()), EARLIER_FAILURES)
    for stage_class, held, earlier_failure in domain:
        expected = table_runnable(
            stage_class=stage_class, held=held, earlier_failure=earlier_failure, conditions=conditions
        )
        for given in (frozenset(held), tuple(held)):
            answer = stage.runnable(stage_class=stage_class, conditions=given, earlier_failure=earlier_failure)
            if not isinstance(answer, bool) or answer != expected:
                problems.append(
                    f"runnable({stage_class!r}, {given!r}, earlier failure {earlier_failure}) answered {answer!r}; "
                    f"the table says {expected} (design D9)"
                )
    assert not problems, LINE_FEED.join(problems)


# --- Design D2: the stage and command contracts (P-5.3) -------------------------------------------------------------
STAGE_PROBE_HEADER = '''"""A throwaway stages module of the keeper suite."""


def probe_run(*, tick):
    return None

'''
COMMAND_PROBE_HEADER = '''"""A throwaway commands module of the keeper suite."""


def probe_run(*, context, args):
    return 0


def probe_register(*, subparsers):
    parser = subparsers.add_parser(name={key!r})
    parser.set_defaults(handler=probe_run)

'''
CLI_MODULE = "cli"
NAME_STAGE = "STAGE"
NAME_CLASS = "CLASS"
NAME_ORDER = "ORDER"
NAME_RUN = "run"
NAME_COMMAND = "COMMAND"
NAME_REGISTER = "register"
COMMAND_MODULE_NAMES = (NAME_COMMAND, NAME_REGISTER, NAME_RUN)
COMMANDS_PACKAGE = f"{fx.PACKAGE}{MODULE_SEPARATOR}commands"
STATUS_COMMAND_MODULE = "commands.status"
VERB_STATUS = "status"
STAGE_CONTRACT_PROBE = ContractProbe(
    package="keeper_stage_probe",
    module=STAGE_MODULE,
    check="check_stage_module",
    header=STAGE_PROBE_HEADER,
    members={NAME_STAGE: "{key!r}", NAME_CLASS: repr(CLASS_OBSERVE), NAME_ORDER: "10", NAME_RUN: "probe_run"},
    wrong={NAME_STAGE: "7", NAME_CLASS: "'watch'", NAME_ORDER: "'10'", NAME_RUN: "'probe_run'"},
    keys=("{key}",),
)
COMMAND_CONTRACT_PROBE = ContractProbe(
    package="keeper_command_probe",
    module=CLI_MODULE,
    check="check_command_module",
    header=COMMAND_PROBE_HEADER,
    members={NAME_COMMAND: "{key!r}", NAME_REGISTER: "probe_register", NAME_RUN: "probe_run"},
    wrong={NAME_COMMAND: "7", NAME_REGISTER: "'probe_register'", NAME_RUN: "None"},
    keys=("{key}",),
)
CORE_CONTRACT_PROBES = (STAGE_CONTRACT_PROBE, COMMAND_CONTRACT_PROBE)


def shipped_command_problems(*, discovery: ModuleType, cli: ModuleType, status: ModuleType) -> List[str]:
    """The shipped ``fleet_keeper.commands`` keeps ``status`` and fails nothing; its check answers ``("status",)``."""
    discovered = discovery.discover(package=COMMANDS_PACKAGE, check=cli.check_command_module)
    kept = [module_label(module=module) for module in discovered.modules]
    expected = f"{fx.PACKAGE}{MODULE_SEPARATOR}{STATUS_COMMAND_MODULE}"
    problems = [] if expected in kept else [f"fleet_keeper.commands keeps {kept}, not {expected} (design D14)"]
    if discovered.failures:
        problems.append(f"fleet_keeper.commands fails discovery: {list(discovered.failures)}")
    keys = tuple(cli.check_command_module(module=status))
    if keys != (VERB_STATUS,):
        problems.append(f"check_command_module answers {keys} for the status command, not ({VERB_STATUS!r},)")
    return problems


def test_stage_and_command_contracts_refuse_a_miss(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.3 (AC-5.3, design D2), over throwaway packages: ``stage.check_stage_module`` and ``cli.check_command_module``
    accept a module meeting D2's contract and answer its key (``STAGE``; ``COMMAND``), and refuse, so discovery skips
    and reports, a module lacking any one member or holding a wrong one: a ``STAGE`` that is no string, a ``CLASS``
    outside ``STAGE_CLASSES``, an ``ORDER`` that is no ``int``, a ``run`` that is not callable; a ``COMMAND`` that is
    no string, a ``register`` or a ``run`` that is not callable. The shipped ``fleet_keeper.commands`` keeps ``status``
    and fails nothing."""
    package = fx.load_package(monkeypatch=monkeypatch)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    contracts = {
        probe.module: package.module(name=probe.module, names=(probe.check,)) for probe in CORE_CONTRACT_PROBES
    }
    status = package.module(name=STATUS_COMMAND_MODULE, names=COMMAND_MODULE_NAMES)
    root = tmp_path / CONTRACTS_ROOT_DIRNAME
    sources = {probe.package: probe_modules(probe=probe) for probe in CORE_CONTRACT_PROBES}
    for probe in CORE_CONTRACT_PROBES:
        fx.throwaway_package(root=root, name=probe.package, modules=sources[probe.package])
        package.restore_on_undo(name=probe.package)
    monkeypatch.syspath_prepend(path=str(root))
    problems: List[str] = []
    for probe in CORE_CONTRACT_PROBES:
        check = getattr(contracts[probe.module], probe.check)
        problems += contract_problems(discovery=discovery, check=check, probe=probe, modules=sources[probe.package])
    problems += shipped_command_problems(discovery=discovery, cli=contracts[CLI_MODULE], status=status)
    assert not problems, LINE_FEED.join(problems)


# --- Design D10: the issue cache and the fleet runs (P-4.1, P-4.3) --------------------------------------------------
STATE_MODULE = "state"
NAME_CACHE_FORMAT = "CACHE_FORMAT"
NAME_STATE_CURRENT_ISSUE = "STATE_CURRENT_ISSUE"
NAME_ISSUE_CACHE = "IssueCache"
NAME_FLEET_RUN = "FleetRun"
NAME_ISSUE_RECORD = "IssueRecord"
CACHE_NAMES = (NAME_CACHE_FORMAT, NAME_ISSUE_CACHE, NAME_FLEET_RUN, "load_cache", "write_cache")
FLEET_RUNS_NAMES = (NAME_STATE_CURRENT_ISSUE, NAME_FLEET_RUN, "fleet_runs")
NAME_CACHE_MISSING_ERROR = "CacheMissingError"
NAME_CACHE_UNREADABLE_ERROR = "CacheUnreadableError"
FLEET_RUN_HOOKLIB_NAMES = (
    "agent_state_dir",
    "ORCHESTRATOR_DIRNAME",
    "RUNS_DIRNAME",
    "RESUME_FILENAME",
    "STATE_MODE",
    "STATE_SESSION_ID",
    "STATE_PHASE",
    "STATE_PARKED_ON",
    "FLEET_MODE",
    "mode_is_fleet",
)
#: Design D10: the issue cache's file, its ``format`` and the keeper's own name of the run field it reads.
CACHE_FILENAME = "issues.json"
EVENTS_FILENAME = "events.jsonl"
CACHE_FORMAT_VALUE = 1
STATE_CURRENT_ISSUE_VALUE = "CURRENT_ISSUE"
CACHE_FIELD_FORMAT = "format"
CACHE_FIELD_FORGE = "forge"
CACHE_FIELD_READ_AT = "read_at"
CACHE_FIELD_ISSUES = "issues"
CACHE_FIELD_RUNS = "runs"
RUN_FIELD_SESSION = "session"
RUN_FIELD_ISSUE = "issue"
RUN_FIELD_PHASE = "phase"
RUN_FIELD_PARKED_ON = "parked_on"
FLEET_RUN_FIELDS = (RUN_FIELD_SESSION, RUN_FIELD_ISSUE, RUN_FIELD_PHASE, RUN_FIELD_PARKED_ON)
CACHE_DIRNAME = "cache"
#: ``hooklib.HEARTBEAT_FORMAT``, the format of ``read_at`` (``hooklib.utc_stamp``).
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
EARLIEST_STAMP = datetime(year=2020, month=1, day=1)
LATEST_STAMP = datetime(year=2040, month=12, day=31)
MAX_CACHE_TEXT = 12
#: The examples of a property that writes a file per example.
FILE_EXAMPLES = 100
#: A fleet run as the cache keeps it: its session, issue, phase and parked-on value.
RunSummary = Tuple[str, str, str, str]
#: A mode that is no fleet mode, and a spelling of the fleet mode ``hooklib.mode_is_fleet`` accepts (#104 design D3).
OTHER_MODE = "SINGLE_ISSUE"
FLEET_MODE_SPELLING = "single-issue-fleet"
RUNS_CHECKOUT_DIRNAME = "runs-checkout"


def cache_texts() -> st.SearchStrategy[str]:
    """Any text UTF-8 encodes, the empty string included."""
    return st.text(alphabet=st.characters(codec=TEXT_ENCODING), max_size=MAX_CACHE_TEXT)


def name_tuples(*, canonical: bool) -> st.SearchStrategy[Tuple[str, ...]]:
    """Label names or logins, each once: sorted when `canonical`, else in the order drawn."""
    names = st.lists(elements=cache_texts(), unique=True, max_size=MAX_NAMES)
    if canonical:
        return names.map(pack=lambda drawn: tuple(sorted(drawn)))
    return names.map(pack=lambda drawn: tuple(drawn))


def issue_summaries(*, canonical: bool) -> st.SearchStrategy[List[IssueSummary]]:
    """Issue lists, each number once: sorted by number with sorted names when `canonical`, else in the order drawn."""
    entry = st.tuples(
        st.integers(min_value=1, max_value=MAX_ISSUE_NUMBER),
        name_tuples(canonical=canonical),
        name_tuples(canonical=canonical),
        cache_texts(),
    )
    issues = st.lists(elements=entry, unique_by=lambda drawn: drawn[0], max_size=MAX_ENTRIES)
    if canonical:
        return issues.map(pack=lambda drawn: sorted(drawn, key=lambda issue: issue[0]))
    return issues


def run_summaries() -> st.SearchStrategy[List[RunSummary]]:
    """Fleet runs, each session once, sorted by session as ``fleet_runs`` answers them (design D10 step 2)."""
    run = st.tuples(cache_texts(), cache_texts(), cache_texts(), cache_texts())
    runs = st.lists(elements=run, unique_by=lambda drawn: drawn[0], max_size=MAX_ENTRIES)
    return runs.map(pack=lambda drawn: sorted(drawn, key=lambda summary: summary[0]))


def stamps() -> st.SearchStrategy[str]:
    """``read_at`` stamps, as ``hooklib.utc_stamp`` writes them."""
    moments = st.datetimes(min_value=EARLIEST_STAMP, max_value=LATEST_STAMP)
    return moments.map(pack=lambda moment: moment.strftime(STAMP_FORMAT))


def forge_names() -> st.SearchStrategy[str]:
    """The forge a cache names: GitHub's, or any text."""
    return st.one_of(st.just(value=GITHUB_FORGE), cache_texts())


def build_cache(
    *,
    state: ModuleType,
    forge: ModuleType,
    forge_name: str,
    read_at: str,
    issues: Sequence[IssueSummary],
    runs: Sequence[RunSummary],
) -> Any:
    """The ``IssueCache`` of `issues` (as ``forge.IssueRecord``) and `runs` (as ``FleetRun``), in their order."""
    records = tuple(
        forge.IssueRecord(number=number, labels=labels, assignees=assignees, updated_at=updated_at)
        for number, labels, assignees, updated_at in issues
    )
    fleet_runs = tuple(
        state.FleetRun(session=session, issue=issue, phase=phase, parked_on=parked_on)
        for session, issue, phase, parked_on in runs
    )
    return state.IssueCache(forge=forge_name, read_at=read_at, issues=records, runs=fleet_runs)


def expected_document(
    *, forge_name: str, read_at: str, issues: Sequence[IssueSummary], runs: Sequence[RunSummary]
) -> Dict[str, Any]:
    """``issues.json`` as design D10 shows it: its five members, the issues sorted by number, each with exactly its
    number, its sorted label names and logins and its update time, and each fleet run with exactly its four fields."""
    ordered = sorted(issues, key=lambda issue: issue[0])
    return {
        CACHE_FIELD_FORMAT: CACHE_FORMAT_VALUE,
        CACHE_FIELD_FORGE: forge_name,
        CACHE_FIELD_READ_AT: read_at,
        CACHE_FIELD_ISSUES: [
            {
                ANSWER_NUMBER: number,
                ANSWER_LABELS: sorted(labels),
                ANSWER_ASSIGNEES: sorted(assignees),
                ANSWER_UPDATED_AT: updated_at,
            }
            for number, labels, assignees, updated_at in ordered
        ],
        CACHE_FIELD_RUNS: [dict(zip(FLEET_RUN_FIELDS, run)) for run in runs],
    }


def with_key_orders(*, text: str) -> Tuple[Any, List[List[str]]]:
    """The JSON value of `text`, and the keys of each object it holds in the order the text gives them."""
    orders: List[List[str]] = []

    def keep(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
        orders.append([key for key, _ in pairs])
        return dict(pairs)

    return json.loads(s=text, object_pairs_hook=keep), orders


def fresh_cache_path(*, directory: Path, examples: Iterator[int]) -> Path:
    """``<directory>/<n>/issues.json`` for the next `n` of `examples`, in a new directory: each example writes its own
    file, because on Windows a write onto the file the previous example wrote can be refused and leave that file."""
    example_dir = directory / str(next(examples))
    example_dir.mkdir(parents=True)
    return example_dir / CACHE_FILENAME


def cache_file_problems(*, path: Path, expected: Dict[str, Any]) -> List[str]:
    """`path` holds exactly `expected`, every object's keys in sorted order (design D10: sorted keys)."""
    if not path.is_file():
        return [f"write_cache wrote no {path} (design D10 step 5)"]
    try:
        document, orders = with_key_orders(text=path.read_text(encoding=TEXT_ENCODING))
    except ValueError as error:
        return [f"{path} holds no JSON: {error}"]
    problems = [] if document == expected else [f"{path.name} holds {document!r}, not exactly {expected!r}"]
    unsorted = [order for order in orders if order != sorted(order)]
    if unsorted:
        problems.append(f"{path.name} holds objects whose keys are not sorted: {unsorted} (design D10)")
    return problems


@dataclass(frozen=True)
class RunFile:
    """One run file of the fleet-runs example: its run directory, its ``MODE`` and the four fields the cache keeps,
    ``parked_on`` None for a file without a ``PARKED_ON`` line."""

    run_id: str
    mode: str
    session: str
    issue: str
    phase: str
    parked_on: Optional[str]


def run_fields(*, hooklib: ModuleType, state: ModuleType, run: RunFile) -> Dict[str, str]:
    """The ``Name: value`` fields of `run`'s file, named as ``hooklib`` and ``state`` name them."""
    fields = {
        hooklib.STATE_MODE: run.mode,
        hooklib.STATE_SESSION_ID: run.session,
        state.STATE_CURRENT_ISSUE: run.issue,
        hooklib.STATE_PHASE: run.phase,
    }
    if run.parked_on is not None:
        fields[hooklib.STATE_PARKED_ON] = run.parked_on
    return fields


def fleet_run_cases(*, fleet_mode: str) -> Dict[str, Tuple[Tuple[RunFile, ...], Tuple[RunSummary, ...]]]:
    """Each set of run files and the fleet runs ``fleet_runs`` answers for it, in order (design D10 step 2): one run in
    fleet ``MODE`` and one not; two fleet runs whose directories are in the other order than their sessions, one in a
    spelling ``mode_is_fleet`` accepts and lacking ``PARKED_ON``."""
    return {
        "one fleet run and one not": (
            (
                RunFile(
                    run_id="run-fleet",
                    mode=fleet_mode,
                    session="session-fleet",
                    issue="107",
                    phase="PARKED",
                    parked_on="ci 4242",
                ),
                RunFile(
                    run_id="run-other",
                    mode=OTHER_MODE,
                    session="session-other",
                    issue="99",
                    phase="IMPLEMENT",
                    parked_on="answer",
                ),
            ),
            (("session-fleet", "107", "PARKED", "ci 4242"),),
        ),
        "two fleet runs out of session order": (
            (
                RunFile(
                    run_id="run-a",
                    mode=FLEET_MODE_SPELLING,
                    session="session-zeta",
                    issue="12",
                    phase="IMPLEMENT",
                    parked_on=None,
                ),
                RunFile(
                    run_id="run-b",
                    mode=fleet_mode,
                    session="session-alpha",
                    issue="7",
                    phase="PARKED",
                    parked_on="drain",
                ),
            ),
            (("session-alpha", "7", "PARKED", "drain"), ("session-zeta", "12", "IMPLEMENT", "")),
        ),
    }


def fleet_answer_problems(
    *, case: str, state: ModuleType, answer: Sequence[Any], expected: Sequence[RunSummary]
) -> List[str]:
    """`answer` is exactly the ``FleetRun`` entries of `expected`, in order."""
    wrong = [
        run
        for run in answer
        if not isinstance(run, state.FleetRun) or missing_members(value=run, names=FLEET_RUN_FIELDS)
    ]
    if wrong:
        return [f"{case}: fleet_runs answered {wrong!r}, no FleetRun with {FLEET_RUN_FIELDS} (design D10 step 2)"]
    shown = [tuple(getattr(run, field) for field in FLEET_RUN_FIELDS) for run in answer]
    if shown != list(expected):
        return [f"{case}: fleet_runs answered {shown}, not {list(expected)} (design D10 step 2)"]
    return []


def fleet_runs_problems(*, state: ModuleType, hooklib: ModuleType, tmp_path: Path) -> List[str]:
    """P-4.3's example (design D10 step 2): over each case of ``fleet_run_cases``, written with ``fx.write_run`` where
    D10 reads, ``fleet_runs`` answers that case's runs, and every run file is byte-equal afterwards."""
    layout = (fx.RUNS_DIRNAME, fx.RESUME_FILENAME)
    problems = [] if layout == (hooklib.RUNS_DIRNAME, hooklib.RESUME_FILENAME) else [f"write_run writes {layout}"]
    if state.STATE_CURRENT_ISSUE != STATE_CURRENT_ISSUE_VALUE:
        problems.append(f"STATE_CURRENT_ISSUE is {state.STATE_CURRENT_ISSUE!r}, not {STATE_CURRENT_ISSUE_VALUE!r}")
    if hooklib.mode_is_fleet(mode=OTHER_MODE) or not hooklib.mode_is_fleet(mode=FLEET_MODE_SPELLING):
        problems.append(f"hooklib.mode_is_fleet does not refuse {OTHER_MODE!r} and accept {FLEET_MODE_SPELLING!r}")
    for index, (case, (runs, expected)) in enumerate(fleet_run_cases(fleet_mode=hooklib.FLEET_MODE).items()):
        agent_state = hooklib.agent_state_dir(directory=tmp_path / f"{RUNS_CHECKOUT_DIRNAME}-{index}")
        for run in runs:
            fields = run_fields(hooklib=hooklib, state=state, run=run)
            fx.write_run(base=agent_state / hooklib.ORCHESTRATOR_DIRNAME, run_id=run.run_id, fields=fields)
        before = fx.tree_bytes(root=agent_state)
        answer = list(state.fleet_runs(base=agent_state))
        problems += fleet_answer_problems(case=case, state=state, answer=answer, expected=expected)
        if fx.tree_bytes(root=agent_state) != before:
            problems.append(f"{case}: fleet_runs changed the run files under {agent_state} (design D10 step 2)")
    return problems


def test_cache_holds_only_the_named_fields(tmp_path: Path) -> None:
    """P-4.3 (AC-4.3, design D10). Hypothesis over issue lists in any order: ``write_cache`` writes ``issues.json``
    holding exactly D10's five top-level members, its ``format`` ``CACHE_FORMAT`` (1), per issue exactly ``number``,
    ``labels``, ``assignees`` and ``updated_at``, sorted by number with the names sorted, and per fleet run exactly
    ``session``, ``issue``, ``phase`` and ``parked_on``, every object's keys sorted. Example: ``fleet_runs`` over one
    run in fleet ``MODE`` and one not answers exactly the first's ``SESSION_ID``, ``CURRENT_ISSUE``, ``PHASE`` and
    ``PARKED_ON``; over two fleet runs, one in another spelling ``hooklib.mode_is_fleet`` accepts and lacking
    ``PARKED_ON``, both, sorted by session, the missing field empty; the run files are byte-equal afterwards."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        state = package.module(name=STATE_MODULE, names=(*CACHE_NAMES, *FLEET_RUNS_NAMES))
        forge = package.module(name=FORGE_MODULE, names=(NAME_ISSUE_RECORD,))
        hooklib = package.hooks_module(name=fx.HOOKLIB, names=FLEET_RUN_HOOKLIB_NAMES)
        assert state.CACHE_FORMAT == CACHE_FORMAT_VALUE, (
            f"CACHE_FORMAT is {state.CACHE_FORMAT!r}, not the format {CACHE_FORMAT_VALUE} design D10 shows"
        )
        directory = tmp_path / CACHE_DIRNAME
        examples = itertools.count()

        @hypothesis.settings(max_examples=FILE_EXAMPLES, deadline=None)
        @hypothesis.given(
            forge_name=forge_names(), read_at=stamps(), issues=issue_summaries(canonical=False), runs=run_summaries()
        )
        @hypothesis.example(
            forge_name=GITHUB_FORGE,
            read_at="2026-12-31T12:00:00Z",
            issues=[(12, ("zeta", "alpha"), ("octocat", "hubot"), "2026-12-30T10:00:00Z"), (7, (), (), "")],
            runs=[("session-fleet", "107", "PARKED", "ci 4242")],
        )
        def the_fields(forge_name: str, read_at: str, issues: List[IssueSummary], runs: List[RunSummary]) -> None:
            cache = build_cache(
                state=state, forge=forge, forge_name=forge_name, read_at=read_at, issues=issues, runs=runs
            )
            path = fresh_cache_path(directory=directory, examples=examples)
            state.write_cache(path=path, cache=cache)
            expected = expected_document(forge_name=forge_name, read_at=read_at, issues=issues, runs=runs)
            problems = cache_file_problems(path=path, expected=expected)
            assert not problems, LINE_FEED.join(problems)

        the_fields()
        problems = fleet_runs_problems(state=state, hooklib=hooklib, tmp_path=tmp_path)
        assert not problems, LINE_FEED.join(problems)


def test_cache_round_trips(tmp_path: Path) -> None:
    """P-4.1 (AC-4.1, design D10), Hypothesis over issue caches as the keeper writes them (issues sorted by number,
    names sorted, runs sorted by session): ``load_cache(path=...)`` after ``write_cache(path=..., cache=c)`` answers an
    ``IssueCache`` equal to ``c``."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        state = package.module(name=STATE_MODULE, names=CACHE_NAMES)
        forge = package.module(name=FORGE_MODULE, names=(NAME_ISSUE_RECORD,))
        directory = tmp_path / CACHE_DIRNAME
        examples = itertools.count()

        @hypothesis.settings(max_examples=FILE_EXAMPLES, deadline=None)
        @hypothesis.given(
            forge_name=forge_names(), read_at=stamps(), issues=issue_summaries(canonical=True), runs=run_summaries()
        )
        @hypothesis.example(forge_name=GITHUB_FORGE, read_at="2026-12-31T12:00:00Z", issues=[], runs=[])
        @hypothesis.example(
            forge_name=GITHUB_FORGE,
            read_at="2026-12-31T12:00:00Z",
            issues=[(7, ("alpha", "zeta"), ("octocat",), "2026-12-30T10:00:00Z")],
            runs=[("session-alpha", "7", "IMPLEMENT", ""), ("session-zeta", "", "", "")],
        )
        def the_round_trip(forge_name: str, read_at: str, issues: List[IssueSummary], runs: List[RunSummary]) -> None:
            cache = build_cache(
                state=state, forge=forge, forge_name=forge_name, read_at=read_at, issues=issues, runs=runs
            )
            path = fresh_cache_path(directory=directory, examples=examples)
            state.write_cache(path=path, cache=cache)
            loaded = state.load_cache(path=path)
            assert isinstance(loaded, state.IssueCache) and loaded == cache, (
                f"load_cache(write_cache(c)) is {loaded!r}, not c = {cache!r} (design P-4.1)"
            )

        the_round_trip()


#: The valid cache the refusals of ``test_load_cache_refuses`` are made from, one issue and one fleet run.
VALID_STAMP = "2026-12-31T12:00:00Z"
VALID_ISSUE: Mapping[str, Any] = {
    ANSWER_NUMBER: 7,
    ANSWER_LABELS: ["alpha", "zeta"],
    ANSWER_ASSIGNEES: ["octocat"],
    ANSWER_UPDATED_AT: "2026-12-30T10:00:00Z",
}
VALID_RUN: Mapping[str, Any] = {
    RUN_FIELD_SESSION: "session-fleet",
    RUN_FIELD_ISSUE: "107",
    RUN_FIELD_PHASE: "PARKED",
    RUN_FIELD_PARKED_ON: "ci 4242",
}
#: Bytes that are no UTF-8.
NOT_UTF8 = b"\xff\xfe{"
REFUSED_CACHES_DIRNAME = "refused-caches"
VALID_CACHE_DIRNAME = "valid"
ABSENT_CACHE_DIRNAME = "absent"
#: What ``cache_variant`` reads as "remove the member".
REMOVED = object()
#: Where a member lies in a cache document: keys and list indexes from the top.
MemberPath = Tuple[Any, ...]
FIRST_ISSUE: MemberPath = (CACHE_FIELD_ISSUES, 0)
FIRST_RUN: MemberPath = (CACHE_FIELD_RUNS, 0)


def valid_cache_document() -> Dict[str, Any]:
    """The valid cache as ``write_cache`` writes it: D10's five members, ``VALID_ISSUE`` and ``VALID_RUN``."""
    return {
        CACHE_FIELD_FORMAT: CACHE_FORMAT_VALUE,
        CACHE_FIELD_FORGE: GITHUB_FORGE,
        CACHE_FIELD_READ_AT: VALID_STAMP,
        CACHE_FIELD_ISSUES: [dict(VALID_ISSUE)],
        CACHE_FIELD_RUNS: [dict(VALID_RUN)],
    }


def cache_bytes(*, value: Any) -> bytes:
    """`value` as a cache file's bytes."""
    return json.dumps(obj=value).encode(encoding=TEXT_ENCODING)


def cache_variant(*, path: MemberPath, value: Any = REMOVED) -> bytes:
    """The valid cache with the member at `path` removed, or set to `value`, as a file's bytes."""
    document: Any = valid_cache_document()
    holder = document
    for step in path[:-1]:
        holder = holder[step]
    if value is REMOVED:
        del holder[path[-1]]
    else:
        holder[path[-1]] = value
    return cache_bytes(value=document)


def cache_refusals() -> Dict[str, bytes]:
    """Each file ``load_cache`` refuses with ``CacheUnreadableError`` (design D10 step 3): no JSON, another ``format``,
    a missing or mistyped list, and an issue or a run entry with a field missing, extra or mistyped."""
    refusals: Dict[str, bytes] = {
        "no JSON": NOT_JSON.encode(encoding=TEXT_ENCODING),
        "no UTF-8": NOT_UTF8,
        "a list": cache_bytes(value=[valid_cache_document()]),
        "another format": cache_variant(path=(CACHE_FIELD_FORMAT,), value=CACHE_FORMAT_VALUE + 1),
        "a format that is a string": cache_variant(path=(CACHE_FIELD_FORMAT,), value=str(CACHE_FORMAT_VALUE)),
        "no format": cache_variant(path=(CACHE_FIELD_FORMAT,)),
        "no issues": cache_variant(path=(CACHE_FIELD_ISSUES,)),
        "no runs": cache_variant(path=(CACHE_FIELD_RUNS,)),
        "issues that are an object": cache_variant(path=(CACHE_FIELD_ISSUES,), value={}),
        "runs that are a string": cache_variant(path=(CACHE_FIELD_RUNS,), value=RUN_FIELD_SESSION),
        "an issue that is no object": cache_variant(path=FIRST_ISSUE, value=7),
        "a run that is no object": cache_variant(path=FIRST_RUN, value=[VALID_RUN[RUN_FIELD_SESSION]]),
        "an issue with a title": cache_variant(path=(*FIRST_ISSUE, ANSWER_TITLE), value="a title"),
        "a run with a mode": cache_variant(path=(*FIRST_RUN, FIELD_MODE), value=OTHER_MODE),
        "a number that is a string": cache_variant(path=(*FIRST_ISSUE, ANSWER_NUMBER), value="7"),
        "a number that is a bool": cache_variant(path=(*FIRST_ISSUE, ANSWER_NUMBER), value=True),
        "labels that are a string": cache_variant(path=(*FIRST_ISSUE, ANSWER_LABELS), value="alpha"),
        "a label that is a number": cache_variant(path=(*FIRST_ISSUE, ANSWER_LABELS), value=[7]),
        "a label that is an object": cache_variant(path=(*FIRST_ISSUE, ANSWER_LABELS), value=[{LABEL_NAME: "alpha"}]),
        "an assignee that is null": cache_variant(path=(*FIRST_ISSUE, ANSWER_ASSIGNEES), value=[None]),
        "an updated_at that is a number": cache_variant(path=(*FIRST_ISSUE, ANSWER_UPDATED_AT), value=7),
        "a session that is a number": cache_variant(path=(*FIRST_RUN, RUN_FIELD_SESSION), value=7),
        "a parked_on that is null": cache_variant(path=(*FIRST_RUN, RUN_FIELD_PARKED_ON), value=None),
    }
    for field in ISSUE_RECORD_FIELDS:
        refusals[f"an issue without {field}"] = cache_variant(path=(*FIRST_ISSUE, field))
    for field in FLEET_RUN_FIELDS:
        refusals[f"a run without {field}"] = cache_variant(path=(*FIRST_RUN, field))
    return refusals


def cache_file(*, directory: Path, content: bytes) -> Path:
    """``<directory>/issues.json`` holding `content`."""
    directory.mkdir(parents=True)
    path = directory / CACHE_FILENAME
    path.write_bytes(data=content)
    return path


def valid_load_problems(*, state: ModuleType, forge: ModuleType, path: Path) -> List[str]:
    """``load_cache`` of the valid cache answers its ``IssueCache``."""
    issue = forge.IssueRecord(
        number=VALID_ISSUE[ANSWER_NUMBER],
        labels=tuple(VALID_ISSUE[ANSWER_LABELS]),
        assignees=tuple(VALID_ISSUE[ANSWER_ASSIGNEES]),
        updated_at=VALID_ISSUE[ANSWER_UPDATED_AT],
    )
    run = state.FleetRun(**{field: VALID_RUN[field] for field in FLEET_RUN_FIELDS})
    expected = state.IssueCache(forge=GITHUB_FORGE, read_at=VALID_STAMP, issues=(issue,), runs=(run,))
    try:
        loaded = state.load_cache(path=path)
    except Exception as error:
        return [f"load_cache refused the valid cache {path}: {type(error).__name__}: {error}"]
    return [] if loaded == expected else [f"load_cache of the valid cache answered {loaded!r}, not {expected!r}"]


def load_refusal_problems(
    *, case: str, state: ModuleType, path: Path, refusal: Type[BaseException], other: Type[BaseException]
) -> List[str]:
    """``load_cache`` of `path` raises `refusal`, and not `other`."""
    try:
        loaded = state.load_cache(path=path)
    except refusal as error:
        if isinstance(error, other):
            return [f"{case}: load_cache raised {type(error).__name__}, which is also a {other.__name__}"]
        return []
    except Exception as error:
        return [f"{case}: load_cache raised {type(error).__name__}: {error}, not {refusal.__name__} (design D10)"]
    return [f"{case}: load_cache answered {loaded!r}, not {refusal.__name__} (design D10 step 3)"]


def test_load_cache_refuses(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Design D10 step 3 (AC-4.1): ``load_cache`` answers the valid cache's ``IssueCache``; an absent file raises
    ``CacheMissingError``; a file that is no JSON or no UTF-8, a list, another ``format``, a missing or mistyped
    ``issues`` or ``runs``, and an entry with a field missing, extra or mistyped (a ``bool`` number among them) each
    raise ``CacheUnreadableError``, each error a ``KeeperError`` and neither the other."""
    package = fx.load_package(monkeypatch=monkeypatch)
    state = package.module(name=STATE_MODULE, names=CACHE_NAMES)
    forge = package.module(name=FORGE_MODULE, names=(NAME_ISSUE_RECORD,))
    errors = package.module(
        name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_CACHE_MISSING_ERROR, NAME_CACHE_UNREADABLE_ERROR)
    )
    problems = subclass_problems(errors=errors, names=(NAME_CACHE_MISSING_ERROR, NAME_CACHE_UNREADABLE_ERROR))
    if state.CACHE_FORMAT != CACHE_FORMAT_VALUE:
        problems.append(f"CACHE_FORMAT is {state.CACHE_FORMAT!r}, not {CACHE_FORMAT_VALUE} (design D10)")
    missing, unreadable = errors.CacheMissingError, errors.CacheUnreadableError
    root = tmp_path / REFUSED_CACHES_DIRNAME
    valid = cache_file(directory=root / VALID_CACHE_DIRNAME, content=cache_bytes(value=valid_cache_document()))
    problems += valid_load_problems(state=state, forge=forge, path=valid)
    absent = root / ABSENT_CACHE_DIRNAME / CACHE_FILENAME
    problems += load_refusal_problems(case="no file", state=state, path=absent, refusal=missing, other=unreadable)
    for index, (case, content) in enumerate(cache_refusals().items()):
        path = cache_file(directory=root / str(index), content=content)
        problems += load_refusal_problems(case=case, state=state, path=path, refusal=unreadable, other=missing)
    assert not problems, LINE_FEED.join(problems)


# --- Design D14: the command line and ``status`` (P-2.7) ------------------------------------------------------------
NAME_EXIT_OK = "EXIT_OK"
NAME_EXIT_FAILED = "EXIT_FAILED"
NAME_EXIT_USAGE = "EXIT_USAGE"
NAME_EXIT_BUSY = "EXIT_BUSY"
EXIT_NAMES = (NAME_EXIT_OK, NAME_EXIT_FAILED, NAME_EXIT_USAGE, NAME_EXIT_BUSY)
CLI_NAMES = ("main", "CommandContext", "check_command_module", *EXIT_NAMES)
#: Design D14: the exit codes, ``EXIT_BUSY`` that of ``suite_semaphore``.
SUITE_SEMAPHORE_MODULE = "suite_semaphore"
SUITE_SEMAPHORE_BUSY = 75
EXPECTED_EXIT_CODES: Mapping[str, int] = {
    NAME_EXIT_OK: 0,
    NAME_EXIT_FAILED: 1,
    NAME_EXIT_USAGE: 2,
    NAME_EXIT_BUSY: SUITE_SEMAPHORE_BUSY,
}
NAME_TRY_LOCK = "try_lock"
NAME_DEFAULT_HOST_ROOT = "default_host_root"
NAME_INSTALLED_HOOKS = "InstalledHooks"
ATTRIBUTE_HOME = "home"
STATUS_HOOKLIB_NAMES = (
    "utc_stamp",
    "agent_state_dir",
    "ORCHESTRATOR_DIRNAME",
    "STATE_MODE",
    "STATE_SESSION_ID",
    "FLEET_MODE",
    "HostRootUnavailableError",
    NAME_DEFAULT_HOST_ROOT,
)
JSON_OPTION = "--json"
JSON_KEEPER = "keeper"
JSON_HEARTBEAT = "heartbeat"
JSON_CONDITIONS = "conditions"
JSON_STATUS = "status"
STATUS_JSON_KEYS = (JSON_KEEPER, JSON_HEARTBEAT, JSON_CONDITIONS, JSON_STATUS)
#: The plain lines, by their names read without case and with ``_`` and ``-`` as spaces (design D14).
LINE_KEEPER = "keeper"
LINE_MODE = "mode"
LINE_CONDITIONS = "conditions"
LINE_LAST_TICK = "last tick"
LINE_IDLE = "idle"
LINE_PROJECT = "project"
PLAIN_SEPARATOR = ": "
NAME_SPACING = r"[\s_-]+"
SPACE = " "
TOKEN_SEPARATORS = r"[\s,;:=()\[\]{}'\"]+"
TRUE_WORDS = ("true", "yes")
LIVENESS_WORDS = (LIVE_RUNNING, LIVE_STALE, LIVE_STOPPED, LIVE_ABSENT)
MODE_WORDS = (MODE_RUNNING, MODE_SAFE, MODE_STOPPED)
#: The snapshot's ``last_tick`` and what the full host root's snapshot holds that a default never would.
FIELD_LAST_TICK = "last_tick"
FIELD_STARTED_AT = "started_at"
FIELD_OUTCOME = "outcome"
FIELD_CONDITIONS = "conditions"
FIELD_IDLE = "idle"
FIELD_PROJECTS = "projects"
FIELD_AVAILABLE = "available"
FIELD_FORGE = "forge"
FIELD_STATE = "state"
FIELD_OPEN_ISSUES = "open_issues"
FIELD_FLEET_RUNS = "fleet_runs"
FIELD_REASON = "reason"
HEARTBEAT_COPY = "copy"
HEARTBEAT_RELEASE = "release"
SNAPSHOT_RELEASE = "v2026.12.31"
LAST_TICK_STARTED = "2026-12-31T11:59:00Z"
LAST_TICK_OUTCOME = "failing"
STATE_REBUILT = "rebuilt"
STATE_UNAVAILABLE = "unavailable"
#: The condition the snapshot names, and the one whose file exists: status reports the file's alone.
SNAPSHOT_CONDITION = "PAUSE"
FILE_CONDITION = "DRAIN"
STATUS_PROJECT_DIRNAME = "status-project"
GONE_DIRNAME = "gone"
FULL_ROOT_DIRNAME = "full-host-root"
FAKE_HOME_DIRNAME = "home"
RELATIVE_HOST_ROOT = "relative-host-root"
UNAVAILABLE_MESSAGE = "the home directory cannot be resolved (a double of the keeper suite)"
EVERY_ENTRY = "*"
#: A ``rebuilt`` record of a project's event log (design D10 step 6).
EVENT_FIELD_AT = "at"
EVENT_FIELD_KIND = "kind"
EVENT_FIELD_CAUSE = "cause"
REBUILT_EVENT: Mapping[str, str] = {
    EVENT_FIELD_AT: VALID_STAMP,
    EVENT_FIELD_KIND: STATE_REBUILT,
    FIELD_KEEPER_ID: KEEPER_ID,
    EVENT_FIELD_CAUSE: "missing",
}
#: Each host root a ``status`` reads beside the full one: its directory, the heartbeat file's text (None: no host
#: root at all), the liveness due and whether ``--json`` is checked whole (else its ``keeper`` alone).
LivenessScenario = Tuple[str, Optional[str], str, bool]
LIVENESS_SCENARIOS: Mapping[str, LivenessScenario] = {
    "no host root": ("absent-host-root", None, LIVE_ABSENT, True),
    "a heartbeat that is no JSON": ("garbled-host-root", NOT_JSON, LIVE_STALE, False),
    "a heartbeat of JSON null": ("null-host-root", json.dumps(obj=None), LIVE_STALE, False),
}
#: ``status --json`` with no host root at all: no heartbeat, no condition, no snapshot.
EMPTY_STATUS_JSON: Mapping[str, Any] = {
    JSON_KEEPER: LIVE_ABSENT,
    JSON_HEARTBEAT: None,
    JSON_CONDITIONS: [],
    JSON_STATUS: None,
}


class ForbiddenCall:
    """A double of a callable a row forbids: it records each call and raises, so the row fails even when the caller
    absorbs the exception."""

    def __init__(self, *, name: str) -> None:
        self.name = name
        self.calls: List[ProcessCall] = []

    def __call__(self, *arguments: Any, **keywords: Any) -> Any:
        self.calls.append(ProcessCall(arguments=arguments, keywords=dict(keywords)))
        raise AssertionError(f"{self.name} was called with {arguments} {keywords} (design D14: status reads only)")


@dataclass(frozen=True)
class MainRun:
    """One ``cli.main`` call: the code it answered, or the code of the ``SystemExit`` it raised (`exited`), and what it
    wrote to standard output and standard error."""

    code: Any
    exited: bool
    out: str
    err: str


def run_main(*, cli: ModuleType, hooks: Any, argv: Sequence[str], capsys: pytest.CaptureFixture[str]) -> MainRun:
    """``cli.main(argv=..., hooks=..., scripts_dir=...)`` with this checkout's scripts directory, output captured."""
    capsys.readouterr()
    try:
        code = cli.main(argv=list(argv), hooks=hooks, scripts_dir=fx.SCRIPTS_DIR)
    except SystemExit as stopped:
        captured = capsys.readouterr()
        return MainRun(code=stopped.code, exited=True, out=captured.out, err=captured.err)
    captured = capsys.readouterr()
    return MainRun(code=code, exited=False, out=captured.out, err=captured.err)


def main_exit_problems(*, label: str, run: MainRun, expected: int, usage: bool = False) -> List[str]:
    """`run` answered `expected`; a usage error (`usage`) may raise argparse's ``SystemExit`` with it instead."""
    if run.exited and not usage:
        return [f"{label}: cli.main raised SystemExit({run.code!r}) instead of answering {expected}: {run.err!r}"]
    if run.code != expected:
        return [f"{label}: cli.main exited {run.code!r}, not {expected}; standard error {run.err!r}"]
    return []


def line_name(*, name: str) -> str:
    """A plain line's name without case, ``_`` and ``-`` read as spaces."""
    return re.sub(pattern=NAME_SPACING, repl=SPACE, string=name.strip().lower())


def plain_items(*, text: str) -> Dict[str, List[str]]:
    """The values of the ``Name: value`` lines of `text`, by name, in order."""
    items: Dict[str, List[str]] = {}
    for line in text.splitlines():
        name, separator, value = line.partition(PLAIN_SEPARATOR)
        if separator and name.strip():
            items.setdefault(line_name(name=name), []).append(value.strip())
    return items


def value_tokens(*, value: str) -> List[str]:
    """The words of a line's value, without case."""
    return [token.lower() for token in re.split(pattern=TOKEN_SEPARATORS, string=value) if token]


def single_value(*, items: Mapping[str, List[str]], name: str, label: str) -> Tuple[Optional[str], List[str]]:
    """The value of the one `name` line, and a problem when there is not exactly one."""
    values = items.get(name, [])
    if len(values) != 1:
        return None, [f"{label}: status wrote {len(values)} {name!r} lines, not one: {values} (design D14)"]
    return values[0], []


def words_problems(*, label: str, name: str, value: str, words: Sequence[str], expected: str) -> List[str]:
    """The `name` line's value names `expected` and no other of `words`."""
    named = sorted(set(value_tokens(value=value)) & set(words))
    return (
        [] if named == [expected] else [f"{label}: the {name!r} line {value!r} names {named}, not {expected!r} alone"]
    )


def keeper_line_problems(*, label: str, items: Mapping[str, List[str]], liveness: str) -> List[str]:
    """The one ``keeper`` line names `liveness`, and no ``project`` line is written."""
    value, problems = single_value(items=items, name=LINE_KEEPER, label=label)
    if value is not None:
        problems += words_problems(label=label, name=LINE_KEEPER, value=value, words=LIVENESS_WORDS, expected=liveness)
    if items.get(LINE_PROJECT):
        problems.append(f"{label}: status wrote the project lines {items[LINE_PROJECT]} with no snapshot")
    return problems


def project_line_problems(*, label: str, items: Mapping[str, List[str]], entries: Sequence[Any]) -> List[str]:
    """One ``project`` line per entry, in order, each naming the entry's directory and state."""
    values = items.get(LINE_PROJECT, [])
    if len(values) != len(entries):
        return [f"{label}: status wrote the project lines {values}, not one per project of the snapshot {entries}"]
    return [
        f"{label}: the project line {value!r} lacks the directory {entry[FIELD_DIRECTORY]!r} or the state "
        f"{entry[FIELD_STATE]!r}"
        for value, entry in zip(values, entries)
        if entry[FIELD_DIRECTORY] not in value or entry[FIELD_STATE] not in value_tokens(value=value)
    ]


def keeper_value_problems(*, label: str, value: str, safe_mode: str) -> List[str]:
    """The full host root's ``keeper`` line: ``running`` and the heartbeat's ``keeper_id``."""
    problems = words_problems(label=label, name=LINE_KEEPER, value=value, words=LIVENESS_WORDS, expected=LIVE_RUNNING)
    if KEEPER_ID not in value:
        problems.append(f"{label}: the keeper line {value!r} does not name the heartbeat's {KEEPER_ID!r}")
    return problems


def mode_value_problems(*, label: str, value: str, safe_mode: str) -> List[str]:
    """The full host root's ``mode`` line: the snapshot's ``safe``."""
    return words_problems(label=label, name=LINE_MODE, value=value, words=MODE_WORDS, expected=MODE_SAFE)


def conditions_value_problems(*, label: str, value: str, safe_mode: str) -> List[str]:
    """The full host root's ``conditions`` line: the DRAIN file's condition alone, not the snapshot's PAUSE and not
    `safe_mode`, which has no file."""
    files = [name.lower() for name in CONDITION_NAMES]
    problems = words_problems(
        label=label, name=LINE_CONDITIONS, value=value, words=files, expected=FILE_CONDITION.lower()
    )
    if safe_mode.lower() in value.lower():
        problems.append(f"{label}: the conditions line {value!r} names {safe_mode!r}, which has no file")
    return problems


def last_tick_value_problems(*, label: str, value: str, safe_mode: str) -> List[str]:
    """The full host root's ``last tick`` line: the snapshot's last tick's outcome and start."""
    if LAST_TICK_OUTCOME in value_tokens(value=value) and LAST_TICK_STARTED in value:
        return []
    return [f"{label}: the last tick line {value!r} lacks {LAST_TICK_OUTCOME!r} or {LAST_TICK_STARTED}"]


def idle_value_problems(*, label: str, value: str, safe_mode: str) -> List[str]:
    """The full host root's ``idle`` line: the snapshot's true."""
    first = (value_tokens(value=value) or [""])[0]
    return [] if first in TRUE_WORDS else [f"{label}: the idle line {value!r} is not one of {TRUE_WORDS}"]


#: The check of each line the full host root's plain report writes once.
FULL_LINE_CHECKS: Mapping[str, Callable[..., List[str]]] = {
    LINE_KEEPER: keeper_value_problems,
    LINE_MODE: mode_value_problems,
    LINE_CONDITIONS: conditions_value_problems,
    LINE_LAST_TICK: last_tick_value_problems,
    LINE_IDLE: idle_value_problems,
}


def full_plain_problems(*, label: str, text: str, safe_mode: str, snapshot: Mapping[str, Any]) -> List[str]:
    """The plain report of the full host root: each line of ``FULL_LINE_CHECKS`` once, as its check says, and one
    ``project`` line per project of the snapshot."""
    items = plain_items(text=text)
    problems: List[str] = []
    for name, check in FULL_LINE_CHECKS.items():
        value, missing = single_value(items=items, name=name, label=label)
        problems += missing
        if value is not None:
            problems += check(label=label, value=value, safe_mode=safe_mode)
    return problems + project_line_problems(label=label, items=items, entries=snapshot[FIELD_PROJECTS])


def json_problems(*, label: str, text: str, expected: Mapping[str, Any]) -> List[str]:
    """``status --json`` wrote one object of exactly ``STATUS_JSON_KEYS``, holding each value of `expected`."""
    try:
        document = json.loads(s=text)
    except ValueError:
        return [f"{label}: status --json wrote {text!r}, no JSON"]
    if not isinstance(document, dict) or sorted(document) != sorted(STATUS_JSON_KEYS):
        return [f"{label}: status --json wrote {document!r}, not an object of exactly {STATUS_JSON_KEYS} (design D14)"]
    return [
        f"{label}: status --json {key} is {document[key]!r}, not {value!r}"
        for key, value in expected.items()
        if document[key] != value
    ]


def status_project(*, paths: ModuleType, hooklib: ModuleType, project: Path) -> None:
    """A registered checkout with fleet state: ``.git``, an issue cache and an event log in its fleet state directory,
    and one fleet run file."""
    (project / GIT_DIRNAME).mkdir(parents=True)
    state_dir = paths.project_state_dir(framework_root=project)
    state_dir.mkdir(parents=True)
    (state_dir / CACHE_FILENAME).write_bytes(data=cache_bytes(value=valid_cache_document()))
    (state_dir / EVENTS_FILENAME).write_text(data=f"{json.dumps(obj=REBUILT_EVENT)}{LINE_FEED}", encoding=TEXT_ENCODING)
    fields = {hooklib.STATE_MODE: hooklib.FLEET_MODE, hooklib.STATE_SESSION_ID: VALID_RUN[RUN_FIELD_SESSION]}
    fx.write_run(
        base=hooklib.agent_state_dir(directory=project) / hooklib.ORCHESTRATOR_DIRNAME, run_id="run", fields=fields
    )


def status_entries(*, project: Path, gone: Path) -> List[Dict[str, Any]]:
    """The projects of the full host root's snapshot: the checkout, rebuilt, and a directory that is gone."""
    return [
        {
            FIELD_DIRECTORY: str(project),
            FIELD_AVAILABLE: True,
            FIELD_FORGE: GITHUB_FORGE,
            FIELD_STATE: STATE_REBUILT,
            FIELD_OPEN_ISSUES: 1,
            FIELD_FLEET_RUNS: 1,
            FIELD_REASON: "",
        },
        {
            FIELD_DIRECTORY: str(gone),
            FIELD_AVAILABLE: False,
            FIELD_FORGE: None,
            FIELD_STATE: STATE_UNAVAILABLE,
            FIELD_OPEN_ISSUES: 0,
            FIELD_FLEET_RUNS: 0,
            FIELD_REASON: "no .git",
        },
    ]


def full_host_root(
    *, paths: ModuleType, hooklib: ModuleType, root: Path, project: Path, gone: Path
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """The full host root: a live heartbeat, a ``safe`` snapshot naming PAUSE, a failing last tick, ``idle`` true and
    two projects, the DRAIN file, and the project's record. Answers the heartbeat and the snapshot as written."""
    host_paths = paths.HostPaths(root=root)
    host_paths.create_directories()
    heartbeat = {
        **beat(beat_at=hooklib.utc_stamp()),
        FIELD_PID: FIRST_PID,
        HEARTBEAT_COPY: str(project),
        HEARTBEAT_RELEASE: SNAPSHOT_RELEASE,
    }
    host_paths.heartbeat.write_text(data=json.dumps(obj=heartbeat), encoding=TEXT_ENCODING)
    snapshot = status_sample(mode=MODE_SAFE)
    snapshot[FIELD_CONDITIONS] = [SNAPSHOT_CONDITION]
    snapshot[FIELD_LAST_TICK] = {
        **snapshot[FIELD_LAST_TICK],
        FIELD_STARTED_AT: LAST_TICK_STARTED,
        FIELD_OUTCOME: LAST_TICK_OUTCOME,
    }
    snapshot[FIELD_IDLE] = True
    snapshot[FIELD_PROJECTS] = status_entries(project=project, gone=gone)
    host_paths.status.write_text(data=json.dumps(obj=snapshot), encoding=TEXT_ENCODING)
    host_paths.condition_file(name=FILE_CONDITION).write_text(data="", encoding=TEXT_ENCODING)
    record = json.dumps(obj={RECORD_FIELD_PROJECT: str(project)})
    host_paths.project_record(directory=project).write_text(data=record, encoding=TEXT_ENCODING)
    return heartbeat, snapshot


def liveness_root(*, paths: ModuleType, root: Path, heartbeat_text: Optional[str]) -> None:
    """A host root holding the heartbeat text alone; for None, no host root at all."""
    if heartbeat_text is None:
        return
    host_paths = paths.HostPaths(root=root)
    host_paths.create_directories()
    host_paths.heartbeat.write_text(data=heartbeat_text, encoding=TEXT_ENCODING)


def tree_listing(*, root: Path) -> Tuple[Dict[str, bytes], Tuple[str, ...]]:
    """Every file under `root` with its bytes, and every directory under it."""
    directories = sorted(path.relative_to(root).as_posix() for path in root.rglob(pattern=EVERY_ENTRY) if path.is_dir())
    return fx.tree_bytes(root=root), tuple(directories)


def listing_problems(
    *, root: Path, before: Tuple[Dict[str, bytes], Tuple[str, ...]], after: Tuple[Dict[str, bytes], Tuple[str, ...]]
) -> List[str]:
    """Nothing under `root` was added, removed or rewritten between `before` and `after`."""
    (files_before, directories_before), (files_after, directories_after) = before, after
    added = sorted({*files_after, *directories_after} - {*files_before, *directories_before})
    removed = sorted({*files_before, *directories_before} - {*files_after, *directories_after})
    rewritten = sorted(name for name in set(files_before) & set(files_after) if files_before[name] != files_after[name])
    if added or removed or rewritten:
        return [f"status changed {root}: added {added}, removed {removed}, rewritten {rewritten} (design P-2.7)"]
    return []


def exit_code_problems(*, cli: ModuleType, suite_semaphore: ModuleType) -> List[str]:
    """Design D14's exit codes, ``EXIT_BUSY`` that of ``suite_semaphore``."""
    codes = {name: getattr(cli, name) for name in EXIT_NAMES}
    problems = [] if codes == dict(EXPECTED_EXIT_CODES) else [f"the exit codes are {codes}, not {EXPECTED_EXIT_CODES}"]
    busy = getattr(suite_semaphore, NAME_EXIT_BUSY, None)
    if busy != SUITE_SEMAPHORE_BUSY:
        problems.append(f"suite_semaphore.EXIT_BUSY is {busy!r}, not {SUITE_SEMAPHORE_BUSY}")
    return problems


@dataclass(frozen=True)
class StatusReads:
    """What ``status`` runs with for one host root: the command line, the hooks, the captured output and the root."""

    cli: ModuleType
    hooks: Any
    capsys: pytest.CaptureFixture[str]
    root: Path

    def run(self, *, as_json: bool) -> MainRun:
        """``status`` with ``--host-root`` this root, plain or with ``--json``."""
        argv = [HOST_ROOT_OPTION, str(self.root), VERB_STATUS, *([JSON_OPTION] if as_json else [])]
        return run_main(cli=self.cli, hooks=self.hooks, argv=argv, capsys=self.capsys)


def full_scenario_problems(
    *, reads: StatusReads, safe_mode: str, heartbeat: Mapping[str, Any], snapshot: Mapping[str, Any]
) -> List[str]:
    """``status`` over the full host root: both forms exit ``EXIT_OK``; the plain report as ``full_plain_problems``
    reads it; ``--json`` the liveness ``running``, the heartbeat and the snapshot as written, and DRAIN alone."""
    plain = reads.run(as_json=False)
    problems = main_exit_problems(label="full, plain", run=plain, expected=EXPECTED_EXIT_CODES[NAME_EXIT_OK])
    problems += full_plain_problems(label="full, plain", text=plain.out, safe_mode=safe_mode, snapshot=snapshot)
    as_json = reads.run(as_json=True)
    problems += main_exit_problems(label="full, --json", run=as_json, expected=EXPECTED_EXIT_CODES[NAME_EXIT_OK])
    expected = {
        JSON_KEEPER: LIVE_RUNNING,
        JSON_HEARTBEAT: dict(heartbeat),
        JSON_CONDITIONS: [FILE_CONDITION],
        JSON_STATUS: dict(snapshot),
    }
    return problems + json_problems(label="full, --json", text=as_json.out, expected=expected)


def liveness_scenario_problems(*, case: str, reads: StatusReads, liveness: str, whole: bool) -> List[str]:
    """``status`` over one of ``LIVENESS_SCENARIOS``: both forms exit ``EXIT_OK`` and name `liveness`, the plain form
    writes no project line, and ``--json`` is ``EMPTY_STATUS_JSON`` when `whole`."""
    plain = reads.run(as_json=False)
    problems = main_exit_problems(label=f"{case}, plain", run=plain, expected=EXPECTED_EXIT_CODES[NAME_EXIT_OK])
    problems += keeper_line_problems(label=f"{case}, plain", items=plain_items(text=plain.out), liveness=liveness)
    as_json = reads.run(as_json=True)
    problems += main_exit_problems(label=f"{case}, --json", run=as_json, expected=EXPECTED_EXIT_CODES[NAME_EXIT_OK])
    expected = dict(EMPTY_STATUS_JSON) if whole else {JSON_KEEPER: liveness}
    return problems + json_problems(label=f"{case}, --json", text=as_json.out, expected=expected)


def unavailable_run(
    *, cli: ModuleType, hooks: Any, hooklib: ModuleType, home: Path, capsys: pytest.CaptureFixture[str]
) -> MainRun:
    """``status`` with no ``--host-root`` while ``hooklib.default_host_root`` raises ``HostRootUnavailableError``;
    ``Path.home`` answers `home` meanwhile, so a status that went around ``hooklib`` reads no real host root."""

    def refuse() -> Path:
        raise hooklib.HostRootUnavailableError(message=UNAVAILABLE_MESSAGE)

    def fake_home(cls: Any) -> Path:
        return home

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=hooklib, name=NAME_DEFAULT_HOST_ROOT, value=refuse)
        patch.setattr(target=Path, name=ATTRIBUTE_HOME, value=classmethod(fake_home))
        return run_main(cli=cli, hooks=hooks, argv=[VERB_STATUS], capsys=capsys)


def test_status_reports_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """P-2.7 (AC-2.7, design D4, D14), ``cli.main`` in process from a registered checkout, with ``subprocess.Popen``
    and ``suite_semaphore.try_lock`` doubles that fail the row when called. For a host root holding a live heartbeat,
    a ``safe`` snapshot naming PAUSE and two projects, and the DRAIN file, ``status`` writes the plain lines (the keeper
    ``running`` with its ``keeper_id``, mode ``safe``, the conditions DRAIN alone, the last tick's outcome and start,
    idle, one line per project) and ``status --json`` exactly ``keeper``, ``heartbeat``, ``conditions`` and
    ``status``, holding the liveness, the heartbeat, ``["DRAIN"]`` and the snapshot; with no host root the keeper is
    ``absent`` and ``--json`` holds no heartbeat, condition or snapshot; a heartbeat that is no JSON, or JSON null, is
    ``stale``. Each exits ``EXIT_OK``; with ``hooklib.default_host_root`` raising ``HostRootUnavailableError`` it exits
    ``EXIT_FAILED``; a relative ``--host-root`` exits ``EXIT_USAGE``. Nothing under ``tmp_path`` (the host roots and
    the checkout with its agent state) is added, removed or rewritten, and neither double is called."""
    package = fx.load_package(monkeypatch=monkeypatch)
    cli = package.module(name=CLI_MODULE, names=CLI_NAMES)
    package.module(name=STATUS_COMMAND_MODULE, names=COMMAND_MODULE_NAMES)
    stage = package.module(name=STAGE_MODULE, names=(NAME_CONDITION_SAFE_MODE,))
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=(NAME_INSTALLED_HOOKS,))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=STATUS_HOOKLIB_NAMES)
    supervisor = package.hooks_module(name=fx.SUPERVISOR)
    suite_semaphore = importlib.import_module(name=SUITE_SEMAPHORE_MODULE)
    hooks = installed_hooks.InstalledHooks(directory=fx.HOOKS_DIR, hooklib=hooklib, supervisor=supervisor)
    problems = exit_code_problems(cli=cli, suite_semaphore=suite_semaphore)
    project = tmp_path / STATUS_PROJECT_DIRNAME
    status_project(paths=paths, hooklib=hooklib, project=project)
    monkeypatch.chdir(path=project)
    full_root = tmp_path / FULL_ROOT_DIRNAME
    heartbeat, snapshot = full_host_root(
        paths=paths, hooklib=hooklib, root=full_root, project=project, gone=tmp_path / GONE_DIRNAME
    )
    for directory, heartbeat_text, _, _ in LIVENESS_SCENARIOS.values():
        liveness_root(paths=paths, root=tmp_path / directory, heartbeat_text=heartbeat_text)
    popen = ForbiddenCall(name="subprocess.Popen")
    try_lock = ForbiddenCall(name="suite_semaphore.try_lock")
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=popen)
    monkeypatch.setattr(target=suite_semaphore, name=NAME_TRY_LOCK, value=try_lock)
    before = tree_listing(root=tmp_path)
    full = StatusReads(cli=cli, hooks=hooks, capsys=capsys, root=full_root)
    problems += full_scenario_problems(
        reads=full, safe_mode=stage.CONDITION_SAFE_MODE, heartbeat=heartbeat, snapshot=snapshot
    )
    for case, (directory, _, liveness, whole) in LIVENESS_SCENARIOS.items():
        reads = StatusReads(cli=cli, hooks=hooks, capsys=capsys, root=tmp_path / directory)
        problems += liveness_scenario_problems(case=case, reads=reads, liveness=liveness, whole=whole)
    unavailable = unavailable_run(
        cli=cli, hooks=hooks, hooklib=hooklib, home=tmp_path / FAKE_HOME_DIRNAME, capsys=capsys
    )
    problems += main_exit_problems(
        label="no resolvable default host root", run=unavailable, expected=EXPECTED_EXIT_CODES[NAME_EXIT_FAILED]
    )
    relative = run_main(cli=cli, hooks=hooks, argv=[HOST_ROOT_OPTION, RELATIVE_HOST_ROOT, VERB_STATUS], capsys=capsys)
    problems += main_exit_problems(
        label="a relative --host-root", run=relative, expected=EXPECTED_EXIT_CODES[NAME_EXIT_USAGE], usage=True
    )
    problems += listing_problems(root=tmp_path, before=before, after=tree_listing(root=tmp_path))
    for double in (popen, try_lock):
        if double.calls:
            problems.append(f"status called {double.name}: {double.calls} (design D14: no process, no lock)")
    assert not problems, LINE_FEED.join(problems)


# --- Design D1 and D3: the entry script refuses incomplete hooks (P-5.2, a real process) ----------------------------
COPY_ROOT_DIRNAME = "copy-root"
TRACEBACK_MARKER = "Traceback (most recent call last)"


def test_fleet_py_refuses_incomplete_hooks(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.2 (AC-5.2, design D1, D3), a real process: ``fleet.py status`` run from a copy root whose one hooks
    directory, ``.claude/hooks``, lacks ``supervisor.py`` exits ``EXIT_FAILED``, its standard error naming both
    candidates, ``.claude/hooks`` and ``.kiro/hooks-bin``, as a logged refusal, not a traceback, and it creates no host
    root. It runs this interpreter from a working directory under ``tmp_path``, bounded by
    ``fx.CHILD_TIMEOUT_SECONDS``."""
    assert fx.ENTRY_SCRIPT.is_file(), fx.MISSING_ENTRY
    package = fx.load_package(monkeypatch=monkeypatch)
    cli = package.module(name=CLI_MODULE, names=(NAME_EXIT_FAILED,))
    root = fx.copy_root(root=tmp_path / COPY_ROOT_DIRNAME)
    fx.hooks_copy(root=root, directories={fx.CLAUDE_HOOKS: (fx.HOOKLIB_FILE,)})
    working = tmp_path / WORKING_DIRNAME
    working.mkdir()
    monkeypatch.chdir(path=working)
    host_root = tmp_path / HOST_ROOT_DIRNAME
    script = root / fx.COPY_SCRIPTS_DIRNAME / fx.FLEET_SCRIPT
    completed = fx.run_helper(arguments=(str(script), HOST_ROOT_OPTION, str(host_root), VERB_STATUS), cwd=working)
    problems: List[str] = []
    if completed.returncode != cli.EXIT_FAILED:
        problems.append(
            f"fleet.py exited {completed.returncode}, not EXIT_FAILED {cli.EXIT_FAILED}; standard error "
            f"{completed.stderr!r} (design D1)"
        )
    unnamed = [
        relative
        for relative in (fx.CLAUDE_HOOKS, fx.KIRO_HOOKS)
        if not names_path(text=completed.stderr, path=root / relative)
    ]
    if unnamed:
        problems.append(f"the refusal {completed.stderr!r} does not name the candidates {unnamed} under {root}")
    if TRACEBACK_MARKER in completed.stderr:
        problems.append(f"fleet.py ended in a traceback, not a logged HooksImportError: {completed.stderr!r}")
    if host_root.exists():
        problems.append(f"fleet.py created {host_root} although it found no complete hooks directory (design D1)")
    assert not problems, LINE_FEED.join(problems)


# --- Design D3: a hooks module imported from elsewhere is refused (AC-5.2, verify-iteration-01 R1) -----------------
NAME_REQUIRED_HOOKLIB_NAMES = "REQUIRED_HOOKLIB_NAMES"
NAME_REQUIRED_SUPERVISOR_NAMES = "REQUIRED_SUPERVISOR_NAMES"
#: Each copy whose ``scripts`` directory, which comes before the chosen candidate on ``sys.path`` (design D3: the
#: candidate goes right after it), holds a byte copy of this checkout's hooks module beside a complete
#: ``.claude/hooks``: the module, and the directories with their files. The import finds the copy in ``scripts``.
SHADOW_CASES: Mapping[str, Tuple[str, Mapping[str, Tuple[str, ...]]]] = {
    "hooklib-in-scripts": (
        fx.HOOKLIB,
        {fx.CLAUDE_HOOKS: fx.COMPLETE_HOOKS, fx.COPY_SCRIPTS_DIRNAME: (fx.HOOKLIB_FILE,)},
    ),
    "supervisor-in-scripts": (
        fx.SUPERVISOR,
        {fx.CLAUDE_HOOKS: fx.COMPLETE_HOOKS, fx.COPY_SCRIPTS_DIRNAME: (fx.SUPERVISOR_FILE,)},
    ),
}
SHADOWED_ROOT_DIRNAME = "shadowed-copy-root"


def shadowed_load(*, installed_hooks: ModuleType, refusal: Type[BaseException], scripts_dir: Path) -> Tuple[str, Any]:
    """``installed_hooks.load`` for `scripts_dir`, run as `load_hooks` runs it: the message of the `refusal` it
    raised and None, or no message and the hooks it answered."""
    try:
        return "", load_hooks(installed_hooks=installed_hooks, scripts_dir=scripts_dir)
    except refusal as error:
        return str(error), None


def shadow_problems(*, case: str, module: str, message: str, hooks: Any, root: Path) -> List[str]:
    """How the outcome of loading the copy `root`, whose ``scripts`` holds `module`, differs from design D3's
    refusal: a ``HooksImportError`` whose message names the candidate ``.claude/hooks`` and the file `module` was
    imported from, in ``scripts``."""
    candidate = root / fx.CLAUDE_HOOKS
    shadow = root / fx.COPY_SCRIPTS_DIRNAME / f"{module}{fx.SCRIPT_SUFFIX}"
    if hooks is not None:
        location = getattr(getattr(hooks, module, None), ATTRIBUTE_FILE, None)
        return [
            f"{case}: load accepted {module} from {location}, which is not the chosen {candidate} (AC-5.2, design D3: "
            f"each module's __file__ must resolve into that directory)"
        ]
    unnamed = [str(path) for path in (candidate, shadow) if not names_path(text=message, path=path)]
    if unnamed:
        return [f"{case}: the refusal {message!r} does not name {unnamed} (AC-5.2: naming the directories)"]
    return []


def test_hooks_from_another_location_are_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-5.2 through design D3 (verify-iteration-01 R1), in process: a copy whose ``.claude/hooks`` is complete and
    whose ``scripts`` holds a byte copy of this checkout's ``hooklib.py``, which defines every name of
    ``REQUIRED_HOOKLIB_NAMES``, is refused with a ``HooksImportError`` naming ``.claude/hooks`` and the ``hooklib.py``
    the import found in ``scripts``; so is one whose ``scripts`` holds a byte copy of ``supervisor.py``, which defines
    every name of ``REQUIRED_SUPERVISOR_NAMES``. The modules are refused for where they load from alone."""
    package = fx.load_package(monkeypatch=monkeypatch)
    errors = package.module(name=ERRORS_MODULE, names=ERROR_NAMES)
    installed_hooks = package.module(
        name=INSTALLED_HOOKS_MODULE,
        names=(*INSTALLED_HOOKS_NAMES, NAME_REQUIRED_HOOKLIB_NAMES, NAME_REQUIRED_SUPERVISOR_NAMES),
    )
    package.hooks_module(name=fx.HOOKLIB, names=installed_hooks.REQUIRED_HOOKLIB_NAMES)
    package.hooks_module(name=fx.SUPERVISOR, names=installed_hooks.REQUIRED_SUPERVISOR_NAMES)
    problems: List[str] = []
    for case, (module, directories) in SHADOW_CASES.items():
        root = fx.hooks_copy(root=tmp_path / case, directories=directories)
        message, hooks = shadowed_load(
            installed_hooks=installed_hooks,
            refusal=errors.HooksImportError,
            scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME,
        )
        problems += shadow_problems(case=case, module=module, message=message, hooks=hooks, root=root)
    assert not problems, LINE_FEED.join(problems)


def test_fleet_py_refuses_shadowed_hooks(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-5.2 through design D1 and D3 (verify-iteration-01 R1), a real process: ``fleet.py status`` run from a copy
    root whose ``.claude/hooks`` is complete and whose ``scripts`` holds a byte copy of this checkout's ``hooklib.py``,
    which defines every name of ``REQUIRED_HOOKLIB_NAMES`` and which the import finds first, exits ``EXIT_FAILED``,
    its standard error naming ``.claude/hooks`` and that ``hooklib.py`` as a logged refusal, not a traceback, and it
    creates no host root. It runs this interpreter from a working directory under ``tmp_path``, bounded by
    ``fx.CHILD_TIMEOUT_SECONDS``."""
    assert fx.ENTRY_SCRIPT.is_file(), fx.MISSING_ENTRY
    package = fx.load_package(monkeypatch=monkeypatch)
    cli = package.module(name=CLI_MODULE, names=(NAME_EXIT_FAILED,))
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=(NAME_REQUIRED_HOOKLIB_NAMES,))
    package.hooks_module(name=fx.HOOKLIB, names=installed_hooks.REQUIRED_HOOKLIB_NAMES)
    module, directories = SHADOW_CASES["hooklib-in-scripts"]
    root = fx.copy_root(root=tmp_path / SHADOWED_ROOT_DIRNAME)
    fx.hooks_copy(root=root, directories=directories)
    working = tmp_path / WORKING_DIRNAME
    working.mkdir()
    monkeypatch.chdir(path=working)
    host_root = tmp_path / HOST_ROOT_DIRNAME
    script = root / fx.COPY_SCRIPTS_DIRNAME / fx.FLEET_SCRIPT
    completed = fx.run_helper(arguments=(str(script), HOST_ROOT_OPTION, str(host_root), VERB_STATUS), cwd=working)
    problems: List[str] = []
    if completed.returncode != cli.EXIT_FAILED:
        problems.append(
            f"fleet.py exited {completed.returncode}, not EXIT_FAILED {cli.EXIT_FAILED}, with {module} imported from "
            f"its scripts directory; standard error {completed.stderr!r} (AC-5.2, design D1, D3)"
        )
    shadow = root / fx.COPY_SCRIPTS_DIRNAME / fx.HOOKLIB_FILE
    unnamed = [
        str(path) for path in (root / fx.CLAUDE_HOOKS, shadow) if not names_path(text=completed.stderr, path=path)
    ]
    if unnamed:
        problems.append(f"the refusal {completed.stderr!r} does not name {unnamed} (AC-5.2: naming the directories)")
    if TRACEBACK_MARKER in completed.stderr:
        problems.append(f"fleet.py ended in a traceback, not a logged HooksImportError: {completed.stderr!r}")
    if host_root.exists():
        problems.append(f"fleet.py created {host_root} although its hooklib loaded from elsewhere (design D1)")
    assert not problems, LINE_FEED.join(problems)


# --- Design D7 to D10, D12, D14 step 7, D15: the tick loop and the project-state stage (wave 4) --------------------
LOOP_MODULE = "loop"
NAME_WAIT_SLICE = "WAIT_SLICE_SECONDS"
LOOP_NAMES = ("Keeper", "TickOutcome", "Clock", "SystemClock", NAME_WAIT_SLICE, "install_stop_handlers")
PROJECT_STATE_MODULE = "stages.project_state"
PROJECT_STATE_NAMES = (NAME_STAGE, NAME_CLASS, NAME_ORDER, NAME_RUN)
PROJECT_STATE_STAGE = "project-state"
STAGES_PACKAGE = f"{fx.PACKAGE}{MODULE_SEPARATOR}stages"
KIT_DISCOVERY_NAMES = ("Discovered", "DiscoveryFailure")
KIT_CONFIG_NAMES = ("KeeperConfig",)
KIT_CLI_NAMES = ("CommandContext",)
KIT_REGISTRY_NAMES = ("register",)
KIT_NULL_NAMES = ("NullAdapter",)
KIT_STAGE_NAMES = ("check_stage_module",)
KIT_HOOKLIB_NAMES = (
    "FLEET_TICK_DEADLINE_SECONDS",
    "HEARTBEAT_FORMAT",
    "FLEET_FIELD_KEEPER_ID",
    "FLEET_FIELD_BEAT_AT",
    "FLEET_FIELD_SESSION_ID",
    "FLEET_FIELD_PROJECT",
    "fleet_heartbeat_path",
    "fleet_record_path",
    "fleet_ownership",
    "write_json_atomic",
    "agent_state_dir",
    "ORCHESTRATOR_DIRNAME",
    "FLEET_MODE",
    "STATE_MODE",
    "STATE_SESSION_ID",
    "STATE_PHASE",
    "STATE_PARKED_ON",
)
LEG_TABLE_NAMES = ("WATCHER_NAME",)
FORGE_DOUBLE_NAMES = ("ForgeClient", NAME_ISSUE_RECORD)
#: A tick's outcomes and a stage's results, as the snapshot holds them (design D15), and the snapshot's other fields.
OUTCOME_HEALTHY = "healthy"
OUTCOME_FAILING = "failing"
OUTCOME_ABANDONED = "abandoned"
OUTCOME_SKIPPED = "skipped"
RESULT_RAN = "ran"
RESULT_HELD = "held"
RESULT_ERROR = "error"
RESULT_NOT_STARTED = "not-started"
FIELD_STAGES = "stages"
FIELD_STAGE = "stage"
FIELD_CLASS = "class"
FIELD_RESULT = "result"
FIELD_DISCOVERY_FAILURES = "discovery_failures"
STATE_OK = "ok"
STATE_UNSUPPORTED = "unsupported"
ATTRIBUTE_VALUE = "value"
#: The tick thread's name (design D8), the verb a keeper's arguments name, what ``run()`` answers once stopped.
TICK_THREAD_NAME = "fleet-tick"
VERB_KEEP = "keep"
EXIT_STOPPED = 0
KEEPER_ID_PATTERN = re.compile(pattern=r"[0-9a-f]{32}")
#: The bound on ``WAIT_SLICE_SECONDS``: P-2.6's abandoned tick costs one slice of real time.
MAX_WAIT_SLICE_SECONDS = 1.0


@dataclass(frozen=True)
class KeeperKit:
    """The modules a wave-4 row builds a ``Keeper`` from (design D7), each asserted by ``Package.module``, and the
    hooks as ``fleet.py`` hands them to ``cli.main``."""

    loop: ModuleType
    discovery: ModuleType
    config: ModuleType
    cli: ModuleType
    paths: ModuleType
    registry: ModuleType
    null: ModuleType
    stage: ModuleType
    hooklib: ModuleType
    hooks: Any


def keeper_kit(*, package: Any, loop: ModuleType) -> KeeperKit:
    """The kit around `loop`, which the row asserted first: the modules a ``Keeper`` is built from and the hooks."""
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=(NAME_INSTALLED_HOOKS,))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=KIT_HOOKLIB_NAMES)
    supervisor = package.hooks_module(name=fx.SUPERVISOR)
    return KeeperKit(
        loop=loop,
        discovery=package.module(name=DISCOVERY_MODULE, names=KIT_DISCOVERY_NAMES),
        config=package.module(name=CONFIG_MODULE, names=KIT_CONFIG_NAMES),
        cli=package.module(name=CLI_MODULE, names=KIT_CLI_NAMES),
        paths=package.module(name=PATHS_MODULE, names=PATHS_NAMES),
        registry=package.module(name=REGISTRY_MODULE, names=KIT_REGISTRY_NAMES),
        null=package.module(name=NULL_MODULE, names=KIT_NULL_NAMES),
        stage=package.module(name=STAGE_MODULE, names=KIT_STAGE_NAMES),
        hooklib=hooklib,
        hooks=installed_hooks.InstalledHooks(directory=fx.HOOKS_DIR, hooklib=hooklib, supervisor=supervisor),
    )


def host_paths_of(*, kit: KeeperKit, root: Path) -> Any:
    """The ``HostPaths`` of the host root `root`, its directories created as start-up creates them (design D4)."""
    host_paths = kit.paths.HostPaths(root=root)
    host_paths.create_directories()
    return host_paths


def discovered(*, kit: KeeperKit, modules: Sequence[Any] = (), failures: Sequence[Any] = ()) -> Any:
    """A ``discovery.Discovered`` of `modules` and `failures`, as discovery answers a package."""
    return kit.discovery.Discovered(modules=tuple(modules), failures=tuple(failures))


def build_keeper(
    *,
    kit: KeeperKit,
    root: Path,
    clock: Any,
    stages: Sequence[Any],
    failures: Sequence[Any] = (),
    forges: Sequence[Any] = (),
    config: Any = None,
    adapter: Any = None,
    deadline_seconds: Optional[float] = None,
) -> Any:
    """A ``Keeper`` of the host root `root`, its directories created, built as start-up step 7 builds it (design D7,
    D14): the context of a ``keep`` run, the default config unless `config`, a ``NullAdapter`` unless `adapter`, the
    stages `stages` with the discovery failures `failures`, the forges `forges`, no runtime, and the deadline
    ``hooklib.FLEET_TICK_DEADLINE_SECONDS`` unless `deadline_seconds`."""
    context = kit.cli.CommandContext(
        hooks=kit.hooks,
        scripts_dir=fx.SCRIPTS_DIR,
        host_root=root,
        host_paths=host_paths_of(kit=kit, root=root),
        delegated=False,
        argv=(HOST_ROOT_OPTION, str(root), VERB_KEEP),
        commands=discovered(kit=kit),
    )
    return kit.loop.Keeper(
        context=context,
        config=kit.config.KeeperConfig() if config is None else config,
        clock=clock,
        adapter=kit.null.NullAdapter() if adapter is None else adapter,
        stages=discovered(kit=kit, modules=stages, failures=failures),
        forges=discovered(kit=kit, modules=forges),
        runtimes=discovered(kit=kit),
        deadline_seconds=kit.hooklib.FLEET_TICK_DEADLINE_SECONDS if deadline_seconds is None else deadline_seconds,
    )


def run_loop(*, keeper: Any, clock: Any) -> Any:
    """``keeper.run()``, bounded; the clock halted when the bound runs out."""
    return fx.bounded_call(call=keeper.run, on_overrun=clock.halt)


def run_tick(*, keeper: Any, clock: Any) -> Any:
    """``keeper.run_one()``, bounded; the clock halted when the bound runs out."""
    return fx.bounded_call(call=keeper.run_one, on_overrun=clock.halt)


def clock_problems(*, label: str, clock: Any) -> List[str]:
    """The clock halted (the loop stopped waiting or never stopped), or a scripted action raised."""
    problems = [f"{label}: {clock.halted}"] if clock.halted else []
    return problems + [f"{label}: {error}" for error in clock.errors]


def stopped_problems(*, label: str, code: Any) -> List[str]:
    """``run()`` answered 0 once stopped (design D7, P-2.8)."""
    return [] if code == EXIT_STOPPED else [f"{label}: run() answered {code!r}, not {EXIT_STOPPED} (design D7)"]


def outcome_of(*, outcome: Any) -> Any:
    """A ``TickOutcome``'s value: an ``Enum`` member's ``value``, else the outcome itself."""
    return getattr(outcome, ATTRIBUTE_VALUE, outcome)


def read_json_object(*, path: Path) -> Dict[str, Any]:
    """The JSON object the file `path` holds; empty when it holds none or cannot be read."""
    try:
        document = json.loads(s=path.read_text(encoding=TEXT_ENCODING))
    except (OSError, ValueError):
        return {}
    return document if isinstance(document, dict) else {}


def read_snapshot(*, kit: KeeperKit, root: Path) -> Dict[str, Any]:
    """The status snapshot under the host root `root` (design D15); empty when there is none."""
    return read_json_object(path=kit.paths.HostPaths(root=root).status)


def last_tick_of(*, snapshot: Mapping[str, Any]) -> Dict[str, Any]:
    """The snapshot's ``last_tick``; empty when it holds none."""
    last = snapshot.get(FIELD_LAST_TICK)
    return last if isinstance(last, dict) else {}


def stage_results(*, snapshot: Mapping[str, Any]) -> Dict[Any, Tuple[Any, Any]]:
    """Each stage of the snapshot's last tick, by its ``stage``: its ``class`` and its ``result`` (design D15)."""
    entries = last_tick_of(snapshot=snapshot).get(FIELD_STAGES)
    if not isinstance(entries, list):
        return {}
    return {
        entry.get(FIELD_STAGE): (entry.get(FIELD_CLASS), entry.get(FIELD_RESULT))
        for entry in entries
        if isinstance(entry, dict)
    }


def tick_snapshots(*, watch: Any) -> List[Dict[str, Any]]:
    """The snapshot each tick left, in order: of the snapshots the watch saw, the last one of each
    ``last_tick.started_at``."""
    found: Dict[Any, Dict[str, Any]] = {}
    for _, snapshot in watch.snapshots():
        started = last_tick_of(snapshot=snapshot).get(FIELD_STARTED_AT)
        if started is not None:
            found[started] = snapshot
    return list(found.values())


def tick_summaries(*, snapshots: Sequence[Mapping[str, Any]]) -> List[Tuple[Any, Any, Dict[Any, Tuple[Any, Any]]]]:
    """Each snapshot's last tick: its ``started_at``, its ``outcome`` and its stages' results."""
    return [
        (
            last_tick_of(snapshot=snapshot).get(FIELD_STARTED_AT),
            last_tick_of(snapshot=snapshot).get(FIELD_OUTCOME),
            stage_results(snapshot=snapshot),
        )
        for snapshot in snapshots
    ]


def thread_problems(*, label: str, threads: Sequence[threading.Thread]) -> List[str]:
    """Each call ran on a daemon thread named ``fleet-tick`` (design D8)."""
    return [
        f"{label}: call {index} ran on the thread {thread.name!r} (daemon: {thread.daemon}), not on a daemon "
        f"{TICK_THREAD_NAME!r} thread (design D8)"
        for index, thread in enumerate(threads)
        if thread.name != TICK_THREAD_NAME or not thread.daemon
    ]


def stamp_time(*, stamp: Any, stamp_format: str) -> Optional[float]:
    """The seconds since the epoch of the UTC stamp `stamp` in `stamp_format`; None when it is no such stamp."""
    try:
        parsed = datetime.strptime(str(stamp), stamp_format)  # strptime takes its arguments positionally
    except ValueError:
        return None
    return parsed.replace(tzinfo=timezone.utc).timestamp()


class TickRecorder:
    """A fake stage's action: the clock's offset at each call, and the most calls inside it at once; each call holds
    its thread for `hold_seconds`, so that two ticks that overlapped would meet in it."""

    def __init__(self, *, clock: Any, hold_seconds: float = 0.0) -> None:
        self.clock = clock
        self.hold_seconds = hold_seconds
        self.offsets: List[float] = []
        self.inside = 0
        self.most = 0
        self.lock = threading.Lock()

    def record(self, *, tick: Any) -> None:
        """One call: its offset recorded, the thread held."""
        with self.lock:
            self.offsets.append(self.clock.offset)
            self.inside += 1
            self.most = max(self.most, self.inside)
        time.sleep(self.hold_seconds)
        with self.lock:
            self.inside -= 1


class BeatReader:
    """A fake stage's action: the clock's offset and the heartbeat's ``beat_at`` at each call."""

    def __init__(self, *, clock: Any, heartbeat: Path) -> None:
        self.clock = clock
        self.heartbeat = heartbeat
        self.offsets: List[float] = []
        self.beats: List[Any] = []

    def run(self, *, tick: Any) -> None:
        """One call recorded."""
        self.offsets.append(self.clock.offset)
        self.beats.append(read_json_object(path=self.heartbeat).get(FIELD_BEAT_AT))


# --- P-2.1: the loop's cadence --------------------------------------------------------------------------------------
CADENCE_TICKS = 6
CADENCE_STOP_AT = 330
CADENCE_FORGE_PASSES = [True, False, False, False, False, True]
#: The seconds each call of the cadence row's stage holds its tick thread.
STAGE_HOLD_SECONDS = 0.02


def test_ticks_start_one_interval_apart(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-2.1, the loop example (AC-2.1, AC-2.3, design D7, D8): ``run()`` on a ``FakeClock``, stopped by a scripted
    ``request_stop`` at +330 s, calls its one stage at +0, +60, ... +300 s, one interval apart; each tick's
    ``started_at`` is the clock's stamp then, the ticks at +0 and +300 s alone are forge passes (AC-2.3), each runs on a
    daemon ``fleet-tick`` thread, and no two run at once, though each call holds its thread; ``run()`` answers 0."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    clock = fx.FakeClock()
    recorder = TickRecorder(clock=clock, hold_seconds=STAGE_HOLD_SECONDS)
    cadence = fx.fake_stage(name="cadence", stage_class=CLASS_OBSERVE, order=1, run=recorder.record)
    keeper = build_keeper(kit=kit, root=tmp_path / HOST_ROOT_DIRNAME, clock=clock, stages=(cadence,))
    clock.at(offset=CADENCE_STOP_AT, action=keeper.request_stop)
    code = run_loop(keeper=keeper, clock=clock)
    label = "the cadence run"
    problems = clock_problems(label=label, clock=clock) + stopped_problems(label=label, code=code)
    expected = [float(TICK_INTERVAL * index) for index in range(CADENCE_TICKS)]
    if recorder.offsets != expected:
        problems.append(f"the ticks started at {recorder.offsets} s, not at {expected} s, one interval apart (AC-2.1)")
    passes = [tick.forge_pass for tick in cadence.TICKS]
    if passes != CADENCE_FORGE_PASSES:
        problems.append(f"the ticks' forge_pass were {passes}, not {CADENCE_FORGE_PASSES} (AC-2.3, design D7)")
    stamps = [tick.started_at for tick in cadence.TICKS]
    expected_stamps = [clock.stamp_at(offset=offset) for offset in expected]
    if stamps != expected_stamps:
        problems.append(f"the ticks' started_at were {stamps}, not the clock's stamps {expected_stamps} (design D7)")
    problems += thread_problems(label="the cadence stage", threads=cadence.THREADS)
    if recorder.most != 1:
        problems.append(f"{recorder.most} ticks ran at once, not one (design D7: ticks never overlap)")
    assert not problems, LINE_FEED.join(problems)


# --- P-2.2: a leg exit starts a forge pass --------------------------------------------------------------------------
FIRST_LEG = "exit-leg-1"
SECOND_LEG = "exit-leg-2"
LEG_EXIT_CODES: Mapping[str, int] = {FIRST_LEG: 3, SECOND_LEG: 4}
IDLE_EXIT_AT = 20
EXIT_STOP_AT = 150
LEG_PROJECT_DIRNAME = "leg-project"
#: The call of the stage that completes the second leg during its own tick: the third, the interval tick at +80 s.
COMPLETING_CALL = 3
#: Each tick P-2.2 expects, in order: its offset, whether it is a forge pass and the sessions of its leg exits.
EXPECTED_EXIT_TICKS: List[Tuple[float, bool, Tuple[str, ...]]] = [
    (0.0, True, ()),
    (20.0, True, (FIRST_LEG,)),
    (80.0, False, ()),
    (80.0, True, (SECOND_LEG,)),
    (140.0, False, ()),
]


class LegScript:
    """The legs of P-2.2: the stage's first call starts both through ``tick.legs``; the scripted action at +20 s
    completes the first while the loop waits, and the stage's third call completes the second during its tick, each
    returning once the exit is queued."""

    def __init__(self, *, clock: Any, adapter: ModuleType, legs: ModuleType, project: Path) -> None:
        self.clock = clock
        self.adapter = adapter
        self.legs = legs
        self.project = project
        self.processes: Dict[str, Any] = {}
        self.offsets: List[float] = []

    def run(self, *, tick: Any) -> None:
        """One call of the stage."""
        self.offsets.append(self.clock.offset)
        if len(self.offsets) == 1:
            for session in LEG_EXIT_CODES:
                command = self.adapter.LegCommand(
                    argv=LEG_ARGV, cwd=self.project, stream_path=self.project / f"{session}-{STREAM_FILENAME}"
                )
                self.processes[session] = tick.legs.start(session_id=session, project=self.project, command=command)
        if len(self.offsets) == COMPLETING_CALL:
            self.complete(session=SECOND_LEG)

    def complete(self, *, session: str) -> None:
        """The leg of `session` exits with its code; returns once its exit is queued."""
        fx.complete_leg(
            process=self.processes[session],
            exit_code=LEG_EXIT_CODES[session],
            watcher=self.legs.WATCHER_NAME.format(session_id=session),
        )


def leg_exit_problems(*, ticks: Sequence[Any], project: Path) -> List[str]:
    """Each exit a tick holds is its leg's: its session's exit code and the project the leg ran in (design D12)."""
    return [
        f"the tick {index} holds the exit {leg_exit!r}, not {session} exiting {LEG_EXIT_CODES.get(session)} in "
        f"{project}"
        for index, tick in enumerate(ticks)
        for leg_exit in tick.leg_exits
        for session in (leg_exit.session_id,)
        if leg_exit.exit_code != LEG_EXIT_CODES.get(session) or Path(leg_exit.project) != project
    ]


def test_a_leg_exit_starts_a_forge_pass(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-2.2 (AC-2.2, design D7, D12): the first tick's stage starts two legs through ``tick.legs`` on the
    ``NullAdapter`` the keeper was given. One leg exits while the loop waits (a scripted action at +20 s): the next tick
    starts at once, at +20 s, a forge pass whose ``leg_exits`` holds it. The other exits during the interval tick at
    +80 s (its stage completes it and waits until the exit is queued): the next tick starts at that tick's end, at
    +80 s, a forge pass holding it. The tick at +140 s holds no exit and is no forge pass. Each tick's ``started_at`` is
    the clock's stamp, each exit carries its leg's code and project, and every ``TickContext.adapter`` is the adapter
    given."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    adapter_module = package.module(name=ADAPTER_MODULE, names=(NAME_LEG_COMMAND,))
    legs = package.module(name=LEGS_MODULE, names=LEG_TABLE_NAMES)
    clock = fx.FakeClock()
    project = tmp_path / LEG_PROJECT_DIRNAME
    project.mkdir()
    script = LegScript(clock=clock, adapter=adapter_module, legs=legs, project=project)
    starter = fx.fake_stage(name="leg-starter", stage_class=CLASS_OBSERVE, order=1, run=script.run)
    adapter = kit.null.NullAdapter()
    keeper = build_keeper(kit=kit, root=tmp_path / HOST_ROOT_DIRNAME, clock=clock, stages=(starter,), adapter=adapter)
    clock.at(offset=IDLE_EXIT_AT, action=functools.partial(script.complete, session=FIRST_LEG))
    clock.at(offset=EXIT_STOP_AT, action=keeper.request_stop)
    code = run_loop(keeper=keeper, clock=clock)
    problems = clock_problems(label="the exit run", clock=clock) + stopped_problems(label="the exit run", code=code)
    seen = [
        (offset, tick.forge_pass, tuple(leg_exit.session_id for leg_exit in tick.leg_exits))
        for offset, tick in zip(script.offsets, starter.TICKS)
    ]
    if seen != EXPECTED_EXIT_TICKS:
        problems.append(f"the ticks (offset, forge_pass, leg_exits) were {seen}, not {EXPECTED_EXIT_TICKS} (AC-2.2)")
    stamps = [tick.started_at for tick in starter.TICKS]
    expected_stamps = [clock.stamp_at(offset=offset) for offset, _, _ in EXPECTED_EXIT_TICKS]
    if stamps != expected_stamps:
        problems.append(f"the ticks' started_at were {stamps}, not {expected_stamps} (design D7)")
    problems += leg_exit_problems(ticks=starter.TICKS, project=project)
    spawned = [call for call in adapter.calls if call[0] == VERB_SPAWN]
    if len(spawned) != len(LEG_EXIT_CODES):
        problems.append(f"the adapter given recorded {adapter.calls}, not one spawn per leg (design D12)")
    if not all(tick.adapter is adapter for tick in starter.TICKS):
        problems.append("a TickContext.adapter is not the adapter the keeper was given (design D7)")
    assert not problems, LINE_FEED.join(problems)


# --- P-2.4: the heartbeat is what the gates read --------------------------------------------------------------------
BEAT_TICKS = 3
BEAT_STOP_AT = 130
BEAT_SESSION = "fleet-leg-1"


class BeatCheck:
    """The heartbeat row's stage action: at each tick it reads the heartbeat, writes a leg record naming this tick's
    ``keeper_id`` for its session and project, and asks ``hooklib.fleet_ownership`` at the beat's own time."""

    def __init__(self, *, clock: Any, hooklib: ModuleType, root: Path, project: Path) -> None:
        self.clock = clock
        self.hooklib = hooklib
        self.root = root
        self.project = project
        self.problems: List[str] = []
        self.keeper_ids: List[str] = []

    def run(self, *, tick: Any) -> None:
        """One tick's checks."""
        label = f"the tick at +{self.clock.offset:g} s"
        self.keeper_ids.append(tick.keeper_id)
        heartbeat = read_json_object(path=self.hooklib.fleet_heartbeat_path(host_root=self.root))
        expected = {
            self.hooklib.FLEET_FIELD_KEEPER_ID: tick.keeper_id,
            self.hooklib.FLEET_FIELD_BEAT_AT: self.clock.utc_stamp(),
            FIELD_PID: os.getpid(),
        }
        found = {name: heartbeat.get(name) for name in expected}
        if found != expected:
            self.problems.append(f"{label}: the heartbeat holds {found}, not {expected} (design D7, DL-024)")
        missing = [name for name in (HEARTBEAT_COPY, HEARTBEAT_RELEASE) if name not in heartbeat]
        if missing:
            self.problems.append(f"{label}: the heartbeat {heartbeat} has no {missing} (design D7)")
        record = {
            self.hooklib.FLEET_FIELD_SESSION_ID: BEAT_SESSION,
            self.hooklib.FLEET_FIELD_PROJECT: str(self.project),
            self.hooklib.FLEET_FIELD_KEEPER_ID: tick.keeper_id,
        }
        record_path = self.hooklib.fleet_record_path(host_root=self.root, session=BEAT_SESSION)
        if not self.hooklib.write_json_atomic(path=record_path, data=record):
            self.problems.append(f"{label}: the leg record {record_path} could not be written")
            return
        beat_time = stamp_time(
            stamp=heartbeat.get(self.hooklib.FLEET_FIELD_BEAT_AT), stamp_format=self.hooklib.HEARTBEAT_FORMAT
        )
        if beat_time is None:
            self.problems.append(f"{label}: the heartbeat's beat_at does not parse as hooklib.HEARTBEAT_FORMAT")
            return
        ownership = self.hooklib.fleet_ownership(
            host_root=self.root, session=BEAT_SESSION, project_dir=self.project, now=beat_time
        )
        if not ownership.owned:
            self.problems.append(f"{label}: hooklib.fleet_ownership answers {ownership.reason!r}, not owned (P-2.4)")


def test_heartbeat_is_the_gates(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-2.4 (AC-2.4, design D7): at each of the ticks at +0, +60 and +120 s its stage finds the heartbeat holding the
    tick's ``keeper_id``, the clock's stamp as ``beat_at`` (DL-024), this process's ``pid``, and ``copy`` and
    ``release``; with a leg record naming that ``keeper_id``, ``hooklib.fleet_ownership`` at the beat's own time
    answers owned. The ``keeper_id`` is one ``uuid4().hex`` over the ticks, and ``FakeClock``'s stamp format is
    ``hooklib.HEARTBEAT_FORMAT``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    clock = fx.FakeClock()
    root = tmp_path / HOST_ROOT_DIRNAME
    project = tmp_path / LEG_PROJECT_DIRNAME
    project.mkdir()
    check = BeatCheck(clock=clock, hooklib=kit.hooklib, root=root, project=project)
    beats = fx.fake_stage(name="beat-check", stage_class=CLASS_OBSERVE, order=1, run=check.run)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(beats,))
    clock.at(offset=BEAT_STOP_AT, action=keeper.request_stop)
    code = run_loop(keeper=keeper, clock=clock)
    problems = clock_problems(label="the beat run", clock=clock) + stopped_problems(label="the beat run", code=code)
    problems += check.problems
    if len(beats.TICKS) != BEAT_TICKS:
        problems.append(f"the stage ran {len(beats.TICKS)} times, not {BEAT_TICKS} (+0, +60, +120 s)")
    if len(set(check.keeper_ids)) != 1 or not all(KEEPER_ID_PATTERN.fullmatch(string=k) for k in check.keeper_ids):
        problems.append(f"the ticks' keeper_id were {check.keeper_ids}, not one uuid4().hex (design D7)")
    if fx.STAMP_FORMAT != kit.hooklib.HEARTBEAT_FORMAT:
        problems.append(f"FakeClock stamps {fx.STAMP_FORMAT!r}, not hooklib.HEARTBEAT_FORMAT")
    assert not problems, LINE_FEED.join(problems)


# --- P-2.5: a host condition holds admission ------------------------------------------------------------------------
OBSERVER_STAGE = "observer"
ADMITTER_STAGE = "admitter"


def condition_case_problems(*, kit: KeeperKit, root: Path, name: str) -> List[str]:
    """One file of P-2.5: with the condition file `name` under the host root, ``run_one`` holds the ``admit`` stage,
    never calling it, runs the ``observe`` one with the condition held, is healthy, and the snapshot's
    ``conditions`` is exactly `name`."""
    label = f"with {name}"
    clock = fx.FakeClock()
    observer = fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=1)
    admitter = fx.fake_stage(name=ADMITTER_STAGE, stage_class=CLASS_ADMIT, order=2)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(observer, admitter))
    kit.paths.HostPaths(root=root).condition_file(name=name).write_text(data="", encoding=TEXT_ENCODING)
    outcome = outcome_of(outcome=run_tick(keeper=keeper, clock=clock))
    snapshot = read_snapshot(kit=kit, root=root)
    problems = clock_problems(label=label, clock=clock)
    if outcome != OUTCOME_HEALTHY:
        problems.append(f"{label}: run_one answered {outcome!r}, not {OUTCOME_HEALTHY!r} (design D9)")
    expected = {OBSERVER_STAGE: (CLASS_OBSERVE, RESULT_RAN), ADMITTER_STAGE: (CLASS_ADMIT, RESULT_HELD)}
    results = stage_results(snapshot=snapshot)
    if results != expected:
        problems.append(f"{label}: the snapshot's stages are {results}, not {expected} (P-2.5)")
    if admitter.TICKS:
        problems.append(f"{label}: the admit stage was called {len(admitter.TICKS)} times while held")
    held = [sorted(tick.conditions) for tick in observer.TICKS]
    if held != [[name]]:
        problems.append(f"{label}: the observe stage ran with the conditions {held}, not once with [{name!r}]")
    if snapshot.get(FIELD_CONDITIONS) != [name]:
        problems.append(f"{label}: the snapshot's conditions are {snapshot.get(FIELD_CONDITIONS)!r}, not [{name!r}]")
    return problems


def test_a_host_condition_holds_admission(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-2.5, one case per file (AC-2.5, design D9, D15): with each of STOP, DRAIN and PAUSE under its own host root,
    a ``run_one`` tick records a fake ``admit`` stage ``held`` and never calls it, records a fake ``observe`` stage
    ``ran`` with that condition held, is healthy, and its snapshot's ``conditions`` is exactly that condition."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    problems: List[str] = []
    for name in CONDITION_NAMES:
        problems += condition_case_problems(kit=kit, root=tmp_path / f"{HOST_ROOT_DIRNAME}-{name.lower()}", name=name)
    assert not problems, LINE_FEED.join(problems)


# --- P-2.6: an overrun tick is abandoned ----------------------------------------------------------------------------
OVERRUN_DEADLINE_SECONDS = 10
OVERRUN_ADVANCE_SECONDS = 11
OVERRUN_RELEASE_AT = 200
OVERRUN_STOP_AT = 250
RESUMED_AT = 240.0
OVERRUN_STAGE = "overruns"
FOLLOWING_STAGE = "follows"
#: The ticks P-2.6 expects, in order: the offset each started at and its outcome.
EXPECTED_OVERRUN_TICKS: Tuple[Tuple[float, str], ...] = (
    (0.0, OUTCOME_ABANDONED),
    (60.0, OUTCOME_SKIPPED),
    (120.0, OUTCOME_SKIPPED),
    (180.0, OUTCOME_SKIPPED),
    (RESUMED_AT, OUTCOME_HEALTHY),
)
#: The ``mode`` of each tick's snapshot under the default ``enter_after_failing_ticks`` of three (AC-2.6, design D9):
#: the abandoned tick and the skipped ones count as failing, so the third of them enters safe mode, and the one
#: healthy tick at +240 s is not enough to leave it.
EXPECTED_OVERRUN_MODES = [MODE_RUNNING, MODE_RUNNING, MODE_SAFE, MODE_SAFE, MODE_SAFE]


class Overrun:
    """The first stage of P-2.6: its first call moves the clock past the deadline and blocks on the gate; a later call
    returns at once (DL-028)."""

    def __init__(self, *, clock: Any, gate: Any) -> None:
        self.clock = clock
        self.gate = gate
        self.offsets: List[float] = []

    def run(self, *, tick: Any) -> None:
        """One call of the stage."""
        self.offsets.append(self.clock.offset)
        if len(self.offsets) == 1:
            self.clock.advance(seconds=OVERRUN_ADVANCE_SECONDS)
            self.gate.block()


def frozen_beat_problems(*, watch: Any, clock: Any, start: float, end: float, stamp: str) -> List[str]:
    """From `start` to `end` seconds the heartbeat's bytes never changed and its ``beat_at`` is `stamp`, while the
    clock's stamp moved (design D8: no heartbeat while a tick is skipped)."""
    window = [observation for observation in watch.observations if start <= observation.offset < end]
    if not window:
        return [f"the loop never waited between +{start} and +{end} s"]
    problems: List[str] = []
    contents = {observation.heartbeat for observation in window}
    if len(contents) != 1:
        problems.append(f"the heartbeat changed between +{start} and +{end} s, while ticks were skipped (design D8)")
    first = window[0].heartbeat
    beat = json.loads(s=first.decode(encoding=TEXT_ENCODING)) if first else None
    beat_at = beat.get(FIELD_BEAT_AT) if isinstance(beat, dict) else None
    if beat_at != stamp:
        problems.append(
            f"the heartbeat at +{window[0].offset:g} s beat at {beat_at!r}, not the abandoned tick's {stamp}"
        )
    if clock.stamp_at(offset=window[0].offset) == clock.stamp_at(offset=window[-1].offset):
        problems.append(f"the clock's stamp did not move between +{window[0].offset:g} and +{window[-1].offset:g} s")
    return problems


def test_an_overrun_tick_is_abandoned(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-2.6 (AC-2.6, design D8), with a deadline of 10 s: a stage whose first call advances the clock 11 s and blocks
    makes the tick at +0 s ``abandoned`` with the next stage ``not-started``; the ticks due at +60, +120 and +180 s,
    one interval apart, are ``skipped``, the heartbeat's bytes unchanged meanwhile while the clock's stamp moved; the
    scripted release at +200 s finds ``Keeper.abandoned`` a live thread and joins it; the second stage has recorded no
    call for the abandoned tick; the tick at +240 s runs both stages, ``healthy``, and writes the heartbeat. Both stages
    are ``observe``, so the safe mode the failing ticks reach holds neither, and under the default config (enter after
    three failing ticks) the snapshots' modes are running, running, safe, safe, safe: the abandoned and the skipped
    ticks count as failing (AC-2.6, AC-3.1). The gate is opened in a ``finally``; ``WAIT_SLICE_SECONDS`` is above zero
    and at most one second."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    clock = fx.FakeClock()
    gate = fx.StageGate()
    root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = kit.paths.HostPaths(root=root)
    overrun = Overrun(clock=clock, gate=gate)
    reader = BeatReader(clock=clock, heartbeat=host_paths.heartbeat)
    first = fx.fake_stage(name=OVERRUN_STAGE, stage_class=CLASS_OBSERVE, order=1, run=overrun.run)
    second = fx.fake_stage(name=FOLLOWING_STAGE, stage_class=CLASS_OBSERVE, order=2, run=reader.run)
    try:
        keeper = build_keeper(
            kit=kit, root=root, clock=clock, stages=(first, second), deadline_seconds=OVERRUN_DEADLINE_SECONDS
        )
        watch = fx.HostWatch(clock=clock, status=host_paths.status, heartbeat=host_paths.heartbeat)
        clock.at(offset=OVERRUN_RELEASE_AT, action=functools.partial(gate.release, keeper=keeper))
        clock.at(offset=OVERRUN_STOP_AT, action=keeper.request_stop)
        code = run_loop(keeper=keeper, clock=clock)
    finally:
        gate.open()
    label = "the overrun run"
    problems = clock_problems(label=label, clock=clock) + stopped_problems(label=label, code=code)
    wait_slice = getattr(loop, NAME_WAIT_SLICE)
    if not 0 < wait_slice <= MAX_WAIT_SLICE_SECONDS:
        problems.append(f"WAIT_SLICE_SECONDS is {wait_slice!r}, not above 0 and at most {MAX_WAIT_SLICE_SECONDS}")
    snapshots = tick_snapshots(watch=watch)
    seen = [(started, outcome) for started, outcome, _ in tick_summaries(snapshots=snapshots)]
    expected = [(clock.stamp_at(offset=offset), outcome) for offset, outcome in EXPECTED_OVERRUN_TICKS]
    if seen != expected:
        problems.append(f"the ticks (started_at, outcome) were {seen}, not {expected} (design D8)")
    modes = [snapshot.get(FIELD_MODE) for snapshot in snapshots]
    if modes != EXPECTED_OVERRUN_MODES:
        problems.append(
            f"the ticks' snapshots are in the modes {modes}, not {EXPECTED_OVERRUN_MODES}: an abandoned or skipped "
            "tick counts as failing (AC-2.6, AC-3.1, design D9)"
        )
    abandoned = [results for _, outcome, results in tick_summaries(snapshots=snapshots) if outcome == OUTCOME_ABANDONED]
    if [results.get(FOLLOWING_STAGE) for results in abandoned] != [(CLASS_OBSERVE, RESULT_NOT_STARTED)]:
        problems.append(f"the abandoned tick's stages are {abandoned}, the second not {RESULT_NOT_STARTED!r} alone")
    problems += frozen_beat_problems(
        watch=watch, clock=clock, start=OVERRUN_ADVANCE_SECONDS, end=OVERRUN_RELEASE_AT, stamp=clock.stamp_at(offset=0)
    )
    if gate.releases != [fx.Release(kept=True, alive=True, ended=True)]:
        problems.append(f"the release saw {gate.releases}, not one live Keeper.abandoned that ended once joined")
    if overrun.offsets != [0.0, RESUMED_AT] or reader.offsets != [RESUMED_AT]:
        problems.append(f"the stages ran at {overrun.offsets} and {reader.offsets} s, not at [0, 240] and [240]")
    if first.TICKS and any(tick is first.TICKS[0] for tick in second.TICKS):
        problems.append("the second stage was called for the abandoned tick after the release (design D8)")
    if reader.beats != [clock.stamp_at(offset=RESUMED_AT)]:
        problems.append(f"after the release the heartbeat beat at {reader.beats}, not {clock.stamp_at(offset=240)}")
    assert not problems, LINE_FEED.join(problems)


# --- P-2.8: request_stop and the stop handlers ----------------------------------------------------------------------
STOPPER_STAGE = "asks-to-stop"
AFTER_STOP_STAGE = "after-the-stop"
NEVER_RUN_STAGE = "never-runs"
STOP_SIGNAL_CASES: Mapping[str, bool] = {"with SIGBREAK": True, "without SIGBREAK": False}


class StopRequest:
    """The first stage of P-2.8: it asks its keeper to stop."""

    def __init__(self) -> None:
        self.keepers: List[Any] = []

    def run(self, *, tick: Any) -> None:
        """The stop requested from inside the tick."""
        for keeper in self.keepers:
            keeper.request_stop()


def test_request_stop_ends_the_loop(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-2.8 (AC-2.8, design D7, D8): ``request_stop`` from the first of two fake stages ends the loop: the second is
    never called and the snapshot records it ``not-started``, no further tick runs (the loop ends before the next
    interval), and ``run()`` answers 0."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    clock = fx.FakeClock()
    request = StopRequest()
    stopper = fx.fake_stage(name=STOPPER_STAGE, stage_class=CLASS_OBSERVE, order=1, run=request.run)
    after = fx.fake_stage(name=AFTER_STOP_STAGE, stage_class=CLASS_OBSERVE, order=2)
    root = tmp_path / HOST_ROOT_DIRNAME
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(stopper, after))
    request.keepers.append(keeper)
    code = run_loop(keeper=keeper, clock=clock)
    problems = clock_problems(label="the stop run", clock=clock) + stopped_problems(label="the stop run", code=code)
    if len(stopper.TICKS) != 1 or after.TICKS:
        problems.append(f"the stages were called {len(stopper.TICKS)} and {len(after.TICKS)} times, not once and never")
    if clock.offset >= TICK_INTERVAL:
        problems.append(f"run() returned at +{clock.offset:g} s, after the next tick was due (design D7)")
    results = stage_results(snapshot=read_snapshot(kit=kit, root=root))
    if results.get(AFTER_STOP_STAGE) != (CLASS_OBSERVE, RESULT_NOT_STARTED):
        problems.append(f"the snapshot's stages are {results}, the second not {RESULT_NOT_STARTED!r} (design D8)")
    assert not problems, LINE_FEED.join(problems)


def test_stop_handlers_register(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-2.8 (AC-2.8, design D14 step 7): ``install_stop_handlers(keeper=..., signal_module=...)`` with a fake
    ``signal`` module registers exactly SIGINT, SIGTERM and SIGBREAK when the module defines SIGBREAK, and exactly
    SIGINT and SIGTERM when it does not; each handler, called as a signal calls it, stops its keeper: ``run()`` then
    answers 0 and calls no stage."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    problems: List[str] = []
    for label, sigbreak in STOP_SIGNAL_CASES.items():
        expected = sorted([fx.SIGINT_NUMBER, fx.SIGTERM_NUMBER, *([fx.SIGBREAK_NUMBER] if sigbreak else [])])
        for number in expected:
            case = f"{label}, signal {number}"
            clock = fx.FakeClock()
            never = fx.fake_stage(name=NEVER_RUN_STAGE, stage_class=CLASS_OBSERVE, order=1)
            root = tmp_path / f"{HOST_ROOT_DIRNAME}-{int(sigbreak)}-{number}"
            keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(never,))
            signals = fx.RecordingSignal(sigbreak=sigbreak)
            loop.install_stop_handlers(keeper=keeper, signal_module=signals)
            registered = sorted(signalnum for signalnum, _ in signals.registered)
            if registered != expected:
                problems.append(f"{case}: the handlers registered for {registered}, not exactly {expected}")
            handler = signals.getsignal(number)
            if not callable(handler):
                problems.append(f"{case}: the handler of signal {number} is {handler!r}, not callable")
                continue
            handler(number, None)  # a signal handler is called positionally, with the signal and the frame
            code = run_loop(keeper=keeper, clock=clock)
            problems += clock_problems(label=case, clock=clock) + stopped_problems(label=case, code=code)
            if never.TICKS:
                problems.append(f"{case}: a stage ran {len(never.TICKS)} times after the handler stopped the keeper")
    assert not problems, LINE_FEED.join(problems)


# --- P-3.2: safe mode runs only observe stages ----------------------------------------------------------------------
SAFE_STOP_AT = 190
SAFE_LEAVE_AFTER = 2
#: The offsets of P-3.2's ticks: one failing tick, two healthy ones in safe mode, and one after safe mode was left.
SAFE_TICK_OFFSETS = [0.0, float(TICK_INTERVAL), float(2 * TICK_INTERVAL), float(3 * TICK_INTERVAL)]
#: The first tick after the keeper left safe mode, the one tick whose ``act`` and ``admit`` stages run.
SAFE_LEFT_AT = SAFE_TICK_OFFSETS[-1]
#: The ``mode`` of each tick's snapshot: safe from the failing tick on, running from the second healthy tick on, as
#: ``leave_after_healthy_ticks`` is two (AC-3.3, AC-3.4, design D9).
EXPECTED_SAFE_MODES = [MODE_SAFE, MODE_SAFE, MODE_RUNNING, MODE_RUNNING]
FAILS_ONCE_STAGE = "fails-once"
ACTOR_STAGE = "actor"
HEARTBEAT_OCCUPANT = "occupant"
BLOCKED_ROOT_DIRNAME = "heartbeat-blocked-host-root"
FAILS_ONCE_MESSAGE = "the first tick of the safe-mode row fails here (design P-3.2)"


class FailOnce:
    """A fake stage's action that raises on its first call alone."""

    def __init__(self) -> None:
        self.calls = 0

    def run(self, *, tick: Any) -> None:
        """One call: the first raises ``RuntimeError``."""
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError(FAILS_ONCE_MESSAGE)


def safe_mode_ticks(*, clock: Any) -> List[Tuple[str, str, Dict[str, Tuple[str, str]]]]:
    """The ticks of P-3.2's run: at +0 s the first stage's error fails the tick and holds the ``act`` and ``admit``
    stages; at +60 and +120 s, in safe mode, both ``observe`` stages run, both others are held, and the ticks are
    healthy; at +180 s, safe mode left, every stage runs and the tick is healthy."""
    held = {ACTOR_STAGE: (CLASS_ACT, RESULT_HELD), ADMITTER_STAGE: (CLASS_ADMIT, RESULT_HELD)}
    ran = {ACTOR_STAGE: (CLASS_ACT, RESULT_RAN), ADMITTER_STAGE: (CLASS_ADMIT, RESULT_RAN)}
    observed = {FAILS_ONCE_STAGE: (CLASS_OBSERVE, RESULT_RAN), OBSERVER_STAGE: (CLASS_OBSERVE, RESULT_RAN)}
    first, *safe, left = SAFE_TICK_OFFSETS
    return [
        (
            clock.stamp_at(offset=first),
            OUTCOME_FAILING,
            {FAILS_ONCE_STAGE: (CLASS_OBSERVE, RESULT_ERROR), OBSERVER_STAGE: (CLASS_OBSERVE, RESULT_RAN), **held},
        ),
        *[(clock.stamp_at(offset=offset), OUTCOME_HEALTHY, {**observed, **held}) for offset in safe],
        (clock.stamp_at(offset=left), OUTCOME_HEALTHY, {**observed, **ran}),
    ]


def blocked_heartbeat_problems(*, kit: KeeperKit, root: Path) -> List[str]:
    """P-3.2's second part: with ``heartbeat.json`` a non-empty directory, so the heartbeat write fails, a ``run_one``
    tick still calls its stage and is ``failing``."""
    clock = fx.FakeClock()
    lone = fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=1)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(lone,))
    heartbeat = kit.paths.HostPaths(root=root).heartbeat
    heartbeat.mkdir(parents=True)
    (heartbeat / HEARTBEAT_OCCUPANT).write_text(data="", encoding=TEXT_ENCODING)
    outcome = outcome_of(outcome=run_tick(keeper=keeper, clock=clock))
    problems = clock_problems(label="the blocked heartbeat", clock=clock)
    if outcome != OUTCOME_FAILING:
        problems.append(f"with heartbeat.json a non-empty directory run_one answered {outcome!r}, not failing (D7)")
    if len(lone.TICKS) != 1:
        problems.append(f"with the heartbeat write failing the stage ran {len(lone.TICKS)} times, not once (D7)")
    return problems


def test_safe_mode_runs_only_observe(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-3.2 (AC-3.1 to AC-3.4, design D9), with ``enter_after_failing_ticks`` 1: an ``observe`` stage raising at the
    tick at +0 s fails it and puts the keeper in safe mode; at +60 and +120 s both ``observe`` stages run and the
    ``act`` and ``admit`` stages are held, never called; each tick writes the heartbeat (its ``beat_at`` the clock's
    stamp). With ``leave_after_healthy_ticks`` 2 the snapshot of the second healthy tick is ``running`` and the next
    tick runs the ``act`` stage: the snapshots' modes are safe, safe, running, running, and the ``act`` and ``admit``
    stages are called once, at +180 s. A tick whose heartbeat write fails (``heartbeat.json`` a non-empty directory)
    is ``failing``, its stage still called."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    clock = fx.FakeClock()
    root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = kit.paths.HostPaths(root=root)
    failing = FailOnce()
    beats = BeatReader(clock=clock, heartbeat=host_paths.heartbeat)
    actor = fx.fake_stage(name=ACTOR_STAGE, stage_class=CLASS_ACT, order=3)
    admitter = fx.fake_stage(name=ADMITTER_STAGE, stage_class=CLASS_ADMIT, order=4)
    stages = (
        fx.fake_stage(name=FAILS_ONCE_STAGE, stage_class=CLASS_OBSERVE, order=1, run=failing.run),
        fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=2, run=beats.run),
        actor,
        admitter,
    )
    config = kit.config.KeeperConfig(enter_after_failing_ticks=1, leave_after_healthy_ticks=SAFE_LEAVE_AFTER)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=stages, config=config)
    watch = fx.HostWatch(clock=clock, status=host_paths.status, heartbeat=host_paths.heartbeat)
    clock.at(offset=SAFE_STOP_AT, action=keeper.request_stop)
    code = run_loop(keeper=keeper, clock=clock)
    problems = clock_problems(label="the safe-mode run", clock=clock)
    problems += stopped_problems(label="the safe-mode run", code=code)
    snapshots = tick_snapshots(watch=watch)
    seen = tick_summaries(snapshots=snapshots)
    expected = safe_mode_ticks(clock=clock)
    if seen != expected:
        problems.append(f"the ticks (started_at, outcome, stages) were {seen}, not {expected} (design D9)")
    modes = [snapshot.get(FIELD_MODE) for snapshot in snapshots]
    if modes != EXPECTED_SAFE_MODES:
        problems.append(
            f"the ticks' snapshots are in the modes {modes}, not {EXPECTED_SAFE_MODES}, with leave_after_healthy_ticks "
            f"{SAFE_LEAVE_AFTER} (AC-3.3, AC-3.4)"
        )
    left_stamp = clock.stamp_at(offset=SAFE_LEFT_AT)
    for label, called in (("act", actor), ("admit", admitter)):
        called_at = [tick.started_at for tick in called.TICKS]
        if called_at != [left_stamp]:
            problems.append(
                f"the {label} stage was called at {called_at}, not once at {left_stamp} (+{SAFE_LEFT_AT:g} s)"
            )
    expected_beats = [clock.stamp_at(offset=offset) for offset in SAFE_TICK_OFFSETS]
    if beats.offsets != SAFE_TICK_OFFSETS or beats.beats != expected_beats:
        problems.append(f"the observe stage saw the beats {beats.beats} at {beats.offsets} s, not {expected_beats}")
    problems += blocked_heartbeat_problems(kit=kit, root=tmp_path / BLOCKED_ROOT_DIRNAME)
    assert not problems, LINE_FEED.join(problems)


# --- P-5.3: a skipped stage module fails every tick -----------------------------------------------------------------
BROKEN_STAGE_MODULE = f"{STAGES_PACKAGE}{MODULE_SEPARATOR}broken_probe"
BROKEN_STAGE_REASON = "RuntimeError: a stages module of the keeper suite that does not import"
SKIPPED_STOP_AT = 130
SKIPPED_TICK_OFFSETS = (0, 60, 120)


def test_a_skipped_stage_module_fails_every_tick(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.3 (AC-5.3, design D2, D9): with a stages ``Discovered`` holding a ``DiscoveryFailure`` beside one healthy
    ``observe`` stage, the ticks at +0, +60 and +120 s each run that stage and are each ``failing``, and each snapshot's
    ``discovery_failures`` names the skipped module."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    clock = fx.FakeClock()
    root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = kit.paths.HostPaths(root=root)
    failure = kit.discovery.DiscoveryFailure(
        package=STAGES_PACKAGE, module=BROKEN_STAGE_MODULE, reason=BROKEN_STAGE_REASON
    )
    observer = fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=1)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(observer,), failures=(failure,))
    watch = fx.HostWatch(clock=clock, status=host_paths.status, heartbeat=host_paths.heartbeat)
    clock.at(offset=SKIPPED_STOP_AT, action=keeper.request_stop)
    code = run_loop(keeper=keeper, clock=clock)
    problems = clock_problems(label="the skipped-module run", clock=clock)
    problems += stopped_problems(label="the skipped-module run", code=code)
    snapshots = tick_snapshots(watch=watch)
    seen = tick_summaries(snapshots=snapshots)
    expected = [
        (clock.stamp_at(offset=offset), OUTCOME_FAILING, {OBSERVER_STAGE: (CLASS_OBSERVE, RESULT_RAN)})
        for offset in SKIPPED_TICK_OFFSETS
    ]
    if seen != expected:
        problems.append(f"the ticks (started_at, outcome, stages) were {seen}, not {expected} (AC-5.3, design D9)")
    unnamed = [
        last_tick_of(snapshot=snapshot).get(FIELD_STARTED_AT)
        for snapshot in snapshots
        if BROKEN_STAGE_MODULE not in json.dumps(obj=snapshot.get(FIELD_DISCOVERY_FAILURES))
    ]
    if unnamed:
        problems.append(f"the snapshots of the ticks at {unnamed} do not list {BROKEN_STAGE_MODULE} (design D15)")
    if len(observer.TICKS) != len(SKIPPED_TICK_OFFSETS):
        problems.append(f"the healthy stage ran {len(observer.TICKS)} times, not {len(SKIPPED_TICK_OFFSETS)}")
    assert not problems, LINE_FEED.join(problems)


# --- P-4.1 to P-4.4: the project-state stage ------------------------------------------------------------------------
CAUSE_MISSING = "missing"
CAUSE_UNREADABLE = "unreadable"
CAUSE_EVENTS_MISSING = "events-missing"
CAUSE_EVENTS_UNREADABLE = "events-unreadable"
#: Each cause of P-4.1 and the causes of the ``rebuilt`` records the event log holds once the tick it applies to ran.
CAUSE_EVENTS: Mapping[str, Tuple[str, ...]] = {
    CAUSE_MISSING: (CAUSE_MISSING, CAUSE_MISSING),
    CAUSE_UNREADABLE: (CAUSE_MISSING, CAUSE_UNREADABLE),
    CAUSE_EVENTS_MISSING: (CAUSE_EVENTS_MISSING,),
    CAUSE_EVENTS_UNREADABLE: (CAUSE_EVENTS_UNREADABLE,),
}
CAUSE_AT = 30
SETTLED_AT = 90
CAUSE_STOP_AT = 130
#: Per tick of P-4.1, in order: the project's state, whether the tick is a forge pass, the forge calls made by then.
EXPECTED_CAUSE_TICKS: List[Tuple[str, bool, int]] = [
    (STATE_REBUILT, True, 1),
    (STATE_REBUILT, False, 2),
    (STATE_OK, False, 2),
]
EVENT_KIND_REBUILT = "rebuilt"
TEST_EVENT_KIND = "written-by-the-test"
TEST_EVENT_FIELD = "line"
TEST_EVENT_LINES = 2
PROJECT_LOG_STAGE = "project-log"
#: The issue P-4.1's forge answers.
CAUSE_ISSUE_NUMBER = 7
CAUSE_ISSUE_LABEL = "triage"
CAUSE_ISSUE_UPDATED_AT = "2026-12-29T09:00:00Z"
#: The run files of P-4.2 and P-4.3: one in the fleet MODE, one not, each holding fields the cache keeps none of.
FLEET_RUN_ID = "fleet-run"
SOLO_RUN_ID = "solo-run"
FLEET_SESSION = "fleet-session-7"
SOLO_SESSION = "solo-session-3"
FLEET_ISSUE = "12"
SOLO_ISSUE = "7"
FLEET_PHASE = "PARKED"
SOLO_PHASE = "VERIFY"
FLEET_PARKED_ON = "ci 4242"
RUN_FIELD_STATUS_NAME = "STATUS"
RUN_FIELD_BRANCH_NAME = "BRANCH"
EXTRA_RUN_FIELDS: Mapping[str, str] = {RUN_FIELD_STATUS_NAME: "IN_PROGRESS", RUN_FIELD_BRANCH_NAME: "issue-12-probe"}
#: ``ISSUE_ANSWER`` as the cache holds it (design D10): sorted by number, the names and logins sorted.
EXPECTED_CACHED_ISSUES: List[Dict[str, Any]] = [
    {ANSWER_NUMBER: 7, ANSWER_LABELS: [], ANSWER_ASSIGNEES: [], ANSWER_UPDATED_AT: "2026-12-29T09:00:00Z"},
    {
        ANSWER_NUMBER: 12,
        ANSWER_LABELS: ["alpha", "zeta"],
        ANSWER_ASSIGNEES: ["hubot", "octocat"],
        ANSWER_UPDATED_AT: "2026-12-30T10:00:00Z",
    },
]
EXPECTED_CACHED_RUNS: List[Dict[str, str]] = [
    {
        RUN_FIELD_SESSION: FLEET_SESSION,
        RUN_FIELD_ISSUE: FLEET_ISSUE,
        RUN_FIELD_PHASE: FLEET_PHASE,
        RUN_FIELD_PARKED_ON: FLEET_PARKED_ON,
    }
]
CACHE_MEMBERS = sorted(
    (CACHE_FIELD_FORMAT, CACHE_FIELD_FORGE, CACHE_FIELD_READ_AT, CACHE_FIELD_ISSUES, CACHE_FIELD_RUNS)
)
#: The leg record P-4.2 writes, naming another keeper.
LEG_RECORD_KEEPER = "another-keeper-0001"
NO_GIT_DIRNAME = "no-git"
NO_WRAPPER_DIRNAME = "no-wrapper"


def answer_records(*, forge: ModuleType) -> Tuple[Any, ...]:
    """``ISSUE_ANSWER`` as a forge client answers it: one ``IssueRecord`` per entry, in the answer's order, its label
    names and logins in theirs."""
    return tuple(
        forge.IssueRecord(
            number=entry[ANSWER_NUMBER],
            labels=tuple(label[LABEL_NAME] for label in entry[ANSWER_LABELS]),
            assignees=tuple(assignee[ASSIGNEE_LOGIN] for assignee in entry[ANSWER_ASSIGNEES]),
            updated_at=entry[ANSWER_UPDATED_AT],
        )
        for entry in ISSUE_ANSWER
    )


def served_checkout(*, kit: KeeperKit, base: Path) -> Tuple[Path, Path]:
    """Under `base`: a main checkout holding ``scripts/github_wrapper.py``, registered with the host root
    ``<base>/host-root`` (design D4). Answers the checkout and the host root."""
    checkout = fx.project(root=base / CHECKOUT_DIRNAME, checkout=True, wrapper=GITHUB_WRAPPER)
    root = base / HOST_ROOT_DIRNAME
    kit.registry.register(paths=host_paths_of(kit=kit, root=root), directory=checkout)
    return checkout, root


def write_run_files(*, hooklib: ModuleType, checkout: Path) -> Tuple[Path, Path]:
    """The two run files of P-4.2 and P-4.3 where design D10 step 2 reads them, ``hooklib.agent_state_dir`` of the
    checkout plus ``hooklib.ORCHESTRATOR_DIRNAME``: one whose ``MODE`` is ``hooklib.FLEET_MODE``, one whose ``MODE`` is
    another. Answers both files."""
    base = hooklib.agent_state_dir(directory=checkout) / hooklib.ORCHESTRATOR_DIRNAME
    fleet = {
        hooklib.STATE_MODE: hooklib.FLEET_MODE,
        hooklib.STATE_SESSION_ID: FLEET_SESSION,
        STATE_CURRENT_ISSUE_VALUE: FLEET_ISSUE,
        hooklib.STATE_PHASE: FLEET_PHASE,
        hooklib.STATE_PARKED_ON: FLEET_PARKED_ON,
        **EXTRA_RUN_FIELDS,
    }
    solo = {
        hooklib.STATE_MODE: OTHER_MODE,
        hooklib.STATE_SESSION_ID: SOLO_SESSION,
        STATE_CURRENT_ISSUE_VALUE: SOLO_ISSUE,
        hooklib.STATE_PHASE: SOLO_PHASE,
        **EXTRA_RUN_FIELDS,
    }
    return (
        fx.write_run(base=base, run_id=FLEET_RUN_ID, fields=fleet),
        fx.write_run(base=base, run_id=SOLO_RUN_ID, fields=solo),
    )


def written_event_bytes() -> bytes:
    """The lines the ``events-unreadable`` case of P-4.1 appends to the event log before its tick."""
    lines = [json.dumps(obj={EVENT_FIELD_KIND: TEST_EVENT_KIND, TEST_EVENT_FIELD: n}) for n in range(TEST_EVENT_LINES)]
    return "".join(f"{line}{LINE_FEED}" for line in lines).encode(encoding=TEXT_ENCODING)


class CauseScript:
    """The scripted changes of one case of P-4.1: the cause applied at +30 s, before the second tick; at +90 s, after
    it, the double disarmed and both files read."""

    def __init__(self, *, cause: str, cache: Path, events: Path, refusal: Any) -> None:
        self.cause = cause
        self.cache = cache
        self.events = events
        self.refusal = refusal
        self.settled: Tuple[Optional[bytes], Optional[bytes]] = (None, None)

    def apply(self) -> None:
        """The cause: the cache removed or garbled, the event log removed, or lines appended to it and every opening
        of it refused."""
        if self.cause == CAUSE_MISSING:
            self.cache.unlink()
        elif self.cause == CAUSE_UNREADABLE:
            self.cache.write_text(data=NOT_JSON, encoding=TEXT_ENCODING)
        elif self.cause == CAUSE_EVENTS_MISSING:
            self.events.unlink()
        else:
            self.events.write_bytes(data=self.events.read_bytes() + written_event_bytes())
            self.refusal.arm()

    def settle(self) -> None:
        """The double disarmed; both files read as the tick of the cause left them."""
        if self.refusal is not None:
            self.refusal.disarm()
        self.settled = (fx.file_bytes(path=self.cache), fx.file_bytes(path=self.events))


class ProjectLog:
    """The stage after the project-state stage: at each tick, the project's state, whether the tick is a forge pass and
    the forge calls made by then, and the tick's ``keeper_id``."""

    def __init__(self, *, directory: Path, script: Any) -> None:
        self.directory = directory
        self.script = script
        self.ticks: List[Tuple[Any, bool, int]] = []
        self.keeper_ids: List[str] = []

    def run(self, *, tick: Any) -> None:
        """One tick recorded."""
        entry = tick.projects.get(self.directory)
        self.ticks.append((getattr(entry, FIELD_STATE, None), tick.forge_pass, len(self.script.calls)))
        self.keeper_ids.append(tick.keeper_id)


def event_records(*, content: Optional[bytes]) -> List[Any]:
    """Each line of an event log's bytes, parsed; a line that is no JSON as its text."""
    if content is None:
        return []
    records: List[Any] = []
    for line in content.decode(encoding=TEXT_ENCODING).splitlines():
        try:
            records.append(json.loads(s=line))
        except ValueError:
            records.append(line)
    return records


def rebuilt_problems(*, label: str, content: Optional[bytes], causes: Sequence[str], keeper_id: Any) -> List[str]:
    """The event log `content` holds exactly one ``rebuilt`` record per cause of `causes`, in order, each by
    `keeper_id` and each ``at`` a ``hooklib.HEARTBEAT_FORMAT`` stamp (design D10 step 6)."""
    records = event_records(content=content)
    seen = [
        (record.get(EVENT_FIELD_KIND), record.get(EVENT_FIELD_CAUSE), record.get(FIELD_KEEPER_ID))
        if isinstance(record, dict)
        else (record,)
        for record in records
    ]
    expected = [(EVENT_KIND_REBUILT, cause, keeper_id) for cause in causes]
    problems = [] if seen == expected else [f"{label}: the event log holds {seen}, not {expected} (D10 step 6)"]
    unstamped = [
        record
        for record in records
        if not isinstance(record, dict)
        or stamp_time(stamp=record.get(EVENT_FIELD_AT), stamp_format=STAMP_FORMAT) is None
    ]
    if unstamped:
        problems.append(f"{label}: the records {unstamped} carry no at stamp (design D10 step 6)")
    return problems


def forge_call_problems(*, label: str, calls: Sequence[Any], project: Path, deadline: float) -> List[str]:
    """Each forge call was for `project`'s directory, bounded by the tick's remaining deadline (design D10 step 4)."""
    return [
        f"{label}: the forge was called for {call.project} with the timeout {call.timeout!r}, not for {project} "
        f"within (0, {deadline}] (design D10 step 4)"
        for call in calls
        if call.project != project or not 0 < call.timeout <= deadline
    ]


@dataclass(frozen=True)
class RebuildModules:
    """What a project-state row reads beside the kit: the stage under test and the loaded ``forge`` module."""

    project_state: ModuleType
    forge: ModuleType


def cause_case_problems(*, kit: KeeperKit, modules: RebuildModules, cause: str, base: Path) -> List[str]:
    """One case of P-4.1: the rebuild of the first tick, the cause applied before the second tick, which is no forge
    pass and rebuilds with that cause, and a third tick that rebuilds nothing."""
    label = f"cause {cause}"
    clock = fx.FakeClock()
    checkout, root = served_checkout(kit=kit, base=base)
    state_dir = kit.paths.project_state_dir(framework_root=checkout)
    issue = modules.forge.IssueRecord(
        number=CAUSE_ISSUE_NUMBER, labels=(CAUSE_ISSUE_LABEL,), assignees=(), updated_at=CAUSE_ISSUE_UPDATED_AT
    )
    forge = fx.fake_forge(forge=modules.forge, answer=(issue,))
    log = ProjectLog(directory=checkout, script=forge.SCRIPT)
    after = fx.fake_stage(
        name=PROJECT_LOG_STAGE, stage_class=CLASS_OBSERVE, order=modules.project_state.ORDER + 1, run=log.run
    )
    with pytest.MonkeyPatch.context() as patch:
        events = state_dir / EVENTS_FILENAME
        refusal = fx.refuse_opening(monkeypatch=patch, path=events) if cause == CAUSE_EVENTS_UNREADABLE else None
        script = CauseScript(cause=cause, cache=state_dir / CACHE_FILENAME, events=events, refusal=refusal)
        keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(modules.project_state, after), forges=(forge,))
        clock.at(offset=CAUSE_AT, action=script.apply)
        clock.at(offset=SETTLED_AT, action=script.settle)
        clock.at(offset=CAUSE_STOP_AT, action=keeper.request_stop)
        code = run_loop(keeper=keeper, clock=clock)
    problems = clock_problems(label=label, clock=clock) + stopped_problems(label=label, code=code)
    if log.ticks != EXPECTED_CAUSE_TICKS:
        problems.append(
            f"{label}: the ticks (state, forge pass, forge calls) are {log.ticks}, not {EXPECTED_CAUSE_TICKS}"
        )
    problems += forge_call_problems(
        label=label, calls=forge.SCRIPT.calls, project=checkout, deadline=kit.hooklib.FLEET_TICK_DEADLINE_SECONDS
    )
    cache_bytes_settled, events_settled = script.settled
    keeper_id = log.keeper_ids[0] if log.keeper_ids else None
    problems += rebuilt_problems(label=label, content=events_settled, causes=CAUSE_EVENTS[cause], keeper_id=keeper_id)
    if refusal is not None and not refusal.refused:
        problems.append(f"{label}: the stage never opened events.jsonl while it was refused (design D10 step 3)")
    after_run = (fx.file_bytes(path=state_dir / CACHE_FILENAME), fx.file_bytes(path=events))
    if after_run != (cache_bytes_settled, events_settled) or cache_bytes_settled is None:
        problems.append(f"{label}: the tick after the rebuild rewrote issues.json or events.jsonl (P-4.1)")
    return problems


def test_each_cause_rebuilds_once(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-4.1, one case per cause (AC-4.1, design D10): with the real project-state stage on a registered checkout
    served by a ``FakeForge``, the forge-pass tick at +0 s rebuilds (the cache absent); each cause applied at +30 s
    (``issues.json`` removed, or not JSON; ``events.jsonl`` removed, or every opening of it refused for the next tick by
    the ``Path.open`` double after the test appended lines to it) makes the tick at +60 s, no forge pass, rebuild with
    that cause, calling the forge for the checkout within the deadline, and the tick at +120 s rebuilds nothing: no
    forge call, both files unchanged, state ``ok``. Each ``rebuilt`` record carries its cause and the tick's
    ``keeper_id``; after the ``events-unreadable`` rebuild ``events.jsonl`` holds exactly that one record and none of
    the lines the test wrote."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    modules = RebuildModules(
        project_state=project_state, forge=package.module(name=FORGE_MODULE, names=FORGE_DOUBLE_NAMES)
    )
    problems: List[str] = []
    for cause in CAUSE_EVENTS:
        problems += cause_case_problems(kit=kit, modules=modules, cause=cause, base=tmp_path / cause)
    assert not problems, LINE_FEED.join(problems)


def project_state_contract_problems(*, kit: KeeperKit, project_state: ModuleType) -> List[str]:
    """Design D10's module members, as ``stage.check_stage_module`` accepts them (design D2)."""
    problems: List[str] = []
    members = (project_state.STAGE, project_state.CLASS)
    if members != (PROJECT_STATE_STAGE, CLASS_OBSERVE):
        problems.append(f"the project-state stage is {members}, not {(PROJECT_STATE_STAGE, CLASS_OBSERVE)} (D10)")
    if not isinstance(project_state.ORDER, int) or isinstance(project_state.ORDER, bool):
        problems.append(f"the project-state stage's ORDER is {project_state.ORDER!r}, not an int (design D2)")
    keys = kit.stage.check_stage_module(module=project_state)
    if tuple(keys) != (PROJECT_STATE_STAGE,):
        problems.append(f"check_stage_module answers {keys!r} for the project-state stage (design D2)")
    return problems


def cache_document_problems(*, path: Path) -> List[str]:
    """The rebuilt ``issues.json`` at `path` holds exactly D10's members: ``format`` 1, the fake forge's name, a
    ``read_at`` stamp, ``ISSUE_ANSWER``'s four fields per issue sorted, and the fleet run's four fields alone."""
    document = read_json_object(path=path)
    problems: List[str] = []
    if sorted(document) != CACHE_MEMBERS:
        problems.append(f"{path} holds the members {sorted(document)}, not {CACHE_MEMBERS} (design D10)")
    expected = {
        CACHE_FIELD_FORMAT: CACHE_FORMAT_VALUE,
        CACHE_FIELD_FORGE: fx.FAKE_FORGE,
        CACHE_FIELD_ISSUES: EXPECTED_CACHED_ISSUES,
        CACHE_FIELD_RUNS: EXPECTED_CACHED_RUNS,
    }
    problems += [
        f"{path}: {member} is {document.get(member)!r}, not {value!r} (AC-4.3)"
        for member, value in expected.items()
        if document.get(member) != value
    ]
    if stamp_time(stamp=document.get(CACHE_FIELD_READ_AT), stamp_format=STAMP_FORMAT) is None:
        problems.append(f"{path}: read_at is {document.get(CACHE_FIELD_READ_AT)!r}, no utc_stamp (design D10 step 4)")
    return problems


def project_entry_problems(*, snapshot: Mapping[str, Any], expected: Mapping[Path, Mapping[str, Any]]) -> List[str]:
    """The snapshot's ``projects`` holds one entry per directory of `expected`, each holding those fields' values."""
    entries = snapshot.get(FIELD_PROJECTS)
    found = {
        Path(str(entry.get(FIELD_DIRECTORY))): entry
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict)
    }
    if sorted(found) != sorted(expected):
        return [f"the snapshot's projects are {entries!r}, not one entry per {sorted(expected)} (design D15)"]
    return [
        f"the snapshot's project {directory}: {name} is {found[directory].get(name)!r}, not {value!r} (design D15)"
        for directory, fields in expected.items()
        for name, value in fields.items()
        if found[directory].get(name) != value
    ]


def test_a_rebuild_caches_the_runs_and_the_answer(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-4.3's stage part (AC-4.3, design D10): the project-state stage is ``project-state``, ``observe``, with an
    ``int`` ``ORDER``, as ``check_stage_module`` accepts it. A ``run_one`` over a registered checkout holding, where D10
    step 2 reads them, one run file in ``hooklib.FLEET_MODE`` and one in another ``MODE``, served by a ``FakeForge``
    answering ``ISSUE_ANSWER``, is healthy and calls the forge once; the rebuilt ``issues.json`` holds exactly
    ``format``, ``forge``, ``read_at``, ``issues`` and ``runs``: the fake forge's name, the four fields of each issue,
    sorted by number with names and logins sorted, and in ``runs`` exactly the fleet run's ``SESSION_ID``,
    ``CURRENT_ISSUE``, ``PHASE`` and ``PARKED_ON``. The snapshot shows the project ``rebuilt`` with its counts."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    forge_module = package.module(name=FORGE_MODULE, names=FORGE_DOUBLE_NAMES)
    problems = project_state_contract_problems(kit=kit, project_state=project_state)
    checkout, root = served_checkout(kit=kit, base=tmp_path)
    write_run_files(hooklib=kit.hooklib, checkout=checkout)
    forge = fx.fake_forge(forge=forge_module, answer=answer_records(forge=forge_module))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(project_state,), forges=(forge,))
    outcome = outcome_of(outcome=run_tick(keeper=keeper, clock=clock))
    problems += clock_problems(label="the rebuild", clock=clock)
    if outcome != OUTCOME_HEALTHY:
        problems.append(f"the rebuild's run_one answered {outcome!r}, not {OUTCOME_HEALTHY!r}")
    if len(forge.SCRIPT.calls) != 1:
        problems.append(f"the rebuild called the forge {len(forge.SCRIPT.calls)} times, not once (design D10 step 4)")
    state_dir = kit.paths.project_state_dir(framework_root=checkout)
    problems += cache_document_problems(path=state_dir / CACHE_FILENAME)
    expected_entry = {
        FIELD_AVAILABLE: True,
        FIELD_FORGE: fx.FAKE_FORGE,
        FIELD_STATE: STATE_REBUILT,
        FIELD_OPEN_ISSUES: len(EXPECTED_CACHED_ISSUES),
        FIELD_FLEET_RUNS: len(EXPECTED_CACHED_RUNS),
    }
    problems += project_entry_problems(snapshot=read_snapshot(kit=kit, root=root), expected={checkout: expected_entry})
    assert not problems, LINE_FEED.join(problems)


def tree_change_problems(
    *, label: str, before: Mapping[str, bytes], after: Mapping[str, bytes], added: Sequence[str]
) -> List[str]:
    """Between `before` and `after` exactly the files `added` were added, and none removed or rewritten."""
    found = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    rewritten = sorted(name for name in set(before) & set(after) if before[name] != after[name])
    if found != sorted(added) or removed or rewritten:
        return [f"{label}: added {found} (not {sorted(added)}), removed {removed}, rewritten {rewritten} (P-4.2)"]
    return []


def test_a_rebuild_changes_no_claim(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-4.2 (AC-4.2, design D10): a ``run_one`` rebuild of a registered checkout holding two run files, beside a leg
    record of the host root naming another keeper, calls the ``FakeForge``'s list once and nothing else, with
    ``subprocess.run`` and ``subprocess.Popen`` doubles that fail the row when called; afterwards the checkout's tree
    differs only by the new ``issues.json`` and ``events.jsonl`` of its fleet state directory, the run files
    byte-equal, and the leg records are byte-equal."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    forge_module = package.module(name=FORGE_MODULE, names=FORGE_DOUBLE_NAMES)
    checkout, root = served_checkout(kit=kit, base=tmp_path)
    write_run_files(hooklib=kit.hooklib, checkout=checkout)
    record_path = kit.hooklib.fleet_record_path(host_root=root, session=FLEET_SESSION)
    record = {
        kit.hooklib.FLEET_FIELD_SESSION_ID: FLEET_SESSION,
        kit.hooklib.FLEET_FIELD_PROJECT: str(checkout),
        kit.hooklib.FLEET_FIELD_KEEPER_ID: LEG_RECORD_KEEPER,
    }
    assert kit.hooklib.write_json_atomic(path=record_path, data=record), f"the leg record {record_path} was not written"
    forge = fx.fake_forge(forge=forge_module, answer=answer_records(forge=forge_module))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(project_state,), forges=(forge,))
    run_double = ForbiddenCall(name="subprocess.run")
    popen_double = ForbiddenCall(name="subprocess.Popen")
    checkout_before = fx.tree_bytes(root=checkout)
    legs_before = fx.tree_bytes(root=record_path.parent)
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=run_double)
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=popen_double)
    outcome = outcome_of(outcome=run_tick(keeper=keeper, clock=clock))
    problems = clock_problems(label="the rebuild", clock=clock)
    if outcome != OUTCOME_HEALTHY:
        problems.append(f"the rebuild's run_one answered {outcome!r}, not {OUTCOME_HEALTHY!r}")
    state = kit.paths.project_state_dir(framework_root=checkout).relative_to(checkout).as_posix()
    problems += tree_change_problems(
        label=f"the checkout {checkout}",
        before=checkout_before,
        after=fx.tree_bytes(root=checkout),
        added=(f"{state}/{CACHE_FILENAME}", f"{state}/{EVENTS_FILENAME}"),
    )
    problems += tree_change_problems(
        label="the leg records", before=legs_before, after=fx.tree_bytes(root=record_path.parent), added=()
    )
    if len(forge.SCRIPT.calls) != 1:
        problems.append(f"the rebuild called the forge's list {len(forge.SCRIPT.calls)} times, not once (design D10)")
    for double in (run_double, popen_double):
        if double.calls:
            problems.append(f"the rebuild called {double.name}: {double.calls} (design D10: one tracker call)")
    assert not problems, LINE_FEED.join(problems)


def test_unserved_projects_leave_the_tick_healthy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-4.4 (AC-4.4, design D10, D15): of two registered projects, one without ``.git`` and one without a wrapper, a
    ``run_one`` tick with a ``FakeForge`` shows the first ``unavailable`` (``available`` false) and the second
    ``unsupported`` (``available`` true) in its snapshot, calls the forge for neither, writes no fleet state for either,
    and is ``healthy``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    forge_module = package.module(name=FORGE_MODULE, names=FORGE_DOUBLE_NAMES)
    unavailable = fx.project(root=tmp_path / NO_GIT_DIRNAME, checkout=False, wrapper=GITHUB_WRAPPER)
    unsupported = fx.project(root=tmp_path / NO_WRAPPER_DIRNAME, checkout=True, wrapper=None)
    root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = host_paths_of(kit=kit, root=root)
    for directory in (unavailable, unsupported):
        kit.registry.register(paths=host_paths, directory=directory)
    forge = fx.fake_forge(forge=forge_module, answer=answer_records(forge=forge_module))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(project_state,), forges=(forge,))
    outcome = outcome_of(outcome=run_tick(keeper=keeper, clock=clock))
    snapshot = read_snapshot(kit=kit, root=root)
    problems = clock_problems(label="the unserved tick", clock=clock)
    if outcome != OUTCOME_HEALTHY or last_tick_of(snapshot=snapshot).get(FIELD_OUTCOME) != OUTCOME_HEALTHY:
        problems.append(f"the unserved tick answered {outcome!r} with the snapshot {snapshot!r}, not healthy (AC-4.4)")
    expected = {
        unavailable: {FIELD_AVAILABLE: False, FIELD_STATE: STATE_UNAVAILABLE},
        unsupported: {FIELD_AVAILABLE: True, FIELD_STATE: STATE_UNSUPPORTED},
    }
    problems += project_entry_problems(snapshot=snapshot, expected=expected)
    if forge.SCRIPT.calls:
        problems.append(f"the forge was called for an unserved project: {forge.SCRIPT.calls} (AC-4.4)")
    for directory in expected:
        written = fx.tree_bytes(root=kit.paths.project_state_dir(framework_root=directory))
        if written:
            problems.append(f"the unserved project {directory} got fleet state {sorted(written)} (AC-4.4)")
    assert not problems, LINE_FEED.join(problems)


# --- Design D9, D10: a project whose forge read fails fails the stage and the tick (AC-3.1, verify-01 R3) ----------
NAME_STAGE_ERROR = "StageError"
#: The checkouts of the row, in the registry's order by path: the forge read fails for the first and the third, so the
#: second is served between two failures.
OUTAGE_DIRNAMES = ("a-outage", "c-outage")
SERVED_DIRNAME = "b-served"
FORGE_OUTAGE_MESSAGE = "the forge of the keeper suite is down"
STATE_ERROR = "error"
#: The snapshot's ``last_tick`` member listing the tick's errors (design D15).
FIELD_TICK_ERRORS = "errors"
CASE_IN_A_TICK = "the project-state stage in a tick"
CASE_ITS_EXCEPTION = "the project-state stage's exception"
IN_A_TICK_DIRNAME = "in-a-tick"
ITS_EXCEPTION_DIRNAME = "its-exception"
#: The failing ticks that enter safe mode in the row: one, so that the failing tick's snapshot shows safe mode.
ENTER_AFTER_ONE = 1


@dataclass(frozen=True)
class OutageHost:
    """A host root of the row: its registered checkouts whose forge read fails, the one served, and the forge."""

    root: Path
    failing: Tuple[Path, ...]
    served: Path
    forge: Any


def outage_host(*, kit: KeeperKit, modules: RebuildModules, failure: Exception, base: Path) -> OutageHost:
    """Under `base`: three main checkouts holding ``scripts/github_wrapper.py``, registered with the host root
    ``<base>/host-root``, and a ``FakeForge`` that raises `failure` for the checkouts of ``OUTAGE_DIRNAMES`` and answers
    one issue for the other."""
    failing = tuple(fx.project(root=base / name, checkout=True, wrapper=GITHUB_WRAPPER) for name in OUTAGE_DIRNAMES)
    served = fx.project(root=base / SERVED_DIRNAME, checkout=True, wrapper=GITHUB_WRAPPER)
    root = base / HOST_ROOT_DIRNAME
    host_paths = host_paths_of(kit=kit, root=root)
    for directory in (*failing, served):
        kit.registry.register(paths=host_paths, directory=directory)
    issue = modules.forge.IssueRecord(
        number=CAUSE_ISSUE_NUMBER, labels=(CAUSE_ISSUE_LABEL,), assignees=(), updated_at=CAUSE_ISSUE_UPDATED_AT
    )
    forge = fx.fake_forge(forge=modules.forge, answer=(issue,), failure=failure, failing=failing)
    return OutageHost(root=root, failing=failing, served=served, forge=forge)


class RaisedRecorder:
    """A fake stage's action: the project-state stage's ``run`` called with the tick, each exception it raised
    recorded in ``raised`` and raised on."""

    def __init__(self, *, stage: ModuleType) -> None:
        self.stage = stage
        self.raised: List[BaseException] = []

    def run(self, *, tick: Any) -> None:
        """One tick of the project-state stage."""
        try:
            self.stage.run(tick=tick)
        except Exception as error:  # recorded for the row, then raised on to the loop as the stage raised it
            self.raised.append(error)
            raise


def failed_tick_problems(*, kit: KeeperKit, modules: RebuildModules, failure: Exception, base: Path) -> List[str]:
    """The tick part: a ``run_one`` with the project-state stage, ``enter_after_failing_ticks`` 1, is ``failing``, its
    snapshot in safe mode with the stage's result ``error`` and one tick error, of the ``StageError``, that names each
    failed checkout and not the served one; the failed checkouts are ``error`` and the served one ``rebuilt``, each
    read from the forge once, in the registry's order (design D9, D10)."""
    host = outage_host(kit=kit, modules=modules, failure=failure, base=base)
    clock = fx.FakeClock()
    config = kit.config.KeeperConfig(enter_after_failing_ticks=ENTER_AFTER_ONE)
    keeper = build_keeper(
        kit=kit, root=host.root, clock=clock, stages=(modules.project_state,), forges=(host.forge,), config=config
    )
    outcome = outcome_of(outcome=run_tick(keeper=keeper, clock=clock))
    snapshot = read_snapshot(kit=kit, root=host.root)
    last = last_tick_of(snapshot=snapshot)
    problems = clock_problems(label=CASE_IN_A_TICK, clock=clock)
    if outcome != OUTCOME_FAILING or last.get(FIELD_OUTCOME) != OUTCOME_FAILING:
        problems.append(
            f"{CASE_IN_A_TICK}: with the forge read failing for {list(host.failing)} run_one answered {outcome!r} and "
            f"the snapshot's last tick is {last.get(FIELD_OUTCOME)!r}, not {OUTCOME_FAILING!r} (AC-3.1, design D9)"
        )
    if snapshot.get(FIELD_MODE) != MODE_SAFE:
        problems.append(
            f"{CASE_IN_A_TICK}: with enter_after_failing_ticks {ENTER_AFTER_ONE} the snapshot's mode is "
            f"{snapshot.get(FIELD_MODE)!r}, not {MODE_SAFE!r}: the failing tick enters safe mode (AC-3.1)"
        )
    results = stage_results(snapshot=snapshot)
    if results != {PROJECT_STATE_STAGE: (CLASS_OBSERVE, RESULT_ERROR)}:
        problems.append(f"{CASE_IN_A_TICK}: the stages' results are {results}, not the project-state stage's error")
    listed = last.get(FIELD_TICK_ERRORS)
    tick_errors = [str(error) for error in listed] if isinstance(listed, list) else []
    named = len(tick_errors) == 1 and NAME_STAGE_ERROR in tick_errors[0]
    if not named or not all(names_path(text=tick_errors[0], path=path) for path in host.failing):
        problems.append(
            f"{CASE_IN_A_TICK}: the tick's errors are {listed!r}, not one {NAME_STAGE_ERROR} naming each of "
            f"{list(host.failing)} (design D10)"
        )
    elif names_path(text=tick_errors[0], path=host.served):
        problems.append(f"{CASE_IN_A_TICK}: the tick's error {tick_errors[0]!r} names the served {host.served}")
    expected: Dict[Path, Mapping[str, Any]] = {directory: {FIELD_STATE: STATE_ERROR} for directory in host.failing}
    expected[host.served] = {FIELD_STATE: STATE_REBUILT}
    problems += project_entry_problems(snapshot=snapshot, expected=expected)
    called = [call.project for call in host.forge.SCRIPT.calls]
    order = [host.failing[0], host.served, host.failing[1]]
    if called != order:
        problems.append(f"{CASE_IN_A_TICK}: the forge was read for {called}, not once each for {order} (design D10)")
    return problems


def stage_error_problems(
    *, kit: KeeperKit, modules: RebuildModules, failure: Exception, stage_error: type, base: Path
) -> List[str]:
    """The exception part: the project-state stage's ``run``, called by a fake stage of its name in a ``run_one``,
    raises once, a `stage_error` whose message names each failed checkout and whose ``details`` hold one line per
    failed checkout, in the registry's order, naming it; neither names the served checkout (design D10)."""
    host = outage_host(kit=kit, modules=modules, failure=failure, base=base)
    clock = fx.FakeClock()
    recorder = RaisedRecorder(stage=modules.project_state)
    wrapped = fx.fake_stage(
        name=PROJECT_STATE_STAGE, stage_class=CLASS_OBSERVE, order=modules.project_state.ORDER, run=recorder.run
    )
    keeper = build_keeper(kit=kit, root=host.root, clock=clock, stages=(wrapped,), forges=(host.forge,))
    outcome = outcome_of(outcome=run_tick(keeper=keeper, clock=clock))
    problems = clock_problems(label=CASE_ITS_EXCEPTION, clock=clock)
    if len(recorder.raised) != 1 or not isinstance(recorder.raised[0], stage_error):
        return problems + [
            f"{CASE_ITS_EXCEPTION}: with the forge read failing for {list(host.failing)} the stage raised "
            f"{recorder.raised!r}, not one {NAME_STAGE_ERROR} (design D10)"
        ]
    error = recorder.raised[0]
    details = [str(detail) for detail in getattr(error, ATTRIBUTE_DETAILS, None) or ()]
    paired = len(details) == len(host.failing) and all(
        names_path(text=detail, path=path) for detail, path in zip(details, host.failing)
    )
    if not paired:
        problems.append(
            f"{CASE_ITS_EXCEPTION}: the {NAME_STAGE_ERROR}'s details are {details}, not one line per failed checkout "
            f"{list(host.failing)}, in order (design D10)"
        )
    unnamed = [str(path) for path in host.failing if not names_path(text=str(error), path=path)]
    if unnamed:
        problems.append(f"{CASE_ITS_EXCEPTION}: the {NAME_STAGE_ERROR} {str(error)!r} does not name {unnamed}")
    if names_path(text=error_text(error=error), path=host.served):
        problems.append(f"{CASE_ITS_EXCEPTION}: the {NAME_STAGE_ERROR} names the served checkout {host.served}")
    if outcome != OUTCOME_FAILING:
        problems.append(f"{CASE_ITS_EXCEPTION}: the tick whose stage raised answered {outcome!r}, not failing (D9)")
    return problems


def test_a_failed_project_fails_the_stage_and_the_tick(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-3.1 through design D9 and D10 (verify-iteration-01 R3: "a forge outage fails the ticks that call the
    forge"): of three registered checkouts served by a ``FakeForge`` whose read raises ``ForgeCallError`` for the
    first and the third, the project-state stage serves all three in order and then raises one ``StageError``, its
    message naming both failed checkouts and its ``details`` one line per failed checkout, in order; neither names the
    served one. In a ``run_one`` with ``enter_after_failing_ticks`` 1 that tick is ``failing`` and enters safe mode, its
    snapshot showing the stage's ``error``, the one tick error naming both failed checkouts, the failed checkouts in
    state ``error`` and the served one ``rebuilt``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    loop = package.module(name=LOOP_MODULE, names=LOOP_NAMES)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    kit = keeper_kit(package=package, loop=loop)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_STAGE_ERROR, NAME_FORGE_CALL_ERROR))
    modules = RebuildModules(
        project_state=project_state, forge=package.module(name=FORGE_MODULE, names=FORGE_DOUBLE_NAMES)
    )
    problems = subclass_problems(errors=errors, names=(NAME_STAGE_ERROR,))
    failure = errors.ForgeCallError(message=FORGE_OUTAGE_MESSAGE)
    problems += failed_tick_problems(kit=kit, modules=modules, failure=failure, base=tmp_path / IN_A_TICK_DIRNAME)
    problems += stage_error_problems(
        kit=kit, modules=modules, failure=failure, stage_error=errors.StageError, base=tmp_path / ITS_EXCEPTION_DIRNAME
    )
    assert not problems, LINE_FEED.join(problems)


# --- Design D4 to D6, D14: start-up, keep and tick (wave 5, P-1.1 to P-1.5, P-2.8, P-2.9, P-3.4, P-UB-5) -----------
VERB_MODULE = "commands.{verb}"
START_MODULE = "commands._start"
NAME_SIGNAL = "signal"
NAME_SYSTEM_CLOCK = "SystemClock"
START_UP_HOOKLIB_NAMES = ("CLAUDE", "FLEET_DIRNAME")
START_UP_RELEASE_NAMES = ("copy_of", "highest")
#: The snapshot's ``last_tick`` member that marks a forge pass (design D15).
FIELD_FORGE_PASS = "forge_pass"
#: When the keep row's scripted action probes the lock and stops the keeper: after the first tick, before the second.
STOP_OFFSET_SECONDS = 30.0
#: The release a registered project's stub copy names in the delegation rows: a release tag, which ranks above a copy
#: whose markers name none, as this checkout's own copy's do (both rows assert ``release.highest`` prefers it).
DEFERRED_TAG = "v2026.12.31"
DEFERRED_EXIT_CODE = 37
MAIN_CHECKOUT_DIRNAME = "main-checkout"
LINKED_WORKTREE_DIRNAME = "linked-worktree"
PLAIN_DIRNAME = "plain-directory"
AVAILABLE_COPY_DIRNAME = "available-copy"
UNAVAILABLE_COPY_DIRNAME = "unavailable-copy"
SERVED_CHECKOUT_DIRNAME = "served-checkout"
HEALTHY_ROOT_DIRNAME = "healthy-host-root"
FAILING_ROOT_DIRNAME = "failing-host-root"
HOST_ROOT_SUFFIX = "-host-root"
#: Each directory a tick runs in for P-1.3, and whether start-up registers it (design D4: a ``.git`` directory).
REGISTRATION_CASES: Mapping[str, bool] = {
    MAIN_CHECKOUT_DIRNAME: True,
    LINKED_WORKTREE_DIRNAME: False,
    PLAIN_DIRNAME: False,
}
#: The ``github_wrapper.py`` of the P-UB-5 checkout: every run lists no open issue, as one JSON list.
EMPTY_LIST_WRAPPER_SOURCE = (
    '"""A github_wrapper.py stub of the keeper suite: every run answers that no issue is open."""\n\n'
    "import sys\n\n"
    'sys.stdout.write("[]\\n")\n'
)


@dataclass(frozen=True)
class StartUpKit:
    """What a wave-5 row runs ``cli.main`` with (design D14): the command line, ``commands._start`` with its ``signal``
    replaced by `signals`, the ``paths`` and ``hooklib`` modules, and the hooks as ``fleet.py`` hands them over."""

    cli: ModuleType
    start: ModuleType
    paths: ModuleType
    hooklib: ModuleType
    hooks: Any
    signals: Any


def verb_modules(*, package: Any, verbs: Sequence[str]) -> None:
    """Each verb module of `verbs` (``commands.keep``, ``commands.tick``) asserted with ``COMMAND``, ``register`` and
    ``run``: what every start-up row asserts first."""
    for verb in verbs:
        package.module(name=VERB_MODULE.format(verb=verb), names=COMMAND_MODULE_NAMES)


def start_up_kit(*, package: Any, monkeypatch: pytest.MonkeyPatch, verbs: Sequence[str]) -> StartUpKit:
    """The kit of an in-process start-up row: the verb modules of `verbs` asserted first, then the command line and
    ``commands._start``, whose ``signal`` an ``fx.RecordingSignal`` replaces until `monkeypatch` is undone, and the
    hooks."""
    verb_modules(package=package, verbs=verbs)
    cli = package.module(name=CLI_MODULE, names=CLI_NAMES)
    start = package.module(name=START_MODULE, names=(NAME_SIGNAL,))
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=(NAME_INSTALLED_HOOKS,))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=START_UP_HOOKLIB_NAMES)
    supervisor = package.hooks_module(name=fx.SUPERVISOR)
    signals = fx.RecordingSignal(sigbreak=True)
    monkeypatch.setattr(target=start, name=NAME_SIGNAL, value=signals)
    return StartUpKit(
        cli=cli,
        start=start,
        paths=paths,
        hooklib=hooklib,
        hooks=installed_hooks.InstalledHooks(directory=fx.HOOKS_DIR, hooklib=hooklib, supervisor=supervisor),
        signals=signals,
    )


def host_argv(*, root: Path, verb: str, delegated: bool = False) -> List[str]:
    """The arguments after ``fleet.py`` of a run of `verb` on the host root `root`: ``--delegated`` first when
    `delegated`, as ``release.delegation_argv`` puts it."""
    return [*([DELEGATED_OPTION] if delegated else []), HOST_ROOT_OPTION, str(root), verb]


def stopper(*, kit: StartUpKit, clock: Optional[Any]) -> Callable[[], None]:
    """What a bounded start-up runs once its bound ran out: `clock` halted, and each handler start-up registered with
    the signal double called as SIGTERM calls it, so a loop that never stopped ends."""

    def stop() -> None:
        if clock is not None:
            clock.halt()
        for handler in list(kit.signals.handlers.values()):
            if callable(handler):
                # A signal handler is called with the signal number and the frame, positionally, as signal calls it.
                handler(kit.signals.SIGTERM, None)

    return stop


def start_up_run(
    *, kit: StartUpKit, argv: Sequence[str], capsys: pytest.CaptureFixture[str], clock: Optional[Any] = None
) -> MainRun:
    """``cli.main`` with `argv`, in process on a thread bounded by ``fx.bounded_call``; at the bound, ``stopper``."""
    run: MainRun = fx.bounded_call(
        call=functools.partial(run_main, cli=kit.cli, hooks=kit.hooks, argv=argv, capsys=capsys),
        on_overrun=stopper(kit=kit, clock=clock),
    )
    return run


class ClockFactory:
    """``loop.SystemClock`` as a row replaces it: each call builds nothing and answers the row's ``fx.FakeClock``,
    counted in ``built``."""

    def __init__(self, *, clock: Any) -> None:
        self.clock = clock
        self.built = 0

    def __call__(self, *arguments: Any, **keywords: Any) -> Any:
        self.built += 1
        return self.clock


def fake_system_clock(*, monkeypatch: pytest.MonkeyPatch, loop: ModuleType, clock: Any) -> ClockFactory:
    """``loop.SystemClock`` replaced until `monkeypatch` is undone by a ``ClockFactory`` of `clock`."""
    factory = ClockFactory(clock=clock)
    monkeypatch.setattr(target=loop, name=NAME_SYSTEM_CLOCK, value=factory)
    return factory


def test_a_busy_lock_refuses_keep_and_tick(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-1.1 (AC-1.1, design D5, D14 step 6), real processes: while a helper process holds the host lock
    (``fx.holding_lock``), ``fleet.py --host-root <root> keep`` and ``fleet.py --host-root <root> tick``, each run as
    this interpreter from a plain directory under ``tmp_path`` and bounded by ``fx.CHILD_TIMEOUT_SECONDS``, exit
    ``EXIT_BUSY`` (75), and neither leaves a heartbeat or a status snapshot."""
    assert fx.ENTRY_SCRIPT.is_file(), fx.MISSING_ENTRY
    package = fx.load_package(monkeypatch=monkeypatch)
    verb_modules(package=package, verbs=(VERB_KEEP, VERB_TICK))
    cli = package.module(name=CLI_MODULE, names=(NAME_EXIT_BUSY,))
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    working = fx.plain_directory(root=tmp_path / WORKING_DIRNAME)
    monkeypatch.chdir(path=working)
    root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = paths.HostPaths(root=root)
    host_paths.create_directories()
    problems: List[str] = []
    with fx.holding_lock(path=host_paths.lock):
        for verb in (VERB_KEEP, VERB_TICK):
            arguments = (str(fx.ENTRY_SCRIPT), *host_argv(root=root, verb=verb))
            completed = fx.run_helper(arguments=arguments, cwd=working)
            if completed.returncode != cli.EXIT_BUSY:
                problems.append(
                    f"{verb} under a held host lock exited {completed.returncode}, not EXIT_BUSY {cli.EXIT_BUSY}; "
                    f"standard error {completed.stderr!r} (design D14 step 6)"
                )
            written = [str(path) for path in (host_paths.heartbeat, host_paths.status) if path.exists()]
            if written:
                problems.append(f"{verb} under a held host lock wrote {written} (design P-1.1)")
    assert not problems, LINE_FEED.join(problems)


def test_keep_holds_the_lock_and_stops_cleanly(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """P-1.2, P-2.8 (AC-1.1, AC-1.2, AC-2.8, design D5, D14 steps 6 to 9): ``keep`` in process from a plain directory
    under ``tmp_path``, ``loop.SystemClock`` replaced by an ``fx.FakeClock`` and start-up's ``signal`` by an
    ``fx.RecordingSignal``. A scripted action after the first tick records another process's ``try_lock`` on the host
    lock file (``fx.lock_attempt``), False while ``keep`` holds it, then calls the SIGTERM handler start-up registered,
    as a signal calls it. ``keep`` then answers 0 (not ``SystemExit``) with the heartbeat removed, the snapshot in
    ``mode: stopped`` and the lock free: ``fx.lock_attempt`` answers True."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = start_up_kit(package=package, monkeypatch=monkeypatch, verbs=(VERB_KEEP,))
    loop = package.module(name=LOOP_MODULE, names=(NAME_SYSTEM_CLOCK,))
    working = fx.plain_directory(root=tmp_path / WORKING_DIRNAME)
    monkeypatch.chdir(path=working)
    root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = kit.paths.HostPaths(root=root)
    clock = fx.FakeClock()
    factory = fake_system_clock(monkeypatch=monkeypatch, loop=loop, clock=clock)
    answers: List[bool] = []
    unregistered: List[str] = []

    def probe_and_stop() -> None:
        answers.append(fx.lock_attempt(path=host_paths.lock))
        handler = kit.signals.getsignal(kit.signals.SIGTERM)
        if not callable(handler):
            unregistered.append(f"start-up registered no SIGTERM handler: {kit.signals.registered} (D14 step 7)")
            return
        # A signal handler is called with the signal number and the frame, positionally, as signal calls it.
        handler(kit.signals.SIGTERM, None)

    clock.at(offset=STOP_OFFSET_SECONDS, action=probe_and_stop)
    run = start_up_run(kit=kit, argv=host_argv(root=root, verb=VERB_KEEP), capsys=capsys, clock=clock)
    problems = main_exit_problems(label="keep, stopped by SIGTERM", run=run, expected=EXIT_STOPPED)
    problems += clock_problems(label="keep", clock=clock) + unregistered
    if not factory.built:
        problems.append("keep built no loop.SystemClock, so the row's FakeClock never ran it (tasks.md task 5.1)")
    if answers != [False]:
        problems.append(f"another process's try_lock while keep ran answered {answers}, not [False] (design P-1.2)")
    if host_paths.heartbeat.exists():
        problems.append(f"keep left the heartbeat {host_paths.heartbeat} once stopped (design D14 step 9)")
    mode = read_json_object(path=host_paths.status).get(FIELD_MODE)
    if mode != MODE_STOPPED:
        problems.append(f"the snapshot's mode is {mode!r} once keep stopped, not {MODE_STOPPED!r} (design D14 step 9)")
    if not fx.lock_attempt(path=host_paths.lock):
        problems.append(f"the host lock {host_paths.lock} is still held once keep returned (design D14 step 9)")
    assert not problems, LINE_FEED.join(problems)


def registration_problems(*, kit: StartUpKit, case: str, directory: Path, root: Path, registered: bool) -> List[str]:
    """The records a tick from `directory` left under the host root `root`: exactly one at
    ``HostPaths.project_record`` of `directory`, holding ``{"project": <directory>}``, when `registered`; else none
    (design D4)."""
    host_paths = kit.paths.HostPaths(root=root)
    records = sorted(host_paths.projects_dir.glob(pattern=f"*{RECORD_SUFFIX}"))
    expected = [host_paths.project_record(directory=directory)] if registered else []
    if records != expected:
        return [f"{case}: tick left the project records {records}, not {expected} (design D4)"]
    if not registered:
        return []
    document = read_json_object(path=expected[0])
    wanted = {RECORD_FIELD_PROJECT: str(directory)}
    return [] if document == wanted else [f"{case}: the record holds {document}, not {wanted} (design D4)"]


def test_tick_registers_only_a_main_checkout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """P-1.3 (AC-1.3, design D4, D14 step 3): ``tick`` in process, each run with a host root of its own, from a main
    checkout (``fx.main_checkout``), from a linked worktree of it (``fx.linked_worktree``) and from a plain directory
    (``fx.plain_directory``), each under ``tmp_path``. The main checkout gets exactly one project record, at
    ``HostPaths.project_record`` of its resolved path, holding ``{"project": <that path>}``; the other two get none."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = start_up_kit(package=package, monkeypatch=monkeypatch, verbs=(VERB_TICK,))
    main = fx.main_checkout(root=tmp_path / MAIN_CHECKOUT_DIRNAME)
    directories = {
        MAIN_CHECKOUT_DIRNAME: main,
        LINKED_WORKTREE_DIRNAME: fx.linked_worktree(main=main, root=tmp_path / LINKED_WORKTREE_DIRNAME),
        PLAIN_DIRNAME: fx.plain_directory(root=tmp_path / PLAIN_DIRNAME),
    }
    problems: List[str] = []
    for case, registered in REGISTRATION_CASES.items():
        directory = directories[case]
        root = tmp_path / f"{case}{HOST_ROOT_SUFFIX}"
        monkeypatch.chdir(path=directory)
        start_up_run(kit=kit, argv=host_argv(root=root, verb=VERB_TICK), capsys=capsys)
        problems += registration_problems(kit=kit, case=case, directory=directory, root=root, registered=registered)
    assert not problems, LINE_FEED.join(problems)


def deferring_copy(*, root: Path, checkout: bool, hooklib: ModuleType) -> Path:
    """The project directory `root`, with ``.git`` when `checkout`, that is also a stub copy (``fx.stub_copy``,
    exiting ``DEFERRED_EXIT_CODE``) whose Claude marker names ``DEFERRED_TAG``. Answers it resolved."""
    directory = fx.project(root=root, checkout=checkout, wrapper=None)
    fx.stub_copy(root=directory, exit_code=DEFERRED_EXIT_CODE)
    fx.write_marker(root=directory, host=hooklib.CLAUDE, tag=DEFERRED_TAG)
    return Path(directory)


def registered_root(*, kit: StartUpKit, registry: ModuleType, root: Path, directory: Path) -> Path:
    """The host root `root`, its directories created, with `directory` registered in it (design D4). Answers it."""
    host_paths = kit.paths.HostPaths(root=root)
    host_paths.create_directories()
    registry.register(paths=host_paths, directory=directory)
    return root


def preferred_problems(*, release: ModuleType, case: str, directory: Path) -> List[str]:
    """The precondition of the delegation rows: ``release.highest`` prefers the copy in `directory` to this checkout's
    own (``release.copy_of`` of ``src/payload``), so a run that does not delegate to it does so by D6's rules."""
    own = release.copy_of(root=fx.SCRIPTS_DIR.parent)
    candidate = release.copy_of(root=directory)
    if own is None or candidate is None:
        return [f"{case}: copy_of answered {own!r} for this checkout and {candidate!r} for {directory}"]
    chosen = release.highest(own=own, candidates=[candidate])
    if chosen.root != candidate.root:
        return [f"{case}: highest chose {chosen!r}, not the registered copy {candidate!r}: nothing would defer"]
    return []


def test_tick_defers_to_the_highest_available_copy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """P-1.4 (AC-1.4, design D6, D14 step 4), ``tick`` in process from a plain directory under ``tmp_path``, on the
    row's thread (``release.delegate`` replaces real signal handlers, which only the main thread may). A registered
    main checkout that is a stub copy of a release ``release.highest`` prefers to this checkout's own is delegated to:
    the stub ran once, as its own ``scripts/fleet.py``, given ``--delegated`` and the arguments, found the host lock
    free (its own ``try_lock`` recorded True), and ``tick`` answered its exit code. The same copy in a registered
    project without ``.git`` starts no child: its stub records no run."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = start_up_kit(package=package, monkeypatch=monkeypatch, verbs=(VERB_TICK,))
    registry = package.module(name=REGISTRY_MODULE, names=KIT_REGISTRY_NAMES)
    release = package.module(name=RELEASE_MODULE, names=START_UP_RELEASE_NAMES)
    interpreter = package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES)
    marker = interpreter.TEST_MARKER_OPTION
    working = fx.plain_directory(root=tmp_path / WORKING_DIRNAME)
    monkeypatch.chdir(path=working)
    available = deferring_copy(root=tmp_path / AVAILABLE_COPY_DIRNAME, checkout=True, hooklib=kit.hooklib)
    unavailable = deferring_copy(root=tmp_path / UNAVAILABLE_COPY_DIRNAME, checkout=False, hooklib=kit.hooklib)
    problems: List[str] = []
    for case, directory in ((AVAILABLE_COPY_DIRNAME, available), (UNAVAILABLE_COPY_DIRNAME, unavailable)):
        problems += preferred_problems(release=release, case=case, directory=directory)
    root = registered_root(
        kit=kit, registry=registry, root=tmp_path / f"{AVAILABLE_COPY_DIRNAME}{HOST_ROOT_SUFFIX}", directory=available
    )
    arguments = host_argv(root=root, verb=VERB_TICK)
    run = run_main(cli=kit.cli, hooks=kit.hooks, argv=arguments, capsys=capsys)
    if run.exited:
        problems.append(f"the deferring tick raised SystemExit({run.code!r}): {run.err!r}")
    problems += delegation_problems(
        case=AVAILABLE_COPY_DIRNAME,
        answer=run.code,
        exit_code=DEFERRED_EXIT_CODE,
        root=available,
        arguments=arguments,
        marker=marker,
        marked=marker in getattr(sys, ATTRIBUTE_XOPTIONS, {}),
    )
    root = registered_root(
        kit=kit,
        registry=registry,
        root=tmp_path / f"{UNAVAILABLE_COPY_DIRNAME}{HOST_ROOT_SUFFIX}",
        directory=unavailable,
    )
    run_main(cli=kit.cli, hooks=kit.hooks, argv=host_argv(root=root, verb=VERB_TICK), capsys=capsys)
    calls = fx.stub_calls(root=unavailable)
    if calls:
        problems.append(f"the copy of a project without .git ran: {calls} (design D6: it is no candidate)")
    assert not problems, LINE_FEED.join(problems)


def test_a_delegated_run_never_delegates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """P-1.5 (AC-1.5, design D6, D14 step 4), ``tick`` in process from a plain directory under ``tmp_path``, on the
    row's thread as in the P-1.4 row: with a registered main checkout that is a stub copy ``release.highest`` prefers
    to this checkout's own, ``--delegated --host-root <root> tick`` starts no child: the stub records no run."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = start_up_kit(package=package, monkeypatch=monkeypatch, verbs=(VERB_TICK,))
    registry = package.module(name=REGISTRY_MODULE, names=KIT_REGISTRY_NAMES)
    release = package.module(name=RELEASE_MODULE, names=START_UP_RELEASE_NAMES)
    working = fx.plain_directory(root=tmp_path / WORKING_DIRNAME)
    monkeypatch.chdir(path=working)
    target = deferring_copy(root=tmp_path / AVAILABLE_COPY_DIRNAME, checkout=True, hooklib=kit.hooklib)
    problems = preferred_problems(release=release, case=AVAILABLE_COPY_DIRNAME, directory=target)
    root = registered_root(kit=kit, registry=registry, root=tmp_path / HOST_ROOT_DIRNAME, directory=target)
    run_main(cli=kit.cli, hooks=kit.hooks, argv=host_argv(root=root, verb=VERB_TICK, delegated=True), capsys=capsys)
    calls = fx.stub_calls(root=target)
    if calls:
        problems.append(f"a --delegated tick ran the copy {target}: {calls} (design D6: it never delegates)")
    assert not problems, LINE_FEED.join(problems)


def healthy_tick_problems(*, kit: StartUpKit, root: Path, completed: subprocess.CompletedProcess[str]) -> List[str]:
    """A real ``tick`` process on the host root `root` exited ``EXIT_OK`` and left the snapshot in ``mode: stopped``
    with a ``last_tick`` that is a forge pass and ``healthy`` (design D14 steps 8 and 9, D15)."""
    problems: List[str] = []
    if completed.returncode != kit.cli.EXIT_OK:
        problems.append(
            f"the healthy tick exited {completed.returncode}, not EXIT_OK {kit.cli.EXIT_OK}; standard error "
            f"{completed.stderr!r} (design D14 step 8)"
        )
    snapshot = read_json_object(path=kit.paths.HostPaths(root=root).status)
    last = last_tick_of(snapshot=snapshot)
    if snapshot.get(FIELD_MODE) != MODE_STOPPED or last.get(FIELD_FORGE_PASS) is not True:
        problems.append(f"the healthy tick left {snapshot!r}, not mode stopped and a forge pass (design D14, D15)")
    if last.get(FIELD_OUTCOME) != OUTCOME_HEALTHY:
        problems.append(f"the healthy tick's last_tick is {last!r}, not {OUTCOME_HEALTHY} (design P-2.9)")
    return problems


def test_tick_exit_follows_its_health(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """P-2.9 (AC-2.9, design D14 steps 8 and 9). A real process: ``fleet.py --host-root <root> tick`` run as this
    interpreter from a plain directory under ``tmp_path`` (``fx.plain_directory``), bounded by
    ``fx.CHILD_TIMEOUT_SECONDS``, exits ``EXIT_OK`` and leaves the snapshot in ``mode: stopped`` with a ``last_tick``
    that is a forge pass (``forge_pass`` true) and ``healthy``. In process, with ``heartbeat.json`` a non-empty
    directory, so that the tick's heartbeat write fails and the tick is failing (design P-3.2), ``tick`` answers
    ``EXIT_FAILED``."""
    assert fx.ENTRY_SCRIPT.is_file(), fx.MISSING_ENTRY
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = start_up_kit(package=package, monkeypatch=monkeypatch, verbs=(VERB_TICK,))
    working = fx.plain_directory(root=tmp_path / WORKING_DIRNAME)
    monkeypatch.chdir(path=working)
    healthy = tmp_path / HEALTHY_ROOT_DIRNAME
    arguments = (str(fx.ENTRY_SCRIPT), *host_argv(root=healthy, verb=VERB_TICK))
    completed = fx.run_helper(arguments=arguments, cwd=working)
    problems = healthy_tick_problems(kit=kit, root=healthy, completed=completed)
    failing = tmp_path / FAILING_ROOT_DIRNAME
    host_paths = kit.paths.HostPaths(root=failing)
    host_paths.create_directories()
    host_paths.heartbeat.mkdir()
    (host_paths.heartbeat / HEARTBEAT_OCCUPANT).write_text(data="", encoding=TEXT_ENCODING)
    run = start_up_run(kit=kit, argv=host_argv(root=failing, verb=VERB_TICK), capsys=capsys)
    problems += main_exit_problems(
        label="a tick whose heartbeat write fails", run=run, expected=EXPECTED_EXIT_CODES[NAME_EXIT_FAILED]
    )
    assert not problems, LINE_FEED.join(problems)


@dataclass(frozen=True)
class RefusedConfigRuns:
    """The in-process ``keep`` and ``tick`` runs of the P-3.4 row on the host root `root`, each with a fresh
    ``fx.FakeClock`` as ``loop.SystemClock`` and its log captured by `caplog`."""

    kit: StartUpKit
    loop: ModuleType
    monkeypatch: pytest.MonkeyPatch
    capsys: pytest.CaptureFixture[str]
    caplog: pytest.LogCaptureFixture
    root: Path

    def problems(self, *, case: str, verb: str, member: Optional[str]) -> List[str]:
        """`verb` on the host root, whose config holds the refused shape `case`, answered ``EXIT_FAILED`` (not
        ``EXIT_BUSY``: the config is read before the lock) and logged the config file and `member`."""
        clock = fx.FakeClock()
        fake_system_clock(monkeypatch=self.monkeypatch, loop=self.loop, clock=clock)
        self.caplog.clear()
        run = start_up_run(kit=self.kit, argv=host_argv(root=self.root, verb=verb), capsys=self.capsys, clock=clock)
        label = f"{verb} with the config {case}"
        problems = main_exit_problems(label=label, run=run, expected=EXPECTED_EXIT_CODES[NAME_EXIT_FAILED])
        logged = LINE_FEED.join((self.caplog.text, run.err))
        config = self.kit.paths.HostPaths(root=self.root).config
        if not names_path(text=logged, path=config):
            problems.append(f"{label}: the log {logged!r} does not name {config} (design D4)")
        if member is not None and member not in logged:
            problems.append(f"{label}: the log {logged!r} does not name the member {member} (design D4)")
        return problems


def test_a_bad_config_fails_before_the_lock(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """P-3.4 (AC-3.4, design D4, D14 step 2): while a helper process holds the host lock (``fx.holding_lock``), for
    each config ``load_config`` refuses (``config_refusals``, the shapes of ``test_config_defaults_and_refusals``)
    written to the host root's ``config.json``, ``keep`` and ``tick``, in process from a plain directory under
    ``tmp_path`` (``loop.SystemClock`` replaced by an ``fx.FakeClock``), each answer ``EXIT_FAILED``, not
    ``EXIT_BUSY``, and the log names the file and, below the top level, the member."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = start_up_kit(package=package, monkeypatch=monkeypatch, verbs=(VERB_KEEP, VERB_TICK))
    loop = package.module(name=LOOP_MODULE, names=(NAME_SYSTEM_CLOCK,))
    working = fx.plain_directory(root=tmp_path / WORKING_DIRNAME)
    monkeypatch.chdir(path=working)
    root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = kit.paths.HostPaths(root=root)
    host_paths.create_directories()
    caplog.set_level(level=logging.INFO)
    runs = RefusedConfigRuns(kit=kit, loop=loop, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog, root=root)
    problems: List[str] = []
    with fx.holding_lock(path=host_paths.lock):
        for case, (text, member) in config_refusals().items():
            host_paths.config.write_text(data=text, encoding=TEXT_ENCODING)
            for verb in (VERB_KEEP, VERB_TICK):
                problems += runs.problems(case=case, verb=verb, member=member)
    assert not problems, LINE_FEED.join(problems)


def test_a_keeper_run_writes_only_fleet_state(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """P-UB-5 (UB-5, design D4, D10 step 1, D14): ``tick`` in process from a main checkout under ``tmp_path``
    (``fx.main_checkout``) whose ``scripts/github_wrapper.py`` is a stub that answers ``[]``, so start-up registers the
    checkout and the project-state stage serves it with the GitHub client. Afterwards its ``issues.json`` and
    ``events.jsonl`` exist in its fleet state directory (``paths.project_state_dir``), and every file new under
    ``tmp_path`` (``fx.tree_bytes`` before and after) lies under the host root's ``fleet/`` or that directory."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = start_up_kit(package=package, monkeypatch=monkeypatch, verbs=(VERB_TICK,))
    base = tmp_path.resolve()
    checkout = fx.main_checkout(root=base / SERVED_CHECKOUT_DIRNAME)
    scripts = checkout / fx.COPY_SCRIPTS_DIRNAME
    scripts.mkdir()
    (scripts / GITHUB_WRAPPER).write_text(data=EMPTY_LIST_WRAPPER_SOURCE, encoding=TEXT_ENCODING)
    monkeypatch.chdir(path=checkout)
    root = base / HOST_ROOT_DIRNAME
    before = fx.tree_bytes(root=base)
    start_up_run(kit=kit, argv=host_argv(root=root, verb=VERB_TICK), capsys=capsys)
    after = fx.tree_bytes(root=base)
    state_dir = kit.paths.project_state_dir(framework_root=checkout)
    problems = [
        f"{state_dir / name} does not exist: the checkout was not served (design D10)"
        for name in (CACHE_FILENAME, EVENTS_FILENAME)
        if not (state_dir / name).is_file()
    ]
    allowed = tuple(
        f"{directory.relative_to(base).as_posix()}/" for directory in (root / kit.hooklib.FLEET_DIRNAME, state_dir)
    )
    outside = sorted(name for name in set(after) - set(before) if not name.startswith(allowed))
    if outside:
        problems.append(f"the tick wrote {outside} under {base}, outside {list(allowed)} (UB-5)")
    assert not problems, LINE_FEED.join(problems)


# --- Design P-5.1: what the keeper imports and calls (AC-5.1, D1, D11, D12) ----------------------------------------
#: Design § Files: the keeper's modules, by their paths relative to the scripts directory.
DESIGN_KEEPER_MODULES: Tuple[str, ...] = (
    "fleet.py",
    "fleet_keeper/__init__.py",
    "fleet_keeper/errors.py",
    "fleet_keeper/installed_hooks.py",
    "fleet_keeper/discovery.py",
    "fleet_keeper/cli.py",
    "fleet_keeper/paths.py",
    "fleet_keeper/config.py",
    "fleet_keeper/registry.py",
    "fleet_keeper/host_lock.py",
    "fleet_keeper/release.py",
    "fleet_keeper/interpreter.py",
    "fleet_keeper/schedule.py",
    "fleet_keeper/stage.py",
    "fleet_keeper/safe_mode.py",
    "fleet_keeper/loop.py",
    "fleet_keeper/adapter.py",
    "fleet_keeper/legs.py",
    "fleet_keeper/runtime.py",
    "fleet_keeper/forge.py",
    "fleet_keeper/state.py",
    "fleet_keeper/snapshot.py",
    "fleet_keeper/commands/__init__.py",
    "fleet_keeper/commands/_start.py",
    "fleet_keeper/commands/keep.py",
    "fleet_keeper/commands/tick.py",
    "fleet_keeper/commands/status.py",
    "fleet_keeper/stages/__init__.py",
    "fleet_keeper/stages/project_state.py",
    "fleet_keeper/stages/framework_update.py",
    "fleet_keeper/adapters/__init__.py",
    "fleet_keeper/adapters/posix.py",
    "fleet_keeper/adapters/null.py",
    "fleet_keeper/forges/__init__.py",
    "fleet_keeper/forges/github.py",
    "fleet_keeper/runtimes/__init__.py",
)
NAME_STDLIB_MODULE_NAMES = "stdlib_module_names"
#: Every import's origin besides the standard library.
KEEPER_IMPORT_ROOTS = frozenset({fx.PACKAGE, fx.HOOKLIB, fx.SUPERVISOR, SUITE_SEMAPHORE_MODULE})
NETWORK_MODULES = frozenset({"urllib", "http", "socket", "ssl"})
ENVIRONMENT_NAMES = frozenset({"environ", "getenv", "putenv", "unsetenv"})
MULTIPROCESSING_MODULE = "multiprocessing"
SUBPROCESS_MODULE = "subprocess"
#: The keeper modules that may import ``subprocess``: the POSIX adapter, the GitHub client, the delegation and the
#: framework-update stage (issue #167).
SUBPROCESS_MODULES = frozenset(
    {
        "fleet_keeper/adapters/posix.py",
        "fleet_keeper/forges/github.py",
        "fleet_keeper/release.py",
        "fleet_keeper/stages/framework_update.py",
    }
)
OS_MODULE = "os"
#: The ``os`` members that start a process: ``system``, ``popen``, ``startfile`` and every ``exec*`` and ``spawn*``.
OS_PROCESS_NAMES = frozenset({"system", "popen", "startfile"})
OS_PROCESS_PREFIXES = ("exec", "spawn")
#: The members no keeper module reaches, by owner and name.
FORBIDDEN_MEMBERS = frozenset({(fx.SUPERVISOR, "project_dir"), (fx.HOOKLIB, "Context")})
#: The calls that import the module a string names, first or as ``name=``.
DYNAMIC_IMPORT_NAMES = frozenset({"import_module", "__import__"})
KEYWORD_NAME = "name"
ATTRIBUTE_LINENO = "lineno"
#: The credentials rule's home, ``test/test_e2e_layout.py``, loaded by path under a key of its own.
REPOSITORY_ROOT = fx.PAYLOAD_ROOT.parents[1]
E2E_LAYOUT_PATH = REPOSITORY_ROOT / "test" / "test_e2e_layout.py"
E2E_LAYOUT_MODULE = "keeper_e2e_layout"
#: A keeper module that breaks the rule once on each line after its docstring, the line each kind is shown on.
RULE_SAMPLE_MODULE = "fleet_keeper/rule_sample.py"
RULE_SAMPLE = LINE_FEED.join(
    (
        '"""A keeper module that breaks design P-5.1 once on each line after this one."""',
        "import yaml",
        "import urllib.request",
        "from http import client",
        "import socket",
        "import ssl",
        "import subprocess",
        "import multiprocessing",
        "from os import environ",
        "value = os.getenv(key)",
        "os.putenv(key, value)",
        "os.unsetenv(key)",
        "run(args=argv, env=variables)",
        "supervisor.project_dir()",
        "hooks.hooklib.Context()",
        "os.system(command)",
        "os.popen(command)",
        "os.execv(path, argv)",
        "os.spawnl(mode, path)",
        "os.startfile(path)",
        'importlib.import_module(name="socket")',
        'getattr(os, "environ")',
    )
)
RULE_SAMPLE_LINES: Tuple[int, ...] = tuple(range(2, len(RULE_SAMPLE.splitlines()) + 1))
#: A keeper module that keeps to the rule on every line: the delegation module, which may import ``subprocess``.
ALLOWED_SAMPLE_MODULE = "fleet_keeper/release.py"
ALLOWED_SAMPLE = LINE_FEED.join(
    (
        '"""A keeper module that keeps to design P-5.1 on every line."""',
        "from __future__ import annotations",
        "import json",
        "import os.path",
        "import subprocess",
        "import hooklib",
        "import supervisor",
        "import suite_semaphore",
        "from fleet_keeper import cli",
        "from . import paths",
        "hooklib.framework_root(project_dir=root)",
        "os.getpid()",
        'importlib.import_module(name="fleet_keeper.stages")',
        "subprocess.run(args=argv, cwd=root)",
    )
)


def load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file `path`, loaded by path as the module `name` once per process: registered in ``sys.modules`` before it
    runs, so its dataclasses resolve their module, and reused while that entry is the file's (precedent
    ``test/test_e2e_layout.py`` ``_load_by_path``)."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, ATTRIBUTE_FILE, ""))).resolve() == path.resolve():
        return loaded
    assert path.is_file(), f"{path} is not a file: design P-5.1 applies its credentials rule"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def keeper_sources() -> Dict[str, Path]:
    """``fleet.py`` and every ``.py`` file of ``fleet_keeper/``, byte-code caches left out, by their POSIX paths
    relative to the scripts directory."""
    files = [fx.ENTRY_SCRIPT, *sorted(fx.PACKAGE_DIR.rglob(pattern=f"*{fx.SCRIPT_SUFFIX}"))]
    return {
        path.relative_to(fx.SCRIPTS_DIR).as_posix(): path
        for path in files
        if path.is_file() and fx.BYTECODE_CACHE_DIRNAME not in path.parts
    }


def terminal_name(*, node: ast.AST) -> Optional[str]:
    """The last name `node` spells: ``a`` for ``a``, ``b`` for ``a.b``; None for any other expression."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def member_hit(*, owner: Optional[str], name: str) -> Optional[str]:
    """What design P-5.1 forbids in the member `name` of `owner` (an import's module, or the last name of an
    attribute's object): the environment's access, a process ``os`` starts, ``supervisor.project_dir`` or
    ``hooklib.Context``. None when it is allowed."""
    if name in ENVIRONMENT_NAMES:
        return f"reads or sets the environment: {name}"
    if owner == OS_MODULE and (name in OS_PROCESS_NAMES or name.startswith(OS_PROCESS_PREFIXES)):
        return f"starts a process outside subprocess: os.{name}"
    if (owner, name) in FORBIDDEN_MEMBERS:
        return f"reaches {owner}.{name}"
    return None


def module_hit(*, relative: str, module: str, stdlib: Collection[str]) -> Optional[str]:
    """What design P-5.1 forbids in the keeper module `relative` importing `module` (dotted); None when allowed."""
    parts = module.split(sep=MODULE_SEPARATOR)
    top = parts[0]
    if top in NETWORK_MODULES:
        return f"imports the network module {module}"
    if top == MULTIPROCESSING_MODULE:
        return f"imports {module}"
    if top == SUBPROCESS_MODULE and relative not in SUBPROCESS_MODULES:
        return f"imports {module} outside {sorted(SUBPROCESS_MODULES)}"
    if top not in stdlib and top not in KEEPER_IMPORT_ROOTS:
        return f"imports {module}, neither the standard library nor one of {sorted(KEEPER_IMPORT_ROOTS)}"
    return member_hit(owner=parts[-2], name=parts[-1]) if len(parts) > 1 else None


def string_constant(*, node: ast.AST) -> Optional[str]:
    """The text of `node` when it is a string constant."""
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def dynamic_module(*, call: ast.Call, layout: ModuleType) -> Optional[str]:
    """The module an ``import_module`` or ``__import__`` call names with a string constant, first or as ``name=``;
    None for any other call."""
    if layout.called_name(call=call) not in DYNAMIC_IMPORT_NAMES:
        return None
    given = [*call.args[:1], *(keyword.value for keyword in call.keywords if keyword.arg == KEYWORD_NAME)]
    names = [text for text in (string_constant(node=node) for node in given) if text is not None]
    return names[0] if names else None


def call_hits(*, relative: str, call: ast.Call, stdlib: Collection[str], layout: ModuleType) -> List[Optional[str]]:
    """What the call `call` breaks: a module it imports by name, and a member ``getattr`` and its kin name by a
    string (L's ``attribute_by_string``)."""
    hits: List[Optional[str]] = []
    module = dynamic_module(call=call, layout=layout)
    if module is not None:
        hits.append(module_hit(relative=relative, module=module, stdlib=stdlib))
    named = layout.attribute_by_string(node=call)
    if named is not None:
        owner = terminal_name(node=call.args[0]) if call.args else None
        hits.append(member_hit(owner=owner, name=named))
    return hits


def node_hits(*, relative: str, node: ast.AST, stdlib: Collection[str], layout: ModuleType) -> List[Optional[str]]:
    """What the node `node` of the keeper module `relative` breaks of design P-5.1 (None entries: nothing); a
    relative import stays inside the package."""
    if isinstance(node, ast.Import) or (isinstance(node, ast.ImportFrom) and node.level == 0):
        modules = layout.imported_modules(node=node)
        return [module_hit(relative=relative, module=module, stdlib=stdlib) for module in modules]
    if isinstance(node, ast.Attribute):
        return [member_hit(owner=terminal_name(node=node.value), name=node.attr)]
    if isinstance(node, ast.Name):
        return [member_hit(owner=None, name=node.id)]
    if isinstance(node, ast.keyword):
        return [f"passes {KEYWORD_ENV}=" if node.arg == KEYWORD_ENV else None]
    if isinstance(node, ast.Call):
        return call_hits(relative=relative, call=node, stdlib=stdlib, layout=layout)
    return []


def rule_hits(*, relative: str, tree: ast.Module, stdlib: Collection[str], layout: ModuleType) -> List[Tuple[int, str]]:
    """Each line of the keeper module `relative` that breaks design P-5.1's import and call rule, with what it breaks,
    sorted."""
    found = {
        (int(getattr(node, ATTRIBUTE_LINENO, 0)), hit)
        for node in ast.walk(node=tree)
        for hit in node_hits(relative=relative, node=node, stdlib=stdlib, layout=layout)
        if hit is not None
    }
    return sorted(found)


def rule_sample_problems(*, stdlib: Collection[str], layout: ModuleType, e2e_layout: ModuleType) -> List[str]:
    """Both rules shown on samples before they read the keeper: the import and call rule finds a hit on exactly the
    lines of ``RULE_SAMPLE`` after its docstring and none in ``ALLOWED_SAMPLE``; the credentials rule finds exactly
    the line ``test/test_e2e_layout.py`` names in its own sample."""
    sample = ast.parse(source=RULE_SAMPLE)
    hits = rule_hits(relative=RULE_SAMPLE_MODULE, tree=sample, stdlib=stdlib, layout=layout)
    found = tuple(sorted({line for line, _ in hits}))
    problems: List[str] = []
    if found != RULE_SAMPLE_LINES:
        problems.append(f"the rule found the sample's lines {list(found)}, not {list(RULE_SAMPLE_LINES)}: {hits}")
    kept = ast.parse(source=ALLOWED_SAMPLE)
    allowed = rule_hits(relative=ALLOWED_SAMPLE_MODULE, tree=kept, stdlib=stdlib, layout=layout)
    if allowed:
        problems.append(f"the rule found {allowed} in a sample that keeps to it")
    credentials = ast.parse(source=e2e_layout.CREDENTIAL_SAMPLE)
    lines = e2e_layout.credential_string_lines(tree=credentials, layout=layout)
    expected = e2e_layout.CREDENTIAL_SAMPLE_LINES
    if lines != expected:
        problems.append(f"the credentials rule found the sample's lines {lines}, not {expected}")
    return problems


def test_keeper_imports_and_calls_only_what_it_may(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-5.1 (AC-5.1, design D1, D11, D12), an AST walk of ``fleet.py`` and every ``fleet_keeper`` module, first
    asserted to be exactly design § Files' keeper modules. ``sys.stdlib_module_names`` is asserted present (CI runs
    Python 3.10; precedent ``test/test_framework_settings_readers.py``). Every import, and every module a call imports
    by a string, is the standard library, ``fleet_keeper``, ``hooklib``, ``supervisor`` or ``suite_semaphore``; none
    is ``urllib``, ``http``, ``socket``, ``ssl`` or ``multiprocessing``, and ``subprocess`` only in
    ``adapters/posix.py``, ``forges/github.py``, ``release.py`` and ``stages/framework_update.py`` (issue #167); no
    module names ``environ``, ``getenv``,
    ``putenv`` or ``unsetenv``, passes ``env=``, reaches ``os.system``, ``os.popen``, ``os.exec*``, ``os.spawn*``,
    ``os.startfile``, ``supervisor.project_dir`` or ``hooklib.Context``; and no string constant but a docstring names
    ``credentials``, the rule ``test/test_e2e_layout.py`` ``credential_string_lines`` applies to the e2e scenarios, that
    file loaded by path. Both rules are first shown on samples."""
    fx.load_package(monkeypatch=monkeypatch)
    sources = keeper_sources()
    missing = sorted(set(DESIGN_KEEPER_MODULES) - set(sources))
    unlisted = sorted(set(sources) - set(DESIGN_KEEPER_MODULES))
    assert not missing and not unlisted, (
        f"the keeper's modules are not design § Files' list: {missing} are missing, {unlisted} are not listed "
        "(design P-5.1 scans fleet.py and every fleet_keeper module)"
    )
    assert hasattr(sys, NAME_STDLIB_MODULE_NAMES), "this interpreter has no sys.stdlib_module_names (Python 3.10+)"
    stdlib = frozenset(getattr(sys, NAME_STDLIB_MODULE_NAMES))
    e2e_layout = load_by_path(path=E2E_LAYOUT_PATH, name=E2E_LAYOUT_MODULE)
    layout = load_by_path(path=Path(e2e_layout.LAYOUT_PATH), name=e2e_layout.LAYOUT_MODULE)
    problems = rule_sample_problems(stdlib=stdlib, layout=layout, e2e_layout=e2e_layout)
    for relative, path in sorted(sources.items()):
        tree = ast.parse(source=path.read_text(encoding=TEXT_ENCODING), filename=str(path))
        problems += [
            f"{relative}:{line}: {hit} (design P-5.1)"
            for line, hit in rule_hits(relative=relative, tree=tree, stdlib=stdlib, layout=layout)
        ]
        problems += [
            f"{relative}:{line}: a string constant but a docstring names credentials (design P-5.1)"
            for line in e2e_layout.credential_string_lines(tree=tree, layout=layout)
        ]
    assert not problems, LINE_FEED.join(problems)
