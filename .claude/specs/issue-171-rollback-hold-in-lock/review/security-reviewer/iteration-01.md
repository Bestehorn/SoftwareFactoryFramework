# Security review — design iteration 01 (issue #171)

### C1 — A hold entry `release_tag_key` cannot judge ends the readers in a traceback
Severity: C
Location: design.md § D2 "`lock_holds(data)`"; § D1 "Reading"; § D4 Steps step 5; § D7 "Nothing to compare (AC-4.2)"; § Security Considerations "External input"
Defect: `release_tag_key` raises instead of answering None for a non-string entry and for a counter past the interpreter's integer-conversion digit limit. The project venv (Python 3.14.2) shows it: `release_tag_key(tag=1)` gives `TypeError: expected string or bytes-like object, got 'int'`, and `release_tag_key(tag="v2026.01.06." + "1" * 5000)` gives `ValueError: Exceeds the limit (4300 digits) for integer string conversion`. `framework_update_check.main` catches only `SettingsError` and `UpdateCheckError`, and `framework_installer.cli.main` catches only `InstallerError`. So a lock holding `"held_releases": [1]`, or such a tag in `held_releases` or `release_tag`, ends the check, `file`, `rollback` or `verify` in a traceback. It should give D2's `()`, D1's one `InstallerError` and D7's `None`. The claim in § Security Considerations, "a tag reaches ... only after `release_tag_key` accepts it", is true but leaves out the raise. This is C, not B: only a writer with commit access to the project or its trunk can put the entry there, and the Trust paragraph already gives that writer more (`update.mode` `off`).
Proposed-edit:
- D2 `lock_holds`: replace "it returns the release tags among that list's entries" with "it returns the entries `_is_release_tag` accepts; an entry for which `release_tag_key` raises `ValueError` counts as none".
- D1 "Reading": after "is one more problem of its one `InstallerError`", add "(an entry that is not a string, that `release_tag_key` refuses, or for which it raises `ValueError`)".
- D4 step 5 and D7 "Nothing to compare": after "release tag", add "(a `release_tag` for which `release_tag_key` raises `ValueError` is none)".

### C2 — The unmerged-path refusal prints git's unquoted `-z` paths verbatim
Severity: C
Location: design.md § D4 Steps step 7
Defect: `git diff --name-only --diff-filter=U -z` prints path names unquoted. The git-scm.com git-diff entry for `-z` says it does "not munge pathnames", while without it unusual characters are quoted per `core.quotePath`. Step 7 then "names the paths" in a refusal, which `cli.report` logs. A committed file name holding ESC, CR or LF would reach the operator's terminal and the log line as written. The engine already has a rule for this: the `framework_installer/paths.py` module docstring says "the path is shown through `repr`, so a control character or a lone surrogate in it cannot break a log line".
Proposed-edit: in step 7, replace "and the refusal names the paths." with "and the refusal names the paths, each decoded with `surrogateescape` and shown through `repr`, as `paths.checked_path` names a path."

### C3 — "No fetch" and "no network connection" hold for a full clone only
Severity: C
Location: design.md § D4 "The verb" ("never pushes, fetches or contacts the project's remote"); § D7 "Nothing to compare (AC-4.2)" ("no fetch"); requirements.md AC-4.3
Defect: in a partial clone, git fetches an object it lacks from the promisor remote on demand. That covers the `cat-file --batch` reads of `M`, `M^1` and `HEAD^1` and the `git revert`. The git-scm.com git page describes `--no-lazy-fetch` and `GIT_NO_LAZY_FETCH` as the way to stop it: "Do not fetch missing objects from the promisor remote on demand". The isolation prefix clears the credential helper and askpass, but it does not stop that fetch, and over SSH the operator's key still authenticates. The remote is the project's own, which `file` fetches from anyway, so nothing leaves the trust boundary; but the spec's statements are wider than the design delivers. Turning lazy fetching off in the child mapping would be a new mechanism, so it goes to Residuals.
Proposed-edit: add to design.md § Residuals and requirements.md § Residuals: "In a partial clone, an object the history read or the revert needs and the clone lacks is fetched from the promisor remote (git `GIT_NO_LAZY_FETCH`); AC-4.3 and D4's statement that the verb fetches nothing hold for a full clone."

Counts: 0 A, 0 B, 3 C, 0 D

CLEAN
