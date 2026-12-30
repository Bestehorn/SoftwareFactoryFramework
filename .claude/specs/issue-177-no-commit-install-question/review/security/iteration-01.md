# Security review — design iteration 01 — issue #177

### B1 — An exclude entry does not hide a file the target's own `.gitignore` re-includes, and item 16's remedy cannot clear it
Severity: B
Location: design.md § D8 (checklist item 16); § D4 (last paragraph); § Security Considerations
Defect: D4 and D8 treat a written exclude entry as hiding its path, but a `!` line of the target's tracked `.gitignore` outranks `$GIT_COMMON_DIR/info/exclude`, so a per-file entry such as `/.vscode/settings.json` (Rule 8's Part 10 row, "untracked only") leaves the file visible to `git status` and `git add -A`. Item 16's remedy is to run `exclude` and check again, but `exclude` writes nothing when the entry is already there (D3), so the check loops with no way out.
Evidence: git-scm.com/docs/gitignore, precedence list (`.gitignore` files rank above `$GIT_COMMON_DIR/info/exclude`). github/gitignore `Global/VisualStudioCode.gitignore` holds `.vscode/*` followed by `!.vscode/settings.json`. I built a scratch repository (since deleted) with that `.gitignore` committed and `/.vscode/settings.json` appended to `info/exclude`. In it, `git status --porcelain` printed `?? .vscode/`, `git add -A --dry-run` printed `add '.vscode/settings.json'`, and `git check-ignore -q .vscode/settings.json` exited 1. A second scratch repository with `.claude/*`, `!.claude/agents/` and the directory entry `/.claude` printed nothing, so D4's whole-directory entries hold (gitignore: "It is not possible to re-include a file if a parent directory of that file is excluded").
Material-because: security — in a target that uses a common `.gitignore` template, the no-commit install leaves a framework file that the next `git add -A` commits, which breaks AC-2.1, and item 16 gives the agent no way to finish.
Proposed-edit: in D8, replace item 16 with: "16. No-commit mode (Rule 8)": `git status --porcelain` prints nothing; a path it lists that setup created is excluded with `install_mode.py exclude` and the check run again; a file setup created that the check still lists once its entry is present has been re-included by a `!` line of the target's own `.gitignore`, which outranks the exclude file (git-scm.com/docs/gitignore), so setup deletes that file and names its step under "Skipped in the no-commit mode" as re-included by the target's `.gitignore`." At the end of D4's last paragraph, append: "; item 16 deletes a created file that its entry cannot hide." In Security Considerations, after "never makes an ignored path visible", insert: "; a `!` line of the target's `.gitignore` outranks every exclude entry, and Part 11 item 16 removes any created file such a line re-includes".

### C1 — `instructions` replaces an existing untracked `CLAUDE.local.md`, and D3 does not say so
Severity: C
Location: design.md § D3 (the `instructions` row); § D7 (the Part 8.1 row)
Defect: D3 says `instructions` "writes `CLAUDE.local.md`" and refuses only a tracked one. So an operator's own untracked `CLAUDE.local.md` (often gitignored) is replaced through `write_atomically`. Its text survives only because the Part 8.1 row in D7 has the agent merge it into FILE first, and neither section links the two steps.
Proposed-edit: in the D3 `instructions` row, after "writes `CLAUDE.local.md` at the root", insert: "(replacing an untracked one, whose text Rule 8's Part 8.1 row has already merged into FILE)".

### C2 — The marker check does not say that each field must match whole
Severity: C
Location: design.md § D3 (Refusals, `marker`)
Defect: "three space-separated fields" with a tag "of the pattern `framework_update_check.RELEASE_TAG_RE` reads" also allows an implementation that splits with `split(" ")` and checks with `RELEASE_TAG_RE.match`. Such an implementation accepts `<sha> <date> v2026.12.29\n<text>` and writes a second line into the marker. `framework_update_check` itself reads tags with `RELEASE_TAG_RE.fullmatch`.
Proposed-edit: replace "LINE that is not three space-separated fields —" with "LINE that is not exactly three fields separated by single spaces, each matched whole (`re.fullmatch`) —".

### C3 — Setup now runs code from the staging export, and the placement sentence does not make that directory private
Severity: C
Location: design.md § D6 (Rule 7's first new sentence); § D1 ("At question time")
Defect: every `install_mode.py` call setup makes runs `<staging>/src/payload/scripts/install_mode.py`, which imports the `framework_settings.py` beside it, with the operator's rights. D6 only requires `<staging>` to be "outside the target's working tree and git directory". That allows a fixed directory name in a shared temporary root such as `/tmp`, where another local account can create the directory first.
Proposed-edit: in D6, change Rule 7's first new sentence to: "the staging directory is a new directory created for this setup (`mktemp -d` or `tempfile.mkdtemp`, writable by the operator alone), outside the target's working tree and git directory".

### D1 — The credential-stub sentence covers only the case where setup creates `credentials/`
Severity: D
Location: design.md § Security Considerations
Defect: by D4, the stubs lie under the `/credentials` entry only where setup creates `credentials/` whole. Where the target already has that directory, Part 3's `credentials/*` pattern covers them.
Proposed-edit: replace "lie under the `/credentials` entry" with "lie under the `/credentials` entry, or Part 3's `credentials/*` where the target already has the directory".

NOT-CLEAN (0 A, 1 B)
