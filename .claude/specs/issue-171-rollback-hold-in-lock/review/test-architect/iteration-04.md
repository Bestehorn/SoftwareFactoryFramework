# Test architect — design review, iteration 04 (delta)

## Iteration-03 findings

| Id | Status |
|---|---|
| B7 | Resolved. Testing Strategy, `test_framework_installer_commands.py`: the rollback tests write the values of `fx.GitFixture.identity` into the project's own config. Those values are `core.hooksPath=<hooks>`, `user.name`, `user.email`, `commit.gpgsign=false`, `tag.gpgsign=false`, `tag.forceSignAnnotated=false`, `core.autocrlf=false` and `init.defaultBranch`. `core.hooksPath` names the test's own directory: the empty `no_hooks` one, or one that holds the refusing hook. The engine adds no hooks path to a project call (`CacheGit.global_options` alone adds `HOOKS_PATH_SETTING`), so the repository's own value overrides the host's system `core.hooksPath`. The refusing-hook case can fail: a verb that commits with `--no-verify` exits 0, and a restore to the wrong commit changes `repository_state` |
| C11 | Resolved. Correctness Properties AC-3.3: the `subprocess.run` stand-in runs the real `commit` call and then raises `subprocess.TimeoutExpired`. `IsolatedGit.run` catches `subprocess.TimeoutExpired` and raises `GitCallError` (`git.py`). `_spawned` calls `subprocess.run` through the module attribute, so the stand-in reaches it. `git_call_of` steps over the `-c` pairs of `ISOLATION_PREFIX` and over `--no-optional-locks`, so it finds the subcommand of an engine argv. `HEAD` has moved when the restore runs, so a restore to `HEAD` and not to `H` leaves `HEAD` and the branch ref changed, and the case fails. No 600-second hook is needed. The fixture's own calls use `fx.REAL_RUN` (`run_bounded`), so the stand-in does not touch the oracle's reads |

The other fix sites were checked and none has a defect:
- D1 `_lock_problems`: the guarded reading refuses the same values as before.
- D2: the callers now include `previous_release`. AC-4.2's case "a parent whose lock's `release_tag` is not a release tag" exercises it.
- D4 step 4: the `COMMIT_ID_RE` / `MESSAGE_NOT_COMMIT` check moves into `resolve_commit`. No test references `commands.COMMIT_ID_RE` or `commands.MESSAGE_NOT_COMMIT`, so the move breaks no test.
- AC-4.1: `MISSING_SOURCE_NAME` exists in `test_framework_installer_commands.py` with the value `test_verify_no_lock` uses.
- AC-5.1, with holds `S`: the case fails for a `decide` that holds a tag older than the newest.
- The requirements delta adds one Residual line and no criterion, so the scope freeze holds.

### D1 — D4 still describes the outlasting case as a real post-commit hook
Severity: D
Location: design.md § D4, the paragraph after step 10
Defect: The last sentence says the tests exercise "a post-commit hook that outlasts the commit's bound". Correctness Properties AC-3.3 now provokes that case with the `subprocess.run` stand-in and not with a hook.
Proposed-edit: replace "and a post-commit hook that outlasts the commit's bound (`HEAD` is `H` after it)" with "and a commit that outlasts its bound after it moved `HEAD`, provoked as Correctness Properties AC-3.3 states (`HEAD` is `H` after it)".

## Coverage

| Criterion | Test task(s) / planned test | Status |
|---|---|---|
| AC-1.1 | `test_decide_holds_the_locked_tag` (Hypothesis), `test_check_answers_held_from_the_working_tree_lock`, e2e step 1 | COVERED |
| AC-1.2 | `test_listing_records_rolled_back`, e2e step 1 | COVERED |
| AC-1.3 | `test_hold_read_starts_no_process` (throttled and listed) | COVERED |
| AC-2.1 | `test_file_records_rolled_back_for_trunk_hold`, e2e step 3 | COVERED |
| AC-3.1 | `test_rollback_commits_revert_and_hold`, `test_rollback_after_rollback_keeps_both_holds` | COVERED |
| AC-3.2 | `test_plan_rollback_names_hold`, `test_apply_rollback_writes_hold` | COVERED |
| AC-3.3 | `test_rollback_refusals_leave_the_tree`, `test_rollback_conflict_restores`, `test_rollback_failure_after_revert_restores` (failing `add`, refusing hook, outlasting commit, failing restore) | COVERED |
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

Verdict: TEST-READY — CLEAN (0 A, 0 B, 1 D); 20 COVERED, 0 GAP
