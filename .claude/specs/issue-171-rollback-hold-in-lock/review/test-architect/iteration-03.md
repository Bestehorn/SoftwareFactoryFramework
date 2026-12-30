# Test architect — design review, iteration 03 (delta)

## Iteration-02 findings

| Id | Status |
|---|---|
| A1 | Resolved. The post-revert cases now leave out `the index file`. The members of `repository_state` (`test_framework_installer_commands.py`) are `HEAD`, the ref `HEAD` names, the main checkout's `HEAD`, every ref (`for-each-ref`, `refs/` only), the staged entries (`ls-files --stage`) and the index file. `reset --hard H --` keeps every member except the last |
| B5 | Resolved for `core.autocrlf` and the identity, because the repository's own config overrides the system config. B7 covers the hooks path, which the same sentence still leaves to the host |
| B6 | Resolved. `VerifyCommand.refusals` is `()`, so a missing source is `Outcome.ERROR`, exit 1 (`cli.EXIT_ERROR`). `test_verify_no_lock` names the source. The case fails a verb that checks history after the release half, and it fails a verb that lets drift win |
| C7 | Resolved. `ProcessRecord.git_commands` reads `processes` only, so it holds one entry per process. `RecordedCall.stdin` is read from the file object that `IsolatedGit._started` hands to `subprocess.run` |
| C8 | Resolved. `_spawned` returns `completed.returncode`, so the stand-in's non-zero exit reaches the verb |
| C9 | Resolved. `WorldSpec` already sets `trunk_markers` and `tree_markers` apart |
| C10 | Resolved by B5's edit |

### B7 — The rollback tests leave the engine's commit hooks to the host's `core.hooksPath`
Severity: B
Location: design.md § Testing Strategy, `test_framework_installer_commands.py`; § Correctness Properties, AC-3.3
Defect: The B5 fix sentence says the engine's commit "need[s] no setting of the host", but it gives the project no `core.hooksPath`. On this host, `git config --system --show-origin --get-all core.hooksPath` returns `file:C:/Program Files/Git/etc/gitconfig	C:\Program Files/GitDefender/lib/git-defender/hooks`. The engine adds no hooks path to a project call: only `CacheGit.global_options` adds `HOOKS_PATH_SETTING`, and `framework_settings.isolated_git_env` sets no `GIT_CONFIG_NOSYSTEM`. git-config `core.hooksPath` says that when it is set, git "will try to find your hooks in that directory … instead of in $GIT_DIR/hooks". So on this host, whether the refusing hook and the outlasting post-commit hook run depends on hooks outside the test, and so does the outcome of every rollback commit (AC-3.1).
Material-because: AC-3.3's refusing-hook case, as planned, depends on a host setting. On this host its outcome is decided by third-party hooks and not by the test's own hook, and the wave's red and green captures run on this host (`parallel-by-default.md`).
Proposed-edit: in the `test_framework_installer_commands.py` bullet, replace "`core.autocrlf false`, `user.name`, `user.email` and `commit.gpgSign false` through `git config`" with "`core.autocrlf false`, `core.hooksPath` naming a hooks directory of the test's own (empty, or holding the case's refusing or outlasting hook), `user.name`, `user.email` and `commit.gpgSign false` through `git config`".

### C11 — The outlasting post-commit hook names no seam for a bound of 600 seconds
Severity: C
Location: design.md § Correctness Properties, AC-3.3
Defect: D4 step 9 bounds the commit by `HOOKED_GIT_TIMEOUT_SECONDS` (`framework_update_issue.py`: 600). A real hook that outlasts that bound needs a 600-second test, and with a shortened bound the commit can time out before it moves `HEAD`. In that run, a restore to `HEAD` passes the case, so the case can only catch a restore to `HEAD` if `HEAD` has moved before the restore runs.
Proposed-edit: append to the AC-3.3 seam sentence ", and the outlasting post-commit hook by one that, for the git call whose subcommand is `commit`, runs the real call and then raises `subprocess.TimeoutExpired`, so `HEAD` has moved when the restore runs (`IsolatedGit.run` maps it to `GitCallError`)".

## Coverage

| Criterion | Test task(s) / planned test | Status |
|---|---|---|
| AC-1.1 | `test_decide_holds_the_locked_tag` (Hypothesis), `test_check_answers_held_from_the_working_tree_lock`, e2e step 1 | COVERED |
| AC-1.2 | `test_listing_records_rolled_back`, e2e step 1 | COVERED |
| AC-1.3 | `test_hold_read_starts_no_process` (throttled and listed) | COVERED |
| AC-2.1 | `test_file_records_rolled_back_for_trunk_hold`, e2e step 3 | COVERED |
| AC-3.1 | `test_rollback_commits_revert_and_hold`, `test_rollback_after_rollback_keeps_both_holds` | COVERED (B7 fixes its hooks too) |
| AC-3.2 | `test_plan_rollback_names_hold`, `test_apply_rollback_writes_hold` | COVERED |
| AC-3.3 | `test_rollback_refusals_leave_the_tree`, `test_rollback_conflict_restores`, `test_rollback_failure_after_revert_restores` | GAP (B7) |
| AC-3.4 | `test_rollback_option_refuses_a_tag_not_older` | COVERED |
| AC-4.1 | `test_check_history`, `test_verify_names_unheld_rollback` (also with a missing source) | COVERED |
| AC-4.2 | `test_verify_history_without_parent_or_lock` | COVERED |
| AC-4.3 | `test_verify_history_is_isolated` | COVERED |
| AC-5.1 | `test_decide_without_a_matching_hold_is_unchanged` (Hypothesis) | COVERED |
| AC-5.2 | `test_held_after`, `test_apply_keeps_newer_holds_only` | COVERED |
| UB-1 | existing `test_file_records_skipped_for_closed_issue_of_tag`, `test_a_record_of_the_update_steps_is_kept` | COVERED |
| UB-2 | existing take, hold-check, hold and release tests | COVERED |
| UB-3 | `test_rollback_moves_no_tag` | COVERED |
| UB-4 | existing suites, `test_plan_refuses_older_tag`, the no-hold cases of `test_file_records_rolled_back_for_trunk_hold` | COVERED |
| UB-5 | existing `test_lock_holds_no_url_or_hex`, `test_render_is_byte_stable`; `test_lock_with_holds_keeps_format_and_checksums` | COVERED |
| UB-6 | existing `test_verify_offline_no_process_no_socket`; `test_verify_offline_reads_no_history` | COVERED |
| UB-7 | CI `verify` job `tests` leg; `installer-e2e` job | COVERED |

E2E: `test_a_reverted_merge_held_by_the_lock_files_no_issue`, run by the `tests` leg of the `ci.yml` `verify` job (unchanged).

Verdict: NOT-TEST-READY — NOT-CLEAN (0 A, 1 B); 19 COVERED, 1 GAP
