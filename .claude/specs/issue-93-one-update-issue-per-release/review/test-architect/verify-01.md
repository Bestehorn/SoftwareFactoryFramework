# Test architect — VERIFY, iteration 01 (issue #93, 37995cd..073e2c3)

No A and no B. Every criterion has a committed test whose oracle fails without the behaviour. The red captures
fail on assertions. Wave 1 has 31 failed: `hasattr`, argparse exit 2 read as each row's exit assertion, and the
`inspect.signature` assertion. Wave 2 has 134 failed, every one on `MISSING_SCRIPT`. Wave 3 has 18 failed and 2
passed, the passes being the UB-6 rows, as tasks.md says. The green captures pass 1487, 459 and 1689. Each capture's
command and task header match its wave in tasks.md. No new or changed test module holds a skip or an xfail. The lines
removed from changed test files are docstring lines. Rerun at 073e2c3 (twelve affected modules): `361 passed in 365.45s`.

Property tests are used only for AC-1.4, AC-2.1/2.2 and AC-5.2 to AC-5.4, which quantify over sets of issues.
`FakeForge.list_issues` answers highest number first, and the decoy titles include an invalid calendar date and
extra text. So a script that takes the first entry, or skips `release_tag_key`, fails. AC-2.2 draws `own` from the
set, so closing anything but the number the create returned fails.

End-to-end twins. Both modules run the five steps of design § End-to-end check with its pass conditions, and both are
collected by `python_files = forge_*.py` under CI's `forge` and `forge-gitlab` jobs. Both forges compare the whole
claimer, host and run id: GitHub `claim.py` `_acquire_claim_label` checks `label.holder != claimer`, and GitLab
`issue.py` `_refuse_unless_named` checks `label.claimer == claimer`. The one claim label is created once and names
exactly one claimer. So GitLab's distinct `--run-id` on one runner host gives two distinct claimers, just as GitHub's
distinct `--host` does. Each twin proves AC-10.1's one holder: exactly one take exits 0 and the other 16, the branch
is at the trunk tip, and the label names the winner. GitHub compares the description `host=… run=…`; GitLab compares
`run=` to the winner's run id. Only the winner's result file changes. GitLab rewrites both files to `available`
first, so a winner's write shows. Two harmless differences: GitLab's step 2 takes in A alone, which still meets
design step 2, and GitLab reuses `_REUSED._invoke_together`, so `test/forge_gitlab/ephemeral.py` has no change.

### C1 — The worker halves of AC-3.2, AC-3.3 and AC-3.5 have no phrase row
Severity: C
Location: test/test_framework_update_issue_texts.py § `UPDATE_STEP_PHRASES` (AC-3.2, AC-3.3, AC-3.5)
Defect: "the worker SHALL return to other work" (AC-3.2, AC-3.3) and "the worker SHALL keep the claim and the branch"
(AC-3.5) are stated only in both orchestrators' `## SELECT`. That text says "keeps the claim", "goes on to select its
next issue" and "goes on without it", and no test reads those phrases. The script half is pinned:
`test_take_records_in_progress_and_keeps_claim` sends no release, and AC-3.2/3.3 exit 16. The tasks review accepted
T-2.1 as the coverage of these criteria.
Material-because: none at A/B. The exit statuses the worker acts on are pinned, and the texts hold the phrases today.
Proposed-edit: in `test/test_framework_update_issue_texts.py`, add
`"keeps the claim", "goes on to select its next issue", "goes on without it"` to `UPDATE_STEP_PHRASES`.

## Coverage (`i::` test_framework_update_issue.py, `t::` test_framework_update_issue_texts.py, `e2e` both twins)

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | t::every_caller_runs_file_after_the_check (6 sections, order, once) | COVERED |
| AC-1.2 | i::file_without_available_record_changes_nothing (6 records, bytes kept) | COVERED |
| AC-1.3 | i::file_exits_landed_when_trunk_carries_tag (tree vs trunk) | COVERED |
| AC-1.4 | i::file_records_lowest_open_issue_of_tag_or_newer (property) | COVERED |
| AC-1.5 | i::file_creates_issue_with_notes_of_releases_crossed; e2e two_filers | COVERED |
| AC-1.6 | gate::framework_release_body_is_allowed; t::filing_texts_name_framework_release | COVERED |
| AC-1.7 | i::file_creates_absent_labels_before_issue | COVERED |
| AC-2.1 | i::reconcile_keeps_lowest_and_closes_only_own (property); e2e two_filers | COVERED |
| AC-2.2 | i::reconcile_keeps_lowest_and_closes_only_own (property) | COVERED |
| AC-3.1 | i::take_pushes_with_empty_lease (argv, remote tip) | COVERED |
| AC-3.2 | i::take_pushes_nothing_after_live_or_refused_claim (C1) | COVERED |
| AC-3.3 | i::take_releases_claim_after_refused_push (`!`, `=`, gone); i::forge_classes (C1) | COVERED |
| AC-3.4 | i::take_over_dead_holder_branch_by_lease (ancestor, own, moved; `assert_leased`) | COVERED |
| AC-3.5 | i::take_records_in_progress_and_keeps_claim (C1) | COVERED |
| AC-3.6 | i::take_claims_nothing_when_waiting_off_or_not_update_issue (6 cases) | COVERED |
| AC-4.1 | i::take_records_hold_before_claim (claim at hold+1); e2e hold_stops_take | COVERED |
| AC-4.2 | i::hold_check_status (lock held too); t::update_merge_runs_hold_check_first; e2e | COVERED |
| AC-5.1 | t::select_takes_update_issue_first | COVERED |
| AC-5.2 | i::file_retargets_without_update_pr_and_waits_with_one (property); i::forge_classes | COVERED |
| AC-5.3 | the same property, PR branch; i::forge_classes | COVERED |
| AC-5.4 | i::file_records_skipped_for_closed_issue_of_tag (property); e2e closed_issue | COVERED |
| AC-6.1 | i::mode_decides_waiting_label_and_off_calls_nothing (label before retitle) | COVERED |
| AC-6.2 | i::mode_decides (found labelled/unlabelled); retarget property | COVERED |
| AC-6.3 | i::mode_decides (file, take, hold-check: 13, no call, bytes kept) | COVERED |
| AC-7.1 | test_github_api_issue_list (pages, `pull_request` out, default `open`) | COVERED |
| AC-7.2 | test_github_api_list_prs (`owner:branch`); test_gitlab_api_mr (states, pages) | COVERED |
| AC-7.3 | test_github_api_label, test_gitlab_api_label (read-back found 0, absent 1); e2e facts | COVERED |
| AC-8.1 | i::records_are_check_records (`write_atomically` spy, lock not free) | COVERED |
| AC-8.2 | i::busy_lock_does_nothing (12, bounded; `labels`, `hold-check` run) | COVERED |
| AC-8.3 | i::each_outcome_line_and_status (30 cases); i::docstring_states_every_status | COVERED |
| AC-9.1 | t::setup_copies_script_and_runs_labels | COVERED |
| AC-9.2 | t::docs_name_the_script | COVERED |
| AC-10.1 | e2e two_filers, two_racing_claimers (both forges); test_forge_support, test_forge_gitlab_support | COVERED |
| AC-10.2 | e2e forge_facts (both forges) | COVERED |
| UB-1 | gate::other_origins_and_rationales_unchanged (each line removed); existing gate rows | COVERED |
| UB-2 | gate::other_origins_and_rationales_unchanged (4 x 4 allowed, 4 refused) | COVERED |
| UB-3 | test_framework_update_check public helpers; existing check and texts rows | COVERED |
| UB-4 | existing claim rows (wave-1 green), test_selection_dependencies (wave-3 green), forge_claim_race (CI) | COVERED |
| UB-5 | test_gitlab_api_label absent-label row; fork parity, issues, gitlab compat (wave-1 green) | COVERED |
| UB-6 | t::intake_never_drafts_framework_release | COVERED |

COVERED 40, GAP 0. 0 A, 0 B, 1 C, 0 D. The tasks.md E2E final check stays open until CI's `forge` and `forge-gitlab`
run on the pushed SHA.

Verdict: READY
