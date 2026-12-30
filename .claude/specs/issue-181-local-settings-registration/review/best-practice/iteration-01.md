# Best-practice review — design iteration 01 (issue #181)

The installed MCP documentation servers (AWS, IaC/CDK, Strands, AgentCore) cover neither Claude Code nor git; the
official web documentation below was used, fetched 2026-12-29.

### P1 — the worktree fact names one of the documented exceptions
Severity: C
Location: design.md § Overview ("Claude Code facts relied on", third bullet); design.md § Residuals
Defect: The bullet gives Windows as the only exception, but https://code.claude.com/docs/en/settings ("Where Claude
  Code keeps the local file in a git repository") lists more, plus a version floor: "When the file stays with
  `.claude/settings.json` instead: outside a git repository, when the repository root is your home directory, on
  Windows, or when the repository root or its `.git` or `.claude` entry isn't owned by your user." and "Before
  v2.1.211, Claude Code kept the file in the starting directory." `hooklib._local_settings_root` handles the Windows
  and outside-a-repository cases, but not the home-directory or ownership cases. In those two cases, in a macOS or
  Linux linked worktree, `--check` and `selftest` judge the main checkout's file while the session reads the
  worktree's own.
Material-because: no criterion breaks (the glossary defines the local settings file as the one
  `local_settings_file` names), so this is a clarification plus a residual. Fixing `hooklib` is outside the ask.
Proposed-edit: replace the bullet with "From a linked worktree, Claude Code (v2.1.211 or later) reads the local file at
  the main checkout's root. The exceptions are Windows, a checkout outside a git repository, a repository root that is
  the home directory, and a root, `.git` or `.claude` not owned by the user (code.claude.com/docs/en/settings).
  `hooklib.local_settings_file` covers the first two." Add to § Residuals: "`hooklib.local_settings_file` does not
  cover the home-directory and ownership exceptions. In those cases the checks judge the main checkout's file while the
  session reads the worktree's own. Not the ask: a findings-ledger row."

### P2 — the git-exclusion fact is stated as creation-only and per-repository
Severity: C
Location: design.md § Overview ("Claude Code facts relied on", fourth bullet); design.md § Residuals (third item)
Defect: The documentation ties the exclusion to Claude Code's first WRITE and applies it to every repository on the
  machine: "The first time Claude Code writes the file in a git repository that doesn't already ignore it, it adds
  `**/.claude/settings.local.json` to your global git excludes file, so the file stays out of your commits in every
  repository." and "If you created the file by hand and Claude Code hasn't written to it yet, add it to `.gitignore`
  yourself." (https://code.claude.com/docs/en/settings, "Keep personal settings out of a repository"). So a file
  that `hooks.py` creates IS ignored on a machine whose global excludes already carry the pattern. It also becomes
  ignored the first time Claude Code writes to it. The residual's "untracked but not ignored" is true only where
  neither has happened.
Material-because: no criterion depends on it (AC-1.2 concerns tracked files), but it misstates what #177's install
  step has to cover.
Proposed-edit: bullet becomes "The first time Claude Code writes the local file in a repository that does not already
  ignore it, Claude Code adds `**/.claude/settings.local.json` to the user's global git excludes file. That exclude
  does not cover a file another tool created until Claude Code writes to it (code.claude.com/docs/en/settings)."
  Residual becomes "A local settings file that `hooks.py` creates is ignored only where the user's global git excludes
  already carry `**/.claude/settings.local.json`, or once Claude Code has written to the file. Excluding it on every
  machine is #177's install step."

### P3 — AC-1.2's "create no other file" does not allow for Python's bytecode cache
Severity: C
Location: requirements.md § Requirement 1 AC-1.2; design.md § End-to-end check, step 3
Defect: `registration --local --no-commit` runs `hooks.py` without `-B`, and `hooks.py` imports `hooklib`, so Python
  writes `.claude/hooks/__pycache__/*.pyc` wherever no current cache exists. `-I` does not prevent this: "-B: If
  given, Python won't try to write .pyc files on the import of source modules." and "-I … This also implies -E, -P and
  -s options." (https://docs.python.org/3/using/cmdline.html). The E2E's `_file_list` leaves `__pycache__` out (its
  docstring: "`-I` does not imply `-B`"), so step 3 proves a narrower statement than AC-1.2's text.
Material-because: AC-1.2 as written is not the statement E2E step 3 tests. The restatement below is the one it tests,
  and it is still within the issue's AC-1 ("SHALL change no tracked file").
Proposed-edit: AC-1.2 becomes "WHEN `registration --local --no-commit` runs, THE command SHALL write no settings file
  other than the local settings file, and SHALL change no tracked file." In E2E step 3, "no path but the local
  settings file appears in `_file_list(main)`" becomes "no path but the local settings file appears in
  `_file_list(main)`, which leaves out `__pycache__`".

CLEAN
