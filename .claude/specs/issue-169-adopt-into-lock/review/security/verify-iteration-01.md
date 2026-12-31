# Security review — verify iteration 01 (issue #169, implemented diff `origin/main...HEAD`)

Scope: the trust boundaries the diff touches. These are the lock's new `bases` member, the marker read, the candidate
trees and release tags read from the cache, the git arguments built from them, the writes of `adopt` and the settings
it records. No A or B finding.

## Design-review findings, checked against the code

- **SEC-C1 (marker read through a link).** Handled. `commands.marker_commit` reads the marker with `project_copy`,
  which `target_on_disk` judges. `test_framework_installer_commands.py::test_marker_commit_refuses_a_linked_marker`
  covers a junction or symlink.
- **SEC-C2 (a) (a refusal naming the commit).** Handled. `marker_commit` calls `IsolatedGit.resolve_commit`, which
  returns None, and does not call `required_commit`. `adoption.adoption_candidates` then raises
  `MESSAGE_MARKER_NO_COMMIT`, which names the marker path and the tag only.
- **SEC-C2 (b).** Handled in the `adoption` module docstring and in design § Security Considerations. The operator
  document still carries the old sentence; see SEC-V-D1.
- **SEC-C3 (candidate paths not judged).** Handled. `adoption.candidate_sources` keeps only the paths
  `accepted_path` (`paths.checked_path`) accepts. So every `files` source that `adopted_lock` records passes the rule
  `lock._file_problems` applies on read.
- **SEC-C4 (settings errors escape as tracebacks).** Handled. `AdoptCommand.refuse_old_settings`, `settings_writes`,
  `record_source` and `record_mode` each re-raise `SettingsError` or `UpdateCheckError` as `RefusedError` or
  `InstallerError`, with no traceback.
- **SEC-C5 (token file in the commit list).** Handled. `templates/docs/framework-adoption.md` § 3 names the three
  files to commit, "and no gitignored file". § 2 copies the GitLab file with `cp` and commits no gitignored file.
- **SEC-D1 (full match).** Handled. `marker_commit` uses `MERGE_ID_RE.fullmatch`.

## Boundaries verified (no finding)

**Lock input (`lock._bases`, `_base_object_problems`, `_base_problems`)**
- A base object may hold only `release` and `marker`, and every value must be a string.
- A base needs exactly one of the two. Its key must be a `files` key whose class is `merged`.
- `release` must pass `framework_update_check.is_release_tag`, which guards the `ValueError`, and must order strictly
  before `release_tag`.
- `marker` must be one of `BASE_MARKERS`, compared as exact text.
- Each problem quotes the value through `repr`.
- So `commands.with_bases` reaches git only with the following:
  - a `refs/tags/<release tag>^{commit}` or a full commit id that `COMMIT_ID_RE` accepted;
  - joined to a `files` source that `checked_path` accepted. That rule refuses `:`, `\`, control characters, `..`,
    `.git` and `git~1`.
  - The name goes on standard input of `cat-file --batch`, never as an argument, and `_name_bytes` refuses LF, CR and
    NUL.
- No lock value leaves the cache's object store or the project root.

**Git arguments**
- The `release_tags` arguments come from constants and the validated tag.
- `list_revision` gets `tag_commit` of a name that `release_tag_key` accepted, or a full hex id that `resolve_commit`
  validated.
- `resolve_commit` and `is_ancestor` get a field that `MERGE_ID_RE.fullmatch` accepted, so it starts with no `-`.
- `TREE_RECORD_RE` captures the object id as hex only.
- No shell is used. `subprocess` is unchanged except at existing call sites.

**Project reads**
- `classify` reads with `project_copy`.
- The `chosen_groups` and marker presence checks use `target_on_disk`.
- `FILE_MODES` leaves out the `120000` link entries of a candidate tree.

**Writes**
- `write_adoption` judges `config/framework.json` and both lock paths with `target_on_disk` before the first write.
- `set_value` writes atomically (`write_atomically`: `mkstemp`, `fsync`, `os.replace`).
- The lock files go through `FileWriter`.
- A clean tree on an update branch is a precondition (`checked_update_tree`), so no uncommitted work is overwritten.

**Credentials**
- `FrameworkSource.of` (`url_refusals`) refuses a `--source` with user information, an option-like start or a
  transport form before `set_value` records it.
- A directory source records its `origin` with the user information removed (`strip_user_information`).
- Neither path prints or logs the URL.
- The only new log line is `logger.debug` of two counts.

**Lock content**
- `bases` holds tags and marker paths, never a commit.
- A `project` path records the target's digest, so no digest of project-only content is committed.
- No `layout.json` row targets `credentials/` or `config/`.

**Output**
- Class lines print install paths that `checked_path` accepted, and tags or marker paths.
- Overlay lines use `json.dumps` with the default `ensure_ascii`, so control and non-ASCII characters are escaped.

**End-to-end test**
- `test/e2e_installer/e2e_adopt.py` is local git only. It uses no network, no credential and no forge repository
  (UB-2).

## Findings

### SEC-V-D1 — The operator document still says "No line names a URL or a commit"
Severity: D
Location: templates/docs/framework-adoption.md § 3 "What adopt prints", last paragraph
Defect: An overlay line quotes project file text, and that text can hold a URL. The design's corrected sentence
(SEC-C2 (b)) was applied to design.md and the `adoption` module docstring, but not to this document.
Proposed-edit: replace "No line names a URL or a commit." with "No line names the source, a commit, or a URL read from
the settings or the framework clone; an overlay line quotes the project's file text, escaped as JSON."

## Residuals

None.

Verdict: READY — CLEAN (0 A, 0 B)
