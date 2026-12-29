# Standards review — design, iteration 01 (issue #171)

### B1 — The lock's path is restated in the check instead of shared
Severity: B
Location: design.md § D2 "Where the reader lives"; § Components (`framework_update_check.py`, `framework_installer/lock.py`)
Defect: D2 adds `framework_update_check.LOCK_RELATIVE` (`config/framework-lock.json`) beside the existing `framework_installer.lock.LOCK_PATH` of the same value and shares only `FIELD_HELD_RELEASES`, so the check, `file` and the engine name one member through one constant but the file through two literals, against the codebase's convention that the engine and the steps take the sibling script's constant (`git.TAGS_PREFIX = framework_update_check.TAGS_PREFIX`, `framework_update_issue.RESULT_FILENAME = framework_update_check.RESULT_FILENAME`).
Material-because: unmaintainable-by-rule design-principles.md (reuse before adding; established patterns): a later change to one literal leaves the check and `file` reading a file the engine no longer writes.
Proposed-edit: in D2 replace "and `framework_installer.lock` takes `FIELD_HELD_RELEASES` from it, so all three readers name one member." with "and `framework_installer.lock` takes `FIELD_HELD_RELEASES` and `LOCK_PATH = framework_update_check.LOCK_RELATIVE` (a `str`) from it, as `git.TAGS_PREFIX` takes the check's `TAGS_PREFIX`, so all three readers name one file and one member."; add `LOCK_PATH` to the `framework_installer/lock.py` row of § Components.

### B2 — `RollbackCommand(Command)` calls a method that only `ReleaseCommand` has
Severity: B
Location: design.md § D4 "The verb" and "Steps" step 3
Defect: D4 bases the verb on `Command` and has step 3 call `checked_project_git()`, which `commands.py` defines on `ReleaseCommand` ("a verb that reads a release from the bare cache"), not on `Command`; as written, the implementer must either copy the method into `RollbackCommand` or base a verb that reads no release on `ReleaseCommand`.
Material-because: unmaintainable-by-rule coding-standards.md (rule 9: inheritance to avoid duplication; the hierarchy visible from class names).
Proposed-edit: in D4 "The verb", after "as `UpdateCommand` has." insert "`checked_project_git` moves unchanged from `ReleaseCommand` to `Command`, so `RollbackCommand` inherits it."; add `Command.checked_project_git` to the `framework_installer/commands.py` row of § Components.

### B3 — The project's new git reads duplicate the cache runner's instead of sharing them
Severity: B
Location: design.md § D4 "Steps" steps 4 and 5; § D7 "The check"; § Components (`framework_installer/git.py`)
Defect: D4 and D7 add `ProjectGit.read_objects`, `ProjectGit.is_ancestor` and `ProjectGit.resolve_commit`. Each has a body that already exists: `CacheGit.read_blobs` (one `cat-file --batch` with `STEP_CAT_FILE`/`CAT_FILE_BATCH`, then `parse_batch`), `CacheGit.on_main` (`merge-base --is-ancestor`, `ANCESTOR_YES`/`ANCESTOR_NO`, otherwise `GitCallError`) and `commands.release_commit` (`rev-parse --verify --quiet <x>^{commit}` checked by `COMMIT_ID_RE`). `ProjectGit` and `CacheGit` both subclass `IsolatedGit`, so these bodies could be shared there instead of copied.
Material-because: unmaintainable-by-rule coding-standards.md (rule 9: use inheritance to avoid duplication).
Proposed-edit: in D4 step 5 replace "the new `ProjectGit.read_objects(names)`" with "the new `IsolatedGit.read_objects(names)`, which `CacheGit.read_blobs` now calls with its `refs/tags/<tag>:<path>` names"; in step 4 add "through `IsolatedGit.resolve_commit(revision)` and `IsolatedGit.is_ancestor(ancestor, descendant)`, which `commands.release_commit` and `CacheGit.on_main` now call"; in the `git.py` row of § Components replace `ProjectGit.read_objects`, `resolve_commit`, `is_ancestor` with `IsolatedGit.read_objects`, `IsolatedGit.resolve_commit`, `IsolatedGit.is_ancestor`.

### C1 — `lock_holds` reads a lock that does not parse as "no hold"
Severity: C
Location: design.md § D2 "`lock_holds(data)`"
Defect: coding-standards.md rule 5 bars signalling an error with an empty collection, and D2 returns `()` for a lock that does not decode or parse. UB-4 (on a lock with no hold the check behaves as today) and the precedent `read_record` (None for a result file that does not parse) make this arguable rather than broken. The precedent D2 cites, `marker_text_tag`, is about a marker that holds no release tag, which is not a parse failure.
Proposed-edit: replace "The precedent is `marker_text_tag`, which reads \"\" from a marker that holds no release tag." with "This is how `read_record` reads a result file that does not parse. It keeps the check as it is today on such a lock (UB-4), and `read_lock` in `framework-verify` raises the error."

### C2 — `trunk_holds` repeats `trunk_installed_tag`'s trunk read
Severity: C
Location: design.md § D2 "`file` reads the trunk's lock"
Defect: `trunk_holds` runs the same `ls-tree -z --name-only <ref> --` and `show <ref>:<path>` sequence that `framework_update_issue.trunk_installed_tag` runs, and D2 does not say whether the two share it (coding-standards.md rule 10).
Proposed-edit: append "Both read the listed files through one helper factored out of `trunk_installed_tag`."

### C3 — The shared tree check names `apply` in `rollback`'s refusals
Severity: C
Location: design.md § D4 "Steps" step 6
Defect: the helper moved out of `ApplyCommand.check_tree` raises `MESSAGE_WRONG_BRANCH`, `MESSAGE_DETACHED` and `MESSAGE_NOT_CLEAN`. Their text reads "apply --release {tag} runs on the branch …" and "so apply writes nothing", so a `rollback` refusal under AC-3.3 names the wrong verb.
Proposed-edit: append to step 6: "The helper takes the calling verb's text for those three messages; `apply`'s text is unchanged."

### C4 — UB-7's "assertions unchanged" conflicts with a phrase the design adds
Severity: C
Location: requirements.md § UB-7; design.md § Testing Strategy "Text test"
Defect: UB-7 requires `test/test_framework_update_*_texts.py` to keep "their assertions unchanged", but the design adds `rolled-back` to `CONTRACT_PHRASES`. tests-must-not-fail.md forbids relaxing an assertion, not adding to one, so the fault is in UB-7's wording, not in the test plan.
Proposed-edit: in UB-7 replace "with their assertions unchanged" with "with no assertion removed or relaxed".

### D1 — `RollbackCommand.refusals` lists `ReleaseError`
Severity: D
Location: design.md § D4 "The verb"
Defect: the verb reads no release, so this copy of `UpdateCommand`'s tuple names a refusal kind the verb cannot raise.
Proposed-edit: "`refusals = (RefusedError, NoLockError)`".

### D2 — `unheld rollback` puts a tag where every other report entry has a path
Severity: D
Location: design.md § D7 "The check"
Defect: `verifying.ReportEntry` is `(word, path)` and every existing word names a path; the history entry puts a tag in `path`.
Proposed-edit: add "its `path` field holds the tag; the `verifying.py` docstring says so (D8)."

NOT-CLEAN (0 A, 3 B)
