# Standards review — issue #169 design, iteration 01

At ae96cbe. Counts: 0 A, 3 B, 4 C, 2 D.

### B1 — D7 calls `UpdateCheckError` an `InstallerError`; it is not
Severity: B
Location: design.md § D7, "Write order"
Defect: `framework_update_check.UpdateCheckError` subclasses `Exception`, and `record_source` and `set_value` also raise `framework_settings.SettingsError`, which is not an `InstallerError` either. `cli.main` catches only `InstallerError`, and `naming_written` converts only `InstallerError`. Built as written, a failed `get-url` or settings write therefore escapes as a traceback, and a failure after the settings write never becomes the promised `WriteError`.
Material-because: wrong-behaviour, and unmaintainable-by-rule coding-standards.md #6. The `errors.py` docstring says "Every failure the engine reports is an InstallerError, so cli.main has one handler". `ReleaseCommand.recorded_source` and `project.FileWriter` already re-raise a `SettingsError` as an `InstallerError`.
Proposed-edit: replace "an `UpdateCheckError` is an `InstallerError`, the error status" with "`adopt` re-raises an `UpdateCheckError` or a `framework_settings.SettingsError` from `record_source` and `set_value` as `InstallerError(message=error.message, details=error.details)`, as `ReleaseCommand.recorded_source` does, the error status". Replace "A failure after the first write is a `WriteError` naming the files written, as `apply`'s" with "A failure after the first write is a `WriteError` whose details name each file written, `config/framework.json` among them, since `set_value` writes it outside `FileWriter`".

### B2 — D1 step 4 copies `framework_settings._refuse_beside_old_files`
Severity: B
Location: design.md § D1, "Order" step 4
Defect: Step 4 re-implements the private check: "The test is `_refuse_beside_old_files`'s, made with the public constants … `framework_settings` is unchanged". The rule for which files force `migrate` then lives in two modules.
Material-because: unmaintainable-by-rule design-principles.md #2 (reuse before adding). When the engine needed a sibling script's private check before, the project added a public function to that script: `framework_update_check.is_release_tag`, beside `_is_release_tag`, for #171 D2. It did not copy the check.
Proposed-edit: replace the step-4 sentences after the first with "`framework_settings` gains `refuse_beside_old_files(*, root: Path) -> None`, the check `set_value` already makes (`_refuse_beside_old_files` of `_Files(root=root, project_file=None)`); step 4 calls it and re-raises its `SettingsError` as `RefusedError(message=error.message)`." In § Components add the row "`framework_settings.py` | `refuse_beside_old_files`, public".

### B3 — `release.with_bases` needs logic from `commands.py`, and D3 repeats the marker rule
Severity: B
Location: design.md § D5, first paragraph; § Components, `release.py` row; § D3, "The markers"
Defect: `release.with_bases` resolves a marker base with `MERGE_ID_RE` and a containment check. `MERGE_ID_RE` and `required_commit` live in `commands.py`, which imports `release.py` when it loads, so `release.py` cannot import them without a circular import. `with_bases` also reads a project file (`root`), which no `release.py` function does: the module reads the bare cache only. D3 describes the same marker resolution again for `adoption.py`, so as written the marker rule is implemented twice.
Material-because: unmaintainable-by-rule design-principles.md #4 (established patterns) and coding-standards.md #10 (reusable units). In this package no engine module except `cli` imports `commands`, and `release.py` takes only a `CacheGit`.
Proposed-edit: in D5 replace "`release.with_bases(cache=..., lock=..., files=..., root=...)`, new," with "`commands.with_bases(cache=..., lock=..., files=..., root=...)`, new, beside `merge_bases`,". In D3 "The markers", replace the second sentence with "`commands.marker_commit(...)`, new, is the one reading of a marker's commit (its first field, `MERGE_ID_RE`, `required_commit` in the cache, contained in a given release's commit); D3 refuses the marker when it fails, and `with_bases` treats that base as unreadable." In § Components move `with_bases` from the `release.py` row to the `commands.py` row, and add `marker_commit` there.

### C1 — No constants for the `release` and `marker` members of a base
Severity: C
Location: design.md § D2, first paragraph; § Components, `lock.py` row
Defect: D2 names `FIELD_BASES` but gives no constant for the two members of a base object. `_lock_of`, `_base_problems` and `render_lock` access both, and every lock member has a `FIELD_*` constant (coding-standards.md #1).
Proposed-edit: "`lock.py` gains `FIELD_BASES = "bases"`, `FIELD_BASE_RELEASE = "release"`, `FIELD_BASE_MARKER = "marker"`, a frozen dataclass `Base` …"; add both constants to the Components row.

### C2 — Shape checks put in `_lock_problems` instead of the reader
Severity: C
Location: design.md § D2, third bullet
Defect: In `lock.py`, the readers called from `_lock_of` (`_overlays`, `_texts_by_path`) refuse the shape of a member. `_lock_problems` judges what a built `Lock` holds, which is what keeps `render_lock` and `read_lock` refusing the same locks. D2 instead has `_base_problems` refuse "a member that is no object; a value that is no object", which a `Lock.bases: Mapping[str, Base]` cannot hold.
Proposed-edit: "`_bases`, the reader `_lock_of` calls, refuses a member that is no object of path to objects, as `_overlays` refuses a member that is no list of objects; `_base_problems`, called from `_lock_problems` beside `_class_problems`, refuses a value that holds a member other than …".

### C3 — `CacheGit.release_tags` parses a listing that an existing function already parses
Severity: C
Location: design.md § D3, "Release tags."
Defect: D3 parses its own `for-each-ref --format=%(refname:strip=2)` listing. `framework_update_check.release_tags(listing=...)` already turns `<oid> TAB refs/tags/<name>` lines into release tags, and `framework_update_issue.crossed_tags` reuses it. `for-each-ref --format=%(objectname)%09%(refname)` prints exactly those lines.
Proposed-edit: "`for-each-ref --format=%(objectname)%09%(refname) refs/tags/v*` in the cache, its names given by `framework_update_check.release_tags(listing=...)`, each that orders before the target …".

### C4 — Checks that only `install` and `adopt` use, put on `ReleaseCommand`
Severity: C
Location: design.md § D1, paragraph two
Defect: Moving `refuse_lock` and `checked_trees` to `ReleaseCommand` gives `plan`, `apply` and `verify`, which all need a lock, a lock refusal they must never run. The package's existing pattern for steps that a subset of verbs share is an intermediate class (`UpdateCommand` for `PlanCommand` and `ApplyCommand`). The rules pull both ways here (coding-standards.md #9 against design-principles.md #2), hence C.
Proposed-edit: "`refuse_lock` and `checked_trees` move unchanged to `NewLockCommand(ReleaseCommand)`, the base of `InstallCommand` and `AdoptCommand`, as `UpdateCommand` is of `PlanCommand` and `ApplyCommand`."

### D1 — Citations still point at the superseded DL-003
Severity: D
Location: requirements.md § Glossary, "Candidate"; design.md § Overview
Defect: The Glossary text matches DL-006's narrowed candidate set but cites DL-003, which DL-006 supersedes. The Overview's "DL-001 to DL-005 bind this design" leaves out DL-006 and DL-007.
Proposed-edit: Glossary "(DL-003)" becomes "(DL-003, narrowed by DL-006)"; Overview "DL-001 to DL-005" becomes "DL-001 to DL-007".

### D2 — The document outline carries an issue number
Severity: D
Location: design.md § D12, outline items 3 and 6
Defect: D12 says the document holds no issue number, but outline item 6 says "(#171)".
Proposed-edit: delete "(#171)" from item 6.

Verdict: NOT-READY (A+B = 3)
