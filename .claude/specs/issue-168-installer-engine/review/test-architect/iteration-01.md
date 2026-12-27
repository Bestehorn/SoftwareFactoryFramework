# test-architect — design review, iteration 01

### B1 — AC-3.5's "same installed content" has no oracle on Windows
Severity: B
Location: design.md § Testing Strategy, End-to-end (AC-11), "Checksum oracle"; § Correctness Properties AC-3.5
Defect: On the Windows runner the only content checks are the checksum file and `verify --offline`, and both read CRLF as LF (D11, AC-6.3); `sha256sum --check` is asserted only on Linux, and the unit suite runs only on `ubuntu-latest` (`.github/workflows/ci.yml` job `verify`), so a Windows install that writes CRLF bytes passes every listed test.
Material-because: AC-3.5 (the same installed content on Windows and on POSIX) is not tested.
Proposed-edit: append to "Checksum oracle": "On both runners, the SHA-256 of every installed file's bytes as read back from disk, without the CRLF reading, equals its line in the checksum file."

### B2 — The shipped layout's `kiro` and `shared` rows have no oracle
Severity: B
Location: design.md § Testing Strategy, "Shipped layout"; § Correctness Properties AC-1.1
Defect: `test_framework_install_layout.py` pins the `claude` rows, the `kiro` rewrite, one `kiro` exclude and source resolution; AC-1.1's example runs on the fixture `layout.json`, and the e2e asserts only "no `.claude/`" for the Kiro-only project, so a wrong `kiro` or `shared` target (`.kiro/hooks/` for `.kiro/hooks-bin/`) installs, verifies, plans and applies consistently and passes every listed test.
Material-because: AC-1.1 (the Kiro layout and the shared files as the requirements glossary defines them) is not tested for the layout that ships.
Proposed-edit: add to the "Shipped layout" list: "- its `kiro` rows are exactly the glossary's Kiro layout: `clients/kiro/agents/` → `.kiro/agents/`, `clients/kiro/prompts/` → `.kiro/prompts/`, `src/hooks/` → `.kiro/hooks-bin/` excluding `ruff.toml` and `MIGRATION.md`, `clients/common/phases/` → `.kiro/specs/_workflow/phases/` and `clients/common/docs/` → `.kiro/docs/` with rewrite `kiro`; - every `shared` row maps each source it covers to `toolchain_manifest.install_path(source=...)`."

### B3 — AC-1.4's snapshot leaves out all of `.git/`, not only the bare cache
Severity: B
Location: design.md § Testing Strategy, fixture `snapshot(root)`; § Correctness Properties AC-1.4
Defect: `snapshot` maps each path outside `.git/`, while AC-1.4 protects every path outside the bare cache (`<git common dir>/framework-cache.git`, D8); a `--plan-only` that fetches into the project's own object store or writes `.git/config` leaves the snapshot unchanged.
Material-because: AC-1.4 is not tested for the paths under `.git/` outside the cache.
Proposed-edit: AC-1.4 property: "... and the `snapshot`, extended to `.git/` except `.git/framework-cache.git/`, is unchanged."

## C
- C1 — AC-4.1: argparse reads `--release -x` as a missing value (exit 2, D10), so the Hypothesis run fails on strings that start with `-`. Edit: "passed as `--release=<string>`".
- C2 — AC-1.3: "today's UTC date" changes at midnight. Edit: "the UTC date read just before or just after the call".
- C3 — End-to-end "Steps": `git worktree add` checks out HEAD, so unless each project commits the install (and AC-11.3's edit) first, the worktree holds no lock and `apply` refuses per AC-4.4. Edit: "each project commits the install, and the edit, before `git worktree add`".
- C4 — AC-5.1: the path-set equality holds vacuously for an empty category. Edit: "in a fixture state with at least one path in each category".
- C5 — AC-2.3: name the fallback reader as one independent of `checksums.parse_checksums`, and assert `sha256sum` on PATH on Linux, as the e2e does.
- C6 — AC-8.1: the property pins `run_checks.py` only; nothing pins that PART 7's YAML (setup-kiro Part 7.1 job `lint`, Part 7.2 matrix) runs `--group lint`. Edit: one text row in `test_framework_install_texts.py`.
- C7 — AC-1.7: the seam records `env`; add "every recorded `env` equals `framework_update_check.listing_env()`", as `assert_credential_free_listing` does in `test_framework_update_check.py`.

## Coverage
c = `test_framework_installer_commands.py`, e = `test/e2e/e2e_installer.py`, t = `test/test_framework_install_texts.py`; the other prefixes are `test_framework_installer_<prefix>.py`.

| criterion | test(s) | status |
|---|---|---|
| AC-1.1 | c::test_install_writes_each_tree_mix; layout test | GAP (B2) |
| AC-1.2 | c::test_install_writes_only_present_trees; e::test_kiro_only | OK |
| AC-1.3 | c::test_install_writes_one_marker_per_tree | OK |
| AC-1.4 | c::test_install_plan_only_writes_nothing | GAP (B3) |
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
| AC-3.5 | checksums::test_digest_ignores_crlf; lock::test_render_is_byte_stable; e::test_checksums_match_release | GAP (B1) |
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
| AC-8.1 | test_run_checks.py::test_framework_verify_is_a_lint_check | OK |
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

NOT-CLEAN (0 A, 3 B) — NOT-TEST-READY (52 OK, 3 GAP)
