# DevOps / IaC review — design, iteration 02 (issue #171, tier M, delta mode)

## Iteration-01 findings

- C1 (backwards-tag check has no automated runner; D7's `HEAD^1` contexts) — RESOLVED. D7 "The previous trunk commit"
  bullet, the Residuals bullet in both files and the Requirement 4 user story carry the proposed text; design.md keeps
  the actions/checkout `fetch-depth` citation.
- C2 (operator text omits that an older release reads no hold) — RESOLVED. D8 "The commands" ends with the `skip` route
  for the update issue `file` opens after rolling back to a release without the hold.
- C3 (rollback verb exercised on Ubuntu only) — RESOLVED. design.md § Residuals carries the Ubuntu-only bullet.
- C4 (no outcome for a failed `git revert --abort`) — RESOLVED through BP-B1. D4 now restores with
  `git reset --hard --quiet HEAD`, names both failures when that fails too (AC-3.3 restated to match), and the AC-3.3
  row and test list carry the failing-restore case. The delta's git claims check out: `builtin/reset.c` runs
  `remove_branch_state` under `if (!pathspec.nr)`; `sequencer.c` `rollback_single_pick` calls `reset_merge`, which
  runs `reset --merge`; git-scm.com git-reset DISCUSSION row "A B C C" lists `--merge (disallowed)`;
  git-scm.com git-revert documents `--no-rerere-autoupdate`. `git.ISOLATION_PREFIX` sets no hooks path for project
  calls, so the hooked commit and the reset run as D4 states.

## New findings

### C1 — The both-failures reason names no recovery, and the obvious one is a command D4 shows git refuses
Severity: C
Location: design.md § D4 "Steps" (the paragraph after step 10)
Defect: When `git reset --hard --quiet HEAD` fails too, the reason says only that the working tree holds an
unfinished revert. The command an operator reaches for on an unfinished revert is `git revert --abort`, which D4
itself shows is `git reset --merge` (`sequencer.c` `rollback_single_pick` → `reset_merge`) and which git refuses for a
lock file written and not yet staged, the failing-`git add` case (git-scm.com git-reset, DISCUSSION, "A B C C").
Proposed-edit: "… and says that the working tree holds an unfinished revert." → "… and says that the working tree
holds an unfinished revert, which `git reset --hard HEAD` discards once the named cause is removed."

CLEAN
