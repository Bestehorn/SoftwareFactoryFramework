# DevOps / IaC review — issue #95 design, iteration 01

The change has no IaC. CI needs no edit: both forge `pytest.ini` files collect `forge_*.py`, so the `forge` and
`forge-gitlab` jobs run the new modules. Neither module has a human step, and the session teardown deletes the
repository with its branches, PRs, issues and labels.

### OPS-B1 — B — design.md § D11 item 8 (AC-5.1)
Defect: The design re-applies a landed update after the verdict watcher returns it, and marks it needs-operator.
On a red post-deploy check the watcher adds `verification-failed` and `needs-rework`, deletes `sff-claim-<N>` and
removes `awaiting-verification`. SELECT's update-first rule then picks N before any other work. `take` does not check
whether the update has landed, so it pushes a fresh `framework-update-<tag>` at the trunk tip. update.txt step 2 then
stops with "already current", and item 8 treats that stop as "cannot finish" and runs `fail`. Nobody reworks or
reverifies the red deploy.
Evidence: `merge_steward.py`, the verdict failure path (`issue_release_claim` deletes the claim label);
`framework_update_issue.py` `Taking.run` and `Taking._take` (no installed-tag test, unlike `file`'s `EXIT_LANDED`);
`prompts/update.txt` step 2; `delivery.md` §4 row "Red post-deploy check" and §5.
Material-because: AC-5.1 says "a red run alone SHALL not mark the issue"; this path marks it.
Proposed-edit: in D11 item 8, after "A red CI run is not this case.", add: "Nor is update.txt step 2's stop when
the trunk's installed tag is already `<tag>`: that is a landed update the verdict watcher returned. The run works
it as `.claude/docs/delivery.md` §5 works returned work (a fix PR `Refs #<N>` from this worktree, or the `reverify`
label with the evidence), never with `fail`."

### OPS-B2 — B — design.md § End-to-end check, steps 3, 7 and 10 (AC-7.1)
Defect: Each of these steps runs a verb that reads a label's list once, straight after another machine wrote that
label:
- step 3: `approve` without N runs after step 1's create;
- step 7: `hold-check` runs after `hold`'s add, and `release` and the second `hold-check` run after it;
- step 10: `hold` runs after step 9's close, then `hold-check` and `release` follow the create.

No step waits first. D7's own known limit says github.com's next list can lag exactly such a write, so the GitHub
module goes red at random.
Evidence: #93 decision log DL-024 (CI run 51536975747: five label lists answered `[]`) and DL-026 (the script's list
reads stay single reads); design D7 "Known limit"; the `test/forge/forge_framework_update.py` docstring ("Step 2
waits for the hold issue to be listed before the takes and to leave the open list before the last hold-check").
Material-because: wrong-behaviour. The check is not reproducible, so AC-7.1's gate in the `forge` job can fail
with no defect present.
Proposed-edit: after the step list, add: "On GitHub, before each verb that reads a label's list after a write of
that label — `approve` (step 3), and every `hold`, `hold-check` and `release` of steps 7 and 10 — the test first
awaits that list with the bounded re-list until it is in the state the verb must read, as `forge_framework_update.py`
step 2 does."

### OPS-B3 — B — design.md § D11 items 6 and 8
Defect: Three exits remove the worktree and release the local lock but keep the local branch `framework-update-<tag>`
that item 2's `git worktree add -b` created: the hold exit, the closed-or-retitled exit and the cannot-finish exit.
Item 2 even provides for a branch "an earlier run of this clone left".
Evidence: D11 item 2 and item 6's "clean up as above"; `keep-git-clean.md` "Worktrees and branches" (at a terminal
state, including abandoned and escalated, run `git worktree remove` and `git branch -d/-D` after asserting nothing
is unpushed); orchestrator MERGE_CLEANUP step 2 (`git branch -D`).
Material-because: unmaintainable-by-rule `keep-git-clean.md`. Each of these exits leaves one stale branch per run.
Proposed-edit: in item 6's hold bullet and in item 8, replace "remove the worktree" with "remove the worktree, then
its local branch (`git branch -D framework-update-<tag>`) once `git log
origin/framework-update-<tag>..framework-update-<tag>` prints nothing". In item 6's closed-or-retitled bullet, change
"clean up as above" to "clean up as above, the local branch deleted with the remote one".

### OPS-C1 — C — design.md § D11 item 7 (AC-4.7)
After a steward return, the re-take can exit 16, 11 or 13. It exits 16 when another worker took the released issue
first: the steward's `_return_issue` releases the claim, and SELECT ranks the update first. Item 7 names no outcome
for these exits. Restate: "any exit but 0 at the re-take ends this run's hold on N as item 6's hold bullet does, and
the PR leaves `QUEUED_PRS`". Without it, a loop's DONE brake (`check-landed`) can wait on a PR the run no longer
holds.

### OPS-C2 — C — design.md § D7 "Known limit"
Under the steward, `hold-check` runs only before the enqueue. A `hold` placed after that does not stop the queued
update PR: the steward's eligibility reads the PR's `hold_label` (`do-not-merge`, `framework_settings.py`;
`merge_steward.py` eligibility), not `framework-update-hold`. Add one sentence: "a queued update PR is stopped
with `dequeue-pr <P>` or the `do-not-merge` label". Anything more is a Residual.

### OPS-C3 — C — design.md § Operability (rollback)
The design does not say how to roll back a landed bad update. Add one sentence: "a landed update is rolled back by
an ordinary revert PR; every machine's `file` then reads the closed update issue as `held skipped` (#93
`Filing._skipped`), so no machine re-applies the tag; reopening N and running `approve N` re-applies it."

### OPS-C4 — C — design.md § D12 and Operability (settings branch)
Two cases leave a `settings-update-mode-<m>-<stamp>` branch behind: a failed PR create after the push leaves its
branch on the remote (Operability), and D12 deletes the branch only "after the landing". Every retry gets a new
stamp, so each failure adds one more branch. Restate D12's clause as "the branch deleted after the landing, and the
one a failed `mode` names on standard error (`delete-remote-branch` / `delete-branch`)". If that counts as scope, it
is a Residual.

### OPS-C5 — C — design.md § End-to-end check, setup paragraph
Two statements need restating:
- "machines A and B made as there": both modules share the session workspace (`repository.clone.parent`). The
  directories of the existing module already exist, and its `_framework_source` / `base.mkdir()` raise on an
  existing directory. The GitHub module's are `MACHINE_A`, `MACHINE_B`, `SOURCE_DIRECTORY` and
  `SOURCE_WORK_DIRECTORY`; the GitLab module's are `WORLD_DIRECTORY`, `SOURCE_WORK_DIRECTORY` and
  `SOURCE_BARE_DIRECTORY`. Restate as "under directory names of its own".
- "whichever runs first" is false on GitLab. That suite's `update_world` asserts that no issue in any state carries
  `framework-update`, and that the branch is absent. The ask module leaves closed update issues behind, so it must
  run after that module, as file order runs it. Its own setup must not copy that guard either, because the existing
  module leaves a closed update issue and its branch. Restate as "it runs after `forge_framework_update.py` in file
  order and asserts only that no update issue is open and no hold is on".

Verdict: NOT-READY — 0 A, 3 B, 5 C, 0 D.
NOT-CLEAN (0 A, 3 B)
