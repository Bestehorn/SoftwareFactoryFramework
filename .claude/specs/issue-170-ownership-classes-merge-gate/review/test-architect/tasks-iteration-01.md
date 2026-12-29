# Test architect: tasks, iteration 01

## Findings

### B1 - Wave 5's run leaves out the suites that read the texts 5.4 and 5.6 edit
Severity: B
Location: tasks.md § Wave 5 (run command; tasks 5.4, 5.6)
Defect: 5.4 edits `prompts/update.txt` `## Task` step 5, and 5.6 edits `docs/forLLMConsumption.md`. The wave's run leaves out `test/test_framework_settings_texts.py`, which cuts `## Task` into numbered steps and reads step 5 (`STEP_HOLD = "5"`). It also leaves out the ten modules that read the map (`LLM_MAP`/`MAP`) listed below.
Material-because: unmaintainable-by-rule `post-activity.md` (rule 1, the affected tests) and the `tasks.md` preamble ("the suites that read the text are in its wave's run"). An added step-5 line that opens with a digit and a full stop, or a map phrase cut to stay under the cap, passes wave 5's green capture and surfaces only as a red CI run (regression).
Proposed-edit: append to wave 5's `run_tests.py` line: `test/test_framework_settings_texts.py test/test_framework_update_check_texts.py test/test_framework_update_command_texts.py test/test_framework_update_issue_texts.py test/test_toolchain_manifest.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py test/test_github_wrapper_contract.py test/test_github_graphql_contract.py test/test_gitlab_wrapper_contract.py test/test_gitlab_graphql_contract.py`.

### C1 - Three wave-4 assertions already pass in wave 4's red run
3.5 makes `make_plan(lock=...)` act by `lock.class_of`, `ProjectRule` and `SeededRule`. 3.7 makes `release_lock` record each file's class, and `UpdatePlan.new_lock` calls `release_lock`. So these pass before 4.3: `test_plan_acts_by_locked_class`, `test_apply_skips_seeded_and_project_files`, and the `classes` member of `update_lock_failures`. Edit: move them into 3.3, and add AC-1.3 and AC-5.2 to its `Validates:`.

### C2 - `test_merge_git_calls_are_isolated` passes when no `merge-file` runs
It also passes in wave 5's red run. Edit: append "; at least one recorded call is `merge-file`". 1.4 already pins the prefix on `merge_file`'s argv.

### C3 - Before 2.7 and 2.8, 2.3's tests fail on `FileNotFoundError`, not on an assertion
Edit the preamble to "a missing module, name or file fails on an assertion" (assert `is_file()` first, as `test_framework_install_layout.py` does).

### C4 - Smaller run omissions
1.10 changes `parse_layout`, but `test/test_framework_install_layout.py`, which parses the shipped `layout.json`, first runs in wave 3. Add it to wave 1. 4.4 writes the ledger, which `test/test_instruction_corpus_budget.py` checks. Add it to wave 4 (the tool enforces both caps).

## Checks that hold

- Split tests fail red on an assertion:
  - 3.4's `own` case: argparse exits 2, which `Engine.run_in_process` turns into status 2 against the expected 1.
  - 5.1's owned `CLAUDE.md`: its class is lost, or D1's `classes` rule refuses the lock.
  - In 2.3 and 2.4: `fx.load_installer`'s `import_checked` asserts each module file and name.
- The `merge` deferral holds. No 4.1 test asserts a merged path's bytes. Before 5.3, 5.1 fails on bytes or on the missing `conflict` line.
- Hypothesis sits only in `src/payload/test/` (1.2, 1.3, 2.1) and `test/` (1.6), and every property the design names has a task. The shipped 1.5 module uses only pytest and the standard library.
- Each run names every test file its wave writes. Each wave's files are disjoint, and at most one task per wave writes the fixtures.
- F.1 is collected by `pytest.ini` `python_files = e2e_*.py` and run by `installer-e2e` on Ubuntu and Windows.

## Coverage

Key: T = `category_table_per_class` (3.1), R = `lock_round_trips_class_records` (2.1), G = `allows_every_other_call` (1.5), K = the contract module (1.6, 2.4), E = `e2e_ownership_classes.py` in `installer-e2e` (F.1).

| Criterion | Test(s) | Task(s) | Status |
|---|---|---|---|
| AC-1.1 | R; install_records_a_class_per_file; plan_acts_by_locked_class; E | 2.1, 3.3, 4.1, F.1 | COVERED |
| AC-1.2 | row_class_is_read; read_target_reads_structured_sources; apply_keeps_project_class_and_reason | 1.1, 2.2, 3.3, 4.1, 5.1 | COVERED |
| AC-1.3 | T; plan_acts_by_locked_class | 3.1, 4.1 | COVERED |
| AC-1.4 | layout_matches_setup_prompts | 3.2 | COVERED |
| AC-1.5 | read_lock_refuses_unknown_class_or_kind; property | 2.1, 3.4 | COVERED |
| AC-2.1 | T; apply_follows_plan; E | 3.1, 4.1, F.1 | COVERED |
| AC-2.2 | T; apply_follows_plan | 3.1, 4.1 | COVERED |
| AC-3.1 | T; merge_prints_after_remove_before_changed | 3.1 | COVERED |
| AC-3.2 | merge_file_clean_and_conflict; apply_merges_a_merged_file; E | 1.4, 5.1, F.1 | COVERED |
| AC-3.3 | merge_file_...; apply_leaves_a_conflict; ..._base_is_not_recorded | 1.4, 5.1 | COVERED |
| AC-3.4 | T | 3.1 | COVERED |
| AC-3.5 | STEP_4_TABLE_ROWS, STEP_5_MERGE_WRITTEN, STEP_5_CONFLICT_MERGED | 5.2 | COVERED |
| AC-4.1 | union property; union_keeps_project_text_in_place; entries pins; apply_unions_structured_files; E | 1.3, 2.2, 2.3, 5.1, F.1 | COVERED |
| AC-4.2 | union property; customised_..., unparsable_...; apply_leaves_a_customised_structured_file | 1.3, 5.1 | COVERED |
| AC-4.3 | apply_unions_structured_files; apply_keeps_project_... | 5.1 | COVERED |
| AC-5.1 | T; install_keeps_an_existing_seeded_file; apply_skips_...; E | 3.1, 3.3, 4.1, F.1 | COVERED |
| AC-5.2 | T; apply_skips_seeded_and_project_files; E | 3.1, 4.1, F.1 | COVERED |
| AC-5.3 | own_records_project_and_reason | 3.3 | COVERED |
| AC-5.4 | own_refusals | 3.3 | COVERED |
| AC-6.1 | T; apply_restores_a_kiro_rewrite; E | 3.1, 4.1, F.1 | COVERED |
| AC-6.2 | T; tolerant_without_matching_backup_is_managed | 3.1, 4.1 | COVERED |
| AC-7.1 | R | 2.1 | COVERED |
| AC-7.2 | overlay properties and examples; apply_applies_overlays | 1.2, 4.1 | COVERED |
| AC-7.3 | overlay_that_does_not_apply; T; ..._leaves_the_path | 1.2, 3.1, 4.1 | COVERED |
| AC-8.1 | dispatcher pins; every_descriptor_runs_pre_tool_use_for_fs_write | 1.7, 1.8 | COVERED |
| AC-8.2 | judges_by_the_containing_worktree; reftable_head_is_asked_of_git; E | 1.5, F.1 | COVERED |
| AC-8.3 | refuses_a_managed_path_off_an_update_branch; judged_decision_blocks; E | 1.5, F.1 | COVERED |
| AC-8.4 | message_names_the_path_and_both_routes; E | 1.5, F.1 | COVERED |
| AC-8.5 | G; K; E | 1.5, 1.6, 2.4, F.1 | COVERED |
| AC-9.1 | memory_compile.py search, red then green | 4.2 | COVERED |
| AC-10.1 | E: framework and project | F.1 | COVERED |
| AC-10.2 | E: steps 1 to 4 | F.1 | COVERED |
| AC-10.3 | E: step 5 oracles | F.1 | COVERED |
| AC-10.4 | E: step 6, exit 2 then 0 | F.1 | COVERED |
| AC-10.5 | installer-e2e, both runners | F.1 | COVERED |
| UB-1 | G (update branch); E | 1.5, F.1 | COVERED |
| UB-2 | G (project gate); project_gates_and_hooks_config_survive | 1.5, 4.1 | COVERED |
| UB-3 | layout_without_new_members_reads_as_today; T; existing rows | 1.1, 3.1, 4.1 | COVERED |
| UB-4 | lock_without_class_records_renders_today; install_records_... | 2.1, 3.3 | COVERED |
| UB-5 | test_gate_toolchain_paths.py unchanged | 1.9 | COVERED |
| UB-6 | verify_skips_merged_structured_seeded_project; verify_offline_no_process_no_socket | 3.3 | COVERED |
| UB-7 | tolerant_without_matching_backup_is_managed; STEP_5_VERBATIM_DESCRIPTORS | 4.1, 5.2 | COVERED |
| UB-8 | merge_file_... prefix; merge_git_calls_are_isolated; apply_commits_nothing | 1.4, 4.1, 5.1 | COVERED |
| UB-9 | status_prints_tag_and_paths, status_reads_only_lock | 3.3 | COVERED |
| UB-10 | dispatcher pins; categories_match_clauses; lock members; e2e_installer.py | 1.7, 1.9, 3.1, 3.3, 4.1, F.1 | COVERED |

45 criteria: 45 COVERED, 0 GAP.

Verdict: NOT-READY
A+B = 1
