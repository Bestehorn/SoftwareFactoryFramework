# Design review — issue #169, lane spec-review, iteration 02 (delta)

Reviewed at 8776031: `git diff ae96cbe HEAD` of `requirements.md`, `design.md`, `decisions/decision-log.md` (DL-008 to
DL-016), the fix sites against `src/payload/scripts/framework_installer/`, `framework_settings.py`,
`framework_update_check.py` and `test/e2e_installer/`.

## Iteration-01 findings re-judged

- **B1 — resolved.** D12 step 3 no longer tells the operator to add an overlay and remove the path's `classes` and
  `reasons`. D10 no longer says the document explains how. The design's `## Residuals` records that recording an
  overlay needs a verb #170 does not ship (DL-011). No remaining text tells anyone to record a proposal.
- **C1 — resolved.** D3's `marker_commit` resolves through `IsolatedGit.resolve_commit`. In `git.py` that call returns
  None for `REV_PARSE_NO_COMMIT`, so `required_commit`'s `GitCallError` is gone. D1 step 10 names the marker's path.
- **C2 — resolved.** D7 "Errors" raises `UpdateCheckError` and `SettingsError` again as
  `InstallerError(message=..., details=...)`, as `ReleaseCommand.recorded_source` does. Both classes carry `.message`
  and `.details`.
- **C3 — resolved.** D7 has the `WriteError` name `config/framework.json`, because `set_value` writes it through
  `write_atomically` and not through `FileWriter`. Both keys are `SCOPE_PROJECT`, so `config/framework.json` is the
  file written.
- **C4 — resolved.** D12 step 2 commits the migration on the update branch before `adopt` runs, so the clean-tree
  refusal of D1 step 7 is not hit.
- **C5 — resolved.** D10 now reads each `project` file with CR LF as LF.
- **C6 — resolved.** AC-4 is restated to recurring line replacements whose text the target holds, which is what D10
  builds and what the `requirements.md` residual says.
- **C7 — resolved.** AC-1 now lists a differing `tolerant` file as left to merge. The AC-1 test asserts it is in
  `left_to_merge`.
- **D1, D2, D3 — resolved.** AC-2 says "the release tag or the marker". AC-3 says "a directory's `origin` URL". The
  Glossary cites DL-006, and the Overview names the decision log, not a range.

## New findings at the fix sites

I checked the revision's other new text against the code and found no A or B defect:

- `refuse_beside_old_files` matches `_refuse_beside_old_files` and `_Files`.
- `RollbackCommand.update_merge` refuses `merged_key <= parent_key`, which is what D12 item 6 relies on for an undo at
  the same release.
- `held_lock` uses `dataclasses.replace`, so a rollback keeps the `bases` member.
- `release_tags` parses the `<oid> TAB refs/tags/<name>` lines that the new `for-each-ref` format gives.
- `ProjectSequence.engine` takes a `script` parameter, `ENTRY_SCRIPT` exists, and the e2e fixture's `--source` is a
  file URI, so `record_source` is not called.
- The D12 step 3 re-run sentence holds: after a partial write, either `refuse_lock` or the clean-tree check refuses a
  second run.

### C1 — D3 says both that a linked marker is refused and that `marker_commit` gives None
Severity: C
Location: design.md § D3 "The markers"; § D5
Defect: `commands.project_copy` calls `paths.target_on_disk`, which raises `RefusedError` for a link. D3 says "so a
link is refused", but then "It gives None when the marker is absent or any of these fails". Read as None, a linked
marker in `with_bases` becomes D5's unreadable base, which `apply` turns into a conflict. Read as a raise, `apply` is
refused and `verify` ends with the error status. The `marker_commit` test ("gives None for each failure D3 names")
could be written to either reading.
Material-because: ambiguity — two implementations of `with_bases` can disagree on a linked marker.
Proposed-edit: in D3 replace "It gives None when the marker is absent or any of these fails." with "It gives None
when the marker is absent, its first field does not match, its commit does not resolve or `release` does not contain
it; a link raises `project_copy`'s `RefusedError`."

Verdict: READY
