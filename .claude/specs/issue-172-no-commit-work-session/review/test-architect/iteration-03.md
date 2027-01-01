# Test architect — design review, iteration 03 (delta, issue #172)

Subject: the delta d613ee6..1a1fdd9 of `requirements.md` and `design.md`, and the fix sites of S1 to S3.

## Iteration-02 findings

| Id | Status | Evidence |
|---|---|---|
| N1 | FIXED | C3 step 4: the `required` line holds `the disclosure answer required`; the `unasked` line holds `the disclosure answer unasked` and `install_mode.py set --mode no-commit --disclosure`. Neither answer phrase is a substring of the other line. The AC-6.4 entry asserts each per row, and E2E step 7 asserts `the disclosure answer required`. A wrapper that sends one answer's line for the other now fails one row. |
| N2 | FIXED | The AC-3.1 to AC-6.5 entry excepts AC-5.2's loop clause from the work-issue block. At the orchestrator section it asserts the single-issue `Phase: DONE` and `Status: COMPLETED`, the loop's `pull request open` in `issue_queue.md` and refresh → LOAD_ISSUES. The orchestrator's PR step 6 bullet holds each of them. |
| N3 | FIXED | AC-5.5 asks `keep-git-clean.md` for "the same but the watchdog". The entry names tokens per site, and every designed site holds its own: the work-issue close-out bullet (the four items, `pushes nothing`, `CronDelete`) and the Step 2 lock stop; the orchestrator close-out bullet (the four items, `pushes nothing`) and SELECT's `.locks/issue-<N>.lock` skip; close-session Step 6 (`keeps what work-issue's close-out keeps, pushes nothing and releases no claim`); the keep-git-clean worktree bullet (the four items, `pushes nothing`, no watchdog). |

Iteration-02 C1 and C2 are applied. `support.CREATE_ISSUE_SUBCOMMAND` exists as `test/forge/ephemeral.py` `CREATE_ISSUE_SUBCOMMAND = "create-issue"`, and it is reached the way `forge_framework_update.py` reaches it (`support = _support()`). The AC-5.8 entry now reads `run-identity.md` §5 (there `end state`).

## New findings

No new A or B. The changed criteria are AC-3.2, AC-5.1 and AC-5.5, plus the Glossary's merge-request update clause. Each one either keeps a phrase test at a named section whose designed text holds its tokens, or it changes no oracle. The Glossary clause now says the wrapper sends the description-only update for any merge request the token writes. That matches C3 step 1, and `test_the_merge_request_update_is_sent_with_description_alone` stays correct.

### C findings
- C1 (AC-5.1, the orchestrator site): the orchestrator's PR step 6 bullet now holds the GitLab clause `a listing taken after a push leaving out every pipeline that a listing taken before that push held`. But the entry's list of what the orchestrator maps names only `ci runs --sha` and `mr checks`. AC-5.1 stays tested, because the work-issue block asserts the clause. A loop run, though, reads the clause at the orchestrator, so the orchestrator text could drop it with every row green. Proposed edit, in the AC-3.1 to AC-6.5 entry: "`ci runs --sha`, `mr checks`" → "`ci runs --sha`, `mr checks` and its `leaving out every pipeline` clause".
- C2 (AC-3.2, the `issue-filing-discipline.md` site): the criterion says "the filing gate refuses every create", but the designed clause says "the `issue-filing-gate` gate refuses every create". The criterion's phrase is therefore not a substring of its site. Proposed edit: "AC-3.2 also the rows sentence of `issue-filing-discipline.md` "The findings ledger" (there `issue-filing-gate`, `refuses every create`, `no companion bound`, `stays uncommitted`)".

## Coverage

| Criterion | Test(s) | State |
|---|---|---|
| AC-1.1 | verb rows + control, classifier, call, companion, MR-update, steward, E2E 4, 6 | COVERED |
| AC-1.2, AC-1.3 | unreadable-record rows; create rows + message | COVERED |
| AC-1.4 | phrase tests incl. `issue-tracking.md` | COVERED |
| AC-2.1, AC-2.2 | no wrapper run + `ALLOW`; Hypothesis agreement | COVERED |
| AC-3.1, AC-3.3 | phrase tests, work-issue block, orchestrator | COVERED |
| AC-3.2 | phrase tests incl. `issue-filing-discipline.md` | COVERED (C2) |
| AC-4.1, AC-4.2 | excluded tree; keep-git-clean, close-session Step 4 | COVERED |
| AC-5.1 | phrase tests, work-issue block incl. the after-a-push clause | COVERED (C1) |
| AC-5.2 | work-issue block; orchestrator `Phase: DONE`, `issue_queue.md`, LOAD_ISSUES | COVERED |
| AC-5.3, AC-5.4 | phrase tests, work-issue block | COVERED |
| AC-5.5 | four sites, tokens per site | COVERED |
| AC-5.6, AC-5.7 | verdict rows + archive; DONE under steward | COVERED |
| AC-5.8 | seven sites, `run-identity.md` §5 `end state` | COVERED |
| AC-6.1 to AC-6.3 | set, get, bad-member rows | COVERED |
| AC-6.4 | `required` / `unasked` answer phrases + `set` command, E2E 7 | COVERED |
| AC-6.5 | phrase tests, work-issue block, orchestrator no `install_mode.py set` | COVERED |
| AC-6.6, AC-6.7 | `test_rule_8_keeps_its_text` pin, disclosure question | COVERED |
| UB-1 | committed-record rows, gates' committed rows | COVERED |
| UB-2 to UB-5 | named rows; marker first | COVERED |
| UB-6, UB-7 | Rule 6/7 pin, template, selftest; leak-guard rows | COVERED |
| E2E | both `forge_no_commit_session.py`, `forge` and `forge-gitlab` jobs | COVERED |

Verdict: READY
