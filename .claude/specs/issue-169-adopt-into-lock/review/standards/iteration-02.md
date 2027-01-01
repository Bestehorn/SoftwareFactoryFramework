# Standards review — issue #169 design, iteration 02 (delta)

At 8776031, against ae96cbe. Counts: 0 A, 0 B, 2 C, 0 D.

## Iteration-01 findings re-judged

- **B1 — resolved.** D7's "Errors" bullet now re-raises each `UpdateCheckError` and `framework_settings.SettingsError`
  of `read_settings`, `record_source` and `set_value` as `InstallerError(message=error.message, details=error.details)`.
  Both sibling errors carry `message` and `details` (`framework_update_check.UpdateCheckError.__init__`,
  `framework_settings.SettingsError.__init__`), and `commands.ReleaseCommand.recorded_source` follows the same pattern.
  The `WriteError` sentence names `config/framework.json`, which `commands.naming_written` cannot know, since it
  reports only `FileWriter.written`.
- **B2 — resolved.** D1 step 4 and the Components row add `framework_settings.refuse_beside_old_files(*, root)` around
  the private check. `_refuse_beside_old_files(*, files: _Files)` and `_Files(*, root, project_file)` exist as cited,
  and `RefusedError(message=...)` matches `errors.InstallerError.__init__`. The precedent is
  `framework_update_check.is_release_tag` beside `_is_release_tag`.
- **B3 — resolved.** `with_bases` and the new `marker_commit` now live in `commands.py`, which already imports
  `release.py`, `framework_update_check` and `checked_path`. D3 names `marker_commit` as the one reading of a
  marker's commit, and D5 calls it instead of describing the rule again. The `release.py` row keeps only
  `ReleaseFile.rewrite`. Every symbol cited exists: `commands.project_copy`, `commands.MERGE_ID_RE`,
  `commands.marker_paths`, `git.IsolatedGit.resolve_commit` and `IsolatedGit.is_ancestor`. The `with_bases` and
  `marker_commit` tests moved to `src/payload/test/test_framework_installer_commands.py`, which exists.
- **C1 to C4 — applied.** C1: `FIELD_BASE_RELEASE` and `FIELD_BASE_MARKER` are in D2 and in the `lock.py` row. C2: the
  reader `_bases` now refuses the shapes, and `_base_problems` refuses the values. C3: `for-each-ref
  --format=%(objectname)%09%(refname)` is parsed by `framework_update_check.release_tags(listing=...)`. C4: the class
  is `NewLockCommand(ReleaseCommand)`.
- **D1, D2 — applied.** The Glossary cites "DL-003, narrowed by DL-006", the Overview cites the decision log, and
  D12 item 6 no longer carries "(#171)".

## New in the revision

### C1 — `NewLockCommand` does not take the `refusals` tuple that `UpdateCommand` holds for its verbs
Severity: C
Location: design.md § D1, first and second paragraphs
Defect: D1 names `UpdateCommand` as the pattern for `NewLockCommand`. In `commands.py`, `UpdateCommand` declares
`refusals = (RefusedError, ReleaseError, NoLockError)` once, and `PlanCommand` and `ApplyCommand` inherit it. D1
instead gives `AdoptCommand` "`InstallCommand`'s" `refusals`, so the identical tuple is declared on both subclasses
(coding-standards.md #9, "Use inheritance to avoid duplication"). It is one line of text, hence C.
Proposed-edit: In D1 paragraph one, replace "`refusals` is `(RefusedError, ReleaseError, NoLockError)`,
`InstallCommand`'s, so" with "`refusals`, `(RefusedError, ReleaseError, NoLockError)`, is `NewLockCommand`'s (D1
paragraph two), so". In paragraph two, replace "`InstallCommand.refuse_lock` and `InstallCommand.checked_trees`
move" with "`InstallCommand.refuse_lock`, `InstallCommand.checked_trees` and `InstallCommand.refusals` move".

### C2 — DL-014 reverses part of DL-007 but carries no `Supersedes` line
Severity: C
Location: decisions/decision-log.md § DL-014
Defect: DL-007 accepts D1 with "shared checks on `ReleaseCommand`". DL-014 moves those checks to `NewLockCommand`
and names the old placement only under "Alternatives". agent-state-convention.md §2 gives the schema field
`Supersedes: <DL-mmm>` for this, and §2 rule 1 makes the log append-only, so a reader of DL-007 finds no pointer to
the reversal. The design text itself is consistent, hence C.
Proposed-edit: The conductor appends `DL-017`: "Decision: DL-014 replaces DL-007's 'shared checks on
`ReleaseCommand`' with `NewLockCommand`. Supersedes: DL-007 (that D1 clause only)." No prior entry is edited.

Verdict: READY
