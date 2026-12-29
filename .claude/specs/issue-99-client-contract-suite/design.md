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
(DL-003). Default-collection tests cover the offline parts and the workflow. The first wave corrects
`.claude/rules/project-specific.md`, which depends on no verdict; a final wave with no code records the verdicts.

## Design

### Components

| Path (suite files under `test/client_contract/`) | Role | Main symbols |
|---|---|---|
| `pytest.ini` | suite configuration | forge's four keys, `python_files = contract_*.py` |
| `conftest.py` | the per-scenario fixture | `_load_installed_clone`, fixture `installed_clone` |
| `test/fleet_support/installed_clone.py` | provision and install | `hook_files`, `install_framework`, `installed_clone`, `InstalledClone` |
| `session_builder.py` | the only `claude` starter | `CLAUDE`, `SessionPlan`, `arguments`, `start`, `SessionRun`, `require`, `ContractSuiteError`, `ContractSessionError` |
| `settings_writer.py` | the settings file | `BASE_ENV`, `dev_entry`, `write_settings`, `broken_credentials_env` |
| `stream_reader.py` | the stream file | `read_events`, `kind_of`, `init_event`, `final_result`, `index_of` |
| `payload_shapes.py` | shapes and comparison | `json_type`, `shape_of`, `load_fixture`, `compare`, `SHAPE_PREFIX` |
| `verdict_log.py` | verdict lines | `VERDICT_PREFIX`, `Verdict`, `log_verdict`, `expectation_problem` |
| `capture_hook.py` | hook payload recorder | `main` |
| `runner_probe.py` | the probe step | `identity_problem`, `session_problem`, `main` |
| `schemas/stream_events.json`, `schemas/hook_payloads.json` | shape fixtures | none |
| `contract_resume.py` | AC-5.2 to 5.4, AC-6.1, AC-7.1, AC-7.2 | `PLANS`, `test_a_resumed_session_keeps_its_run` |
| `contract_stop_gate.py` | AC-5.1 | `PLANS`, `test_a_blocking_stop_gate_holds_the_turn` |
| `contract_cold_resume.py` | AC-7.3 | `PLANS`, `test_a_cold_resume_against_a_held_wait` |
| `contract_broken_credentials.py` | AC-7.4 | `PLANS`, `test_a_session_without_credentials_names_the_category` |
| `.github/workflows/client-contract.yml` | the job | job `client-contract` |
| `test/test_client_contract_layout.py` | default tests | see Testing Strategy |
| `test/test_installed_clone.py` | default tests | see Testing Strategy |
| `test/test_payload_shapes.py` | default tests | see Testing Strategy |

Helpers use only the standard library, the repository's `cdk` package and, in `installed_clone.py`, `forge_ephemeral`
and `framework_installer`. Scenario and default-test modules also use pytest, and one default test uses Hypothesis
(already in the dev extra). Every JSON key a helper reads or writes (stream and result keys, the settings keys `env`,
`hooks`, `permissions` and `allow`, the capture record keys, the fixture keys `type` and `required`) is a named
constant defined once and imported by the modules that share it. Every helper takes keyword-only parameters and every
call names its arguments. `ContractSessionError` subclasses `ContractSuiteError`, the suite's base error, which takes
`details=None` as `test/forge/ephemeral.py` `ForgeSuiteError` does.

### Collection (AC-1.1 to AC-1.3)

`pytest.ini` holds `EXPECTED_FORGE_CONFIGURATION`'s keys with `python_files = contract_*.py`. The default collection
(`pyproject.toml`: `test_*.py`, `--import-mode=importlib`) collects nothing in the suite but does import `conftest.py`.
So `conftest.py` imports only the standard library and pytest. At import it puts the repository root first on
`sys.path`, as `test/e2e/conftest.py` does, and loads `test/fleet_support/installed_clone.py` by path under
`fleet_installed_clone`. No suite module skips, xfails, deselects or ignores anything: every failure is an assertion
or a raised error.

The helpers are reached in three contexts:

- The suite path. The ini sets no `--import-mode`, so pytest's default `prepend` puts `test/client_contract/` on
  `sys.path` and scenarios import the helpers by module name. `runner_probe.py`, run as a script, has its own directory
  there. The helper names are distinctive so they shadow no other module.
- The capture hook. `capture_hook.py` is started with `-I`, which keeps its directory off `sys.path`, so it loads
  `payload_shapes.py` from its own directory by path under the key `payload_shapes`.
- The default tests. They load each helper by path under its module name (`test/test_framework_install_ci_job.py`
  `_load_by_path`), so a scenario's by-name import resolves from `sys.modules`, then load each `contract_*.py` and
  `runner_probe.py` by path.

Every by-path load reuses a `sys.modules` entry only while its `__file__` resolves to the same file, as
`test/forge/conftest.py` `_load_ephemeral` does. `settings_writer.py`, `runner_probe.py` and the default tests import
`cdk.accounts` and `cdk.settings` by absolute name. The suite's `conftest.py` puts the repository root first on
`sys.path` for the scenarios; the probe and the default tests put it there themselves. At run time `cdk.accounts`,
`cdk.settings` and `cdk.errors` import only the standard library and each other.

### The installed clone (AC-2.1 to AC-2.4)

`installed_clone.py` loads `test/forge/ephemeral.py` under `forge_ephemeral`. It also loads the `framework_installer`
package from `src/payload/scripts/framework_installer/` by path: its `__init__.py` is empty, and `layout.py` imports
`framework_installer.errors` by absolute name. An existing `sys.modules` entry is reused only for the same file
(Collection).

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
  `install_framework` and yields an `InstalledClone` of `repository`, `clone` and `state_base`. `provision`'s
  `finally` deletes the repository and removes the workspace, whether the scenario passes, fails or raises.
- `InstalledClone.run_dir(*, session_id)` is `<state_base>/issue-work-orchestrator/runs/<session_id[:8]>`.
  `InstalledClone.decision_lines(*, name, decision)` returns the tab-separated `.hook-decisions/*.log` lines that
  `hooklib.decision_log` writes.

The conftest fixture `installed_clone(worker_id)` is function-scoped; like `test/forge/forge_merge_steward.py`
`steward_queue`, it provisions a repository of its own. It calls `refuse_distributed_run(worker_id=..., command=...)`
naming the suite's command, makes its workspace with `tempfile.mkdtemp(prefix="sff-contract-")`, and enters the
context manager. Each scenario is one test function, so each has its own repository.

### Sessions (AC-3.1 to AC-3.4)

`SessionPlan` is a frozen dataclass: `name`, `prompt`, `max_turns`, `resume` (bool), `include_hook_events` (bool). Each
scenario module declares its plans in one module-level `PLANS` tuple; `runner_probe.py` declares `PROBE_PLAN`.

`arguments(*, plan, session_id, settings_file)` returns `[CLAUDE, "-p", plan.prompt, "--output-format",
"stream-json", "--verbose", "--settings", <settings_file>, "--max-turns", <max_turns>]`. It appends
`"--resume", S` when `plan.resume` is set, otherwise `"--session-id", S`, and `--include-hook-events` when the plan asks
for hook events. No other flag exists in the module.

`start(*, plan, session_id, settings_file, cwd, stream_path, timeout_seconds)` starts the process from `arguments(...)`.
stdout goes to `stream_path`, stderr to a sibling file, stdin is `DEVNULL`, and the job's environment is inherited
unchanged (DL-003). It returns a handle whose `wait()` gives a `SessionRun` of `plan`, `events`, `exit_code` and
`stderr_text`. A process still running at its timeout is killed and raises `ContractSessionError` naming the plan. The
exit code is recorded but never judged.

`SessionRun.result` is `stream_reader.final_result(events=...)`: the last `result` event, because a task notification
can follow a result. A stream with no `result` event raises `ContractSessionError` naming the plan. A scenario calls
`require(run=..., accept=...)`, which raises `ContractSessionError` naming the plan, the result's `subtype`,
`is_error`, `terminal_reason` and the stderr text, unless the result matches one of the accepted (`is_error`, `subtype`)
pairs. A session that must complete accepts only `(False, "success")`.

`settings_writer.write_settings(*, path, env_extra=None, capture=None, allow=None)` writes
`{"env": BASE_ENV + dev region + env_extra, "hooks": ..., "permissions": {"allow": allow}}`. `BASE_ENV` holds AC-3.3's
fixed pairs. `dev_entry()` returns the `cdk.accounts.load_accounts()` entry named `dev`, and `AWS_REGION` is its
`region`. `capture=(capture_hook, capture_file)` registers `capture_hook.py` for `SessionStart`, `PreToolUse`, `Stop`
and `StopFailure`, in the command-and-arguments shape `hooks.py` `registration_block` uses: `command` is
`sys.executable`, and `args` is `["-I", <capture_hook.py>, <capture_file>]`. Hooks and permissions are written only
when given.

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

- `json_type(*, value)` returns one of `string`, `number`, `boolean`, `null`, `object`, `array`; `bool` is tested
  before numbers.
- `shape_of(*, document, nested)` maps each key to its type. A key named in `nested` is flattened one level into dotted
  keys: `usage` for `result`, `message` for `assistant` and `user`. Every other object stays `object`, so model ids
  (`modelUsage`) and tool inputs never become keys.
- `kind_of(*, event)` (in `stream_reader.py`) is `type`, or `type/subtype` when the event has a `subtype`. A hook
  payload's kind is its `hook_event_name`.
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

`Verdict` is a frozen dataclass of `assumption`, `signal`, `proven` and `observed`. `log_verdict(*, verdict, init)`
logs at INFO, through the module logger, `CONTRACT-VERDICT ` followed by one sorted-key JSON object. The object holds
`assumption` (`§2 Hook check`, `§6.1`, `§6.2`, `§6.5`, `§6.7`), `signal`, `verdict` (`proven` or `refuted`),
`observed` (counts, booleans, categories, costs, token sums; never a payload value or a session id) and
`claude_code_version` from `init`. The suite's `log_cli` settings print it in the job log.

The verdict is computed from the observation alone. Each scenario module then holds `RELIED_ON`, which maps each
(`assumption`, `signal`) pair it judges to the verdict the plan relies on (`proven` today).
`expectation_problem(*, verdict, relied_on)` returns a problem when the verdict differs from `relied_on`'s entry for its
pair. A scenario logs every verdict, collects every expectation and shape problem, and ends with one
`assert not problems` listing them all. An AC-9.1 rewrite changes `RELIED_ON`, plus any assertion the amended plan
adds; the verdict computation is not touched, so it still logs `refuted`.

A failed precondition fails the scenario with no verdict for the signal it guards; verdicts judged before it stay
logged. The preconditions are a session that did not complete as accepted, a missing `system/init` and each missing
signal named below. Each raises `ContractSessionError` naming what was missing; none is an `assert`.

### Scenario: `contract_resume.py` (AC-5.2 to 5.4, AC-6.1, AC-7.1, AC-7.2)

Setup: one session id `S` (`uuid4`) and two settings files. File 1 has the capture hook writing `capture-1.jsonl`. File
2 has the capture hook writing `capture-2.jsonl` and `env_extra={"SFF_CONTRACT_MARKER": M}`, with `M` a fresh `uuid4`
hex. Before run 1, `run_dir(session_id=S)` must not exist (a precondition).

The plans, both with `MAX_TURNS_REPLY`, both accepting only `(False, "success")`:

- Run 1: `--session-id S`, prompt "Reply with the single word READY."
- Run 2: `--resume S` with file 2, prompt "Reply with the single word DONE."

Verdicts:

- `§2 Hook check`, signal `session-start-events` (AC-6.1). Proven iff run 1's stream has a `system/hook_started` whose
  `hook_event` is `SessionStart` and a `system/hook_response` with the same `hook_id`, both before the first
  `system/init`.
- `§2 Hook check`, signal `run-directory` (AC-6.1). Proven iff `run_dir(session_id=S)/resume_state.md` is a file after
  run 1.
- `§2 Hook check`, signal `seeded-line` (AC-6.1). Proven iff `decision_lines(name="session-register",
  decision="SEEDED")` holds a line whose detail starts with `run=<S[:8]> `.
- `§6.2`, signal `settings-again` (AC-5.4), judged and logged before the `session-id` precondition. Proven iff
  `capture-2.jsonl` holds at least one record, every one with marker M, and every record of `capture-1.jsonl` has a
  null marker; an absent or empty `capture-2.jsonl` is `refuted`.
- `§6.2`, signal `session-id` (AC-5.2). The precondition is that each capture file holds at least one `SessionStart`
  record; a missing record means the `--settings` hooks did not run. Proven iff every record of both files has
  `session_id` S.
- `§6.2`, signal `single-seed` (AC-5.3). The scenario reads `resume_state.md` after run 1 and again after run 2, and
  takes the lines starting with ``Seeded by `session-register` at`` (the header `gate_session_register.py` writes).
  Precondition: exactly one such line after run 1. Proven iff, after run 2, there is exactly one and it equals run 1's.
- `§6.7`, signal `cost-and-usage` (AC-7.1). Proven iff both results carry a `number` `total_cost_usd` and a `usage`
  object whose `input_tokens`, `cache_creation_input_tokens` and `output_tokens` are numbers.
- `§6.7`, signal `resume-total` (AC-7.2). `m` is the `modelUsage` entry keyed by run 1's `system/init` `model`; an
  absent key fails the scenario and names the keys. Proven iff `total_cost_usd₂ ≥ total_cost_usd₁` and
  `m₂.outputTokens ≥ m₁.outputTokens + usage₂.output_tokens`. The resumed run's per-model totals then include run 1's
  tokens; without restored totals, run 2's entry holds only its own. Cost-tracking says the restored totals cover
  `total_cost_usd` and `modelUsage` together, and that the result's `usage` covers only that run's main loop.

### Scenario: `contract_stop_gate.py` (AC-5.1)

Before the session, the scenario writes `run_dir(session_id=S)/resume_state.md` as plain fields:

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

The preconditions are at least one `decision_lines(name="issue-loop-gate", decision="BLOCK")` line for `run=<S[:8]>`,
and at least one `system/hook_started` with `hook_event` `Stop`. The `§6.1` verdict is proven iff an `assistant` event
follows the first Stop `hook_started` in the stream. Observed values: the block-line count, the Stop `hook_started`
count, the count of `assistant` events after it, the capture file's `Stop` record count, and the result's subtype.

### Scenario: `contract_cold_resume.py` (AC-7.3)

Two sessions run concurrently in one clone, each with its own capture-free settings file.

- Held `H`: `--session-id H`, `MAX_TURNS_HELD`. Its settings add `allow=["Bash(python .claude/hooks/wait_for.py *)"]`
  and `env_extra={"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"}`, which removes the Bash tool's `run_in_background`
  parameter and stops moving timed-out shell commands to the background (code.claude.com/docs/en/env-vars). The rule
  form is from code.claude.com/docs/en/permissions; Manual mode denies an unapproved call in `-p`, and the
  `no-foreground-sleep` gate refuses `sleep`. The prompt asks the session to run, CHUNKS times one after another in the
  foreground, `python .claude/hooks/wait_for.py --file never-written --timeout-seconds <CHUNK_SECONDS>`: the path is
  relative to the clone, the session's working directory, so the prompt is a module-level constant. Each run exits 11
  (`wait_for.py` `EXIT_TIMEOUT`). The session then replies with the single word DONE.
- Cold `C`: run C1 is `--session-id C`, "Reply with the single word READY.", started together with `H`. The scenario
  waits for `H`'s process, then until `CHUNKS * CHUNK_SECONDS` have passed since C1 returned. Run C2 is then `--resume
  C`, "Reply with the single word DONE." C1 and C2 use `MAX_TURNS_REPLY`.

All three accept only `(False, "success")`. `H` has a further precondition: CHUNKS `tool_use` blocks named `Bash`
whose command runs `wait_for.py` and whose input does not set `run_in_background` to true, each answered by a
`tool_result`, and an empty `permission_denials` list. Only these blocks count as waits.

Quota tokens follow design note §4: `input_tokens + cache_creation_input_tokens + OUTPUT_BURNDOWN_FACTOR ×
output_tokens`.

- Cold: C2's result `usage`, which covers that whole run (cost-tracking: "covers only that turn"). Every token C2 spends
  comes after the wait.
- Held: the main-loop `assistant` events after the `user` event that carries the last wait's `tool_result`. Main-loop
  events have no `parent_tool_use_id`. The sum runs over distinct `message.id`s: cost-tracking says the events of one
  step share an id and its usage, and that a step's `output_tokens` is a placeholder. The held figure is therefore a
  lower bound, so `cold ≤ held` is a sound proof. `H`'s result `usage`, which covers its whole run, gives an upper
  bound.

Both figures, the upper bound and their parts are logged. The `§6.5` verdict is proven iff cold ≤ held. A refuted
verdict compares against the lower bound and is logged with that qualifier. G2 #108 reads it: refuted means the PR CI
wait stays in-session.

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

The AWS SDK for JavaScript v3 source gives two rules here (`remoteProvider` in `@aws-sdk/credential-provider-node`,
`getConfigFilepath` in `@smithy/shared-ini-file-loader`): an empty container variable counts as unset, and an empty
file variable falls back to `~/.aws`, which is why both files exist. Only this session's settings file carries these
values; the job environment is untouched.

The one plan is `--session-id S` with `MAX_TURNS_BROKEN`. The scenario first checks `is_error` true as a precondition;
the result must carry `is_error`. It then reads the category in this order: the last `assistant` event's `error`, then
the last `system/api_retry` `error`, then the result's `terminal_reason` (code.claude.com/docs/en/headless "handle API
retries"). All three, and the result text, are logged. The `§6.7` verdict, signal `broken-profile`, is proven iff the
first category found is `authentication_failed` or `cloud_credential_error`.

### The probe (AC-8.6)

`runner_probe.py` runs as a script and logs, without exiting early:

- the names (never the values) of the `AWS_CONTAINER_*` variables;
- `os.geteuid()`;
- `aws --version`. A missing `aws` is a failure.

It then checks two things, each through a function that returns a problem or none:

- `identity_problem(*, identity, account_id, role)` on `aws sts get-caller-identity --output json`: the `Arn` must be
  `arn:aws:sts::<account_id>:assumed-role/<role>/…`, with `dev_entry().account_id` and
  `cdk.settings.role_name(env="dev")`. Only the role segment and the outcome are logged.
- `session_problem(*, run)` on the `SessionRun` of one session from `PROBE_PLAN` (`--max-turns 1`, a fresh
  `--session-id`), with a settings file from `write_settings` and no capture hook, started through
  `session_builder.start` in a fresh temporary directory, so no hook of the checkout runs. It gives a problem when
  `run.result` raises `ContractSessionError` or has `is_error` true.

`main` exits 1 when any check gave a problem, after logging all of them, and 0 otherwise.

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
      - name: Install the current Claude Code release
        shell: bash
        run: curl -fsSL https://claude.ai/install.sh | bash && echo "$HOME/.local/bin" >> "$GITHUB_PATH"
      - run: claude --version
      - run: python test/client_contract/runner_probe.py
      - run: pip install pytest pytest-xdist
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
  (docs.github.com "Control the concurrency of workflows and jobs"). A PR run replaced while pending is re-run by its
  worker; the re-run is a new attempt, and so a new label.
- The installer is the one code.claude.com/docs/en/setup documents. With no version argument it installs the current
  release to `~/.local/bin`. `DISABLE_AUTOUPDATER` and `DISABLE_UPDATES` live in the settings file, not in the job.
  `shell: bash` runs the step with `pipefail`, so a failed download fails it (docs.github.com workflow syntax,
  `jobs.<job_id>.steps[*].shell`). Its `$GITHUB_PATH` line puts `~/.local/bin` on `PATH` for the later steps of this one
  job only (docs.github.com "Workflow commands", "Adding a system path"), on a build that ends with the job.
- The probe runs before any package install: it needs only the interpreter, `claude`, the image's `aws` and the
  standard library. The job then installs only the suite's runner, pytest and pytest-xdist (the conftest's `worker_id`
  fixture is xdist's; Deviations).
- `.github/workflows/ci.yml` is not edited.

### Recording verdicts (AC-9.1 to AC-9.4) and the rule row (AC-10.1)

Recording is the final wave, after the job's first green run on the pull request. The verdict lines are read with the
wrapper's `ci grep` on that run for `CONTRACT-VERDICT`.

- Design note §6 gains, per judged assumption, one dated line `Result <date>: <signal> <verdict>, …; Claude Code
  <version>, run <id>`, naming each of its signals; the assumption is refuted if any of its signals is.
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
- In the first wave, `.claude/rules/project-specific.md` (not listed in `config/toolchain.json`) changes in two
  places. Its table's Toolchain paths cell drops `.github/workflows/`. Rule 1's "`templates/ci/` for
  `.github/workflows/`" clause is restated to name `.github/workflows/` as this repository's own, as
  `config/toolchain.json` `not_installed["templates/ci/*"]` does.
- `docs/forLLMConsumption.md` and `docs/aws-runner.md` gain a one-line pointer to the suite and the job.

### Patterns followed

- A separate live tree with its own ini: `test/forge/pytest.ini` and `test/test_forge_suite_layout.py`.
- By-path module loading: `test/forge/conftest.py` `_load_ephemeral`, and `test/test_framework_install_ci_job.py`
  `_load_by_path`.
- A fixture with a repository of its own: `test/forge/forge_merge_steward.py` `steward_queue`.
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
- Suite modules import their siblings by name under the suite's `prepend` mode; the forge trees read theirs from
  `sys.modules` (#10 DL-005).
- The probe fails when `aws` is missing; plan §11 "The job" says to install a pinned AWS CLI. The CodeBuild standard
  image installs AWS CLI v2.
- The job installs `pytest` and `pytest-xdist` by name, not `-e ".[dev]"` as `ci.yml`'s test jobs (`verify`, `forge`,
  `forge-gitlab`, `installer-e2e`) do: every package it installs runs with the role (plan §11 "The job", the reason for
  no cache). Both are in the dev extra.

## Testing Strategy

The default-collection tests are offline. The tests of new components are written first and are red before those
components exist, and each AST rule over `contract_*.py` first asserts that the scanned set is the four scenario
modules of Components. The unchanged-behaviour guards of UB-1, UB-2, UB-4 and UB-6 pass before and after.

- `test/test_client_contract_layout.py`:
  - AC-1.1: the configuration keys, and file names under the two trees.
  - AC-1.2: `collect_only` with `-c pyproject.toml` on the suite exits with no tests collected. On the suite path it
    exits 0 and `collected_tests` equals the non-empty set of `test_*` functions an AST walk finds in `contract_*.py`.
  - AC-1.3: the conftest load under a guard, with the modules it loads first taken off `sys.modules`;
    `skipping_outcomes` and `collection_hooks` over every module of both trees.
  - AC-2.1, AC-4.1, AC-4.2: the AST rules of Correctness Properties.
  - AC-3.1 to AC-3.3: `arguments` over every `PLANS` entry and `PROBE_PLAN`; the AST rules; `write_settings` and
    `broken_credentials_env` (the AC-7.4 recipe) on a temporary directory.
  - AC-3.4, AC-4.1, AC-4.2: `require`, `log_verdict` and `expectation_problem` on synthetic inputs.
  - AC-8.6: `identity_problem` and `session_problem` on synthetic inputs, and the step order.
  - AC-8.1 to AC-8.5, AC-8.7, AC-8.8: the workflow file read through `WorkflowReader`, loaded by path as
    `forge_suite_layout`; `cdk.settings` imported.
  - UB-1: an AST scan of `src/`. UB-3: the guard around every new default test's subject.
- `test/test_installed_clone.py`:
  - AC-2.2, AC-2.4: `install_framework` into `tmp_path` holding a seeded `settings.json` with one extra key.
  - AC-2.3: `installed_clone` with a stub `provision`.
- `test/test_payload_shapes.py` (AC-6.2 to AC-6.4): the fixture content rule; example tests of `shape_of` and
  `compare`; one Hypothesis property over generated JSON objects.

The live suite is this change's end-to-end check. It runs real `claude -p` sessions on Amazon Bedrock against ephemeral
`sff-test-*` repositories, in the `client-contract` job, on pull requests touching it and weekly. It is not part of
`run_checks.py --group e2e`. A red run is read whole, its failures are grouped by cause, and every cause is fixed before
the next push (`ci-owns-the-test-suite.md`). No person checks anything.

## Correctness Properties

- **AC-1.1**: example, default. Oracle: the suite ini parsed with `CaseKeepingParser` equals
  `EXPECTED_FORGE_CONFIGURATION` except `python_files = contract_*.py`. No path under either tree matches `test_*.py` or
  `*_test.py`.
- **AC-1.2**: example, default. Oracle: under `-c pyproject.toml` the output reports no tests collected. On the suite
  path, the run exits 0 and the collected pairs equal the AST set of `test_*` functions in every `contract_*.py`, which
  is non-empty.
- **AC-1.3**: example, default. Oracle: with `fleet_installed_clone`, `forge_ephemeral` and every `framework_installer`
  entry taken off `sys.modules` (monkeypatch, restored after), the conftest loads by path with `socket.socket.connect`
  and `subprocess.Popen.__init__` patched to raise, and `builtins.open`, `io.open` and `os.open` (the
  `test/test_forge_support.py` `OPEN_TARGETS` set) and `pathlib.Path.open` each refusing any path under
  `credentials/`. `skipping_outcomes` and `collection_hooks` return nothing for any suite module.
- **AC-2.1**: example, default. Oracle (AST): the conftest `installed_clone` is a `pytest.fixture` with no `scope`,
  calls `refuse_distributed_run` before its one `with` block, whose item calls `installed_clone` on the module the
  conftest loaded under `fleet_installed_clone`, whatever name binds it, and yields once inside it;
  `installed_clone.py` enters `provision` once, as a `with` item; no `contract_*.py` calls `provision`.
- **AC-2.2**: example, default (AC-2.4) and live. Oracle: the files under `.claude/hooks/` outside `__pycache__/`
  directories equal the set the test derives from `git ls-files -z -- src/hooks/` and `layout.json`'s `.claude/hooks/`
  row, not from `hook_files`; that set holds `hooks.py` and `tests/conftest.py` and lacks `ruff.toml`; bytes are equal.
  `settings.json["hooks"]` equals a fresh `hooks.py registration` run's `hooks`, and the seeded extra key is unchanged.
- **AC-2.3**: example, default. Oracle: with `provision` replaced by a stub context manager that records its exit, a
  body that raises reaches the stub's exit with that exception. Live, `provision`'s own `finally` applies.
- **AC-2.4**: example, default. Oracle: AC-2.2's against `tmp_path`, with no wrapper or forge call: under the UB-3
  guard, every process the subject starts runs `git ls-files` or `hooks.py registration`.
- **AC-3.1**: example, default. Oracle: for every plan, `arguments` starts `[CLAUDE, "-p"]`. It holds the four flag
  pairs and exactly one of `--session-id` or `--resume`, and none of `--bare`, `--permission-mode` or
  `--dangerously-skip-permissions`.
- **AC-3.2**: example, default. Oracle: AC-3.1 over every `PLANS` and `PROBE_PLAN`; each `contract_*.py` has a
  non-empty `PLANS`. The AST rules: a string constant equal to `"claude"` occurs only as `session_builder.CLAUDE`; calls
  of `subprocess`, `os.system` and `os.exec*` appear only in `session_builder.py` and in `runner_probe.py` (argv literal
  starting `"aws"`); `SessionPlan(...)` is called only at module level.
- **AC-3.3**: example, default. Oracle: `write_settings`'s `env` holds the AC-3.3 pairs exactly. `AWS_REGION` equals
  `config/aws_accounts.json` `accounts.dev.region`, read independently in the test.
- **AC-3.4**: example, default. Oracle: `require` on synthetic runs fails for `is_error` true with exit 0 and for no
  `result` event with exit 0, passes `(False, "success")` with a non-zero exit, and of two `result` events judges the
  last.
- **AC-4.1**: example, default. Oracle: under caplog, `log_verdict` emits one INFO record: the prefix plus JSON holding
  the five fields, with the version taken from the given `init`. AST: no module under `test/client_contract/` holds an
  `assert` except as the last statement of each `contract_*.py` test function, `assert not problems`; every
  `log_verdict` call precedes it; in `contract_resume.py`'s test function, the `log_verdict` call for the `Verdict`
  whose `signal` is `settings-again` precedes the statement raising the `session-id` precondition's
  `ContractSessionError`, both statements of that function.
- **AC-4.2**: example, default. Oracle: with `relied_on` = {p1: `proven`, p2: `refuted`}, a `proven` verdict for p1
  and a `refuted` one for p2 give none, and a `refuted` verdict for p1 and a `proven` one for p2 each give one problem
  naming its pair. AST: `RELIED_ON` is read only as `expectation_problem`'s `relied_on=`, and no `Verdict(...)`
  argument names `RELIED_ON` or `expectation_problem`.
- **AC-5.1**: live. Oracle: the `BLOCK` line for `run=<S[:8]>` (precondition), and an `assistant` event after the first
  Stop `hook_started`.
- **AC-5.2**: live. Oracle: every capture record of both runs has `session_id` S, with a `SessionStart` record in each
  file.
- **AC-5.3**: live. Oracle: exactly one ``Seeded by `session-register` at`` line after run 2, equal to run 1's.
- **AC-5.4**: live. Oracle: marker M on every run-2 record, null on every run-1 record; an absent or empty
  `capture-2.jsonl` is `refuted`, logged before the `session-id` precondition (AC-4.1's AST rule).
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
- **AC-7.3**: live. Oracle: cold quota tokens from C2's `usage`, held from the deduplicated steps after the last `Bash`
  wait; asserted cold ≤ held.
- **AC-7.4**: example, default (recipe) and live. Oracle: the recipe holds every `AWS_CONTAINER_` name of a synthetic
  environment plus the four, empty, `AWS_EC2_METADATA_DISABLED` is `true`, and both files exist empty. Live:
  `is_error` true first, then the category in the allowed pair.
- **AC-8.1**: example, default. Oracle: `name` is `client-contract`; no `run-name` key.
- **AC-8.2**: example, default. Oracle: `on` has exactly `pull_request` with exactly the three `paths`, and `schedule`
  with one `cron`.
- **AC-8.3**: example, default. Oracle: one job. `runs-on` equals `label_prefix(env="dev")` plus the suffix,
  `timeout-minutes` is below `BUILD_TIMEOUT_MINUTES`, and `condition_of` equals the fork-skip expression.
- **AC-8.4**: example, default. Oracle:
  - top-level `permissions` equals `{contents: read}`, and no job has `permissions`;
  - no `actions/cache`, no `cache:` key, no `configure-aws-credentials`, no `aws configure`;
  - the word `secrets` (`\bsecrets\b`) occurs only in `secrets.SFF_TEST_TOKEN`, in the env of the
    `write_credential.py` step only;
  - no `container:`, `sudo`, `su `, `runuser` or `setpriv`.
- **AC-8.5**: example, default. Oracle: a step runs the documented installer with no version argument; a later step
  runs `claude --version` before the probe and suite steps.
- **AC-8.6**: example, default, and live (the probe step's exit code). Oracle: the probe step precedes the suite step;
  `PROBE_PLAN` has `--max-turns 1`; `identity_problem` gives none for the dev
  `assumed-role/<role_name(env="dev")>/…` ARN, and one each for another role or account, a `:user/` ARN and no `Arn`;
  `session_problem` gives one each for `is_error` true and a stream with no `result` event, and none for a run whose
  last `result` has `is_error` false.
- **AC-8.7**: example, default. Oracle: the last step is `python scripts/run_tests.py --workers 1 test/client_contract`,
  and neither the job nor any step carries `continue-on-error`. `run_tests.py` exits non-zero on a failing test.
- **AC-8.8**: example, default. Oracle: AC-8.1 to AC-8.5's oracles, in one module.
- **AC-9.1**: record check. Oracle: for each `refuted` line of the green run, the decision log, design note §6 and the
  #89 comment hold it, and the module's `RELIED_ON` names it.
- **AC-9.2**: record check. Oracle: design note §6 has one dated line per judged assumption, each matching a `ci grep`
  hit, and the #89 comment lists them (wrapper read).
- **AC-9.3**: record check. Oracle: each mapped issue's body, read through the wrapper, states the observed verdict,
  and the #89 comment names it.
- **AC-9.4**: record check. Oracle: the wrapper's milestone read and `issues/list-dependencies-blocked-by` reads match
  the edges.
- **AC-10.1**: record check. Oracle: a Grep of `project-specific.md`: no Toolchain cell names `.github/workflows/`, the
  clause "`templates/ci/` for `.github/workflows/`" is absent, and each line naming `.github/workflows/` calls it this
  repository's own.
- **UB-1**: example, default. Oracle: an AST scan of `src/hooks/` and `src/payload/` finds no import of a module under
  `test/`, and no import of, or string literal naming, `fleet_support`, `client_contract` or `forge_ephemeral`.
- **UB-2**: example, default, and record check. Oracle: `test/test_forge_suite_layout.py` and
  `test/cdk/test_boundaries.py`, unchanged, pass; UB-5's diff check lists no `.github/workflows/ci.yml`.
- **UB-3**: example, default. Oracle: the AC-1.2 default-collection test; and, around every new default test's subject,
  `socket.socket.connect` and a process start whose program is `claude` patched to raise, and AC-1.3's four open
  targets (`builtins.open`, `io.open`, `os.open`, `pathlib.Path.open`) each refusing any path under `credentials/`.
  The full `subprocess.Popen` ban stays on the AC-1.3 conftest load. The `verify` job has no credential file and no
  `claude`.
- **UB-4**: example, default. Oracle: `test/test_toolchain_integrity.py` passes; the diff touches no path
  `config/toolchain.json` lists.
- **UB-5**: record check. Oracle: `git diff --name-only origin/main` lists nothing under `cdk/` and not
  `.github/workflows/ci.yml`.
- **UB-6**: example, default. Oracle: `test/forge/pytest.ini` is byte-identical, and `test_forge_suite_layout.py`
  passes.

## Security Considerations

- **Secrets.** `SFF_TEST_TOKEN` reaches one step, which writes the gitignored `credentials/github-sff-testing-pat.txt`.
  The checkout keeps no token (`persist-credentials: false`). `provision` writes the test token to the clone's
  `credentials/github-pat.txt`, inside the sessions' working directory. The sessions run as its owner, and file reads
  and read-only Bash commands there need no approval (code.claude.com/docs/en/permissions), so a session can read it.
  No approved tool reaches the network except WebFetch to Claude Code's preapproved documentation domains (permissions),
  and no log line carries a tool result: the session text logged is the broken-credentials result and, on a failure, a
  session's stderr. The token can therefore leave the build only inside a session's Bedrock request or such a fetch
  (requirements Residuals: the deny rule). The sessions' prompts are fixed and read no untrusted input. In Manual
  mode, no call that needs approval runs except the held session's one allow rule. The build is ephemeral.
- **AWS.** The sessions use the build's role session through the inherited container credentials. The suite sets no
  AWS variable for any process (DL-003); AC-7.4's emptying lives in one session's settings file. The probe logs
  variable names, the role segment and outcomes, never a value or a key.
- **Trigger surface.** The webhook's `ACTOR_ACCOUNT_ID` and `WORKFLOW_NAME` filters (`cdk/settings.py` `FILTER_GROUP`,
  unchanged) and the repository's fork-approval policy, which plan §11 "Who gets a runner" item 2 sets to all external
  contributors (an operator setting outside this change; requirements Residuals). The fork-skip `if:` is convenience,
  not protection (plan §11 "The job"). No `workflow_dispatch`; `permissions: contents: read`.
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
  - the job stays queued, or its build fails before the runner registers, so no job log exists: read the webhook's
    delivery log as `docs/aws-runner.md` "Verify" does (`call repos/list-webhook-deliveries --path hook_id=<id>`, the
    id from the hook's page under the repository's Settings, Webhooks; never the webhook list, whose `config.url`
    carries a secret), and the build log in `cdk/settings.py` `log_group_name(env="dev")`;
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
| AC-2.1 | conftest fixture, `installed_clone.py` | `test_client_contract_layout.py` |
| AC-2.3 | `installed_clone.py` | `test_installed_clone.py`; live scenarios |
| AC-2.2, AC-2.4 | `installed_clone.py` `hook_files`, `install_framework` | `test_installed_clone.py` |
| AC-3.1, AC-3.2, AC-3.4 | `session_builder.py` | `test_client_contract_layout.py` |
| AC-3.3 | `settings_writer.py` | `test_client_contract_layout.py` |
| AC-4.1, AC-4.2 | `verdict_log.py` | `test_client_contract_layout.py`; every scenario |
| AC-5.1 | `contract_stop_gate.py` | `test_a_blocking_stop_gate_holds_the_turn` |
| AC-5.2 to AC-5.4, AC-6.1, AC-7.1, AC-7.2 | `contract_resume.py`, `capture_hook.py` | `test_a_resumed_session_keeps_its_run` |
| AC-6.2 to AC-6.4 | `payload_shapes.py`, `schemas/` | `test_payload_shapes.py`; every scenario |
| AC-7.3 | `contract_cold_resume.py` | `test_a_cold_resume_against_a_held_wait` |
| AC-7.4 | `settings_writer.broken_credentials_env`, `contract_broken_credentials.py` | `test_client_contract_layout.py`; `test_a_session_without_credentials_names_the_category` |
| AC-8.1 to AC-8.5, AC-8.7, AC-8.8 | `client-contract.yml` | `test_client_contract_layout.py` |
| AC-8.6 | `runner_probe.py`, the probe step | `test_client_contract_layout.py`; the job |
| AC-9.1 to AC-9.4 | final wave records | record checks (wrapper reads, design note) |
| AC-10.1 | `project-specific.md` | record check |
| UB-1, UB-3 | `src/` untouched; default-test guards | `test_client_contract_layout.py` |
| UB-2, UB-6 | `ci.yml`, `test/forge/` untouched | `test_forge_suite_layout.py`, `test/cdk/test_boundaries.py`; record check (diff) |
| UB-4 | toolchain untouched | `test/test_toolchain_integrity.py` |
| UB-5 | `cdk/` untouched | record check (diff) |

## Residuals

- Whether a job held pending by the concurrency group fires `workflow_job` `queued` at creation is undocumented. The
  webhook docs say only "A job in a workflow run was created". If it does, a long pending wait can run the build past
  `BUILD_TIMEOUT_MINUTES`. CodeBuild "stops the build when the workflow run is canceled" (CodeBuild action-runner.html),
  so a replaced pending job leaves no build; actions-runner-controller issue 2788 (not GitHub documentation) saw
  `queued` sent when the earlier job ended. Only a pending job that later runs could overrun the build timeout.
- Plan §11's "install a pinned AWS CLI when missing" is replaced by a probe failure (Deviations).
- The rest are in `requirements.md` Residuals.
