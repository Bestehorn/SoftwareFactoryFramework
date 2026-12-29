# Design — issue #99: the client-contract suite (plan key X1)

Tier: M. Criteria: `requirements.md` (AC-1.1 to AC-10.1, UB-1 to UB-6). Decisions: `decisions/decision-log.md`.

## User Prompts

The ask is issue #99's body and work items (`prompt.md`). The operator's prompts on it (verbatim, `prompts.md`):

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

> "Shall I create the runner role and the webhook filter group with the dev profile?" - yes, but make sure that this
> is done using CDK. Generally, we do not want to make manual changes to AWS infrastructure (this is one of the rules
> in our framework). All changes happen through CDK, so that if we decide later on add additional accounts to
> aws_accounts.json, then this will only be one single addition to this file and not a bunch of follow-up
> configurations.

> The token is now in the file. Check if this works and if it has the necessary access rights.

> Run the probe job

## Overview

`test/client_contract/` is a second live tree beside `test/forge/`, with its own `pytest.ini`. Each of its four
scenario modules drives real `claude -p` sessions on Amazon Bedrock. Each scenario gets a clone of its own ephemeral
`sff-test-*` repository, with the hook runtime installed by `test/fleet_support/installed_clone.py`. One argument-list
builder starts every session as a keeper leg (DL-002). A scenario judges design-note assumptions, logs one verdict line
per judgement, checks every observed stream event and hook payload against two committed shape fixtures, and then
asserts. `.github/workflows/client-contract.yml` runs a probe and then the suite as root on the dev CodeBuild runner
(DL-003). Default-collection tests cover the offline parts and the workflow. A final wave with no code records the
verdicts and corrects `.claude/rules/project-specific.md`.

## Design

### Components

| Path (suite files under `test/client_contract/`) | Role | Main symbols |
|---|---|---|
| `pytest.ini` | suite configuration | forge's four keys, `python_files = contract_*.py` |
| `conftest.py` | the per-scenario fixture | `_load_installed_clone`, fixture `installed_clone` |
| `test/fleet_support/installed_clone.py` | provision and install | `hook_files`, `install_framework`, `installed_clone`, `InstalledClone` |
| `session_builder.py` | the only `claude` starter | `CLAUDE`, `SessionPlan`, `arguments`, `start`, `SessionRun`, `ContractSessionError` |
| `settings_writer.py` | the settings file | `BASE_ENV`, `dev_region`, `write_settings`, `broken_credentials_env` |
| `stream_reader.py` | the stream file | `read_events`, `kind_of`, `init_event`, `final_result`, `index_of` |
| `payload_shapes.py` | shapes and comparison | `json_type`, `shape_of`, `load_fixture`, `compare`, `SHAPE_PREFIX` |
| `verdict_log.py` | verdict lines | `VERDICT_PREFIX`, `Verdict`, `log_verdict`, `expectation_problem` |
| `capture_hook.py` | hook payload recorder | `main` |
| `runner_probe.py` | the probe step | `main` |
| `schemas/stream_events.json`, `schemas/hook_payloads.json` | shape fixtures | none |
| `contract_resume.py` | AC-5.2 to 5.4, AC-6.1, AC-7.1, AC-7.2 | `PLANS`, `test_a_resumed_session_keeps_its_run` |
| `contract_stop_gate.py` | AC-5.1 | `PLANS`, `test_a_blocking_stop_gate_holds_the_turn` |
| `contract_cold_resume.py` | AC-7.3 | `PLANS`, `test_a_cold_resume_against_a_held_wait` |
| `contract_broken_credentials.py` | AC-7.4 | `PLANS`, `test_a_session_without_credentials_names_the_category` |
| `.github/workflows/client-contract.yml` | the job | job `client-contract` |
| `test/test_client_contract_layout.py` | default: AC-1.x, AC-3.2, AC-3.3, AC-8.8, UB-1 | see Testing Strategy |
| `test/test_installed_clone.py` | default: AC-2.4 | see Testing Strategy |
| `test/test_contract_shapes.py` | default: AC-6.4 | see Testing Strategy |

Helpers use only the standard library. Scenario and default-test modules also use pytest, and one default test uses
Hypothesis (already in the dev extra).

### Collection (AC-1.1 to AC-1.3)

`pytest.ini` holds `EXPECTED_FORGE_CONFIGURATION`'s keys with `python_files = contract_*.py`. It sets no
`--import-mode`, so pytest's default `prepend` puts `test/client_contract/` on `sys.path`. Scenarios and
`runner_probe.py` therefore import the helpers by module name. The helper names are distinctive so they shadow no other
module. The default collection (`pyproject.toml`: `test_*.py`, `--import-mode=importlib`) collects nothing in the suite
but does import `conftest.py`. So `conftest.py` imports only the standard library and pytest. At import its one action
is loading `test/fleet_support/installed_clone.py` by path under `fleet_installed_clone`, as `test/forge/conftest.py`
`_load_ephemeral` does. No suite module skips, xfails, deselects or ignores anything: every failure is an assertion.

### The installed clone (AC-2.1 to AC-2.4)

`installed_clone.py` loads `test/forge/ephemeral.py` under `forge_ephemeral`. It also loads the `framework_installer`
package from `src/payload/scripts/framework_installer/` by path: its `__init__.py` is empty, and `layout.py` imports
`framework_installer.errors` by absolute name. Where `sys.modules` already holds either entry, the existing one is
reused.

- `hook_files(*, checkout)` returns, for each path `git ls-files -z -- src/hooks/` lists in `checkout`, the target
  `layout.parse_layout` rows give it through `LayoutRow.target_of`. It keeps only targets under `.claude/hooks/`. Only
  tracked files are listed, so no cache directory is copied, and the row's `exclude` drops `ruff.toml`.
- `install_framework(*, checkout, clone)` copies each mapped file's bytes. It then runs `hooks.py registration` as a
  subprocess: `[sys.executable, "-I", "<clone>/.claude/hooks/hooks.py", "registration"]`. It is a subprocess because
  importing `hooks.py` edits `sys.path` and `tool_matcher` reads the directory the file runs from. The printed object's
  `hooks` value goes under `hooks` in `<clone>/.claude/settings.json`. Every other key of an existing file is kept; a
  missing file is created.
- `installed_clone(*, checkout, workspace)` is a context manager. Inside `with forge_ephemeral.provision(checkout=...,
  workspace=..., wrapper=SubprocessWrapperRunner(directory=clone), git=SubprocessGitRunner(clone=clone))` it calls
  `install_framework` and yields `InstalledClone(repository, clone, state_base)`. `provision`'s `finally` deletes the
  repository and removes the workspace, whether the scenario passes, fails or raises.
- `InstalledClone.run_dir(session_id)` is `<state_base>/issue-work-orchestrator/runs/<session_id[:8]>`.
  `InstalledClone.decision_lines(name, decision)` returns the tab-separated `.hook-decisions/*.log` lines that
  `hooklib.decision_log` writes.

The conftest fixture `installed_clone(worker_id)` is function-scoped, like `test/forge/forge_merge_steward.py`
`steward_queue`. It calls `refuse_distributed_run(worker_id=..., command=...)` naming the suite's command, makes its
workspace with `tempfile.mkdtemp(prefix="sff-contract-")`, and enters the context manager. Each scenario is one test
function, so each has its own repository.

### Sessions (AC-3.1 to AC-3.4)

`SessionPlan` is a frozen dataclass: `name`, `prompt`, `max_turns`, `resume` (bool), `include_hook_events` (bool). Each
scenario module declares its plans in one module-level `PLANS` tuple; `runner_probe.py` declares `PROBE_PLAN`.

`arguments(*, plan, session_id, settings_file)` returns `[CLAUDE, "-p", plan.prompt, "--output-format",
"stream-json", "--verbose", "--settings", <settings_file>, "--max-turns", <max_turns>]`. It appends
`"--resume", S` when `plan.resume` is set, otherwise `"--session-id", S`, and `--include-hook-events` when the plan asks
for hook events. No other flag exists in the module.

`start(*, plan, session_id, settings_file, cwd, stream_path, timeout_seconds)` starts the process from `arguments(...)`.
stdout goes to `stream_path`, stderr to a sibling file, stdin is `DEVNULL`, and the job's environment is inherited
unchanged (DL-003). It returns a handle whose `wait()` gives a `SessionRun(events, exit_code, stderr_text)`. A process
still running at its timeout is killed and raises `ContractSessionError` naming the plan. The exit code is recorded but
never judged.

`SessionRun.result` is `stream_reader.final_result(events)`: the last `result` event, because a task notification can
follow a result. A scenario calls `require(run=..., accept=...)`, which fails naming the plan, the result's `subtype`,
`is_error`, `terminal_reason` and the stderr text, unless the result matches one of the accepted (`is_error`, `subtype`)
pairs. A session that must complete accepts only `(False, "success")`.

`settings_writer.write_settings(*, path, env_extra=None, capture=None, allow=None)` writes
`{"env": BASE_ENV + dev region + env_extra, "hooks": ..., "permissions": {"allow": allow}}`. `BASE_ENV` holds AC-3.3's
fixed pairs. `AWS_REGION` comes from `dev_region(checkout)`, which reads `accounts.dev.region` of
`config/aws_accounts.json` through field-name constants. `capture=(capture_hook, capture_file)` registers
`capture_hook.py` for `SessionStart`, `PreToolUse`, `Stop` and `StopFailure`, in the command-and-arguments form
`hooks.py` `registration_block` uses: `command` is `sys.executable`, and `args` is `["-I", <capture_hook.py>,
<capture_file>]`. Hooks and permissions are written only when given.

Design values, each defined once in the module that uses it:

| Constant | Value | Where |
|---|---|---|
| `SESSION_TIMEOUT_SECONDS` | 600 | `session_builder.py`: every session's process bound |
| `MAX_TURNS_REPLY` | 4 | one-reply sessions; room for a tool call the SessionStart context prompts |
| `MAX_TURNS_STOP` | 6 | the Stop-gate session |
| `CHUNK_SECONDS`, `CHUNKS` | 100, 4 | `contract_cold_resume.py`: each wait is below the Bash tool's default timeout (`BASH_DEFAULT_TIMEOUT_MS`, code.claude.com/docs/en/env-vars); the total is above the five-minute Bedrock cache lifetime (code.claude.com/docs/en/agent-sdk/cost-tracking) |
| `MAX_TURNS_HELD` | `CHUNKS + 3` | the held session |
| `MAX_TURNS_BROKEN` | 1 | the broken-credentials session |
| `OUTPUT_BURNDOWN_FACTOR` | 10 | design note §4 "Accounting" |
| `SCENARIO_ISSUE` | 1 | `contract_stop_gate.py`: the claimed issue number written into the state file |

The held session's timeout is `SESSION_TIMEOUT_SECONDS + CHUNKS * CHUNK_SECONDS`. `--max-budget-usd` is not passed:
the CLI reference says "Spend can pass the cap", and `total_cost_usd` is a client-side estimate (cost-tracking). Spend is
bounded by the sessions per run, their turn limits and timeouts, and the runner's concurrent-build limit.

### The capture hook and the shapes (AC-6.2 to AC-6.4)

`capture_hook.py <capture_file>` reads one JSON payload from stdin. It appends one JSON line to `<capture_file>`:
`hook_event_name`, `session_id`, `shape` (`payload_shapes.shape_of`), and `marker`, the value of `SFF_CONTRACT_MARKER`
in its environment or null. It writes nothing else from the payload and exits 0. The capture file sits in the scenario's
workspace, which teardown removes.

`payload_shapes.py` is standalone (standard library and `logging` only):

- `json_type(value)` returns one of `string`, `number`, `boolean`, `null`, `object`, `array`; `bool` is tested before
  numbers.
- `shape_of(*, document, nested)` maps each key to its type. A key named in `nested` is flattened one level into dotted
  keys: `usage` for `result`, `message` and `message.usage` for `assistant` and `user`. Every other object stays
  `object`, so model ids (`modelUsage`) and tool inputs never become keys.
- `kind_of(event)` (in `stream_reader.py`) is `type`, or `type/subtype` when the event has a `subtype`. A hook payload's
  kind is its `hook_event_name`.
- Fixture format: `{kind: {key: {"type": <type name or list of type names>, "required": <bool>}}}`.
- `compare(*, kind, shape, fixture)` returns one problem per required key the shape lacks, one per recorded key whose
  type is not among the recorded ones, and one problem for a kind the fixture lacks (AC-6.2: the fixtures cover every
  kind observed). That problem prints the observed shape so the kind can be added. A key the kind's entry lacks is not a
  problem: it is logged as `CONTRACT-SHAPE unrecorded <kind> <key> <type>`.

Seed content uses the documented fields: code.claude.com/docs/en/headless, the Agent SDK TypeScript reference, and the
hooks reference. The stream fixture has the `system` subtypes `init`, `hook_started`, `hook_progress`, `hook_response`,
`api_retry`, `status`, `permission_denied`, `informational`, `task_started` and `task_notification`; the types
`assistant` and `user`; and `result` with each documented subtype. The hook fixture has `SessionStart`, `PreToolUse`,
`Stop` and `StopFailure`. `required` is true only for keys the keeper design reads:

- `system/init`: `session_id`, `claude_code_version`, `model`.
- `system/hook_started`: `hook_id`, `hook_event`.
- `system/hook_response`: `hook_id`.
- `system/api_retry`: `error`.
- `assistant`: `message.id`, `message.usage`.
- `result/*`: `is_error`, `subtype`, `session_id`, `total_cost_usd`, `usage.input_tokens`,
  `usage.cache_creation_input_tokens`, `usage.output_tokens`, `modelUsage`.
- Hook payloads: `session_id` and `hook_event_name`.

Every scenario compares every event of every stream it ran and every capture record.

### Verdict lines (AC-4.1, AC-4.2)

`Verdict(assumption, signal, proven, observed)` is a frozen dataclass. `log_verdict(*, verdict, init)` logs at INFO,
through the module logger, `CONTRACT-VERDICT ` followed by one sorted-key JSON object. The object holds `assumption`
(`§2 Hook check`, `§6.1`, `§6.2`, `§6.5`, `§6.7`), `signal`, `verdict` (`proven` or `refuted`), `observed` (counts,
booleans, categories, costs, token sums; never a payload value or a session id) and `claude_code_version` from `init`.
The suite's `log_cli` settings print it in the job log.

The verdict is computed from the observation alone. Each scenario module then holds `RELIED_ON`, which maps each
assumption it judges to the verdict the plan relies on (`proven` today). `expectation_problem(verdict=..., relied_on=...)`
returns a problem when they differ. A scenario logs every verdict, collects every expectation and shape problem, and
ends with one `assert not problems` listing them all. An AC-9.1 rewrite changes `RELIED_ON`, plus any assertion the
amended plan adds; the verdict computation is not touched, so it still logs `refuted`.

A scenario fails with no verdict line when a precondition fails: a session that did not complete as accepted, a missing
`system/init`, or a missing signal named below. The failure message names what was missing.

### Scenario: `contract_resume.py` (AC-5.2 to 5.4, AC-6.1, AC-7.1, AC-7.2)

Setup: one session id `S` (`uuid4`) and two settings files. File 1 has the capture hook writing `capture-1.jsonl`. File
2 has the capture hook writing `capture-2.jsonl` and `env_extra={"SFF_CONTRACT_MARKER": M}`, with `M` a fresh `uuid4`
hex. Before run 1, the scenario asserts that `run_dir(S)` does not exist.

The plans, both with `MAX_TURNS_REPLY`, both accepting only `(False, "success")`:

- Run 1: `--session-id S`, prompt "Reply with the single word READY."
- Run 2: `--resume S` with file 2, prompt "Reply with the single word DONE."

Verdicts:

- `§2 Hook check`, signal `session-start-events` (AC-6.1). Proven iff run 1's stream has a `system/hook_started` whose
  `hook_event` is `SessionStart` and a `system/hook_response` with the same `hook_id`, both before the first
  `system/init`.
- `§2 Hook check`, signal `run-directory` (AC-6.1). Proven iff `run_dir(S)/resume_state.md` is a file after run 1.
- `§2 Hook check`, signal `seeded-line` (AC-6.1). Proven iff `decision_lines("session-register", "SEEDED")` holds a line
  whose detail starts with `run=<S[:8]> `.
- `§6.2`, signal `session-id` (AC-5.2). The precondition is that each capture file holds at least one `SessionStart`
  record; a missing record means the `--settings` hooks did not run. Proven iff every record of both files has
  `session_id` S.
- `§6.2`, signal `single-seed` (AC-5.3). The scenario reads `resume_state.md` after run 1 and again after run 2, and
  takes the lines starting with ``Seeded by `session-register` at`` (the header `gate_session_register.py` writes).
  Precondition: exactly one such line after run 1. Proven iff, after run 2, there is exactly one and it equals run 1's.
- `§6.2`, signal `settings-again` (AC-5.4). Proven iff every record of `capture-2.jsonl` has `marker` M and every record
  of `capture-1.jsonl` has a null marker.
- `§6.7`, signal `cost-and-usage` (AC-7.1). Proven iff both results carry a `number` `total_cost_usd` and a `usage`
  object whose `input_tokens`, `cache_creation_input_tokens` and `output_tokens` are numbers.
- `§6.7`, signal `resume-total` (AC-7.2). `m` is the `modelUsage` entry keyed by run 1's `system/init` `model`; an
  absent key fails the scenario and names the keys. Proven iff `total_cost_usd₂ ≥ total_cost_usd₁` and
  `m₂.outputTokens ≥ m₁.outputTokens + usage₂.output_tokens`. The resumed run's per-model totals then include run 1's
  tokens; without restored totals, run 2's entry holds only its own. Cost-tracking says the restored totals cover
  `total_cost_usd` and `modelUsage` together, and that the result's `usage` covers only that run's main loop.

### Scenario: `contract_stop_gate.py` (AC-5.1)

Before the session, the scenario writes `run_dir(S)/resume_state.md` as plain fields:

- `SESSION_ID: S`, `RUN_ID: <S[:8]>`, `STATE_DIR: .claude/agent-state/issue-work-orchestrator/runs/<S[:8]>`
- `MODE: SINGLE_ISSUE_<SCENARIO_ISSUE>`, `Status: IN_PROGRESS`, `Phase: FIX`
- `CURRENT_ISSUE: <SCENARIO_ISSUE>`, `AWAITING_USER: none`

`hooklib.resolve_run_dir` returns OWNED as soon as `runs/<S[:8]>/resume_state.md` exists. `gate_session_register.py`
seeds only a missing file and registers the session. Nothing in the clone names a newer framework, so the freshness
check stands aside. With this file `gate_issue_loop.py` reaches its brake and logs `issue-loop-gate`, `BLOCK`,
`run=<S[:8]> …`.

The one plan is `--session-id S` with `include_hook_events` set and `MAX_TURNS_STOP`, prompt "Reply with the single
word OK." It also registers the capture hook. It accepts `(False, "success")` and `(True, "error_max_turns")`, because
the gate keeps refusing the stop until the client's continuation cap, the gate's own brake or the turn limit ends the
run.

The preconditions are at least one `decision_lines("issue-loop-gate", "BLOCK")` line for `run=<S[:8]>`, and at least one
`system/hook_started` with `hook_event` `Stop`. The `§6.1` verdict is proven iff an `assistant` event follows the first
Stop `hook_started` in the stream. Observed values: the block-line count, the Stop `hook_started` count, the count of
`assistant` events after it, the capture file's `Stop` record count, and the result's subtype.

### Scenario: `contract_cold_resume.py` (AC-7.3)

Two sessions run concurrently in one clone, each with its own capture-free settings file.

- Held `H`: `--session-id H`, `MAX_TURNS_HELD`. Its settings add `allow=["Bash(python .claude/hooks/wait_for.py *)"]`.
  The rule form is from code.claude.com/docs/en/permissions; Manual mode denies an unapproved call in `-p`, and the
  `no-foreground-sleep` gate refuses `sleep`. The prompt asks the session to run, CHUNKS times one after another in the
  foreground, `python .claude/hooks/wait_for.py --file <workspace>/never-written --timeout-seconds <CHUNK_SECONDS>`.
  Each run exits 11 (`wait_for.py` `EXIT_TIMEOUT`). The session then replies with the single word DONE.
- Cold `C`: run C1 is `--session-id C`, "Reply with the single word READY.", started together with `H`. The scenario
  waits for `H`'s process, then until `CHUNKS * CHUNK_SECONDS` have passed since C1 returned. Run C2 is then `--resume
  C`, "Reply with the single word DONE." C1 and C2 use `MAX_TURNS_REPLY`.

All three accept only `(False, "success")`. `H` has a further precondition: CHUNKS `tool_use` blocks whose command runs
`wait_for.py`, each answered by a `tool_result`, and an empty `permission_denials` list.

Quota tokens follow design note §4: `input_tokens + cache_creation_input_tokens + OUTPUT_BURNDOWN_FACTOR ×
output_tokens`.

- Cold: C2's result `usage`, which covers that whole run (cost-tracking: "covers only that turn"). Every token C2 spends
  comes after the wait.
- Held: the main-loop `assistant` events after the `user` event that carries the last wait's `tool_result`. Main-loop
  events have no `parent_tool_use_id`. The sum runs over distinct `message.id`s: cost-tracking says the events of one
  step share an id and its usage, and that a step's `output_tokens` is a placeholder. The held figure is therefore a
  lower bound, so `cold ≤ held` is a sound proof.

Both figures and their parts are logged. The `§6.5` verdict is proven iff cold ≤ held. G2 #108 reads it: refuted means
the PR CI wait stays in-session.

### Scenario: `contract_broken_credentials.py` (AC-7.4)

`broken_credentials_env(*, environ, scenario_dir)` returns:

- an empty value for every name in `environ` starting with `AWS_CONTAINER_`, and for the four documented container
  names (`..._CREDENTIALS_RELATIVE_URI`, `..._CREDENTIALS_FULL_URI`, `..._AUTHORIZATION_TOKEN`,
  `..._AUTHORIZATION_TOKEN_FILE`);
- `AWS_EC2_METADATA_DISABLED=true`;
- `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE` naming two empty files it creates in `scenario_dir`;
- empty `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_PROFILE`, `AWS_WEB_IDENTITY_TOKEN_FILE`,
  `AWS_ROLE_ARN` and `AWS_BEARER_TOKEN_BEDROCK`;
- `CLAUDE_CODE_MAX_RETRIES=1`, which bounds the retries (code.claude.com/docs/en/env-vars).

The AWS SDK for JavaScript v3 docs give two rules here: an empty container variable counts as unset, and an empty file
variable falls back to `~/.aws`, which is why both files exist. Only this session's settings file carries these values;
the job environment is untouched.

The one plan is `--session-id S` with `MAX_TURNS_BROKEN`. The scenario first asserts `is_error` true; the result must
carry `is_error`. It then reads the category in this order: the last `assistant` event's `error`, then the last
`system/api_retry` `error`, then the result's `terminal_reason` (code.claude.com/docs/en/headless "handle API
retries"). All three, and the result text, are logged. The `§6.7` verdict, signal `broken-profile`, is proven iff the
first category found is `authentication_failed` or `cloud_credential_error`.

### The probe (AC-8.6)

`runner_probe.py` runs as a script and logs, without exiting early:

- the names (never the values) of the `AWS_CONTAINER_*` variables;
- `os.geteuid()`;
- `aws --version`. A missing `aws` is a failure.

It then checks two things:

- `aws sts get-caller-identity --output json`: the `Arn` must be `arn:aws:sts::<accounts.dev.account_id>:assumed-role/<role_name(env="dev")>/…`.
  `cdk/settings.py` is loaded by path; it imports only `re` and `pathlib`. Only the role segment and the outcome are
  logged.
- One session from `PROBE_PLAN` (`--max-turns 1`, a fresh `--session-id`), with a settings file from `write_settings`
  and no capture hook, started through `session_builder.start` in a fresh temporary directory, so no hook of the
  checkout runs. Its result must have `is_error` false.

It exits 1 when any check failed, after logging all of them, and 0 otherwise.

### The workflow (AC-8.1 to AC-8.7)

```yaml
name: client-contract
on:
  pull_request:
    paths: ['test/client_contract/**', 'test/fleet_support/**', '.github/workflows/client-contract.yml']
  schedule:
    - cron: '23 5 * * 1'
permissions:
  contents: read
jobs:
  client-contract:
    if: github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository
    runs-on: codebuild-sff-github-actions-runner-dev-${{ github.run_id }}-${{ github.run_attempt }}
    timeout-minutes: 105
    concurrency: {group: client-contract, cancel-in-progress: false}
    steps:
      - uses: actions/checkout@v4
        with: {persist-credentials: false}
      - uses: actions/setup-python@v5
        with: {python-version: '3.10'}
      - run: pip install -e ".[dev]"
      - name: Install the current Claude Code release
        run: curl -fsSL https://claude.ai/install.sh | bash && echo "$HOME/.local/bin" >> "$GITHUB_PATH"
      - run: claude --version
      - run: python test/client_contract/runner_probe.py
      - name: Write the test credential file
        env:
          SFF_TEST_TOKEN: ${{ secrets.SFF_TEST_TOKEN }}
        run: python test/forge/write_credential.py
      - run: python scripts/run_tests.py --workers 1 test/client_contract
```

- The `runs-on` prefix is `label_prefix(env="dev")`, and `timeout-minutes` is plan §11's value, below
  `BUILD_TIMEOUT_MINUTES`.
- Every step runs as the build's user, root (DL-003; docs.aws.amazon.com CodeBuild runs build commands as root). The
  credential file is therefore readable by the suite's user, and no step changes user.
- Each run has one job, so it holds one of the runner's `CONCURRENT_BUILD_LIMIT` builds (plan §11 step 7). The job-level
  group runs one job at a time. Under the default `queue: single`, a newer queued run replaces an older pending one
  (docs.github.com "Control the concurrency of workflows and jobs").
- The installer is the one code.claude.com/docs/en/setup documents. With no version argument it installs the current
  release to `~/.local/bin`. `DISABLE_AUTOUPDATER` and `DISABLE_UPDATES` live in the settings file, not in the job.
- `.github/workflows/ci.yml` is not edited.

### Recording verdicts (AC-9.1 to AC-9.4, AC-10.1)

This is the final wave, after the job's first green run on the pull request. The verdict lines are read with the
wrapper's `ci grep` on that run for `CONTRACT-VERDICT`.

- Design note §6 gains, per judged assumption, one dated line `Result <date>: <verdict>, Claude Code <version>, run
  <id>`.
- #89 gets one comment listing the verdicts and naming each issue revision; it also names K5 #115 (requirements
  Residuals).
- For a refuted verdict:
  - the conductor's decision-log entry;
  - the `RELIED_ON` rewrite (AC-9.1), which takes one more green run;
  - the body revision, through the wrapper while the issue is unclaimed, of H1 #104, G2 #108, K2 #110, CAP #127, or V1
    #121 and V2 #130, whichever the AC-9.3 map names.
- If §6.1 is refuted (AC-9.4), the wrapper's `call` verb makes these changes, with operation ids from
  `docs/api-reference/github/operations-index.md`:
  - V1 and V2 move to M1 (`issues/update`, `milestone`);
  - S1 #125 gains a blocked-by edge on V2 (`issues/add-blocked-by-dependency`);
  - V1's edges on X3 #119 and K7 #118, and V2's on S1, are removed (`issues/remove-dependency-blocked-by`);
  - each changed body's `Blocked-by:` line is revised.
- `.claude/rules/project-specific.md` (not listed in `config/toolchain.json`) changes in two places. Its table's
  Toolchain paths cell drops `.github/workflows/`. Rule 1's "`templates/ci/` for `.github/workflows/`" clause is
  restated to name `.github/workflows/` as this repository's own, as `config/toolchain.json`
  `not_installed["templates/ci/*"]` does.
- `docs/forLLMConsumption.md` and `docs/aws-runner.md` gain a one-line pointer to the suite and the job.

### Patterns followed

- A separate live tree with its own ini: `test/forge/pytest.ini` and `test/test_forge_suite_layout.py`.
- By-path module loading: `test/forge/conftest.py` `_load_ephemeral`, and `test/test_framework_install_ci_job.py`
  `_load_by_path`.
- One provision per scenario: `test/forge/forge_merge_steward.py` `steward_queue`.
- The credential step: `ci.yml` job `forge`.
- The hook registration form: `src/hooks/hooks.py` `registration_block`.
- The installer mapping: `framework_installer/layout.py` `LayoutRow.target_of`.
- The workflow reader: `test_forge_suite_layout.py` `WorkflowReader`, `job_named`, `steps_of`, `run_of`,
  `condition_of`, `scalars_of`.

### Deviations

- `hook_files` maps the checkout's tracked files; the installer reads a release tag's tree (`release.py`).
- `WorkflowReader` and `job_named` are reused for a second workflow, and their messages name `ci.yml`. The module is
  not edited (UB-6).
- `framework_installer` is loaded as a package by path, not by `sys.path`.
- The probe fails when `aws` is missing; plan §11 "The job" says to install a pinned AWS CLI. The CodeBuild standard
  image installs AWS CLI v2.

## Testing Strategy

The default-collection tests are offline. They are written first and are red before their components exist.

- `test/test_client_contract_layout.py`:
  - AC-1.1: the configuration keys, and file names under the two trees.
  - AC-1.2: `collect_only` with `-c pyproject.toml` on the suite exits with no tests collected. On the suite path,
    `collected_tests` equals every `test_*` function an AST walk finds in `contract_*.py`.
  - AC-1.3: the conftest load under a guard; `skipping_outcomes` and `collection_hooks` over every module of both
    trees.
  - AC-3.2 and AC-3.3: `arguments` over every `PLANS` entry and `PROBE_PLAN`; the AST rules; `write_settings` and
    `broken_credentials_env` on a temporary directory.
  - AC-8.8: the workflow file read through `WorkflowReader`, loaded by path as `forge_suite_layout`; `cdk/settings.py`
    loaded by path.
  - UB-1: an AST scan of `src/`.
- `test/test_installed_clone.py`:
  - AC-2.4: `install_framework` into `tmp_path` holding a seeded `settings.json` with one extra key.
  - AC-2.3: `installed_clone` with a stub `provision`.
- `test/test_contract_shapes.py` (AC-6.4): the fixture content rule; example tests of `shape_of` and `compare`; one
  Hypothesis property over generated JSON objects.

The live suite is this change's end-to-end check. It runs real `claude -p` sessions on Amazon Bedrock against ephemeral
`sff-test-*` repositories, in the `client-contract` job, on pull requests touching it and weekly. It is not part of
`run_checks.py --group e2e`. A red run is read whole, its failures are grouped by cause, and every cause is fixed before
the next push (`ci-owns-the-test-suite.md`). No person checks anything.

## Correctness Properties

- **AC-1.1**: example, default. Oracle: the suite ini parsed with `CaseKeepingParser` equals
  `EXPECTED_FORGE_CONFIGURATION` except `python_files = contract_*.py`. No path under either tree matches `test_*.py` or
  `*_test.py`.
- **AC-1.2**: example, default. Oracle: under `-c pyproject.toml` the output reports no tests collected. On the suite
  path, the collected pairs equal the AST set of `test_*` functions in every `contract_*.py`.
- **AC-1.3**: example, default. Oracle: the conftest loads by path with `socket.socket.connect`,
  `subprocess.Popen.__init__` and every open under `credentials/` patched to raise. `skipping_outcomes` and
  `collection_hooks` return nothing for any suite module.
- **AC-2.1**: live. Oracle: each scenario's `InstalledClone.repository.name` is distinct and comes from its own
  `provision`. Structurally, the fixture is function-scoped and each module has one scenario.
- **AC-2.2**: example, default (AC-2.4) and live. Oracle: every `hook_files` target exists with identical bytes and no
  other file exists under `.claude/hooks/`. `settings.json["hooks"]` equals a fresh `hooks.py registration` run's
  `hooks`, and the seeded extra key is unchanged.
- **AC-2.3**: example, default. Oracle: with `provision` replaced by a stub context manager that records exit, a body
  that raises still leaves the workspace absent and the stub's teardown called. Live, `provision`'s own `finally`
  applies.
- **AC-2.4**: example, default. Oracle: AC-2.2's against `tmp_path`, with no wrapper or forge call (the AC-1.3 guard is
  active).
- **AC-3.1**: example, default. Oracle: for every plan, `arguments` starts `[CLAUDE, "-p"]`. It holds the four flag
  pairs and exactly one of `--session-id` or `--resume`, and none of `--bare`, `--permission-mode` or
  `--dangerously-skip-permissions`.
- **AC-3.2**: example, default. Oracle: AC-3.1 over every `PLANS` and `PROBE_PLAN`. The AST rules: `"claude"` occurs
  only as `session_builder.CLAUDE`; subprocess calls appear only in `session_builder.py` and in `runner_probe.py` (argv
  literal starting `"aws"`); `SessionPlan(...)` is called only at module level.
- **AC-3.3**: example, default. Oracle: `write_settings`'s `env` holds the AC-3.3 pairs exactly. `AWS_REGION` equals
  `config/aws_accounts.json` `accounts.dev.region`, read independently in the test.
- **AC-3.4**: example, default. Oracle: `require` on synthetic results fails for `is_error` true with exit 0 and passes
  `(False, "success")` with a non-zero exit.
- **AC-4.1**: example, default. Oracle: under caplog, `log_verdict` emits one INFO record: the prefix plus JSON holding
  the five fields, with the version taken from the given `init`. Live, every verdict precedes the scenario's single
  assertion.
- **AC-4.2**: example, default. Oracle: with `relied_on` refuted and a verdict refuted, `expectation_problem` returns
  none, and the logged verdict is still `refuted`.
- **AC-5.1**: live. Oracle: the `BLOCK` line for `run=<S[:8]>` (precondition), and an `assistant` event after the first
  Stop `hook_started`.
- **AC-5.2**: live. Oracle: every capture record of both runs has `session_id` S, with a `SessionStart` record in each
  file.
- **AC-5.3**: live. Oracle: exactly one ``Seeded by `session-register` at`` line after run 2, equal to run 1's.
- **AC-5.4**: live. Oracle: marker M on every run-2 record, null on every run-1 record.
- **AC-6.1**: live. Oracle: the three signals as specified, each logged as its own verdict.
- **AC-6.2**: example, default (content) and live (coverage). Oracle: the AC-6.4 content rule. Live, `compare` reports
  an unrecorded kind.
- **AC-6.3**: example and property, default; live. Oracle: for any fixture kind and generated object, `compare`'s
  problems equal the required keys missing plus the recorded keys whose type is not recorded. Unrecorded keys only log
  `CONTRACT-SHAPE`.
- **AC-6.4**: example, default. Oracle: every `schemas/*.json` is `{kind: {key: {"type", "required"}}}`. Types come from
  `json_type`'s vocabulary, `required` is a boolean, and no other member exists. Kinds match `type` or `type/subtype` (or
  a hook event name) and keys match dotted identifiers, so no id, timestamp or text fits.
- **AC-7.1**: live. Oracle: `number` `total_cost_usd` and number-typed `usage` token counts on both results.
- **AC-7.2**: live. Oracle: `total_cost_usd₂ ≥ total_cost_usd₁`, and the per-model output inequality.
- **AC-7.3**: live. Oracle: cold quota tokens from C2's `usage`, held from the deduplicated steps after the last wait;
  asserted cold ≤ held.
- **AC-7.4**: example, default (recipe) and live. Oracle: the recipe holds every `AWS_CONTAINER_` name of a synthetic
  environment plus the four, empty, and both files exist empty. Live: `is_error` true first, then the category in the
  allowed pair.
- **AC-8.1**: example, default. Oracle: `name` is `client-contract`; no `run-name` key.
- **AC-8.2**: example, default. Oracle: `on` has exactly `pull_request` with exactly the three `paths`, and `schedule`
  with one `cron`.
- **AC-8.3**: example, default. Oracle: one job. `runs-on` equals `label_prefix(env="dev")` plus the suffix,
  `timeout-minutes` is below `BUILD_TIMEOUT_MINUTES`, and `condition_of` equals the fork-skip expression.
- **AC-8.4**: example, default. Oracle:
  - top-level `permissions` equals `{contents: read}`, and no job has `permissions`;
  - no `actions/cache`, no `cache:` key, no `configure-aws-credentials`, no `aws configure`;
  - `secrets.` occurs only as `secrets.SFF_TEST_TOKEN`, in the env of the `write_credential.py` step only;
  - no `container:`, `sudo`, `su `, `runuser` or `setpriv`.
- **AC-8.5**: example, default. Oracle: a step runs the documented installer with no version argument; a later step
  runs `claude --version` before the probe and suite steps.
- **AC-8.6**: example, default (step order and `PROBE_PLAN`'s `--max-turns 1`) and live (the probe step's exit code).
- **AC-8.7**: example, default. Oracle: the last step is `python scripts/run_tests.py --workers 1 test/client_contract`.
  `run_tests.py` exits non-zero on a failing test.
- **AC-8.8**: example, default. Oracle: AC-8.1 to AC-8.5's oracles, in one module.
- **AC-9.1**: record check. Oracle: for each `refuted` line of the green run, the decision log, design note §6 and the
  #89 comment hold it, and the module's `RELIED_ON` names it.
- **AC-9.2**: record check. Oracle: design note §6 has one dated line per judged assumption, each matching a `ci grep`
  hit, and the #89 comment lists them (wrapper read).
- **AC-9.3**: record check. Oracle: each mapped issue's body, read through the wrapper, states the observed verdict,
  and the #89 comment names it.
- **AC-9.4**: record check. Oracle: the wrapper's milestone read and `issues/list-dependencies-blocked-by` reads match
  the edges.
- **AC-10.1**: record check. Oracle: a Grep of `project-specific.md` finds `.github/workflows/` outside the Toolchain
  column only.
- **UB-1**: example, default. Oracle: an AST scan of `src/hooks/` and `src/payload/` finds no import of, or path
  literal naming, `test/`, `fleet_support`, `client_contract` or `forge_ephemeral`.
- **UB-2**: example, default. Oracle: `test/test_forge_suite_layout.py` and `test/cdk/test_boundaries.py`, unchanged,
  pass.
- **UB-3**: example, default. Oracle: the AC-1.2 default-collection test, and the AC-1.3 guard around every new default
  test's subject. The `verify` job has no credential file and no `claude`.
- **UB-4**: example, default. Oracle: `test/test_toolchain_integrity.py` passes; the diff touches no path
  `config/toolchain.json` lists.
- **UB-5**: record check. Oracle: `git diff --name-only origin/main` lists nothing under `cdk/`.
- **UB-6**: example, default. Oracle: `test/forge/pytest.ini` is byte-identical, and `test_forge_suite_layout.py`
  passes.

## Security Considerations

- **Secrets.** `SFF_TEST_TOKEN` reaches one step, which writes the gitignored `credentials/github-sff-testing-pat.txt`.
  The checkout keeps no token (`persist-credentials: false`). `provision` writes a clone-local
  `credentials/github-pat.txt`, mode `0o600`, inside the session's working tree. The sessions' prompts are fixed and
  read no untrusted input. In Manual mode, no call that needs approval runs except the held session's one allow rule.
  The build is ephemeral.
- **AWS.** The sessions use the build's role session through the inherited container credentials. The suite sets no
  AWS variable for any process (DL-003); AC-7.4's emptying lives in one session's settings file. The probe logs
  variable names, the role segment and outcomes, never a value or a key.
- **Trigger surface.** The fork-skip `if:`, the webhook's `ACTOR_ACCOUNT_ID` and `WORKFLOW_NAME` filters
  (`cdk/settings.py` `FILTER_GROUP`, unchanged), no `workflow_dispatch`, `permissions: contents: read`.
- **The installer.** `curl … | bash` runs the documented installer as root on an ephemeral build. It is unpinned by
  design (Decision 10 floats the client); the version is logged.
- **Data written.** Fixtures hold key names and types only (AC-6.4 rule). Capture files and streams stay in the
  workspace that teardown removes. Verdict and shape lines carry no payload value.
- **Permissions rule.** `Bash(python .claude/hooks/wait_for.py *)` exists only in the held session's settings file.

## Operability

- Read results with the wrapper's `ci grep` on the run for `CONTRACT-VERDICT` (verdicts) and `CONTRACT-SHAPE`
  (unrecorded keys). A failing scenario's assertion lists every problem at once.
- Each run starts eight `claude -p` processes: the probe, two in the resume scenario, one in the Stop-gate scenario,
  three in the cold-resume scenario (`H`, C1, C2) and one in the broken-credentials scenario. Each is bounded by its
  plan's turns and its timeout, under the job's `timeout-minutes`. Each run uses four ephemeral repositories.
- Expected red causes and their messages:
  - the probe: role, `aws` or the probe session;
  - a session outside its accepted results, with stderr;
  - a missing precondition signal;
  - an unrecorded kind, with the shape to add;
  - a refuted verdict against `RELIED_ON`.
- A client release that adds an event kind turns the weekly run red until the fixture gains the kind.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.2, AC-1.3 | `pytest.ini`, `conftest.py` | `test_client_contract_layout.py` |
| AC-2.1, AC-2.3 | `installed_clone.py`, conftest fixture | `test_installed_clone.py`; live scenarios |
| AC-2.2, AC-2.4 | `installed_clone.py` `hook_files`, `install_framework` | `test_installed_clone.py` |
| AC-3.1, AC-3.2, AC-3.4 | `session_builder.py` | `test_client_contract_layout.py` |
| AC-3.3 | `settings_writer.py` | `test_client_contract_layout.py` |
| AC-4.1, AC-4.2 | `verdict_log.py` | `test_client_contract_layout.py`; every scenario |
| AC-5.1 | `contract_stop_gate.py` | `test_a_blocking_stop_gate_holds_the_turn` |
| AC-5.2 to AC-5.4, AC-6.1, AC-7.1, AC-7.2 | `contract_resume.py`, `capture_hook.py` | `test_a_resumed_session_keeps_its_run` |
| AC-6.2 to AC-6.4 | `payload_shapes.py`, `schemas/` | `test_contract_shapes.py`; every scenario |
| AC-7.3 | `contract_cold_resume.py` | `test_a_cold_resume_against_a_held_wait` |
| AC-7.4 | `settings_writer.broken_credentials_env`, `contract_broken_credentials.py` | `test_client_contract_layout.py`; `test_a_session_without_credentials_names_the_category` |
| AC-8.1 to AC-8.5, AC-8.7, AC-8.8 | `client-contract.yml` | `test_client_contract_layout.py` |
| AC-8.6 | `runner_probe.py`, the probe step | `test_client_contract_layout.py`; the job |
| AC-9.1 to AC-9.4 | final wave records | record checks (wrapper reads, design note) |
| AC-10.1 | `project-specific.md` | record check |
| UB-1, UB-3 | `src/` untouched; default-test guards | `test_client_contract_layout.py` |
| UB-2, UB-6 | `ci.yml`, `test/forge/` untouched | `test_forge_suite_layout.py`, `test/cdk/test_boundaries.py` |
| UB-4 | toolchain untouched | `test/test_toolchain_integrity.py` |
| UB-5 | `cdk/` untouched | record check (diff) |

## Residuals

- Whether a job held pending by the concurrency group fires `workflow_job` `queued` at creation is undocumented. The
  webhook docs say only "A job in a workflow run was created". If it does, a long pending wait can run the build past
  `BUILD_TIMEOUT_MINUTES`.
- Plan §11 "Not verified": whether a scheduled run's sender passes `FILTER_GROUP`'s `ACTOR_ACCOUNT_ID`, and that a
  weekly run with no runner waits with nothing reporting it (carried from requirements).
- Plan §11 step 7's token-expiry reminder (carried from requirements).
- K5 #115 builds on AC-7.4's verdict; the #89 comment records it (carried from requirements).
- Plan §11's "install a pinned AWS CLI when missing" is replaced by a probe failure (Deviations).
