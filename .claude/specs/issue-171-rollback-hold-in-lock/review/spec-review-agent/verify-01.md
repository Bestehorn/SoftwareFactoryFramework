# VERIFY 01 — spec-review-agent — issue #171 at `a84c885`

Lens: the implemented diff (`git diff origin/main...HEAD -- src clients docs test`) against every AC and UB of
`requirements.md` and design D1 to D8. Each criterion maps to code that does what it says: `decide` step 2 before
`_is_kept` and the cooldown (AC-1.1, AC-5.1), `working_tree_holds` is a file read (AC-1.3), `file_step` checks
`trunk_holds` after the landed check and before `make_forge` (AC-2.1, UB-1), `RollbackCommand` follows D4 steps 1 to 10
with `held_lock` = `held_after(HEAD's ∪ M^1's ∪ {M's tag}, M^1's tag)` (AC-3.1, AC-3.3), `UpdatePlan.lines`/`new_holds`
and `check_order` handle `--rollback` (AC-3.2, AC-3.4, AC-5.2), `check_history` runs between the offline and release
reports, outside `--offline` (AC-4.1 to AC-4.3, UB-6), and `render_lock` writes `held_releases` only when there are
holds (UB-5). The test diff removes or relaxes no assertion (UB-7): its only removed lines are docstrings, imports and
`assert_check`, which now takes an optional `what` label and keeps both assertions. Run at `a84c885`:
`python scripts/run_tests.py --workers 1 src/payload/test/test_framework_installer_lock.py
src/payload/test/test_framework_installer_verifying.py test/test_framework_update_check_texts.py` ->
`32 passed in 36.19s`.

### C1 — A failure reading HEAD after the rollback's commit is outside the restore
Severity: C
Where: `src/payload/scripts/framework_installer/commands.py` § `RollbackCommand.run`, the
`required_commit(git=project_git, revision=HEAD_REVISION)` call that follows `self.revert_and_commit(...)`
Defect: `revert_and_commit` resets to `H` only for a failure inside its `try`. The step-10 `rev-parse --verify --quiet
HEAD` runs after it returns, so a `GitCallError` there exits 1 and leaves the new commit on the branch. AC-3.3 says "Any
failure after the revert began SHALL leave them as they were". Design D4 limits the restore to "A failure in steps 7 to
9", and the code follows the design, so this is a conflict between the requirement and the design (the verifier's O-1).
Material-because: C. The path runs only when `rev-parse` cannot start or times out right after a commit that
succeeded, and no tested behaviour of a criterion changes.
Proposed-edit: in `RollbackCommand.revert_and_commit`, after `project_git.commit(...)` and still inside the `try`, add
`return required_commit(git=project_git, revision=HEAD_REVISION)`, and change the method's return type to `str`. In
`run`, replace the two lines with `commit = self.revert_and_commit(project_git=project_git, update=update,
writes=writes)`.

### C2 — `verifying.history_key` duplicates `lock._release_key`
Severity: C
Where: `src/payload/scripts/framework_installer/verifying.py` § `history_key`;
`src/payload/scripts/framework_installer/lock.py` § `_release_key`
Defect: the two functions have the same body (`framework_update_check.is_release_tag`, then `release_tag_key`, else
`InstallerError(MESSAGE_NOT_RELEASE_TAG)`). `verifying.py` already imports `MESSAGE_NOT_RELEASE_TAG`, `Lock` and
`TagKey` from `lock`.
Material-because: C. It breaks `design-principles.md` rule 2 ("reuse before adding new abstractions"), but no
behaviour differs.
Proposed-edit: rename `lock._release_key` to `release_key` and update its three call sites in `lock.py`
(`_in_tag_order`, `held_after` twice). Import `release_key` in `verifying.py`, call it in `check_history`, and delete
`history_key`.

Verdict: READY
A+B = 0
