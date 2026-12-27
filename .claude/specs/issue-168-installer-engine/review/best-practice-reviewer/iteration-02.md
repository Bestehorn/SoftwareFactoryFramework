# Best-practice review — issue #168 design, iteration 02 (delta fecdaf5..a2c6c0d)

Sources read 2026-12-27: git `path.c` `is_ntfs_dotgit` (https://raw.githubusercontent.com/git/git/master/path.c);
learn.microsoft.com "Naming Files, Paths, and Namespaces" ("Do not end a file or directory name with a space or a
period"); docs.python.org `os.path.islink` and `os.path.isjunction` ("Added in version 3.12"); git-status
`--untracked-files`. No documentation MCP server covers git, Python or Windows file naming. Two throwaway probes in
`tmp/` on this host (git 2.53.0.windows.1, CPython 3.14.2), deleted after the run.

## Iteration-01 findings

- BP1-1 (B): fixed. "Process" sends both streams to `tempfile.TemporaryFile`s, read from `seek(0)`, never a pipe.
- BP1-2 (B): fixed. The end-to-end projects and `make_project` commit a `.gitignore` that holds `__pycache__/`.
- BP1-3 and BP1-4 (C): applied as proposed.

These external facts in the delta raise no finding:
- `checked_path` refuses `.git` and `git~1` in any case, any name ending in a space or a period, and `:`. Together
  these cover every name for which `is_ntfs_dotgit` returns 1: `.git` or `git~1`, then only `.` or ` ` up to the end,
  a separator or `:`.
- `--untracked-files=normal` and `__pycache__/`, a pattern that matches at any depth.
- The AC-1.4 snapshot that now includes `.git/`. Project `status` runs with `--no-optional-locks`, and cache calls
  run with `--git-dir=<cache>`.
- `--release=<string>`, the form argparse takes for a value that starts with `-`.
- The raw-byte oracle, which matches `write_atomically(data: bytes)`.

### BP2-1 — The `<source>` replacement misses the path git prints for a directory source
Severity: C
Location: design.md § Git calls ("Process"); § Correctness Properties, AC-10.1
Defect: D8 passes a directory source to git as `Path.resolve().as_uri()`. When the fetch fails, git prints the
decoded path, not the source as given and not the URL that was passed. The reason line therefore carries the path,
although D8 says the engine never prints the source.
Evidence: in the probe, `fetch` from `file:///D:/Code%20Workspace/.../not%20a%20repo` printed
`fatal: 'D:/Code Workspace/.../not a repo' does not appear to be a git repository` and exited 128. The devops
iteration-01 B1 quotes the same message. On Windows the given form holds `\`, so AC-10.1's "the source string does
not appear" passes even though the path is printed. No URL user information is exposed, because it is stripped
before any git call.
Proposed-edit: in "Process", read "Each occurrence of the source in that line is replaced by `<source>`, longest
form first: as given, as passed to git, and, for a directory source, as `Path.resolve().as_posix()`, the form git
prints for a `file:` URL." In AC-10.1, read "and the source appears in the output in none of those forms".

### BP2-2 — A Windows junction passes the symlink check that the revised sentence relies on
Severity: C
Location: design.md § Security Considerations ("Paths from tree listings and the lock", `target_on_disk`)
Defect: The revision widens the claim to "no write, delete or read of a framework file leaves the root". But
`Path.is_symlink()` does not report a directory junction under the root, such as a `.claude` made with `mklink /J`.
`target_on_disk` therefore lets `apply` write and delete through the junction, outside the root.
Evidence: in the probe, a junction made with `_winapi.CreateJunction` gave `is_symlink()` False, `os.path.islink`
False and `os.path.isjunction` True. Its `os.lstat(...).st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT` was True;
a plain directory's tag was 0. `isjunction` needs Python 3.12, but the code stays 3.9-compatible and the e2e job runs
3.10.
Proposed-edit: read "`target_on_disk` refuses a target that is itself a symlink or a junction, or that has such an
ancestor below the root (on Windows, an entry whose `os.lstat` `st_reparse_tag` is `stat.IO_REPARSE_TAG_MOUNT_POINT`),
so no write, delete or read of a framework file leaves the root."

### BP2-3 — The new project commits give no fixed user, no hooks-off and no signing setting
Severity: C
Location: design.md § Testing Strategy, End-to-end ("Steps")
Defect: The delta adds a commit of the install and of AC-11.3's edit in each project. It names none of the commit
options that the framework fixture and the existing end-to-end helper use. The commit therefore runs with the
runner's or the developer's identity, global hooks and `commit.gpgsign` setting.
Evidence: `test_framework_update_check_e2e.py` sets "Hooks off, a fixed user, no signing of a commit or a tag":
`core.hooksPath`, `user.name`, `user.email` and `commit.gpgsign=false`. The framework fixture bullet names
`-c user.name=... -c user.email=...`.
Proposed-edit: in "Steps", read "Each project commits the install, and AC-11.3's edit, with the commit options of
`test_framework_update_check_e2e.py` (hooks off, a fixed user, no signing), before `git worktree add -b
framework-update-v2000.01.03`, the worktree `apply` runs in."

CLEAN
