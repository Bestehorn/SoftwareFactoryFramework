# Test architect — VERIFY 01 (issue #171)

Reviewed: `git diff origin/main...HEAD -- src clients docs test` at `a84c885` (base `fcbda63`).

## Findings

No A or B finding.

### C1 — The CI verdict UB-7 relies on does not exist yet for this head
Severity: C
Location: requirements.md § Unchanged behaviour UB-7; tasks.md § Final F.1
Defect: `git ls-remote --heads origin issue-171-rollback-hold-in-lock` prints nothing, so no CI run exists for `a84c885`. Every wave capture and both verifier passes were taken before the rebase onto `fcbda63`.
Evidence: a local rerun on `a84c885`, `python scripts/run_tests.py --workers 1 src/payload/test/test_framework_update_check_e2e.py test/test_framework_update_check_texts.py`, gives `27 passed in 100.15s`. The e2e module is collected by the `ci.yml` `verify` job's `tests` leg (`run_checks.py --group tests` runs `run_tests.py`; `pyproject.toml` `testpaths` holds `src/payload/test`; no conftest collect hook and no marker filter leaves it out).
Proposed-edit: no change to the diff. The conductor quotes the `verify` and `installer-e2e` verdicts of the one push before it closes.

## Checks behind the table

- Skipped or weakened: the test diff adds no `skip`, no `xfail` and no marker filter; its only `pytest.mark` lines are `parametrize`. Every line it removes is one of these: a reflowed docstring, a widened import, the e2e `assert_check` given a `what` label (both of its assertions kept), `UpdateProject.build` and `add_worktree` given keywords whose defaults keep today's commands, or a refactor of a helper added earlier on this branch (`8ffd93b`: `shared_reasons(own=)`, `RollbackRefusal.state`). These files are untouched: `test_framework_installer_cache.py`, `test/test_framework_update_issue_texts.py`, `test/test_framework_update_command_texts.py` and `test/e2e_installer/`. The pinned rows (`test_plan_refuses_older_tag`, `test_verify_offline_no_process_no_socket`, `test_file_records_skipped_for_closed_issue_of_tag`, `test_a_record_of_the_update_steps_is_kept`, `test_lock_holds_no_url_or_hex`, `test_render_is_byte_stable`) are outside every hunk.
- Falsifiability: before it uses a name the change adds, each new row asserts that name exists (`assert_decide_takes_holds`, `assert_lock_takes_holds`, `history_interface_failures`, `assert_rollback_verb`, `assert_history_read`, `require_rolled_back`). The red captures `red/wave-1..5.txt` fail 74, 40, 6, 8 and 4 rows; the green captures pass. The verifier's iteration 2 killed every mutant of R-1 to R-4 (`evidence/verify/iteration-2-*.txt`). In the e2e row, `make_forge` resolves the wrapper beside `framework_update_issue.py`, which is the stub. So without the hold, step 3 would reach the stub, which exits 1, and the oracle (exit 11 with `held v2026.01.06: rolled-back`) would fail.
- E2E: `test_a_reverted_merge_held_by_the_lock_files_no_issue` runs design § End-to-end check steps 1 to 4. It uses the real check and the real `file` as child processes, against real git with a bare `origin`, no network and no credential. It sits beside the unchanged `test_a_record_of_the_update_steps_is_kept`.

## Coverage

| Criterion | Test(s) in the diff (module::row) | Status |
|---|---|---|
| AC-1.1 | check::`test_decide_holds_the_locked_tag` (Hypothesis), `test_the_rolled_back_line_and_exit_status`, `test_check_answers_held_from_the_working_tree_lock` (8 records x throttled/listed); e2e scenario 9 step 1 | COVERED |
| AC-1.2 | check::`test_listing_records_rolled_back` (bytes equal `record_bytes`); e2e step 1 | COVERED |
| AC-1.3 | check::`test_hold_read_starts_no_process` (processes equal to the no-lock call; opens limited to the lock; sockets refused) | COVERED |
| AC-2.1 | issue::`test_file_records_rolled_back_for_trunk_hold[trunk-lock-holds-the-tag]` (`forge.calls == []`, record, line, exit 11); e2e step 3 | COVERED |
| AC-3.1 | commands::`test_rollback_commits_revert_and_hold`, `test_rollback_after_rollback_keeps_both_holds`, `test_rollback_keeps_first_parent_holds` | COVERED |
| AC-3.2 | commands::`test_plan_rollback_names_hold`, `test_apply_rollback_writes_hold` | COVERED |
| AC-3.3 | commands::`test_rollback_refusals_leave_the_tree`, `test_rollback_refuses_merges_without_lock_or_release`, `test_rollback_conflict_restores`, `test_rollback_failure_after_revert_restores`; git::`test_revert_merge_raises_on_other_exits` | COVERED |
| AC-3.4 | commands::`test_rollback_option_refuses_a_tag_not_older` (plan and apply, equal and newer tag) | COVERED |
| AC-4.1 | verifying::`test_check_history` (literal + Hypothesis), `test_check_history_without_previous`; commands::`test_verify_names_unheld_rollback` (20; 0 on the verb's commit; 1 with a missing source, line kept) | COVERED |
| AC-4.2 | commands::`test_verify_history_without_parent_or_lock`, `test_verify_history_with_unreadable_previous_lock` | COVERED |
| AC-4.3 | commands::`test_verify_history_is_isolated` | COVERED |
| AC-5.1 | check::`test_decide_without_a_matching_hold_is_unchanged` (Hypothesis), `test_the_decision_is_unchanged_by_a_hold_it_does_not_match`, `test_hold_read_starts_no_process[a-lock-holding-older-tags]` | COVERED |
| AC-5.2 | lock::`test_held_after`; commands::`test_apply_keeps_newer_holds_only`, `test_apply_rollback_keeps_newer_holds` | COVERED |
| UB-1 | unchanged `test_file_records_skipped_for_closed_issue_of_tag` and e2e `test_a_record_of_the_update_steps_is_kept`; check::`test_a_rolled_back_record_is_read_and_never_kept`; the AC-5.1 property draws `skipped` records | COVERED |
| UB-2 | unchanged `take`, `hold-check`, `hold`, `release` rows | COVERED |
| UB-3 | commands::`test_rollback_moves_no_tag` (both verbs exit 0, tag refs of project and cache equal) | COVERED |
| UB-4 | unchanged suites and `test_plan_refuses_older_tag`; `test_rollback_option_refuses_a_tag_not_older` (plan without `--rollback`); issue::`test_file_records_rolled_back_for_trunk_hold` no-hold worlds equal to the no-lock world; check lock variants equal to no lock | COVERED |
| UB-5 | unchanged `test_lock_holds_no_url_or_hex`, `test_render_is_byte_stable`; lock::`test_render_lock_writes_holds_sorted_once_and_only_when_held`, `test_lock_with_holds_keeps_format_and_checksums` | COVERED |
| UB-6 | unchanged `test_verify_offline_no_process_no_socket`; commands::`test_verify_offline_reads_no_history` | COVERED |
| UB-7 | every named suite collected by the CI `verify` `tests` leg and the `installer-e2e` job; no assertion removed or relaxed (above); verdict pending (C1) | COVERED |

COVERED 20, GAP 0.

Verdict: READY
A+B = 0
