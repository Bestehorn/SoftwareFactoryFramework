# Best-practice review — design iteration 02 (delta c37e723..a5e4ad0) — issue #177

No MCP documentation server covers git or Python. Sources are the official web pages, fetched 2026-12-29, plus one
scratch-repository probe (git 2.53.0.windows.1, made under the OS temp directory and deleted afterwards).

## Prior findings

- A1: RESOLVED. D8 item 16 now excludes a listed path only when it has no entry. A created file that is still listed
  once its entry is present is deleted and listed under "Files preserved / merged". D7's Rule 1 row and Security
  Considerations say the same. This matches the gitignore precedence, where `.gitignore` files rank above
  `$GIT_COMMON_DIR/info/exclude`.
- B1: RESOLVED. D4's fourth bullet keeps only the lines that match what setup or its tools write, and leaves out the
  `!`, build-output and root-directory lines. D7's row points to it. Each kept example is a line of Part 3's block or
  the Kiro standard's (`prompts/setup-claude.txt`, `prompts/setup-kiro.txt` PART 3).
- C1: RESOLVED (D3 `exclude` row, `dir.c` `add_patterns_from_buffer`).
- C2: RESOLVED (one `check-ignore` call per path; C5 below covers the new `-v` oracle).
- C3: RESOLVED (backslash added to the `exclude` refusals).

DL-015, DL-016 and DL-018 introduce no defect in this lane. `suite_semaphore.py` has no import-time side effect. The
marker's `re.fullmatch` against the unanchored `RELEASE_TAG_RE` is the correct whole-field match. Excluding before
writing leaves no moment where the file is visible.

## New findings

### C4 — Item 16's status check collapses a new directory into one line and obeys `status.showUntrackedFiles`
Severity: C
Location: design.md § D8 (checklist item 16)
Defect: Without `-u`, git status shows "untracked files and directories"; only `all` will "Also show individual files
  in untracked directories". Also, "The default can be changed using the `status.showUntrackedFiles` configuration
  variable", and the porcelain format ignores only `color.status` and `status.relativePaths` from user configuration
  (git-scm.com/docs/git-status). The probe repository had `/.vscode/settings.json` and `/scripts/a.py` in
  `info/exclude`, a tracked `.vscode/*` + `!.vscode/settings.json`, and a `scripts/b.py` with no entry. Results:
  - `git status --porcelain` printed `?? .vscode/` and `?? scripts/`;
  - adding `--untracked-files=all` printed `?? .vscode/settings.json` and `?? scripts/b.py`;
  - under `-c status.showUntrackedFiles=no` it printed nothing.
  So item 16's repair branch sees only `scripts/`, a directory D4 never hides whole. Its new delete branch never sees
  the re-included file. A target set to `no` passes the check while a file with no entry stays visible to
  `git add -A`.
Proposed-edit: in D8 item 16 replace "`git status --porcelain` prints nothing" with "`git status --porcelain
  --untracked-files=all` prints nothing (each untracked file by its own path, whatever the target's
  `status.showUntrackedFiles`)". The AC-2.4 text test still finds `git status --porcelain` and "prints nothing".

### C5 — The `<source>` field of `check-ignore -v` is the path git opened, so a plain string comparison fails
Severity: C
Location: design.md § Correctness Properties (AC-2.2 E2E, AC-4.1 E2E)
Defect: The docs give the verbose format as `<source> <COLON> <linenum> <COLON> <pattern> <HT> <pathname>`, with
  `<source>` "relative to the repository root when referring to `.git/info/exclude`". `-z` makes that format
  "machine-parsable", with NUL separators (git-scm.com/docs/git-check-ignore). The probe printed
  `.git/info/exclude:8:/scripts/a.py` in the main checkout. From a linked worktree it printed
  `D:/Users/.../A/.git/info/exclude:8:/scripts/a.py`, an absolute path with a drive colon. Comparing that text with
  the resolved common-directory path, or splitting it on the first colon, fails on a correct install.
Proposed-edit: in AC-2.2 and AC-4.1 replace "`git check-ignore -v -- <path>`" with "`git check-ignore -v -z --
  <path>`". Replace "names the clone's exclude file as the matching source" with "prints a first NUL-separated field
  that, joined to the repository root, is the same file as the clone's exclude file (`Path.samefile`)".

### C6 — `mkdtemp` with no `dir` creates the staging directory inside an installed target
Severity: C
Location: design.md § D6 (Rule 7's new sentence)
Defect: `mkdtemp`'s default `dir` is `gettempdir()`, which tries "The directory named by the `TMPDIR` environment
  variable", then `TEMP`, then `TMP` (docs.python.org/3/library/tempfile.html). In a target that is already installed,
  `scoped-temp-init` sets all three to `<target>/tmp/os-temp` in `.claude/settings.local.json`
  (`src/hooks/gate_scoped_temp.py` `run`). A setup re-run, which Rule 6 handles when a mode is recorded, therefore
  exports into the target's working tree, against the "outside" sentence in the same line. The `tmp/` entry hides
  it, so no AC breaks. The "only the operator can write" clause matches the docs ("readable, writable, and searchable
  only by the creating user ID").
Proposed-edit: in D6 replace "(`tempfile.mkdtemp`, docs.python.org/3/library/tempfile.html)" with "(`tempfile.mkdtemp`,
  docs.python.org/3/library/tempfile.html, given a `dir` outside the target where `tempfile.gettempdir()` lies inside
  it, as it does under an installed target's scoped temp)".

### D1 — A `!` line does not outrank an exclude entry for a parent directory
Severity: D
Location: design.md § Security Considerations
Defect: "It is not possible to re-include a file if a parent directory of that file is excluded ... no matter where
  they are defined" (git-scm.com/docs/gitignore). D4's whole-directory entries (`/.claude`, `/venv`, `/tmp`,
  `/credentials`) cannot be undone by the target's `!` lines, so "outranks every exclude entry" overstates the case.
Proposed-edit: replace "outranks every exclude entry" with "outranks an exclude entry for the same file (not one for
  a parent directory, git-scm.com/docs/gitignore)".

## Residuals

None from this lane.

Verdict: CLEAN
