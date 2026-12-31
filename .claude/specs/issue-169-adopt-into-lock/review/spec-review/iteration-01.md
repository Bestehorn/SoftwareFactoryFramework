# Design review — issue #169, lane spec-review, iteration 01

Reviewed at ae96cbe: `requirements.md`, `design.md`, `decisions/decision-log.md`, against the issue body and
`src/payload/scripts/framework_installer/`.

### B1 — The operator document's overlay recording leaves the path drifting and the overlay unapplied
Severity: B
Location: design.md § D12 Outline step 3 ("record a proposed overlay ..."); § D10 last paragraph
Defect: Removing a `project` path's `classes` and `reasons` makes it `managed` at the checksum line D4 gave it (the
target's digest) while the file is the project's edited copy (D4 "otherwise"), so `verifying.check_offline` names it
`differs` (drift in `framework-verify`, `run_checks.FRAMEWORK_VERIFY_ARGS`, lint group) and PR B's `planning.ManagedRule`
names it `changed since install`; `overlays.overlaid` changes only the target's content, so no update applies it.
Material-because: wrong-behaviour — the shipped procedure turns PR A's offline verify red, and its stated result ("so
the next update applies it") does not happen.
Proposed-edit: delete from D12 step 3 "record a proposed overlay, if wanted, by adding its object to the lock's
`overlays` and removing the path's `classes` and `reasons` entries, so the next update applies it;" and delete from D10
"The operator document tells how a proposal is recorded by hand."

### C1 — D3 names `required_commit` for a marker, which cannot give D1 step 10's refusal
Severity: C
Location: design.md § D3 "The markers"; § D1 step 10
Defect: `commands.required_commit` raises `GitCallError` (`MESSAGE_NO_COMMIT`, naming a git step) for an unresolved
revision; `GitCallError` is not among `refusals`, so the outcome is the error status, where D1 step 10 and
`test_adopt_refusals` require the refused status naming the marker.
Material-because: followed literally, D3 gives a wrong exit status and message.
Proposed-edit: in D3 replace "`required_commit` resolves `<field>^{commit}` in the cache" with
"`IsolatedGit.resolve_commit` resolves `<field>^{commit}` in the cache, None being the refusal".

### C2 — D7 states that `UpdateCheckError` is an `InstallerError`
Severity: C
Location: design.md § D7 "Write order"
Defect: `framework_update_check.UpdateCheckError` and `framework_settings.SettingsError` subclass `Exception`;
`cli.main` catches `InstallerError` only, so a failed `get-url`, a refused `set_value` or a malformed settings file at
D7's `read_settings` ends in a traceback.
Material-because: the reason bypasses `cli.report` (the exit status is 1 either way).
Proposed-edit: replace "an `UpdateCheckError` is an `InstallerError`, the error status" with "an `UpdateCheckError`
or a `SettingsError` of `record_source`, `set_value` or `read_settings` is raised again as an `InstallerError` with its
message and details, as `ReleaseCommand.recorded_source` does".

### C3 — D7's `WriteError` sentence does not cover the settings writes
Severity: C
Location: design.md § D7 "Write order"
Defect: `naming_written` lists `FileWriter.written` only; `set_value` writes through `write_atomically`, so a lock-file
failure after the settings writes is no `WriteError` and names no settings file.
Material-because: the sentence cites `apply`'s mechanism, which does not produce what it promises here.
Proposed-edit: replace "a `WriteError` naming the files written, as `apply`'s" with "a `WriteError` naming the files
written, the settings files among them".

### C4 — D12 does not commit the migration before `adopt`
Severity: C
Location: design.md § D12 Outline steps 2 and 3
Defect: `framework_settings.migrate` writes `config/framework.json` and deletes the old files, so an uncommitted
migration leaves `status --porcelain` non-empty and D1 step 7 refuses `adopt`; step 3 commits "the settings files" only
after `adopt`.
Material-because: the document's own order is refused at its first engine call.
Proposed-edit: step 2 "Old settings files are migrated first, and the migration committed on the update branch before
`adopt` runs (...)".

### C5 — D10 does not read project files with CR LF as LF
Severity: C
Location: design.md § D10 opening and step 2
Defect: D4 judges a file with CR LF as LF (`checksums.digest`); D10 does not, so on a CR LF checkout a pair reaching a
line's edge carries a CR, which `overlays.overlay_problems` refuses, against step 4 ("that `overlay_problems` accepts").
Material-because: no proposal on a CR LF checkout; the tests build LF files and do not show it.
Proposed-edit: D10 "takes each `project` path's file, read with CR LF as LF, its reference and the target's content".

### C6 — AC-4's "each difference that recurs" is more than D10 builds
Severity: C
Location: requirements.md AC-4 and § Residuals last bullet; design.md § D10 steps 2 and 4
Defect: D10 proposes only same-line-count `replace` pairs whose text the target holds, as the requirements' own
residual says; AC-4 says "each".
Material-because: AC-4 as worded is not what is built or tested.
Proposed-edit: AC-4 "... and SHALL print each recurring line replacement across the files it records `project`, whose
text the target's file holds, as a proposed overlay, without recording it."

### C7 — AC-1 "as `install` records it" omits D4's `left_to_merge` for a differing tolerant file
Severity: C
Location: requirements.md AC-1 last sentence; design.md § D4 table row "tolerant"
Defect: `install` records `left_to_merge` empty (`release_lock`); D4 lists a differing tolerant file there, which
`check_offline` needs to name it `left to merge` rather than `differs`.
Material-because: AC-1 and D4 state different locks for the same file.
Proposed-edit: AC-1 "... SHALL be recorded with that class, as `install` records it, a differing `tolerant` file
listed as left to the update run's merge."

### D1 — AC-2 "the release it chose" for a marker base
Severity: D
Location: requirements.md AC-2; design.md § D9
Defect: D9 prints a marker path for a marker base.
Material-because: wording.
Proposed-edit: AC-2 "... the release tag or the marker it chose."

### D2 — AC-3 "the framework source it read" for a directory source
Severity: D
Location: requirements.md AC-3; design.md § D7
Defect: for a directory `--source`, D7 records that clone's `origin` URL without user information.
Material-because: wording.
Proposed-edit: AC-3 "`update.source_url` as the framework source's URL, a directory's `origin` URL".

### D3 — Stale decision citations
Severity: D
Location: requirements.md § Glossary "Candidate"; design.md § Overview second paragraph
Defect: the Candidate definition is DL-006's narrowing but cites DL-003 alone; the Overview binds DL-001 to DL-005 and
omits DL-006 and DL-007.
Material-because: wording.
Proposed-edit: "(DL-003, DL-006)"; "The decisions DL-001 to DL-007 bind this design".

Verdict: NOT-READY (A+B = 1)
