# Research — where the fleet end-to-end harness meets the codebase (for issue #103)

Gathered by a spec-researcher burst on 2026-12-30 in this worktree. Every statement cites the file it was read from.

## X1's installed clone (`test/fleet_support/installed_clone.py`)

- `installed_clone(*, checkout, workspace)` is a `@contextmanager` (not a pytest fixture) yielding
  `InstalledClone(repository, clone, state_base)`; `InstalledClone.run_dir(*, session_id)` is
  `<state_base>/issue-work-orchestrator/runs/<sid[:8]>`; `InstalledClone.decision_lines(*, name, decision)` returns the
  matching lines of `.hook-decisions/*.log`. Also public: `install_framework`, `hook_files`, `InstalledCloneError`,
  `InstallCommandError`, `HookMappingError`, `SettingsFileError`.
- It installs only the hook runtime: `_copy_hook_files` copies the tracked files of `src/hooks/` to their
  `framework_installer/layout.json` targets under `.claude/hooks/`; `_registered_hooks` runs
  `[sys.executable, "-I", <clone>/.claude/hooks/hooks.py, "registration"]`; `_write_settings` writes that `hooks`
  value into `<clone>/.claude/settings.json`. No rules, scripts or wrapper.
- It creates and deletes the repository: it runs inside `forge_ephemeral.provision(...)` (`test/forge/ephemeral.py`)
  with `SubprocessWrapperRunner(directory=clone)` and `SubprocessGitRunner(clone=clone)`; `provision`'s `finally` runs
  `delete_ephemeral` then `remove_tree(workspace)`.
- Its pytest fixture lives in `test/client_contract/conftest.py` (`installed_clone(worker_id)`, function scope): it
  calls `EPHEMERAL.refuse_distributed_run(worker_id=..., command=CONTRACT_COMMAND)` and uses a
  `tempfile.mkdtemp(prefix="sff-contract-")` workspace. The e2e suite needs its own fixture in `test/e2e/conftest.py`.
- Offline tests: `test/test_installed_clone.py`. Live: `.github/workflows/client-contract.yml` job `client-contract`
  (CodeBuild runner, `timeout-minutes: 105`, `concurrency: {group: client-contract}`, writes the GitHub credential
  with `python test/forge/write_credential.py`, runs `python scripts/run_tests.py --workers 1 test/client_contract`).

## `test/e2e/` and the e2e group

- `test/e2e/pytest.ini`: `[pytest]` with `python_files = e2e_*.py` only. `test/e2e/conftest.py`: no fixtures; puts the
  repository root first on `sys.path` so `cdk` imports, and must stay import-safe (the default collection imports it).
- `test/e2e/e2e_runner_deployed.py` imports `boto3.session` and `cdk.*` at module level, runs
  `ACCOUNT_ENTRIES = load_accounts()` at collection, and opens `boto3.session.Session(profile_name=entry.profile,
  region_name=entry.region)` with the profile of `config/aws_accounts.json`. It has no guard; the module says "CI holds
  no AWS access" and the `ci.yml` header says the e2e group "needs AWS access and is not run here". In a GitHub-hosted
  job `.[dev]` installs boto3, so it collects and then fails (read from the code; no run confirms the exception).
- `src/payload/scripts/run_checks.py` `e2e_argv` returns `(PY, <framework>/scripts/run_tests.py, "test/e2e", "-o",
  "addopts=")`, or a passing print when `test/e2e/` is absent; `ON_REQUEST_GROUPS = ("e2e",)` keeps it out of
  `GROUP_ORDER`; `invoke` runs from the checkout root. No `--workers` is passed, so `run_tests.py` uses
  `local_workers()` (`max(1, min(4, cores // 4))`): on 8+ cores that is xdist with 2+ workers, and
  `refuse_distributed_run` raises for any `worker_id` other than `master`. The installed `scripts/run_checks.py` has
  the same arguments.
- The default suite: `pyproject.toml` `testpaths` includes `test`; `e2e_*.py` stays out only because no
  `python_files` is set there (`test/test_e2e_layout.py` `test_the_default_configuration_collects_no_e2e_test`). A
  helper in `test/e2e/` must not be named `test_*.py`.
- `test/test_e2e_layout.py` `test_the_e2e_group_collects_one_test_per_entry` requires exactly one collected test and
  `test_the_e2e_configuration_holds_only_its_python_files` pins `pytest.ini` exactly.

## `.github/workflows/ci.yml`

| Job | Runner | Credential step | Command |
|---|---|---|---|
| `forge` | ubuntu-latest | env `SFF_TEST_TOKEN`, `python test/forge/write_credential.py` → `credentials/github-sff-testing-pat.txt` | `python scripts/run_tests.py --workers 1 test/forge` |
| `forge-gitlab` | ubuntu-latest | env `SFF_GITLAB_TEST_TOKEN`, `python test/forge_gitlab/write_credential.py` → `credentials/gitlab-sff-testing-pat.txt` | `... --workers 1 test/forge_gitlab` |
| `installer-e2e` | matrix ubuntu/windows, `fail-fast: false` | none | `... --workers 1 test/e2e_installer -o addopts=` |

- Every job: checkout with `persist-credentials: false`, Python 3.10, `pip install -e ".[dev]"`; no `timeout-minutes`;
  workflow concurrency `ci-${{ github.ref }}`.
- `report`: `needs: [verify, forge, forge-gitlab, installer-e2e]`, `if: always()`, `run_checks.py --summary-from
  reports | tee verdict.txt`, one `if [ "${{ needs.<job>.result }}" != "success" ]; then status=1; fi` per job,
  `exit "$status"`.
- Tests pinning the workflow: `test/test_forge_suite_layout.py` (`test_the_report_judges_the_forge_job` requires
  `sorted(needs)` to equal exactly the four jobs; `test_the_secret_reaches_one_step` requires exactly one
  `SFF_TEST_TOKEN` reference; triggers pinned; its constant `JOB_E2E = "installer-e2e"` is taken);
  `test/test_forge_gitlab_layout.py` `test_the_gitlab_secret_reaches_one_step` (exactly one `SFF_GITLAB_TEST_TOKEN`);
  `test/test_framework_install_ci_job.py` (the `installer-e2e` job); `test/cdk/test_boundaries.py` (every job on
  ubuntu-latest except the matrix job); `test/test_release_workflow.py` (permissions, concurrency).

## The hooks of an installed project

- `hooks.py` `registration_block` produces the `hooks` block: each entry `{"type":"command","command":"python",
  "args":["-I","-X","utf8","-c",LAUNCHER,<event>],"timeout":...}`; `REGISTRATION_TIMEOUTS` SessionStart 30, PreToolUse
  60, Stop 60; PreToolUse carries a `matcher` from `tool_matcher`; StopFailure is registered when a gate declares it
  (`gate_stop_failure`).
- `LAUNCHER` reads `CLAUDE_PROJECT_DIR`, else the cwd; in a fresh clone (no `framework-root.json`) it runs
  `<clone>/.claude/hooks/hooks.py`. `main(argv)` reads stdin and calls `dispatch(event, payload_text)` →
  `hooklib.Decision(exit_code, stdout, stderr)`.
- Payload fields read (`hooklib.Payload`): `session_id` (validated by `SESSION_ID_RE`), `cwd`, `transcript_path`,
  `source`, `hook_event_name`, `tool_name`, `tool_input.command`; elsewhere `tool_input.run_in_background`
  (`gate_no_sleep`), `session_crons` (`gate_issue_loop`), StopFailure `error`, `error_details`,
  `last_assistant_message` (`gate_stop_failure`). Several Stop gates read the transcript. No gate reads
  `stop_hook_active`. Documented shapes: `test/client_contract/schemas/hook_payloads.json`, `stream_events.json`.
- Blocking: exit 2 with the reason on stderr (`hooklib.block`); SessionStart and StopFailure are `NON_BLOCKING_EVENTS`
  (exit forced to 0); SessionStart stdout is context (`merge_stdout`, `hookSpecificOutput.additionalContext`); a
  raising Stop gate blocks. A gate is turned off by `hooks.config.json` `disabled_gates`.
- Tests that drive hooks: `hooks.selftest` `spawn`, `src/hooks/tests/test_dispatcher.py` `_spawn`/`_spawn_entry`
  (`[python, *INTERPRETER_FLAGS, "-c", LAUNCHER, event]`, `input=payload`, `cwd=project`, `CLAUDE_PROJECT_DIR=project`;
  `_spawn_entry` runs a settings entry's `command` and `args` as written), `src/hooks/tests/test_framework_follow_e2e.py`
  `hook()`. The selftest's Stop check is `returncode == 2 and "UNFINISHED" in stderr`.

## `test/forge/ephemeral.py`

- `provision(*, checkout, workspace, wrapper, git)`: run id and name, `read_test_token(find_test_credential(...))`,
  `prepare_clone` (`git init`, `<clone>/credentials/github-pat.txt` 0600, excluded in `.git/info/exclude`),
  `sweep_leftovers` (only `sff-test-*` older than a day), `create_ephemeral` (private, `auto_init`), `fetch_seed`
  (refuses a seed holding `.github/workflows/`), yield; `finally` `delete_ephemeral` (this run's repository only) and
  `remove_tree`. `TEST_ORGANIZATION = "bestehorn-sff-test"`. `find_test_credential` looks for
  `credentials/github-sff-testing-pat.txt` in the checkout, then the main working tree, else `ForgeSetupError`.

## The design reports

- `docs/reports/fleet-keeper-design-2026-12-04.md` §5 item 8: the real keeper with a fake standard-library `claude`
  against an ephemeral `sff-test-*` repository (admit, park, land, answer, kill and resume, stop) — the keeper
  issues' scenarios, not this one's.
- `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F6: the issue's criteria; F6 "is the first issue to edit
  ci.yml"; both credentials written "so later GitHub and GitLab scenarios need no workflow edit"; later issues add
  scenarios, align `fake_claude.py` with X1's schema fixtures, and add a fake `kiro-cli` and `codex`. The real client
  runs with `--output-format stream-json --verbose --settings <fleet settings> --max-turns <cap>`; X1's real leg also
  passes `--include-hook-events` (`session_builder.HOOK_EVENTS_FLAG`).

## Conflicts the design must settle

1. `--group e2e` in a GitHub-hosted job also runs the AWS verifier `e2e_runner_deployed.py`, which fails there.
2. `test/test_e2e_layout.py` pins exactly one collected test and the exact `pytest.ini`.
3. Adding the job fails three workflow layout tests: the two "secret referenced once" tests and the exact `report`
   needs list.
4. `e2e_argv` passes no `--workers`; on 8+ cores X1's distributed-run refusal fires.
5. The fake's flags: X1's leg also passes `--include-hook-events`; an API-error category reaches the hooks only
   through a StopFailure payload; "Stop gate disabled" is either `hooks.config.json` `disabled_gates` or the fake not
   running Stop hooks.
