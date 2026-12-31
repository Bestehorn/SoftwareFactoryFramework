# Requirements — issue #103: the fleet end-to-end harness (plan key F6)

Tier M, a feature. The scope is the fake client `test/e2e/fake_claude.py` and its default-suite tests, the e2e suite's
`test/e2e/pytest.ini`, `conftest.py` and first scenario, the place and documented command of the deployed-runner
verifier, a new e2e job and the `report` job of `.github/workflows/ci.yml`, and the layout tests that pin today's shape
(AC-4.5, AC-5.4). The decisions are in `decisions/decision-log.md`.

## User Prompts

The ask is issue #103's body and acceptance criteria (`prompt.md`). The operator's prompt on it (verbatim,
`prompts.md`):

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

The session prompt was `/auto-work`, which picked #103 from the open backlog with no interview (`qa_log.md`).

## Introduction

Every keeper issue adds its end-to-end scenario to one harness (`.claude/rules/always-test-e2e.md`; design note §5 item
8; plan §5 F6). This change builds it: a standard-library fake `claude` that takes a fleet leg's arguments, writes
stream-json, runs the installed project's real registered hooks and follows a per-test script; scenarios that run it in
X1's installed clone on an `sff-test-*` repository made and deleted per scenario; and a CI job that runs them.

## Glossary

- **Design note** — `docs/reports/fleet-keeper-design-2026-12-04.md`; **plan** —
  `docs/reports/fleet-implementation-plan-2026-12-20.md`; **research** — this spec's
  `research/codebase-integration.md` and `research/claude-headless-cli.md`.
- **Fake client** (the fake) — `test/e2e/fake_claude.py`, started where a leg starts `claude`.
- **Script** — the per-test description of how the fake's session goes (Requirement 2).
- **Scenario** — a test function of a `test/e2e/e2e_*.py` module that starts the fake.
- **Installed clone** — the clone `test/fleet_support/installed_clone.py` `installed_clone` yields; its **run
  directory** is `InstalledClone.run_dir`, its **hook decision log** the `.hook-decisions/` files
  `InstalledClone.decision_lines` reads.
- **Registered hooks** — the `hooks` block of the installed clone's `.claude/settings.json`, as
  `hooks.py registration` printed it.
- **Default collection** — pytest run with `pyproject.toml` `[tool.pytest.ini_options]`.
- **E2e group** — `python scripts/run_checks.py --group e2e`, whose `e2e_argv` runs `scripts/run_tests.py` on
  `test/e2e` with `-o addopts=`.
- **E2e job** — the job this change adds to `.github/workflows/ci.yml`.
- **Deployed-runner verifier** — `test/e2e/e2e_runner_deployed.py`, the check of the AWS runner (`docs/aws-runner.md`
  "Verify").

## Requirements

### Requirement 1 — the fake takes a leg's arguments and runs the real hooks (issue AC-1)

As the author of a keeper scenario (K1 #107 onwards), I want a stand-in for `claude` that a leg launches unchanged and
that runs the installed hooks as the client does, so that a scenario exercises the real hooks with no model and no
client account.

- **AC-1.1** THE fake SHALL import the standard library only and accept every argument list
  `test/client_contract/session_builder.py` `arguments` builds: `-p <prompt>`, `--output-format stream-json`,
  `--verbose`, `--settings <file>`, `--max-turns <n>`, one of `--session-id <uuid>` or `--resume <uuid>`, and
  `--include-hook-events` (`HOOK_EVENTS_FLAG`). IF it is given an argument outside that set, THEN it SHALL exit
  non-zero naming the argument, before any hook runs.
- **AC-1.2** THE fake SHALL write to stdout one JSON object per line, as stream-json events of the documented kinds and
  keys (research "stream-json"): first, with or without `--include-hook-events`, a `hook_started` and a `hook_response`
  event for each SessionStart entry, then `system`/`init`, the flag adding the other events' hook events
  (cli-reference `--include-hook-events`); `assistant` events for scripted messages and tool calls, `user` events for
  tool results; one `result` event last, except under AC-2.5 and when the fake refuses with exit 2; the session's id as
  every event's `session_id`.
- **AC-1.3** WHEN the fake reaches a hook event, THE fake SHALL run every entry the registered hooks and the
  `--settings` file register for it (for PreToolUse, those whose `matcher` matches the tool's name), with its `command`
  and `args` as written, from the installed clone, with `CLAUDE_PROJECT_DIR` naming the clone, the payload on stdin,
  within the entry's `timeout` (research "Hooks").
- **AC-1.4** THE fake SHALL give every hook payload the documented common fields `session_id`, `transcript_path` (a
  transcript the fake writes for the session), `cwd` and `hook_event_name`, and its event's own fields: SessionStart
  `source` (`startup` under `--session-id`, `resume` under `--resume`); PreToolUse `tool_name`, `tool_input`,
  `tool_use_id`; Stop `stop_hook_active`, `last_assistant_message`, `background_tasks`, `session_crons`; StopFailure
  `error`, `last_assistant_message` (research "Hooks"; code.claude.com/docs/en/hooks "StopFailure").
- **AC-1.5** WHEN the session starts, THE fake SHALL run the SessionStart hooks before it writes `system`/`init`, and
  SHALL go on whatever they exit (SessionStart cannot block).
- **AC-1.6** WHEN the fake makes a scripted tool call, THE fake SHALL run the PreToolUse hooks for it and SHALL never
  execute the tool's input (plan, tiers-and-repository-facts #21); IF a PreToolUse hook exits 2, THEN the stream SHALL
  carry its stderr reason as the call's result.
- **AC-1.7** WHEN the script ends a turn, THE fake SHALL run the Stop hooks; IF one exits 2, THEN the fake SHALL
  continue the session instead of ending it, unless Stop hooks have already continued it `CONTINUATION_CAP` times in a
  row since the last tool call, `CONTINUATION_CAP` being the client's default cap ("after stop hooks have continued the
  turn eight times in a row", code.claude.com/docs/en/hooks "Stop"), when it SHALL end the turn as if no hook blocked;
  IF the session needs an assistant event beyond `--max-turns` of them, THEN the fake SHALL write a `result` event with
  `is_error` true and exit non-zero.
- **AC-1.8** Default-collection tests SHALL check the fake's argument handling (AC-1.1), its stream (AC-1.2) and its
  carrying out of each script action (Requirement 2), with no network call, forge call or credential read.

### Requirement 2 — the per-test script (issue AC-2)

As a scenario author, I want to say how the fake's session goes, so that each path a keeper meets is one scenario.

- **AC-2.1** THE fake SHALL take its script from the scenario that starts it, never from an argument outside AC-1.1's
  set, and SHALL carry out the actions AC-2.2 to AC-2.7 name.
- **AC-2.2** WHEN the script says finish, THE fake SHALL end the turn (AC-1.7) and, once no Stop hook blocks, write a
  `result` event with `is_error` false and exit 0.
- **AC-2.3** WHEN the script says park on an event E, E a single-line `PARKED_ON` value of design note §3 ("A leg
  parks and resumes", and `drain` of "Stopping a leg"), THE fake SHALL append `Phase: PARKED` and `PARKED_ON: E` to the
  run directory's `resume_state.md`, then end the turn as AC-2.2 does.
- **AC-2.4** WHEN the script says ask a question Q, THE fake SHALL append `AWAITING_USER: Q` to the run directory's
  `resume_state.md` and park on `answer` (AC-2.3), as design note §3 "A worker needs an answer" records a question.
- **AC-2.5** WHEN the script says hang, THE fake SHALL write no `result` event and SHALL not exit until a signal ends
  it.
- **AC-2.6** WHEN the script says exit with API-error category C, C one of the StopFailure `error` values
  (code.claude.com/docs/en/hooks "StopFailure"), THE fake SHALL write an `assistant` event whose `error` is C, run the
  StopFailure hooks instead of the Stop hooks (ibid. "Stop": "API errors fire StopFailure instead of Stop") with `error`
  C and the error text as `last_assistant_message`, write a `result` event with `is_error` true, and exit non-zero.
- **AC-2.7** WHEN the script runs with its Stop gate disabled, THE fake SHALL end the session without a Stop gate able
  to block it, its SessionStart and PreToolUse hooks running as Requirement 1 states.

### Requirement 3 — one repository per scenario (issue AC-3)

As a scenario author, I want each scenario on its own repository, so that no scenario sees another's state and none is
left behind.

- **AC-3.1** THE e2e suite's fixture in `test/e2e/conftest.py` SHALL give each scenario its own installed clone from
  `installed_clone`, on its own ephemeral `sff-test-*` repository made through `test/forge/ephemeral.py` `provision`,
  never one shared between scenarios.
- **AC-3.2** WHEN a scenario ends, passing, failing or raising, THE fixture SHALL delete that scenario's repository and
  remove its workspace (`provision`'s teardown).

### Requirement 4 — the e2e group runs the scenarios; the default run does not (issue AC-4)

As a maintainer, I want the scenarios collected only by the e2e group, so that the default run needs no forge and the
AWS check runs only where an AWS profile is.

- **AC-4.1** WHEN pytest collects with `-c pyproject.toml`, THE default collection SHALL collect no scenario, and no
  file under `test/e2e/` SHALL be named `test_*.py` or `*_test.py`.
- **AC-4.2** WHEN the e2e group runs, it SHALL collect every scenario of every `test/e2e/e2e_*.py` and no test of the
  deployed-runner verifier, and SHALL run the scenarios one at a time whatever the host's core count.
- **AC-4.3** THE deployed-runner verifier SHALL stay runnable by the operator with one local command that
  `docs/aws-runner.md` "Verify" names, collecting its test once per entry of `config/aws_accounts.json`.
- **AC-4.4** No file SHALL skip, xfail, deselect or ignore a scenario or the verifier's test, or guard either so that it
  passes without checking.
- **AC-4.5** `test/test_e2e_layout.py` `test_the_e2e_group_collects_one_test_per_entry` SHALL assert AC-4.2's
  collection and AC-4.3's collection of the verifier, and `test_the_e2e_configuration_holds_only_its_python_files`
  SHALL pin the e2e suite's `pytest.ini` as this change leaves it; the first SHALL still fail on a missing scenario or
  on a test its suite should not collect.

### Requirement 5 — the e2e CI job (issue AC-5)

As the operator, I want CI to run the e2e group on every run of `ci.yml`, so that a change that breaks a scenario
cannot pass CI.

- **AC-5.1** `.github/workflows/ci.yml` SHALL hold an e2e job on `ubuntu-latest` whose checkout keeps no token
  (`persist-credentials: false`), which installs `.[dev]`, writes the GitHub test credential with
  `python test/forge/write_credential.py` from `SFF_TEST_TOKEN` and the GitLab one with
  `python test/forge_gitlab/write_credential.py` from `SFF_GITLAB_TEST_TOKEN`, each secret reaching only its
  credential step, configures no AWS credential, and runs `python scripts/run_checks.py --group e2e` as its one check
  command.
- **AC-5.2** THE `report` job SHALL need the e2e job beside `verify`, `forge`, `forge-gitlab` and `installer-e2e`, keep
  `if: always()`, add the e2e job's result to the verdict, and fail unless that result is `success`.
- **AC-5.3** A default-collection test SHALL assert AC-5.1 and AC-5.2 on the workflow file.
- **AC-5.4** `test/test_forge_suite_layout.py` `test_the_report_judges_the_forge_job` SHALL require AC-5.2's `needs`;
  `test_the_secret_reaches_one_step` and `test/test_forge_gitlab_layout.py` `test_the_gitlab_secret_reaches_one_step`
  SHALL require their secret to reach only the steps that write a credential with it, the `forge` (`forge-gitlab`)
  job's and the e2e job's; each SHALL still fail on a job the report does not judge or a secret reaching a step that
  writes no credential.

## Unchanged behaviour

- **UB-1** THE default collection SHALL CONTINUE TO collect no test under `test/e2e/` and no test of the deployed-runner
  verifier, with no collection error, and to import the e2e suite's `conftest.py` with no network call, credential read
  or process start (the collection: `test/test_e2e_layout.py` `test_the_default_configuration_collects_no_e2e_test`;
  the import: the conftest's load by path under `test/test_client_contract_layout.py` `offline_guard` and
  `_no_process_start`).
- **UB-2** The jobs `verify`, `forge`, `forge-gitlab` and `installer-e2e` of `.github/workflows/ci.yml`, the workflow
  `.github/workflows/client-contract.yml`, and `ci.yml`'s triggers, `permissions:` and `concurrency:` SHALL CONTINUE TO
  be as they are (`test/test_forge_suite_layout.py` `EXPECTED_TRIGGERS`, `test/test_release_workflow.py`,
  `test/test_framework_install_ci_job.py`).
- **UB-3** Every job of `ci.yml` but the `installer-e2e` matrix SHALL CONTINUE TO run on `ubuntu-latest`, the e2e job
  included (`test/cdk/test_boundaries.py` `test_every_ci_job_runs_on_ubuntu_latest`).
- **UB-4** `test/fleet_support/installed_clone.py` and `test/forge/ephemeral.py` SHALL CONTINUE TO behave as they do for
  their callers; the e2e suite reuses them as they are (`test/test_installed_clone.py`; the forge suite).
- **UB-5** No file under `src/` and no file of `config/toolchain.json` `files` SHALL change:
  `src/payload/scripts/run_checks.py` `e2e_argv`, `E2E_DIR` and `ON_REQUEST_GROUPS` stay as they are, and the e2e job
  runs the installed `scripts/run_checks.py` (`test/test_toolchain_integrity.py`).
- **UB-6** No step of the e2e job and no scenario SHALL print a secret value or a credential file's content.

## Out of scope

The keeper itself and its scenarios (K1 #107 onwards add their own); X1's fixture itself (#99, closed, reused as is);
GitLab scenarios (the GitLab credential is only written); aligning the fake
with X1's schema fixtures (plan §5 K2, #110); a fake `kiro-cli` (plan §5 KR3) and a fake `codex` (plan §5 CX3).

## End-to-end check

E2E: the harness is the end-to-end check. Its first scenario, a `test/e2e/e2e_*.py` module, starts the fake in an
installed clone and asserts from the clone's run directory and hook decision log that the real SessionStart and Stop
hooks ran; the e2e job of `.github/workflows/ci.yml` runs it through `python scripts/run_checks.py --group e2e`, and
`report` judges that job (AC-5.2).

## Residuals

- Research "Not found": how a blocked Stop meets `--max-turns` and the block cap in `-p`, the exit code of a run ending
  `is_error: true` with subtype `success`, and whether stream-json needs `--verbose`; the fake's behaviour there is
  unverified against the real client until a client-contract scenario judges it.
- Design note §3's question path also posts the question on the issue and adds `needs-answer`; X1's clone installs no
  wrapper, so AC-2.4 covers the run's state only.
