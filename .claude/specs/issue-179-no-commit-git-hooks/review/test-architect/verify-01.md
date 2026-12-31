# Test architect: issue #179, VERIFY 01 (f4adca0..2bcea0b)

Verdict: TEST-READY (0 A, 0 B). COVERED 46, GAP 0.

## Findings

No A or B finding.

C1: The captures under `evidence/` were taken on Windows, before the rebase onto f4adca0. Two oracles hold on Linux only, and no capture shows them green yet: AC-2.4's file without the execute bit, and AC-2.7's `/bin/sh` retry. `test/test_companion_texts.py`, re-pinned in 497717a, has no capture either. CI run 53005669874 on 2bcea0b gives the verdict for all three, and T-14 reads it. When read through the wrapper, the run was `in_progress`. Nothing needs editing.

## Checks that hold

- Every row of design § Correctness Properties exists at 2bcea0b under its own name, with the design's oracle. Each no-commit row fails in `evidence/red/wave-1.txt` or `wave-2.txt`. All 123 failures there are `AssertionError`, and none is an import or collection error.
- The diff adds no `skip`, `skipif`, `xfail` or `importorskip`. It removes two tests: `test_a_no_commit_install_is_left_untouched` and `test_the_gate_leaves_a_no_commit_install_untouched`. Both held the old rule that a no-commit install is left untouched (#209). T-2, T-3 and design § "Existing tests that change" retire that rule.
- The #209 hook rows gain only `install_record`, which runs each with no record and under `committed`. Their oracles do not change (UB-1). The `resolves` rows gain only `hooks=`. The `INTERPRETER_LINE` pin and `SKIP_ISSUES` change only as the spec says (AC-5.4, AC-7.4).
- These files are not in the diff: `test_framework_root_agreement.py`, `test_git_hooks_texts.py`, `test_run_checks.py`, `run_checks.py` and `framework_installer/commands.py`.
- The tests come first. e9cabc5 and d8cd3bb add them. The IMPL commits 9809f48 and 45ceade change no test file. Only two commits change tests after that: 497717a, which updates Rule 8's exact pin to the rows of C7 (DL-023), and 2bcea0b, which adds one type annotation.
- Each capture runs the modules its tasks name. Wave 1 runs T-2, T-3 and T-4, plus `test_framework_installer_commands.py`, `test_git_hooks.py`, `test_framework_root_agreement.py` and `e2e_git_hooks.py`. Wave 2 runs T-8, T-9 and T-10, plus `test_framework_root_agreement.py`, `test_git_hooks_texts.py` and `e2e_git_hooks.py`. Every green group exits 0.
- T-14: `installer-e2e` runs `test/e2e_installer` (`python_files = e2e_*.py`) on `ubuntu-latest` and `windows-latest`. `report` needs that job. The e2e judges each command only after it reads `core.hooksPath` as the framework hook directory, and with no `-c` and no `--no-verify`.
- The C1 of design iteration 04 (the received push's base) is the `a-mirror-copy-started-in-the-git-directory` row.

## Coverage

| ID | Test(s) at 2bcea0b | Status |
|---|---|---|
| AC-1.1 | no_commit_setup_places_both_hooks | COVERED |
| AC-1.2 | no_commit_setup_records_whatever_value_it_replaces (property); _records_an_empty_global_value; a_failed_record_write_leaves_the_value | COVERED |
| AC-1.3 | no_commit_setup_writes_the_absolute_value; e2e setup row | COVERED |
| AC-1.4 | no_commit_setup_reports_a_value_read_back_that_does_not_resolve | COVERED |
| AC-1.5 | no_commit_setup_run_again_keeps_the_chain_record | COVERED |
| AC-1.6 | no_commit_setup_writes_nothing_in_the_work_tree; e2e setup row | COVERED |
| AC-1.7 | no_commit_setup_without_a_hook_source_names_the_option; a_missing_source_hook_fails_naming_it | COVERED |
| AC-1.8 | no_commit_setup_refuses_a_worktree_value_before_any_write | COVERED |
| AC-1.9 | no_commit_setup_mirrors_the_chained_hook_names; a_failed_mirror_copy_writes_no_chain_record; e2e | COVERED |
| AC-2.1 | the_chained_directory_follows_the_chain_record (7 rows); both_chained_directory_rules_agree; e2e | COVERED |
| AC-2.2 | no_commit_hooks_pass_their_standard_input_byte_for_byte; e2e push row | COVERED |
| AC-2.3 | a_failing_chained_hook_fails_the_hook_with_its_status; e2e | COVERED |
| AC-2.4 | a_missing_or_ignored_chained_hook_chains_nothing (5 rows, `ON_WINDOWS` branch) | COVERED |
| AC-2.5 | the_first_line_names_the_interpreter_as_git_for_windows_reads_it (12); path_lookup_searches_absolute_path_entries_only; an_interpreter_not_on_path_fails_naming_it | COVERED |
| AC-2.6 | a_malformed_record_fails_the_hook_naming_it (9 + 3); the_copied_record_constants_equal_their_sources | COVERED |
| AC-2.7 | a_chained_hook_without_a_shebang_runs_through_sh (Linux oracle in CI, C1) | COVERED |
| AC-2.8 | a_mirror_copy_chains_its_own_name_only; e2e commit row | COVERED |
| AC-3.1 | AC-2.1's rows (`recorded() == []`); e2e commit row | COVERED |
| AC-3.2 | no_commit_hooks_write_nothing_in_the_work_tree; e2e | COVERED |
| AC-3.3 | no_commit_hooks_need_no_secrets_baseline (none, not JSON) | COVERED |
| AC-4.1 | no_commit_pre_push_runs_the_full_checks_as_a_local_run; AC-2.4 rows; e2e | COVERED |
| AC-4.2 | red_full_checks_refuse_the_push_as_a_local_run (3 rows) | COVERED |
| AC-4.3 | no_commit_pre_push_runs_the_full_checks_as_a_local_run; e2e | COVERED |
| AC-4.4 | a_missing_venv_python_or_check_script_fails_the_push (3 rows, Rule 8 pip words) | COVERED |
| AC-4.5 | no_commit_pre_push_reads_no_outage_marker | COVERED |
| AC-5.1 | session_start_is_silent_where_the_framework_hooks_are_enabled (main, linked) | COVERED |
| AC-5.2 | session_start_replaces_and_records_a_rewritten_value (3); a_failed_record_write_leaves_the_value; e2e husky | COVERED |
| AC-5.3 | session_start_reports_missing_framework_hooks (3); _a_no_commit_write_git_refuses; _a_value_read_back_that_does_not_resolve | COVERED |
| AC-5.4 | the_gate_passes_on_a_no_commit_repair; the_gate_names_the_interpreter_for_a_no_commit_install (2) | COVERED |
| AC-5.5 | session_start_refuses_a_worktree_value_before_any_write | COVERED |
| AC-5.6 | session_start_adds_missing_mirror_copies | COVERED |
| AC-6.1 | a_linked_worktree_runs_the_same_no_commit_hooks; e2e linked row | COVERED |
| AC-6.2 | no_commit_setup_from_a_linked_worktree_uses_the_same_directory; AC-5.1 linked row | COVERED |
| AC-7.1 | rule_8_has_a_row_for_each_diverging_step (hook files, Part 2.3) | COVERED |
| AC-7.2 | rule_8_has_a_row_for_each_diverging_step (Part 2.3 phrases) | COVERED |
| AC-7.3 | rule_8_has_a_row_for_each_diverging_step (items 3, 5a; items 5b, 14) | COVERED |
| AC-7.4 | every_row_of_rule_8_takes_one_branch; no_cell_of_rule_8_names_issue_179; no_text_says_the_gate_skips_a_no_commit_install | COVERED |
| AC-7.5 | the_hooks_path_refusal_names_no_hooks_directory (2) | COVERED |
| UB-1 | #209 hook rows × {no record, committed}; AC-2.8's committed start | COVERED |
| UB-2 | a_committed_install_ignores_the_hook_source; #209 rows | COVERED |
| UB-3 | the_installer_call_skips_a_no_commit_install; test_framework_installer_commands.py | COVERED |
| UB-4 | no_commit_pre_push_takes_the_full_checks_from_the_recorded_root; _refuses_an_unusable_root_record; test_framework_root_agreement.py | COVERED |
| UB-5 | an_unreadable_record_fails_both_forms_and_writes_nothing (unchanged) | COVERED |
| UB-6 | unchanged DIVERGING_STEPS rows; RULE_8_TEXT exact pin; test_git_hooks_texts.py, test_run_checks.py | COVERED |
| UB-7 | test_bypass_spellings.py refused spellings (unchanged), ALLOWED with `--hook-source` | COVERED |
| UB-8 | session_start_does_not_judge_*; the_gate_does_not_judge_*; the_selftest_passes_with_the_gate_installed (unchanged) | COVERED |

TEST-READY (0 A, 0 B)
