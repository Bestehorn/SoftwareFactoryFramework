# Test architect: design, iteration 02 (delta)

## Closure of iteration 01

| Id | Status | Revised text |
|---|---|---|
| A1 | CLOSED | "`test/test_gate_framework_paths_contract.py` (new, not shipped)"; `test` is in `pyproject.toml` `testpaths`, and no `layout.json` row has a `test/` source |
| B1 | CLOSED | "a merged file whose recorded digest includes a `replace` overlay, changed on both sides, holds both changes and the replacement" |
| B2 | CLOSED | "then `verify` with the source exits 0 and names no overlaid path" |
| B3 | CLOSED | "the lock `apply` then writes gives the path `managed`, the target row's class" |
| B4 | CLOSED | "`files` keys take a class from `CLASSES` other than `structured`" |
| B5 | CLOSED | "A new module or name is read only after an assertion naming it" |
| B6 | CLOSED | "Its project gate names `WebFetch`, which no framework gate names"; no `src/hooks/gate_*.py` names `WebFetch` |
| B7 | CLOSED | "`CATEGORY_WORDS` gains `merge` after `remove`"; `category_order_failures` compares the whole sequence |
| B8 | CLOSED | "`test_project_gates_and_hooks_config_survive`"; the fixture maps `src/hooks/` to `CLAUDE_HOOKS_TARGET`, so it can fail |
| C1 to C4 | applied | the verifier's quoted row; values without `{{name}}`; joined e2e paths; "a CR LF backup" |

The pins are equivalent or stronger, and each goes red on an assertion. `_present_in_order` checks a subsequence, so
`framework-paths` only adds to it. `test_a_project_gate_joins_the_event_without_a_second_registration` still fails on
its join, because its exit 2 comes from the project gate's `TODO` rule.

## New findings

### N1 - The `apply` half of the restated AC-4.2 is untested
Severity: B
Location: design.md § Testing Strategy `test_framework_installer_commands.py`; § Acceptance Criteria Mapping AC-4.2
Defect: `test_customised_framework_entry_is_left_to_merge` and `test_unparsable_copy_raises_entries_error` are unit tests of `structured.py` and check only the outcome. No test runs `apply` on such a copy. So an `apply` that writes over the copy passes, and so does a new lock that leaves the path out of `left_to_merge` (D1's widened rule, D10).
Material-because: AC-4.2 "`apply` SHALL leave such a file byte-for-byte as it was, and SHALL record it as left to the update run's merge" has no test.
Proposed-edit: add "`test_apply_leaves_a_customised_structured_file`: a `CLAUDE.md` with a tailored `## Always` section, and a `.claude/settings.json` that is not JSON. `plan` names both `changed since install`, `apply` leaves both byte-equal, and the new lock lists both in `left_to_merge` and records both in `framework_entries`". Name it in the AC-4.2 row.

### N2 - No case tells the highest-numbered Kiro backup apart
Severity: B
Location: design.md § Testing Strategy `test_apply_restores_a_kiro_rewrite`, `test_tolerant_without_matching_backup_is_managed`
Defect: The only numbered backup is `<path>.bak.1`. An engine that reads `.bak.1` when it is present, or the lexically last `.bak.*` name, passes both tests. Yet each restore puts back a V2 descriptor, which Kiro rewrites again (DL-002). From the third rewrite on, `.bak.2` is the newest backup, and `.bak.10` sorts before `.bak.9`.
Material-because: AC-6.1 and AC-6.2 depend on the glossary's "the highest-numbered `<path>.bak.<n>`", which is tested for one numbered backup only (wrong-behaviour from the third rewrite on).
Proposed-edit: append "; a stale `<path>.bak.1` and `<path>.bak.9` beside a matching `<path>.bak.10`" to `test_apply_restores_a_kiro_rewrite`, and "; a matching `<path>.bak.9` beside a non-matching `<path>.bak.10`" to `test_tolerant_without_matching_backup_is_managed`.

### N3 - C - Load the contract test's engine with `fx.load_installer(monkeypatch=...)`, as `test/test_framework_install_layout.py` does
`lock.py` imports `framework_installer.*` and `project.py` imports `framework_settings`. Loading one file by path
neither resolves these against `src/payload/scripts` nor sets aside the installed `scripts/` copies.

### N4 - C - `test_category_table_per_class`: "the oracle is D5's precedence and table restated as a literal"
The table alone gives `add` for a missing seeded path in `unapplied`. Precedence step 3 gives `changed since install`
(AC-5.1: "AC-7.3 does not apply").

### N5 - C - Properties AC-4.1, AC-4.2: draw some copy entries from the target's, equal and altered, so both outcomes occur

## Coverage

Names drop `test_`. T = `category_table_per_class`; S = `apply_skips_seeded_and_project_files`; O =
`allows_every_other_call`; R = round-trip property; K = `test/test_gate_framework_paths_contract.py`; E =
`e2e_ownership_classes.py` in `installer-e2e`, both runners.

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | R; `install_records_a_class_per_file`, `plan_acts_by_locked_class`; E | COVERED |
| AC-1.2 | `install_records_…`, `plan_acts_by_locked_class`, `apply_keeps_project_class_and_reason`, `read_target_reads_structured_sources` | COVERED |
| AC-1.3 | T; `plan_acts_by_locked_class` | COVERED |
| AC-1.4 | `layout_matches_setup_prompts` | COVERED |
| AC-1.5 | `read_lock_refuses_unknown_class_or_kind` (exit 1, four verbs); property | COVERED |
| AC-2.1, AC-2.2 | T; `apply_follows_plan`; E | COVERED |
| AC-3.1 | T; `merge_prints_after_remove_before_changed` | COVERED |
| AC-3.2 | `merge_file_clean_and_conflict`, `apply_merges_a_merged_file`; E | COVERED |
| AC-3.3 | `apply_leaves_a_conflict`, `apply_conflict_when_base_is_not_recorded` | COVERED |
| AC-3.4 | T | COVERED |
| AC-3.5 | `STEP_4_TABLE_ROWS`, `STEP_5_MERGE_WRITTEN`, `STEP_5_CONFLICT_MERGED` | COVERED |
| AC-4.1 | union property; `union_keeps_project_text_in_place`, `project_hook_group_is_kept`, `apply_unions_structured_files`; E | COVERED |
| AC-4.2 | `customised_framework_entry_is_left_to_merge`, `unparsable_copy_…`, `missing_copy_…`, `formatting_alone_…`; no `apply` test | GAP (N1) |
| AC-4.3 | `apply_unions_structured_files`, `apply_keeps_project_class_and_reason` | COVERED |
| AC-5.1 | `install_keeps_an_existing_seeded_file`; S; T; E | COVERED |
| AC-5.2 | S; T; E | COVERED |
| AC-5.3 | `own_records_project_and_reason` | COVERED |
| AC-5.4 | `own_refusals` | COVERED |
| AC-6.1, AC-6.2 | `apply_restores_a_kiro_rewrite`, `tolerant_without_matching_backup_is_managed`; T; E | GAP (N2) |
| AC-7.1 | R | COVERED |
| AC-7.2 | the overlays module tests; `apply_applies_overlays` with `verify` | COVERED |
| AC-7.3 | `overlay_that_does_not_apply`, `…_leaves_the_path`; T | COVERED |
| AC-8.1 | the matcher pin; `every_descriptor_runs_pre_tool_use_for_fs_write` | COVERED |
| AC-8.2 | `judges_by_the_containing_worktree`, `reftable_head_is_asked_of_git`; E | COVERED |
| AC-8.3 | `refuses_a_managed_path_off_an_update_branch`, `judged_decision_blocks`; E | COVERED |
| AC-8.4 | `message_names_the_path_and_both_routes`; E | COVERED |
| AC-8.5 | O; K `unreadable_lock_is_allowed`, `gate_names_the_lock_fields_the_engine_writes`; E | COVERED |
| AC-9.1 | the verifier's quoted `search update paths gate` row | COVERED |
| AC-10.1 to AC-10.5 | E | COVERED |
| UB-1 | O; E | COVERED |
| UB-2 | `project_gates_and_hooks_config_survive`; O | COVERED |
| UB-3 | T; existing planning and commands tests | COVERED |
| UB-4 | `install_records_a_class_per_file`, `lock_without_class_records_renders_today` | COVERED |
| UB-5 | `test/test_gate_toolchain_paths.py` | COVERED |
| UB-6 | `verify_skips_merged_structured_seeded_project`, `verify_offline_no_process_no_socket` | COVERED |
| UB-7 | `tolerant_without_matching_backup_is_managed`; `STEP_5_VERBATIM_DESCRIPTORS` | COVERED |
| UB-8 | `merge_git_calls_are_isolated`, `apply_commits_nothing` | COVERED |
| UB-9 | `status_prints_tag_and_paths`, `status_reads_only_lock` | COVERED |
| UB-10 | the three pins; K; CI `verify`, `installer-e2e` | COVERED |

45 criteria: 42 COVERED, 3 GAP.

Verdict: NOT-READY
A+B = 2
