# Evidence report — issue #93

Tier M, three waves and one rework after VERIFY (DL-024 to DL-027). Design review: six lanes over three iterations;
tasks review: two lanes, one iteration. Delivered as PR 155, which supersedes PR 154 (wave-1 subject reworded, DL-025).

Shorthand: FU `src/payload/test/test_framework_update_issue.py`, TX `test/test_framework_update_issue_texts.py`, GH
`test/forge/forge_framework_update.py`, GL `test/forge_gitlab/forge_framework_update.py`, W1 the wave-1 modules
(`test_github_api_issue_list.py`, `test_github_api_list_prs.py`, `test_github_api_label.py`, `test_gitlab_api_label.py`,
`test_gitlab_api_mr.py`, the gate and check-helper rows); task ids are `tasks.md`'s.

| Criterion | Tests | Capture | Verdict |
|---|---|---|---|
| AC-1.1 the callers run `file` on exit 10 | TX (T-3.1) | red/wave-3, green/wave-3 | pass |
| AC-1.2 to AC-1.4, AC-1.7 tag, installed-tag no-op, found issue, labels first | FU (T-2.1) | red/wave-2, green/wave-2 | pass |
| AC-1.5 create | FU; GH, GL two filers | red/wave-2, green/wave-2, CI `forge`, `forge-gitlab` | pass |
| AC-1.6 `Origin: framework-release` allowed | gate row `test_framework_release_body_is_allowed` (T-1.2); TX | red/wave-1, green/wave-1, green/wave-3 | pass |
| AC-2.1 reconcile to the lowest number, on a list that shows the own issue | FU `test_reconcile_lists_again_until_own_issue_is_listed`, `test_unlisted_own_issue_fails_after_the_deadline`; GH, GL two filers | red/verify-rework-1, green/verify-rework-1, CI | pass |
| AC-2.2 own issue by its create number | FU | green/wave-2, green/verify-rework-1 | pass |
| AC-3.1 to AC-3.6 take: claim check, refusal, refused or failed push releases, leased takeover, record, awaiting/off | FU (T-2.1), `test_take_releases_claim_after_push_that_cannot_run`; GH, GL two racing claimers | red/wave-2, green/wave-2, green/verify-rework-1, CI | pass |
| AC-4.1, AC-4.2 the hold | FU; TX (`update.txt` step 8); GH, GL hold | red/wave-2, red/wave-3, green, CI | pass |
| AC-5.1 SELECT takes the lowest update issue first | TX (T-3.1) | red/wave-3, green/wave-3 | pass |
| AC-5.2, AC-5.3 retarget, wait on an open update PR | FU | red/wave-2, green/wave-2 | pass |
| AC-5.4 skip a closed release | FU; GH, GL skip | red/wave-2, green/wave-2, CI | pass |
| AC-6.1 to AC-6.3 `ask` label, `waiting_for_approval`, `off` | FU | red/wave-2, green/wave-2 | pass |
| AC-7.1 GitHub `issue list` | W1 `test_issue_list_prints_every_page_without_pull_requests` (T-1.3) | red/wave-1, green/wave-1 | pass |
| AC-7.2, AC-7.3 `list-prs`, `mr list`, `label create` | W1 (T-1.4 to T-1.7) | red/wave-1, green/wave-1 | pass |
| AC-8.1 to AC-8.3 atomic record under the lock, busy lock, one line and status | FU | red/wave-2, green/wave-2 | pass |
| AC-9.1, AC-9.2 setup copies the script and runs `labels`; the Writers doc | TX (`LABELS_SENTENCE` tightened in rework 1) | red/wave-3, green/wave-3, green/verify-rework-1 | pass |
| AC-10.1 one directory per process; two machines' `file` and `take` | W1 (T-1.8, T-1.9); GH, GL | red/wave-1, green/wave-1, CI | pass |
| AC-10.2 forge facts: create push onto an existing branch refused | GH, GL `test_forge_facts` | CI | pass |
| UB-1, UB-2 gate refuses missing lines, keeps the other values | existing gate rows (T-1.2) | green/wave-1 | pass |
| UB-3 the daily check unchanged | T-1.1, `test_framework_update_check_texts.py` | green/wave-1, green/wave-3 | pass |
| UB-4 claim verbs unchanged | both compat suites, `test_selection_dependencies.py`, `forge_claim_race.py` (CI) | green/wave-1, green/wave-3, CI | pass |
| UB-5 existing wrapper verbs unchanged | T-1.7, `test_github_wrapper_fork_parity.py`, `test_github_api_issues.py`, `test_gitlab_wrapper_compat.py` | green/wave-1 | pass |
| UB-6 intake keeps the four other `Origin` values | TX (T-3.1) | green/wave-3 | pass |

Red for the right reason: wave 1 (31 failed), wave 2 (134 failed), wave 3 (18 failed, 2 passed) and rework 1 (8 failed,
20 text rows passed) fail on assertions only. Green: wave 1 1487 passed, wave 2 459, wave 3 1689, rework 1 247.

Verifier (verify/verifier-report.md, PR 154 head 073e2c3): mutants killed, wave 1 8 of 8, wave 2 23 of 23, wave 3 7 of 8.
Verdict `REFUTED F-1 F-2 F-3`:
- F-1: CI run 51536975747 failed in `forge` (5 failed, 34 passed). github.com's label list did not yet show the issues the
  two filers had just created. The reconcile and the suite's list reads now list again, bounded (DL-024).
- F-2: mutant 3f (the setup prompt saying not to run `labels`) survived the text rows. The sentence oracle is tightened,
  and verify/mutant-rework-1-f2-setup-do-not-run-labels.txt shows it killed (1 failed).
- F-3: `Taking._pushed`'s `except GitStepError` branch was never run. Two push-failure rows were added, and
  verify/mutant-rework-1-f3-push-error-propagates.txt shows a re-raising mutant killed (2 failed).

Other lanes (VERIFY 01, review/review-latest.md):
- Security, best practice and test coverage: READY, C findings only.
- Standards: 2 B. Named arguments and `re.escape(pattern=...)` were fixed in rework 1. The wave-1 subject over 72
  characters was reworded on a new branch (DL-025).
- Rework 1 also refuses a `delivery.remote` or `delivery.trunk` that git would read as an option or a refspec, before the
  fetch.

Local checks: lint, format, types and security clean (`run_checks.py --group lint --group types --group security`,
5 passed). CI on c8bc302 (ci-verdict.txt): run 51547227243 `success`, every job green. `verify (tests)` 7015 and 1055
passed. `forge` 39 passed, and `forge-gitlab` 39 passed, with all five `forge_framework_update.py` tests in each. The
GitHub log shows the bounded re-list at work ("not a list with issue #10 yet; listing again"), and the GitLab twin lists
once. The trunk run after the merge is named in the issue's closing comment. Residuals:
- #95 (the update run after `take`).
- Findings-ledger rows: the list lag before `take` and the skip; the `take` push's pre-push hook in CI-outage mode;
  `take` not checking the trunk for the tag; `state_reason` on the duplicate's close (DL-026).
