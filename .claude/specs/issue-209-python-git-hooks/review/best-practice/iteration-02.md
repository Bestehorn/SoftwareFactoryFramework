# Best-practice review — issue 209 design, iteration 02 (delta 4563211..95e4337)

No installed MCP documentation server covers git or CPython. These sources were used instead, all accessed
2026-12-31: git-scm.com `git` (ENVIRONMENT); docs.python.org `pathlib` (General properties, `Path.resolve`) and `io`
(`TextIOWrapper.reconfigure`); and CPython 3.14.2 `Lib/subprocess.py` `_stdin_write`. One local probe was also run,
with git 2.53.0.windows.1 and Python 3.14.2, in a self-deleting directory under the main checkout's `tmp/`.

These fix sites check out:

- `Path` equality folds case on Windows. pathlib, General properties: `PureWindowsPath('foo') ==
  PureWindowsPath('FOO')` is `True`.
- Pointing `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL` at an empty file removes this host's GitDefender system
  value, as git ENVIRONMENT states. In the probe, `--get-all core.hooksPath` exited 1, and `--list` showed only
  `local`.
- `reconfigure(line_buffering=True)` has existed since 3.7, and it implies `flush()` on every write that holds a
  newline (io).
- `framework_settings.GIT_LOCAL_ENV` holds `GIT_CONFIG`, `GIT_CONFIG_COUNT` and `GIT_CONFIG_PARAMETERS`. It does not
  hold `GIT_CEILING_DIRECTORIES` or the two scope variables, so the tests' isolation reaches the calls `LocalGit`
  makes.
- The legacy-forms sentence matches RelNotes 2.46.0, which iteration 01 checked.

### B1 — `GIT_CEILING_DIRECTORIES=tmp_path` does not stop discovery at `tmp_path`, and it hides a repository rooted there
Severity: B
Location: design.md § Testing Strategy, the paragraph after the layer table (the R-B7 fix); § Correctness Properties
UB-11; § C2 "The command line"
Defect: git-scm git, ENVIRONMENT, describes the ceiling as directories git "should not chdir up into" and says it
"will not exclude the current working directory". So from `tmp_path` itself, git still climbs into the parents of
`tmp_path`. From `tmp_path/<sub>`, git never looks at `tmp_path`. The probe confirms both, with `t` a directory inside
the main checkout's work tree:
- With no repository, ceiling `t` and working directory `t`, git exited 0 and printed
  `D:/Code Workspace/CodingProjectSetupPrompt`, the enclosing checkout.
- With a repository at `t`, ceiling `t` and working directory `t/sub`, git exited 128 with `not a git repository`.
- With ceiling `t.parent`, the first case exited 128 and the second printed `t`.

pytest's `tmp_path` lies under the temp directory. In this project, the `.claude/settings.local.json` env block that
`gate_scoped_temp` writes places that directory at `<checkout>/tmp/os-temp`, inside a work tree.
Material-because: UB-11 is not tested, in two ways.
- Its "outside git" row, run from `tmp_path`, reads the enclosing checkout on such a host. `session_start` then finds
  a work tree, so it does not return status 3. This is the host dependence that R-B7 was accepted to remove.
- Its "not the top level" row, run below a repository at `tmp_path` ("real git in `tmp_path`"), gets `not a git
  repository`. The row passes through the None branch, and the new "names a directory other than
  `ctx.project_dir`" branch is never exercised. The command line's "from anywhere in a work tree" fails the same way.

Proposed-edit: replace "and sets `GIT_CEILING_DIRECTORIES` to `tmp_path`" with "and sets `GIT_CEILING_DIRECTORIES`
to `tmp_path.parent`, so git discovers a repository at or below `tmp_path` and never leaves `tmp_path` (git-scm git,
ENVIRONMENT: a ceiling is a directory git does not chdir up into, and the current directory is never excluded)".

### C1 — UB-2's oracle names `BrokenPipeError`, but on Windows the write raises `OSError` EINVAL
Severity: C
Location: design.md § Correctness Properties UB-2
Defect: In the probe, writing 1 MiB to `Popen.stdin` of a child that had exited raised
`OSError [Errno 22] Invalid argument` on Windows. CPython `subprocess.py` `_stdin_write` comments: "bpo-19612,
bpo-30418: On Windows, stdin.write() fails with EINVAL if the child process exited or if the child process is still
running but closed the pipe". An uncaught `OSError` still fails the row, so the oracle holds. Only the name of the
exception is POSIX-only, and a handler written for `BrokenPipeError` alone loses its diagnostic on Windows.
Material-because: clarification; `test_git_hooks.py` runs locally on Windows.
Proposed-edit: replace "A `BrokenPipeError` on that write fails the row" with "An `OSError` on that write fails the
row (`BrokenPipeError` on POSIX, `EINVAL` on Windows, CPython `subprocess` bpo-19612)".

### C2 — C4 step 1 does not say how `--show-toplevel` is compared with `ctx.project_dir`
Severity: C
Location: design.md § C4 `run(ctx)` step 1 (R-C9 fix site)
Defect: On Windows, git prints the top level with forward slashes (probe: `D:/Code Workspace/CodingProjectSetupPrompt`).
`Context.project_dir` is the harness's directory, unresolved (`hooklib.Context._candidates` yields
`Path(env_dir)`). A text comparison of the two never matches on Windows. The gate would then allow every Windows
session and never repair. A comparison of the resolved paths matches, which is how `resolves` already compares
(pathlib, General properties; `Path.resolve`).
Material-because: clarification; "names a directory" reads as directory identity, and the edit removes the text
reading.
Proposed-edit: replace "names a directory other than `ctx.project_dir`" with "names a directory other than
`ctx.project_dir`, compared as `Path(top).resolve() != ctx.project_dir.resolve()`, the way `resolves` compares".

Counts: A 0, B 1, C 2, D 0.

Verdict: NOT-CLEAN (0 A, 1 B)
