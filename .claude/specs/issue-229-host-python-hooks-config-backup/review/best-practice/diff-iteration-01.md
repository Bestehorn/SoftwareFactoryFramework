# Best-practice review — issue 229 implemented diff, iteration 01 (VERIFY, delta)

Sources read 2027-01-02. No documentation MCP server in this session covers git, POSIX `sh` or CPython, so I used the
official documentation and upstream source. Diff: `origin/main...6e6b831`.

### C1 — A symlinked `.git/config` is replaced during the restore, where git would write through the link
Severity: C
Location: src/payload/scripts/setup_hooks.py § `_restore` (the lock path and the `_replace` target)
Defect: `_restore` takes `<common>/config.lock` next to `config` and `os.replace`s it onto `config`. Where `config` is
a symbolic link, this overwrites the link with a regular file, and the link's target keeps the damaged bytes. git
would take the lock on the resolved path and overwrite the target instead.
Material-because: not gating. It needs a `.git/config` that is a symbolic link, which neither git nor the framework
creates, and also a damaging write. The clone's `config` path still reads the restored bytes afterwards, so AC-4.2
holds.
Evidence: git `lockfile.h`: "Usually symbolic links in the destination path are resolved. This means that (1) the
lockfile is created by adding ".lock" to the resolved path, and (2) upon commit, the resolved path is overwritten."
git `config.c` `repo_config_set_multivar_in_file_gently` takes its lock with flags `0`, so without `LOCK_NO_DEREF`.
rename(2) (man7.org): "If newpath refers to a symbolic link, the link will be overwritten." `_copy_aside` reads the
bytes and the `stat()` mode through the link, so the copy and the mode are already the target's.
Proposed-edit: in `_restore`, derive the lock and the rename target from `target = config.resolve()`: use
`lock = target.with_name(f"{target.name}{LOCK_SUFFIX}")` and `_replace(temporary=str(lock), path=target)`, and keep
naming `config` in the messages. The docstring's "as git writes its own config file" then holds for a linked config too.

## No finding on (each checked against the cited source)

- **The header under `sh`.** `''''` and `:` form the one word `:`, a no-op. `$(...)` strips trailing newlines.
  `"${c:-python}"` is one field. `exec` keeps standard input (pre-push's ref lines) and the working directory, and the
  substituted `git config --get` reads no standard input. githooks: "Environment variables, such as `GIT_DIR`,
  `GIT_WORK_TREE`, etc., are exported so that Git commands run by the hook can correctly locate the repository". So
  the header's `git config --local` reads the common directory's config from a linked worktree too. Git for Windows
  `compat/mingw.c` `parse_interpreter` cuts at `strcspn(buf, "\r\n")` and keeps `sh`. That is the same `usr/bin`
  dependency the old `/usr/bin/env` line had, which it reduced to `env`. `git check-attr` shows `eol: lf` for both
  `templates/githooks/pre-commit` and `.githooks/pre-commit`, and a CRLF checkout would leave the `\r` inside the
  comment after `#` anyway. `cmp` shows the two templates are byte-identical.
- **The header under Python.** Line one is a comment and line two a string statement. The template has no
  `from __future__` (its first import follows both string statements), so a second string statement before the
  docstring is legal.
- **The restore lock.** `os.open` uses `O_WRONLY | O_CREAT | O_EXCL`, plus `O_BINARY` through `getattr`, as
  `tempfile._bin_openflags` does, with mode `0o600`. It is then chmodded to `stat.S_IMODE(mode)`, as `config.c` uses
  `st.st_mode & 07777`. POSIX `open`: with `O_CREAT` and `O_EXCL`, a `config.lock` that is a symbolic link fails with
  `EEXIST`. Descriptors are non-inheritable (PEP 446). `_write_all` loops on a short `os.write`. `_drop_lock` closes the
  descriptor before it chmods and removes the file, as Windows requires for a read-only or open file (my design lane's
  iteration-02 C1 is answered).
- **The copy.** `tempfile.mkstemp`: "readable and writable only by the creating user ID", `O_EXCL`, binary on Windows.
  It is fsynced and closed before the write.
- **git config.** `--list -z` prints `key LF value NUL` or `key NUL`. Keys are lowercased, so the case-insensitive
  exclusion of the written key is exact. Includes are off for a specific file such as `--local`. `--get` exits 1 when
  the key is absent and prints the last of several values. `--replace-all` replaces every value. The legacy modes are
  kept on purpose (design iteration-01 C1: `git config get|set` needs 2.46).
- **The probe.** `subprocess.run` is given the absolute path the lookup found, which the subprocess docs recommend
  ("use a fully qualified path for the executable ... `env` cannot override the `PATH`"). It uses an argument list with
  no shell, `stdin=DEVNULL`, captured streams and `timeout`: "the child process will be killed and waited for". `-I`
  is set. `PROBE_SOURCE` exits 1 below 3.9, and on Python 2 it prints `2.7` (judged too old); a Python without `-I`
  exits 2 (judged as exited).
- **The POSIX lookup.** `find_command` checks `is_file` and `os.access(X_OK)` in `PATH` order, as `shutil.which`
  does. It skips relative entries (the design's Security Considerations record how this differs from `sh`).
- **3.9 compatibility.** `os.open`, `os.replace`, `os.access` and `Pattern.fullmatch` accept the keywords used, and
  `os.write` is called positionally. `Path.unlink(missing_ok=True)` needs 3.8. The module defers annotations (`from
  __future__ import annotations`), so `Counter[...]` and `CompletedProcess[bytes]` are never evaluated.
- **The test PATH.** Outside Windows, `python3_only_path` puts the new directory before the git directory, so
  `/usr/bin/python3` and any `/usr/bin/python` on `ubuntu-latest` come second in `PATH` order, and the symlink avoids
  the venv `python3 -> python` link (my design lane's iteration-01 B2 is answered). On Windows it refuses a `usr/bin`
  that holds a `python` or `python3`.

## Residuals

- **C — On Windows, the probe and the header's shell can resolve `python` to different files.** `find_command` under
  the Windows rules looks only for `<entry>/python.exe`. The header's `exec` is done by MSYS2 `sh`, which follows
  Cygwin's rules: "If a shell script `myprog` and a program `myprog.exe` coexist in a directory, the shell script has
  precedence" (cygwin.com using-specialnames). It also finds an extensionless script where no `.exe` exists.
  pyenv-win's `Rehash` (`pyenv-win/libexec/libs/pyenv-lib.vbs` `WriteWinScript`, `WriteLinuxScript`) writes only
  `shims\python.bat` and an extensionless `#!/bin/sh` `shims\python`, never a `python.exe`. So on a host whose only
  Python is pyenv-win's, the setup step judges `python` and `python3` not found, or the Store alias, and `install`
  refuses (AC-3.1). This happens even though the header's shell resolves `python` to the shim. Closing the gap would
  mean probing through `sh` the way the header starts the command, which is a new mechanism, so it is outside this
  change's frozen scope. This sits beside the design's Python-install-manager residual; I recommend a findings-ledger
  row.

Verdict: READY
