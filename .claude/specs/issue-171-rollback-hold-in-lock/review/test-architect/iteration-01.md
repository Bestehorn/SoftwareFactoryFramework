# Test architect — design review, iteration 01

### B1 — AC-3.3's "naming the reason" has no oracle
Severity: B
Location: design.md § Correctness Properties, AC-3.3
Defect: Each refusal case asserts only exit 22 and an unchanged HEAD, index and `status --porcelain`, never the reason named, so a case passes through any earlier refusal than the one it builds.
Material-because: AC-3.3 requires the refusal to name the reason; `test_plan_refuses_older_tag` asserts the named tags as the precedent.
Proposed-edit: "AC-3.3 — integration, one case per refusal: exit 22, the output holds that case's own reason (not hexadecimal, no lock, not a merge, not contained in `HEAD`, not an update merge, a release other than the lock's, the branch, the `status` entries, the unmerged paths by name), and `repository_state` and `fx.snapshot` are as before. A conflicting path outside the locks (exit 22, naming that path) and a hook that refuses the commit (exit 1) each leave them as before."

### B2 — AC-3.1's "push nothing" oracle reads an origin the fixture never creates
Severity: B
Location: design.md § Correctness Properties, AC-3.1
Defect: `fx.make_project` sets `origin` to a path that does not exist (`ProjectFixture.build` asserts it), so "its refs are unchanged" compares nothing and a push whose failure the verb ignores passes.
Material-because: AC-3.1 "push nothing" is untested.
Proposed-edit: replace "No push reached the `origin` (its refs are unchanged)." with "No recorded git process has the subcommand `push`, `fetch`, `pull`, `remote` or `ls-remote`, and `origin_uses(record=..., origin=project.origin)` is empty, as `test_apply_commits_nothing` asserts for `apply`."

### B3 — AC-4.3's oracle cannot see a cache or source read
Severity: B
Location: design.md § Correctness Properties, AC-4.3; § Acceptance Criteria Mapping, AC-4.3
Defect: `fx.isolation_failures` checks only the prefix, `env`, the directory, the shell and standard input, so a history read through `CacheGit` (`--git-dir=<cache>`, isolated) or from the source passes; and the release half of the same `verify` reads the cache, so the history read's calls are not told apart.
Material-because: AC-4.3 (neither the bare cache nor the framework source) is untested.
Proposed-edit: "AC-4.3 — integration: exactly one recorded git process carries standard input naming `HEAD^1:config/framework-lock.json` (`record.inputs(command="cat-file")`); it is `cat-file --batch`, starts with the isolation prefix, runs in the project root, carries no `--git-dir=` option (`GitCall.option_value(prefix=fx.GIT_DIR_OPTION)` is None) and names neither the framework URL nor a path under `framework-cache`."

### B4 — UB-4 for `file` over a trunk lock with no hold has no test
Severity: B
Location: design.md § Correctness Properties, UB-4; § Acceptance Criteria Mapping, UB-4
Defect: UB-4 is mapped to the existing suites, but no `WorldSpec` puts a lock at the trunk, so `file` over a trunk lock with no hold, or holding only another tag, never runs; a check that holds whenever a lock exists passes every planned test.
Material-because: UB-4 ("a lock with no hold … in `file`") is not protected.
Proposed-edit: append to § Testing Strategy, `test_framework_update_issue.py`: "`test_file_records_rolled_back_for_trunk_hold` is parametrized as `test_file_exits_landed_when_trunk_carries_tag` is: a trunk lock holding the tag (held); a trunk lock without `held_releases`, and one holding only an older tag (each created, with the line and `harness.forge.operations()` of the same world without a lock); a working-tree lock holding the tag over a trunk lock without it (created)."

### C1 — AC-1.3's process oracle covers the throttled path only
Severity: C
Location: design.md § Correctness Properties, AC-1.3
Proposed-edit: append "A listed call with a hold starts exactly the processes the same listed call without a lock starts (`rev-parse --git-common-dir` and one `ls-remote`)."

### C2 — AC-3.4 names no verb
Severity: C
Location: design.md § Correctness Properties, AC-3.4
Proposed-edit: "AC-3.4 — example: `plan --rollback` and `apply --rollback`, each with the lock's own tag and with a newer tag, exit 22 with the project snapshot unchanged."

### C3 — AC-3.2 has no baseline for "the plan's lines"
Severity: C
Location: design.md § Correctness Properties, AC-3.2
Defect: `plan` without `--rollback` refuses an older tag (UB-4), so no CLI run gives "the plan's lines".
Proposed-edit: "`plan --rollback`'s lines are the literal lines of the plan from `NEWER_TAG` to `OLDER_TAG` built from `fx.INSTALLED`, then `hold`, a TAB and `NEWER_TAG`; the snapshot is unchanged. `apply --rollback`'s lock records `OLDER_TAG` and holds `NEWER_TAG`."

### C4 — The second rollback needs a third release
Severity: C
Location: design.md § Correctness Properties, AC-3.1
Defect: `fx.FIXTURE_RELEASES` holds two releases and `make_framework` requires every tag before `SIDE_TAG`, so two update merges need one more release.
Proposed-edit: append "The second rollback runs on a framework of `OLDER_TAG`, `NEWER_TAG` and `v2000.01.03.1`."

### C5 — AC-4.2 omits a parent lock whose `release_tag` is no release tag
Severity: C
Location: design.md § Correctness Properties, AC-4.2
Proposed-edit: "AC-4.2 — integration: a root commit, a parent without a lock, and a parent whose lock's `release_tag` is not a release tag name nothing for history."

### C6 — UB-1 and AC-1.1 meet on a skipped record of a held tag
Severity: C
Location: requirements.md § Unchanged behaviour, UB-1
Defect: AC-1.1/AC-1.2 replace a `held skipped` record of a held tag, which UB-1's "keep that record" forbids as written; the AC-1.1 property draws such records.
Proposed-edit: after "(`framework_update_check._is_kept`)" add "for a tag the working tree's lock does not hold".

### D1 — e2e step 4: "the stub's file is absent or empty"
Severity: D

## Coverage

| Criterion | Planned test | Status |
|---|---|---|
| AC-1.1 | `test_decide_holds_the_locked_tag` (Hypothesis), `test_check_answers_held_from_the_working_tree_lock`, e2e step 1 | OK |
| AC-1.2 | `test_listing_records_rolled_back`, e2e step 1 | OK |
| AC-1.3 | `test_hold_read_starts_no_process` (`assert_only_rev_parse` precedent) | OK (C1) |
| AC-2.1 | `test_file_records_rolled_back_for_trunk_hold`, e2e step 3 (stub wrapper) | OK |
| AC-3.1 | `test_rollback_commits_revert_and_hold`, `test_rollback_after_rollback_keeps_both_holds` | GAP (B2) |
| AC-3.2 | `test_plan_rollback_names_hold`, `test_apply_rollback_writes_hold` | OK (C3) |
| AC-3.3 | `test_rollback_refusals_leave_the_tree`, the two abort tests | GAP (B1) |
| AC-3.4 | `test_rollback_option_refuses_a_tag_not_older` | OK (C2) |
| AC-4.1 | `test_check_history`, `test_verify_names_unheld_rollback` | OK |
| AC-4.2 | `test_verify_history_without_parent_or_lock` | OK (C5) |
| AC-4.3 | `test_verify_history_is_isolated` | GAP (B3) |
| AC-5.1 | `test_decide_without_a_matching_hold_is_unchanged` (Hypothesis) | OK |
| AC-5.2 | `test_held_after`, `test_apply_keeps_newer_holds_only` | OK |
| UB-1 | existing `test_file_records_skipped_for_closed_issue_of_tag`, `test_a_record_of_the_update_steps_is_kept` | OK |
| UB-2 | existing take, hold-check, hold and release tests | OK |
| UB-3 | `test_rollback_moves_no_tag` (`EVERY_REF` carries object ids) | OK |
| UB-4 | existing suites, `test_plan_refuses_older_tag` | GAP (B4) |
| UB-5 | existing `test_lock_holds_no_url_or_hex`, `test_render_is_byte_stable`; `test_lock_with_holds_keeps_format_and_checksums` | OK |
| UB-6 | existing `test_verify_offline_no_process_no_socket`; `test_verify_offline_reads_no_history` | OK |
| UB-7 | CI `verify` job `tests` leg; `installer-e2e` job | OK |

E2E: `test_a_reverted_merge_held_by_the_lock_files_no_issue`, run by `ci.yml` `verify` job, `tests` leg (`run_checks.py --group tests` → `run_tests.py` over `testpaths` ⊃ `src/payload/test`).

Verdict: NOT-TEST-READY — NOT-CLEAN (0 A, 4 B); 16 COVERED, 4 GAP
