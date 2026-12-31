# Test-architect lane — VERIFY iteration 01 (head d4e0bee, PR #213)

F = `test/test_fake_claude.py`, E = `test/test_e2e_layout.py`, L = `test/test_forge_suite_layout.py`,
G = `test/test_forge_gitlab_layout.py`, S = `test/e2e/e2e_session_hooks.py`.

What was checked:

- Local run of F, E, L and G (`run_tests.py --workers 1`): `107 passed in 93.15s`, no skip, xfail or error.
- CI run 52850915001 (wrapper `get-run`, `get-jobs`, `get-logs`): `success` on `d4e0beeeb535…`, all ten jobs `success`.
  Job `e2e`: `collected 1 item`, `test/e2e/e2e_session_hooks.py .`, `1 passed in 7.16s`; both secrets show as `***`.
  `verify (tests)`: `10156 passed`.
- No `skip`, `skipif`, `xfail`, `importorskip`, `pytest.exit`, `collect_ignore` or non-`parametrize` mark in F, E, L,
  G or `test/e2e/*.py`.
- AC-2.6: F `STOP_FAILURE_ERRORS` holds the 11 values of code.claude.com/docs/en/hooks "StopFailure input"
  (`rate_limit` to `unknown`, read 2026-12-30), in the doc's order, with none missing and none extra; all 11 cases
  passed. `HOOKS_REFERENCE_STOP_CAP = 8` matches the doc's "eight times in a row".
- The tests can fail:
  - Every row failed red in its wave: 19, 32 and 25 failures, all assertions, with no `AttributeError` or
    `ImportError`. The rows that passed red are the pins the tasks preamble allows.
  - Each AST rule is first checked against a sample.
  - Each rewritten L and G check gives a problem on an altered copy.
  - S first requires the run directory to be absent, then compares decision-log details exactly.
- Diff checks for task 1.5, against merge base 283b33a:
  - Nothing changed under `src/`, and `installed_clone.py`, `ephemeral.py` and `client-contract.yml` are unchanged.
  - `ci.yml` changes only the header, the `e2e` job, and `report`'s `needs`, `if:` comment and two verdict lines.
  - The verifier's rename changes only its docstring.

## Findings

No A and no B.

### C1 — The Wave 3 and rebase green captures leave out three of task 1.5's guard files
Severity: C
Location: tasks.md § Every wave "Captures"; evidence/wave-3-green.txt, evidence/rebase-green.txt
Defect: Both runs leave out `test/test_framework_install_ci_job.py`, `test/test_release_workflow.py` and
`test/cdk/test_boundaries.py`, which "Captures" names for every green run from Wave 1 on. UB-2 and UB-3 are still
proven: CI `verify (tests)` ran those files green on d4e0bee.
Proposed-edit: none to the tree. The CI capture in C2 covers them.

### C2 — F.1's CI verdict is not yet under evidence/
Severity: C
Location: tasks.md § F.1; evidence/
Defect: F.1 is unticked, and evidence/ holds no capture of run 52850915001, the end-to-end evidence.
Proposed-edit: the conductor saves the output of `get-run 52850915001` and `get-jobs 52850915001` as
`evidence/ci-verdict.txt` and ticks F.1.

### C3 — The live run never needed the one-process override
Severity: C
Location: design.md § D8; § Correctness Properties AC-4.2
Defect: The `e2e` job's pytest command had no `-n`, so `pytest_cmdline_main` had no worker count to override. AC-4.2's
"whatever the host's core count" rests on E `test_an_e2e_run_is_one_process` (a stub) and on D8's registration order,
as the design states.
Proposed-edit: none. The design accepted this oracle.

## Residuals

- These refusals have no test, and no criterion names them (C, outside the ask; a candidate for a ledger row): D3's
  refusals of an ending step that is not last, of `hang` or `api_error` before the last step, and of a multi-line
  `event` or `question`; D4's `FakeInputError` for a malformed settings source.

## Coverage

| Id | Tests | Status |
|---|---|---|
| AC-1.1 | F `test_parse_arguments_gives_back_the_plan_of_every_leg` (property), `…refused_before_any_hook` (9), `…imports_only_the_standard_library`, `test_each_plan_shape_…` (4) | COVERED |
| AC-1.2 | F `test_the_stream_holds_d6s_events_in_order` (2), `test_an_api_error_runs_stop_failure_…` (4) | COVERED |
| AC-1.3 | F `test_each_entry_runs_once_…`, `…both_sources_hold_runs_once…` (2), `…matcher_names_another_tool…`, `test_a_shell_form_entry_runs`, `…outlives_its_timeout…`; S | COVERED |
| AC-1.4 | F `test_each_payload_holds_d5s_fields_…` (2), `test_an_api_error_runs_stop_failure_…` (4); S | COVERED |
| AC-1.5 | F `test_a_session_start_entry_that_exits_2_…` | COVERED |
| AC-1.6 | F `test_a_tool_call_gets_the_blocking_reason_or_its_result` (2), `test_a_tool_input_is_never_executed` | COVERED |
| AC-1.7 | F `…blocks_once_continues…`, two `test_the_turn_limit_…`, `test_stop_blocks_end_at_the_cap_…` (3) | COVERED |
| AC-1.8 | F `test_every_test_of_this_file_runs_inside_the_offline_guard`, `…no_network_module_and_names_no_credentials` | COVERED |
| AC-2.1 | F `…hold_no_script_option`, `[script-option]`, `test_a_missing_script_…`, `test_an_unknown_action_…` | COVERED |
| AC-2.2 | F `test_finish_ends_with_a_success_result_…`; S | COVERED |
| AC-2.3 | F `test_park_appends_its_block_…` (5 events), `…no_state_file…[park]` | COVERED |
| AC-2.4 | F `test_ask_appends_the_question_…`, `…no_state_file…[ask]` | COVERED |
| AC-2.5 | F `test_hang_writes_no_result_…` | COVERED |
| AC-2.6 | F `test_an_api_error_of_each_category_…` (11) | COVERED |
| AC-2.7 | F `test_a_script_with_stop_hooks_off_…` | COVERED |
| AC-3.1 | E `test_the_fixtures_give_each_scenario_its_own_clone_and_client`; S live | COVERED |
| AC-3.2 | E the same test (the yield lies inside the `with`); `test/test_installed_clone.py` `…reaches_the_provision_exit_when_the_body_raises`; S live | COVERED |
| AC-4.1 | E `test_no_path_under_the_e2e_suite_is_named_…`, `test_the_default_configuration_collects_no_e2e_test` | COVERED |
| AC-4.2 | E `test_the_e2e_group_collects_one_test_per_entry`, `test_an_e2e_run_is_one_process` | COVERED |
| AC-4.3 | E `test_the_e2e_group_collects_one_test_per_entry` (verifier ids), `test_the_runner_guide_names_the_verifier_command` | COVERED |
| AC-4.4 | E `test_nothing_keeps_an_e2e_test_from_running` | COVERED |
| AC-4.5 | E the two named tests (set equalities, ini pin) | COVERED |
| AC-5.1 | E `test_the_e2e_job_runs_the_e2e_group`; CI `e2e` success | COVERED |
| AC-5.2 | E `test_the_report_judges_the_e2e_job`; CI `report` success | COVERED |
| AC-5.3 | E the two tests above | COVERED |
| AC-5.4 | L `test_the_report_judges_the_forge_job`, `test_the_secret_reaches_one_step` and their altered copies; G `test_the_gitlab_secret_reaches_one_step` and its altered copy | COVERED |
| UB-1 | E `test_the_default_configuration_collects_no_e2e_test`, `test_the_conftest_imports_with_no_network_credential_or_process` | COVERED |
| UB-2 | L `test_the_forge_job_runs_beside_verify`, `test_release_workflow.py`, `test_framework_install_ci_job.py`, `test_client_contract_layout.py` (CI green); `ci.yml` diff check | COVERED |
| UB-3 | `test/cdk/test_boundaries.py` `test_every_ci_job_runs_on_ubuntu_latest` (every job) | COVERED |
| UB-4 | `test/test_installed_clone.py`; diff check | COVERED |
| UB-5 | `test/test_toolchain_integrity.py`; diff check | COVERED |
| UB-6 | E `test_each_secret_reaches_only_its_credential_steps`, `…runs_only_its_listed_commands`, `…names_credentials_in_a_string` | COVERED |
| E2E | S in job `e2e`: `1 passed`; `report` success on d4e0bee | COVERED |

33 COVERED, 0 GAP.

A: 0, B: 0, C: 3, D: 0

CLEAN

Verdict: READY
