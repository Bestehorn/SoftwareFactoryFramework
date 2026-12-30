# Requirements — issue #99: the client-contract suite (plan key X1)

Tier: M. Kind: FEATURE. Scope: a new live suite `test/client_contract/` (its `pytest.ini`, `conftest.py`,
`contract_*.py` scenarios and schema fixtures), the shared fixture `test/fleet_support/installed_clone.py`, default-suite
tests of their offline parts and of the workflow, a new `.github/workflows/client-contract.yml`, the toolchain row of
`.claude/rules/project-specific.md`, dated results in `docs/reports/fleet-keeper-design-2026-12-04.md` §6, and the
records on #89 and on the filed issues a verdict changes. Decisions: `decisions/decision-log.md`.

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

## Introduction

The fleet's Claude runtime rests on headless Claude Code behaviour the design note lists as experiments (§2 "Hook
check", §6). This change turns them into tests that drive a real `claude -p` on Amazon Bedrock, run by CI on the
CodeBuild runner of plan §11 (`docs/aws-runner.md`). A refuted assumption amends the plan, and its test is rewritten to
assert the amendment.

## Glossary

- **Design note** — `docs/reports/fleet-keeper-design-2026-12-04.md`; **plan** —
  `docs/reports/fleet-implementation-plan-2026-12-20.md`.
- **Scenario** — a test function of a `test/client_contract/contract_*.py` module that runs a real `claude -p`.
- **Installed clone** — the clone `test/fleet_support/installed_clone.py` hands a scenario.
- **Run directory** — `.claude/agent-state/issue-work-orchestrator/runs/<S[:8]>/` in the installed clone, for the
  session id `S`; **hook decision log** — `.hook-decisions/` beside `runs/`, written by `hooklib.decision_log`.
- **Settings file** — the file every scenario passes with `--settings`.
- **Verdict line** — the log line of AC-4.1.
- **Quota tokens** — the sum design note §4 "Accounting" defines over a run's token counts.
- **Default collection** — pytest run with `pyproject.toml` `[tool.pytest.ini_options]`; **suite path** — pytest run
  on `test/client_contract/` with its own `pytest.ini`.
- **The job** — the one job of `.github/workflows/client-contract.yml`.

## Requirements

### Requirement 1 — the live suite stays out of the default run

As a maintainer, I want the live suite collected only by its own configuration, so that the default run never needs a
network, a token or AWS.

- **AC-1.1** `test/client_contract/pytest.ini` SHALL hold the keys and values of `test/forge/pytest.ini`
  (`test/test_forge_suite_layout.py` `EXPECTED_FORGE_CONFIGURATION`) but `python_files = contract_*.py`; no file under
  `test/client_contract/` or `test/fleet_support/` SHALL be named `test_*.py` or `*_test.py`.
- **AC-1.2** WHEN pytest collects with `-c pyproject.toml`, THE default collection SHALL collect no test under
  `test/client_contract/`; WHEN it collects the suite path, it SHALL collect every scenario of every `contract_*.py`.
- **AC-1.3** THE suite's `conftest.py` SHALL be importable by the default collection with no network call, credential
  read or process start, and no module under `test/client_contract/` SHALL skip, xfail, deselect or ignore a test.

### Requirement 2 — one fixture installs the framework into a clone per scenario (issue AC-4)

As the author of a contract scenario or of F6 #103's e2e scenarios, I want one fixture for the installed clone, so that
every scenario starts from the same installed state and leaves no repository behind.

- **AC-2.1** THE fixture `test/fleet_support/installed_clone.py` SHALL give each scenario a clone of its own ephemeral
  `sff-test-*` repository made through `test/forge/ephemeral.py` `provision`, never one shared between scenarios.
- **AC-2.2** WHEN the fixture installs the framework, THE clone's `.claude/hooks/` SHALL hold, byte for byte, the files
  of `src/hooks/` that `src/payload/scripts/framework_installer/layout.json` maps to `.claude/hooks/`, and the clone's
  `.claude/settings.json` SHALL hold under `hooks` the block that `hooks.py registration` prints when run from the
  clone's `.claude/hooks/`, every other key of that file kept.
- **AC-2.3** WHEN a scenario ends, passing, failing or raising, THE fixture SHALL delete that scenario's repository and
  remove its workspace (`provision`'s teardown).
- **AC-2.4** A default-collection test SHALL check AC-2.2 against a local directory, with no forge call.

### Requirement 3 — contract sessions are launched as keeper legs (DL-002)

As the author of K2 #110, I want every contract session started with a leg's arguments, so that a verdict holds for the
leg the keeper will launch.

- **AC-3.1** THE argument-list builder SHALL start every scenario's session as `claude -p` with `--output-format
  stream-json`, `--verbose`, `--settings <settings file>`, `--max-turns <n>` and exactly one of `--session-id S` or
  `--resume S` (design note §2, row "Leg"), and SHALL never pass `--bare`, `--permission-mode` or
  `--dangerously-skip-permissions`.
- **AC-3.2** A default-collection test SHALL assert AC-3.1 over every scenario's argument list, and that no module under
  `test/client_contract/` starts `claude` other than through the builder.
- **AC-3.3** THE settings file's `env` block SHALL hold `CLAUDE_CODE_USE_BEDROCK=1`, `AWS_REGION` = the region of the
  `dev` entry of `config/aws_accounts.json`, `DISABLE_AUTOUPDATER=1` and `DISABLE_UPDATES=1`
  (code.claude.com/docs/en/env-vars), and `ANTHROPIC_DEFAULT_OPUS_MODEL=eu.anthropic.claude-opus-5-5` and
  `ANTHROPIC_DEFAULT_SONNET_MODEL=eu.anthropic.claude-sonnet-5-5` (plan §11 "The account" step 2;
  code.claude.com/docs/en/amazon-bedrock "Pin model versions").
- **AC-3.4** THE scenario SHALL judge each session by its stream's `result` event (`is_error`, `subtype`), never by the
  exit code alone.

### Requirement 4 — every verdict is a line in the job log

As the operator, I want each verdict printed by the CI run, so that verdicts are read from the run, never from a person.

- **AC-4.1** WHEN a scenario has judged an assumption, THE scenario SHALL log, before it asserts, one verdict line with a
  fixed prefix, the assumption's id (`§2 Hook check` or a design note §6 item), `proven` or `refuted`, the observed
  values, and the `claude_code_version` of the session's `system/init` event.
- **AC-4.2** THE verdict SHALL judge the design note's assumption, not the scenario's current assertion, so that a
  rewritten scenario (AC-9.1) still logs `refuted` for it.

### Requirement 5 — a blocking Stop gate and a resumed session (issue AC-1)

As the author of H1 #104, V1 #121 and V2 #130, I want to know whether a blocking Stop gate holds a headless turn and
whether a resumed session keeps its run, so that parking and resuming rest on observed behaviour.

- **AC-5.1** WHEN a scenario's session is a registered run whose `resume_state.md` records `MODE: SINGLE_ISSUE_<n>` and
  a claimed `CURRENT_ISSUE`, and `gate_issue_loop` blocks its Stop and logs `BLOCK` in the hook decision log, THE
  scenario SHALL assert that the turn continued after the block (design note §6.1).
- **AC-5.2** WHEN a session started with `--session-id S` is resumed with `--resume S`, THE scenario SHALL assert that
  every hook payload of both runs carries `session_id` S (design note §6.2).
- **AC-5.3** WHEN that resumed run ends, THE scenario SHALL assert that the run directory's `resume_state.md` holds
  exactly one ``Seeded by `session-register` at <stamp> (SessionStart, source: <source>).`` header, the one the first
  run wrote (`src/hooks/gate_session_register.py`).
- **AC-5.4** WHEN the resumed run passes `--settings` again with a value the first run's file lacks, THE scenario SHALL
  assert that the value is in effect in the resumed run.

### Requirement 6 — hook liveness and the committed shapes (issue AC-2)

As the author of K2 #110 and F6 #103, I want the signals that prove the hooks ran and the shapes of the stream and hook
payloads committed, so that the keeper's hook check and the fake client follow the real one.

- **AC-6.1** WHEN a session starts without `--bare`, THE scenario SHALL log a verdict line per hook-liveness signal and
  assert that each appears: SessionStart `hook_started` and `hook_response` events before the `system/init` event
  (design note §2 "Hook check"), the new run directory, and session-register's `SEEDED run=<S[:8]>` line in the hook
  decision log (design note §8, item 3 of "What the framework needs").
- **AC-6.2** THE suite SHALL commit under `test/client_contract/` schema fixtures of the shape of every stream event kind
  (by `type` and `subtype`) and every hook payload kind (by `hook_event_name`) its scenarios observe: key names and
  JSON value types, never a value from a session and never a transcript.
- **AC-6.3** WHEN a scenario observes an event or payload of a kind a fixture records, THE scenario SHALL fail naming
  each key the fixture marks required that the observation lacks, and each recorded key it carries with another type.
- **AC-6.4** A default-collection test SHALL assert AC-6.2's content rule over every fixture file, and test AC-6.3's
  shape extraction and comparison on synthetic events.

### Requirement 7 — spend, cache and credential signals on Amazon Bedrock (issue AC-3)

As the author of CAP #127, G2 #108 and the keeper's pause path, I want the cost, token and failure signals of a Bedrock
session pinned, so that the spending caps, parking and pausing read what the client reports.

- **AC-7.1** WHEN a session on Amazon Bedrock completes, THE scenario SHALL assert that its `result` event carries a
  numeric `total_cost_usd` and a `usage` object with the token counts design note §4 "Accounting" sums.
- **AC-7.2** WHEN that session is resumed with `--resume S` and the resumed run completes, THE scenario SHALL assert that
  the resumed run's `total_cost_usd` includes the first run's spend (design note §4 "Accounting").
- **AC-7.3** WHEN one session is resumed cold after a wait and another session holds the same wait inside its turn, THE
  scenario SHALL log both sessions' quota tokens for the work after the wait and assert that the cold resume's do not
  exceed the held session's (the condition G2 #108 states).
- **AC-7.4** WHEN a session's settings file removes every AWS credential source for that session only (each variable
  whose name starts with `AWS_CONTAINER_` set empty, `AWS_EC2_METADATA_DISABLED` true, `AWS_CONFIG_FILE` and
  `AWS_SHARED_CREDENTIALS_FILE` naming empty files in the scenario's directory: plan §11 "The job"), THE scenario SHALL
  first assert that the session failed (`is_error` true), then log the error category the stream reports and assert
  that it is `authentication_failed` or `cloud_credential_error` (design note §3 "API errors and outages").

### Requirement 8 — the client-contract CI job

As the operator, I want the suite run by CI while Decision 10 floats the client version, so that a client release that
breaks an assumption is caught with no stored key and no person.

- **AC-8.1** `.github/workflows/client-contract.yml` SHALL be named `client-contract` and carry no `run-name:` (the
  webhook's `WORKFLOW_NAME` filter, `cdk/settings.py` `FILTER_GROUP`).
- **AC-8.2** THE workflow SHALL trigger on `pull_request` restricted by `paths` to `test/client_contract/**`,
  `test/fleet_support/**` and its own file, and on one weekly `schedule` entry, and on nothing else.
- **AC-8.3** THE workflow SHALL hold one job, whose `runs-on` is `cdk/settings.py` `label_prefix(env="dev")` followed by
  `-${{ github.run_id }}-${{ github.run_attempt }}`, whose `timeout-minutes` is below `cdk/settings.py`
  `BUILD_TIMEOUT_MINUTES`, and whose `if:` skips a pull request whose head repository is not this repository.
- **AC-8.4** THE workflow SHALL declare `permissions: contents: read` and nothing else; no step SHALL restore a cache
  (`actions/cache` or a `cache:` input) or configure AWS credentials; the only secret it names SHALL be `SFF_TEST_TOKEN`,
  reaching only the step that runs `python test/forge/write_credential.py`, as the `forge` job of
  `.github/workflows/ci.yml` does; and the file that step writes SHALL be readable by the user that runs the suite.
- **AC-8.5** THE job SHALL install the current Claude Code release with no version named and log its version before
  any scenario runs.
- **AC-8.6** WHEN the job starts, a probe step SHALL fail it before the suite runs unless the job's AWS caller identity
  is an assumed-role session of `cdk/settings.py` `role_name(env="dev")` and one `claude -p` call with the settings file
  and `--max-turns 1` returns a `result` event with `is_error` false (plan §11 "The job").
- **AC-8.7** THE job SHALL run the suite path through `python scripts/run_tests.py` and fail when any scenario fails.
- **AC-8.8** A default-collection test SHALL assert AC-8.1 to AC-8.5 on the workflow file.

### Requirement 9 — a refuted assumption amends the plan (issue AC-5, work item 4)

As the plan's owner, I want every verdict on the record and every issue it changes revised before that issue starts,
so that no fleet issue is built on a refuted assumption.

- **AC-9.1** IF a verdict line reports `refuted`, THEN, before #99 closes, the verdict SHALL be recorded in this spec's
  decision log, in design note §6 and on #89, and the scenario SHALL be rewritten to assert what the amended plan relies
  on and keep running in the job (AC-1.2, AC-1.3).
- **AC-9.2** WHEN the job's first green run on this change has ended, design note §6 SHALL gain a dated results entry
  per assumption the suite judges (§2 "Hook check", §6.1, §6.2, §6.5's token half, §6.7's cost, usage and broken
  profile) with its verdict, the client version and the run id, and #89 SHALL gain one comment listing those verdicts.
- **AC-9.3** IF a verdict changes an assumption a filed issue states (H1 #104: §6.1; G2 #108: the cold resume; K2 #110:
  the hook-liveness signals and shapes; CAP #127: `total_cost_usd` on Bedrock; the placement of V1 #121 and V2 #130:
  §6.1), THEN that issue's body SHALL be revised through the wrapper while it is unclaimed and before #99 closes, and the
  #89 comment SHALL name each revision.
- **AC-9.4** IF §6.1 is refuted, THEN V1 #121 and V2 #130 SHALL move into M1 (wave 3): S1 #125 SHALL gain a blocked-by
  edge on V2 #130, and V1's blocked-by edges on X3 #119 and K7 #118 and V2's on S1 #125 SHALL be removed.

### Requirement 10 — the toolchain row matches the manifest (work item 3)

As a maintainer, I want `project-specific.md` to say what `config/toolchain.json` says about workflows, so that adding
a workflow is not mistaken for a toolchain edit.

- **AC-10.1** `.claude/rules/project-specific.md` SHALL name `.github/workflows/` as this repository's own, not as
  toolchain, wherever it names it (its table and rule 1), as `config/toolchain.json` `not_installed["templates/ci/*"]`
  does.

E2E: the suite itself: real `claude -p` sessions on Amazon Bedrock against ephemeral `sff-test-*` repositories, run by
the `client-contract` job (`.github/workflows/client-contract.yml`) on pull requests touching the suite and weekly.

## Unchanged behaviour

- **UB-1** Shipped code (`src/hooks/`, `src/payload/`) SHALL CONTINUE TO be standard library only and import nothing
  from `test/`.
- **UB-2** `.github/workflows/ci.yml` SHALL CONTINUE TO hold the same jobs, each on `ubuntu-latest`, with `report`'s
  `needs` unchanged (`test/test_forge_suite_layout.py`, `test/cdk/test_boundaries.py`).
- **UB-3** The default collection SHALL CONTINUE TO need no network, credential or AWS: no test it gains opens a
  connection, reads a credential file or starts `claude`.
- **UB-4** `config/toolchain.json` and every file it lists SHALL CONTINUE TO match the release named in
  `.claude/FRAMEWORK_COMMIT` (`test/test_toolchain_integrity.py`).
- **UB-5** No file under `cdk/` SHALL change: the job uses the runner of PR 189 and PR 202 as deployed.
- **UB-6** The forge suite SHALL CONTINUE TO run as today: `test/forge/pytest.ini` unchanged and
  `test/test_forge_suite_layout.py` passing.

## Out of scope

The runner infrastructure (CDK app, token, webhook: PR 189, PR 202); the runner token's Commit statuses right (an open
operator question on #99); the keeper, its package and its trigger path (K1 adds it), the fleet settings, and other
clients' scenarios (KR1, CX1).

## Residuals

- Plan §11 "Not verified": a scheduled run's sender against `FILTER_GROUP`'s `ACTOR_ACCOUNT_ID`; a weekly run with no
  runner is cancelled past the queue limit, shown by the run and a notice unless the owner gets failed-run notices only.
- Plan §11 step 7's token-expiry reminder ("X1 may record the date"): not in #99's criteria; runner spec Residuals.
- K5 #115 builds on AC-7.4's verdict (plan K5) but is not in #99's revision list; the #89 comment (AC-9.2) records it.
- `actions/checkout@v4` and `actions/setup-python@v5` declare `using: node20`, which GitHub's runners retire; moving
  `ci.yml` and `client-contract.yml` to `checkout@v5` and `setup-python@v6` together is a later change.
- A `permissions.deny` rule for `Read(./credentials/**)` in every session's settings file would keep sessions off the
  clone's test token (design "Secrets"); the frozen criteria hold no such rule.
- The fork-approval policy read `first_time_contributors` on 2026-12-29; plan §11 operator step 4 sets all external
  contributors, an operator setting outside this change (design "Trigger surface").
