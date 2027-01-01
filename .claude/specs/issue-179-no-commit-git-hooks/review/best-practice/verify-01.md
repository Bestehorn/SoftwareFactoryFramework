# Best-practice review — issue #179, verify iteration 01 (f4adca0..2bcea0b)

No documentation MCP server covers git, Git for Windows, Python, husky or pre-commit. The sources are the official
pages and repositories, fetched 2026-12-31. Code was read from `2bcea0b`. "Measured" means Git 2.53.0.windows.1 and
Python 3.14.2 on this host.

### B1 — On Windows, the MSYS2 runtime re-parses the path and arguments of a `#!/bin/sh` chained hook
Severity: B
Location: templates/githooks/pre-commit (both names) § `GitHook.chain`, `start_child`; design.md § C2 step 4 (Windows,
a first line that starts with `#!`) and step 5; requirements.md AC-2.1, AC-2.5
Defect: `start_child` gives `subprocess.run` a list. Python joins the list with `list2cmdline` by the MS C runtime
rules, which quote an element only when it is empty or holds a space or tab. Git for Windows starts its MSYS2 `sh.exe`
through `quote_arg_msys2`, which also quotes `\`, `"`, `{`, `'`, `?`, `*` and `~`. A `#!/bin/sh` chained hook whose
space-free path or argument holds one of these characters therefore receives something other than what git gives it.
Material-because: AC-2.1 ("with the arguments git gave it") and AC-2.5 (the path "as git passes it, and the
arguments") are not met. In a measured case, a space-free hook path that holds `'`, such as a Windows profile
`C:/Users/O'Brien/...`, is not found and `sh` exits 127. Every commit that git would have let through is then refused:
wrong-behaviour.
Proposed-edit: design.md § C2 step 5, append: "On Windows, where the interpreter found is the `sh.exe` that
`lookup(name="sh", ...)` finds in a `usr/bin` directory (Git for Windows `is_msys2_sh`), `chain` also passes `run_child`
`command_line=`, a string built as git's `quote_arg_msys2` builds it, and `start_child` gives that string to
`subprocess.run` as `args`. In the string, every element that is empty or holds whitespace, `\`, `"`, `{`, `'`, `?`,
`*` or `~` is put in `"`, and each `\` and `"` in it gets a `\` in front. The list stays the one that messages name."
In the hook program, implement that as `msys2_command_line(*, argv)` plus the `command_line` keyword. Add one row to
AC-2.5's rows: the interpreter found is `<dir>/usr/bin/sh.exe`, the path is `C:/Users/O'Brien/t/.git/hooks/pre-commit`
and the arguments are `x{y,z}` and `it's`; assert the string.
Source: git-for-windows/git `compat/mingw.c`. `mingw_spawnve_fd` sets
`quote_arg = is_msys2_sh(cmd ? cmd : *argv) ? quote_arg_msys2 : quote_arg_msvc`, and applies it to the interpreter
and to every argument. `quote_arg_msys2` gives the character set above. `is_msys2_sh` accepts only the `sh.exe` that
`path_lookup("sh", 0)` finds, which must sit in `usr/bin`. For `bash.exe`, `env.exe` or any other interpreter, git
also uses MSVC quoting, so the program's list already matches git there. docs.python.org `subprocess`, "Converting
an argument sequence to a string on Windows": the rules of the MS C runtime.
Measured (all on one `#!/bin/sh` hook that prints `$0` and `$@`):
- From Python, `[<Git>/usr/bin/sh.exe, <hook>, "origin", "x{y,z}", "it's"]` gave the hook `[origin] [xy] [xz] [its]`.
- `git hook run pre-commit -- origin x{y,z} it's` on the same hook gave `[origin] [x{y,z}] [it's]`.
- `[sh.exe, "O'Brien/pre-commit", "origin"]` printed `/usr/bin/sh: OBrien/pre-commit origin: No such file or
  directory` and exited 127.
- `[sh.exe, "set{1,2}/pre-commit"]` printed `set1/pre-commit: No such file or directory`.
- `subprocess.list2cmdline` leaves `C:/Users/O'Brien/r/.git/hooks/pre-commit` and `x{y,z}` unquoted.

## Conforms (implementation against the sources the design iterations established)

- **The chained start.**
  - `chained_argv`, `first_line`, `interpreter_name` and `path_lookup` follow git-for-windows `parse_interpreter`
    (re-read today: `read(fd, buf, sizeof(buf)-1)`, the `\r\n` cut, `strrchr` for `/` and then `\`, options stripped at
    the first space). They also follow `lookup_prog` with `exe_only`.
  - Two choices differ from git and are already recorded: the `env` word (design Deviation 4) and `<name>.exe`
    (§ Residuals, `STRIP_EXTENSION`).
- **The POSIX start.** The `/bin/sh` retry fires only on `errno.ENOEXEC` and keeps the same `data`. The `os.X_OK`
  guard, the `samefile` guard and the `128 + signal` status are as iterations 02 and 03 established.
- **Standard input and the environment.** `subprocess.run(input=...)` is given bytes for pre-push only, so standard
  input becomes a pipe that is closed after the write. With `input=None` it is inherited. No `env` or `cwd` is passed,
  so git's environment and working directory are inherited (docs.python.org `subprocess`, `run`, `Popen`).
- **Atomic record write.** `_write_atomically` uses `tempfile.mkstemp(dir=<record's parent>)`, writes in full, fsyncs
  and closes, then calls `os.replace` with the `PermissionError` retry. This is the documented pattern (iteration 02).
  The keyword calls work as written; measured: `os.replace(src, dst, *, ...)` and `shutil.copymode(src, dst, *, ...)`.
- **Config scopes.**
  - The one write is `git config --local core.hooksPath <absolute /-form>`.
  - The read-back uses `--type=path -z --show-scope --get-all`, and its last entry is effective (git-config FILES).
  - A `worktree`-scope value is refused before any write.
  - `--git-common-dir` is joined to the directory git ran in.
- **Third-party hook managers.**
  - Rule 8 in prompts/setup-claude.txt quotes pre-commit's refusal verbatim, as
    `pre_commit/commands/install_uninstall.py` has it: "Cowardly refusing to install hooks with `core.hooksPath` set."
  - The husky v9 stub still finds `h` through the absolute `/`-form `$0` (iteration 01 B3).

NOT-CLEAN (0 A, 1 B)
