# DevOps / IaC review — issue #95 design, iteration 02 (delta)

Scope: my iteration-01 findings, the residual for OPS-C4, and the text the fixes changed, read for CI, delivery and
operability. There is still no IaC. CI runs both forge suites with `--workers 1` (`.github/workflows/ci.yml` jobs
`forge` and `forge-gitlab`), so the new module runs after `forge_framework_update.py` in file order as the design now
says, because `.` sorts before `_`.

## Resolution

| Finding | Judgement | Evidence (the text that now stands) |
|---|---|---|
| OPS-B1 | RESOLVED | AC-5.2: "`prompts/update.txt` stops, other than at its step 2 for `<tag>` (AC-4.7)". AC-4.7: a returned issue is "claimed again with `take` … and worked as `.claude/docs/delivery.md` §5 works returned work". D11 item 7: the step 2 "already current" stop "is returned work … (a fix PR `Refs #<N>` from this worktree through items 5 to 7, or the `reverify` label with the evidence), never with `fail`". Item 8 excludes "step 2 for `<tag>`". The `take` gap is a Residual, and `docs/findings-ledger.md` holds its row ("update-issue take \| take skips the trunk-carries-tag check"). |
| OPS-B2 | RESOLVED | End-to-end check: "On GitHub, before each verb that reads a label's list after a write of that label, the test first awaits that list with the bounded re-list …". It covers `approve` (step 3), the `hold-check`s and `release` of step 7, and the `hold`, `hold-check` and `release` of step 10. I checked each against D4, D6 and D7: every list those verbs read is covered. |
| OPS-B3 | RESOLVED | D11 item 6, hold bullet: "remove the worktree and, once `git log origin/framework-update-<tag>..framework-update-<tag>` prints nothing, `git branch -D framework-update-<tag>`". Closed-or-retitled bullet: "the local branch deleted with the remote one". Item 8: "remove the worktree and the local branch as item 6 does". |
| OPS-C1 | applied | Item 7: "any exit but 0 at that re-take ends this run's hold on N as item 6's hold bullet does, and the PR leaves `QUEUED_PRS`". |
| OPS-C2 | applied | D7: "a queued update PR is stopped with `dequeue-pr <P>` or the steward's `do-not-merge` label (`delivery.steward.hold_label`)". The key exists (`framework_settings.py` `PREFIX_STEWARD`, `_STEWARD_ROWS` `hold_label`), and so does the verb (`github_wrapper.py` / `gitlab_wrapper.py` `dequeue-pr`). |
| OPS-C3 | applied | Operability: "rolled back by an ordinary revert PR; … `file` then reads the tag as skipped from the closed N (#93 `Filing._skipped`)". This matches `Filing.run` and `_skipped`. |
| OPS-C4 | declined → Residual, routed | Residuals: "A settings branch whose PR create failed stays on the remote, and a retry pushes another: findings-ledger row." Operability names the branch on standard error and points to Residuals. The routing is named, and the row is written with the change (`issue-filing-discipline.md`). |
| OPS-C5 | applied | Setup: "under directory names of its own". "The module runs after `forge_framework_update.py` in file order … Its setup asserts only that no update issue is open and no hold is on". |

## New findings in the changed text

### OPS-B4 — B — design.md § D11 item 7 (the `reverify` route of returned work)
Severity: B
Location: design.md § D11 item 7, the sentence on update.txt step 2's "already current" stop (AC-4.7)
Defect: The fix sends the update run down a new exit, delivery.md §5's `reverify` route, but never says how the run
ends there. Items 6 and 8 each state their ending; this route states none of it:
- On this path `take` has just pushed `framework-update-<tag>` at the trunk's tip with the empty lease. The landed
  PR's branch was already deleted (MERGE_CLEANUP and delivery.md §3 step 6 delete it), and `Taking._take` pushes `tip`
  when `read_tip is None`. No PR opens on the `reverify` route, so nothing deletes that remote branch.
- Nothing removes the worktree or the local branch.
- Nothing says what happens to the claim. The SELECT exit-0 sentence keeps the claim only "until UPDATE ends". A claim
  is live exactly while its label exists (`github_api/commands/claim.py` docstring). The steward's `reverify`
  consumes only the `reverify` label, and `needs-rework` stays (`merge_steward.py` `reverify`). So if the run releases
  the claim at that end, SELECT's update-first rule takes N again on its next pass. It pushes the branch again, stops
  at step 2 again and asks for another redeploy, before the watcher has judged the first one.
Evidence: `src/payload/scripts/framework_update_issue.py` `Taking._take` and `_pushed` (empty lease, `CREATE_ACCEPTED`);
`clients/claude/agents/issue-work-orchestrator.md` MERGE_CLEANUP (the remote branch deleted after the merge) and SELECT
"returned work included"; `.claude/docs/delivery.md` §3 step 5 ("The tracker claim … STAYS until the watcher verifies
the issue") and §5; `merge_steward.py` `Steward.reverify` (`remove=[label]` only); `keep-git-clean.md` "Worktrees and
branches" (each run leaves no worktree, branch or lock of its own behind).
Material-because: unmaintainable-by-rule `keep-git-clean.md`. Each run that takes this route leaves its remote branch,
its worktree and its local branch behind.
Proposed-edit: in D11 item 7, after "never with `fail`.", add: "On the `reverify` route no PR opens: the run deletes
`framework-update-<tag>` (`delete-remote-branch` / `delete-branch`), which `take` pushed at the trunk's tip for this
claim. It removes the worktree and the local branch as item 6 does. It keeps the claim for the verdict watcher's
verdict (`.claude/docs/delivery.md` §3 step 5), releases the local lock and goes on at refresh → LOAD_ISSUES."

No other A or B defect in the changed text. Checked:
- AC-4.7, AC-5.2, and D11 items 2 and 6 to 8.
- D7's steward sentence.
- The end-to-end setup and its wait paragraph.
- Operability's rollback and failure bullets.
- The OPS-C4 and `take` residuals.

Verdict: NOT-READY — 0 A, 1 B (new: OPS-B4), 0 C, 0 D. Iteration-01 B findings: 3 of 3 resolved.
NOT-CLEAN (0 A, 1 B)
