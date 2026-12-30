# Best-practice review — design iteration 01 — issue #177

No MCP documentation server covers git or Claude Code; every source below is the official web page, fetched 2026-12-29.

### A1 — An exclude entry cannot hide a path the target's own `.gitignore` re-includes, so D8's recovery never converges
Severity: A
Location: design.md § D8 (checklist item 16); design.md § D7 (Rule 1 row, the "untracked only" branch)
Defect: D8 repairs a path `git status --porcelain` lists by running `exclude` again, but git reads the target's tracked
  `.gitignore` before `$GIT_COMMON_DIR/info/exclude` ("with the following order of precedence, from highest to lowest
  (within one level of precedence, the last matching pattern decides the outcome)": `.gitignore` files, then
  `$GIT_COMMON_DIR/info/exclude` — git-scm.com/docs/gitignore, DESCRIPTION; `dir.c` `last_matching_pattern_from_lists`
  returns the first group's match), so a `!` line of the target re-includes the file whatever the exclude file holds.
  GitHub's published `Global/VisualStudioCode.gitignore` holds `.vscode/*` then `!.vscode/settings.json`, and Part 10
  writes an untracked `.vscode/settings.json` in the no-commit mode (Rule 8's Part 10 row): on such a target the status
  lists `?? .vscode/settings.json`, `exclude` writes nothing because the entry is present, and the check fails again.
Material-because: AC-2.1 (`git status --porcelain` SHALL print nothing afterwards) and AC-2.4 (Part 11's check) cannot
  be met on a target whose `.gitignore` re-includes a path setup writes.
Proposed-edit: in D8 item 16 replace "a path it lists that setup created is excluded with `install_mode.py exclude` and
  the check run again." with "a path it lists that setup created and that has no entry is excluded with
  `install_mode.py exclude` and the check run again; a path still listed while its entry is present is re-included by a
  `!` line of the target's own `.gitignore`, which git reads before the exclude file (git-scm.com/docs/gitignore), so
  setup deletes the file it created and lists the path as Rule 8's Rule 1 row lists a tracked path."; in D7's Rule 1
  row replace "a tracked path is not written" with "a tracked path, or one the target's `.gitignore` re-includes (D8),
  is not written".

### B1 — Part 3's build-output lines in the exclude file hide the target's own new files in this clone
Severity: B
Location: design.md § D4 (fourth bullet); design.md § D7 (row "Parts 3, 12.4, 13.1")
Defect: D4 writes Part 3's entries and the Kiro standard's "as written", and that standard holds `build/`, `dist/`,
  `/lib/`, `/lib64/`, `/var/`, `/parts/`, `/wheels/`, `cdk/*.js` (`prompts/setup-kiro.txt`, Part 3's `.gitignore`
  block), against D4's own rule that a directory the target may use itself is never hidden. Git applies those patterns
  to every untracked path of the clone ("treated as if they are specified at the root of the working tree",
  git-scm.com/docs/gitignore), and `git add` "will not add ignored files by default ... Otherwise it will silently
  ignore the file" (git-scm.com/docs/git-add). So in a target whose source lives in `lib/`, `build/` or `cdk/`, a file
  the operator creates there is missing from `git status` and from `git add -A`, in this clone only. In the committed
  install the same line is a tracked change the team sees and can refuse.
Material-because: wrong-behaviour. The operator's new source files are left out of their commits without any warning,
  and nothing in the working tree shows why.
Proposed-edit: replace the first sentence of D4's fourth bullet with "Of Part 3's entries and the Kiro standard's, only
  the lines that match what setup or a tool it installs writes go to the exclude file as written (`__pycache__/`,
  `*.py[cod]`, `venv/`, the tool caches, `/reports/`, the `.claude/` lines, `credentials/*`), with Part 13.1's
  `.claude/worktrees/`; the `!` lines and the build-output and root-directory lines (`build/`, `dist/`, `/lib/`,
  `/var/`, the `cdk/` lines and their kind) are left out."

### C1 — "As a whole line" should say where a line ends, as git reads it
Severity: C
Location: design.md § D3 (`exclude` row)
Defect: git ends a line at a line feed and drops one carriage return before it (`dir.c` `add_patterns_from_buffer`:
  `buf[i - (i && buf[i-1] == '\r')] = 0;`). So git reads CRLF lines in an exclude file edited on Windows correctly,
  but a byte comparison with `/venv\r` would append `/venv` a second time.
Material-because: none. A duplicate line is harmless; this is a clarification.
Proposed-edit: after "as a whole line" add "(the bytes before a line feed, one trailing carriage return dropped, as git
  reads the file)".

### C2 — `git check-ignore -q` takes one pathname
Severity: C
Location: design.md § Correctness Properties (AC-2.2 E2E, AC-4.1 E2E)
Defect: `-q` "is only valid with a single pathname", and exit 0 means "One or more of the provided paths is ignored"
  (git-scm.com/docs/git-check-ignore). One call over all created paths would not prove that each path is matched.
Proposed-edit: replace "`git check-ignore -q` exits 0 for every path the sequence created" with
  "`git check-ignore -q -- <path>` exits 0, one call per path the sequence created".

### C3 — A backslash in an entry is an escape, not a separator
Severity: C
Location: design.md § D3 (the `exclude` refusals)
Defect: gitignore uses "/" as the directory separator, "A backslash ("\") can be used to escape any character", and a
  trailing backslash is "an invalid pattern that never matches" (git-scm.com/docs/gitignore). `exclude` therefore
  accepts a Windows-style entry such as `\scripts\run_tests.py` that matches nothing, and D8's check catches it only
  afterwards.
Proposed-edit: in the `exclude` refusal, after "or a line break" add ", a backslash".

## Residuals

None from this lane.

Verdict: NOT-CLEAN (1 A, 1 B)
