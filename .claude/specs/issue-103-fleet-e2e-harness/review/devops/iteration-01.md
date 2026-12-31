# DevOps / IaC review — issue #103 design, iteration 01

Lane: CI and operability of `design.md` D8, D9, D10, D11 and § Operability at d249a04.

## Checked, clean

- Worker count on CI (D8, Data flow 1): with `scripts/run_tests.py` `local_workers`, 2, 4 and 8 cores give `1 1 2` (evaluated).
  On one worker, `build_command(workers="local", extra=["test/e2e", "-o", "addopts="])` has no `-n`, so the job is
  already one process on ubuntu-latest, and the conftest's `pytest_cmdline_main` only matters on 8+ cores, as D8 says.
  `needs_slot` is True for `test/e2e`, so the job takes one host slot as `forge` does. It is False for D10's named
  verifier file.
- Bounds: every process the scenario path starts has a bound: `test/forge/ephemeral.py` `SUBPROCESS_TIMEOUT_SECONDS`
  (git, wrapper, sweep, delete), `test/fleet_support/installed_clone.py` `PROCESS_TIMEOUT_SECONDS`, and the fake's
  `SESSION_TIMEOUT_SECONDS`. No `ci.yml` job sets `timeout-minutes`, and `client-contract.yml`'s value belongs to its
  CodeBuild runner. This change has no path that can hang (residual C3).
- Shared `bestehorn-sff-test` organisation: `provision` sweeps for every scenario, and `is_leftover` keeps any
  `sff-test-*` repository created a day ago or less. `delete_leftover` counts a 404 as deleted. Concurrent `forge`,
  `e2e` and `client-contract` runs never delete each other's live repository.
- Report wiring (D11): `needs.e2e.result != success` fails the verdict on failure, cancelled and skipped. The new guard
  line starts with `if`, so `STATUS_ASSIGNMENT` (`^status=`) does not read it as an overwrite. That keeps
  `test/test_framework_install_ci_job.py` `verdict_problems` and L's `assert_fails_unless_forge_succeeded` true. Like
  `forge`, the job needs no artifact upload.
- Toolchain: `config/toolchain.json` `files` contains no file from § Files. `not_installed` `templates/ci/*` records
  `ci.yml` as the project's own. The job runs the installed `scripts/run_checks.py` `e2e_argv` unchanged (UB-5).
- `always-test-e2e.md`: the `e2e` job runs D9's scenario on every push, pull request and dispatch, and `report` judges
  it. No human step is involved.
- AWS verifier and `cdk/`: no `cdk/` file changes, and none names `e2e_runner_deployed` or `--group e2e`. The deploy's
  `verify` step stays automated. D10's command collects the named file through `isinitpath`, with configfile
  `test/e2e/pytest.ini`.
- Local run: the clone's hooks read only local tracking refs (`hooklib` framework freshness: "no network"), and
  `src/hooks/` contains no `Path.home`/`expanduser`, so a local run writes only inside its workspace. A missing
  credential raises `find_test_credential`'s `ForgeSetupError`, which names the file, as § Operability says.

## Findings

### C1 — Two docs become false once the `e2e` job writes the test credentials
Severity: C
Location: design.md § D10 (the three documents); § Files
Defect: D10 updates `docs/aws-runner.md`, the map's `test/e2e/` entry and the `ci.yml` header. It leaves two texts that
the change makes false: `docs/forge-suite.md` names only the forge jobs as writers and local users of the credential
files, and the map's `test/e2e_installer/` entry says the e2e group needs AWS access.
Evidence: `docs/forge-suite.md` "The test credential file": "Only a machine that runs the forge suite locally needs the
file; in CI, the `forge` job writes it from the secret." "The GitLab test credential file" says the same for
`forge-gitlab`. `docs/forLLMConsumption.md`, `test/e2e_installer/` entry: "Kept apart from `test/e2e/`, whose e2e
group needs AWS access". Every credential refusal points readers to `docs/forge-suite.md` (`ephemeral.SETUP_NOTE`),
and so does § Operability "Local runs".
Proposed-edit: add to D10's list "`docs/forge-suite.md` 'The test credential file' and 'The GitLab test credential
file': a local run of the e2e group also needs the GitHub file, and in CI the `e2e` job also writes both files from
their secrets". Extend D10's map bullet with "and removes 'whose e2e group needs AWS access' from the
`test/e2e_installer/` entry". Add `docs/forge-suite.md` to § Files "Changed".

### C2 — A timed-out fake gives a red scenario without the diagnostics § Operability promises
Severity: C
Location: design.md § D9 steps 3 and 4; § Operability "A red scenario"
Defect: when `subprocess.run(..., timeout=SESSION_TIMEOUT_SECONDS)` times out, `TimeoutExpired` escapes the test. That
failure therefore shows neither the fake's stderr nor the decision lines, although § Operability says a red scenario's
one assertion lists both.
Evidence: docs.python.org `subprocess.run`: "If the timeout expires, the child process will be killed and waited for.
The TimeoutExpired exception will be re-raised after the child process has terminated". `TimeoutExpired.stderr` holds
"Stderr output of the child process if it was captured by run()" and is "always bytes".
Proposed-edit: make D9 step 4's first bullet "the fake ended within `SESSION_TIMEOUT_SECONDS` (a
`subprocess.TimeoutExpired` is recorded as a problem with the `stdout` and `stderr` it carries, decoded); its exit code
is 0 and the last stream event is a `result` with `is_error` false;".

### C3 — Residual: the `e2e` job sets no `timeout-minutes`
Severity: C (residual, outside the ask)
Location: design.md § D11
Defect: nothing hangs today (see Bounds above). A later keeper scenario that started a `hang` session without a bound
would hold its runner until GitHub cancels the job, because the job, like every `ci.yml` job, sets no
`timeout-minutes`.
Evidence: docs.github.com workflow syntax, `jobs.<job_id>.timeout-minutes`: "The maximum number of minutes to let a
job run before GitHub automatically cancels it. Default: 360". In `.github/workflows/ci.yml`, no job sets the key.
Proposed-edit: none in this change. Add one line under design.md § Residuals: "The `e2e` job, like every `ci.yml` job,
sets no `timeout-minutes`; a scenario that uses `hang` bounds its own fake."

### D1 — Two sections give different contents for the failure message
Severity: D
Location: design.md § D9 step 4; § Security Considerations "Files"; § Operability "A red scenario"
Defect: Security says the failure message carries "the stream, the fake's stderr and decision-log lines". D9 and
Operability name only the stderr and the decision lines. With `--include-hook-events`, the stream holds every hook's
`hook_response` `exit_code` and `stderr`, which is the most useful record of a red run.
Proposed-edit: make D9 step 4's message "names each problem, the fake's stream and stderr, and the decision-log lines
read". Make § Operability "A red scenario" "lists every missing signal with the fake's stream, its stderr and the
decision lines".

## Verdict

READY: no A or B finding.

CLEAN

A: 0, B: 0, C: 3, D: 1
