# Standards review — issue #95 design, iteration 02 (delta)

## Resolution of iteration 01

| ID | Judgement | Evidence (the text that now stands) |
|---|---|---|
| B1 | RESOLVED | D11 item 6, hold bullet: "keep the PR and the remote branch, remove the worktree and, once `git log origin/framework-update-<tag>..framework-update-<tag>` prints nothing, `git branch -D framework-update-<tag>`"; closed-or-retitled bullet: "clean up as above, the local branch deleted with the remote one"; item 7: "MERGE_CLEANUP, whose `git branch -D` names `framework-update-<tag>`"; item 8: "remove the worktree and the local branch as item 6 does". Every terminal exit now meets `keep-git-clean.md` § Worktrees and branches. |
| C1 | RESOLVED | D12: "a red run fixed in one pass in a worktree of that branch (removed, with its local branch, once its fix is pushed)". |
| C2 | RESOLVED (declined, residual recorded with routing) | Residuals: "A settings branch whose PR create failed stays on the remote, and a retry pushes another: findings-ledger row."; Operability: "a push followed by a failed PR create leaves the branch on the remote, named on standard error (Residuals)". The routing is branch 4 of `issue-filing-discipline.md`. Residuals stay within the ten-line cap of `proportionality.md`. |
| C3 | RESOLVED | D13: "USAGE, EXIT STATUS, OUTPUT, THE STEPS, RECORDS, LABELS and THE FORGE (one label per `label-remove` call, the issues `skip` and `release` close, the PRs `skip` closes, the one branch it deletes) for every verb". |
| C4 | RESOLVED | D12 counterpart sentence: "**`/framework-update <subcommand>`** in V3 and **`@framework-update`** (status only) in the other CLI engines"; README row: "`/framework-update <subcommand>` (CLI V3) / `@framework-update` (other CLI engines) / "Framework Update" hook (IDE)". The README sentence D12 restates ("The prompts here read no argument") exists in `clients/kiro/README.md`, and the phrases the restatement keeps ("runs as `/name`", "takes `$ARGUMENTS`") are the ones `test/test_release_install_instructions.py` pins (`KIRO_README_FIRST`). |
| C5 | RESOLVED | D9 step 5: "bounded by the new constant `HOOKED_GIT_TIMEOUT_SECONDS`, which `GitRunner.run` takes as a `timeout` argument whose default is `framework_settings.GIT_TIMEOUT_SECONDS`". `GitRunner.run` is keyword-only today (`src/payload/scripts/framework_update_issue.py` `GitRunner.run`), so the named-parameter standard holds. |
| D1 | RESOLVED | D1: "`VerbStep` (abstract: `run() -> Outcome`, ...) with `ApproveStep`, ..., `ModeStep` and `FailStep`". |
| D2 | RESOLVED | D12: "`# Framework-Update — answer or steer the framework update (Kiro)`". |

## The changed text, checked

I checked these fix sites against the project rules and the product files they cite, and found no new A or B defect:
- AC-4.2, AC-4.7 and AC-5.2, and D11 items 2, 3, 6, 7 and 8.
- The `work-issue.md` bullet.
- D6's single quotes, D7's steward sentence, D9 steps 5 and 7, the D12 settings-PR drive and D13.
- The Testing Strategy's commit identity, and the end-to-end setup and its re-list paragraph.
- Security's fetched-code bullet, the Operability rollback, the Residuals and the Glossary.

Each cited name exists, with these anchors:
- QUEUE step 3's re-claim, QUEUE step 4's `QUEUED_PRS`, and MERGE_CLEANUP step 2's `git branch -D`, in both orchestrator twins.
- `.claude/docs/delivery.md` § 5 "Picking work back up" with `reverify`.
- `work-issue.md` Step 8's close-out.
- `delivery.steward.hold_label` `do-not-merge` (`framework_settings.py`).
- `COMMIT_IDENTITY` in both forge suites' `ephemeral.py`.
- The ledger rows "update-issue take" and "update-step list reads" in `docs/findings-ledger.md`.

The commit identity goes into the test clone's local git configuration, not an environment variable, so `no-environment-vars.md` holds. The framework clone goes under the worktree's `tmp/` and is removed, so `file-organization.md` holds. The changed text carries no line number or figure (`proportionality.md`).

### C1 — C — design.md § D7, the steward sentence (OPS-C2's fix site)
Severity: C
Location: design.md § D7, "Under the merge steward `hold-check` runs before the enqueue only: a queued update PR is stopped with `dequeue-pr <P>` ..."
Defect: The wrapper's `dequeue-pr` refuses a call without `--reason`, so the command form the sentence gives exits 2 as written.
Evidence: `src/payload/scripts/github_wrapper.py` `_register_delivery_subcommands`: `parser.add_argument(STEWARD_REASON, required=True, help="Why it leaves the queue; posted on the PR")`. The usage line there is `dequeue-pr <pr_number> --reason "..."`. `gitlab_wrapper.py` has the same usage line.
Proposed-edit: "a queued update PR is stopped with `dequeue-pr <P> --reason '<why>'` or the steward's `do-not-merge` label (`delivery.steward.hold_label`)".

Counts: A 0, B 0, C 1, D 0 (iteration 01: 1 B, 5 C, 2 D, all resolved).
Verdict: READY — CLEAN
