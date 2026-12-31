# Security review — issue #179, verify 02 (delta 2bcea0b..9f54de8)

V-A1 is closed:
- **The only git start.** `git_path` is the only place the template starts git, and it now gets its list from
  `git_argv`. On Windows that list starts with the `git.exe` that `path_lookup` finds in the absolute `PATH` entries.
  If it finds none, `GitQueryError` is raised and the hook fails closed.
- **No other bare name.** Every other start in the template names an absolute path. That covers the venv tools, the
  chained hook (joined to `Path.cwd()` or to the absolute `common`), the interpreter found for it, and `/bin/sh`,
  which only runs outside Windows. `pre-commit` and `pre-push` are one blob, 99a2b14.
- **The regression row.** `test_a_no_commit_hook_never_starts_a_git_from_the_work_trees_top` drops
  `NoDefaultCurrentDirectoryInExePath` from the children's environment and includes a control start. It is red on
  the unfixed product: in evidence/red/rework-1.txt the stand-in wrote `started` and the hook printed `git rev-parse
  --git-common-dir exited 1`. It is green at 9f54de8: evidence/green/rework-1.txt shows 460 passed and the e2e 6
  passed, on win32.
- **The design.** design.md § Security Considerations "The chained hook gains no trust" states the rule.
- **The ledger.** V-C1 and V-C2 are now rows of docs/findings-ledger.md: "setup git lookup" and "no-commit hook
  source".

### V2-C1 — The MSYS2 branch differs from git's `is_msys2_sh` and from git's first element
Severity: C
Location: templates/githooks/pre-commit § `is_msys2_shell`, `GitHook.chain`; design.md § C2 step 4
Defect: git-for-windows `compat/mingw.c` `mingw_spawnvpe` calls
`mingw_spawnve_fd(iprog, argv, deltaenv, dir, interpr, ...)`, and two things follow from that:
- **Which shell counts as MSYS2.** `is_msys2_sh(iprog)` treats a full path as the MSYS2 shell when it equals
  `path_lookup("sh", 0)`. The `usr`/`bin`/`sh.exe` test applies only to the bare name `sh`. The template instead
  tests for that suffix. So when a `sh.exe` outside a `usr\bin` directory comes first on `PATH`, the template quotes
  the argument list the MS C runtime way, where git uses `quote_arg_msys2`.
- **The first element.** Git starts the command line with `quote_arg(interpr)`, the name on the `#!` line. The
  template starts it with `found`.

This is a fidelity gap for the best-practice lane, not a security weakness:
- **The same file starts.** `executable=argv[0]` is the same absolute `sh.exe` either way, and no shell parses the
  line.
- **The arguments are git's own.** The difference changes only how the shell splits and globs those arguments.
- **The quoting matches git.** The template's quoted set matches git's source: `isspace` (git `GIT_SPACE`: space,
  `\t`, `\n`, `\r`), `\`, `"`, `{`, `'`, `?`, `*` and `~`. So does its escaping: a `\` before each `\` and `"`, and
  `""` for an empty argument.

Proposed-edit: none in this lane. If the best-practice lane takes it, restate design C2 step 4 as "where `found` is
the `sh.exe` that `lookup` finds for `sh`", and start the line with the `#!` name.

The rest of the delta is clean:
- **The MSYS2 command line.** `subprocess.run` gets the string with `shell=False` and `executable` set to the
  absolute `sh.exe`. CreateProcess therefore runs that file without searching and without `cmd.exe`. Every quoted
  argument escapes its `\` and `"`, so no argument can end its quotes early and spill into the next one. The branch
  runs only on Windows. `child_name` names the executable, not the line, so a remote URL in the pre-push arguments
  is never printed.
- **The full checks' environment.** `checks_environment` only removes variables. Without `GIT_DIR`, git discovers
  the repository from the work tree's top. That finds the tree's own `.git`, and discovery applies the
  `safe.directory` check that an explicit `GIT_DIR` skips. The tree's code already runs in the suite by design
  (§ Security Considerations "The full checks"). The chained hook keeps the environment git gave it.
- **Outside Windows.** The bare `git` is looked up over `PATH`, with POSIX's rule that an empty entry means the
  current directory. Git's own `run-command.c` `locate_in_PATH` follows the same rule ("POSIX specifies an empty
  entry as the current directory"), so the hook gives a tree writer no more control there than git does.
- **The test stubs.** They record the names of the `GIT_` variables only, never their values. The marker programs
  write only under the test's temporary paths.

CLEAN
