# DevOps / IaC VERIFY — issue #95, implemented diff `origin/main...daaba35` (spec directory excluded)

Lens: CI, delivery and operability. The diff has no IaC and no workflow change. CI run 51597492559 on daaba35
(`pull_request`) is `success`. The `forge` and `forge-gitlab` jobs each report `49 passed`. In both jobs the five
`forge_framework_update.py` tests run before the ten `forge_framework_update_ask.py` tests, in file order
(`ci grep` of that run).

Checked, no A or B:
- UPDATE, both twins, every exit. Item 6 hold: the claim and lock are released, the worktree is removed, and the local
  branch goes once it is pushed. The PR and its remote branch are kept on purpose (keep-git-clean: "a queued PR's
  REMOTE branch stays"). Item 6 closed/retitled: the PR is closed and the remote branch is deleted. Item 7 landing:
  QUEUE step 4, HAND_OFF step 4 or MERGE_CLEANUP steps 2 and 3. Item 7 reverify: the claim is kept for the verdict,
  plus the `session` sentence (OPS-C6 applied). Item 8: `fail` releases the claim. The framework clone under the
  worktree's `tmp/` goes with `git worktree remove`, because `tmp/` is gitignored in installed projects
  (setup-claude.txt Part 3). A leftover worktree cannot reach item 2, because SELECT's stale-lock rule needs the old
  worktree's `.git` pointer gone.
- The hold-check and the read of N come immediately before PR step 5's merge (HAND_OFF step 1 merges "per step 5")
  and before QUEUE's enqueue. Exit 13 is treated as a stop.
- `/framework-update` settings PR. The CI wait is bounded (`wait-run`/`pipeline wait --timeout-seconds 540`,
  re-issued on 11), and a red run gets one fix pass. The worktree `.claude/worktrees/<B>` is not refused by
  `gate_claim.py` (`ISSUE_RE` = `issue-(\d+)`). Merge follows `delivery.merge`: under `direct`, approve then merge;
  under `steward`, `enqueue-pr` + `wait-landed`. The steward's `eligibility` does not require `Refs #N`, so a settings
  PR with no issue can be queued.
- E2E modules. Everything lives in the session's `sff-test-*` repository/project or under the session's
  `mkdtemp` workspace. `mode`'s worktree is a `TemporaryDirectory`, removed and pruned in `finally`
  (`ModeStep.run`). Re-lists are bounded: GitHub 180 s, GitLab 60 s, comments 120 s. Every step runs under
  `-X sff_test_marker`, and the GitHub step-6 cleanup is in a `finally`. Neither PR runs CI, because no workflow is
  pushed.
- Observability. Failures are logged to standard error (`basicConfig` default stream, `main`). A failed settings-PR
  create names the branch it left (`ModeStep._opened`, `LOG_BRANCH_LEFT`). The hold line (item 6) and the fenced
  reason (`fail`) are put on N.

### OPS-V1 — C — clients/claude/commands/framework-update.md § The settings PR item 4 (and the Kiro twin's item 4)
Defect: on the steward path, `wait-landed` is re-issued while it exits 11 and the PR is re-enqueued after every exit
10, with no limit on either. QUEUE step 3 caps this at "3 returns, or 3 hours without a landing", and D12 says the
command drives the PR "as … QUEUE drive[s] a PR".
Evidence: in `merge_steward.py`, `Steward.eligibility` answers `wait` for a PR carrying `hold_label`, and for an
unapproved PR under `require_approval`. Such a settings PR never lands, so `wait-landed` exits 11 every time.
Minimal fix: end item 4 with "After 3 returns, or 3 hours without a landing, stop waiting and report the last
`wait-landed` line and the PR."

### OPS-V2 — C — clients/claude/agents/issue-work-orchestrator.md § UPDATE items 6, 7 (reverify route) and 8
Defect: SELECT's exit 0 puts N in the session title. These exits go on at refresh → LOAD_ISSUES without dropping N
from the title. Every other path that releases an issue does drop it: FIX's ambiguous-issue release, HAND_OFF step 5
and RESOLVE. So the title keeps naming an issue the run no longer works.
Evidence: SELECT, "record it as step 4's success records a claim (`CURRENT_ISSUE`, the session title)"; the FIX,
HAND_OFF and RESOLVE sections, "drop X from the session title". The Kiro twin records no title, so it needs no change.
Minimal fix: in item 6's hold bullet, change "release the local lock and go on" to "release the local lock, drop N
from the session title ("Session title") and go on". Add the same clause before "goes on at refresh" in item 7's
reverify route and in item 8.

### OPS-V3 — C — test/forge_gitlab/forge_framework_update_ask.py `test_hold_without_update_issue`
Defect: if a step fails between `hold` and `release`, the hold issue H stays open, because no `finally` closes it.
The GitHub twin closes it in a `finally` (`_close_if_open`). This is not material: the session teardown deletes the
project, and no later `test/forge_gitlab` module reads a `framework-update*` label (Grep: only the two update
modules name one, and the other runs first).
Minimal fix: wrap the steps after `hold` in `try`/`finally`, and close H with `issue close <H>` there when it still
reads `opened`.

Verdict: READY — 0 A, 0 B, 3 C, 0 D.
CLEAN
