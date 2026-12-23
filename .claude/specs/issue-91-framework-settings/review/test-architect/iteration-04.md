# Iteration 04 — VERIFY of the implemented diff

PR 151, head 42f3a58 against base de87cc6, tier L. The lens: every AC and UB has a committed test that can fail, none is skipped or weakened, and the waves ran test-first.

## Findings

### TA4-C1 — AC-7.1's "else the built-in default" branch has no row with a non-string value
Severity: C
Location: src/hooks/tests/test_delivery_gates.py § test_delivery_settings_reads_through_the_accessor (AC-7.1)
Defect: The row pins a stripped legacy string and an unset key. Legacy values pass unchecked (AC-5.2), yet no row writes one that is blank or not a string. An implementation that returned `str(value).strip()` for `"trunk": 5` would stay green. The shipped `hooklib.delivery_settings` does fall back to the default (`isinstance(value, str) and value.strip()`).
Material-because: not gating. The behaviour is implemented, and UB-3 and AC-5.6 are pinned by other rows.
Proposed-edit: in the row's legacy arena, also write `{"merge": 5, "trunk": "  "}` as `config/delivery.json` and assert that `delivery_settings` equals `DELIVERY_DEFAULTS`.

No A or B finding.

## VERIFY checks

- No skip, skipif, xfail, importorskip or collection exclusion appears in the diff, and pyproject and conftest are unchanged. Every removed assertion has its rewritten form in the diff. The two stdlib-scan allow-lists admit only `framework_settings`, whose own scan is test/test_framework_settings_readers.py (DL-012).
- red/wave-1: 95 failed, each on the missing accessor. green: 95 passed.
- red/wave-2: 1131 failed, 3859 passed. The failures are the framework.json rows, the write_config rows, the World rows, the reader scan, the deploy-guard row and the steward's legacy-form cases. The no-file, legacy and fail-open pins pass: test_an_unset_host_is_github fails only in its framework-json-no-host cases. green: 4990 passed.
- red/wave-3: 34 failed (the text rows, test_template_config_sends_private_token, and test_layout's path row). green: 1625 passed.
- Each capture names its tasks, and there is one commit per wave (053b636, 53eefcd, 42f3a58).
- Oracle literals: `TODAYS_STEWARD_DEFAULTS` (FS, MS) equals base `merge_steward.STEWARD_DEFAULTS`, and the delivery defaults equal base `hooklib.DELIVERY_DEFAULTS`.
- I re-ran 321 rows of this issue at the head in the verify tree: 321 passed.
- AC-7.6: `git diff` of templates/ci/ changes comment lines only, and each changed line now names a key. No toolchain path changed.
- CI `verify` runs on ubuntu-latest with Python 3.10, and its testpaths include src/payload/test. So the E2E rows, the 0o600 assertion and `sys.stdlib_module_names` all run there.

## Coverage

Module abbreviations: FS = test_framework_settings, E2E = test_framework_settings_e2e, RD = test_framework_settings_readers, TX = test_framework_settings_texts, DG = test_delivery_gates, SV = test_session_verdict, WD = test_wrapper_delivery, GH = test_github_wrapper_compat, GL = test_gitlab_wrapper_compat, MS = test_merge_steward. The `test_` prefix is dropped from test names.

|Criterion|Test|Status|
|---|---|---|
|AC-1.1|FS the_schema_holds_exactly_the_delivery_and_gitlab_keys|COVERED|
|AC-1.2|FS the_schema_holds_exactly_the_delivery_and_gitlab_keys|COVERED|
|AC-1.3|FS only_the_token_type_is_machine_scoped|COVERED|
|AC-1.4|FS schema_json_prints_one_object_per_key|COVERED|
|AC-2.1|FS a_later_layer_wins_for_every_key (41 keys)|COVERED|
|AC-2.2|FS nested_files_and_comments_are_read|COVERED|
|AC-2.3|FS get_prints_the_value_and_its_origin; E2E step 2|COVERED|
|AC-2.4|FS list_json_maps_every_key_to_value_and_origin; E2E step 7|COVERED|
|AC-2.5|FS the_module_loads_by_path_unregistered_and_imports_from_its_directory|COVERED|
|AC-2.6|FS (AST scan); RD the_accessor_imports_only_the_standard_library|COVERED|
|AC-3.1|FS a_refused_file_names_the_file_and_every_key|COVERED|
|AC-3.2|FS check_lists_every_problem_and_writes_nothing; E2E step 9|COVERED|
|AC-3.3|FS set_writes_the_scoped_file_and_keeps_other_members|COVERED|
|AC-3.4|FS a_refused_set_leaves_both_files_unchanged; E2E step 8|COVERED|
|AC-3.5|FS set_of_a_project_key_in_legacy_mode_names_migrate; E2E step 3|COVERED|
|AC-3.6|FS set_replaces_the_file_atomically_and_runs_no_git|COVERED|
|AC-3.7|FS the_exit_codes_and_no_traceback|COVERED|
|AC-4.1|FS trunk_reads_the_project_layer_from_the_remote_ref; E2E steps 5-6|COVERED|
|AC-4.2|FS a_missing_trunk_ref_is_an_error_naming_it; E2E step 10|COVERED|
|AC-4.3|FS a_legacy_trunk_answers_from_its_delivery_json|COVERED|
|AC-4.4|FS the_trunk_read_is_one_cat_file_batch_with_names_on_stdin|COVERED|
|AC-5.1|FS legacy_mode_answers_from_the_old_files|COVERED|
|AC-5.2|FS legacy_values_pass_unchecked_and_unknown_members_are_listed|COVERED|
|AC-5.3|FS a_broken_old_file_fails_only_its_namespace|COVERED|
|AC-5.4|FS a_broken_old_file_fails_only_its_namespace (broken and directory probes)|COVERED|
|AC-5.5|FS the_old_token_type_sits_between_project_and_machine|COVERED|
|AC-5.6|E2E deploy_guard_reads_a_legacy_delivery_json; DG legacy form; WD; GL a_legacy_gitlab_json_still_serves; MS a_legacy_delivery_json_is_read_as_today|COVERED|
|AC-5.7|FS migrate_wraps_the_old_files; E2E step 4|COVERED|
|AC-5.8|FS migrate_keeps_every_resolved_value_and_the_token|COVERED|
|AC-5.9|FS migrate_refuses_an_unknown_key_and_changes_nothing|COVERED|
|AC-5.10|FS migrate_writes_the_token_owner_only_and_never_prints_it|COVERED|
|AC-5.11|FS migrate_without_old_files_is_a_no_op|COVERED|
|AC-5.12|TX update_runs_migrate_in_the_worktree_and_the_main_checkout|COVERED|
|AC-5.13|TX the_setup_prompts_install_the_accessor_and_the_template, the_gitignore_blocks_ignore_the_machine_file, the_template_validates_once_filled; GL template_config_sends_private_token|COVERED|
|AC-5.14|TX the_old_templates_are_gone; test_layout path row|COVERED|
|AC-6.1|FS the_token_file_wins_when_it_holds_a_token|COVERED|
|AC-6.2|FS a_tracked_gitlab_json_never_yields_its_token, no_token_names_the_token_file|COVERED|
|AC-6.3|GL the_token_comes_from_the_token_file, load_config_refusals; MS a_token_is_never_read_from_a_tracked_file|COVERED|
|AC-7.1|DG delivery_settings_reads_through_the_accessor (TA4-C1)|COVERED|
|AC-7.2|WD a_settings_error_refuses_the_delivery_verb_cleanly, a_delivery_verb_runs_the_steward_on_the_framework_json_host|COVERED|
|AC-7.3|GL load_config_refusals, a_settings_error_exits_1, the_machine_file_sets_the_token_type, delivery_verb_through_main|COVERED|
|AC-7.4|MS the_steward_defaults_are_the_schemas, the_configuration_is_validated, World rows; E2E deploy guard|COVERED|
|AC-7.5|RD no_reader_opens_an_old_file|COVERED|
|AC-7.6|TX no_live_text_names_an_old_settings_file; T11 diff, comment lines only|COVERED|
|AC-8.1|TX agents_are_told_to_run_the_accessor, mode_conditional_texts_name_the_key|COVERED|
|AC-8.2|TX delivery_md_names_the_keys|COVERED|
|AC-8.3|TX no_live_text_names_an_old_settings_file|COVERED|
|AC-9.1|E2E the_cli_drives_a_repository_with_a_bare_remote|COVERED|
|AC-9.2|E2E deploy_guard_reads_trunk_and_remote_from_framework_json|COVERED|
|UB-1|DG a_project_without_the_steward_is_not_judged; MS an_absent_configuration_is_todays_behaviour; WD an_unset_host_is_github|COVERED|
|UB-2|FS every_default_is_todays; DG the_built_in_defaults_equal_the_schema; SV without_a_host_the_old_order_stands|COVERED|
|UB-3|DG the_hooks_fail_open_without_a_working_accessor, a_broken_delivery_config_fails_open; dispatcher selftest rows|COVERED|
|UB-4|MS a_settings_error_exits_2, the_configuration_is_validated|COVERED|
|UB-5|WD rows; GH the_other_verbs_read_no_setting; GL write_config rows|COVERED|

Verdict: READY (TEST-READY, CLEAN: 0 A, 0 B, 1 C); 54 COVERED, 0 GAP.
