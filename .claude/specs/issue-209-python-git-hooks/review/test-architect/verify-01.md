# Test architect — VERIFY 01 (diff 678a13c..fee74db, PR 218, issue 209)

Delta answer: every AC-n and UB-n still has a committed test that can fail, and all of them ran green at fee74db.
DL-019, DL-023, DL-024 and the merge weakened no row:
- DL-019: `EACH_CATEGORY` still deletes a managed locked file that the target keeps (`fx.UTIL_TARGET`), with its plan
  oracles. UB-8 keeps its own rows.
- DL-023: `own` is outside AC-1.x. `write_all` and `apply_changes` still call `enable_tracked_hooks`.
- DL-024: only issue 170's fixture gains the hooks row. E2E keeps the shipped `layout.json`.
- Merge: the trunk's `HOOKS_PATH_KEY` and `CONFIG_COMMAND` have the same values. The Rule 8 rows "Part 2.2 items 1, 2,
  4" (with `absent`) and "Part 2.3 core.hooksPath" hold. `hook_interpreter`, the hooks and setup rows of `layout.json`,
  and update.txt step 3 are untouched between 28e41ef and fee74db.
- The diff's tests hold no skip, no xfail and no mark filter. The red captures fail on assertions (wave 1: 70, wave 2:
  53, wave 3: 13 plus 2 e2e).

Runs. CI is run 52954935867 at fee74db (evidence/regress): `verify (tests)` 10809 passed on ubuntu, and
`installer-e2e` 28 passed on ubuntu and on windows, with `e2e_git_hooks.py ....` in each. L is this lane's Windows run
of a clean `git archive fee74db` export, in two batches: 229 passed and 156 passed. Batch 1 also failed
`test_layout_matches_setup_prompts`, because the export had no git index; batch 2 ran it again after `git add -A` and
it passed. Branches for one OS ran on that OS: letter case and `.exe` in L, the POSIX execute bits in CI.

### C1 — A concurrent mutation run is editing the shared worktree
Severity: C
Location: worktree `.claude/worktrees/issue-209`
Defect: tracked files keep gaining uncommitted, changing edits. Observed:
- `no_commit` compares against `"never-matches"`.
- Part 2.3 of setup-claude.txt reads "The operator runs `bash scripts/setup-hooks.sh`".
- `enable_tracked_hooks` does `return` on error.

This lane's two runs inside the worktree failed 8 to 30 rows under these edits.
Material-because: regression. A capture or commit taken there now records mutated code.
Proposed-edit: none to the spec. When the mutation run ends, run `git -C .claude/worktrees/issue-209 checkout -- .`
and re-read `git status` before the next capture or commit.

### C2 — F.1 is unticked although its evidence exists
Severity: C
Location: tasks.md § Final F.1
Defect: F.1 is `- [ ]`, but evidence/regress/ci-52954935867-fee74db.txt holds `installer-e2e` success on both
runners for fee74db.
Material-because: AC-4.1 (its merge condition is met but not recorded).
Proposed-edit: tick F.1 citing that capture.

## Coverage

Key: SH src/payload/test/test_setup_hooks.py, GG src/hooks/tests/test_gate_git_hooks.py, GH test/test_git_hooks.py,
TX test/test_git_hooks_texts.py, IC src/payload/test/test_framework_installer_commands.py, E2E
test/e2e_installer/e2e_git_hooks.py, RA test/test_framework_root_agreement.py, IM test/test_install_mode_texts.py,
BY src/hooks/tests/test_bypass_spellings.py, HI src/hooks/tests/test_hook_interpreter.py, LY
test/test_framework_install_layout.py. Every row is green in L and CI, and every E2E row in CI on both runners.

| ID | Test (node ids) | Status |
|---|---|---|
| AC-1.1 | IC::test_install_enables_the_tracked_hooks; E2E::test_clone_a_set_up_by_install_commits_and_pushes_through_the_tracked_hooks | COVERED |
| AC-1.2 | IC::test_apply_enables_the_tracked_hooks | COVERED |
| AC-1.3 | SH::test_enable_makes_githooks_effective_whatever_the_foreign_value (Hypothesis); SH::test_the_command_line_sets_the_local_value_and_prints_its_lines | COVERED |
| AC-1.4 | SH::test_a_worktree_value_fails_the_setup_step_naming_value_and_scope | COVERED |
| AC-1.5 | TX::test_part_2_3_has_the_setup_agent_run_the_setup_step, test_no_sentence_affirms_running_the_retired_script | COVERED |
| AC-1.6 | TX::test_update_step_3_runs_the_staged_setup_step | COVERED |
| AC-2.1 | GG::test_the_gate_repairs_and_names_what_it_replaced (3); E2E::test_clone_b_repaired_at_session_start_commits_and_pushes_through_the_tracked_hooks | COVERED |
| AC-2.2 | GG::test_the_gate_reports_a_write_git_refuses_and_changes_nothing, test_the_gate_reports_a_worktree_value_that_outranks_the_write | COVERED |
| AC-2.3 | GG::test_the_gate_is_silent_where_the_value_resolves (6), test_the_gate_is_silent_in_a_linked_worktree | COVERED |
| AC-3.1 | GH::test_both_templates_are_byte_identical, test_each_template_parses_as_python_3_9, test_each_template_imports_only_the_standard_library; TX::test_the_row_ships_in_the_shared_tree[githooks] | COVERED |
| AC-3.2 | SH::test_the_setup_step_imports_only_the_standard_library; TX::test_the_row_ships_in_the_shared_tree[setup_hooks]; LY::test_layout_matches_setup_prompts | COVERED |
| AC-3.3 | TX::test_no_row_installs_a_shell_script_as_a_hook_or_the_setup_step (2) | COVERED |
| AC-3.4 | GH::test_the_first_line_starts_the_hook_interpreter; GG::test_the_gate_looks_up_the_hook_interpreter_name; HI::test_the_resolver_resolves_only_the_names_given | COVERED |
| AC-3.5 | GG::test_the_gate_names_a_hook_interpreter_that_is_not_usable (4) | COVERED |
| AC-3.6 | GG::test_the_gate_looks_up_the_hook_interpreter_name, test_the_gate_repairs_and_names_what_it_replaced | COVERED |
| AC-4.1 | TX::test_no_githooks_template_starts_a_shell, test_the_retired_setup_template_is_gone, test_no_row_installs_the_retired_script; CI installer-e2e | COVERED |
| AC-4.2 | TX::test_no_shipped_file_names_the_retired_script, test_update_names_the_retired_script_only_as_obsolete | COVERED |
| AC-4.3 | IC::test_update_replaces_the_bash_hooks | COVERED |
| AC-5.1 | E2E::test_clone_a_..., test_git_never_chose_the_foreign_hooks | COVERED |
| AC-5.2 | E2E::test_clone_b_... (the repaired line names `global`) | COVERED |
| AC-5.3 | E2E::test_the_foreign_value_stays_set_and_no_judged_command_bypasses_the_hooks | COVERED |
| UB-1 | GH::test_pre_commit_runs_the_stage_with_the_venv_pre_commit, test_pre_commit_takes_venv_scripts_pre_commit_exe_before_venv_bin_pre_commit | COVERED |
| UB-2 | GH::test_pre_push_reads_a_standard_input_larger_than_a_pipe_buffer, test_pre_push_runs_the_type_check_and_the_suite_only_under_the_outage_marker (5) | COVERED |
| UB-3 | RA::test_pre_commit_takes_the_venv_and_the_config_the_record_names, test_pre_push_in_outage_mode_takes_the_work_tree_config_before_the_roots | COVERED |
| UB-4 | GH::test_no_venv_pre_commit_fails_the_commit, test_no_venv_python_fails_the_push, test_venv_python_without_pre_commit_warns_and_skips_the_type_check | COVERED |
| UB-5 | RA::test_pre_commit_agrees_with_the_launcher_and_both_resolvers (Hypothesis), test_pre_push_refuses_a_record_naming_a_missing_directory | COVERED |
| UB-6 | SH::test_the_local_value_serves_each_worktree_from_its_own_githooks; GH::test_a_linked_worktree_with_no_record_runs_the_main_checkouts_venv | COVERED |
| UB-7 | TX::test_the_hooks_row_stays_executable, test_part_2_2_commits_the_hooks_executable; SH::test_enable_sets_the_execute_bits_only_on_posix | COVERED |
| UB-8 | SH::test_no_githooks_fails_the_setup_step_naming_the_path; GG::test_the_gate_reports_a_missing_githooks | COVERED |
| UB-9 | BY::test_bypass_spelling_is_refused, test_non_bypass_is_allowed[python scripts/setup_hooks.py] | COVERED |
| UB-10 | SH::test_a_no_commit_install_is_left_untouched; GG::test_the_gate_leaves_a_no_commit_install_untouched; IM::test_rule_8_has_a_row_for_each_diverging_step | COVERED |
| UB-11 | GG::test_the_gate_does_not_judge_outside_git, test_the_gate_does_not_judge_a_subdirectory_of_a_work_tree, test_the_selftest_passes_with_the_gate_installed | COVERED |
| UB-12 | IC::test_plan_and_plan_only_write_no_git_config (a twin `install` as control) | COVERED |

Verdict: TEST-READY (0 A, 0 B, 2 C, 0 D; 33 COVERED, 0 GAP)
