# Test architect - verify iteration 01 (44324e3) - issue #107

## What was checked
- The diff `origin/main...HEAD` touches no path that UB-1 to UB-4 protect. `client-contract.yml` changes only its
  `paths` (UB-6). None of the four test files has a skip, xfail or importorskip.
- Every red capture fails on the assertion that its wave's missing file is absent, never on an import or fixture
  error. Wave 3 also fails on 3.2's paths assertion and on `test_layout` (missing `fleet.py`). Wave 5's e2e fails
  because `keep` exits 2 with "invalid choice". The green captures match their tasks.
- The oracles are independent of the code. `next_tick` is checked against a table and `SafeMode` against a
  separate `SafeModeModel`. The cache, the forge parser and `highest` are checked by Hypothesis over inputs the code
  did not produce. Lock, delegation and exit codes are checked with real processes.
- Mutation probe, on a copy under `tmp/` that has since been deleted, running the whole file with P-5.1 deselected:
  - Control: `healthy = True` in `Keeper._record_health` fails `test_safe_mode_runs_only_observe`.
  - Mutants 1 and 2 below each survive with 52 passed.
- The e2e green capture is a local Windows run. The verdict of the ubuntu `e2e` job belongs to F.1.

### B1 — an abandoned or skipped tick is never shown to count as failing for safe mode
Severity: B
Location: src/payload/test/test_fleet_keeper.py § test_an_overrun_tick_is_abandoned (AC-2.6, AC-3.1)
Defect: no test catches the mutant `healthy = outcome is not TickOutcome.FAILING` in `loop.Keeper._record_health`.
  The mutant counts abandoned and skipped ticks as healthy, and all 52 tests pass. The P-2.6 test checks only the
  `outcome` labels. Its docstring says "the safe mode the failing ticks reach", but no assertion checks it.
Material-because: AC-2.6 requires an abandoned tick to "count it as a failing tick", and the Glossary and D9 also
  count a skipped tick. A keeper that never enters safe mode while its ticks overrun passes the whole suite.
Proposed-edit: in `test_an_overrun_tick_is_abandoned`, which uses the default `KeeperConfig` (enter after 3), add a
  check that the `mode` of each per-tick snapshot from `tick_snapshots(watch=watch)` is, in tick order (+0, +60,
  +120, +180, +240 s), `[MODE_RUNNING, MODE_RUNNING, MODE_SAFE, MODE_SAFE, MODE_SAFE]`. `_conclude` writes the
  snapshot after `_record_health`, so the third failing tick's snapshot is the first in safe mode. One healthy tick
  of three leaves the keeper in safe mode at +240 s. Then extend the docstring's last sentence with "and the
  snapshots' modes are running, running, safe, safe, safe".

### B2 — the configured leave threshold is never shown to reach the keeper
Severity: B
Location: src/payload/test/test_fleet_keeper.py § test_safe_mode_runs_only_observe (AC-3.3, AC-3.4)
Defect: no test catches the mutant `leave_after=3` hard-coded in `Keeper.__init__`, which ignores
  `config.leave_after_healthy_ticks`; all 52 tests pass. Only the pure `SafeMode` Hypothesis test covers leaving
  safe mode. The keeper row runs two ticks with `SAFE_LEAVE_AFTER` 3, so it never reaches the threshold.
Material-because: AC-3.3 requires the keeper to leave safe mode after "the configured number" of healthy ticks, and
  AC-3.4 requires that number to come from the config file. A keeper that ignores the configured value passes.
Proposed-edit: in `test_safe_mode_runs_only_observe`:
  - Set `SAFE_LEAVE_AFTER = 2` and `SAFE_STOP_AT = 190`.
  - Extend `safe_mode_ticks` with two more ticks: at +120 s, healthy with act and admit `held`; at +180 s, healthy
    with the `act` stage `ran`.
  - Assert that the snapshots' modes are `[MODE_SAFE, MODE_SAFE, MODE_RUNNING, MODE_RUNNING]` and that `actor.TICKS`
    has exactly one entry, the +180 s tick.
  - Replace the check `actor.TICKS or admitter.TICKS` with "the act stage was not called before +180 s", and extend
    `beats` to the four ticks.
  - Docstring: add "with `leave_after_healthy_ticks` 2 the snapshot of the second healthy tick is `running` and the
    next tick runs the `act` stage".

## Coverage (tests named without `test_`)
| Criterion | Tests | Status |
|---|---|---|
| AC-1.1 | a_busy_lock_refuses_keep_and_tick, host_lock_excludes_another_process, keep_holds_the_lock_and_stops_cleanly | COVERED |
| AC-1.2 | keep_holds_the_lock_and_stops_cleanly, host_lock_excludes_another_process | COVERED |
| AC-1.3 | tick_registers_only_a_main_checkout, registry_records_and_lists_projects, host_paths_follow_hooklib | COVERED |
| AC-1.4 | tick_defers_to_the_highest_available_copy, delegate_runs_the_copy, highest_copy, copy_of_reads_the_markers | COVERED |
| AC-1.5 | a_delegated_run_never_delegates, highest_copy | COVERED |
| AC-2.1 | next_tick_follows_the_table, ticks_start_one_interval_apart | COVERED |
| AC-2.2 | a_leg_exit_starts_a_forge_pass, leg_table_reports_each_exit | COVERED |
| AC-2.3 | next_tick_follows_the_table, ticks_start_one_interval_apart | COVERED |
| AC-2.4 | heartbeat_is_the_gates | COVERED |
| AC-2.5 | runnable_matches_the_table, a_host_condition_holds_admission | COVERED |
| AC-2.6 | an_overrun_tick_is_abandoned (the abandoned and skipped ticks are not counted as failing: B1) | GAP |
| AC-2.7 | status_reports_and_writes_nothing, liveness_follows_the_gates, status_snapshot_round_trips | COVERED |
| AC-2.8 | request_stop_ends_the_loop, stop_handlers_register, keep_holds_the_lock_and_stops_cleanly | COVERED |
| AC-2.9 | tick_exit_follows_its_health | COVERED |
| AC-3.1 | safe_mode_agrees_with_a_reference_model, safe_mode_runs_only_observe | COVERED |
| AC-3.2 | runnable_matches_the_table, safe_mode_runs_only_observe | COVERED |
| AC-3.3 | safe_mode_agrees_with_a_reference_model (pure model only; the keeper's wiring is untested: B2) | GAP |
| AC-3.4 | config_defaults_and_refusals, a_bad_config_fails_before_the_lock (the leave number is not wired: B2) | COVERED |
| AC-4.1 | each_cause_rebuilds_once, cache_round_trips, load_cache_refuses | COVERED |
| AC-4.2 | a_rebuild_changes_no_claim, github_client_runs_the_project_wrapper | COVERED |
| AC-4.3 | cache_holds_only_the_named_fields, a_rebuild_caches_the_runs_and_the_answer | COVERED |
| AC-4.4 | unserved_projects_leave_the_tick_healthy, select_forge_matches_the_wrapper, registry_records_and_lists_projects | COVERED |
| AC-5.1 | keeper_imports_and_calls_only_what_it_may | COVERED |
| AC-5.2 | hooks_load_from_the_first_complete_candidate, fleet_py_refuses_incomplete_hooks, hooks_candidates_are_the_hosts_hooks_dirs | COVERED |
| AC-5.3 | discovery_imports_in_name_order_and_reports_failures, package_contracts_refuse_a_miss, stage_and_command_contracts_refuse_a_miss, a_skipped_stage_module_fails_every_tick | COVERED |
| AC-5.4 | adapter_selection, posix_adapter_starts_a_group_and_kills_it, null_adapter_starts_nothing | COVERED |
| AC-5.5 | github_client_runs_the_project_wrapper, forge_answer_parser, marker_option_is_the_wrappers | COVERED |
| AC-5.6 | runtime_requires_every_method | COVERED |
| AC-5.7 | test/e2e/e2e_keeper.py (`e2e` job; the CI verdict is F.1's) | COVERED |
| AC-5.8 | test/test_client_contract_layout.py the_workflow_runs_on_suite_pull_requests_and_weekly_only | COVERED |
| UB-1 | diff empty under src/hooks; src/hooks/tests in CI | COVERED |
| UB-2 | diff empty for the four paths; the wrapper and settings suites in CI | COVERED |
| UB-3 | diff empty; the layout and toolchain suites in CI | COVERED |
| UB-4 | diff empty for the F6 harness; test_e2e_layout.py in CI | COVERED |
| UB-5 | a_keeper_run_writes_only_fleet_state, host_paths_follow_hooklib | COVERED |
| UB-6 | the client-contract layout pins; the diff changes only `paths` | COVERED |

Findings: 0A, 2B, 0C, 0D
GAP: 2
Verdict: NOT-READY
