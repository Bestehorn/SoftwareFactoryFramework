# test-architect — design review, iteration 03 (delta a2c6c0d..b1c8cb4)

## Iteration-02 findings
- B4 (AC-1.1, `shared` row set) — fixed as proposed: the layout test now pins the `shared` rows to D6's rows with D6's
  `group` and `executable` values. D6's steward sources resolve to one product path each
  (`src/payload/scripts/merge_steward.py`, `src/payload/test/test_merge_steward.py`,
  `src/payload/test/test_wrapper_delivery.py`), so the literal is determinate.
- C8–C12, D1, D2 applied. Checked: AC-10.1's example can now fail. `git fetch` from a missing path prints that path as
  given (git 2.53.0.windows.1: `fatal: '../no-such-dir' does not appear to be a git repository`, and the same for
  backslash and forward-slash absolute paths). AC-5.3's untracked example can fail. Under `status.showUntrackedFiles=no`,
  `status --porcelain` printed nothing for an untracked file and `--untracked-files=normal` printed `?? u.txt`.
  `UpdateProject.identity` exists in `src/payload/test/test_framework_update_check_e2e.py`.

## New findings
No A or B.

## C
- C13 — Git calls "Process" replaces the `Path.resolve().as_posix()` form, but AC-10.1's only git-failure example (a
  missing path) is passed to git as given, so nothing would fail if that form were not replaced. The form is real:
  for a `file:` URI of an existing directory that is not a repository, git printed
  `fatal: 'D:/Code Workspace/.../not-a-repo' does not appear to be a git repository`. Edit to AC-10.1: "... a git
  failure (a fetch from a source path that does not exist, and from a source directory that is not a git
  repository, each of whose standard error names the source) exits 1 ...".
- C14 — Security, "Paths from tree listings and the lock": no example in the Testing Strategy covers the refusal that
  the change widened (`target_on_disk`, symlink or junction, the target itself or an ancestor below the root). Edit:
  name one `test_framework_installer_paths.py` example that refuses a symlinked target and a symlinked ancestor, plus
  a junction ancestor on Windows. This restates a stated design property and adds no requirement.

## D
- D3 — AC-10.1: "the forms that Git calls "Process" replaces" reads as a sentence about git. Write it as "the forms
  that § Git calls, Process, replaces".

## Coverage
c = `test_framework_installer_commands.py`, e = `test/e2e/e2e_installer.py`, t = `test/test_framework_install_texts.py`,
L = `test/test_framework_install_layout.py`. Other prefixes are `test_framework_installer_<prefix>.py`.

| criterion | test(s) | status |
|---|---|---|
| AC-1.1 | c::test_install_writes_each_tree_mix; L::test_layout_matches_setup_prompts (`shared` rows pinned) | OK |
| AC-1.2 | c::test_install_writes_only_present_trees; e::test_kiro_only | OK |
| AC-1.3 | c::test_install_writes_one_marker_per_tree | OK |
| AC-1.4 | c::test_install_plan_only_writes_nothing (`snapshot` variant with `.git/`) | OK |
| AC-1.5 | c::test_install_refuses_lock_or_no_tree | OK |
| AC-1.6 | c::test_install_refuses_non_release | OK |
| AC-1.7 | c::test_install_git_calls_are_isolated | OK |
| AC-2.1 | lock::test_lock_records_tag_paths_sources | OK |
| AC-2.2 | checksums::test_one_line_per_file; lock::test_read_lock_refuses_mismatch (incl. `../x`) | OK |
| AC-2.3 | c::test_sha256sum_check_reports_ok; e (right after `install`) | OK |
| AC-2.4 | lock::test_lock_holds_no_url_or_hex; gitignore probes | OK |
| AC-3.1 | git::test_parse_batch_by_position, ::test_names_only_on_stdin | OK |
| AC-3.2 | cache::test_cache_is_bare, ::test_working_tree_never_read | OK |
| AC-3.3 | cache::test_fetch_only_when_tag_absent | OK |
| AC-3.4 | git::test_every_call_is_isolated, ::test_redirecting_variables_ignored | OK |
| AC-3.5 | checksums::test_digest_ignores_crlf; lock::test_render_is_byte_stable; e::test_checksums_match_release | OK |
| AC-4.1 | c::test_plan_refuses_non_tag | OK |
| AC-4.2 | cache::test_non_ancestor_tag_refused | OK |
| AC-4.3 | c::test_plan_refuses_older_tag | OK |
| AC-4.4 | c::test_plan_refuses_without_lock | OK |
| AC-4.5 | planning::test_categories_match_clauses | OK |
| AC-4.6 | planning::test_unchanged_paths_unnamed | OK |
| AC-4.7 | c::test_plan_writes_nothing | OK |
| AC-4.8 | c::test_plan_git_calls_are_isolated | OK |
| AC-5.1 | c::test_apply_follows_plan; e::test_edited_file | OK |
| AC-5.2 | c::test_apply_lock_records_target_and_left_to_merge | OK |
| AC-5.3 | project::test_branch_rule; c::test_apply_refusals (modified, staged, untracked); e::test_refusals | OK |
| AC-5.4 | c::test_apply_commits_nothing | OK |
| AC-5.5 | c::test_apply_error_names_written_paths | OK |
| AC-6.1 | verifying::test_offline_report; e::test_edited_file | OK |
| AC-6.2 | c::test_verify_offline_no_process_no_socket | OK |
| AC-6.3 | verifying::test_crlf_not_named | OK |
| AC-6.4 | c::test_verify_online_names_release_mismatch | OK |
| AC-6.5 | c::test_verify_no_lock | OK |
| AC-7.1 | c::test_status_prints_tag_and_paths | OK |
| AC-7.2 | c::test_status_reads_only_lock | OK |
| AC-7.3 | c::test_status_no_lock | OK |
| AC-8.1 | test_run_checks.py::test_framework_verify_is_a_lint_check; t::test_part_7_runs_the_lint_group | OK |
| AC-8.2 | test_run_checks.py::test_framework_verify_outcomes | OK |
| AC-9.1 | t::test_update_steps_call_the_engine | OK |
| AC-9.2 | t::test_changed_paths_go_to_the_merge | OK |
| AC-9.3 | t::test_lockless_steps_unchanged | OK |
| AC-9.4 | t::test_update_sections_name_the_calls | OK |
| AC-10.1 | c::test_exit_statuses_per_verb (missing-path fetch) | OK |
| AC-10.2 | c::test_verify_statuses_distinct | OK |
| AC-10.3 | c::test_refusals_change_nothing | OK |
| AC-11.1 | e::test_fixture_repositories | OK |
| AC-11.2 | e::test_install_and_update | OK |
| AC-11.3 | e::test_edited_file, ::test_kiro_only, ::test_refusals | OK |
| AC-11.4 | test_framework_install_ci_job.py::test_e2e_job_and_report | OK |
| AC-11.5 | e::test_repositories_in_tmp_checkout_unchanged | OK |
| UB-1 | CI: the three update-check and update-issue modules, unchanged | OK |
| UB-2 | c::test_marker_reads_with_installed_tag | OK |
| UB-3 | t::test_step_5_merge_rules_kept; c::test_apply_follows_plan | OK |
| UB-4 | CI: the toolchain tests; c::test_toolchain_manifest_untouched | OK |

CLEAN — TEST-READY (55 OK, 0 GAP)
