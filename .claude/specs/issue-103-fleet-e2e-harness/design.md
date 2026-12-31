# Design — issue #103: the fleet end-to-end harness (plan key F6)

Tier M. The criteria are `requirements.md` (AC-1.1 to AC-5.4, UB-1 to UB-6); the decisions are in
`decisions/decision-log.md`.

## User Prompts

The ask is issue #103's body and acceptance criteria (`prompt.md`). The operator's prompt on it (verbatim,
`prompts.md`):

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

The session prompt was `/auto-work`, which picked #103 from the open backlog with no interview (`qa_log.md`).

## Overview

`test/e2e/fake_claude.py` stands in for `claude`: it takes a keeper leg's argument list, runs the hooks the project's
`.claude/settings.json` and the `--settings` source register, writes stream-json and a transcript, and follows the
scenario's script (D1 to D7). `test/e2e/conftest.py` gives each scenario X1's installed clone on its own `sff-test-*`
repository and a copy of the fake, and makes every e2e run one process (D8). The first scenario finishes one fake
session and reads what the real SessionStart and Stop gates wrote (D9). The AWS verifier is renamed out of the
`e2e_*.py` pattern and keeps one documented command (D10). `ci.yml` gains a job `e2e` that runs the group, and
`report` judges it (D11).

## Design

### Components

| Path | Role | Main symbols |
|---|---|---|
| `test/e2e/fake_claude.py` | the fake client | `main`, `parse_arguments`, `Arguments`, `load_script`, `Script`, `Step`, `hook_entries`, `HookEntry`, `matches`, `HookRunner`, `HookOutcome`, `Session`, `install`, `write_script`, `FakeClientError`, `FakeArgumentError`, `FakeScriptError`, `FakeInputError`, `CONTINUATION_CAP`, the `KEY_*` and `ACTION_*` constants |
| `test/e2e/conftest.py` | fixtures, one-process run | `pytest_cmdline_main`, `installed_clone`, `fake_client`, `E2E_COMMAND`, `CLIENT_DIRECTORY` |
| `test/e2e/e2e_session_hooks.py` | the first scenario | `test_the_fake_client_runs_the_real_session_start_and_stop_hooks` |
| `test/e2e/verify_deployed_runner.py` | the verifier, renamed from `e2e_runner_deployed.py` | `test_the_deployed_runner_matches_the_settings` (unchanged) |
| `test/e2e/pytest.ini` | unchanged | `python_files = e2e_*.py` |
| `.github/workflows/ci.yml` | job `e2e`; `report` | see D11 |
| `test/test_fake_claude.py` | default tests of the fake | see Testing Strategy |
| `test/test_e2e_layout.py`, `test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py` | layout pins | see D12 |

`fake_claude.py` imports the standard library only. Every JSON key it reads or writes is a named constant, which
scenarios use when they write a script. Every function takes keyword-only parameters, and every call names its
arguments. `FakeClientError` takes `details=None`; its subclasses are `FakeArgumentError` (the argument list),
`FakeScriptError` (the script) and `FakeInputError` (a settings source, the run's state file); `main` exits
`EXIT_USAGE` (2) on every `FakeClientError`, its message on standard error. Hook stdin, stdout and stderr, the
transcript and `resume_state.md` are read and written as UTF-8, a hook's stdout and stderr decoded with
`errors="replace"` (a constant of the fake's own, with the value of `session_builder.DECODE_ERRORS`). The stream is
the program's output, written with `sys.stdout.write`, one `json.dumps` line per event with its default
`ensure_ascii`, so the stream is ASCII under any code page, flushed per line. Diagnostics go through `logging` to
standard error. The file runs as a script (`main(argv=sys.argv[1:])`) and is also importable for `install`,
`write_script` and its constants.

### D1 — The argument list (AC-1.1)

`parse_arguments(*, argv)` returns a frozen `Arguments` of `prompt`, `settings`, `max_turns`, `session_id`, `resume` and
`include_hook_events`. It takes the token after `-p` as the prompt, verbatim whatever its first character, before
`argparse` parses the rest, so a prompt starting with `-` is accepted. The parser has `add_help=False`, so `-h` and
`--help` are refused like any other argument outside the set (by default a help action "prints a complete help
message … and then exits", docs.python.org argparse "action"), and `allow_abbrev=False`, so `--verb` is not taken for
`--verbose`. It overrides `ArgumentParser.error` to raise `FakeArgumentError`: on Python 3.10, `exit_on_error=False`
still exits on unrecognised and missing arguments (cpython gh-121018).

- `-p <prompt>` is required, in `session_builder.arguments`' order only: the client's `-p` is a flag with a positional
  prompt (cli-reference).
- `--output-format` is required and has one choice, `stream-json`. `--verbose` is required with it (research "Flags":
  the fake treats the pair as required).
- `--settings` is optional and takes a path or inline JSON (research "Flags").
- `--max-turns` is optional and takes a positive integer. Absent means unlimited (cli-reference).
- Exactly one of `--session-id` and `--resume` is given (a required, mutually exclusive group). Each value must equal
  its canonical form `str(uuid.UUID(value))`, so it is a safe file name; `write_script` refuses any other `session_id`.
- `--include-hook-events` is optional (`session_builder.HOOK_EVENTS_FLAG`).

Any other argument, a missing required option or a bad value raises `FakeArgumentError` naming the argument, before
the script is read and before any hook runs.

### D2 — How a scenario reaches the fake: the client directory (AC-2.1)

The fake never runs from `test/e2e/`. `install(*, directory)` creates `directory`, copies `fake_claude.py` into it and
returns the copy's path, the **client**. The fake finds its files from `Path(__file__).resolve().parent`:

- `scripts/<session id>.json` holds the script. `write_script(*, client, session_id, script)` writes it before the leg
  starts, and the fake reads it once at start. A missing or unreadable file is `FakeScriptError` naming the path: exit
  2, before any hook runs. A resumed leg reads the same session id's file, so a scenario writes the next leg's script
  before it starts that leg.
- `transcripts/<session id>.jsonl` is the transcript (D5). Every leg of the session appends to it.

The conftest fixture `fake_client` makes the client in `<workspace>/client/`, beside X1's `<workspace>/clone`, so
`provision`'s teardown removes it with the workspace.

### D3 — The script and the session loop (AC-1.5 to AC-1.7, AC-2.2 to AC-2.7)

The script is a JSON object. Its `steps` member is a non-empty list. Each step is an object holding `action` and that
action's fields, and no other key:

| `action` | Fields | What the fake does |
|---|---|---|
| `say` | `text` | writes one assistant text event |
| `tool` | `name`, `input` (object), `result` (text, optional) | writes an assistant `tool_use` event, runs the PreToolUse hooks, then writes a `user` tool_result event. If a hook exited 2, the result is the blocking entries' stderr with `is_error` true; otherwise it is `result` (empty when absent) with `is_error` false. The input is never executed. |
| `finish` | `text` | writes an assistant text event, then ends the turn |
| `park` | `event`, `text` | appends the block `Phase: PARKED`, `PARKED_ON: <event>` to the run's `resume_state.md`, then acts as `finish` |
| `ask` | `question`, `text` | appends `AWAITING_USER: <question>`, `Phase: PARKED` and `PARKED_ON: answer`, then acts as `finish` |
| `hang` | none | flushes stdout and waits on a `threading.Event` no one sets, `HANG_STEP_SECONDS` at a time, until a signal ends the process |
| `api_error` | `category` | writes an assistant event whose `error` is the category and whose text is `API Error: <category>`, runs the StopFailure hooks, then writes the API-error result |

The optional member `stop_hooks` (boolean, true when absent) is D7. Validation runs at start, before any hook: the
structure above holds; the last step is an ending (`finish`, `park`, `ask`, `hang` or `api_error`); `hang` and
`api_error` occur only last; `event` and `question` are text whose `str.splitlines()` has exactly one element (the
split `hooklib.parse_state` reads with), so they cannot add a field line, and that UTF-8 encodes (no lone surrogate),
so the state file can hold them. A failure is `FakeScriptError` naming the step's index: exit 2.

`Session` counts `turns` (assistant events written) and `continuations` (consecutive Stop blocks since the last tool
step), and keeps `stop_hook_active`.

1. The fake runs the SessionStart hooks (`source` `startup` or `resume`) and goes on whatever they exit (AC-1.5). It
   then writes `system/init`, and appends the prompt to the transcript as this leg's first user record.
2. It carries out each step in order. Before every assistant event: when `--max-turns` is given and `turns` equals it,
   the session ends with the max-turns end (step 4). A `tool` step resets `continuations`.
3. Ending the turn (`finish`, `park`, `ask` and a re-end): with Stop hooks off, the success end. Otherwise the Stop hooks
   run with `stop_hook_active` and with the step's text as `last_assistant_message`. If no entry exits 2, the success
   end. If one does and `continuations` already equals `CONTINUATION_CAP`, the client's default cap (AC-1.7), the
   success end: the client "overrides the next block and ends the turn" (hooks reference "Stop"). Otherwise
   `continuations` grows by one, `stop_hook_active` becomes true, and the session goes on with the next step. When no
   step is left, the fake ends the turn again: one more assistant text event with the same text (a turn), then step 3
   again.
4. The ends:
   - success: `result` with subtype `success`, `is_error` false and the last text as `result`; exit 0 (AC-2.2);
   - max turns: subtype `error_max_turns`, `is_error` true and `errors` naming the limit; exit 1 (AC-1.7);
   - API error: subtype `success` with `is_error` true (research "API errors") and the error text as `result`; exit 1
     (AC-2.6);
   - hang writes no `result` (AC-2.5).

The `park` and `ask` blocks are appended once, as plain lines at the end of
`<cwd>/.claude/agent-state/issue-work-orchestrator/runs/<session id[:8]>/resume_state.md`, the file
`InstalledClone.run_dir` names (`agent-state-convention.md` §1b). A missing file is `FakeInputError` naming it:
exit 2.

### D4 — Running the registered hooks (AC-1.3)

**Sources.** They are read in this order: `<cwd>/.claude/settings.json` (absent: no entries), then the `--settings`
value, read as inline JSON when it starts with `{` after white space and as a file path otherwise. A source that is not
a JSON object, whose `hooks` member is malformed, or that holds a handler whose `type` is not `command` is
`FakeInputError`: exit 2, before any hook runs.

**Merge.** `hook_entries` flattens each source's `hooks.<Event>` groups (`matcher` plus `hooks` handlers) into
`HookEntry(event, matcher, command, args, timeout)` values. Entries add across sources. An entry equal to an earlier
one of the same event is dropped: "If you define the same handler in more than one settings file, it runs once" (hooks
reference). The fake reads "the same handler" as an equal matcher and handler.

**Matching.** Matchers are evaluated for PreToolUse only, as AC-1.3 states; every other event runs all its entries.
`matches(*, matcher, tool_name)` follows the hooks reference's table. `*`, an empty string or no matcher matches every
tool. A matcher made only of letters, digits, `_`, `-`, spaces, `,` and `|` is a list of exact names split on `|` or
`,`, each stripped of surrounding white space. Any other matcher is an unanchored regular expression: `re.search`,
standing in for JavaScript's.

**Running one entry.** `HookRunner.run` runs the entries one after another, in entry order:

- exec form when `args` is present: `[shutil.which(cmd=command), *args]`, the command "resolve[d] as an executable on
  `PATH`" (hooks reference "Exec form");
- shell form otherwise: `[shutil.which(cmd=SHELL_PROGRAM), "-c", command]`, `SHELL_PROGRAM` being `sh`: `sh` on macOS
  and Linux and Git Bash's `sh` on Windows;
- the working directory is the fake's (the clone); the payload JSON goes on stdin; stdout and stderr are captured;
- `env` is a copy of the fake's environment with `CLAUDE_PROJECT_DIR` set to the working directory, an inherited value
  included. It is passed to the child only; the fake sets no variable of its own process or of the shell
  (`no-environment-vars.md`);
- the timeout is the entry's `timeout` in seconds, else the documented default of 600 seconds. A child still running
  then is killed and gives no decision ("a timed-out hook renders no decision").

Each run gives a `HookOutcome` of the entry, the exit code (`None` after a timeout or when no program resolves),
stdout and stderr. Decisions per event:

| Event | Exit 2 | Another non-zero exit, a timeout, no program |
|---|---|---|
| SessionStart | ignored; the session goes on (AC-1.5) | one line on the fake's stderr; the session goes on |
| PreToolUse | blocks the call; the reason is the blocking entries' stderr (AC-1.6) | non-blocking |
| Stop | blocks the stop (AC-1.7) | non-blocking |
| StopFailure | ignored: StopFailure hooks "have no decision control" | ignored |

JSON on a hook's stdout is not interpreted: the framework's gates decide by exit code (`hooklib.block`, `hooks.py`
`dispatch`).

Before each SessionStart entry runs, and with `--include-hook-events` before each PreToolUse, Stop and StopFailure
entry, the fake writes a `system`/`hook_started` event (`hook_id`, `hook_name`, `hook_event`), and a
`system`/`hook_response` event after it (`hook_id`, `hook_name`, `hook_event`,
`stdout`, `stderr`, and `exit_code` when the process exited). The key names are those X1's
`test/client_contract/schemas/stream_events.json` records. Checking the fake against that fixture is K2's work (#110).

### D5 — Payloads and the transcript (AC-1.4)

Every payload carries `session_id`, `transcript_path` (the absolute path of D2's transcript), `cwd` (the fake's
resolved working directory) and `hook_event_name`. Each event adds:

- SessionStart: `source`, `startup` under `--session-id` and `resume` under `--resume`;
- PreToolUse: `tool_name`, `tool_input` (the step's input) and `tool_use_id` (the id of the assistant event's
  `tool_use` block);
- Stop: `stop_hook_active`, `last_assistant_message`, and `background_tasks` and `session_crons` as empty lists;
- StopFailure: `error` (the category) and `last_assistant_message` (the error text).

The transcript is JSON Lines that `hooklib`'s readers parse:

- The prompt is the record `{"type": "user", "message": {"role": "user", "content": <prompt>}}`. A string content is
  what `hooklib` `_turn_start_text` reads as the start of a turn.
- Every `assistant` and `user` event follows exactly as the stream carries it. Each is appended before the hooks that
  come after it run.
- Assistant messages name the fake's model, never `<synthetic>` (which `_assistant_text_of` skips), and hold a list of
  `text` or `tool_use` blocks.

So `transcript_last_assistant_text` (`no-idle-wait`), `transcript_current_turn` (`session-verdict`,
`archive-after-verdict`) and `transcript_tool_calls_since` (`issue-loop-gate`, `spec-stop-gate`) read a fake session as
they read a client's.

### D6 — The stream (AC-1.2)

Stdout carries one compact JSON object per line. Every event has a fresh `uuid` and the session's id as `session_id`.
In order:

1. SessionStart's hook events (D4), whether or not `--include-hook-events` is given (cli-reference: "SessionStart and
   Setup hook events are always included").
2. `system`/`init`, with the init keys of research "stream-json". `tools`, `mcp_servers`, `slash_commands`, `skills` and
   `plugins` are empty lists, `cwd` is the working directory, `model` and `claude_code_version` are the fake's
   constants, `permissionMode` is `default`, `output_style` is `default`, and `apiKeySource` is `none`.
3. Each step's events:
   - `assistant` events: `parent_tool_use_id` null; `message` with a fresh `id` (each event one response, agent-loop
     "Message types"), `type`, `role`, `model`, one content block, `stop_reason` (`tool_use` or `end_turn`) and
     `usage` with zero counters; `error` on the API-error event;
   - `user` tool_result events: `message.content` holds one `tool_result` block with `tool_use_id`, `content` and
     `is_error`;
   - with the flag, the hook events of PreToolUse, Stop and StopFailure where those run.
4. One `result`, last. It holds `subtype`, `is_error`, `num_turns`, `duration_ms`, `duration_api_ms`, `stop_reason`,
   `total_cost_usd`, `usage`, `modelUsage`, `permission_denials`, and `result` or `errors` (D3). There is none under
   `hang`.

### D7 — "Stop gate disabled" (AC-2.7)

The script member `stop_hooks: false` makes the fake run no Stop entry. A turn then ends as if every Stop hook allowed
it, while the SessionStart, PreToolUse and StopFailure entries run as D4 states. The clone's `hooks.config.json` is not
touched. This models a client with no Stop gate, as V1 #121's scenario needs (plan §5 V1).

### D8 — The e2e suite: configuration, fixtures and one process (AC-3.1, AC-3.2, AC-4.1, AC-4.2)

`test/e2e/pytest.ini` is unchanged. `test/e2e/conftest.py` keeps its line that puts the repository root first on
`sys.path`; its module docstring names `verify_deployed_runner.py` and the by-path loads in place of
`e2e_runner_deployed.py` and "imports only the standard library and changes nothing but `sys.path`". Like
`test/client_contract/conftest.py`, it loads three files by path, each reused only for the same file:
`test/fleet_support/installed_clone.py` under `fleet_installed_clone`, `test/forge/ephemeral.py` under `forge_ephemeral`,
and `fake_claude.py` under `fake_claude`. Importing it starts no process, sends nothing and reads no credential (UB-1).

- `installed_clone(worker_id)` has function scope. It calls `EPHEMERAL.refuse_distributed_run(worker_id=worker_id,
  command=E2E_COMMAND)`, where `E2E_COMMAND` is `python scripts/run_tests.py --workers 1 test/e2e -o addopts=`. It then
  makes a `tempfile.mkdtemp(prefix="sff-e2e-")` workspace, enters `INSTALLED_CLONE.installed_clone(checkout=ROOT,
  workspace=workspace)` and yields the clone inside that block. Each scenario is one test function and so gets its own
  repository. `provision`'s `finally` deletes the repository and removes the workspace however the test ends (UB-4),
  and pytest runs a yield fixture's teardown whatever the test's outcome (docs.pytest.org "How to use fixtures", yield
  fixtures).
- `fake_client(installed_clone)` returns `FAKE.install(directory=installed_clone.clone.parent / CLIENT_DIRECTORY)`.

**One scenario at a time.** `e2e_argv` passes no `--workers`. `run_tests.py` `build_command` therefore adds
`-n <local_workers()>` on any host with cores for two workers, and `-o addopts=` drops any `addopts` the ini sets. What
survives is the conftest. As the initial conftest of the group's `test/e2e` argument, it receives `pytest_cmdline_main`
("This hook is only called for initial conftests", pytest hook reference). Its implementation, marked
`@pytest.hookimpl(tryfirst=True)`, sets `config.option.numprocesses` to 0. It is registered after the xdist plugin, so
it runs before xdist's own tryfirst `pytest_cmdline_main` (pluggy: "tryfirst and trylast hooks are still invoked in LIFO
order within each category"). xdist then sets `dist` to `no` and starts no worker (pytest-xdist `plugin.py`
`pytest_cmdline_main`); "Use `-n 0` to disable xdist and run all tests in the main process" (pytest-xdist
"distribution"). The default run never loads this conftest as an initial one: at startup pytest loads `conftest.py` and
`test*/conftest.py` of each test path (pytest "Plugin discovery order at tool startup"), and `test/e2e` matches no
`test*` directory under `test/`. The default suite keeps its workers. `refuse_distributed_run` stays as the backstop:
a distributed run fails every scenario, naming the one-process command.

### D9 — The first scenario (the end-to-end check)

`test/e2e/e2e_session_hooks.py` holds one test,
`test_the_fake_client_runs_the_real_session_start_and_stop_hooks(installed_clone, fake_client)`:

1. `S` is a fresh `uuid4`. Precondition: `installed_clone.run_dir(session_id=S)` does not exist.
2. `write_script(client=fake_client, session_id=S, script=…)` with one `finish` step whose text is `FINISH_TEXT`, built
   from the fake's `KEY_STEPS`, `KEY_ACTION`, `KEY_TEXT` and `ACTION_FINISH`, never literal keys. `FINISH_TEXT` is
   `DONE`, which matches no `gate_no_idle_wait.py` `WAIT_RE` phrase.
3. The scenario starts the fake with `subprocess.run`: `[sys.executable, "-I", fake_client, "-p", PROMPT,
   "--output-format", "stream-json", "--verbose", "--max-turns", MAX_TURNS, "--session-id", S,
   "--include-hook-events"]`, with the clone as working directory, empty stdin, output captured as bytes (no
   `text=True`) and `SESSION_TIMEOUT_SECONDS` as bound. The environment is inherited, and the scenario sets no
   `CLAUDE_PROJECT_DIR`.
4. It collects every problem, then ends with one `assert not problems`. The message names each problem, the fake's
   stream and stderr, and the decision-log lines read. The problems it checks for:
   - the fake ended within the bound (a `subprocess.TimeoutExpired` is caught and recorded as a problem with the output
     it carries), its exit code is 0 and the last stream event is a `result` with `is_error` false. Stdout and stderr,
     a `TimeoutExpired`'s included, are decoded as UTF-8 with `errors="replace"`, `None` read as empty: without
     `text=True` they are bytes or `None` on every platform, while on Windows `subprocess.run` refills a
     `TimeoutExpired`'s output from `communicate()` after the kill, which is text under `text=True` (CPython
     `Lib/subprocess.py` `run`);
   - `run_dir/resume_state.md` holds the line `SESSION_ID: <S>`, which `gate_session_register.py` seeds;
   - `decision_lines(name="session-register", decision="SEEDED")` holds a line whose detail is
     `run=<S[:8]> source=startup`, so SessionStart ran with this session's payload;
   - `decision_lines(name="issue-loop-gate", decision="ALLOW")` holds a line whose detail starts with `run=<S[:8]> `,
     so the Stop brake (`gate_issue_loop.py`) resolved this run and released it (the seeded status `NOT_STARTED` is
     idle);
   - `decision_lines(name="no-idle-wait", decision="ALLOW")` holds a line whose detail is
     `the final text does not end the turn to wait`. The Stop payload's transcript reached `gate_no_idle_wait.py`, and
     `transcript_last_assistant_text` read the fake's last text; an unreadable transcript logs
     `no transcript text to judge` instead.

### D10 — The deployed-runner verifier (AC-4.2, AC-4.3, AC-4.4; DL-002)

`test/e2e/e2e_runner_deployed.py` is moved with `git mv` to `test/e2e/verify_deployed_runner.py`. That name is outside
`e2e_*.py`, `test_*.py` and `*_test.py`, so neither the e2e group nor the default collection collects it. Its code is
unchanged. Its docstring's collection sentence says instead that no `python_files` pattern matches it, and its run line
becomes the one documented command:

`python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts=`

pytest collects a file named on the command line whatever `python_files` says: `_pytest/python.py`
`pytest_collect_file` applies the patterns only to a path for which `session.isinitpath` is false. The command's
configfile is still `test/e2e/pytest.ini`, and the conftest still puts the root on `sys.path` for `cdk`. A named file
holds no suite slot (`run_tests.py` `needs_slot`).

Four documents change with it:

- `docs/aws-runner.md` "Verify" names this command beside `python -m cdk.deploy verify` and says that the e2e group runs
  the fleet harness;
- `docs/forLLMConsumption.md` rewrites the `test/e2e/` entry (the harness, the `e2e` job, the verifier's command) and
  drops "whose e2e group needs AWS access" from the `test/e2e_installer/` entry;
- `docs/forge-suite.md` "The test credential file" and "The GitLab test credential file" rewrite their "Only a machine
  that runs … locally needs the file; in CI, the … job writes it" sentences: a local forge-suite or e2e-group run needs
  the GitHub file, a local GitLab forge-suite run the GitLab one, and in CI the `e2e` job also writes each file;
- the `ci.yml` header line "The e2e group … needs AWS access and is not run here" becomes a line on the `e2e` job.

### D11 — The `e2e` CI job (AC-5.1, AC-5.2)

The job id is `e2e`, the group it runs (`installer-e2e` is taken). It goes after `installer-e2e`:

```yaml
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {persist-credentials: false}
      - uses: actions/setup-python@v5
        with: {python-version: '3.10'}
      - run: pip install -e ".[dev]"
      - name: Write the test credential file
        env:
          SFF_TEST_TOKEN: ${{ secrets.SFF_TEST_TOKEN }}
        run: python test/forge/write_credential.py
      - name: Write the GitLab test credential file
        env:
          SFF_GITLAB_TEST_TOKEN: ${{ secrets.SFF_GITLAB_TEST_TOKEN }}
        run: python test/forge_gitlab/write_credential.py
      - run: python scripts/run_checks.py --group e2e
```

The job has no `needs`, `permissions`, AWS action or AWS variable, neither it nor a step has `continue-on-error`, and it
runs the installed `scripts/run_checks.py`, whose `e2e_argv` is unchanged (UB-5). `report` changes in two places:

- `needs: [verify, forge, forge-gitlab, installer-e2e, e2e]`, with `if: always()` kept and its comment naming `e2e` too;
- its verdict script gains, before `cat verdict.txt`, the lines
  `echo "e2e job: ${{ needs.e2e.result }}" | tee -a verdict.txt` and
  `if [ "${{ needs.e2e.result }}" != "success" ]; then status=1; fi`, and still ends with `exit "$status"`.

### D12 — The layout tests (AC-4.4, AC-4.5, AC-5.3, AC-5.4, UB-1)

- `test/test_forge_suite_layout.py` (L) gains `JOB_E2E_GROUP = "e2e"` and `E2E_GROUP_COMMAND`. `JOB_E2E` stays
  `installer-e2e`, which `test/test_framework_install_ci_job.py` reads.
  - `test_the_report_judges_the_forge_job` requires `sorted(needs)` to equal the five jobs.
  - `test_the_secret_reaches_one_step` keeps its checks on the `forge` job. Its count check becomes
    `secret_step_problems(*, text, workflow, reference, expression, secret, command, jobs)`: every textual reference of
    the secret lies in the `env` of a step that runs `command` in one of `jobs` (`forge`, `e2e`); each such job has
    exactly one such step, carrying the secret expression; and the text holds exactly as many references as those
    steps.
- `test/test_forge_gitlab_layout.py` `test_the_gitlab_secret_reaches_one_step` applies L's `secret_step_problems` to
  `SFF_GITLAB_TEST_TOKEN`, `python test/forge_gitlab/write_credential.py` and the jobs `forge-gitlab` and `e2e`, and
  keeps its `forge-gitlab` checks.
- `test/test_e2e_layout.py`:
  - `test_the_default_configuration_collects_no_e2e_test` keeps its assertions; its module constant names the
    verifier's new path.
  - `test_the_e2e_group_collects_one_test_per_entry` covers AC-4.2 and AC-4.3 (Correctness Properties). Its docstring
    and the module's state that collection in place of the group collecting `e2e_runner_deployed.py`'s test.
  - `test_the_e2e_configuration_holds_only_its_python_files` is unchanged, since the ini is unchanged.
  - New tests: the one-process hook, the conftest import guard, the fixture's structure, nothing keeping a test from
    running, the verifier command in the doc, the `e2e` job and the report's verdict on it. They load L by path inside
    each test body, as `test/test_framework_install_ci_job.py` `_layout` does.

### Data flow

1. The `e2e` job writes both test credential files, then runs `run_checks.py --group e2e` (D11); the initial conftest
   makes the run one process (D8).
2. Per scenario: `installed_clone` refuses a distributed run; `provision` creates, clones and seeds the repository;
   `install_framework` copies `src/hooks/` and writes the registration into `.claude/settings.json`; `fake_client`
   copies the fake into `<workspace>/client/`.
3. The scenario writes `client/scripts/<S>.json` and starts the fake in the clone, which runs SessionStart (`LAUNCHER`
   reads `CLAUDE_PROJECT_DIR` and starts the clone's `hooks.py`), the finish step and Stop, then exits 0.
4. The scenario reads `run_dir` and `decision_lines` and asserts (D9); teardown removes the repository and the
   workspace with the clone, client, script and transcript.
5. `report` reads `needs.e2e.result`.

### Design choices (each reversible)

- **The script channel** is a per-session JSON file beside the fake's copy. Refused: a script argument (AC-2.1), an
  environment variable (`no-environment-vars.md`), and a file in the clone, which the hooks and `git status` see.
- **"Stop gate disabled"** means the fake runs no Stop entry. Refused: `hooks.config.json` `disabled_gates` in the
  clone, a project setting that every leg in the clone would share.
- **One process** comes from the initial conftest's `pytest_cmdline_main`. Refused: `--workers 1` in `e2e_argv`
  (UB-5), `PYTEST_ADDOPTS` (an environment variable), ini `addopts` (dropped by `-o addopts=`), and a cross-process
  lock (more machinery).
- **The verifier is renamed** in its directory. Refused: a new suite directory with its own ini and conftest (more
  files), and a credential guard (DL-002).
- **Hooks run one after another** in entry order. Refused: running them in parallel as the client does, which gives an
  undefined order of state writes and is needed by no criterion.
- **The transcript lives in the client directory.** Refused: `~/.claude/projects/`, which writes into the user's home
  and outlives teardown.
- **A turn is one assistant event.** Refused: grouping text and `tool_use` into one message, which no criterion
  distinguishes.
- **`--resume` takes a UUID only.** Refused: names and `.jsonl` paths (research "Flags"); no leg passes them, and a path
  would escape the client directory.

## Testing Strategy

All tests below run in the default collection, offline.

- `test/test_fake_claude.py` loads `test/e2e/fake_claude.py` by path, along with `test/client_contract/stream_reader.py`
  and `session_builder.py` (in that order, as X1's default tests do) and `src/hooks/hooklib.py`. Each test builds a
  project in `tmp_path`: `.claude/settings.json` registers `recorder.py`, a script the test writes, for SessionStart,
  PreToolUse (with a matcher), Stop and StopFailure in exec form. The command is `sys.executable` and the arguments are
  `-I`, the recorder, a record file and a behaviour (exit code, block-first-N through a counter file, or sleep). The
  recorder appends one JSON line holding the payload, `CLAUDE_PROJECT_DIR` and its working directory, writes a fixed
  reason to stderr and exits as configured. The test installs the client (`install`), writes the script and runs
  `[sys.executable, "-I", client, …]` with the project as working directory and a bound. Every test runs inside X1's
  `offline_guard` (`test/test_client_contract_layout.py`, loaded by path). It covers AC-1.1 to AC-2.7 per Correctness
  Properties.
- `test/test_e2e_layout.py`: AC-3.1, AC-3.2, AC-4.1 to AC-4.5, AC-5.1 to AC-5.3, UB-1, UB-3 and UB-6, per Correctness
  Properties.
- `test/test_forge_suite_layout.py` and `test/test_forge_gitlab_layout.py`: AC-5.4. Each rewritten check is a function of
  the workflow text. It is run on the file, and on an altered copy that must give a problem: `e2e` dropped from
  `needs`, or the secret added to the `e2e` job's group step.

The end-to-end check is D9's scenario, run by `python scripts/run_checks.py --group e2e` in the `e2e` job of
`.github/workflows/ci.yml`, which `report` judges. No person checks anything.

## Correctness Properties

| Id | Kind | Oracle |
|---|---|---|
| AC-1.1 | property, example | Property: for generated plans (any prompt text, a leading `-` included, positive turn limit, UUID, resume, hook events), `parse_arguments` on `session_builder.arguments(...)[1:]` gives back the plan's values. Example: the four plan shapes each run the fake to a success result. Each of `--bare`, `-h`, `--help`, `--permission-mode default`, `--dangerously-skip-permissions`, a missing `--verbose` and a non-canonical id gives exit 2, stderr naming it, no record file and no stdout line. AST: every import's top-level module is in `sys.stdlib_module_names`. |
| AC-1.2 | example | Every stdout line is a JSON object of a kind D6 names, holding every key D6 lists for its kind, hook events included. With and without the flag, each SessionStart entry's `hook_started` and `hook_response` come before the first `system/init`, and no other event does; without the flag, no other hook event appears; with it, each PreToolUse, Stop and StopFailure entry that ran has both too. Each `say` and `finish` step is one `assistant` text event with its text; each `tool` step is one `assistant` `tool_use` event, then one `user` `tool_result` event. `result` is last, and every event's `session_id` is S. |
| AC-1.3 | example | Each entry ran once, with the payload on stdin, the project as working directory and `CLAUDE_PROJECT_DIR` naming the project, also when the fake's environment holds another value. A handler that both settings.json and `--settings` hold (as a file and as inline JSON) ran once, and two distinct handlers both ran. A PreToolUse entry whose matcher names another tool did not run. A shell-form entry ran. A Stop entry that outlives its `timeout` and would exit 2 does not block. |
| AC-1.4 | example | Each payload holds the four common keys and its event's keys with D5's values; `source` is `startup` or `resume`; `tool_use_id` equals the stream's block id; `stop_hook_active` is false, then true after a block. At Stop, `hooklib.transcript_last_assistant_text(transcript_path)` is the step's text and `transcript_current_turn(...).prompt` is the `-p` prompt. After a tool step, `transcript_tool_calls_since`, its `<counter>.offset` seeded at 0, counts it. |
| AC-1.5 | example | A SessionStart recorder that exits 2: its `hook_response` comes before `system/init`, and the result is success. |
| AC-1.6 | example | A blocked call's `tool_result` content is the recorder's stderr, with `is_error` true. A tool input that would create a marker file leaves none. |
| AC-1.7 | example | The Stop always blocks unless stated. A Stop that blocks once: a second Stop record, the next step's event, then success. One `finish` under `--max-turns 1`: one assistant event, then `error_max_turns`, `is_error` true, exit 1; with a Stop that allows: success, exit 0. One `finish` with no limit: `CONTINUATION_CAP` + 1 Stop records, then success; the steps `finish`, `tool`, `finish`: `CONTINUATION_CAP` + 2 (the count resets on the tool call); `finish`, `say`, `finish`: `CONTINUATION_CAP` + 1. The expected counts take the cap from the hooks reference ("eight times in a row", AC-1.7) as a literal of the test, and the fake's `CONTINUATION_CAP` equals it. |
| AC-1.8 | example, AST | Every test of the file runs inside `offline_guard`. The fake imports none of `socket`, `ssl`, `http`, `urllib`, `ftplib`, `smtplib` and `xmlrpc`, and holds no non-docstring string constant naming `credentials` (L's `string_constants`). |
| AC-2.1 | example | The argument set has no script option (AC-1.1). With no `scripts/<S>.json`: exit 2 naming the path, and no record. With an unknown action: exit 2 naming the step. |
| AC-2.2 | example | `finish`: success, `is_error` false, exit 0. |
| AC-2.3 | example | `park`: a `resume_state.md` the test seeded ends with the two lines, a Stop record exists, and the result is success. |
| AC-2.4 | example | `ask`: the file ends with the three lines, and the result is success. |
| AC-2.5 | example | `hang`: once the stream shows the events before the step, a bounded `wait(timeout=…)` raises `TimeoutExpired`. After `terminate`, there is no `result` line and no Stop record. |
| AC-2.6 | example, parametrized over every StopFailure `error` value of the hooks reference | The assistant event's `error` is C. The StopFailure record holds `error` C and the text as `last_assistant_message`. There is no Stop record. The result has `is_error` true, and the exit code is 1. |
| AC-2.7 | example | `stop_hooks: false` with a Stop recorder that always exits 2: no Stop record, SessionStart and PreToolUse records, success, exit 0. |
| AC-3.1 | AST | The conftest's `installed_clone` is a pytest fixture with no `scope` that takes `worker_id`. It calls `refuse_distributed_run(worker_id=worker_id, …)` before its one `with`, whose item calls `installed_clone` on the module loaded under `fleet_installed_clone`, and it yields once inside. No `e2e_*.py` calls `provision` or `installed_clone`. `fake_client` takes `installed_clone`. |
| AC-3.2 | AST, example, live | The fixture's one yield lies inside that `with`. `test/test_installed_clone.py`'s stub-`provision` test shows a raising body reaching the exit (UB-4). Live: `provision`'s `finally`. |
| AC-4.1 | example | No path under `test/e2e/` matches `test_*.py` or `*_test.py`, and UB-1's collection passes. |
| AC-4.2 | example | Under `E2E_GROUP_ARGUMENTS`, the collected (module, test) pairs equal the AST set of `test_*` functions in every `test/e2e/e2e_*.py`. That set is non-empty and holds nothing from `verify_deployed_runner.py`. A stub check: the conftest's `pytest_cmdline_main` carries `tryfirst` and turns a stub config's `numprocesses` of 4 into 0; its place before xdist's rests on D8's registration order. AC-3.1's refusal holds. |
| AC-4.3 | example | `test/e2e/verify_deployed_runner.py -o addopts=` collects one test of that module, its ids the entry names of `config/aws_accounts.json` (read with `json`). The code block of `docs/aws-runner.md` "Verify" holds that command. |
| AC-4.4 | AST | L's `skipping_outcomes` finds nothing in any `.py` under `test/e2e/`. `collection_hooks` finds only the conftest's `pytest_cmdline_main`. The scenario's and the verifier's test functions hold no `return`. The ini is pinned. |
| AC-4.5 | example | The two named tests carry AC-4.2's and AC-4.3's oracles and the unchanged ini pin. These are set equalities, so an extra or a missing test fails them. |
| AC-5.1 | example | Through L's reader, the job `e2e`: `runs-on: ubuntu-latest`, no `needs` and no `permissions` key, and neither the job nor a step has `continue-on-error`; every checkout has `persist-credentials` false; one `pip install -e ".[dev]"`; one step per writer, whose `env` is exactly its secret expression; the only other command, last, is `python scripts/run_checks.py --group e2e`; no step uses `configure-aws-credentials` or names an `AWS_` variable. |
| AC-5.2 | example | `report`: `needs` holds exactly the five jobs and `if` is `always()`. Before `cat verdict.txt`, the verdict records `needs.e2e.result` and sets a failing status unless it is `success`. No later `status=` overwrites it, and the script ends with `exit "$status"`. |
| AC-5.3 | example | AC-5.1's and AC-5.2's oracles, in `test/test_e2e_layout.py`. |
| AC-5.4 | example | `needs` equals the five jobs. `secret_step_problems` finds nothing for either secret. Each check gives a problem on its altered copy. |
| UB-1 | example | `test_the_default_configuration_collects_no_e2e_test` passes. The conftest loads by path under X1's AC-1.3 guard (`issue-99` design, Correctness Properties): connections, process starts and credential opens are refused. |
| UB-2 | example, record check | The tests `test_the_forge_job_runs_beside_verify`, `test/test_release_workflow.py`, `test/test_framework_install_ci_job.py` and `test/test_client_contract_layout.py` pass unchanged. The diff of `ci.yml` touches only the header comment, the `e2e` job, and the report's `needs`, `if:` comment and verdict lines; `client-contract.yml` is not in the diff. |
| UB-3 | example | `test/cdk/test_boundaries.py` `test_every_ci_job_runs_on_ubuntu_latest` passes unchanged. |
| UB-4 | example, record check | `test/test_installed_clone.py` passes; the diff lists neither `installed_clone.py` nor `ephemeral.py`. |
| UB-5 | example, record check | `test/test_toolchain_integrity.py` passes; `git diff --name-only origin/main` lists nothing under `src/` and no file of `config/toolchain.json` `files`. |
| UB-6 | example, AST | AC-5.4's secret oracle and AC-5.1's command list hold. No module under `test/e2e/` holds a non-docstring string constant naming `credentials` (L's `string_constants`). |

## Security Considerations

- **Secrets.** Each forge test secret reaches one step of the `e2e` job, its credential writer, and one step of its own
  forge job. The checkout keeps no token, the workflow still has only `contents: read`, and no AWS credential is
  configured. Fork pull requests receive no secrets, so the writer fails the job, as it does in `forge`.
- **The clone's token.** `provision` writes the test token into the clone's `credentials/github-pat.txt`, excluded
  through `.git/info/exclude`. The fake never reads it and never executes a tool input (AC-1.6), so no scripted command
  can send it anywhere. The fake runs only the clone's installed hooks and those of the scenario's `--settings`.
- **Files.** Session ids are canonical UUIDs (D1), so script and transcript paths stay inside the client directory,
  under the workspace that teardown removes. A failure message carries the stream, the fake's stderr and decision-log
  lines. The framework's gates print no credential, and the write scripts log only the path they wrote.
- **Code under test with a token.** A same-repository pull request runs its own scenarios with the test token, as the
  `forge` job already does. The token reaches only `bestehorn-sff-test`.

## Operability

- **Local runs.** `python scripts/run_checks.py --group e2e` needs `credentials/github-sff-testing-pat.txt`
  (`docs/forge-suite.md`). Without it, each scenario fails with `provision`'s `ForgeSetupError` naming the file.
- **The deployed runner.** After `python -m cdk.deploy deploy`, run D10's command (`docs/aws-runner.md` "Verify").
- **A red scenario.** D9's one assertion lists every missing signal, a timed-out fake included; the fake's refusals
  exit 2 naming their subject; a distributed run is refused by name.
- **Leftovers.** A repository that a killed run left behind is deleted by a later run's `sweep_leftovers`.
- **A new scenario** is an `e2e_*.py` module whose test functions take `installed_clone` and `fake_client`. The group
  and AC-4.2's AST set pick it up with no other edit.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 to AC-1.8 | `fake_claude.py` D1 to D6 | `test/test_fake_claude.py` |
| AC-2.1 to AC-2.7 | `fake_claude.py` D2, D3, D7 | `test/test_fake_claude.py` |
| AC-3.1, AC-3.2 | `conftest.py` `installed_clone`, `fake_client` | `test/test_e2e_layout.py`; `test/test_installed_clone.py`; the scenario |
| AC-4.1 to AC-4.5 | `conftest.py` `pytest_cmdline_main`, the verifier's rename, `docs/aws-runner.md` | `test/test_e2e_layout.py` |
| AC-5.1 to AC-5.3 | `ci.yml` job `e2e`, `report` | `test/test_e2e_layout.py` |
| AC-5.4 | L, the GitLab layout test | the rewritten tests |
| E2E | `e2e_session_hooks.py` | the `e2e` job |
| UB-1 to UB-6 | unchanged files, guards | per Correctness Properties |

## Files

- New: `test/e2e/fake_claude.py`, `test/e2e/e2e_session_hooks.py`, `test/test_fake_claude.py`.
- Moved: `test/e2e/e2e_runner_deployed.py` to `test/e2e/verify_deployed_runner.py` (docstring only).
- Changed: `test/e2e/conftest.py`, `test/test_e2e_layout.py`, `test/test_forge_suite_layout.py`,
  `test/test_forge_gitlab_layout.py`, `.github/workflows/ci.yml`, `docs/aws-runner.md`, `docs/forLLMConsumption.md`,
  `docs/forge-suite.md`.
- Unchanged: `test/e2e/pytest.ini`, everything under `src/`, `test/fleet_support/installed_clone.py`,
  `test/forge/ephemeral.py`, `.github/workflows/client-contract.yml`, every toolchain file.

## Residuals

- The residuals of `requirements.md` stand.
- Not modelled: matchers of events other than PreToolUse, the `shell` field, the PowerShell fallback, plugin path
  placeholders, a hook's JSON decision output, parallel hook runs, Stop's missing-script rule, the user and local
  settings sources, the client's positional prompt (D1), and the `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` override of the
  Stop cap (hooks reference "Stop"). A regex matcher runs on Python's `re`. The fake sends
  empty `background_tasks` and `session_crons`; the element shapes of the hooks reference's Stop example are not
  modelled. A `say` step is a turn of its own, where the client's text before a tool call shares that call's turn
  (agent-loop "Turns and messages").
- The `e2e` job sets no `timeout-minutes`, as no other `ci.yml` job does; a later `hang` scenario needs its own bound.
- `actions/checkout@v4` and `actions/setup-python@v5` run on Node 20 in every `ci.yml` job, unchanged here, as the open
  `docs/findings-ledger.md` rows on these pins record (`ci.yml action pins`, #168, #173); no new row.
