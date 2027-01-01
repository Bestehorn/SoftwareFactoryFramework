# Best-practice review — issue 229 design, iteration 02 (delta)

Sources read 2027-01-01. No documentation MCP server is installed in this session; official web documentation, upstream
source and a host probe (CPython 3.14.2, git 2.53.0.windows.2, run under `tmp/` and removed) were used.

## Iteration-01 findings

- **A1 FIXED.** § C3 `_restore` step 1: "flags `O_WRONLY | O_CREAT | O_EXCL` plus `os.O_BINARY` where `os` defines it
  (as `tempfile`'s `_bin_openflags` adds it, so Windows writes the bytes untranslated)".
- **B1 FIXED.** `_write_config` step 1 reads "its mode (`os.stat`)"; `_restore` step 1 creates the lock with "mode
  `0o600`"; step 2 "`os.chmod` the lock to `stat.S_IMODE` of `mode`, as git's `config.c` chmods its lock to
  `st.st_mode & 07777`"; § Security Considerations "The restore" restated.
- **B2 FIXED.** § Testing Strategy "The PATH with one working candidate": "Outside Windows it makes no venv: in a new
  directory, `python3` is a new symlink to `Path(sys.executable).resolve()` and `python` a new executable `#!/bin/sh`
  script that exits 1".
- **C2 FIXED.** § Residuals: "A host whose only Python is the Python install manager's has no working candidate ...".
- **D1 FIXED.** § The header: "`'''`, then the text `':; c=...$@" # `, which ends in a space, then `'''`".

## The revised mechanics against the documentation

- `os.open` mode `0o600`: on POSIX "the current umask value is first masked out" (https://docs.python.org/3/library/os.html#os.open),
  so the lock starts owner-only; on Windows the probe's new lock read `0o666` (writable). Then `stat.S_IMODE` is "the
  portion of the file's mode that can be set by `os.chmod()`" (https://docs.python.org/3/library/stat.html), matching
  git's `& 07777`. Writing through the open descriptor after the chmod works on both: the probe wrote and fsynced 21
  bytes through it after `os.chmod(lock, 0o444)` on Windows.
- Symlink to the resolved interpreter on Linux: "any symbolic links are followed so the real Python executable
  location is used as the search starting point", and `pyvenv.cfg` is looked for only "alongside the main executable,
  or in its parent directory" (https://docs.python.org/3/library/sys_path_init.html). The new directory holds none,
  so the base interpreter finds its own `lib/python3.X/os.py`; `-I -c` needs nothing else, and the hook program is
  standard-library only (`templates/githooks/pre-commit` imports). The `python` script is found first and exits 1, so
  `find_command` never falls through to a `python` later on `PATH`.
- Rename over an open target on Windows: `_replace` already retries `PermissionError` (CPython issue 90161); exhausted,
  it is the design's failed restore, which names the copy (AC-4.2). No finding.
- Rename over a read-only target on Windows: see C1.

### C1 — On Windows a read-only config file leaves a read-only `config.lock` that step 4 cannot remove
Severity: C
Location: design.md § C3 "The guarded config write", `_restore` steps 2 and 4
Defect: on Windows `os.chmod` can only set the read-only flag, so step 2 makes the lock read-only exactly when the
config file is read-only; step 3's `os.replace` then fails (the target is read-only) and step 4's removal of the
read-only lock fails too, leaving `config.lock`, which makes every later `git config` write of the clone fail.
Material-because: not gating — it needs a read-only `.git/config` on Windows, which neither git nor the framework
makes, together with a damaging write.
Evidence: https://docs.python.org/3/library/os.html#os.chmod "you can only set the file's read-only flag with it ...
All other bits are ignored"; https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-deletefilew "If
the file is a read-only file, the function fails with ERROR_ACCESS_DENIED"; git-for-windows `compat/mingw.c`
`mingw_unlink` ("read-only files cannot be removed", `_wchmod(wpathname, 0666)`), which Python's `os.remove` lacks.
Probe on this host: `os.replace(writable lock, read-only config)` raised `PermissionError [WinError 5]`;
`os.remove(read-only lock)` raised `PermissionError [WinError 5]`; `git config --local core.hooksPath .githooks` on a
read-only `.git/config` exited 0 and left it `0o444`, so git's own write succeeds and only the restore meets this.
Proposed-edit: in `_restore` step 2 replace "`os.chmod` the lock to `stat.S_IMODE` of `mode`" by "Outside Windows,
`os.chmod` the lock to `stat.S_IMODE` of `mode` (on Windows `os.chmod` sets only the read-only flag, and a read-only
lock is one step 4 could not remove)". On Windows a read-only config then stays a failed restore that names the copy,
and the lock is removed.

No A/B defect introduced or left by the revision.

Verdict: READY
