# Best-practice review — issue #179, verify iteration 03 (delta 9f54de8..cf65a6f)

No documentation MCP server covers git, Git for Windows, Python or Win32. I fetched git-for-windows/git
`compat/mingw.c` on 2026-12-31, both at `main` and at tag `v2.53.0.windows.1`, which is the git on this host. The
other sources are docs.python.org `subprocess` and Microsoft Learn `CreateProcessW`, as verify-02 cited them on the
same date. I read the code from `cf65a6f` with `git show`. Both hook names are byte-identical
(`git diff --no-index`, exit 0). "Measured" means Git 2.53.0.windows.1 and Python 3.14.2 on this host. The measurements
came from a throwaway probe under `tmp/`, which I have deleted.

### D1 — "The one command line git builds" is not git's line in its first word
Severity: D
Location: templates/githooks/pre-commit (both names) § module docstring ("the chained hook is started with the one
command line git builds"); § `GitHook.chain` docstring ("the one command line git builds from the whole list")
Defect: Git builds a different first word for a hook with a `#!` line. At `v2.53.0.windows.1`, `mingw_spawnvpe` calls
`mingw_spawnve_fd(iprog, argv, deltaenv, dir, interpr, ...)`, so the line starts with `quote_arg(prepend_cmd)`, which
is the name on the `#!` line. Measured with `GetCommandLineW`:
- git starts its line with `python "D:/.../pre-commit" origin ...`;
- the program starts its line with `"C:\Program Files\Python314\python.exe" "D:/.../pre-commit" origin ...`.

After the first word, the two lines are identical, character for character. `sys.argv[1:]`, `sys.executable`, bash's
`$0` and `$BASH` are also equal. So nothing observable differs, which matches verify-02 for `sh` and `bash`.
Proposed-edit: in both docstrings, after "the one command line git builds", insert "(its first word the interpreter's
path, where git writes the `#!` line's name)".

## Conforms (delta against the sources)

- **`msvc_quoted` is `quote_arg_msvc`.** I ported the C function literally: both passes, the `\0`-terminated pointer
  walk, and git's `isspace` (`ctype.c` `sane_ctype`: `\t`, `\n` and `\r` are `Z`, the space is `S`, `\v` and `\f`
  are not space, and nothing at or above 0x80 is). I compared the port with `msvc_quoted` on every string of length 0
  to 5 over these characters: `a`, space, `\t`, `\n`, `\r`, `\v`, `\f`, `\`, `"`, `*`, `?`, `{`, `'`, `~`, U+00A0
  and `[`. That is 1,118,481 strings, and none differed. The 16 rows of `MSVC_QUOTED_ROWS` agree with the C too. For
  example, `a\"b` gives `"a\\\"b"`: the run of backslashes is doubled, and one more backslash goes in front of the `"`.
- **`msvc_command_line` is the `mingw_spawnve_fd` join.** That function adds a space only once `args.buf` is non-empty.
  No quoted element is empty, because an empty argument becomes `""`, so "one space between" is exact. I compared 625
  lists against a port of the join, and none differed.
- **The MS C runtime reads the line back.** I passed 4,369 arguments (length 0 to 3, the same characters) to
  `subprocess.run(args=<msvc_command_line line>, executable=<base python>)`, in 15 starts. In every start, the child's
  `sys.argv[1:]` equalled the input.
- **Real git against `GitHook.chain`.** The program file was named `pre-commit`, and the chained hook was
  `<common>/hooks/pre-commit` under `D:/Code Workspace/.../O'Brien-{a,b}/`, a path that holds a space, `'`, `{` and
  `,`. The arguments were `origin`, `x{y,z}`, `it's`, `a b`, `*`, `?`, the empty string, `a"b`, `a\`, `a\"b`, `~`,
  `t<tab>ab` and `a\b`. The results:
  - `#!/bin/bash`: `git hook run pre-commit --` and `chain` both exited 0 and logged the same 13 arguments, the same
    `$0` and `$BASH=/usr/bin/bash`. This is the case that exited 127 in verify-02 B1. In both runs, `~` arrives as
    `/d/Users/bestem`, because `quote_arg_msvc` leaves it unquoted and the MSYS2 runtime expands it. That is parity
    with git.
  - `#!/x/python`: both gave the same `sys.argv[1:]` and the same `sys.executable`. The rest of the line after the
    first word is identical (D1).
- **A str argument with `executable` on Windows.** docs.python.org `subprocess` converts only a sequence by the MS C
  runtime rules. A string is passed as it is, and `executable` "replaces the program to execute", while args "is still
  passed". That is CreateProcessW's `lpApplicationName` plus `lpCommandLine`, which is how git passes `wcmd` (`iprog`)
  and `wargs`. `start_child` passes the str unchanged. I measured above that the line arrives intact.
- **A hook with no interpreter.** Git calls `mingw_spawnve_fd(prog, argv, ..., NULL, ...)` with the same
  `quote_arg_msvc`, unless `is_msys2_sh`. `chain` now gives `msvc_command_line` of `[str(hook), *arguments]` with the
  hook itself as `executable`, so that start follows git's quoting rule too.
- **Design C2 step 4, the MSVC bullets.** They state the C rules correctly:
  - empty, whitespace, `*`, `?`, `{` and `'` force quotes;
  - a `"` gets a `\`;
  - a run of `\` before a `"`, or before the closing quote, is doubled;
  - a `"` or a trailing `\` forces quotes on its own.
- **Verify-02 D1 is fixed.** The `git_argv` docstring, the `GIT_NOT_ON_PATH` comment and the design's Security
  Considerations now say "before `PATH`". That matches the CreateProcessW search order: the current directory is
  second and `PATH` is sixth.
- **`shlex.quote(s=...)`** in test/git_hook_stubs.py is fine. Measured: `inspect.signature(shlex.quote)` is `(s)`, a
  positional-or-keyword parameter, and `shlex.quote(s='a b')` gives `'a b'`.

CLEAN
