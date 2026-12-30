# Evidence report — issue #171, a rollback held in the lock

Every capture path is relative to `evidence/`. A wave's red capture fails on assertions
(`red_for_right_reason.py` printed `OK` for waves 1 to 5, verifier iteration 1 item 4); its green capture
passes with no skip and no xfail.

| Criterion | Tests (task) | Red | Green | Verifier | Verdict |
|---|---|---|---|---|---|
| AC-1.1 | `lock_holds` rows, `test_decide_holds_the_locked_tag` (1.1); `test_check_answers_held_from_the_working_tree_lock` (2.2); `CONTRACT_PHRASES` `rolled-back` (4.2); F.1; `test_the_hold_from_a_configured_target_is_read_from_the_framework_roots_lock` (after the merge of #182, DL-013) | red/wave-1, wave-2, wave-4 | green/wave-1, wave-2, wave-4, final; regress/ci-52768151356-226b795 | not refuted | PASS |
| AC-1.2 | `test_check_answers_held_from_the_working_tree_lock`, `test_listing_records_rolled_back` (2.2); F.1 | red/wave-2 | green/wave-2, final | not refuted | PASS |
| AC-1.3 | `test_hold_read_starts_no_process` (2.2) | red/wave-2 | green/wave-2 | not refuted | PASS |
| AC-2.1 | `test_file_records_rolled_back_for_trunk_hold` (2.3); F.1 | red/wave-2 | green/wave-2, final | not refuted | PASS |
| AC-3.1 | `test_rollback_commits_revert_and_hold`, `test_rollback_after_rollback_keeps_both_holds` (4.1); `test_rollback_keeps_first_parent_holds` | red/wave-4 | green/wave-4 | R-2 killed: verify/iteration-2-r2-held-lock | PASS |
| AC-3.2 | `test_plan_rollback_names_hold`, `test_apply_rollback_writes_hold` (3.2) | red/wave-3 | green/wave-3 | not refuted | PASS |
| AC-3.3 | `test_rollback_refusals_leave_the_tree`, `test_rollback_conflict_restores`, `test_rollback_failure_after_revert_restores` (4.1); `test_rollback_refuses_merges_without_lock_or_release`, `test_revert_merge_raises_on_other_exits` | red/wave-4 | green/wave-4, green/rework-1 | R-3 killed: verify/iteration-2-r3-* (five mutants) | PASS |
| AC-3.4 | `test_rollback_option_refuses_a_tag_not_older` (3.2) | red/wave-3 | green/wave-3, green/rework-1 | not refuted | PASS |
| AC-4.1 | `test_check_history` (3.1); `test_verify_names_unheld_rollback` (5.1) | red/wave-3, wave-5 | green/wave-3, wave-5, green/rework-1 | not refuted | PASS |
| AC-4.2 | `test_verify_history_without_parent_or_lock` (5.1); `test_verify_history_with_unreadable_previous_lock` | red/wave-5 | green/wave-5 | R-4 killed: verify/iteration-2-r4-unparsed, -r4-not-object | PASS |
| AC-4.3 | `test_verify_history_is_isolated`, `test_verify_offline_reads_no_history` (5.1) | red/wave-5 | green/wave-5 | not refuted | PASS |
| AC-5.1 | `test_decide_without_a_matching_hold_is_unchanged` (1.1) | red/wave-1 | green/wave-1 | not refuted | PASS |
| AC-5.2 | `render_lock`/`read_lock` rows, `test_held_after` (2.1); `test_apply_keeps_newer_holds_only` (3.2); `test_apply_rollback_keeps_newer_holds` | red/wave-2, wave-3 | green/wave-2, wave-3 | R-1 killed: verify/iteration-2-r1-new-holds | PASS |
| UB-1 | the four worlds of 2.3; F.1 | red/wave-2 | green/wave-2, final | not refuted | PASS |
| UB-2 | the unchanged `take`, `hold-check`, `hold`, `release` rows (2.3) | — | green/wave-2 | not refuted | PASS |
| UB-3 | `test_rollback_moves_no_tag` (4.1) | red/wave-4 | green/wave-4 | not refuted | PASS |
| UB-4 | the unchanged `decide` and `run_check` rows (1.1, 2.2), `test_plan_refuses_older_tag` (3.2) | — | green/wave-1, wave-2, wave-3 | not refuted | PASS |
| UB-5 | `test_lock_holds_no_url_or_hex`, `test_render_is_byte_stable`, `test_lock_with_holds_keeps_format_and_checksums` (2.1) | red/wave-2 | green/wave-2 | not refuted | PASS |
| UB-6 | `test_verify_offline_no_process_no_socket`, `test_verify_offline_reads_no_history` (5.1) | red/wave-5 | green/wave-5 | not refuted | PASS |
| UB-7 | the pins of 1.2 and 5.2; F.1's run of every suite UB-7 names | — | green/wave-1, wave-5, final | not refuted | PASS |

## Verification

- Adversarial verifier: iteration 1 `REFUTED R-1 R-2 R-3 R-4` (two surviving mutants, unexercised refusals); five
  tests added; iteration 2 `VERIFIED`, every R-1 to R-4 mutant killed (`verifier-report.md`).
- VERIFY panel, one delta pass over the diff: one B (a duplicate of `lock._release_key` in `verifying.py`), fixed by
  task R.1 with the C items it carried; the other C and D items applied or routed to the findings ledger
  (`review/review-latest.md`). R.1's paired tests: `green/rework-1.txt` (372 passed) and `green/rework-1-texts.txt`
  (60 passed, the remaining suites that read both `framework-update` texts).
- Lint, types and security, `run_checks.py --group lint --group types --group security`: ruff, mypy and bandit pass;
  detect-secrets flagged quoted git object ids in two verifier captures, which the baseline now records as audited
  false positives.

## CI

- Run 52755267353 on `e738f94` (PR #208): `completed`, `success`; all nine jobs succeeded, `verify (tests)` (the
  whole suite, UB-7) and both `installer-e2e` legs included (`regress/ci-52755267353-e738f94.txt`). The push waited on
  the clone's hooks: the system Code Defender hooks refused it until `scripts/setup-hooks.sh` set the local
  `core.hooksPath` to `.githooks`.
- Run 52768151356 on `226b795` (PR #208): `completed`, `success`; all nine jobs succeeded
  (`regress/ci-52768151356-226b795.txt`). Before that push, origin/main had gained issue 182 (the framework root,
  f6ff05b) and issues 188 and 177 (cc6d09e). Both were merged into the branch (DL-012, DL-013), and the head adds the
  test that the hold is read from the framework root's lock.
- CI runs for this change: 2 (run 52755267353 for the batch, run 52768151356 after integrating main), plus one run
  for each commit that records a verdict.

## Diff

`git diff --stat origin/main...226b795`: 101 files changed, 11662 insertions, 240 deletions. Outside the spec
directory there are 23 files: the installer package (`lock.py`, `commands.py`, `git.py`, `verifying.py`, `cli.py`),
the update check and the update issue, their tests, both `/framework-update` texts, the docs and `.secrets.baseline`.
