# Codebase citations - issue #167 (origin/main f4adca0)

## The keeper's stage contract and tick

- `src/payload/scripts/fleet_keeper/stage.py`: `check_stage_module` (`STAGE`, `CLASS`, `ORDER`, `run(*, tick)`);
  `CLASS_OBSERVE`, `CLASS_ACT`, `CLASS_ADMIT`; `HOLDING_CONDITIONS` and `FAILURE_HELD_CLASSES` (`act` is held in safe
  mode and after an earlier failure of the tick); `runnable`; `TickContext` (`started_at`, `forge_pass`, `projects`,
  `legs`, `runtimes`, `expired`, `deadline_at`, `monotonic`, `remaining()`); `ProjectEntry` (`project`, `forge`,
  `cache`, `state`, `reason`, `available`, `snapshot_entry()` with `FIELD_DIRECTORY` to `FIELD_REASON`).
- `src/payload/scripts/fleet_keeper/stages/__init__.py`: discovery of every module not starting with `_`; the
  docstring names #167 among the issues that add a stage module "and edit no core module".
- `src/payload/scripts/fleet_keeper/stages/project_state.py`: `STAGE` `project-state`, `CLASS_OBSERVE`, `ORDER`;
  `run` serves each entry, records `state` and `reason`, raises one `StageError` after all; calls bounded by
  `tick.remaining()`.
- `src/payload/scripts/fleet_keeper/errors.py`: `KeeperError`, `StageError` ("A stage failed its tick"); messages name
  the file, directory, member or project, never a value of a forge answer.
- `src/payload/scripts/fleet_keeper/loop.py`: `run_stage` (a raising stage is `error` and fails the tick),
  `judged` (`abandoned` when the thread outlives the deadline, `failing` with any error, else `healthy`),
  `Keeper._begin` (a new `ProjectEntry` per project at every tick start), `Keeper._join_tick` (abandons at
  `deadline_at`), `Keeper._record_health`, `Keeper.snapshot_document` (`projects` is each `snapshot_entry()`),
  `Keeper.shut_down` (sets `tick.expired`), `WAIT_SLICE_SECONDS`; default `deadline_seconds`
  `hooklib.FLEET_TICK_DEADLINE_SECONDS`.
- `src/payload/scripts/fleet_keeper/schedule.py`: `TICK_INTERVAL_SECONDS`, `FORGE_PASS_INTERVAL_SECONDS`, `next_tick`.
- `src/payload/scripts/fleet_keeper/commands/tick.py`: `tick_once` (`Keeper.run_one`, one forge pass; exit 0 only
  when `healthy`).
- `src/payload/scripts/fleet_keeper/commands/status.py`: reads only the heartbeat, the snapshot and the condition files
  under the host root; `StatusReport.lines` writes `keeper`, `mode`, `conditions`, `last tick`, `idle`, then one
  `project` line per snapshot entry (`project_shown`: directory, state, reason); `--json` writes `keeper`,
  `heartbeat`, `conditions`, `status` (the snapshot as written).
- `src/payload/scripts/fleet_keeper/registry.py`: `Project` (`directory`, `framework_root`
  `hooklib.framework_root(project_dir=directory)`, `available`).
- `src/payload/scripts/fleet_keeper/forge.py`: `select_forge` takes the wrapper from
  `hooklib.project_wrapper(project_dir=project.framework_root)`, i.e. `<framework root>/scripts/`.
- `src/payload/scripts/fleet_keeper/forges/github.py`: `GitHubForgeClient.argv`, `list_output` (`subprocess.run` of
  `[sys.executable, *interpreter.marker_options(), <wrapper>, ...]`, `cwd` the project, `stdin` DEVNULL, captured,
  `timeout`, `check=False`, no `env`); `ForgeCallError` carries the exit code and standard error.
- `src/payload/scripts/fleet_keeper/interpreter.py`: `marker_options`; `TEST_MARKER_OPTION` is a copy pinned equal to
  the wrappers' by a unit test (the keeper imports neither wrapper family).
- `src/payload/scripts/fleet_keeper/paths.py`: `project_state_dir`.
- `src/hooks/hooklib.py`: `FLEET_TICK_DEADLINE_SECONDS`, `framework_root`, `project_wrapper`; no reader of
  `update.mode` (only `delivery_settings`).
- `src/payload/scripts/fleet.py`: the entry script (`keep`, `tick`, `status [--json]`).

## The check and the update steps

- `src/payload/scripts/framework_update_check.py`: module docstring "THE CALL CONTRACT" (Command, Exit status, Output,
  Cadence: "The keeper's tick calls it on every tick and runs the update steps on exit 10"); `EXIT_CURRENT`,
  `EXIT_ERROR`, `EXIT_USAGE` (also Python's own exit when the script is not installed), `EXIT_AVAILABLE`, `EXIT_HELD`,
  `EXIT_BUSY`, `EXIT_OFF`, `EXIT_NOT_CONFIGURED`; `run_check` (off and not configured answer before any git call;
  `_answer_from_record` throttles by the stamp and `update.check_interval_hours` plus `machine_offset_seconds`;
  `_answer_under_lock` one non-blocking lock attempt, busy otherwise); `main` (resolves `framework_settings.framework_roots`
  from the working directory; an error prints nothing on standard output); `LINE_OFF`, `LINE_BUSY`,
  `LINE_NOT_CONFIGURED`; every git child redirected (`common_git_dir` captured, `_run_listing` to temporary files).
- `src/payload/scripts/framework_update_issue.py`: docstring "EXIT STATUS" and "OUTPUT" (`file`: 0, 1, 2, 11, 12, 13,
  14, 15; lines `nothing to file`, `in-progress <tag>: issue #<N> (<how>)`, `held <tag>: skipped|rolled-back`, `landed
  <tag> on the trunk`, busy, off, not configured); `file_step` (needs an `available` record; reads `update.mode` at the
  trunk after its own fetch); `RECONCILE_PAUSE_SECONDS`, `RECONCILE_DEADLINE_SECONDS`, `WRAPPER_TIMEOUT_SECONDS`;
  "THE FORGE" (the wrapper run with `-X sff_test_marker` when its interpreter holds it); `main`.
- `src/payload/scripts/framework_settings.py`: `GIT_TIMEOUT_SECONDS`; its git calls are captured.
- `docs/framework-update-check.md`: "Exit status", "Output", "Cadence" (the keeper's tick; the session callers Remote
  Sync, `/continue-work` step 2, `/close-session` Step 3), the settings keys and defaults.
- `clients/claude/agents/issue-work-orchestrator.md`: Remote Sync step 1c (the check, then `file` on 10); SELECT "The
  framework update first". The same callers in `clients/claude/commands/continue-work.md`, `close-session.md` and the
  Kiro copies under `clients/kiro/`.

## Tests and the end-to-end check

- `src/payload/test/test_fleet_keeper.py`: `DESIGN_KEEPER_MODULES` (the exact module list of P-5.1),
  `KEEPER_IMPORT_ROOTS` (no `framework_settings` or `framework_update_check` import), `SUBPROCESS_MODULES` (the only
  modules that may import `subprocess`), `test_keeper_imports_and_calls_only_what_it_may` (no `env=`); `RunDouble`,
  `ProcessCall`, `ForbiddenCall`; `test_a_keeper_run_writes_only_fleet_state` (P-UB-5; its checkout holds no update
  script); `test_status_reports_and_writes_nothing`, `project_line_problems`, `project_entry_problems` (field-level
  checks).
- `src/payload/test/fleet_keeper_fixtures.py`: `load_package`, `project`, `FakeClock`, `fake_stage`, `fake_forge`,
  `main_checkout`, `tree_bytes`, `bounded_call`.
- `test/e2e/e2e_keeper.py`: `KEEPER_SOURCES` (no update script), `_install_keeper`, `_fleet_argv`, `_run_command`;
  asserts an idle keeper with no open issue. `test/e2e/conftest.py` `installed_clone`; `test/e2e/pytest.ini`
  (`python_files = e2e_*.py`); `test/test_e2e_layout.py` (scenario rules).
- `test/fleet_support/installed_clone.py` `installed_clone`, `InstalledClone`; `test/forge/ephemeral.py` `provision`,
  `credential_helper_arguments`.
- `test/forge/forge_framework_update.py`: the update source as a local bare repository with annotated release tags,
  the settings commit pushed to the trunk, the bounded re-list of a label's issues.
- `.github/workflows/ci.yml` job `e2e`: writes the test credential files, runs `python scripts/run_checks.py --group e2e`.

## Neighbouring work (not on origin/main)

- `.claude/worktrees/issue-109` (#109): `fleet_keeper/stages/board.py` (`STAGE` `board`, `CLASS_OBSERVE`, `ORDER`
  `board.BOARD_ORDER`, rows from `fleet_keeper.rows`); `stage.py` unchanged there.
- #110 adds `fleet_keeper/launcher.py`; #183 adds `framework_update_issue.py` exit 19.

## External

- docs.python.org/3/library/subprocess.html, `close_fds`: "On Windows, if close_fds is true then no handles will be
  inherited by the child process unless explicitly passed in the handle_list element of STARTUPINFO.lpAttributeList,
  or by standard handle redirection." `run`: "If the timeout expires, the child process will be killed and waited
  for."
- `.claude/specs/issue-90-daily-update-check/design.md` D5 "No pipes" (bpo-43346: on Windows `run` waits for every
  holder of the pipes after the kill).
