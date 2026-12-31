# DevOps / IaC review — design iteration 02, delta (issue #169)

Reviewed at 8776031 against iteration 01. The change has no IaC and no deploy stage. Its runtime check is the
`installer-e2e` CI job.

## Iteration-01 findings, re-judged

### B1 — The end-to-end check does not run the engine-less path: RESOLVED
design.md § Testing Strategy "End-to-end (E2E)" now matches the path a real adoptee takes:
- The project holds neither `scripts/framework_install.py` nor `scripts/framework_installer/`.
- `adopt`, `plan` and `apply` run with this checkout's entry script from the worktree's root, as D12 item 3 and
  D13 prescribe.
- `verify --offline` runs with the engine that `apply` installed.

The evidence that this is the real path and that the step can be built:
- `git ls-tree --name-only v2026.12.26 src/payload/scripts/` lists `framework_settings.py`,
  `framework_update_check.py` and `suite_semaphore.py`, the fixture's `SIBLING_MODULES`. It lists neither
  `framework_install.py` nor `framework_installer/`. So the two files the E2E leaves out are exactly the files a
  project at the newest release lacks.
- `e2e_installer.ProjectSequence.engine(..., script=...)` already runs a given script, and
  `ProjectSequence.install` passes `script=str(ENTRY_SCRIPT)` (`fx.SCRIPTS_DIR / "framework_install.py"`). The step
  needs no new helper.
- The literal oracles can see the result. `plan` names the adopted `merged` file `replace` because
  `planning.MergedRule.locked` hands `STATE_SAME` to `ManagedRule`. `apply` then adds the engine rows, because they
  are `absent` after `adopt` (D4 "Not recorded"), so the follow-on `verify --offline` runs the installed engine.

### B2 — The undo after PR B is refused or stops on a conflict: RESOLVED
D12 item 6 and § Operability "Rollback" now give the order: PR B first, then PR A. I checked both branches against
the code:
- **Same release.** `RollbackCommand.update_merge` refuses `merged_key <= parent_key`
  (`MESSAGE_NOT_UPDATE_MERGE`). So `git revert -m 1 <PR B's merge>` is the right undo when PR B is at PR A's
  release. That revert leaves the lock as PR A wrote it, so the revert of PR A that follows is clean.
- **Later release.** `UpdateMerge.held_lock` is `replace(self.parent_lock, holds=kept)`. `render_lock` builds
  `CHECKSUM_PATH` from `render_checksums(digests=lock.digests)` alone. So after `rollback`, the checksum file is the
  same as PR A's and reverts cleanly. Only `config/framework-lock.json`, now holding `held_releases`, meets the
  modify/delete conflict, and that is the one file item 6 names.
- **D6.** Its revised sentence ("restores the adopted lock with its `bases`" at a later release; refused at the
  adopted release) agrees with both branches.

### C1 — The E2E's PR B does not run at D13's release: RESOLVED
`plan` and `apply` now run at the adopted release. `UpdateCommand.check_order` refuses only `wanted < locked`, and
its docstring says "an equal tag is not refused (AC-4.3)". So the equal-tag update runs, and the pipeline now covers
it.

### C2 — A re-run of `adopt` before the commit: APPLIED
D12 item 3 now carries the sentence.

## The revision's new text in this lane

I checked the rest of the new text in this lane and found no new A or B:
- **The migration commit.** D12 item 2 puts the migration commit on PR A's branch, so reverting PR A's merge also
  reverts its tracked half. That is the same as reverting any update that migrated under `prompts/update.txt`
  "Settings" item 1, and the tracked tree is as it was before.
- **The CI job.** The E2E stays in the existing `installer-e2e` job. It needs no tag fetch, no network and no
  credential, so CI does not change.

CLEAN
Verdict: READY
