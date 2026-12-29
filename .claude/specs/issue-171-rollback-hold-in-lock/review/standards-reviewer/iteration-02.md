# Standards review — design, iteration 02, delta mode (issue #171)

## Iteration-01 findings

- B1 resolved. D2 now has `framework_installer.lock` take `LOCK_PATH = framework_update_check.LOCK_RELATIVE` (a `str`)
  and `FIELD_HELD_RELEASES`, following `git.TAGS_PREFIX = framework_update_check.TAGS_PREFIX`. `lock.LOCK_PATH` is a
  `str` today, so the type stays the same. `LOCK_PATH` is in the `lock.py` row of § Components.
- B2 resolved. D4 "The verb" moves `checked_project_git` unchanged from `ReleaseCommand` to `Command`. Its body reads
  only `self.root`, `ProjectGit` and `MESSAGE_NOT_TOP_LEVEL` (`commands.py` `ReleaseCommand.checked_project_git`), so
  the move needs nothing that only `ReleaseCommand` has. `Command.checked_project_git` is in the `commands.py` row.
- B3 resolved. D4 steps 4 and 5 and D7 now name `IsolatedGit.read_objects`, `IsolatedGit.resolve_commit` and
  `IsolatedGit.is_ancestor`, which `CacheGit.read_blobs`, `CacheGit.on_main` and `commands.release_commit` now call.
  The `git.py` row lists those methods. See C1 below for the one gap at this fix site.
- C1 resolved (replaced with the proposed text: the `read_record` precedent, UB-4, `read_lock`).
- C2 resolved (D2: one helper factored out of `trunk_installed_tag`; the symbol is in the `framework_update_issue.py`
  row).
- C3 resolved (D4 step 6: the helper takes the calling verb's text, and `apply`'s text is unchanged).
- C4 resolved (UB-7 and Correctness Properties UB-7 now say "no assertion removed or relaxed").
- D1 resolved (`refusals = (RefusedError, NoLockError)`).
- D2 resolved (D7: the `path` field holds the tag, and the `verifying.py` docstring says so).

## New findings (changed regions and fix sites only)

### C1 — The design does not say how the shared `resolve_commit` reports a revision that does not resolve
Severity: C
Location: design.md § D4 "Steps" step 4
Defect: `commands.release_commit` runs `rev-parse --verify --quiet` through `check`, so any non-zero exit raises
`GitCallError`. Step 4 shares that body as `IsolatedGit.resolve_commit`, yet needs a revision that does not resolve
(`<merge>^{commit}` naming no commit, `M^2` of a commit that is not a merge) to be refused. `GitCallError` is an
`InstallerError` and not a `RefusedError` (`errors.py`). Under `refusals = (RefusedError, NoLockError)` it gives
`Outcome.ERROR` (exit 1) where AC-3.3 requires 22. "Otherwise refused" fixes the outcome, and the method names are
marked as indicative, so the design can be built correctly as written.
Proposed-edit: append to step 4: "`resolve_commit` returns None for a revision that does not resolve, as
`ProjectGit.branch` returns None for a detached HEAD; the verb refuses on None, and `release_commit` raises
`GitCallError` on it as it does today."

### C2 — The `ValueError` guard of `release_tag_key` is written down at four readers
Severity: C
Location: design.md § D1 "Reading"; § D2 "`lock_holds(data)`"; § D4 "Steps" step 5; § D7 "Nothing to compare"
Defect: the delta adds the same clause four times: a tag "for which `release_tag_key` raises `ValueError`" counts as
none. The four readers are `read_lock` (`lock.py`), `lock_holds` (the check), the verb's step 5 (`commands.py`) and
`check_history` (`verifying.py`). The design does not say whether they share one guarded reading of a tag.
`_is_release_tag`, the check's existing predicate, is private, so the three engine modules cannot reuse it by
convention (coding-standards.md rule 10; design-principles.md 2, reuse before adding).
Proposed-edit: in D2, after the `lock_holds` sentence, add "The check exposes one guarded reading of a tag, beside
`_is_release_tag`, which is no release tag when `release_tag_key` refuses it or raises `ValueError`; `read_lock`, D4
step 5 and `check_history` call it." In D1, D4 step 5 and D7, replace each "for which `release_tag_key` raises
`ValueError`" clause with "that the check's guarded reading refuses".

CLEAN
