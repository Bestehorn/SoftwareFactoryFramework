# Best-practice review — issue #179, design iteration 02 (delta 48b6db1..b50df4b)

No documentation MCP server covers git, Git for Windows or Python; the sources are the official pages and repositories,
fetched 2026-12-31. "Measured" means Python 3.14.2 in this host's venv.

## Iteration-01 findings

- **A1: resolved.** The fix is in requirements.md AC-2.5 and design.md § C2 step 4 (`path_lookup`, the `lookup` seam,
  `shutil.which` dropped). git-for-windows `compat/mingw.c` `path_lookup` splits `PATH` on `;` and skips empty entries.
  `lookup_prog` tries `"%.*s\\%s.exe"` first and accepts the bare name only when `isexe`, under `exe_only`. Both
  `mingw_spawnvpe` and `try_shell_exec` call it as `path_lookup(interpr, 1)`. The design is stricter in two places: it
  skips relative entries (§ Deviations 4 records this) and it requires a file where git accepts `_waccess(F_OK)`.
  `first_line` follows `parse_interpreter` exactly: `read(fd, buf, sizeof(buf)-1)` on `buf[MAX_PATH]`, no name without
  `\r`/`\n`, `strrchr` for `/` and then for `\`, and the text cut at the first space. The
  `test_path_lookup_searches_absolute_path_entries_only` row covers the working-directory and `.cmd` cases.
- **B1: resolved.** The fix is in requirements.md § Glossary "Effective `core.hooksPath`" (`--type=path`) and design.md
  § C2 step 1 (the value is used as listed). git-config `--type` says "path: canonicalize by expanding a leading `~` to
  the value of `$HOME` and `~user` to the home directory for the specified user". That is git `path.c`
  `interpolate_path`, the same expansion git applies when it reads `core.hooksPath` (`%(prefix)/` included). A
  `:(optional)` value is "treated as if it does not exist" in both. AC-1.2's property and AC-2.1's `~/` row test it.
- **B2: resolved.** The fix is in requirements.md AC-2.7 and design.md § C2 step 5
  (`retry_argv=["/bin/sh", str(hook), *arguments]` on `errno.ENOEXEC`). git `run-command.c` `prepare_cmd` pushes
  `SHELL_PATH` "so in the event exec fails with ENOEXEC we can attempt to interpret the command with 'sh'", and
  `start_command` calls `execve(argv.v[0], argv.v, ...)` again with the same arguments. git's `Makefile` defaults
  `SHELL_PATH = /bin/sh`. No `OSError` subclass maps `ENOEXEC`. Measured: `OSError(errno.ENOEXEC, ...)` has type
  `OSError` and `.errno == errno.ENOEXEC`, so the design's test matches what `subprocess` raises.
- **B3: resolved.** The fix is in design.md § C2 step 4 (`[found, hook.as_posix(), *arguments]`), and AC-2.5's rows
  assert there is no `\`. `mingw_spawnvpe` sets `argv[0] = prog`, the `/`-separated path git builds (git `hook.c`
  `find_hook`). `PurePath.as_posix` returns the forward-slash form and is not deprecated (docs.python.org pathlib; the
  3.14 deprecation note belongs to `as_uri`).

## New mechanisms

- **PATH-only `.exe` lookup:** as under A1. `os.pathsep` is `';'` on Windows (measured), git's separator. The
  `PureWindowsPath.is_absolute` check the skip relies on is False for `C:x`, `/x`, `.`, `bin` and a quoted entry
  (measured). Git would treat each of those as a relative or invalid directory.
- **`/bin/sh` retry:** as under B2. It runs only where `os.name != "nt"`, which is where git's `start_command` retries.
- **Own-file guard:** `Path.samefile` has `os.path.samefile` semantics (docs.python.org pathlib). It compares the
  device and inode numbers from `os.stat`, and "Windows now uses the same implementation as all other platforms" (3.4).
  On Windows `st_ino` is the file index and `st_dev` the volume serial number. `os.stat` follows symlinks and, on
  Windows, reparse points, so a link to the program is caught. It raises `OSError` when either `stat` fails. § C2 calls
  it only after step 2 has found the hook to be a file, so this conforms.
- **Githooks names:** git-scm githooks HOOKS is the list git documents. `run_child` inherits standard output
  (`templates/githooks/pre-commit` `run_child`), so a mirrored `proc-receive`'s protocol on standard input and output
  passes through. Conforms; see D1.
- **Atomic record write:** this conforms to the documented pattern. The temporary file is a `tempfile.mkstemp` file in
  `common`, on the same filesystem, which `os.replace` needs ("may fail if src and dst are on different filesystems").
  The file is fsynced and closed before the move. `os.replace` is retried on `PermissionError` for Windows
  (`framework_settings._replace`, CPython issue 90161). `install_mode` writes its record through the same
  `framework_settings.write_atomically`, so both records get the same mode.

### D1 — The working-directory reason in C2 step 1 holds for the commit and push-side hooks only
Severity: D
Location: design.md § C2 step 1
Defect: git-scm githooks DESCRIPTION says hooks "triggered during a push (pre-receive, update, post-receive,
post-update, push-to-checkout) ... are always executed in $GIT_DIR", and `GITHOOKS_NAMES` now mirrors those names.
`Path.cwd()` is still the base git uses for a relative value; only the stated reason is too narrow.
Material-because: wording; no criterion changes.
Proposed-edit: replace "git has already set the working directory to the root of the work tree (git-scm githooks,
DESCRIPTION)" with "git has already set the working directory to the one it runs the hook in: the root of the work
tree, or `$GIT_DIR` for the hooks of a received push (git-scm githooks, DESCRIPTION)".

CLEAN
