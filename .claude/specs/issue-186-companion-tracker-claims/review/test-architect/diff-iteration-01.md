# Test architect — implemented-diff review 01 (VERIFY), issue #186

Scope: `git diff origin/main...HEAD` at 61d73629584a6923b68b5c43a44c55b4a08f2da9 against `requirements.md`, design
§ Testing Strategy, § Correctness Properties and § Acceptance Criteria Mapping, `tasks.md`, the decision log.

## Findings

None. No A, B, C or D finding.

## Coverage

| Id | Tests | Status |
|---|---|---|
| AC-1.1 | `test_every_tracker_verb_runs_on_the_companion`, `test_a_companion_named_in_other_case_runs_the_verb` (both directions), in `test_github_wrapper_companion.py` and `test_gitlab_wrapper_companion.py` | COVERED |
| AC-1.2 | `test_the_claim_verbs_run_on_the_companion_whatever_claims_place` (both wrapper modules: a claims place, a numeric one, none; the start's claim writes asserted) | COVERED |
| AC-1.3 | `test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named` (both) | COVERED |
| AC-2.1 | `test_pull_request_verbs_address_the_target` (both, passes before); `test_every_subcommand_is_classified` (both no-commit modules, tracker class; red) | COVERED |
| AC-3.1 | `test_a_tracker_write_call_naming_another_is_refused` (GitHub: the target, the target in other case, a third repository; GitLab: the target, a third project, a numeric `id`) | COVERED |
| AC-3.2 | `test_remote_location_reads_the_url_grammar` (Hypothesis), `test_companion_location_refuses_a_checkout_without_origin` (`test_install_mode_companion.py`); `test_an_unnamed_companion_refuses_every_tracker_verb`, `test_a_companion_that_is_the_target_refuses_every_tracker_verb`, `test_an_uncompared_companion_refuses_every_tracker_verb` (both); `test_a_companion_on_the_target_origin_host_is_named` (GitLab) | COVERED |
| AC-4.1 | `test_the_intake_files_on_the_companion_naming_the_target_item` (Drafting Phase row) | COVERED |
| AC-4.2 | `test_companion_mode_judges_a_create_by_its_provenance` (`test_gate_filing.py`, four cases); `test_the_companion_mode_reader_agrees_with_install_mode` (Hypothesis) | COVERED |
| AC-5.1 | `test_companion_mode_runs_one_claim_check` (`test_delivery_gates.py`: `Popen` recorded, one claim check by the companion's wrapper, exits 3, 0 and 2, with and without a claims place); `test_the_companion_mode_reader_agrees_with_install_mode`, `test_the_companion_mode_reader_starts_no_process`; `test_a_gate_started_from_the_target_logs_under_the_companion` (`e2e_companion.py`, both `installer-e2e` legs) | COVERED |
| AC-6.1 | `test_the_companion_issue_closes_at_the_end_state` (four places, whole-clause match) | COVERED |
| AC-7.1 | `test_the_companion_tracker_at_each_site` (five sites, the design's phrase table, `*_UNBOUND` pins) | COVERED |
| AC-7.2 | `test_the_pull_request_body_names_the_target_item` | COVERED |
| AC-7.3 | `test_the_rules_make_the_companion_the_record`; `test_the_intake_files_on_the_companion_naming_the_target_item` (Issue Mechanism Detection row) | COVERED |
| AC-8.1 | `test_the_marker_refuses_a_companion_that_is_not_a_test_one` (both) | COVERED |
| AC-9.1 | `test_a_companion_session_writes_only_the_companion_and_one_pull_request` in `test/forge/forge_companion_session.py` (`forge` job) and `test/forge_gitlab/forge_companion_session.py` (`forge-gitlab` job); `CREATION_SITES` rows in `test_forge_suite_layout.py` | COVERED |
| UB-1 | `test_a_committed_record_sends_as_before`, `test_an_install_without_install_mode_sends_as_before` / `test_no_install_mode_beside_the_script_sends_as_before`, `test_a_failing_install_mode_import_refuses_naming_it` / its GitLab twin (each with tracker-read rows); `test_bound_companion_is_none_outside_no_commit`; the gates' committed tests | COVERED |
| UB-2 | `test_every_refused_verb_exits_2_and_sends_nothing`, `test_reads_and_pushes_are_unchanged_in_no_commit` (both), `test_no_commit_allows_the_worktree_without_running_the_wrapper`, `test_no_commit_blocks_every_create_call`, `test_no_commit_work_texts.py`, the unbound pins of `test_companion_texts.py`; `test_a_claims_place_answering_another_name_runs_the_claims_verbs` | COVERED |
| UB-3 | `test_the_committed_start_cases_hold_on_the_companion` (GitHub `_start_cases`, GitLab `test_issue_start_refusals` cases); the wrapper-create BLOCK rows of `test_companion_mode_judges_a_create_by_its_provenance` | COVERED |
| UB-4 | `test_refused_pull_request_verbs_stay_refused_in_companion_mode` (both; `create-pr` / `mr create` under `required` and unasked) | COVERED |
| UB-5 | `test_the_marker_refusal_comes_first` (both no-commit modules, companion-mode rows added) | COVERED |
| UB-6 | `test_no_commit_work_texts.py`, `BOUND_BRANCH_ROWS`, the `*_UNBOUND` pins of the end-state and close-out places | COVERED |

21 of 21 COVERED, 0 GAP.

Verdict: READY
