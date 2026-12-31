# Adversarial verification, issue 107 (keeper core), iteration 01

Branch issue-107-keeper-core, HEAD 1c73bbefa17810c0322cf84975a74476eecb9594. Captures: `evidence/verify/`.

## 1. Whole-suite verdict: PENDING
The branch is not pushed (`git ls-remote --heads origin issue-107-keeper-core` is empty), so there is no CI run yet;
the verdict comes from CI after the push (`full-suite.txt`). The full suite was not run locally. Baseline: 130 passed
(`baseline.txt`).

## 2. Mutants
Each mutant changed one piece of text, ran its paired rows through `python scripts/run_tests.py --workers 1` (E2E:
`test/e2e/e2e_keeper.py -o addopts=`), and restored the file byte-exact (SHA-256 in the capture). Capture
`mutant-wave-N-mK.txt` for WN-mK. Every kill is an `AssertionError`. Each survivor was also run against the whole
`test_fleet_keeper.py`: 54 passed each time. Test names below leave off `test_`.

|id|file : symbol|mutation|killed by|
|---|---|---|---|
|W1-m1|discovery : discover|contract never checked|discovery_imports_in_name_order_and_reports_failures|
|W1-m2|schedule : next_tick|`>=` to `>`|next_tick_follows_the_table, ticks_start_one_interval_apart|
|W1-m3|schedule : forge_pass_due|`>=` to `>`|next_tick_follows_the_table|
|W1-m4|safe_mode : record_normal|enters a tick late|safe_mode_agrees_with_a_reference_model|
|W1-m5|safe_mode : record_safe|leaves a tick late|ditto|
|W1-m6|installed_hooks : import_checked|location check removed|**SURVIVED**|
|W1-m7|installed_hooks : is_complete|`all` to `any`|hooks_load_from_the_first_complete_candidate, fleet_py_refuses_incomplete_hooks|
|W1-m8|paths : DIRECTORY_MODE|0o700 to 0o755|host_paths_follow_hooklib|
|W1-m9|interpreter : marker_options|marker never passed|marker_option_is_the_wrappers|
|W2-m1|host_lock : HostLock.__enter__|refused lock kept|host_lock_excludes_another_process|
|W2-m2|config : is_threshold|bool accepted|config_defaults_and_refusals|
|W2-m3|config : DEFAULT_LEAVE_AFTER_HEALTHY_TICKS|3 to 2|ditto|
|W2-m4|release : highest|tie leaves own copy|highest_copy|
|W2-m5|release : forwarder.forward|SIGTERM not forwarded|**SURVIVED**|
|W2-m6|release : handed_over|SIG_IGN to default_int_handler|**SURVIVED**|
|W2-m7|forge : check_forge_module|FORGE_CLIENT unchecked|package_contracts_refuse_a_miss, forge_contract_refuses_empty_names_and_an_abstract_client|
|W2-m8|adapters/posix : spawn|start_new_session False|posix_adapter_starts_a_group_and_kills_it|
|W2-m9|adapters/posix : terminate|no poll before killpg|ditto|
|W2-m10|snapshot : beat_is_live|`abs` dropped|liveness_follows_the_gates|
|W2-m11|forges/github : argv|marker dropped|github_client_runs_the_project_wrapper|
|W2-m12|registry : project_of|relative path accepted|registry_records_and_lists_projects|
|W2-m13|legs : LegTable._watch|exited leg kept|leg_table_reports_each_exit|
|W2-m14|runtime : hooks_live|not abstract|runtime_requires_every_method|
|W3-m1|stage : HOLDING_CONDITIONS|PAUSE does not hold admit|runnable_matches_the_table, a_host_condition_holds_admission|
|W3-m2|stage : FAILURE_HELD_CLASSES|act not held|runnable_matches_the_table|
|W3-m3|state : exact_object|extra member loads|load_cache_refuses|
|W3-m4|state : issue_document|extra `title`|cache_holds_only_the_named_fields|
|W3-m5|state : fleet_runs|non-fleet run kept|ditto|
|W3-m6|commands/status : read_report|creates host dirs|status_reports_and_writes_nothing|
|W3-m7|cli : absolute_path|relative host root|ditto|
|W3-m8|fleet.py : main|incomplete hooks exit 0|fleet_py_refuses_incomplete_hooks|
|W3-m9|client-contract.yml : paths|package path dropped|the_workflow_runs_on_suite_pull_requests_and_weekly_only|
|W4-m1|loop : _run_stages|deadline ignored|an_overrun_tick_is_abandoned|
|W4-m2|loop : _run_stages|stop ignored|request_stop_ends_the_loop|
|W4-m3|loop : _write_heartbeat|not written|heartbeat_is_the_gates|
|W4-m4|loop : mode|never `safe`|safe_mode_runs_only_observe, an_overrun_tick_is_abandoned|
|W4-m5|loop : shut_down|heartbeat left|keep_holds_the_lock_and_stops_cleanly, E2E|
|W4-m6|loop : shut_down|records `running`|keep_holds_the_lock_and_stops_cleanly, tick_exit_follows_its_health|
|W4-m7|loop : run|exit_pending False|a_leg_exit_starts_a_forge_pass|
|W4-m8|loop : _read_conditions|safe holds nothing|safe_mode_runs_only_observe|
|W4-m9|loop : _standing_errors|discovery failures dropped|a_skipped_stage_module_fails_every_tick|
|W4-m10|loop : _record_health|skipped tick healthy|an_overrun_tick_is_abandoned|
|W4-m11|project_state : serve_entry|unavailable served|unserved_projects_leave_the_tick_healthy|
|W4-m12|project_state : run|StageError never raised|**SURVIVED**|
|W4-m13|project_state : serve|no rebuild record|each_cause_rebuilds_once|
|W4-m14|project_state : serve|unreadable log appended|ditto|
|W4-m15|project_state : answered_issues|cache cause ignored|ditto|
|W5-m1|commands/tick : tick_once|always exit 0|tick_exit_follows_its_health|
|W5-m2|_start : prepare_host|`.git` exists, not is_dir|tick_registers_only_a_main_checkout|
|W5-m3|_start : start|config never read|a_bad_config_fails_before_the_lock|
|W5-m4|_start : start|`--delegated` ignored|a_delegated_run_never_delegates|
|W5-m5|_start : start|busy exits 1|a_busy_lock_refuses_keep_and_tick|
|W5-m6|_start : run_keeper|no stop handler|keep_holds_the_lock_and_stops_cleanly, E2E|
|W5-m7|_start : newer_copy|unavailable copy a candidate|tick_defers_to_the_highest_available_copy|
|W5-m8|_start : start|lock never taken|keep_holds_the_lock_and_stops_cleanly, a_busy_lock_refuses_keep_and_tick|
|W5-m9|commands/keep : keep_running|one tick, exit|keep_holds_the_lock_and_stops_cleanly|
|W5-m10|schedule : imports|`import socket`|keeper_imports_and_calls_only_what_it_may|
|W5-m11|schedule : imports|`os.environ.get`|ditto|

58 mutants: 54 killed, 4 survived.

## 3. Vacuity scan: FAILED-TO-REFUTE
The 54 rows of `test_fleet_keeper.py`, `e2e_keeper.py` and the changed layout rows have no skip, xfail, mark or
deselection; every row ends in an assertion; both e2e stop branches (CTRL_BREAK, SIGTERM) send a signal.

## 4. Red audit: FAILED-TO-REFUTE
`evidence/red/wave-1.txt` to `wave-5.txt` fail on `AssertionError` (the fixture's "not written yet", the workflow
paths, P-5.1's scanned set, the e2e `invalid choice: 'keep'`), never on a collection or import error.

## 5. Coverage (`coverage.txt`, branch coverage, 54 passed)
Never run, and carrying a criterion: `installed_hooks.import_checked`'s foreign-location refusal; the body of
`release` `forwarder.forward` (every platform) and `handed_over`'s POSIX branch; `project_state.run`'s failure path.
The rest no test runs are defensive error branches, none of them the only thing that meets a criterion.

## Refutations
- **R1, AC-5.2** ("a module loads from elsewhere": exit with failure): P-5.2's "foreign hooklib" defines none of the
  names, so it is refused for missing names and never reaches the location check. W1-m6 survives.
- **R2, AC-1.4 through D6** (a delegating run ignores SIGINT/SIGBREAK and on POSIX forwards SIGTERM): no test signals
  a delegating run; `test_delegate_runs_the_copy` checks only that the handlers are restored. W2-m5, W2-m6 survive.
- **R3, AC-3.1 through D9/D10** ("a forge outage fails the ticks that call the forge"; one StageError naming each
  failed project): no test makes a project fail in project-state. W4-m12 survives, so a forge failure that fails no
  tick, and so never enters safe mode, goes unnoticed.

## Tree restored
After the last mutant `git diff --stat -- src test .github` printed nothing; `git status --porcelain` lists only new
captures under `evidence/verify/`; `tmp/` is empty; `.kiro/` was not touched. Green after the restore:
`green-after-restore-keeper.txt` 54 passed, `green-after-restore-layout.txt` 155 passed,
`green-after-restore-e2e.txt` 1 passed.

Verdict: REFUTED R1 R2 R3
