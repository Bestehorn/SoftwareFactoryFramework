# Security review — design iteration 01 (issue #169)

### SEC-C1 — The marker reads are not judged by `target_on_disk`
Severity: C
Location: design.md § D3 "The markers"; § D5 `with_bases`; § Security Considerations "Input from the project"
Defect: D3 reads "each marker of the present trees … that exists" and D5 reads the marker "from the project", but
neither names `target_on_disk`. The existing marker reader, `framework_update_check._marker_tag`, uses
`Path.is_file()` and `read_bytes()`, and both follow a link. So a marker that is a symlink or a junction is read from
outside the root. That breaks the engine's rule that no read of a framework file leaves the root (`paths.py` and
`project.py` module docstrings). The impact is small: only a hexadecimal first field reaches git, and no content is
printed.
Proposed-edit: D3 "The markers", first sentence: "Each marker of the present trees (`commands.marker_paths`) is read
with `commands.project_copy`, which `target_on_disk` judges, so a link is refused; None means no marker." In D5, replace
"(read from the project," with "(read with `project_copy`,". In § Security Considerations "Input from the project",
replace "Every path `adopt` writes passes `target_on_disk`." with "Every project path `adopt` reads or writes, the
markers included, passes `target_on_disk`."

### SEC-C2 — The claim "no URL and no commit" is not true of two output paths
Severity: C
Location: design.md § D3 "The markers"; § D9 last sentence; § Security Considerations "Credentials"
Defect: (a) D3 resolves the marker's field with `required_commit`. When it fails, it raises `GitCallError` with
`MESSAGE_NO_COMMIT`, "git rev-parse --verify --quiet <field>^{commit} exited 1". So a marker that names no cache commit
prints that commit and exits with the error status. D1 step 10 instead states a refusal that names the marker's path.
(b) The D9 overlay lines print `json.dumps` of text from `project` files, and that text can hold a URL or a
hexadecimal id.
Proposed-edit: D3, replace "`required_commit` resolves `<field>^{commit}` in the cache, and the target's commit must
contain it" with "`CacheGit.resolve_commit` resolves `<field>^{commit}` in the cache. None, or a commit that the
target's commit does not contain, is D1 step 10's `RefusedError`, which names the marker's path and not the field".
D9, replace "`adopt` prints no URL and no commit." with "`adopt` prints no URL and no commit read from the framework
source, the cache or the project's git. An overlay line quotes project file text, and `json.dumps` escapes its control
characters." § Security Considerations "Credentials", last sentence: the same replacement.

### SEC-C3 — The candidate source paths skip `checked_path`
Severity: C
Location: design.md § D3 "Reading"; § D4 "The base"
Defect: `CandidateIndex` keeps every file entry of every candidate by its source path, and D4 records the chosen path
as `files[P]`. D3 never judges those paths with `paths.checked_path`, but `lock._file_problems` refuses on read every
`files` source path that `checked_path` refuses. A match at such a path therefore writes a lock that every later
`read_lock` refuses. There is no traversal, because the path only reaches git as a `cat-file --batch` object name on
standard input.
Proposed-edit: D3 "Reading", replace "The file entries (`release.FILE_MODES`) of every candidate are read by object
id" with "The file entries (`release.FILE_MODES`) of every candidate whose paths `paths.checked_path` accepts are read
by object id".

### SEC-C4 — D7's error mapping is false (a wrong-behaviour defect, outside this lane)
Severity: C
Location: design.md § D7 "Write order"
Defect: D7 states "an `UpdateCheckError` is an `InstallerError`". In fact `framework_update_check.UpdateCheckError` and
`framework_settings.SettingsError` both derive from `Exception` only, and `cli.main` catches only `InstallerError`. A
failed `record_source`, `set_value` or `read_settings` therefore ends in a traceback with exit 1, and no `WriteError`
names the files already written. No credential leaks: neither error's message names the URL.
Proposed-edit: in D7 "Write order", replace "(its git call fails before any write; an `UpdateCheckError` is an
`InstallerError`, the error status)" with "(its git call fails before any write). `adopt` raises each `UpdateCheckError`
and `SettingsError` again as `InstallerError(message=error.message, details=error.details)`, as
`ReleaseCommand.recorded_source` does, which gives the error status".

### SEC-C5 — The operator document's "commit … the settings files" does not exclude the token file
Severity: C
Location: design.md § D12, outline item 3
Defect: Item 2's `migrate` writes `config/framework.local.json` and `credentials/gitlab-pat.txt`, the GitLab token
moved out of `config/gitlab.json`. Item 3 tells the agent following the document to "commit the lock files and the
settings files", and nothing in that wording rules those two files out.
Proposed-edit: replace "commit the lock files and the settings files" with "commit `config/framework-lock.json`,
`config/framework-lock.sha256` and `config/framework.json`, and no gitignored file".

### SEC-D1 — "matched" means a full match
Severity: D
Location: design.md § Security Considerations "Input from the project"; § D3 "The markers"
Defect: The text says the marker's first field "must match" `MERGE_ID_RE`. The guarantee that the field is never an
option or a revision expression depends on a full match, as `RollbackCommand` uses it.
Proposed-edit: replace "after `MERGE_ID_RE` matched it" with "after `MERGE_ID_RE.fullmatch` accepted it", and in D3
replace "must match `MERGE_ID_RE`" with "must fully match `MERGE_ID_RE`".

Verdict: READY — CLEAN (0 A, 0 B)
