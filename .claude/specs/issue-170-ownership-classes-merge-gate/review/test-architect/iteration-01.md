# Test architect: design, iteration 01

### A1 - The engine-constants pin sits in the vendored hook suite
Severity: A
Location: design.md § Testing Strategy "The gate", `test_gate_names_the_lock_fields_the_engine_writes`
Defect: It loads the engine by path from `src/hooks/tests/`, which every project runs as `.claude/hooks/tests/` (`run_checks.py` `hook_suite_argv`), where `src/payload/` does not exist.
Material-because: regression: every project's hook-suite check goes red (UB-10).
Proposed-edit: move the bullet into a new `test/` module, where `test/test_kiro_hook_commands.py` lives for this reason.

### B1 - The overlays of the merge base are untested
Severity: B
Location: design.md § Testing Strategy `test_apply_merges_a_merged_file`
Defect: No test merges a file whose lock records an overlay, so a base built without overlays passes.
Material-because: AC-3.2 "base ... includes the file's recorded overlays" is untested.
Proposed-edit: add "a merged file whose recorded digest includes a `replace` overlay, changed on both sides; the result holds both changes and the replacement".

### B2 - Overlays in `verify`'s release half are untested
Severity: B
Location: design.md § Testing Strategy `test_apply_applies_overlays`
Defect: No test runs `verify` without `--offline` on a lock with an overlay, so `release_report` without `overlaid` passes.
Material-because: AC-7.2 is untested for `verify`.
Proposed-edit: append "then `verify` with the source exits 0 and names no overlaid path".

### B3 - The classes of the lock `apply` writes are untested
Severity: B
Location: design.md § Testing Strategy `test_plan_acts_by_locked_class`
Defect: Only `install`'s classes are asserted, and D15 changes no row's class, so an `apply` copying the old lock's class passes.
Material-because: AC-1.1 and AC-1.2 are untested for `apply`.
Proposed-edit: append "; the lock `apply` then writes gives the path `managed`, the target row's class, and a class to every `files` and `framework_entries` key".

### B4 - The round-trip generator draws locks D1 refuses
Severity: B
Location: design.md § Correctness Properties AC-1.1, AC-7.1
Defect: "a class from `CLASSES` for each" file draws `structured` for a `files` key, which D1 refuses, so `render_lock` raises on a correct engine.
Material-because: the one test of AC-1.1 and AC-7.1 cannot pass.
Proposed-edit: "files classed from `CLASSES` but `structured`; `framework_entries` keys among D3's paths, classed `structured` or `project`; reasons for exactly the `project` paths".

### B5 - New tests are not specified red on an assertion
Severity: B
Location: design.md § Testing Strategy preamble
Defect: Only engine tests load in the body; hook tests import gates at module level (`test_gate_filing.py`), so the gate test is red on an ImportError, which `adversarial-verifier.md` refutes.
Material-because: prompt.md "Tests written test-first" fails for AC-8.2 to AC-8.5.
Proposed-edit: append "A new file or name is read only after an assertion naming it; the gate loads by path in the test body, as `test/test_kiro_hook_commands.py` loads `kiro_hooks.py`."

### B6 - A pin's project-gate assertion becomes vacuous
Severity: B
Location: design.md § Testing Strategy "Pins that gain"
Defect: `test_registration_matcher_is_the_union_of_the_gates_tools`'s project gate names `Write` and `Edit`, which the new gate already adds, so the union assertion cannot fail on its join.
Material-because: UB-10: the assertion can no longer fail.
Proposed-edit: append "Its project gate names a tool no framework gate names (`WebFetch`), and the union assertion names it."

### B7 - A pin the change breaks is not named
Severity: B
Location: design.md § Testing Strategy "Pins that gain"
Defect: `test_framework_installer_planning.py::test_categories_match_clauses` asserts `Category` holds exactly the four `CATEGORY_WORDS`; D5's `MERGE` fails it.
Material-because: UB-10: each pin change must be a named gain.
Proposed-edit: add "`test_categories_match_clauses`: `CATEGORY_WORDS` gains `merge` after `remove`, and loses nothing."

### B8 - UB-2's installer half has no test
Severity: B
Location: design.md § Acceptance Criteria Mapping UB-2
Defect: "existing installer suites" hold no project gate or `hooks.config.json` (`TREE_PROJECT_FILES`), so nothing can fail on them.
Material-because: UB-2 is not protected.
Proposed-edit: "`test_apply_skips_seeded_and_project_files`: the project also holds `.claude/hooks/gate_project_check.py` and `.claude/hooks/hooks.config.json`; `install`, `plan` and `apply` leave both byte-for-byte."

### C1 - AC-9.1's capture is a probe (`proportionality.md`): the verifier quotes the search row instead.
### C2 - Properties AC-7.2: generate values without `{{name}}`, else "no `{{name}}` remains" is false.
### C3 - D15: join fixture paths from an existing directory and a name, as `e2e_installer.py` does (`test/test_layout.py`).
### C4 - `test_apply_restores_a_kiro_rewrite`: add a CR LF backup (AC-6.1).

## Coverage

Names drop `test_`. T = `category_table_per_class`; S = `apply_skips_seeded_and_project_files`; O = `allows_every_other_call`; R = round-trip property; E = `e2e_ownership_classes.py` in `installer-e2e`, both runners.

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | R; `install_records_a_class_per_file`; E | GAP (B3, B4) |
| AC-1.2 | `install_records_a_class_per_file`, `apply_keeps_project_class_and_reason` | GAP (B3) |
| AC-1.3 | T; `plan_acts_by_locked_class` | COVERED |
| AC-1.4 | `layout_matches_setup_prompts` | COVERED |
| AC-1.5 | `read_lock_refuses_unknown_class_or_kind`; property | COVERED |
| AC-2.1, AC-2.2 | T; `apply_follows_plan`; E | COVERED |
| AC-3.1 | T; `merge_prints_after_remove_before_changed` | COVERED |
| AC-3.2 | `merge_file_clean_and_conflict`, `apply_merges_a_merged_file`; E | GAP (B1) |
| AC-3.3 | `apply_leaves_a_conflict`, `…_base_is_not_recorded` | COVERED |
| AC-3.4 | T | COVERED |
| AC-3.5 | `STEP_4_TABLE_ROWS`, `STEP_5_MERGE_WRITTEN`, `STEP_5_CONFLICT_MERGED` | COVERED |
| AC-4.1 | union property; `apply_unions_structured_files`; E | COVERED |
| AC-4.2 | `missing_copy_holds_no_entry`, `formatting_alone_is_no_change`; E | COVERED |
| AC-4.3 | `apply_unions_structured_files` | COVERED |
| AC-5.1 | `install_keeps_an_existing_seeded_file`; S; T; E | COVERED |
| AC-5.2 | S; T; E | COVERED |
| AC-5.3 | `own_records_project_and_reason` | COVERED |
| AC-5.4 | `own_refusals` | COVERED |
| AC-6.1 | `apply_restores_a_kiro_rewrite`; T; E | COVERED |
| AC-6.2 | `tolerant_without_matching_backup_is_managed`; T | COVERED |
| AC-7.1 | R | GAP (B4) |
| AC-7.2 | the overlays module tests; `apply_applies_overlays` | GAP (B2) |
| AC-7.3 | `overlay_that_does_not_apply`, `…_leaves_the_path`; T | COVERED |
| AC-8.1 | dispatcher matcher pin; `every_descriptor_runs_pre_tool_use_for_fs_write` | COVERED |
| AC-8.2 | `judges_by_the_containing_worktree`, `reftable_head_is_asked_of_git`; E | COVERED |
| AC-8.3 | `refuses_a_managed_path_off_an_update_branch`, `judged_decision_blocks`; E | COVERED |
| AC-8.4 | `message_names_the_path_and_both_routes`; E | COVERED |
| AC-8.5 | O, `unreadable_lock_is_allowed`; E | COVERED |
| AC-9.1 | search output (C1) | COVERED |
| AC-10.1 to AC-10.5 | E | COVERED |
| UB-1 | O; E | COVERED |
| UB-2 | O (project gate) | GAP (B8) |
| UB-3 | T; existing planning and commands tests | COVERED |
| UB-4 | `install_records_a_class_per_file`, `lock_without_class_records_renders_today` | COVERED |
| UB-5 | `test/test_gate_toolchain_paths.py` | COVERED |
| UB-6 | `verify_skips_…_project`, `verify_offline_no_process_no_socket` | COVERED |
| UB-7 | `tolerant_without_matching_backup_is_managed`; `STEP_5_VERBATIM_DESCRIPTORS` | COVERED |
| UB-8 | `merge_git_calls_are_isolated`, `apply_commits_nothing` | COVERED |
| UB-9 | `status_prints_tag_and_paths`, `status_reads_only_lock` | COVERED |
| UB-10 | CI `verify`, `installer-e2e` | GAP (A1, B6, B7) |

45 criteria: 38 COVERED, 7 GAP.

Verdict: NOT-READY
A+B = 9
