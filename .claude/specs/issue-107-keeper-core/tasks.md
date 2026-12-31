# Tasks — issue #107: the keeper core (`fleet.py keep|tick|status`, the tick loop, rebuildable state)

Tier: L. Inputs: `requirements.md` (AC-1.1 to AC-5.8, UB-1 to UB-6) and `design.md`, approved at iteration 04
(DL-030). A TEST task writes the rows of design § Correctness Properties it names, each asserting that property's
oracle; a property whose subjects land in different waves is split, its unit part in the wave of its module and its
start-up part in wave 5. An IMPL task builds the D-sections it cites. In `Files:`, `fleet.py` and a path starting
`fleet_keeper/` are under `src/payload/scripts/`; `…keeper.py` is `src/payload/test/test_fleet_keeper.py` and
`…fixtures.py` is `src/payload/test/fleet_keeper_fixtures.py`.

Every wave:

- **Product paths only.** No task edits `CLAUDE.md`, `.claude/` outside this spec directory, `.kiro/`, `.githooks/`,
  the installed `scripts/`, an install path `config/toolchain.json` lists (a key of its `files`), or a path design
  § Files does not name. The one workflow edited, `.github/workflows/client-contract.yml` (D16), is a project file
  that `config/toolchain.json` does not list (DL-032).
- **Layered.** A module imports only modules of earlier waves or of its own task; a task that owns a chain
  (`adapter.py` before `legs.py` and `runtime.py`) owns every file of it (DL-031). No file names a `src/payload/`
  path that a later wave creates: no file of waves 1 and 2 names `src/payload/scripts/fleet.py`, which 3.3 creates,
  and no docstring names a later wave's `fleet_keeper` module by its `src/payload/scripts/` path (`test/test_layout.py`
  `test_every_framework_path_named_in_a_live_file_exists` reads untracked files too).
- **Red on an assertion.** `…keeper.py` loads `…fixtures.py` by path at import, as `test_framework_installer_lock.py`
  `_load_fixtures` does; the fixtures import only the standard library, pytest and Hypothesis at module level. Each
  row loads the package with `fx.load_package(monkeypatch=...)` in its own body (a Hypothesis row inside its
  `pytest.MonkeyPatch.context()`, never in a `@given` function): it asserts `fleet_keeper/__init__.py` is a file,
  puts `src/payload/scripts` and `src/hooks` first on `sys.path`, and sets aside a cached `fleet_keeper`, `hooklib`
  or `supervisor` module loaded from elsewhere, restoring every `sys.modules` entry, an absent one included.
  `Package.module(name=..., names=...)` asserts the file and each name (`framework_installer_fixtures.import_checked`).
  A double of a keeper base class (`FakeForge`) is built from the loaded module inside the test.
- **No skip, no xfail.** Hypothesis only where design § Testing Strategy or § Correctness Properties names it. Every
  host root is `tmp_path`; a row that runs `keep` or `tick` start-up, and every real-process row, runs with its
  working directory under `tmp_path`, a real process bounded by a timeout. Every in-process row that reaches
  start-up step 7 replaces start-up's `signal` with the recording double through `monkeypatch`. No file this change adds under `src/` names `fleet_support`,
  `client_contract` or `forge_ephemeral` in a string other than a docstring
  (`test_client_contract_layout.py` `test_shipped_code_imports_nothing_from_the_test_tree`, in every wave).
- A row marked `(pins)` is an existing row that runs unchanged, green in both runs. Each IMPL task writes the module
  docstring of every file it writes. `mypy src` also checks `…keeper.py` and `…fixtures.py`.
- A wave runs its commands red (`evidence/red/wave-N.txt`), then its IMPL tasks, then, after `git add` of the wave's
  new files, the same commands green (`evidence/green/wave-N.txt`), each through `scripts/run_tests.py`; `…keeper.py`
  runs with `--workers 1` from wave 2, where its first real-process rows land. One commit per wave.

## Wave 1 — the package root, the hooks loader, discovery, the pure deciders, host paths

```
python scripts/run_tests.py src/payload/test/test_fleet_keeper.py test/test_client_contract_layout.py \
  test/test_layout.py
```

Red: every new row of 1.1 fails on `load_package`'s assertion.

- [x] 1.1 TEST: `…fixtures.py` (new): `load_package`, `Package`; `hooks_copy(*, root, directories)`, a copy root
  whose `.claude/hooks` and `.kiro/hooks-bin` hold the named files copied from `src/hooks/`, or a `hooklib.py` that
  is not this checkout's; `throwaway_package(*, root, name, modules)`. `…keeper.py` (new):
  `test_hooks_load_from_the_first_complete_candidate` (P-5.2 in process: `.claude/hooks` lacking `supervisor.py`,
  and once more lacking `hooklib.py`, beside a complete `.kiro/hooks-bin` loads from `.kiro/hooks-bin`; both complete
  loads from `.claude/hooks`; the product layout loads `src/hooks`; none complete raises `HooksImportError` naming
  every candidate; a foreign `hooklib` raises it naming the directory);
  `test_hooks_candidates_are_the_hosts_hooks_dirs` (P-5.2: equal to `hooklib.CLAUDE` and `hooklib.KIRO` `hooks_dir`);
  `test_discovery_imports_in_name_order_and_reports_failures` (P-5.3, D2: name order; a `_` module never imported;
  an import error, a check error and a `duplicate` key each a `DiscoveryFailure` with the exception's type and
  message, the module skipped; a module written after a first `discover` found by the next);
  `test_next_tick_follows_the_table` (Hypothesis over timelines, P-2.1, P-2.3);
  `test_safe_mode_agrees_with_a_reference_model` (Hypothesis, P-3.1/3.3);
  `test_marker_option_is_the_wrappers` (D11: `TEST_MARKER_OPTION` equals the constant of both wrappers'
  `commands/_common.py`, read from their AST; `marker_options()` is empty, and `("-X", TEST_MARKER_OPTION)` while
  `sys._xoptions` holds it through `monkeypatch`);
  `test_host_paths_follow_hooklib` (D4: the heartbeat path is `hooklib.fleet_heartbeat_path`'s, the table's other
  paths lie under `hooklib.FLEET_DIRNAME` and `FLEET_HOST_DIRNAME`, a project record is named by the sha256 hex of
  the path string; creating the directories calls a `Path.mkdir` double once per missing level, from the host root
  down, each with `mode=0o700`; `project_state_dir` is D10 step 1's). — Files:
  src/payload/test/fleet_keeper_fixtures.py, src/payload/test/test_fleet_keeper.py — Validates: AC-1.3, AC-2.1,
  AC-2.3, AC-3.1, AC-3.3, AC-5.2, AC-5.3, AC-5.5, UB-5 — Pair: 1.2 to 1.5
- [x] 1.2 IMPL: `__init__.py`; `errors.py` (§ Components: `KeeperError(message, details=None)` and its subclasses);
  `installed_hooks.py` (D3: `HOOKS_CANDIDATES`, the product-layout candidate, `REQUIRED_HOOKLIB_NAMES`,
  `InstalledHooks`, `load`). — Files: fleet_keeper/__init__.py, fleet_keeper/errors.py,
  fleet_keeper/installed_hooks.py — Validates: AC-5.2 — Pair: 1.1
- [x] 1.3 IMPL: `discovery.py` (D2: `discover(*, package, check)`, `Discovered`, `DiscoveryFailure`, the private
  prefix, `importlib.invalidate_caches`, the `duplicate` reason). — Files: fleet_keeper/discovery.py — Validates:
  AC-5.3 — Pair: 1.1
- [x] 1.4 IMPL: `schedule.py` (D7: `TICK_INTERVAL_SECONDS`, `FORGE_PASS_INTERVAL_SECONDS`, `TickDecision`, the pure
  `next_tick`); `safe_mode.py` (D9: `SafeMode`, `record`). — Files: fleet_keeper/schedule.py, fleet_keeper/safe_mode.py
  — Validates: AC-2.1, AC-2.3, AC-3.1, AC-3.3 — Pair: 1.1
- [x] 1.5 IMPL: `paths.py` (D4: `HostPaths` and its table, the directory creation, `project_state_dir`);
  `interpreter.py` (D11: `TEST_MARKER_OPTION`, `marker_options`). — Files: fleet_keeper/paths.py,
  fleet_keeper/interpreter.py — Validates: AC-1.3, AC-5.5, UB-5 — Pair: 1.1

## Wave 2 — config, registry, host lock, release, adapters and legs, the runtime interface, the forge, liveness

```
python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_keeper.py
python scripts/run_tests.py test/test_client_contract_layout.py test/test_layout.py
```

Red: the new rows fail on `Package.module`'s assertion; wave 1's rows stay green.

- [x] 2.1 TEST: `…fixtures.py` gains `lock_attempt(*, path)`, a helper process's `suite_semaphore.try_lock` answer on
  `path`; `holding_lock(*, path)`, a helper process holding it until the context exits; `write_marker(*, root, host,
  tag)`; `stub_copy(*, root, exit_code)`, a `scripts/fleet.py` that records its argv and its own `try_lock` answer on
  the host lock file of the `--host-root` it is given, with this checkout's `suite_semaphore`, and exits
  `exit_code`. `…keeper.py` gains:
  `test_config_defaults_and_refusals` (P-3.4: an absent file and absent members take the two defaults; a file that is
  no object, a `safe_mode` that is no object, and each member as a `bool`, a non-`int` and zero each raise
  `ConfigError` naming the file and the member);
  `test_registry_records_and_lists_projects` (D4: `register` writes `{"project": <resolved path>}` once, a second call
  leaving its bytes; `projects` keeps the absolute-path records sorted by path, lists a relative path, a non-string
  and a non-object as skipped records, and answers `available` false without `.git`);
  `test_host_lock_excludes_another_process` (P-1.2: held, `lock_attempt` answers False and a second `HostLock` raises
  `HostLockBusyError`; released, True);
  `test_highest_copy` (Hypothesis over tag sets, P-1.4); `test_copy_of_reads_the_markers` (D6: None without
  `scripts/fleet.py`; the greater release of both hosts' markers; a None release without one);
  `test_delegate_runs_the_copy` (P-1.4: on a `stub_copy`, the recorded argv holds the marker options, `--delegated`
  and the arguments, and `delegate` answers its exit code);
  `test_adapter_selection` (P-5.4: `PLATFORMS`, then `OS_NAMES`, in name order, else None);
  `test_posix_adapter_starts_a_group_and_kills_it` (P-5.4, `Popen` and `killpg` doubles on every platform:
  `start_new_session=True`, `stdin=DEVNULL`, `stderr=STDOUT`, the argv and cwd; SIGKILL to the group only while
  `poll` answers None; a `ProcessLookupError` absorbed); `test_null_adapter_starts_nothing` (P-5.4: each `spawn` and
  `terminate` recorded in order; `complete` ends `wait`);
  `test_leg_table_reports_each_exit` (D12: a completed `NullProcess` leaves `running()` and reaches `on_exit` as
  `LegExit(session_id, project, exit_code, ended_at)`; with no adapter `start` raises `NoAdapterError`);
  `test_runtime_requires_every_method` (P-5.6);
  `test_github_client_runs_the_project_wrapper` (P-5.5, a `subprocess.run` double: argv exactly
  `[sys.executable, *marker_options(), <wrapper>, "issue", "list", "--state", "open"]`, the project as `cwd`,
  `stdin=DEVNULL`, the timeout given, no `env`; `TimeoutExpired` and a non-zero exit raise `ForgeCallError` with the
  exit code and standard error); `test_forge_answer_parser` (Hypothesis over answers, P-5.5: `ForgeAnswerError` names
  the entry's index and the field and no value of the answer); `test_select_forge_matches_the_wrapper` (D11:
  `github_wrapper.py` gives the GitHub client, no wrapper and `gitlab_wrapper.py` give None);
  `test_package_contracts_refuse_a_miss` (P-5.3: a throwaway module missing one member fails
  `check_adapter_module`, `check_forge_module` and `check_runtime_module`, D2's checks named as
  `stage.check_stage_module` is);
  `test_liveness_follows_the_gates` (P-2.7's `liveness` cases: `running` within
  `hooklib.FLEET_HEARTBEAT_STALE_SECONDS` of `now` either way; `stale` beyond it, with an empty field or an
  unparsable `beat_at`; `stopped` with no heartbeat and a `mode: stopped` snapshot; `absent` otherwise);
  `test_status_snapshot_round_trips` (D15). — Files: src/payload/test/fleet_keeper_fixtures.py,
  src/payload/test/test_fleet_keeper.py — Validates: AC-1.1 to AC-1.5, AC-2.2, AC-2.7, AC-3.4, AC-4.2, AC-4.4,
  AC-5.3 to AC-5.6 — Pair: 2.2 to 2.7
- [x] 2.2 IMPL: `config.py` (D4 Config: `KeeperConfig`, `load_config`, `DEFAULT_ENTER_AFTER_FAILING_TICKS`,
  `DEFAULT_LEAVE_AFTER_HEALTHY_TICKS`). — Files: fleet_keeper/config.py — Validates: AC-3.4 — Pair: 2.1
- [x] 2.3 IMPL: `host_lock.py` (D5: `HostLock` over `suite_semaphore.try_lock` and `unlock`, the owner-only open,
  `HostLockBusyError`). — Files: fleet_keeper/host_lock.py — Validates: AC-1.1, AC-1.2 — Pair: 2.1
- [x] 2.4 IMPL: `release.py` (D6: `Copy`, `copy_of`, `highest`, `delegate` with its signal handling). — Files:
  fleet_keeper/release.py — Validates: AC-1.4, AC-1.5 — Pair: 2.1
- [x] 2.5 IMPL: `adapter.py`, `adapters/posix.py`, `adapters/null.py`, `legs.py` (D12, D2's adapter check);
  `runtime.py` and `runtimes/__init__.py` (D13, D2's runtime check). — Files: fleet_keeper/adapter.py,
  fleet_keeper/adapters/__init__.py, fleet_keeper/adapters/posix.py, fleet_keeper/adapters/null.py,
  fleet_keeper/legs.py, fleet_keeper/runtime.py, fleet_keeper/runtimes/__init__.py — Validates: AC-2.2, AC-5.3,
  AC-5.4, AC-5.6 — Pair: 2.1
- [x] 2.6 IMPL: `registry.py` (D4 Registry: `Project`, `register`, `projects`, the skipped records); `forge.py`,
  `forges/github.py` (D11, D2's forge check). — Files: fleet_keeper/registry.py, fleet_keeper/forge.py,
  fleet_keeper/forges/__init__.py, fleet_keeper/forges/github.py — Validates: AC-1.3, AC-4.2, AC-4.4, AC-5.3, AC-5.5
  — Pair: 2.1
- [x] 2.7 IMPL: `snapshot.py` (D14 `liveness`; D15 `write_status`, `read_status`). — Files: fleet_keeper/snapshot.py
  — Validates: AC-2.7 — Pair: 2.1

## Wave 3 — the stage contract, the issue cache, the command line and `status`, the client-contract trigger

```
python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_keeper.py
python scripts/run_tests.py test/test_client_contract_layout.py test/test_layout.py
```

Red: the new rows fail on `Package.module`'s assertion, and the real-process row on `fleet.py`'s `is_file()`; 3.2's
row on the workflow's `paths`, and `test/test_layout.py` `test_every_framework_path_named_in_a_live_file_exists` on
`src/payload/scripts/fleet.py`.

- [x] 3.1 TEST: `…fixtures.py` gains `write_run(*, base, run_id, fields)`, a `runs/<id>/resume_state.md` of plain
  `Name: value` lines; `tree_bytes(*, root)`, every file under `root` with its bytes; `copy_root(*, root)`,
  `fleet.py` and `fleet_keeper/` copied into `<root>/scripts/`. `…keeper.py` gains:
  `test_runnable_matches_the_table` (P-2.5, exhaustive over class × condition subset × earlier failure);
  `test_stage_and_command_contracts_refuse_a_miss` (P-5.3: `stage.check_stage_module`, `cli.check_command_module`);
  `test_cache_holds_only_the_named_fields` (P-4.3: Hypothesis over issue lists, the written `issues.json` holds per
  issue exactly `number`, `labels`, `assignees`, `updated_at`, sorted, beside D10's top-level members; example:
  `fleet_runs` over one run in fleet `MODE` and one not answers exactly the first's `SESSION_ID`, `CURRENT_ISSUE`,
  `PHASE`, `PARKED_ON`, the run files byte-equal);
  `test_cache_round_trips` (Hypothesis, P-4.1: `load_cache(write_cache(c)) == c`); `test_load_cache_refuses`
  (D10 step 3: an absent file raises `CacheMissingError`; no JSON, another `format`, a missing list and an entry with
  a field missing, extra or mistyped raise `CacheUnreadableError`);
  `test_status_reports_and_writes_nothing` (P-2.7: `cli.main` with `status` and `status --json`, its oracles; the
  `subprocess.Popen` and `suite_semaphore.try_lock` doubles fail the test when called; exit `EXIT_OK`; `EXIT_FAILED`
  with `hooklib.default_host_root` raising `HostRootUnavailableError`; a relative `--host-root` exits `EXIT_USAGE`);
  `test_fleet_py_refuses_incomplete_hooks` (P-5.2, real process: `fleet.py status` in a `copy_root` whose one hooks
  directory lacks `supervisor.py` exits `EXIT_FAILED`, its standard error naming every candidate). — Files:
  src/payload/test/fleet_keeper_fixtures.py, src/payload/test/test_fleet_keeper.py — Validates: AC-2.5, AC-2.7,
  AC-3.2, AC-4.1 to AC-4.3, AC-5.2, AC-5.3 — Pair: 3.3
- [x] 3.2 TEST: `test/test_client_contract_layout.py`: `SUITE_PATHS` gains `src/payload/scripts/fleet.py` and
  `src/payload/scripts/fleet_keeper/**` (P-5.8); the docstring of
  `test_the_workflow_runs_on_suite_pull_requests_and_weekly_only` names the keeper; every other row (pins, P-UB-6).
  — Files: test/test_client_contract_layout.py — Validates: AC-5.8, UB-6 — Pair: 3.4
- [x] 3.3 IMPL: `stage.py` (D9: `STAGE_CLASSES`, the conditions, `runnable`; D7 `TickContext` and the entry of its
  `projects`: the D4 `Project`, D10's `cache` and D15's `projects` fields, which 4.3 fills and 4.2 writes to the
  snapshot; D2 `check_stage_module`); `state.py` (D10: `CACHE_FORMAT`, `STATE_CURRENT_ISSUE`, `IssueCache`,
  `FleetRun`, `load_cache`, `write_cache`, `append_event`, `fleet_runs`); `cli.py` (D14: the parser from discovered
  commands with the hidden `--delegated`, `CommandContext`, the exit codes, `check_command_module`, `main`; D4's host
  root); `commands/status.py` (D14 `status.py`); `fleet.py` (D1). — Files: fleet_keeper/stage.py,
  fleet_keeper/state.py, fleet_keeper/cli.py, fleet_keeper/commands/__init__.py, fleet_keeper/commands/status.py,
  fleet.py — Validates: AC-2.5, AC-2.7, AC-3.2, AC-4.1 to AC-4.3, AC-5.2, AC-5.3 — Pair: 3.1
- [x] 3.4 IMPL: `on.pull_request.paths` gains the two paths in `SUITE_PATHS`' order; nothing else changes (D16). —
  Files: .github/workflows/client-contract.yml — Validates: AC-5.8, UB-6 — Pair: 3.2

## Wave 4 — the tick loop and the project-state stage

```
python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_keeper.py
python scripts/run_tests.py test/test_client_contract_layout.py test/test_layout.py
```

Red: the new rows fail on `Package.module`'s assertion for `loop` or `stages.project_state`.

- [x] 4.1 TEST: `…fixtures.py` gains `FakeClock` (design § Testing Strategy, every behaviour its paragraph names);
  `fake_forge(*, forge)`, a `ForgeClient` subclass that records each call and answers a given list or raises, offered
  as a discovered forge module whose `WRAPPER` is `github_wrapper.py`; `fake_stage(*, name, stage_class, order,
  run)`, a module meeting D2's stage contract that records each `TickContext`; `project(*, root, checkout,
  wrapper)`; the P-4.1 double that makes every opening of one `events.jsonl` raise `PermissionError` on the first
  tick only (precedent `src/hooks/tests/test_framework_root.py` `refuse_reading`). `…keeper.py` gains, with `Keeper`
  built directly, its stages handed in, `NullAdapter` and `FakeClock`:
  `test_ticks_start_one_interval_apart` (P-2.1, the loop example); `test_a_leg_exit_starts_a_forge_pass` (P-2.2);
  `test_heartbeat_is_the_gates` (P-2.4); `test_a_host_condition_holds_admission` (P-2.5, one case per file);
  `test_an_overrun_tick_is_abandoned` (P-2.6); `test_request_stop_ends_the_loop` (P-2.8: from the first of two fake
  stages, the second `not-started`, `run()` answers 0); `test_stop_handlers_register` (P-2.8: a fake `signal` module
  with and without SIGBREAK); `test_safe_mode_runs_only_observe` (P-3.2);
  `test_a_skipped_stage_module_fails_every_tick` (P-5.3: a stages `Discovered` holding a failure);
  `test_each_cause_rebuilds_once` (P-4.1, one case per cause); `test_a_rebuild_caches_the_runs_and_the_answer`
  (P-4.3's stage part: the project holds, with `base` = `hooklib.agent_state_dir(directory=<checkout>) /
  hooklib.ORCHESTRATOR_DIRNAME` (where D10 step 2 reads), one `write_run` whose `MODE` is `hooklib.FLEET_MODE` and
  one whose `MODE` is not, and the rebuilt `issues.json` holds in `runs` exactly the first's `SESSION_ID`,
  `CURRENT_ISSUE`, `PHASE`, `PARKED_ON`, and in `issues` exactly the four fields of `FakeForge`'s answer, sorted as
  D10 states); `test_a_rebuild_changes_no_claim` (P-4.2);
  `test_unserved_projects_leave_the_tick_healthy` (P-4.4: a project without `.git` and one without a wrapper shown
  `unavailable` and `unsupported`, the tick `healthy`). — Files: src/payload/test/fleet_keeper_fixtures.py,
  src/payload/test/test_fleet_keeper.py — Validates: AC-2.1 to AC-2.6, AC-2.8, AC-3.1, AC-3.2, AC-4.1 to AC-4.4,
  AC-5.3 — Pair: 4.2, 4.3
- [x] 4.2 IMPL: `loop.py` (D7: `Keeper`, `run`, `run_one`, `TickOutcome`, `Clock`, `SystemClock`,
  `WAIT_SLICE_SECONDS`, the tick-start steps and the heartbeat; D8: the tick thread, the deadline join, `abandoned`
  and `skipped` ticks; D9's failing-tick rule over `SafeMode`; D12 `leg_exited`; D14 step 7's
  `install_stop_handlers`; D15's snapshot after each tick, its `projects` from 3.3's entries). — Files:
  fleet_keeper/loop.py — Validates: AC-2.1 to AC-2.6, AC-2.8, AC-3.1, AC-3.2, AC-5.3 — Pair: 4.1
- [x] 4.3 IMPL: `stages/project_state.py` (D10 steps 1 to 6, the one `StageError` naming each failed project, D15's
  project states, all written into 3.3's `projects` entries). — Files: fleet_keeper/stages/__init__.py,
  fleet_keeper/stages/project_state.py — Validates: AC-4.1 to AC-4.4 — Pair: 4.1

## Wave 5 — start-up, `keep` and `tick`, the import rule, the end-to-end check, the map

```
python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_keeper.py
python scripts/run_tests.py test/test_client_contract_layout.py test/test_e2e_layout.py test/test_layout.py \
  test/test_instruction_corpus_budget.py
python scripts/run_tests.py --workers 1 test/e2e/e2e_keeper.py -o addopts=
```

The third command needs the forge suite's GitHub token file (`docs/forLLMConsumption.md` § Testing). Red: each
start-up row first asserts `commands.keep` or `commands.tick` through `Package.module`; P-5.1 fails on its scanned
set; the scenario as 5.2 says.

- [ ] 5.1 TEST: `…fixtures.py` gains `main_checkout`, `linked_worktree` (`git init`, `git worktree add`) and
  `plain_directory`. `…keeper.py` gains:
  `test_a_busy_lock_refuses_keep_and_tick` (P-1.1, real process under `holding_lock`);
  `test_keep_holds_the_lock_and_stops_cleanly` (P-1.2, P-2.8: `keep` in process with `loop.SystemClock` replaced by
  `FakeClock` through `monkeypatch`; a scripted action records
  `lock_attempt`, False, then calls the recorded SIGTERM handler; exit 0, no heartbeat, `mode: stopped`,
  `lock_attempt` True);
  `test_tick_registers_only_a_main_checkout` (P-1.3);
  `test_tick_defers_to_the_highest_available_copy` (P-1.4: a registered checkout holding a `stub_copy` with a higher
  marker; the same copy in a project without `.git` starts no child); `test_a_delegated_run_never_delegates` (P-1.5);
  `test_tick_exit_follows_its_health` (P-2.9: real process in a `plain_directory`, exit 0, a healthy forge-pass
  `last_tick` and `mode: stopped`; in process with `heartbeat.json` a non-empty directory, exit 1);
  `test_a_bad_config_fails_before_the_lock` (P-3.4, under `holding_lock`);
  `test_keeper_imports_and_calls_only_what_it_may` (P-5.1: the scanned set first asserted to be design § Files'
  keeper modules; `sys.stdlib_module_names` asserted present; the credentials rule through
  `test/test_e2e_layout.py` `credential_string_lines`, loaded by path);
  `test_a_keeper_run_writes_only_fleet_state` (P-UB-5: after `tick` in a `main_checkout` whose
  `scripts/github_wrapper.py` is a stub that prints `[]`, so the project is served and its `issues.json` and
  `events.jsonl` exist afterwards, asserted, every new file of `tree_bytes` lies under `<host root>/fleet/` or the
  project's fleet state directory). — Files:
  src/payload/test/fleet_keeper_fixtures.py, src/payload/test/test_fleet_keeper.py — Validates: AC-1.1 to AC-1.5,
  AC-2.8, AC-2.9, AC-3.4, AC-5.1, UB-5 — Pair: 5.3
- [ ] 5.2 TEST: `test/e2e/e2e_keeper.py` (new): `test_the_keeper_starts_ticks_reports_and_stops(installed_clone)`,
  design § Testing Strategy "End-to-end check" steps 1 to 5, every wait bounded; problems collected and asserted
  once, the message carrying the keeper's log, the last `status.json` and the `status --json` output; a `finally`
  kills a keeper still running; it calls neither `provision` nor `installed_clone` and names no credential.
  Collected by `test/e2e/pytest.ini`, run by the `e2e` job of `.github/workflows/ci.yml`, both unchanged. Red: `keep`
  exits `EXIT_USAGE`. — Files: test/e2e/e2e_keeper.py — Validates: AC-5.7, UB-4 — Pair: 5.3
- [ ] 5.3 IMPL: `commands/_start.py` (D14 steps 1 to 9: D4's host root and directories, `load_config` before any
  lock, `register` in a main checkout, D6's delegation unless `--delegated`, discovery and `select_adapter`,
  `HostLock` with D5's log line and `EXIT_BUSY`, `Keeper`, the `running` snapshot, `install_stop_handlers`, the stop
  path); `commands/keep.py`, `commands/tick.py`. A file of an earlier wave that 5.1's P-5.1 scan refuses is fixed
  under 5.3, which owns it for wave 5. — Files: fleet_keeper/commands/_start.py, fleet_keeper/commands/keep.py,
  fleet_keeper/commands/tick.py — Validates: AC-1.1 to AC-1.5, AC-2.8, AC-2.9, AC-3.4, AC-5.1, AC-5.7, UB-5 — Pair:
  5.1, 5.2
- [ ] 5.4 IMPL: one pointer to `src/payload/scripts/fleet.py` and `fleet_keeper/` (`keep`, `tick`, `status`; not
  installed until S1 #125), naming `…keeper.py` and `e2e_keeper.py` in the `e2e` job, the map under its cap. —
  Files: docs/forLLMConsumption.md — Validates: AC-5.7 (the check it names) — Pair: 5.1, 5.2 (the behaviour stated)

## Final

E2E: `test/e2e/e2e_keeper.py` (5.2), run by the `e2e` job of `.github/workflows/ci.yml`.

- [ ] F.1 VERIFY: the closing checks, the CI verdict and the #107 note.
  - Before the one push: `python scripts/run_checks.py --group lint --group types --group security`, every failure it
    lists fixed in one pass; `git diff --name-only origin/main...HEAD` names no path under `src/hooks/`, no file of
    UB-2, UB-3 or UB-4 and no key of `config/toolchain.json` `files` (P-UB-1..4); requirements § Residuals'
    findings-ledger row (#104's residual) written with `python scripts/memory_compile.py ledger add` once
    `python scripts/memory_compile.py search` finds none, and committed; the `adversarial-verifier` and the review
    lanes on the diff; `evidence/REPORT.md` naming each wave's red and green captures.
  - One push and the PR (`python scripts/github_wrapper.py create-pr`); the PR's `ci` run awaited with
    `python scripts/github_wrapper.py wait-run <id> --timeout-seconds 540` in the foreground (Bash timeout 600000),
    re-issued on exit 11; `get-run` and `get-jobs` show `success` on the head SHA for every job: each `verify` leg,
    `forge`, `forge-gitlab`, both `installer-e2e` runners, `e2e`, whose log from `get-logs <id>` reports
    `test_the_keeper_starts_ticks_reports_and_stops` passed, none skipped (the end-to-end evidence), and `report`;
    the `client-contract` run of the head SHA, found with `list-runs --workflow client-contract.yml` and confirmed
    with `get-run` (AC-5.8's oracle is 3.2's row), awaited and green the same way. A red run
    is read whole and every cause fixed before one more push; `evidence/REPORT.md` names each run.
  - The requirements' and design's § Residuals as one note on #107 through
    `python scripts/github_wrapper.py comment-issue 107 --body-file <file>`, the body written with the Write tool
    under the worktree's `tmp/` and removed after.

  Files: evidence/REPORT.md, docs/findings-ledger.md — Depends: 1.1 to 5.4 — Validates: AC-5.7, AC-5.8, UB-1 to UB-4

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1, AC-1.2 | 2.1, 5.1 | 2.3, 5.3 |
| AC-1.3 | 1.1, 2.1, 5.1 | 1.5, 2.6, 5.3 |
| AC-1.4, AC-1.5 | 2.1, 5.1 | 2.4, 5.3 |
| AC-2.1, AC-3.1 | 1.1, 4.1 | 1.4, 4.2 |
| AC-2.2 | 2.1, 4.1 | 2.5, 4.2 |
| AC-2.3 | 1.1, 4.1 | 1.4, 4.2 |
| AC-2.4, AC-2.6 | 4.1 | 4.2 |
| AC-2.5, AC-3.2 | 3.1, 4.1 | 3.3, 4.2 |
| AC-2.7 | 2.1, 3.1 | 2.7, 3.3 |
| AC-2.8 | 4.1, 5.1 | 4.2, 5.3 |
| AC-2.9 | 5.1 | 5.3 |
| AC-3.3 | 1.1 | 1.4 |
| AC-3.4 | 2.1, 5.1 | 2.2, 5.3 |
| AC-4.1 | 3.1, 4.1 | 3.3, 4.3 |
| AC-4.2 | 2.1, 3.1, 4.1 | 2.6, 3.3, 4.3 |
| AC-4.3 | 3.1, 4.1 | 3.3, 4.3 |
| AC-4.4 | 2.1, 4.1 | 2.6, 4.3 |
| AC-5.1 | 5.1 | 5.3; the scan covers every keeper module of 1.2 to 5.3 |
| AC-5.2 | 1.1, 3.1 | 1.2, 3.3 |
| AC-5.3 | 1.1, 2.1, 3.1, 4.1 | 1.3, 2.5, 2.6, 3.3, 4.2 |
| AC-5.4, AC-5.6 | 2.1 | 2.5 |
| AC-5.5 | 1.1, 2.1 | 1.5, 2.6 |
| AC-5.7 | 5.2; F.1 | 5.3, 5.4 |
| AC-5.8 | 3.2; F.1 | 3.4 |
| UB-1, UB-2, UB-3 | F.1 (diff; their suites in CI) | none: no task edits those files |
| UB-4 | 5.2 (`test/test_e2e_layout.py` green); F.1 | none: no task edits those files |
| UB-5 | 1.1, 5.1 | 1.5, 5.3 |
| UB-6 | 3.2 (pins) | 3.4 |

GAP: 0.
