# Best-practice review — issue #194 implemented diff, iteration 01 (origin/main...cc99e45)

No MCP documentation server covers git, Python, MSYS2 or Kiro. Official documentation read 2027-01-01:
git-scm.com/docs (gitignore, git-status, git-check-ignore, git-grep, git-rev-parse), docs.python.org/3/library/tempfile.html,
docs.python.org/3/library/os.html#os.mkdir, docs.python.org/3.10/library/os.html#os.mkdir,
msys2.org/docs/filesystem-paths/, kiro.dev/docs/ide/chat/terminal/. Probes ran with git 2.53.0.windows.2 and Python
3.14.2 in repositories under a `tempfile.mkdtemp()` directory. Each directory was deleted afterwards.

These choices hold:
- `git status --porcelain --untracked-files=all` (item 14, E2E-1). `status.showUntrackedFiles` only changes the default
  of `-u`, and `all` lists each file inside an untracked directory.
- Item 14's precedence sentence. In gitignore's precedence list, `.gitignore` files rank above `$GIT_DIR/info/exclude`.
- E2E-2's `check-ignore -v -z --non-matching --stdin`. Standard input is NUL-separated, and each record is four
  NUL-terminated fields, the first three empty for a path no pattern matches. Exit 1 means no path is ignored, and
  `ignore_sources` reports it as a failure, as it must.
- `rev-parse --git-common-dir` is resolved against the directory git ran in. `-c core.excludesFile=<empty file>` keeps
  the host's global excludes out of every oracle.
- `_load_by_path` follows importlib's "Importing a source file directly" recipe, registering the module in
  `sys.modules` before `exec_module`. The suffix-less hook loads with `SourceFileLoader` + `spec_from_loader`.
- `read_mode` tests `any(...)` over `MARKER_PATHS`, and `write_marker` takes a `relative` from `MARKER_OF`. Joining
  `Path / "a/b"` gives the right path on both platforms. The `typing` aliases follow `tech-stack.md`.

### B1 — From a Git Bash terminal profile, every `exclude /<entry>` writes a Windows path, so nothing is hidden
Severity: B
Location: prompts/setup-kiro.txt § Rule 8 (the entry rule; Step A's remedy), § PART 13 item 14; AC-2.1, AC-2.2
Defect: Kiro runs agent commands "in the shell configured as your default terminal profile", and Git Bash is one of
  the supported profiles (kiro.dev/docs/ide/chat/terminal/). MSYS2 converts "all the arguments that look like Unix
  paths" when it runs a native program (msys2.org/docs/filesystem-paths/). Probe run from Git Bash:
  - `install_mode.py exclude /venv /scripts/run_tests.py` printed `excluded C:/Program Files/Git/venv` and
    `excluded C:/Program Files/Git/scripts/run_tests.py`, and wrote those two lines.
  - `git status --porcelain --untracked-files=all` then still listed `?? venv/b`.
  - The same command through `powershell.exe -NoProfile -Command` wrote `/.kiro` and hid `.kiro/`.

  `exclude` accepts the rewritten entry. The pre-push guard (`templates/githooks/pre-push` `excluded_path`) reads only
  lines that start with `/`. Item 14 reads a file that is still listed although its entry is present as re-included
  by a `!` line, and deletes it.
Material-because: AC-2.1 (the status prints nothing afterwards) and AC-2.2 (an anchored entry covers each path) fail
  on a Windows terminal profile Kiro supports. Wrong-behaviour: item 14 then deletes the files setup installed.
Proposed-edit: after Rule 8's last entry bullet ("of PART 3's lines, …"), insert the paragraph:
  "On Windows, every `install_mode.py exclude` runs from PowerShell or Command Prompt, never from Git Bash. Git Bash's
  MSYS2 runtime rewrites an argument that starts with `/` into a Windows path before Python reads it
  (msys2.org/docs/filesystem-paths/): `exclude /venv` writes `C:/Program Files/Git/venv`. Every `excluded` line the
  command prints names an entry as given; one that does not stops setup before that Part writes."
  In Step A's remedy block, after "`python scripts/install_mode.py exclude /<path>`", insert ", on Windows from
  PowerShell or Command Prompt,". Then update the pins of both texts in `test/test_kiro_no_commit_texts.py`.

### C1 — On Windows, `mkdtemp` makes the staging directory operator-only only from the CVE-2024-4030 fix
Severity: C
Location: prompts/setup-kiro.txt § Rule 6 (the staging paragraph); AC-1.1
Defect: on Windows, `os.mkdir` applies `mkdtemp`'s `0o700` as an ACL for the current user and administrators only
  from Python 3.13, with backports to 3.12.4, 3.11.10, 3.10.15 and 3.9.20. The os.mkdir docs say "Changed in version
  3.13" (3.10 docs: "3.10.15"): "Windows now handles a mode of 0o700" (CVE-2024-4030). On an earlier interpreter the
  new directory takes its parent's permissions. python.org ships no Windows installer of 3.11 after 3.11.9
  (python.org/downloads/release/python-31110/). So where the agent picks a `dir` outside the target, "only the
  operator can write" rests on that `dir`'s own permissions.
Material-because: none of the ask, because AC-1.1 only requires that the export lie outside the target. The security
  risk fits in one sentence.
Proposed-edit: replace "given a `dir` outside the target where" with "given a `dir` outside the target that only the
  operator can write, where" and update `RULE_6_STAGING_TEXT`.

## Residuals

- C: setup-claude Rule 8 (#177) has the same problem as B1. It writes the same leading-`/` entries with
  `install_mode.py exclude`, and Claude Code's shell on Windows is Git Bash (these probes ran in it). The fix lies
  outside this change. It is an observed defect, to be routed through issue-intake (OUT-OF-SCOPE).
- C: Rule 7 reads `git rev-parse --is-inside-work-tree` printing `true` as "a git repository", but a subdirectory of
  another repository's working tree prints `true` too. Probe run from `outer/sub`:
  - `get` printed `not-installed` and exited 0.
  - `marker --client kiro` appended `/.kiro/FRAMEWORK_COMMIT` to `outer`'s exclude file.
  - `git status` still listed `sub/.kiro/FRAMEWORK_COMMIT`, and `check-ignore` matched nothing.

  An anchored `info/exclude` entry is relative to the top of the working tree. No acceptance criterion names such a
  target, setup-claude Rule 6 uses the same test, and a `--show-toplevel` check would be new scope, so this goes to
  the ledger.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
