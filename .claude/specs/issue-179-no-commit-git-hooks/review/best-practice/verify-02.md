# Best-practice review — issue #179, verify iteration 02 (delta 2bcea0b..9f54de8)

No documentation MCP server covers git, Git for Windows, Python or Win32. The sources are git-for-windows/git `main`
(`compat/mingw.c`, `ctype.c`, `sane-ctype.h`), docs.python.org `subprocess`, Microsoft Learn `CreateProcessW` and
`NeedCurrentDirectoryForExePathW`, and git-scm `githooks`, all fetched 2026-12-31. The code was read from `9f54de8`.
"Measured" means Git 2.53.0.windows.1 and Python 3.14.2 on this host. Each case compared `git hook run pre-commit --
origin x{y,z} it's ~ a\b` with the program's own `chained_argv`, `is_msys2_shell`, `msys2_command_line` and
`run_child`, on the space-free relative hook path `O'Brien/hooks-<case>/pre-commit`.

### B1 — The MSVC claim is false: a `#!/bin/bash` or `#!/usr/bin/env bash` chained hook still gets mangled arguments
Severity: B
Location: design.md § C2 step 4 (the sentence "Every other Windows start keeps the list, whose MS C runtime quoting
... matches git's `quote_arg_msvc`"); templates/githooks/pre-commit (both names) § `GitHook.chain`; test/test_git_hooks.py
§ `test_a_chain_through_the_msys2_shell_starts_it_with_gits_command_line` (`CHAIN_SEAM_CASES`)
Defect: `quote_arg_msvc` quotes an argument that holds whitespace, `*`, `?`, `{` or `'` (`compat/mingw.c`:
`if (isspace(*p) || *p == '*' || *p == '?' || *p == '{' || *p == '\'') force_quotes = 1;`). Python's `list2cmdline`
quotes only an empty argument or one that holds a space or tab. Git starts `usr/bin/bash.exe`, an MSYS2 program, with
the `quote_arg_msvc` line. The program gives it the `list2cmdline` line, which the MSYS2 runtime re-parses.
Material-because: AC-2.1 ("with the arguments git gave it") and AC-2.5 are not met for every MSYS2 interpreter except
`sh.exe`: wrong-behaviour. Measured:
- `#!/bin/bash`: git exited 0 and gave `[O'Brien/hooks-bash/pre-commit][origin][x{y,z}][it's]...`. The program
  exited 127 with `/usr/bin/bash: OBrien/hooks-bash/pre-commit origin x{y,z} its: No such file or directory`.
- `#!/usr/bin/env bash`: the same, exit 127.

So a profile path such as `C:/Users/O'Brien/...` refuses every commit that git would let through, as verify-01 B1
showed for `sh`. This corrects verify-01 B1's Source note, which said the list already matches git for `bash.exe`.
Proposed-edit: in design.md § C2 step 4, replace that sentence with: "Every other Windows start gets the command line
that git's `quote_arg_msvc` builds from every element of the list. An element is put in `"` when it is empty, when it
holds whitespace, `*`, `?`, `{` or `'`, or when it holds a `"` or ends in `\`. Inside it, each `"` gets a `\` in
front, and each run of `\` directly before a `"` or the end is doubled. Any other element is left as it is."
- In the hook program, add `msvc_quoted(*, argument)` and `msvc_command_line(*, argv)` beside the MSYS2 pair. On Windows,
  `chain` passes `run_child` the string of whichever rule applies, with `executable=argv[0]`.
- In `CHAIN_SEAM_CASES`, a case whose interpreter is not the MSYS2 shell expects the MSVC string. Add one row: the
  interpreter is `C:/Program Files/Git/usr/bin/bash.exe`, the hook path is `C:/Users/O'Brien/t/.git/hooks/pre-commit`,
  and the arguments are `x{y,z}` and `it's`. Expected: `"C:/Program Files/Git/usr/bin/bash.exe"
  "C:/Users/O'Brien/t/.git/hooks/pre-commit" "x{y,z}" "it's"`.

Verified: a direct port of `quote_arg_msvc`, given to `subprocess.run` as the string, made both bash hooks log exactly
what git gave them (exit 0). That held with the bare name `bash` and with the full `bash.exe` path as the first word.

### C1 — The MSYS2 rule is keyed on found's `usr/bin` parts, not where git keys it
Severity: C
Location: design.md § C2 step 4 ("a path whose last parts are `usr`, `bin` and `sh.exe` ... `is_msys2_sh`");
templates/githooks/pre-commit § `is_msys2_shell`
Defect: For a full path, which is what git's interpreter start passes (`mingw_spawnvpe` passes `iprog`),
`is_msys2_sh` returns `!fspathcmp(cmd, path_lookup("sh", 0))`. The `usr`/`bin`/`sh.exe` test belongs only to its
bare-`sh` branch. For `#!/usr/bin/env sh`, git starts `env.exe` with `quote_arg_msvc`. Measured: an argument `~`
reached the hook as `/d/Users/bestem` under git and as `~` under the program. With the B1 rules in place, the remaining
differences are `~`, `\` and `"`, which no ref name or `/`-form hook path holds.
Proposed-edit: in design.md § C2 step 4, replace the `is_msys2_sh` clause with: "where the `#!` line's own word is
`sh`, so that git would start the `sh` that `PATH` gives (`compat/mingw.c` `is_msys2_sh`, full-path branch)". Make
`is_msys2_shell` that test.

### D1 — `git_argv` docstring: CreateProcess searches the working directory second, not first
Severity: D
Location: templates/githooks/pre-commit § `git_argv` docstring
Defect: CreateProcessW's search order is "1. The directory from which the application loaded. 2. The current
directory for the parent process. ... 6. The directories that are listed in the PATH environment variable".
Proposed-edit: replace "for a bare name first" with "for a bare name before `PATH`".

## Conforms (delta against the sources)

- **`msys2_quoted`, `msys2_command_line`.** They match `quote_arg_msys2` exactly. The quote set is git's whitespace
  (`sane-ctype.h` `isspace` = `GIT_SPACE`: `\t`, `\n`, `\r`, space in `ctype.c`) plus `\ " { ' ? * ~`. A `\` goes before
  each `\` and `"`, an empty argument is `""`, and the separator is one space, as in `mingw_spawnve_fd`'s join.
  Measured, for `#!/bin/sh`: the program and git logged the same `$0`, the same arguments and the same POSIX mode.
  So starting with `found` rather than git's bare `interpr` as the first word changes nothing observable.
- **A str argument on Windows.** docs.python.org `subprocess` converts only a sequence with the MS C runtime rules. A
  string is the command line, and `executable` "replaces the program to execute ... the original args is still passed".
  That is CreateProcessW's `lpApplicationName` plus `lpCommandLine`. Measured: the string reached `sh.exe` unchanged.
- **`git_argv`.** docs.python.org `subprocess` (Warning): "use a fully qualified path for the executable". On Windows,
  `cwd` and `env` do not change the search. CreateProcessW searches the current directory for a bare name, and
  `NeedCurrentDirectoryForExePathW` says CreateProcess calls it to decide that. An absolute `git.exe` from the absolute
  `PATH` entries avoids the search. The bare name outside Windows follows `os.execvpe`, as git itself does.
- **`checks_environment`.** git-scm `githooks`: a hook calling git elsewhere "should clear these environment
  variables", as in `unset $(git rev-parse --local-env-vars)`. `GIT_LOCAL_ENV` holds all 15 names that command
  printed here, plus `GIT_INTERNAL_SUPER_PREFIX` and `GIT_NAMESPACE`. The `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*`
  pairs go with `GIT_CONFIG_COUNT`, as git-config ENVIRONMENT pairs them. The mapping is a filtered copy of
  `os.environ`, so `SystemRoot` and `SystemDrive` stay, as docs.python.org `subprocess` `env` requires. On Windows,
  `os.environ` keys are upper-case, so a lower-case spelling is dropped too.

NOT-CLEAN (0 A, 1 B)
