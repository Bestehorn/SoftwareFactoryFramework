# Tasks — issue #103: the fleet end-to-end harness (plan key F6)

Tier M. The inputs are `requirements.md` and `design.md`, approved at design iteration 03 (`review/review-latest.md`).
A TEST task writes the rows design § Correctness Properties gives its criteria, in the file § Testing Strategy names;
an IMPL task builds the design sections it names, with the symbols of § Components.

Every wave:

- **Product files only.** No task edits `CLAUDE.md`, `.claude/` outside this spec directory, `.githooks/`, the
  installed `scripts/`, a file `config/toolchain.json` lists, or anything under `src/` (UB-5).
  `.github/workflows/ci.yml` is the project's own file (`config/toolchain.json`, its `templates/ci/*` note); 1.4 edits
  it.
- **Red for the right reason.** Every name a test calls or reads off a loaded module exists from Wave 0 as a stub, so
  a red run fails on an assertion, never on an import, a missing attribute or an unknown keyword. A job, fixture or
  file a test reads as text or AST is asserted present first, as L's `job_named` does. Rows that pin today's
  behaviour, what Wave 0 already gives (a constant's design value, the standard-library imports) or an altered copy's
  problem pass in a valid red run.
- **Captures.** Red: `python scripts/run_tests.py <the wave's TEST files but 2.3's>`. Green: the same files and 1.5's
  guard files; Wave 2's adds `test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py` and
  `test/test_instruction_corpus_budget.py`, which read the map 2.6 edits. Wave 0 has a green run only, of
  `test/test_e2e_layout.py`. The scenario of 2.3 is live: only CI's `e2e` job runs it (F.1), and 2.2's rules judge it
  in the wave runs.
- One commit per wave.

## Wave 0 — stubs

- [x] 0.1 STUB: every name the design adds that a test calls, with a placeholder body. In `test/e2e/fake_claude.py`,
  which imports the standard library only, the `KEY_*` and `ACTION_*` constants, `CONTINUATION_CAP`, `EXIT_USAGE`,
  `SHELL_PROGRAM` and the fake's own decode-errors constant, with their design values; `FakeClientError` taking
  `details=None`, and its three subclasses; `Arguments` (frozen), `HookEntry` and `HookOutcome` as dataclasses with the
  fields D1 and D4 give them, and `Script`, `Step`, `HookRunner` and `Session`; `parse_arguments`, `load_script`,
  `hook_entries`, `matches`, `install` and `write_script`, keyword-only, each returning a placeholder of its declared
  type; `main` writing nothing and returning 0, run as `main(argv=sys.argv[1:])`. In `test/e2e/conftest.py`, its
  `sys.path` line unchanged, `E2E_COMMAND` and `CLIENT_DIRECTORY` with their design values, and
  `pytest_cmdline_main(config)` returning `None`. — Files: `test/e2e/fake_claude.py`, `test/e2e/conftest.py`
  — Validates: UB-1 (`test/test_e2e_layout.py` stays green)

## Wave 1 — the fake's argument list and script; the `e2e` job (D1, D2, D3's validation, D10's `ci.yml` header and `docs/forge-suite.md`, D11, D12)

- [x] 1.1 TEST: `test/test_fake_claude.py` (new): the by-path loads of § Testing Strategy (the fake, then
  `stream_reader.py` and `session_builder.py` in that order, then `hooklib.py`); L (`test/test_forge_suite_layout.py`)
  inside the AC-1.8 body for `string_constants`, as `test/test_framework_install_ci_job.py` `_layout` does; the
  `tmp_path` project with its exec-form `recorder.py`; every test inside `offline_guard` of
  `test/test_client_contract_layout.py`, loaded by path, and the Hypothesis property holding `offline_guard()` in its
  body, as `test/test_payload_shapes.py` does. Rows: AC-1.1's property, refusals and import AST; AC-1.8's; AC-2.1's.
  — Files: `test/test_fake_claude.py` — Validates: AC-1.1, AC-1.8, AC-2.1
- [x] 1.2 TEST: the workflow rows. L: `JOB_E2E_GROUP`, `E2E_GROUP_COMMAND` and `secret_step_problems` (D12), `JOB_E2E`
  kept as `installer-e2e`; `test_the_report_judges_the_forge_job` requiring `sorted(needs)` to equal `verify`,
  `forge`, `forge-gitlab`, `installer-e2e` and `e2e`; `test_the_secret_reaches_one_step` through
  `secret_step_problems` over `forge` and `e2e`, its `forge` checks kept.
  `test/test_forge_gitlab_layout.py`: `test_the_gitlab_secret_reaches_one_step` through L's `secret_step_problems`
  over `forge-gitlab` and `e2e`, its `forge-gitlab` checks kept. Each rewritten check also runs on its altered copy
  (§ Testing Strategy). `test/test_e2e_layout.py`: AC-5.1's and AC-5.2's rows on the `e2e` job and `report`, and
  UB-6's secret and command rows, L loaded by path in each body as `test/test_framework_install_ci_job.py` `_layout`
  does. — Files: `test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py`, `test/test_e2e_layout.py`
  — Validates: AC-5.1, AC-5.2, AC-5.3, AC-5.4, UB-6
- [x] 1.3 IMPL: D1 (`parse_arguments`, `Arguments`, the parser without help or abbreviations whose `error` raises
  `FakeArgumentError`); D2 (`install`, `write_script`, the script read once at start); D3's validation (`Script`,
  `Step`, the ending and single-line rules); the `FakeClientError` family and `main`'s `EXIT_USAGE` exit on it, every
  refusal before any hook runs. — Files: `test/e2e/fake_claude.py` — Validates: AC-1.1, AC-1.8, AC-2.1
- [x] 1.4 IMPL: D11: the `e2e` job after `installer-e2e`, as written there; `report`'s `needs`, its `if:` comment and
  its two verdict lines before `cat verdict.txt`. D10's `ci.yml` header line and its `docs/forge-suite.md` bullet,
  each credential section still holding a sentence `says_only_local_machines_need_it` accepts
  (`test_the_setup_note_names_the_credential`, `test_the_setup_note_names_the_gitlab_credential`). — Files:
  `.github/workflows/ci.yml`, `docs/forge-suite.md` — Validates: AC-5.1, AC-5.2, AC-5.3, AC-5.4, UB-2, UB-3, UB-6
- [x] 1.5 TEST (guard, no red run): the unchanged-behaviour guards, no file written, green in every run from this
  wave on: `test/test_framework_install_ci_job.py`, `test/test_release_workflow.py`,
  `test/test_client_contract_layout.py` and L's `test_the_forge_job_runs_beside_verify` (UB-2);
  `test/cdk/test_boundaries.py` (UB-3); `test/test_installed_clone.py` (UB-4, AC-3.2's raising body);
  `test/test_toolchain_integrity.py` (UB-5). Before the push, `git diff --name-only origin/main` lists nothing under
  `src/`, no file of `config/toolchain.json` `files`, and none of `test/fleet_support/installed_clone.py`,
  `test/forge/ephemeral.py` and `.github/workflows/client-contract.yml`;
  `git diff origin/main -- .github/workflows/ci.yml` touches only the header comment and D11's places. — Files: none
  — Validates: AC-3.2, UB-2, UB-3, UB-4, UB-5

## Wave 2 — the fake's session; the e2e suite (D3 to D6, D8, D9, D10, D12)

- [x] 2.1 TEST: `test/test_fake_claude.py`: AC-1.1's four plan shapes, each run to a success result; AC-1.2's rows
  but the StopFailure entries; AC-1.3's; AC-1.4's but StopFailure's payload; AC-1.5's, AC-1.6's and AC-1.7's, the cap
  a literal of the test taken from the hooks reference; AC-2.2's. — Files: `test/test_fake_claude.py` — Validates:
  AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-1.6, AC-1.7, AC-2.2
- [x] 2.2 TEST: `test/test_e2e_layout.py`: the module constants and docstrings naming `verify_deployed_runner.py`;
  `test_the_default_configuration_collects_no_e2e_test` with its assertions kept;
  `test_the_e2e_group_collects_one_test_per_entry` with AC-4.2's and AC-4.3's collection oracles, AC-4.2's also
  requiring that no test the group collects is `test_the_deployed_runner_matches_the_settings`; D12's new tests: the
  one-process hook (AC-4.2's stub check), the conftest's load under `offline_guard` and `_no_process_start`, with
  `fake_claude`, `fleet_installed_clone` and `forge_ephemeral` first taken off `sys.modules` as
  `test/test_client_contract_layout.py` `_load_conftest_offline` does (UB-1), the fixtures' structure (AC-3.1,
  AC-3.2), nothing keeping a test from running (AC-4.4), the verifier command in `docs/aws-runner.md` "Verify"
  (AC-4.3), the file names (AC-4.1) and UB-6's string constants;
  `test_the_e2e_configuration_holds_only_its_python_files` unchanged. — Files: `test/test_e2e_layout.py` — Validates:
  AC-3.1, AC-3.2, AC-4.1, AC-4.2, AC-4.3, AC-4.4, AC-4.5, UB-1, UB-6
- [x] 2.3 TEST: (live) D9's scenario `test_the_fake_client_runs_the_real_session_start_and_stop_hooks` as D9 writes
  it, with the script built from the fake's constants, the output captured as bytes and decoded on the normal and
  the timeout path, and one `assert not problems`. Only CI's `e2e` job runs it; 2.2's rules pass over it in the
  wave's green run. — Files: `test/e2e/e2e_session_hooks.py` — Validates: AC-1.3, AC-1.4, AC-2.2, AC-3.1, AC-3.2
- [x] 2.4 IMPL: D3's session loop for `say`, `tool` and `finish`, with the success and max-turns ends; D4 (sources,
  merge, matching, `HookRunner.run`, the decisions, the hook events), D5 (payloads, transcript) and D6 (the stream),
  for SessionStart, PreToolUse and Stop. — Files: `test/e2e/fake_claude.py` — Validates: AC-1.1, AC-1.2, AC-1.3,
  AC-1.4, AC-1.5, AC-1.6, AC-1.7, AC-2.2
- [x] 2.5 IMPL: D8's conftest: its docstring, the three by-path loads, `installed_clone(worker_id)`,
  `fake_client(installed_clone)`, and `pytest_cmdline_main` marked `tryfirst`. — Files: `test/e2e/conftest.py`
  — Validates: AC-3.1, AC-3.2, AC-4.2, AC-4.4, AC-4.5, UB-1
- [x] 2.6 IMPL: D10: `git mv` of the verifier to `test/e2e/verify_deployed_runner.py`, its docstring's collection
  sentence and run line; the `docs/aws-runner.md` "Verify" and `docs/forLLMConsumption.md` bullets, the map under its
  cap. — Files: `test/e2e/e2e_runner_deployed.py` moved to `test/e2e/verify_deployed_runner.py`,
  `docs/aws-runner.md`, `docs/forLLMConsumption.md` — Validates: AC-4.2, AC-4.3, AC-4.4, AC-4.5

## Wave 3 — the fake's other endings (D3's `park`, `ask`, `hang` and `api_error`; D7)

- [ ] 3.1 TEST: `test/test_fake_claude.py`: AC-1.2's StopFailure entries under the flag; AC-1.4's StopFailure
  payload; AC-2.3's to AC-2.7's rows, AC-2.6 parametrized over every StopFailure `error` value of the hooks reference.
  — Files: `test/test_fake_claude.py` — Validates: AC-1.2, AC-1.4, AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-2.7
- [ ] 3.2 IMPL: D3's `park`, `ask`, `hang` and `api_error` rows, the `resume_state.md` append and its
  `FakeInputError`, the API-error and hang ends; D4's StopFailure row and hook events; D5's StopFailure payload; D7.
  — Files: `test/e2e/fake_claude.py` — Validates: AC-1.2, AC-1.4, AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-2.7

## Final

The push comes after `python scripts/run_checks.py --group lint --group types --group security`, every failure fixed
in one pass, and after 1.5's diff checks.

- [ ] F.1 E2E: D9's scenario, run by CI's `e2e` job (`.github/workflows/ci.yml` job `e2e`,
  `python scripts/run_checks.py --group e2e`, one process through the conftest's `pytest_cmdline_main`) on the pushed
  SHA and judged by `report`. After one push and the pull request (`ci.yml` runs a branch only on `pull_request`),
  the pull request's `ci` run is awaited with the wrapper's bounded `wait-run` in the foreground and read with
  `python scripts/github_wrapper.py get-run` (conclusion and head SHA) and `get-jobs` (each job's conclusion);
  `success` of its `e2e` and `report` jobs on the head SHA is the end-to-end evidence. A red run is read whole, its
  failures grouped by cause and all fixed before one more push. No step is a person's. — Files:
  `test/e2e/e2e_session_hooks.py` (written in 2.3) — Validates: AC-1.3, AC-1.4, AC-2.2, AC-3.1, AC-3.2, AC-5.1, AC-5.2

## Coverage

| Id | TEST tasks | IMPL tasks |
|---|---|---|
| AC-1.1 | 1.1, 2.1 | 1.3, 2.4 |
| AC-1.2, AC-1.4 | 2.1, 3.1; AC-1.4 also live 2.3 | 2.4, 3.2 |
| AC-1.3 | 2.1; live 2.3 | 2.4 |
| AC-1.5, AC-1.6, AC-1.7 | 2.1 | 2.4 |
| AC-1.8, AC-2.1 | 1.1 | 1.3 |
| AC-2.2 | 2.1; live 2.3 | 2.4 |
| AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-2.7 | 3.1 | 3.2 |
| AC-3.1 | 2.2; live 2.3 | 2.5 |
| AC-3.2 | 1.5, 2.2; live 2.3 | 2.5 |
| AC-4.1 | 2.2 | none: held by the names 0.1, 2.3 and 2.6 give |
| AC-4.2, AC-4.4, AC-4.5 | 2.2 | 2.5, 2.6 |
| AC-4.3 | 2.2 | 2.6 |
| AC-5.1, AC-5.2, AC-5.3, AC-5.4 | 1.2; AC-5.1 and AC-5.2 also live F.1 | 1.4 |
| UB-1 | 2.2 | 0.1, 2.5 |
| UB-2, UB-3 | 1.5 | 1.4 |
| UB-4, UB-5 | 1.5 | none: no task edits those files |
| UB-6 | 1.2, 2.2 | 1.4 |
| E2E | live 2.3; F.1 | 1.4, 2.4, 2.5 |
