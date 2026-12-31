# Test architect: issue #179, design iteration 02 (b50df4b, delta from 48b6db1)

Iteration-01 findings, each resolved at its row of design.md § Correctness Properties or § Testing Strategy: A1
(AC-3.1 with both tools and an empty `calls.log`; AC-4.5 with the marker, both stand-ins and both tools), B1 (AC-2.4
rows run a commit and a push), B2 (AC-5.3 read-back row), B3 (`test_a_failed_record_write_leaves_the_value`), B4
(Seams: the stub's `GIT_INDEX_FILE` and sentinel, the recorder's `CWD|`; AC-4.1, AC-6.1 assert `cwd`), B5 (AC-2.2
pre-commit via `World.run_fed`), B6 (AC-2.5 `#!C:\Python\python.exe`), B7 (AC-7.1 to AC-7.3 phrases), B8 (AC-1.6,
AC-3.2, AC-3.3 assert the copies and the chain), C1, C2.

### B1 — AC-2.5's `/` path has no oracle that can fail in CI
Severity: B
Location: design.md § Correctness Properties, AC-2.5; § Design C2 step 4
Defect: The `chained_argv(windows=True)` rows run on Linux only (`test/test_git_hooks.py` docstring "CI runs this
module on Linux"; the `verify` job is `ubuntu-latest`), where a `PosixPath`'s `str` equals its `as_posix()`, and the
`windows-latest` e2e's `#!/bin/sh` hooks log no `$0`; so a list `[found, str(hook), ...]` passes every row.
Material-because: AC-2.5 "giving it the chained hook's path with `/` separators" is untested; wrong-behaviour on
Windows for a husky stub that splits `$0` on `/` (review-latest R1).
Proposed-edit: AC-2.5: replace "Where a name is found, the list's second element is `hook.as_posix()` and holds no
`\`." with "The rows where a name is found run again with `hook` the `PureWindowsPath` `C:\t\.git\hooks\pre-commit`
and `first_line` patched to return what it returns for the row's file; the list's second element is then
`C:/t/.git/hooks/pre-commit`." C2 step 4, after "`lookup`, a module-level seam, is bound to `path_lookup`.": add
"`first_line` is looked up at call time too, so a row replaces it."

### B2 — No row makes one full check red and the other green
Severity: B
Location: design.md § Correctness Properties, AC-4.2; § Testing Strategy "Seams"
Defect: Both full-check calls are the venv `python`, and the recorder's status is per program
(`test/git_hook_stubs.py` `status_of`, `set_statuses`), so the one red row makes both calls exit 1; a hook that
judges only one of the two statuses passes AC-4.2's and AC-4.3's rows.
Material-because: AC-4.2 with the glossary's "the full checks pass when both exit 0": a push whose `run_tests.py`
alone (or `run_checks.py` alone) fails goes through; wrong-behaviour.
Proposed-edit: Seams, add: "`set_statuses` also takes a key `python <file name of the first argument>`, whose status
the recorder takes before its program's." AC-4.2: "Its rows are `run_checks.py` red, `run_tests.py` red, and both
red. In each, the push exits non-zero, `calls.log` holds both calls, standard error holds `BLOCKED`, \"local run\"
and #175, and the remote's ref is unchanged."

C1: AC-1.4's and AC-5.3's read-back rows assert only the value and `worktree`, which the AC-1.8 and AC-5.5 pre-write
refusal prints too; also asserting `is still` and `outranks the local <dir>` keeps a seam that answers the first read
as well from passing a build with no read-back.
C2: AC-1.9's and AC-5.6's "before it writes the chain record" has no row whose outcome depends on the order; a
command-line row with a directory at `<common>/framework-hooks/commit-msg` (exit 1 naming it, no chain record) would
settle it, or the clause can be cut.

Red on today's code: every AC row (`setup_hooks.enable` takes no `hook_source`, its parser refuses `--hook-source`,
`--session-start` exits 3 on a no-commit install, the hook program never reads the install-mode record, and
`src/hooks/gate_tdd.py` `run` names `.githooks/`). UB rows guard unchanged behaviour and are green today, except
UB-2's `--hook-source` row and UB-4's two no-commit rows. The e2e is collected by `test/e2e_installer/pytest.ini`
(`python_files = e2e_*.py`) and run by `installer-e2e` on `ubuntu-latest` and `windows-latest` (`ci.yml`). The
`windows` parameter and the `lookup` seam run the Windows rows on Linux, except for B1's clause.

| ID | Test (e2e = `e2e_no_commit_git_hooks.py`) | Status |
|---|---|---|
| AC-1.1 | no_commit_setup_places_both_hooks | COVERED |
| AC-1.2 | records_whatever_value_it_replaces (property); a_failed_record_write_leaves_the_value | COVERED |
| AC-1.3 | writes_the_absolute_value; e2e setup row | COVERED |
| AC-1.4 | reports_a_value_read_back_that_does_not_resolve | COVERED (C1) |
| AC-1.5 | run_again_keeps_the_chain_record | COVERED |
| AC-1.6 | writes_nothing_in_the_work_tree; e2e | COVERED |
| AC-1.7 | without_a_hook_source_names_the_option; a_missing_source_hook_fails_naming_it | COVERED |
| AC-1.8 | refuses_a_worktree_value_before_any_write | COVERED |
| AC-1.9 | mirrors_the_chained_hook_names; e2e setup row | COVERED (C2) |
| AC-2.1 | the_chained_directory_follows_the_chain_record; e2e commit, push rows | COVERED |
| AC-2.2 | pass_their_standard_input_byte_for_byte; e2e push row | COVERED |
| AC-2.3 | a_failing_chained_hook_fails_the_hook_with_its_status; e2e | COVERED |
| AC-2.4 | a_missing_or_ignored_chained_hook_chains_nothing | COVERED |
| AC-2.5 | first_line_names_the_interpreter_...; path_lookup_...; interpreter_not_on_path_... | GAP (B1) |
| AC-2.6 | a_malformed_record_fails_the_hook_naming_it; copied_record_constants_... | COVERED |
| AC-2.7 | a_chained_hook_without_a_shebang_runs_through_sh | COVERED |
| AC-2.8 | a_mirror_copy_chains_its_own_name_only; e2e commit row | COVERED |
| AC-3.1 | AC-2.1's rows, both tools, empty `calls.log`; e2e | COVERED |
| AC-3.2 | hooks_write_nothing_in_the_work_tree; e2e | COVERED |
| AC-3.3 | need_no_secrets_baseline | COVERED |
| AC-4.1 | runs_the_full_checks_as_a_local_run; AC-2.4's pushes; e2e | COVERED |
| AC-4.2 | red_full_checks_refuse_the_push_as_a_local_run | GAP (B2) |
| AC-4.3 | runs_the_full_checks_as_a_local_run; e2e | COVERED |
| AC-4.4 | a_missing_venv_python_or_check_script_fails_the_push | COVERED |
| AC-4.5 | pre_push_reads_no_outage_marker | COVERED |
| AC-5.1 | session_start_is_silent_where_the_framework_hooks_are_enabled | COVERED |
| AC-5.2 | replaces_and_records_a_rewritten_value; failed_record_write; e2e husky | COVERED |
| AC-5.3 | missing_framework_hooks; write_git_refuses; read_back_...; failed_record_write | COVERED (C1) |
| AC-5.4 | gate_passes_on_a_no_commit_repair; gate_names_the_interpreter_... | COVERED |
| AC-5.5 | session_start_refuses_a_worktree_value_before_any_write | COVERED |
| AC-5.6 | session_start_adds_missing_mirror_copies | COVERED (C2) |
| AC-6.1 | a_linked_worktree_runs_the_same_no_commit_hooks; e2e | COVERED |
| AC-6.2 | setup_from_a_linked_worktree_uses_the_same_directory; AC-5.1's linked row | COVERED |
| AC-7.1 | rule_8_has_a_row_for_each_diverging_step | COVERED |
| AC-7.2 | same, Part 2.3 phrases | COVERED |
| AC-7.3 | same, items 3, 5a and items 5b, 14 rows | COVERED |
| AC-7.4 | every_row_of_rule_8_takes_one_branch, no `#179`; no_text_says_the_gate_skips_... | COVERED |
| AC-7.5 | the_hooks_path_refusal_names_no_hooks_directory | COVERED |
| UB-1 | test_git_hooks.py rows, no and `committed` record; AC-2.8's committed row | COVERED |
| UB-2 | test_setup_hooks.py rows; committed row with a missing `--hook-source` path | COVERED |
| UB-3 | the_installer_call_skips_a_no_commit_install | COVERED |
| UB-4 | test_framework_root_agreement.py; two no-commit pre-push rows | COVERED |
| UB-5 | an_unreadable_record_fails_both_forms_and_writes_nothing | COVERED |
| UB-6 | test_run_checks.py, test_git_hooks_texts.py, unchanged DIVERGING_STEPS | COVERED |
| UB-7 | test_bypass_spellings.py, `ALLOWED` with `--hook-source` | COVERED |
| UB-8 | does_not_judge_* rows, the selftest row | COVERED |

COVERED 44, GAP 2.

NOT-TEST-READY (0 A, 2 B)
