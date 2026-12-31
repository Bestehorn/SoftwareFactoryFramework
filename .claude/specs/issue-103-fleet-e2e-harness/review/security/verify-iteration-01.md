# Security review — issue #103 implemented diff, verify iteration 01 (origin/main...d4e0bee)

Scope: the `e2e` job and `report` in `.github/workflows/ci.yml`, `test/e2e/fake_claude.py`, `test/e2e/conftest.py`,
`test/e2e/e2e_session_hooks.py`, `test/e2e/verify_deployed_runner.py`, and the secret-placement pins in
`test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py` and `test/test_e2e_layout.py`. Read alongside:
`test/forge/ephemeral.py` `provision`, `prepare_clone`, `_origin_url`, `write_test_credential`; both
`write_credential.py`; `test/fleet_support/installed_clone.py`; `src/hooks/hooklib.py` `project_wrapper`,
`default_host_root`, `fleet_ownership`; `scripts/run_tests.py`; `test/e2e/pytest.ini` and `pyproject.toml` addopts.

## Checked, no defect

- Secrets in the `e2e` job. `SFF_TEST_TOKEN` and `SFF_GITLAB_TEST_TOKEN` each sit only in the step-level `env:` of
  their writer step. The job has no job-level `env:`, so the `run_checks.py --group e2e` step's environment holds
  neither. The job has no `permissions` key, so it gets the workflow's `contents: read`. The checkout has
  `persist-credentials: false`. `pip install` runs before either token file is written. The job has no
  upload-artifact step, so no token file leaves the runner. `secret_step_problems` pins every textual reference of
  each secret to its writer step in `forge`/`forge-gitlab` and `e2e`, and it is checked against an altered copy where
  the group step also takes the secret. The trigger is `pull_request`, not `pull_request_target`, so a fork PR gets no
  secret and the writer exits 1. That matches design § Security Considerations "Secrets" and the existing `forge` jobs.
- `report` expressions. The new `${{ needs.e2e.result }}` interpolations take values from GitHub's fixed result set.
  No PR-controlled context (title, branch, body) reaches a `run:` line.
- The clone's token. `provision` writes it to `<clone>/credentials/github-pat.txt` with mode `0o600`, excluded through
  `.git/info/exclude`. `_origin_url` holds no userinfo, so `.git/config` holds no token. The workspace comes from
  `tempfile.mkdtemp` (mode 0700), and `provision`'s `finally` runs `remove_tree` on it. The fake never reads the
  file. A `tool` step's input is never executed (`SessionLeg._tool` only emits it and hands it to PreToolUse hooks).
  No non-test module under `src/hooks/` names `credentials/` or a PAT file. The clone has no `scripts/` wrapper for
  `project_wrapper` to find, so no hook reaches a forge.
- The hook environment. `HookRunner._environment` copies `os.environ` and adds `CLAUDE_PROJECT_DIR`, for the child
  only. In CI that environment holds no secret (first bullet), so nothing new is exposed.
- Logs. On failure, the scenario's assertion message carries the stream, the fake's stderr and the decision-log
  lines. Those hold hook stdout/stderr and scenario-authored text, never a credential. `run_tests.py` passes
  `--tb=short`, and no config file sets `--showlocals`. So a traceback through `provision` or `read_test_token` never
  prints the `token` local. `write_test_credential` logs only the path it wrote.
- Paths built from input. `_canonical_session_id` accepts only `str(uuid.UUID(value))`. `parse_arguments` applies it
  before `_script_path` and `_transcript_path` are built, and `write_script` applies it too. So the script, transcript
  and `runs/<id[:8]>` paths hold only hex digits and hyphens and stay under the client directory and the clone. The
  upper-case and hex-only refusals are exercised by `test_an_argument_outside_the_leg_set_is_refused_before_any_hook`.
  `RunState.append` writes only `event` and `question`, and `_check_field` limits both to one `str.splitlines()`
  element.
- Subprocess use. Hooks run as argument lists: the exec form through `shutil.which`, the shell form as
  `sh -c <command>`. Their commands come only from the clone's installed `.claude/settings.json` and the scenario's
  `--settings`, the same inputs the real client runs. Each hook has its own timeout and is killed when it runs over.
  The scenario starts the fake with `-I`, no shell, `stdin=DEVNULL` and a bound.
- `conftest.py` loads its three modules by path from fixed repository paths. Importing it starts no process and
  reads no credential. `verify_deployed_runner.py` is outside the e2e group's `python_files`, so CI never imports
  `boto3` or reads AWS configuration.
- Reads under the home directory. `hooklib.host_root` is read only by `fleet_ownership` to check ownership. No gate
  writes under `~/.sff`, so a local e2e run writes nothing outside its workspace and clone through that path.
- The GitLab token is written in a job that has no GitLab scenario. AC-5.1 requires this, and requirements
  § Residuals records it. The design pass accepted it, so it is not re-raised here.

CLEAN
A: 0, B: 0, C: 0, D: 0

Verdict: READY
