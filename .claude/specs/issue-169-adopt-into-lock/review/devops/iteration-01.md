# DevOps / IaC review — design iteration 01 (issue #169)

### B1 — The end-to-end check does not run the engine-less path every real adoptee takes
Severity: B
Location: design.md § Testing Strategy "End-to-end (E2E)"; AC-5; § D13 second bullet
Defect: The E2E bullet builds the project "from the oldest release's files" and names no engine for `adopt`, `plan`
and `apply`. Under `e2e_ownership_classes.py`'s pattern, which the bullet adopts, every fixture release carries the
engine rows of `e2e_installer.FIXTURE_ROWS`, and `ProjectSequence.engine` defaults to the installed
`scripts/framework_install.py` and asserts that it exists, so the project holds the engine. No release up to
`v2026.12.26` ships `src/payload/scripts/framework_install.py` (`git ls-tree` on every `v2026.1*` tag lists none), so
every project this issue targets holds no engine. The pipeline therefore never runs the invocation D12 item 3 and D13
prescribe: `python <staging>/src/payload/scripts/framework_install.py` from the worktree's root.
Material-because: AC-5 — the first update after adoption, which D13 says "could not run from its lock" without that
invocation, is mapped to the e2e but is never checked on the path it actually runs on.
Proposed-edit: Replace "a temporary project built from the oldest release's files with one local edit and a marker;
`adopt` at the middle release on `framework-update-<YYYYMMDD>`, committed and merged; then `plan` and `apply` at the
newest release on `framework-update-<tag>`, `verify --offline` clean." with "a temporary project built from the oldest
release's files with one local edit and a marker. It holds none of the engine rows' files (`scripts/framework_install.py`,
`scripts/framework_installer/`), as no release before the engine ships them. `adopt` runs at the middle release on
`framework-update-<YYYYMMDD>` as D12 item 3 runs it: with this checkout's entry script (the export's), from the
worktree's root. Its result is committed and merged. Then `plan` and `apply` run at the newest release on
`framework-update-<tag>` with the same entry script, as D13 runs them where the project holds no engine. Then
`verify --offline` runs with the engine that `apply` installed, and is clean."

### B2 — The undo after PR B is refused, or stops on a conflict, as written
Severity: B
Location: design.md § D12 item 6 "Undo"; § Operability "Rollback"
Defect: D12 item 6 says PR B "is rolled back as any update (#171)", and § Operability says reverting PR A's merge leaves
"the project as before". Neither holds once PR B has merged.
- D13 runs PR B at the release `prompts/update.txt` step 1 pinned, which is PR A's own release.
  `RollbackCommand.update_merge` refuses a merge whose release does not order after its first parent's
  (`MESSAGE_NOT_UPDATE_MERGE`, `merged_key <= parent_key`), so `rollback --merge <PR B>` is refused.
- Where PR B's release is later, `rollback` writes `held_lock`, which puts PR B's tag in the lock's holds. PR A's lock
  holds no hold (D4), so reverting PR A's merge, which added `config/framework-lock.json`, stops on a modify/delete
  conflict on that file.
Material-because: wrong-behaviour — the operator document shipped to every project prescribes an undo that the engine
refuses, or that git stops on, in the flow D13 itself defines.
Proposed-edit: Replace D12 item 6 with "**Undo.** Before PR B merged: revert PR A's merge, which removes the lock and
the settings it recorded. After PR B merged, undo PR B first. Where PR B's release orders after PR A's, use
`rollback --merge <PR B's merge>` (#171). Where both are one release, the usual case under `prompts/update.txt`
step 4, `rollback` refuses the merge: undo it with `git revert -m 1 <PR B's merge>` on a `framework-update-<YYYYMMDD>`
branch. Then revert PR A's merge; where git reports a conflict on `config/framework-lock.json`, resolve it by deleting
the file." In § Operability, replace the "Rollback" bullet with "**Rollback.** Before PR B, reverting PR A's merge
removes the lock and the settings `adopt` wrote, and the project is as before. After PR B, follow D12 item 6's order."

### C1 — The e2e's PR B does not run at the release D13 runs it at
Severity: C
Location: design.md § Testing Strategy "End-to-end (E2E)"
Defect: The e2e runs PR B at the newest release. D13 runs PR B at the release PR A adopted. So no pipeline step
exercises the equal-tag update, which B2 shows behaves differently under `rollback`.
Proposed-edit: In the E2E bullet, replace "at the newest release" with "at the middle release, the one `adopt`
targeted, as D13 runs PR B", or state that `test_first_update_after_adopt_runs_from_the_lock` runs at the adopted
release.

### C2 — Running `adopt` again before the commit is refused, and the document does not say so
Severity: C
Location: design.md § D12 item 3; § Operability "Recovery"
Defect: An operator may run `adopt` again after a `WriteError` that follows the settings write (D7's write order), or
after reading its output. The re-run is refused: by `checked_update_tree`, because `adopt`'s own writes leave the tree
dirty, or by `refuse_lock`. Neither D12 item 3 nor § Operability "Recovery" says to discard the uncommitted writes
first.
Proposed-edit: Append to D12 item 3: "To run `adopt` again before the commit, first discard what it wrote (the files
its `WriteError` names, or the two lock files and the settings changes): a re-run beside them is refused."

NOT-CLEAN (0 A, 2 B)
Verdict: NOT-READY (A+B = 2)
