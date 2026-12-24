# Test Architect: VERIFY 01, issue #90 daily framework update check

Scope: `189a43d..fe66359` and CI run 51493689915 on fe66359. S `src/payload/test/test_framework_settings.py`, U
`src/payload/test/test_framework_update_check.py`, E `src/payload/test/test_framework_update_check_e2e.py`, H
`src/hooks/tests/test_framework_update_line.py`, X `test/test_framework_update_check_texts.py`, R
`test/test_release_install_instructions.py`.

## Findings

No A or B finding.

### C1: the CI verdict capture is not committed
Severity: C
Location: tasks.md § Final checks (the CI item); `evidence/ci-verdict.txt`
Defect: `evidence/ci-verdict.txt` (run 51493689915, head fe66359, every job `success`, `verify (tests)` 6795 passed)
is untracked, and T1 to T10 and the Final checks are still `- [ ]`. This is the conductor's to commit and tick. It
gates nothing.

## Evidence against the tasks

- Red wave 1 (the command is tasks.md's list): 132 failed, exit 1. All 120 U rows fail on `assert SCRIPT.is_file()`.
  The 12 S rows fail on AssertionError, or on today's `SettingsError: update.mode: unknown key` for the three
  `TODAYS_DEFAULTS` readers, as tasks.md allows. `test_the_built_in_defaults_equal_the_schema` passes.
- Red wave 2: 37 failed. 32 H rows fail on the `update_report` hasattr, one U row on the hooklib hasattr, and E
  scenarios 1, 3, 7 and 8 on the missing line. E scenarios 2, 4, 5 and 6 pass, as do the UB-3 row and
  `test_reinject.py`.
- Red wave 3: 18 failed. That is every X row, each on AssertionError against today's texts. R passes.
- Green waves 1 to 3: 665, 1394 and 1526 passed, exit 0. Wave 3 changes only the check's docstring, and no U, E or H
  line changes after its wave. CI on fe66359 ran all six modules.
- No module has a skip, xfail or importorskip, and git is asserted on PATH. The check and hooklib call
  `subprocess.run` through the module attribute, so the recorders see every process. `hooklib.read_text` maps an
  `OSError` to `""`, so the `no-file` row covers AC-5.4's "cannot read" path.

## Coverage

| Id | Test (task) | Falsifiable: what fails it | Status |
|---|---|---|---|
| AC-1.1 | S `test_the_schema_holds_exactly_the_delivery_gitlab_and_update_keys`, `test_every_default_is_todays`, `test_schema_json_prints_one_object_per_key` (T1) | yes: key set, order, default, kind, allowed values, scope | COVERED |
| AC-1.2 | S `test_a_later_layer_wins_for_every_key[update.*]` (T1) | yes: no `SettingsError` naming `config/framework.local.json` | COVERED |
| AC-1.3 | U `test_off_and_an_empty_url_start_nothing_and_write_nothing` (T2); E scenario 4 (T5) | yes: exit not 13, a process, a changed path | COVERED |
| AC-1.4 | the same rows | yes: exit not 14, a process, a changed path | COVERED |
| AC-1.5 | U `test_refused_settings_and_urls_exit_1_before_any_git_call`, `test_urls_without_http_user_information_are_listed` (T2); E scenario 6 | yes: exit not 1, file or key unnamed, URL or `token` echoed, a process | COVERED |
| AC-2.1 | U `test_the_offset_is_stable_and_within_the_hour` (Hypothesis, two hash seeds), `test_main_passes_this_hosts_name` (T2) | yes: not D4's formula. The fixed host's offset is 2772 s, so the just-inside row fails without it | COVERED |
| AC-2.2 | U `test_a_fresh_stamp_and_a_valid_record_answer_without_listing` (T2); E scenarios 1, 7 | yes: an `ls-remote`, another process, changed bytes, wrong status | COVERED |
| AC-2.3 | U `test_what_makes_the_stamp_stale` (T2) | yes: not one listing in each of 10 cases | COVERED |
| AC-2.4 | U `test_a_held_lock_returns_busy_at_once` (T2); E scenario 5 | yes: not 12 within the bound, a listing, a write | COVERED |
| AC-2.5 | U `test_the_stamp_is_judged_again_under_the_lock` (T2) | yes: a listing after the raced stamp; the lock held afterwards | COVERED |
| AC-3.1 | U `test_one_credential_free_listing` (T2); E scenario 1 | yes: argv, `DEVNULL`, file streams, timeout, env, count | COVERED |
| AC-3.2 | U `test_the_check_fetches_nothing_and_reads_no_credential` (T2) | yes: a fetch-class verb, an open under `credentials/`, a write outside `<common>` | COVERED |
| AC-3.3 | U `test_release_tags_order_as_integer_tuples_like_hooklib` (Hypothesis), `test_the_newest_listed_release_tag` (T2) | yes: disagrees with hooklib, `.2` over `.10`, a date that does not exist accepted | COVERED |
| AC-3.4 | U `test_a_failed_listing_writes_nothing` (T2); E scenario 6 | yes: 128, timeout, `OSError` or no tag not giving 1; files changed | COVERED |
| AC-3.5 | U `test_the_result_then_the_stamp_are_replaced_atomically` (T2) | yes: order, stamp not `now`, temp left, no retry, stamp after failure | COVERED |
| AC-4.1 | U `test_each_record_holds_exactly_its_members` (T2), `test_the_hook_and_the_check_name_one_result_file` (T4) | yes: a member off, indent, hooklib names differ | COVERED |
| AC-4.2 | U `test_the_decision`, `test_the_installed_tag_is_the_greater_marker_tag` (T2); E scenarios 1, 8 | yes: not `current`; wrong marker tag | COVERED |
| AC-4.3 | U `test_the_decision[kept-*]`, `test_each_state_has_its_line_and_exit_status` (T2); E scenario 3 | yes: the record replaced or its bytes changed | COVERED |
| AC-4.4 | U `test_the_decision`: today, the day before, the day reached, age 0 (T2); E scenario 2 | yes: wrong `until` or state at a boundary | COVERED |
| AC-4.5 | U `test_each_state_has_its_line_and_exit_status`, 16 cases (T2); E scenarios 1 to 3 | yes: exact line and status, listed or recorded | COVERED |
| AC-5.1 | H `test_the_line_for_each_record` (T4); E scenarios 1, 7, 8 | yes: exact text, once, before the place heading | COVERED |
| AC-5.2 | H `test_the_line_for_each_record[in-progress-*]` (T4); E scenario 3 | yes: waiting and in-progress swapped | COVERED |
| AC-5.3 | H `test_the_line_sits_after_the_framework_report`, `test_no_line_for_anything_else`, 22 cases (T4); E 1 to 3 | yes: not after `FRAMEWORK STALE`; a line in a silent case | COVERED |
| AC-5.4 | H `test_the_line_starts_no_process_and_reads_no_settings`, `test_no_line_for_anything_else` (T4) | yes: a process, a settings call, exit not 0, block missing | COVERED |
| AC-6.1 | X `test_every_caller_runs_the_check_after_its_network_step`, 6 callers (T7) | yes: not once, before the network phrase, C1 missing | COVERED |
| AC-6.2 | X `test_the_call_contract_is_stated`, doc and docstring (T7) | yes: an exit status without its meaning; a file, state or writer missing | COVERED |
| AC-7.1 | X `test_the_setup_prompts_ask_the_mode_once` (T7) | yes: order or skip sentence missing | COVERED |
| AC-7.2 | X `test_the_copy_steps_record_the_mode_and_the_url` (T7); U `test_record_source_stores_the_url_without_user_information`, `test_a_failed_get_url_records_nothing`, `test_the_record_source_command_reads_the_named_clone` (T2) | yes: stored URL, the line, exit 0/1/2, `token` in output, a write on failure | COVERED |
| AC-7.3 | X `test_update_step_7_records_the_url` (T7); the U record-source rows | yes: phrase missing, `set update.source_url` present | COVERED |
| AC-7.4 | X `test_the_checklists_verify_the_keys`, `test_the_shipped_python_lists_name_the_check` (T7) | yes: phrase missing | COVERED |
| AC-7.5 | X `test_the_map_names_the_check` (T7) | yes: no bullet names both | COVERED |
| AC-8.1 | E, all 8 scenarios (T5); CI `verify (tests)` green | yes: child exit or line per scenario; bare repo, offline | COVERED |
| UB-1 | H `test_the_line_starts_no_process_and_reads_no_settings` (T4); X callers row (T7) | yes | COVERED |
| UB-2 | R `test_a_site_names_the_release`, step 1 rows (`ls-remote --tags origin`), unchanged; step 1 untouched | yes; passed in red wave 3 | COVERED |
| UB-3 | S `test_every_default_is_todays`, `test_the_built_in_defaults_equal_the_schema` (T1); H `test_delivery_settings_read_the_delivery_namespace_alone` (T4) | yes; passed in red | COVERED |

Verdict: READY (0 A, 0 B). 35 COVERED, 0 GAP.
