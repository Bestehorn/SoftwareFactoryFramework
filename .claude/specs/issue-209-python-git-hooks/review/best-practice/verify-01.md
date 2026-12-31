# Best-practice review — issue 209, VERIFY 01 (implemented diff 678a13c..fee74db, PR 218)

No installed MCP documentation server covers git or CPython. Sources, accessed 2026-12-31: git-scm.com githooks,
git-rev-parse and BreakingChanges; git-for-windows `compat/mingw.c` (raw, branch `main`) `parse_interpreter` and
`mingw_spawnvpe`; docs.python.org/3.9 `subprocess` and `io`. The design-lane sources (iteration 01: git-config FILES,
`--type`, `-z`, `--show-scope`, DEPRECATED MODES; cmdline `-I`) are not derived again. Local reads in the worktree:
`git ls-files -s`, `git hash-object`, `git --version` (2.53.0.windows.1).

## Implemented choices against the documentation

Hook program (`templates/githooks/pre-commit`, `pre-push`):
- Both files hash to the same blob; the first line is `#!/usr/bin/env python`, and LF is pinned by `.gitattributes`
  (`templates/githooks/** text eol=lf`, `.githooks/** text eol=lf`).
- Git for Windows: `parse_interpreter` keeps the name after the last `/` of the `#!` line and strips what follows the
  first space, so `mingw_spawnvpe` looks up `env` and passes the hook path as `argv[0]`, the mechanism iteration 01
  accepted. CI run 52954935867 (`evidence/regress/`) passed `test\e2e_installer\e2e_git_hooks.py` on windows-latest,
  which drives a real `git commit` and `git push` through these hooks.
- POSIX: the layout row `templates/githooks/` → `.githooks/` carries `"executable": true`, and `enable` adds the
  execute bits where `os.name != "nt"`, as the retired `chmod +x` did (githooks: "Hooks that don't have the executable
  bit set are ignored").
- Framework root: a relative `--git-common-dir` or `--show-toplevel` answer is joined to `Path.cwd()`. git-rev-parse:
  "The path shown, when relative, is relative to the current working directory"; githooks: git changes to the root of
  the working tree before a hook and exports `GIT_DIR`, `GIT_WORK_TREE` "so that Git commands run by the hook can
  correctly locate the repository", so the hook's own `git` children rightly keep that environment.
- pre-push: `read_input` reads `sys.stdin.buffer` to its end before anything else (githooks pre-push: one
  `<local-ref> SP <local-object-name> SP <remote-ref> SP <remote-object-name> LF` line per ref on standard input);
  pre-commit reads nothing ("It takes no parameters").
- Exit status: a negative `returncode` becomes 128 + N (subprocess: "A negative value -N indicates that the child was
  terminated by signal N (POSIX only)").
- Streams: `TextIOWrapper.reconfigure` is new in 3.7, "does an implicit stream flush", and with `line_buffering`
  "flush() is implied when a call to write contains a newline". Every `write_line` ends in `\n`, so each message is on
  the inherited descriptor before the next child starts (iteration-01 C2, implemented). The `io.TextIOWrapper` guard
  covers a missing stream.
- Children: argument lists, `shell` never set.

Setup step (`src/payload/scripts/setup_hooks.py`):
- The read `config --type=path -z --show-scope --get-all core.hooksPath` and the write
  `config --local core.hooksPath .githooks`: BreakingChanges lists for Git 3.0 no removal of these legacy modes and no
  change to `core.hooksPath` or to how hooks are found. The 2.46 reason is kept beside `READ_HOOKS_PATH`. The
  `scope NUL value NUL` layout is pinned against real git by `test_effective_returns_the_last_entry_of_the_pinned_layout`
  (DL-013).
- `LocalGit`: `capture_output=True` with `stdin=subprocess.DEVNULL` is allowed (only `stdout` and `stderr` "may not be
  supplied at the same time as capture_output"); on `timeout` "the child process will be killed and waited for", and
  `TimeoutExpired` is caught before `OSError`. Its environment follows `framework_settings.isolated_git_env`.
- Installer: `ProjectGit`'s `ISOLATION_PREFIX` sets only `credential.helper`, `credential.interactive` and
  `core.askPass`, so no `command`-scope `core.hooksPath` enters the listing; `IsolatedGit.run(*, step, arguments, ...)`
  returns the frozen `GitResult`, which satisfies `GitAnswer`.
- `common_dir` joins a relative answer to the directory git ran in (`cwd=root` in both runners).

Gate (`src/hooks/gate_git_hooks.py`):
- Child `[sys.executable, "-I", "-X", "utf8", <script>, "--session-start"]` with `stdin=DEVNULL`, `capture_output`,
  `encoding="utf-8"`, `errors="replace"` and a `timeout`. The timeout reason decodes `error.stderr` as bytes in
  `_as_text` (subprocess: `TimeoutExpired.stderr` "is always bytes when stderr output was captured regardless of the
  text=True setting").
- `lib._git` decodes `--show-toplevel` with `text=True`; the dispatcher runs under `-X utf8`
  (`hooks.INTERPRETER_FLAGS`), so a non-ASCII top level is decoded as UTF-8 and compares correctly.

## Findings

None.

## Residuals

None new. The findings-ledger rows of 2026-12-30/31 (Git 2.54 config hooks, Windows cp1252 pipe encoding, the system
hooks tool override, the Linux-only `test/` job) stay out of scope, and Q001 (the interpreter name) is the operator's.

Counts: A 0, B 0, C 0, D 0.

Verdict: CLEAN
