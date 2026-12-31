# Codebase facts relied on — issue #107

Each fact names the file and the symbol it was read from (worktree at origin/main a6c3869).

## Host root and fleet layout (H1, #104)

- `src/hooks/hooklib.py` `HOST_ROOT_DIRNAME` (`.sff`), `default_host_root` (`Path.home() / .sff`, raises
  `HostRootUnavailableError` when the home is unresolvable or relative), `host_root_or_none`.
- `hooklib.fleet_heartbeat_path` builds `<host root>/fleet/host/heartbeat.json` from `FLEET_DIRNAME`,
  `FLEET_HOST_DIRNAME`, `FLEET_HEARTBEAT_FILENAME`; `fleet_record_path` and `fleet_stop_path` build
  `fleet/legs/<S>.json` and `fleet/stop/<S>`, keyed on the whole session id (`SESSION_ID_RE`).
- `hooklib.FLEET_HEARTBEAT_FIELDS` = (`FLEET_FIELD_KEEPER_ID`, `FLEET_FIELD_BEAT_AT`); `HEARTBEAT_FORMAT` is
  `utc_stamp`'s format; `FLEET_TICK_DEADLINE_SECONDS` ("defined here for the keeper to import") and
  `FLEET_HEARTBEAT_STALE_SECONDS` (twice the deadline).
- `.claude/specs/issue-104-fleet-parked-release/design.md` field table: heartbeat `keeper_id` is "the token the
  keeper draws once at each start"; ownership check 10 compares the heartbeat's `keeper_id` with the record's.
- `hooklib.write_json_atomic(path, data, sort_keys)`: temp file beside the target, `os.replace`, False on OSError.
- `hooklib.FleetError(message, details=None)` is the fleet exception base.

## Locks (F1, #94)

- `src/payload/scripts/suite_semaphore.py` `try_lock(*, fd)` / `unlock(*, fd)`: first byte, `msvcrt.locking` on
  Windows, `fcntl.flock` elsewhere; "lock only a dedicated lock file, never a file another process reads". Module
  docstring: the kernel releases the lock the moment the holder exits; `selftest` proves death-release.
- `suite_semaphore.EXIT_BUSY` (75) is the precedent busy exit code.

## Project state and run files

- `hooklib.agent_state_dir(directory, host)` = `<directory>/<config dir>/agent-state`; `hooklib.framework_root`
  never raises and answers the project directory when no root record is usable; `Context.state_base` is the
  agent-state directory of the framework root.
- `hooklib.ORCHESTRATOR_DIRNAME`, `RUNS_DIRNAME`, `RESUME_FILENAME` locate `runs/<id>/resume_state.md`;
  `StateCache.field(path, name)` reads the last plain `Name: value` line (name upper-cased); `STATE_MODE`,
  `STATE_SESSION_ID`, `STATE_PHASE`, `STATE_PARKED_ON`; `mode_is_fleet` matches `FLEET_MODE`.
- `hooklib.local_marker(project_dir, host)`, `marker_tag(line)`, `release_tag_key(tag)` read and order
  `FRAMEWORK_COMMIT` release tags; `hooklib.HOSTS` = (`CLAUDE`, `KIRO`); `CLAUDE.hooks_dir` `.claude/hooks`,
  `KIRO.hooks_dir` `.kiro/hooks-bin`. `src/payload/scripts/framework_update_check.py` `installed_tag` takes the
  greater tag of the two markers.
- `hooklib.project_wrapper(project_dir)`: `scripts/<host>_wrapper.py` from `delivery.host`, else the first of
  `gitlab_wrapper.py`, `github_wrapper.py` that exists; gates run it in the project directory.

## Discovery precedents

- `src/hooks/hooks.py` `discover_gates`: hooks dir on `sys.path`, sorted `gate_*.py`, an import failure is
  reported on stderr and skipped, sorted by `ORDER`.
- `src/payload/scripts/github_wrapper.py` `_discover_command_modules`: `pkgutil.iter_modules` over
  `COMMANDS_PACKAGE`, `PRIVATE_MODULE_PREFIX` modules skipped, `register(subparsers)` with a `handler` default.
- Entry-beside-package precedents: `github_wrapper.py` + `github_api/`, `framework_install.py` +
  `framework_installer/`; each inserts its own directory on `sys.path`.

## Forge

- `src/payload/scripts/github_api/commands/_issue_list.py` `cmd_issue_list`: `issue list --state open` prints
  every page's issues, pull requests left out, as one JSON list; failure exits 1 with nothing on stdout.
  docs.github.com/en/rest/issues/issues#list-repository-issues: each issue carries `number`, `labels[].name`,
  `assignees[].login`, `updated_at`.
- `github_api/commands/_common.py` `TEST_MARKER_OPTION` (`sff_test_marker`), `marker_set()` reads
  `sys._xoptions`; `github_wrapper.py` `_refuse_unless_ephemeral` serves only `sff-test-*` origins under it;
  `_load_token` reads `credentials/github-pat.txt` under the framework root.

## Supervisor

- `src/hooks/supervisor.py` puts its own directory on `sys.path` and imports `hooklib as lib`; `judge(request,
  now, *, project_dir, host_root)`; `project_dir()` reads `CLAUDE_PROJECT_DIR` from the environment.

## Tests and CI

- `test/e2e/conftest.py` fixture `installed_clone`: its own ephemeral repository, cloned, hook runtime installed;
  `test/fleet_support/installed_clone.py` copies only tracked `src/hooks/` into `<clone>/.claude/hooks/` and writes
  no `FRAMEWORK_COMMIT` and no `scripts/`; `test/forge/ephemeral.py` `prepare_clone` writes the clone's PAT file
  and points `origin` at the `sff-test-*` repository.
- `test/test_e2e_layout.py`: scenarios are `e2e_*.py`, call neither `provision` nor `installed_clone`, carry no
  skip, and no string constant names `credentials`.
- `.github/workflows/ci.yml` job `e2e` runs `python scripts/run_checks.py --group e2e`; `scripts/run_checks.py`
  `e2e_argv` runs `run_tests.py test/e2e -o addopts=`.
- `.github/workflows/client-contract.yml` `pull_request.paths` and `test/test_client_contract_layout.py`
  `SUITE_PATHS` (checked by `test_the_workflow_runs_on_suite_pull_requests_and_weekly_only`) list the suite, the
  shared fixture and the workflow file only.
- `config/toolchain.json` lists no workflow; its `not_installed` note: `.github/workflows/ci.yml` "is the
  project's own".
- `src/payload/scripts/framework_installer/layout.json` lists every shipped script row; `github_wrapper.py` and
  `github_api/` carry `group` `github`, `gitlab_wrapper.py` and `gitlab_api/` `group` `gitlab`, `suite_semaphore.py`
  and `framework_settings.py` no group; `test/test_framework_install_layout.py` pins the shared rows, so a fleet row
  is an install change.
- `github_api/commands/_common.py` and `gitlab_api/commands/_common.py` each define `TEST_MARKER_OPTION` itself.
- `hooklib.project_wrapper` reads `delivery.host` through `delivery_settings`, which loads the project's own
  `scripts/framework_settings.py` by path (`_settings_module`); with no host set and both wrappers present it
  answers `gitlab_wrapper.py`.
- `test/test_framework_settings_readers.py` precedent: an import rule checked against `sys.stdlib_module_names`
  after asserting the interpreter has it (CI runs Python 3.10).
- `src/payload/scripts/framework_settings.py` settings are per project (`config/framework.json`), not per host.

## Documents against code

- `docs/reports/fleet-keeper-design-2026-12-04.md` §5.7 "New `src/payload/scripts/fleet/` with `fleet.py`"; §8
  "It is one standard-library Python file"; the issue asks for discovered modules.
- Same report §2 "host lock `~/.claude/fleet/host/keeper.lock`" against `hooklib.HOST_ROOT_DIRNAME` `.sff`.
- `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 K1 AC-5 "stop on an empty backlog" against the issue's
  "idle on an empty backlog until stopped".
- `.claude/rules/project-specific.md` rule 1: this repository's own `.github/workflows/` are project files changed
  by ordinary PRs; `config/toolchain.json` lists no workflow.
