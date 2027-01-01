# Best-practice review — issue 229 design, iteration 01

Sources read 2027-01-01. No documentation MCP server is installed in this session; official web documentation and
upstream source were used. Host probes (CPython 3.14.2, git 2.53.0.windows.2) ran under `tmp/` and were removed.

### A1 — The restore opens `config.lock` in text mode on Windows, so the restored file is not the copy's bytes
Severity: A
Location: design.md § C3 "The guarded config write", `_restore` step 1
Defect: `os.open` with `O_WRONLY | O_CREAT | O_EXCL` and no `O_BINARY` opens the lock in text mode on Windows, and
`_fill`'s `os.write` then writes every LF of the copy as CRLF.
Material-because: AC-4.2 and AC-5.2 (on `windows-latest` the config file afterwards does not hold "exactly the content
it held before the write") and P1 — wrong-behaviour.
Evidence: on this host `os.open(p, O_WRONLY | O_CREAT | O_EXCL)` then `os.write(b"[core]\n\tbare = false\n")` left
`b'[core]\r\n\tbare = false\r\n'`. https://docs.python.org/3/library/os.html#os.open: "on Windows adding O_BINARY is
needed to open files in binary mode". https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/write: "If the
file is opened in text mode, each line feed character is replaced with a carriage return-line feed pair". CPython
`Lib/tempfile.py` `_bin_openflags` adds `O_BINARY` for this reason, which is why the `mkstemp` copy is byte-exact and
the restore is not.
Proposed-edit: in `_restore` step 1 replace "with `os.open` and `O_WRONLY | O_CREAT | O_EXCL`" by "with `os.open` and
`O_WRONLY | O_CREAT | O_EXCL`, plus `os.O_BINARY` where `os` defines it (as `tempfile`'s `_bin_openflags` does), so
Windows writes the bytes untranslated".

### B1 — The restore does not give the lock the config file's mode, as git does
Severity: B
Location: design.md § C3, `_restore` steps 1 to 3; § Security Considerations "Secrets in the config file"
Defect: `os.open` creates `config.lock` with its default mode `0o777` less the umask and the rename makes that the
config file's mode, whereas git's `config.c` chmods its lock to the original file's mode before the rename.
Material-because: security — after a restore on Linux, a config file kept at `0600` because it holds a credential (the
design's own `http.*.extraheader` / remote URL case) becomes `0755` under umask 022, readable by every local user.
Evidence: https://docs.python.org/3/library/os.html#os.open `os.open(path, flags, mode=0o777, ...)`, "the current umask
value is first masked out"; git `config.c` (https://github.com/git/git/blob/master/config.c)
`chmod(get_lock_file_path(&lock), st.st_mode & 07777)`; git `lockfile.h` default lock mode 0666.
Proposed-edit: append to `_restore` step 1: "Then `os.chmod` the lock to `stat.S_IMODE` of the config file's mode, read
with `os.stat` in `_write_config` step 1, as git's `config.c` chmods its lock to the file's mode."

### B2 — On Linux the one-candidate PATH breaks `python3` together with `python`
Severity: B
Location: design.md § Testing Strategy "The PATH with one working candidate", first bullet
Defect: venv links `bin/python`, `bin/python3` and `bin/python3.<minor>` relatively to the one named like
`sys._base_executable`; where that name is `python`, `bin/python3` is the symlink `python3 -> python`, so replacing
`bin/python` with the exit-1 script makes `python3` start that script too.
Material-because: AC-5.1 (the PATH must hold "exactly one other candidate" that works) and the AC-2.1 row — on
`ubuntu-latest` no candidate works, `install` refuses (AC-3.1), and neither criterion is tested.
Evidence: CPython 3.10 `Lib/venv/__init__.py` (https://github.com/python/cpython/blob/3.10/Lib/venv/__init__.py)
`ensure_directories` (`exename` from `sys._base_executable`, `context.env_exe`) and `setup_python`
(`copier(context.env_exe, path, relative_symlinks_ok=True)`, which is `os.symlink(os.path.basename(src), dst)`;
symlinks are the POSIX default). `.github/workflows/ci.yml` job `installer-e2e` runs `python scripts/run_tests.py`
under `actions/setup-python` with no venv, and `run_tests.py` starts pytest as `sys.executable`, so the name is
`python` there.
Proposed-edit: replace "Outside Windows it keeps `bin/python3` and replaces `bin/python` with an executable `#!/bin/sh`
script that exits 1." by "Outside Windows it first replaces `bin/python3` with a symlink to `bin/python3`'s resolved
target, because venv may link it through `bin/python`, then replaces `bin/python` with an executable `#!/bin/sh`
script that exits 1."

### C1 — `--get`, `--list` and `--replace-all` are deprecated modes; keep them
Severity: C
Location: design.md § The header; § C2 `read_record`, `write_record`; § C3 step 2
Git 2.46 deprecated the operation-mode options in favour of `git config get|set|list`
(https://github.com/git/git/blob/master/Documentation/RelNotes/2.46.0.adoc; https://git-scm.com/docs/git-config
"DEPRECATED MODES"), and `Documentation/BreakingChanges.adoc` schedules no removal. The subcommands do not exist
before 2.46 and requirements § Out of scope sets no Git version, so the legacy forms are the supported choice.
Proposed-edit: none.

### C2 — Residual: the Python install manager's `python` lies under `WindowsApps`
Severity: C
Location: design.md § Residuals (requirements Glossary "Working candidate", AC-1.2)
https://docs.python.org/3/using/windows.html names the Python install manager as the CPython team's way to install
Python on Windows; its `python` is an app execution alias under `%LocalAppData%\Microsoft\WindowsApps`, which
`hooklib.is_store_alias` (`STORE_ALIAS_MARK in path`) judges to be the Store alias. On a host with no other Python,
AC-1.2 passes over a working Python and `install` refuses (AC-3.1). The criteria are frozen, so this is a residual.
Proposed-edit: add to § Residuals "A host whose only Python is the Python install manager has no working candidate:
its `python` is an app execution alias under `WindowsApps` (docs.python.org using/windows), which AC-1.2 passes over.
Findings-ledger row."

### D1 — The header's string is described with one quote too many
Severity: D
Location: design.md § The header, "Python." bullet
`ast` reads line two as the text `':; c=...$@" # `, which ends in a space; the closing `'''` is the line's last three
characters. Proposed-edit: "The line is one string statement: `'''`, then the text `':; c=...$@" # `, which ends in a
space, then `'''`."

No finding on: the header under sh and Python (run here: arguments with spaces and standard input reached the
program, line two is `__doc__`, the template has no `from __future__`); `--get` exit 1 when unset and the last of
several values; `--list -z` as `key LF value NUL` / `key NUL` with no include read under `--local` (run on a scratch
repository); the Windows venv redirector copy (CPython `PC/launcher.c` `PYTHON_EXECUTABLE`, `PC/venvlauncher.c`
`EXENAME`, both compile-time); `python3` finding `python3.exe` under MSYS2
(https://cygwin.com/cygwin-ug-net/using-specialnames.html); `-I` (https://docs.python.org/3/using/cmdline.html#cmdoption-I).

Verdict: NOT-READY (1 A, 2 B)
