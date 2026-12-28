# Test architect — VERIFY 01 (issue #168, head 60fb688)

Runs in the worktree through `scripts/run_tests.py`: the eleven installer modules, `test_run_checks.py`, the five
framework tests, UB-1's three modules and UB-4's three gave 768 passed in 879.61s, with no skip and no xfail.
`--workers 1 test/e2e_installer -o addopts=` gave 8 passed in 71.53s (Windows; Ubuntu is the `installer-e2e` job's).
`git diff origin/main...HEAD` is empty for UB-1's and UB-4's modules, `framework_update_check.py`,
`framework_update_issue.py` and `scripts/toolchain_manifest.py`. The three edited existing tests only add assertions:
`test_the_report_judges_the_forge_job`'s `needs` gains `installer-e2e`, and nothing is deleted. A grep finds no
skip, xfail or skipif in the new tests.

Evidence: each red capture fails exactly its wave's TEST rows. Waves 1 and 5 and the final captures were checked by
name, the rest by count (wave 1: 30, 2: 12, 3: 15, 4: 5, 5: 18, 6: 12, 6-layout: 1, final-ci-job: 2), and each green
capture passes. `red/final-e2e.txt` fails 6 of 8 tests because `plan` and `apply` are not yet verbs of the installed
engine. `green/final-e2e-dl011.txt` is the run on DL-011's path.

Oracles: the expected paths, bytes, checksum files, plans and states are literals or the tests' own `hashlib`/CRLF
readings, never engine code. The process and open seams delegate to the real calls, and each test asserts that its
record is non-empty. AC-1.4's and AC-5.1's oracles compare against a real twin install and `plan`'s own output.

## Coverage

Key: `c` = `src/payload/test/test_framework_installer_commands.py`. `g` git, `k` cache, `l` lock, `s` checksums,
`p` paths, `n` planning, `v` verifying, `j` project, `r` release are the sibling `test_framework_installer_*.py`
modules. `t` = `test/test_framework_install_texts.py`, and `e` = `test/e2e_installer/e2e_installer.py`.

| criterion | test | verdict |
|---|---|---|
| AC-1.1 | c::test_install_writes_each_tree_mix; test/test_framework_install_layout.py::test_layout_matches_setup_prompts; r::test_release_files_of_each_selection; e::test_install | COVERED |
| AC-1.2 | c::test_install_writes_only_present_trees; e::test_kiro_only | COVERED |
| AC-1.3 | c::test_install_writes_one_marker_per_tree; e::test_install | COVERED |
| AC-1.4 | c::test_install_plan_only_writes_nothing (snapshot_with_git, twin install) | COVERED |
| AC-1.5 | c::test_install_refuses_lock_or_no_tree | COVERED |
| AC-1.6 | c::test_install_refuses_non_release | COVERED |
| AC-1.7 | c::test_install_git_calls_are_isolated | COVERED |
| AC-2.1 | l::test_lock_records_tag_paths_sources | COVERED |
| AC-2.2 | s::test_one_line_per_file; l::test_read_lock_refuses_mismatch | COVERED |
| AC-2.3 | c::test_sha256sum_check_reports_ok; e::test_install (sha256sum asserted on Linux) | COVERED |
| AC-2.4 | l::test_lock_holds_no_url_or_hex; test/test_setup_prompts_gitignore.py::test_applied_block_ignores_neither_lock_file | COVERED |
| AC-3.1 | g::test_parse_batch_by_position, ::test_names_only_on_stdin | COVERED |
| AC-3.2 | k::test_cache_is_bare, ::test_working_tree_never_read | COVERED |
| AC-3.3 | k::test_fetch_only_when_tag_absent | COVERED |
| AC-3.4 | g::test_every_call_is_isolated, ::test_redirecting_variables_ignored | COVERED |
| AC-3.5 | s::test_digest_ignores_crlf; l::test_render_is_byte_stable; e::test_checksums_match_release (both runners) | COVERED |
| AC-4.1 | c::test_plan_refuses_non_tag (Hypothesis, no git started) | COVERED |
| AC-4.2 | k::test_non_ancestor_tag_refused; c::test_refusals_change_nothing; e::test_refusals | COVERED |
| AC-4.3 | c::test_plan_refuses_older_tag (equal tag exits 0) | COVERED |
| AC-4.4 | c::test_plan_refuses_without_lock | COVERED |
| AC-4.5 | n::test_categories_match_clauses (Hypothesis) | COVERED |
| AC-4.6 | n::test_unchanged_paths_unnamed (Hypothesis) | COVERED |
| AC-4.7 | c::test_plan_writes_nothing | COVERED |
| AC-4.8 | c::test_plan_git_calls_are_isolated | COVERED |
| AC-5.1 | c::test_apply_follows_plan; e::test_install_and_update | COVERED |
| AC-5.2 | c::test_apply_lock_records_target_and_left_to_merge; e::test_edited_file | COVERED |
| AC-5.3 | j::test_branch_rule (Hypothesis); c::test_apply_refusals | COVERED |
| AC-5.4 | c::test_apply_commits_nothing | COVERED |
| AC-5.5 | c::test_apply_error_names_written_paths; j::test_file_writer_names_paths_written_before_a_failure | COVERED |
| AC-6.1 | v::test_offline_report (Hypothesis); e::test_edited_file | COVERED |
| AC-6.2 | c::test_verify_offline_no_process_no_socket | COVERED |
| AC-6.3 | v::test_crlf_not_named (Hypothesis) | COVERED |
| AC-6.4 | c::test_verify_online_names_release_mismatch; v::test_release_report | COVERED |
| AC-6.5 | c::test_verify_no_lock | COVERED |
| AC-7.1 | c::test_status_prints_tag_and_paths | COVERED |
| AC-7.2 | c::test_status_reads_only_lock | COVERED |
| AC-7.3 | c::test_status_no_lock | COVERED |
| AC-8.1 | test_run_checks.py::test_framework_verify_is_a_lint_check; t::test_part_7_runs_the_lint_group (no `templates/ci/` template runs pre-merge checks: its four files hold deploy, steward, wake and delivery jobs) | COVERED |
| AC-8.2 | test_run_checks.py::test_framework_verify_outcomes | COVERED |
| AC-9.1 | t::test_update_steps_call_the_engine | COVERED |
| AC-9.2 | t::test_changed_paths_go_to_the_merge | COVERED |
| AC-9.3 | t::test_lockless_steps_unchanged | COVERED |
| AC-9.4 | t::test_update_sections_name_the_calls | COVERED |
| AC-10.1 | c::test_exit_statuses_per_verb | COVERED |
| AC-10.2 | c::test_verify_statuses_distinct | COVERED |
| AC-10.3 | c::test_refusals_change_nothing | COVERED |
| AC-11.1 | e::test_fixture_repositories | COVERED |
| AC-11.2 | e::test_install_and_update | COVERED |
| AC-11.3 | e::test_edited_file, ::test_kiro_only, ::test_refusals | COVERED |
| AC-11.4 | test/test_framework_install_ci_job.py::test_e2e_job_and_report; test_forge_suite_layout.py::test_the_report_judges_the_forge_job | COVERED |
| AC-11.5 | e::test_repositories_in_tmp_checkout_unchanged | COVERED |
| UB-1 | the three modules, unchanged, in the 768 | COVERED |
| UB-2 | c::test_marker_reads_with_installed_tag | COVERED |
| UB-3 | t::test_step_5_merge_rules_kept; c::test_apply_follows_plan | COVERED |
| UB-4 | the three toolchain modules, unchanged, in the 768; c::test_toolchain_manifest_untouched | COVERED |

55 COVERED, 0 GAP.

## Findings

### C1 — AC-10.1's error reason is asserted for plan, apply and install only
Severity: C
Location: src/payload/test/test_framework_installer_commands.py § test_verify_statuses_distinct (AC-10.1)
Defect: the corrupt-lock `verify` asserts exit 1 but not a reason line, and `status` has no error row. All verbs
share `cli.main`'s single handler, which logs `InstallerError.details`, and `details` defaults to the message. The
plan, apply and install rows prove that path.
Proposed-edit: after `assert reached == expected, ...` add `assert reason_lines(outcome=error), details["EXIT_ERROR"]`.

### C2 — another lane mutated product files in this shared worktree during VERIFY
Severity: C
Location: worktree `src/payload/scripts/framework_installer/planning.py`, `verifying.py` (uncommitted)
Defect: during this pass, `git status` showed `added_category` returning `Category.ADD` for every state, and later
`DRIFT_WORDS` holding `left to merge`. Neither edit is this lane's. Against the first, `n::test_categories_match_clauses`
fails on its explicit scenario example (1 failed, 1 passed). The second fails `v::test_offline_report`'s explicit
`ALL_LISTED_CASES` example (expected drift false; the engine's `drift` derives from `DRIFT_WORDS`). The second mutant
was reverted mid-run, so that run is not evidence.
Proposed-edit: none to the spec. Before the commit and push, the conductor confirms that `git status --porcelain`
lists only lane files. The CI run on the pushed SHA is the authoritative suite verdict.

Verdict: CLEAN
