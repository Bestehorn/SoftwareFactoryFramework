# Test architect — design review, iteration 02 (delta)

## Iteration-01 findings

| Id | Status |
|---|---|
| B1 | Resolved: each case names its reason; its new state oracle is A1, B5 |
| B2 | Resolved: subcommand list plus `origin_uses` (matches `fx.ORIGIN` and the path) |
| B3 | Resolved: `inputs`, `option_value`, `fx.GIT_DIR_OPTION` exist (C7) |
| B4 | Resolved: the no-hold `file` cases exist; UB-4 maps them (C9) |
| C1–C6, D1 | Applied |

### A1 — AC-3.3's post-revert cases compare an index file the restore rewrites
Severity: A
Location: design.md § Correctness Properties, AC-3.3
Defect: `repository_state` includes `the index file` (`index_digest`, the SHA-256 of the index file's bytes). D4's `git reset --hard --quiet HEAD` rewrites that file with new stat data. I probed this on this host: `revert --no-commit -m 1` followed by `reset --hard --quiet HEAD` changed the index digest from `fcf23a16…` to `823ce562…`, while `ls-files --stage` stayed the same and `status --porcelain` stayed empty. So a correct verb fails the conflict case, the failing-add case and the refusing-hook case.
Material-because: AC-3.3's test, as written, cannot pass on a correct implementation, so the test-first task can only go green if its assertion is weakened.
Proposed-edit: replace the AC-3.3 bullet with "AC-3.3 — integration, one case per refusal before the revert: exit 22, the output holds that case's own reason (not hexadecimal, no lock, not a merge, not contained in `HEAD`, not an update merge, a release other than the lock's, the branch, the `status` entries), and `repository_state` and `fx.snapshot` are as before. After the revert began — a conflicting path outside the locks (exit 22, naming that path), a `git add` that fails after a clean revert, and a hook that refuses the commit (exit 1) — `fx.snapshot` and every member of `repository_state` but `the index file` are as before (the restore rewrites the index file; `the staged entries` is the index). A restore that fails too exits 1, its output naming both failures."

### B5 — The post-revert `fx.snapshot` depends on the host's `core.autocrlf`
Severity: B
Location: design.md § Testing Strategy, `test_framework_installer_commands.py`; § Correctness Properties, AC-3.3
Defect: The engine's revert and reset carry only `git.ISOLATION_PREFIX` (credential and askpass settings) and `listing_env()`, so the system's `core.autocrlf` applies to them. The fixture, by contrast, writes LF bytes and passes `core.autocrlf=false` only to its own calls (`GitFixture.identity`). On this host `git config --show-origin --get core.autocrlf` gives `file:C:/Program Files/Git/etc/gitconfig true`, and a `reset --hard` rewrote a file written as `a\n` to `a\r\n`. Every path the revert touched therefore differs in `fx.snapshot`.
Material-because: on this Windows host with Git for Windows' default config, AC-3.3's planned test fails a correct verb, and the wave's red and green captures run on this host (`parallel-by-default.md`).
Proposed-edit: append to the `test_framework_installer_commands.py` bullet: "The rollback tests give the project its own `core.autocrlf false`, `user.name`, `user.email` and `commit.gpgSign false` through `git config`, as `World.configure_identity` gives the mode rows' clone (#95 design D9), so the engine's revert, reset and commit need no setting of this host."

### B6 — AC-4.1's error-status clause has no test
Severity: B
Location: design.md § Correctness Properties, AC-4.1; § Acceptance Criteria Mapping, AC-4.1
Defect: This revision adds "or with the error status when the release half of `verify` fails" to AC-4.1, and D7 prints the history line before the release half to support it. But every planned case runs with a reachable release. A verb that runs the history check after the release half, or lets drift win over an error, passes every planned case. (`VerifyCommand` lists no refusals, so a failed fetch is `Outcome.ERROR`, exit 1.)
Material-because: AC-4.1's error-status branch is untested.
Proposed-edit: append to Correctness Properties AC-4.1: "On the same hand-revert commit with `--source` naming a missing framework (`(tmp_path / "no-framework.git").as_uri()`, as `test_verify_no_lock` names one), `verify` exits 1 and its output holds the `unheld rollback` line." In the mapping, add "(with a missing source)" after `::test_verify_names_unheld_rollback`.

### C7 — `record.inputs` lists one batch twice
Severity: C
Location: design.md § Correctness Properties, AC-4.3
Defect: `recording_processes` records a `subprocess.run` call and also the `Popen` it starts, each with the file-object stdin, so `inputs` returns one call's names twice. `test_names_only_on_stdin` sidesteps this by comparing `set(fed)`.
Proposed-edit: replace "(`record.inputs(command="cat-file")`)" with "(`record.git_commands(command=fx.CAT_FILE)` whose `stdin` names it)".

### C8 — The failing `git add` and the failing restore name no seam
Severity: C
Location: design.md § Correctness Properties, AC-3.3
Proposed-edit: append "Both are provoked by a `subprocess.run` stand-in that returns a non-zero exit for the git call whose subcommand is `add`, or also `reset` for the failing restore, and delegates every other call, as `FailingWrites` fails one write."

### C9 — The fourth `file` case needs a working-tree lock
Severity: C
Location: design.md § Testing Strategy, `test_framework_update_issue.py`
Proposed-edit: replace "`WorldSpec` gains a trunk lock;" with "`WorldSpec` gains a trunk lock and a working-tree lock, set apart as its markers are;".

### C10 — The engine's commit needs the project's own identity
Severity: C
Location: design.md § Testing Strategy, `test_framework_installer_commands.py` (D4 step 9, unchanged text)
Defect: `ProjectFixture.build` sets no `user.name`, `user.email` or `commit.gpgSign`; `World.configure_identity` exists for this.
Proposed-edit: B5's edit.

## Coverage

| Criterion | Planned test | Status |
|---|---|---|
| AC-1.1 | `test_decide_holds_the_locked_tag` (Hypothesis), `test_check_answers_held_from_the_working_tree_lock`, e2e step 1 | OK |
| AC-1.2 | `test_listing_records_rolled_back`, e2e step 1 | OK |
| AC-1.3 | `test_hold_read_starts_no_process` (throttled and listed) | OK |
| AC-2.1 | `test_file_records_rolled_back_for_trunk_hold`, e2e step 3 | OK |
| AC-3.1 | `test_rollback_commits_revert_and_hold`, `test_rollback_after_rollback_keeps_both_holds` | OK (C10) |
| AC-3.2 | `test_plan_rollback_names_hold`, `test_apply_rollback_writes_hold` | OK |
| AC-3.3 | `test_rollback_refusals_leave_the_tree`, `test_rollback_conflict_restores`, `test_rollback_failure_after_revert_restores` | GAP (A1, B5) |
| AC-3.4 | `test_rollback_option_refuses_a_tag_not_older` | OK |
| AC-4.1 | `test_check_history`, `test_verify_names_unheld_rollback` | GAP (B6) |
| AC-4.2 | `test_verify_history_without_parent_or_lock` | OK |
| AC-4.3 | `test_verify_history_is_isolated` | OK (C7) |
| AC-5.1 | `test_decide_without_a_matching_hold_is_unchanged` (Hypothesis) | OK |
| AC-5.2 | `test_held_after`, `test_apply_keeps_newer_holds_only` | OK |
| UB-1 | existing `test_file_records_skipped_for_closed_issue_of_tag`, `test_a_record_of_the_update_steps_is_kept` | OK |
| UB-2 | existing take, hold-check, hold and release tests | OK |
| UB-3 | `test_rollback_moves_no_tag` | OK |
| UB-4 | existing suites, `test_plan_refuses_older_tag`, the no-hold cases of `test_file_records_rolled_back_for_trunk_hold` | OK (C9) |
| UB-5 | existing `test_lock_holds_no_url_or_hex`, `test_render_is_byte_stable`; `test_lock_with_holds_keeps_format_and_checksums` | OK |
| UB-6 | existing `test_verify_offline_no_process_no_socket`; `test_verify_offline_reads_no_history` | OK |
| UB-7 | CI `verify` job `tests` leg; `installer-e2e` job | OK |

E2E: `test_a_reverted_merge_held_by_the_lock_files_no_issue`, run by `ci.yml`'s `verify` job, `tests` leg.

Verdict: NOT-TEST-READY — NOT-CLEAN (1 A, 2 B); 18 OK, 2 GAP
