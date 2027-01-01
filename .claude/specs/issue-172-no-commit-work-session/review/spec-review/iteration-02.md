# Spec review — iteration 02 (delta 4090b8c..bb1b689) — lane spec-review (issue #172, tier M)

## Iteration-01 A/B findings

| Id | Verdict | Evidence |
|---|---|---|
| A1 | FIXED | Glossary "Refused verb" and design.md § C3 step 1 now exempt `repos/create-for-authenticated-user` and `repos/create-in-org` (GitHub) and `tenant-scale#create-a-project` (GitLab). These are the three records `prompts/setup-claude.txt` Rule 9 "A new companion" sends, and they are declared in `github_api/families/repos.py` and `gitlab_api/families/tenant_scale.py`. § Correctness Properties AC-1.1 adds `test_the_companion_creations_are_sent`. The narrowed MR-update exemption still admits the work texts' own call. `work-issue.md` Step 7 and orchestrator PR step 4 send `--path merge_request_iid=<iid> --raw-field-file description=<path>`. `--path` is not among `call.MEMBER_DESTINATIONS` (`ARG_QUERY`, `ARG_FIELDS`, `ARG_FILES`), and `--raw-field-file` shares `ARG_FIELDS`, so `description` is the only attribute (`call.given_members`, `registry.attribute_name`). GitLab `prepare_call` looks the record up with `registry.lookup(operation_id=…, endpoint=endpoint)`, as C3 now says. |
| B1 | FIXED | In § C5 of the orchestrator, PR step 5 is not run. PR step 6's wait is the head's CI wait and ends at the end state. A single-issue run records `Phase: DONE`, and a loop marks X `pull request open` and continues at refresh → LOAD_ISSUES. QUEUE, HAND_OFF, MERGE_CLEANUP and RESOLVE are not run. SELECT steps 1 and 3 skip any existing `.locks/issue-<N>.lock`, which is the branch that was missing from the orchestrator's SELECT step 1 (live lock of another run) and step 3 (stale reclaim). DONE ("Reached when SELECT finds no not-in-progress, unlocked open issue") is then reached. `gate_issue_loop.run` `RELEASE_TERMINAL` allows a loop's DONE with no `QUEUED_PRS` without `check-landed`. AC-5.2 restricts DONE to the single-issue run. |
| B2 | FIXED | AC-6.4 now reads "and, for `unasked`, the `set` command the operator records it with", which agrees with AC-6.5. The C3 step 4 `required` line names the answer `required`, and § Correctness Properties AC-6.4 asserts the `set` command for `unasked`. |
| B3 | FIXED | AC-5.5 and the work-issue close-out bullet ("a disclosure stop included") say the close-out keeps the worktree, the branch, the remote branch where one exists and the lock, and "pushes nothing". The orchestrator bullet and the `keep-git-clean.md` clause say the same. `close-session.md` Step 6 only asserts that nothing is unpushed and never pushes, and its no-commit bullet keeps what work-issue's close-out keeps. Step 3's "push once" applies only to a red run of a pull request, and a disclosure stop has none. |

## New findings in the changed text

No A and no B.

## C — Improvements (non-gating)

- C1 AC-5.1 and design.md § C5 Step 7 say the first listing comes "after the pull request is open and `evidence/REPORT.md` is written". But REPORT.md is written before the push: see `work-issue.md` Step 6 ("produce `evidence/REPORT.md`") and DOCUMENT "before the push", and orchestrator PR step 6 ("The DOCUMENT note and the docs are already written"). So this anchor orders nothing. DL-013 says "after the close-out writes" instead. Restate the anchor as the write that actually follows `create-pr` / `mr create`, or delete "and `evidence/REPORT.md` is written".
- C2 On GitLab, design.md § C5 picks "the newest pipeline of each `ref`" from `mr checks <iid>`. `mr.py` `checks_mr` prints every pipeline of the merge request. A listing taken after a fix push, before the new head's pipeline exists, returns the previous head's red pipeline as the newest of its ref. That pipeline is then awaited (exit 10) and fixed a second time. Say that a listing after a fix push skips a pipeline already awaited.
- C3 § Correctness Properties AC-6.4 says "each refusal names its answer". The C3 `unasked` line ("records no disclosure answer") holds no `unasked` token, but AC-6.3 names that answer `unasked`. Write "records the disclosure answer unasked (<record>): the operator records it with …" so the line and the test agree.
- C4 The `issue-filing-discipline.md` clause, AC-3.2 and the Deviations bullet place "the filing gate refuses every create" under "with no companion bound". `gate_filing.run` (§ C4) refuses in every no-commit install. Restate: "in a no-commit install the filing gate refuses every create, and with no companion bound a row stays uncommitted in the hidden ledger".

## D — Nits

- D1 The close-session Step 6 row ✅ `kept for open PR #<n>` does not fit a disclosure stop, which has no pull request. Add "or `kept: no pull request (disclosure)`".
- D2 Both files say "Binding decisions: DL-001 to DL-018", but DL-019 is recorded and drives the Step 7 sentence "a sibling branch's open pull request does not hold the push". Write DL-019.

Verdict: READY
