# test-architect — design review, iteration 02 (delta fecdaf5..a2c6c0d)

## Iteration-01 findings
- B1 (AC-3.5, Windows raw bytes) — fixed: the Checksum oracle hashes every written file's raw bytes on both runners.
- B2 (AC-1.1, `kiro`/`shared` rows) — fixed as proposed: `kiro` rows pinned exactly, `shared` targets pinned to
  `install_path`. The `shared` row set is still open, at the same fix site (B4).
- B3 (AC-1.4, `.git/` outside the cache) — fixed: the AC-1.4 snapshot covers `.git/` except `.git/framework-cache.git/`.
- C1–C7 applied.

### B4 — The shipped layout's `shared` row set has no oracle
Severity: B
Location: design.md § Testing Strategy, "Shipped layout"; § Correctness Properties AC-1.1
Defect: The F2 fix pins the `claude` rows by equality with `LAYOUT` and the `kiro` rows exactly, but for `shared` it checks only the target of each blob a row maps, so a `layout.json` that drops a D6 `shared` row or changes its `group` (`run_checks.py`, `memory_compile.py`, the `github` group) installs, verifies, plans and applies consistently and passes every listed test; the e2e runs only the installed `framework_install.py` and `framework_settings.py`.
Material-because: AC-1.1 (the shared files, as the glossary defines them) is not tested for the layout that ships.
Proposed-edit: replace the bullet "every blob a `shared` row maps has the target `toolchain_manifest.install_path(source=...)` gives its source from `LAYOUT`;" with "its `shared` rows are exactly D6's `shared` rows, with D6's `group` and `executable` values, and every blob a `shared` row maps has the target `toolchain_manifest.install_path(source=...)` gives its source from `LAYOUT`;".

## C
- C8 — AC-10.1: "the source string does not appear" can fail only for a git failure whose standard error names the
  source, and a re-pointed tag's rejected fetch prints nothing under `--quiet` (Security, "The cache"). Edit: "a git
  failure (a fetch from a source path that does not exist, whose standard error names that path) exits 1 ...".
- C9 — Checksum oracle: "`sha256sum --check` must pass in each project tree" cannot hold after AC-11.3's edit, nor in
  the update worktree after `apply`, where the edited file differs from its line (AC-2.3 holds only when no file
  differs). Edit: "must pass in each project right after `install`, before AC-11.3's edit".
- C10 — End-to-end "Steps": the Claude-only `apply` in the worktree reads `update.source_url` (project scope, so
  `config/framework.json`), which reaches the worktree only if committed. Edit: "Each project commits the install, the
  Claude-only project's `config/framework.json` and AC-11.3's edit, before `git worktree add ...`".
- C11 — AC-5.3: no example fails without the new `--untracked-files=normal`. Edit: "Examples with a modified, a staged
  and an untracked file (the last under `status.showUntrackedFiles=no` in the project's config), `main`, ...".
- C12 — `read_lock`'s new `checked_path` refusal has no example. Edit: `test_read_lock_refuses_mismatch` also refuses a
  lock whose `files` key is `../x`.

## D
- D1 — AC-11.5's mapped name `test_writes_only_in_tmp` no longer names the restated criterion
  (`test_repositories_in_tmp_checkout_unchanged`).
- D2 — Fixture `snapshot(root)`: name AC-1.4's variant there ("or with `.git/`, except `.git/framework-cache.git/`").

## Coverage
c = `test_framework_installer_commands.py`, e = `test/e2e/e2e_installer.py`, t = `test/test_framework_install_texts.py`,
L = `test/test_framework_install_layout.py`; other prefixes are `test_framework_installer_<prefix>.py`.

| criterion | test(s) | status |
|---|---|---|
| AC-1.1 | c::test_install_writes_each_tree_mix; L::test_layout_matches_setup_prompts | GAP (B4) |
| AC-1.2 | c::test_install_writes_only_present_trees; e::test_kiro_only | OK |
| AC-1.3 | c::test_install_writes_one_marker_per_tree | OK |
| AC-1.4 | c::test_install_plan_only_writes_nothing (snapshot with `.git/`) | OK |
| AC-1.5 | c::test_install_refuses_lock_or_no_tree | OK |
| AC-1.6 | c::test_install_refuses_non_release | OK |
| AC-1.7 | c::test_install_git_calls_are_isolated | OK |
| AC-2.1 | lock::test_lock_records_tag_paths_sources | OK |
| AC-2.2 | checksums::test_one_line_per_file; lock::test_read_lock_refuses_mismatch | OK |
| AC-2.3 | c::test_sha256sum_check_reports_ok; e | OK |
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
| AC-5.3 | project::test_branch_rule; c::test_apply_refusals; e::test_refusals | OK |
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
| AC-10.1 | c::test_exit_statuses_per_verb | OK |
| AC-10.2 | c::test_verify_statuses_distinct | OK |
| AC-10.3 | c::test_refusals_change_nothing | OK |
| AC-11.1 | e::test_fixture_repositories | OK |
| AC-11.2 | e::test_install_and_update | OK |
| AC-11.3 | e::test_edited_file, ::test_kiro_only, ::test_refusals | OK |
| AC-11.4 | test_framework_install_ci_job.py::test_e2e_job_and_report | OK |
| AC-11.5 | e::test_writes_only_in_tmp | OK |
| UB-1 | CI: the three update-check and update-issue modules, unchanged | OK |
| UB-2 | c::test_marker_reads_with_installed_tag | OK |
| UB-3 | t::test_step_5_merge_rules_kept; c::test_apply_follows_plan | OK |
| UB-4 | CI: the toolchain tests; c::test_toolchain_manifest_untouched | OK |

NOT-CLEAN (0 A, 1 B) — NOT-TEST-READY (54 OK, 1 GAP: AC-1.1)
