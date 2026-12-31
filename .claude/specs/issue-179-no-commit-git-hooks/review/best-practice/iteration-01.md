# Best-practice review — issue #179, design iteration 01 (commit 3e8301c)

No documentation MCP server covers git, Git for Windows, Python, husky or pre-commit; the sources are the official
pages and repositories, fetched 2026-12-31. "Measured" means Git 2.53.0.windows.1 and Python 3.14.2 on this host.

### A1 — The Windows interpreter lookup runs a program from the work tree's top
Severity: A
Location: requirements.md § AC-2.5; design.md § C2 step 4 (Windows, first line `#!`), § Security Considerations "The chained hook gains no trust"
Defect: `shutil.which` on Windows puts the current directory before `PATH` (always on Python 3.9 to 3.11; on 3.12+
whenever `NeedCurrentDirectoryForExePathW` is true, which it is unless `NoDefaultCurrentDirectoryInExePath` is set) and
accepts every `PATHEXT` extension, while Git for Windows `path_lookup(interpr, 1)` walks only the `PATH` entries and,
with `exe_only`, takes only `<name>.exe`; git starts the hook in the work tree's top, so a tracked `sh.exe`, `sh.bat`
or `sh.cmd` there runs on every commit, and "as `path_lookup` looks it up" is false.
Material-because: security — a file the target's history carries runs with the operator's rights at a commit, the
binary-planting class that Git for Windows' own lookup excludes.
Proposed-edit: AC-2.5: replace "The interpreter is found with `shutil.which` and given" with "The interpreter is found
as Git for Windows `path_lookup` finds it with `exe_only`: the first `PATH` entry that holds `<name>.exe` (`<name>`
when it ends `.exe`); the current directory is not searched. It is given". C2 step 4: replace "this program finds it
with `which`, a module-level seam bound to `shutil.which`" with "this program walks `PATH` the same way (`lookup_prog`
with `exe_only`) through the module-level seam `which`; `shutil.which` is not used, because on Windows it searches the
current directory first". Add to AC-2.5's rows: an `sh.exe` and an `sh.bat` in the working directory are not chosen.
Source: docs.python.org/3/library/shutil.html `which` (Windows paragraph, 3.12 change note); docs.python.org/3.9
`which` ("the current directory is always prepended"); git-for-windows/git `compat/mingw.c` `path_lookup`,
`lookup_prog`, `mingw_spawnvpe`; git-scm githooks DESCRIPTION.

### B1 — A `~/` hooks path is chained as a directory under the work tree
Severity: B
Location: requirements.md § Glossary "Chained directory"; design.md § C2 step 1
Defect: `core.hooksPath` is a pathname value, so git expands a leading `~/`, `~user/` or `%(prefix)/` before it looks
for a hook, but the design joins every non-absolute recorded value to `Path.cwd()`: a replaced `~/x` gives
`<top>/~/x/pre-commit`, which is no file, so nothing is chained where git would have run `<HOME>/x/pre-commit`.
Material-because: AC-2.1 (start the hook git would have run) is not met for a tilde value, a form AC-1.2's own property
draws; the target's global hooks stop running without a word.
Proposed-edit: C2 step 1: replace "It is the recorded value, joined to `Path.cwd()` when the value is relative" with
"It is what git makes of the recorded value: the output of `git -c core.hooksPath=<value> rev-parse --git-path hooks`,
which applies git's pathname expansion, joined to `Path.cwd()` when it is relative". Glossary "Chained directory":
replace "joined to the work tree's top when it is relative" with "resolved as git resolves a `core.hooksPath` value:
pathname expansion, then joined to the work tree's top when relative". Add a `~/` row to AC-2.1's test.
Source: git-scm git-config, Values, "pathname"; measured: `git -c core.hooksPath='~/x' rev-parse --git-path
hooks/pre-commit` printed `<HOME>/x/pre-commit`, and `Path("~/x").is_absolute()` is False.

### B2 — On POSIX a chained hook without a `#!` line fails where git runs it
Severity: B
Location: design.md § C2 step 4 (Not Windows) and step 5 ("An `OSError` raises today's `ChildStartError`")
Defect: git starts a hook through `SHELL_PATH` when `execve` fails with `ENOEXEC`, but `subprocess` has no such
fallback, so a chained shell hook with no `#!` line, which git runs today, raises `ChildStartError` and refuses the
commit or push.
Material-because: AC-2.1 is not met for a hook git runs, and Requirement 2's "never silently replaces them" turns into
a refusal: wrong-behaviour.
Proposed-edit: C2 step 4, "Not Windows": append "When the start fails with an `OSError` whose `errno` is `ENOEXEC`, the
hook is started again as `["/bin/sh", str(hook), *arguments]`, as git's `run-command.c` falls back to `SHELL_PATH`."
Add to AC-2.1's test a row, where `os.name != "nt"`, with a chained stub that has no `#!` line.
Source: git/git `run-command.c` `prepare_cmd` ("Add SHELL_PATH so in the event exec fails with ENOEXEC we can attempt
to interpret the command with 'sh'") and `start_command`; python/cpython `Modules/_posixsubprocess.c` `child_exec`
(the `execve` loop has no `ENOEXEC` fallback).

### B3 — On Windows the chained hook's path is `\`-separated, which a `$0`-relative hook cannot split
Severity: B
Location: design.md § C2 step 4 (Windows, with a first line that starts with `#!`)
Defect: `[found, str(hook), *arguments]` passes a `Path` string, `\`-separated on Windows, where git passes the
`/`-separated path it builds; Git's `sh` keeps `$0` verbatim, so husky v9.0's stub `. "${0%/*}/h"` sources
`<hook>/h`, which does not exist, and exits 1.
Material-because: AC-2.1 and AC-5.2's husky case — on Windows a husky 9.0 target has every commit refused after the
repair, and the e2e's husky stub reads no `$0`, so the e2e does not catch it: wrong-behaviour.
Proposed-edit: C2 step 4: replace "`[found, str(hook), *arguments]`" with "`[found, hook.as_posix(), *arguments]`, the
`/`-separated path git passes"; in AC-2.5's rows, assert that the list's second element holds no `\`.
Source: git/git `hook.c` `find_hook` (`repo_git_path_replace(r, &path, "hooks/%s", name)`); typicode/husky v9.0.11
`index.mjs` (hook body `. "\${0%/*}/h"`; main now writes `. "$(dirname "$0")/h"`); measured: `git -c
core.hooksPath=.husky/_ rev-parse --git-path hooks/pre-commit` printed `.husky/_/pre-commit`, and Git's `sh.EXE`,
started from Python with `$0 = C:\a\.husky\_\pre-commit`, ran `. "${0%/*}/h"` as `C:\a\.husky\_\pre-commit/h: No such
file or directory`, exit 1, the next command not reached.

NOT-CLEAN (1 A, 3 B)
