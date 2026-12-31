# Design — issue #179: run git hooks from outside the tree and chain to the target's own

Type: FEATURE. Tier: M. Scope: `requirements.md` (AC-1.1 to AC-7.5, UB-1 to UB-8), frozen. Binding decisions: DL-001 to
DL-018.

E2E: `test/e2e_installer/e2e_no_commit_git_hooks.py`, run by the `installer-e2e` job of `.github/workflows/ci.yml` on
`ubuntu-latest` and `windows-latest`.

## Overview

| Piece | File | Change |
|---|---|---|
| Hook program | `templates/githooks/pre-commit`, `templates/githooks/pre-push` (byte-identical) | a no-commit branch: the chain, the mirror names, and the full checks at the push |
| Setup step | `src/payload/scripts/setup_hooks.py` | `--hook-source`; the no-commit placement, mirror copies, chain record and absolute value; the no-commit session-start repair |
| Session-start gate | `src/hooks/gate_git_hooks.py` | docstring and the wording of `INTERPRETER_LINE` |
| TDD gate | `src/hooks/gate_tdd.py` | the text of the `core.hooksPath` refusal |
| Setup prompt | `prompts/setup-claude.txt` | Rule 8's rows; one clause of Part 12.1 |

What a no-commit clone holds in its git common directory, which every worktree shares:

| Path | Written by | Read by |
|---|---|---|
| `framework-install-mode.json` | `install_mode.py set` (unchanged) | setup step, hook program |
| `framework-hooks/pre-commit`, `framework-hooks/pre-push`, the mirror copies | setup step; the repair adds mirror copies | git, through the local `core.hooksPath` |
| `framework-hooks-chain.json` | setup step, session-start repair | hook program, setup step |
| `config` (local `core.hooksPath`) | setup step, session-start repair | git, setup step |
| `hooks/` | the target (git's default directory) | hook program, when no value is recorded |

## Design

### C1 — The hook program: the mode, the names and the records (DL-004, DL-012)

`GitHook.run` works in this order:

1. `read_input()`.
2. `common = git_path(flag="--git-common-dir")`.
3. When `no_commit_install(common=common)` is true, it returns `self.no_commit(common=common)` (C3).
4. Otherwise it returns `self.check(common=common, root=framework_root(common=common))`, today's path (UB-1).

`main` hands the hook class its `program` path and its arguments (`sys.argv[1:]`), which it keeps as `program` and
`arguments`. `PrePushHook.read_input` still reads standard input to its end, and now keeps the bytes as `pushed`
(AC-2.2). The committed branch does not use them. The program stays Python 3.9 and standard library only (#209 AC-3.1).

**The names.** `HOOKS` maps `pre-commit` to `PreCommitHook`, `pre-push` to `PrePushHook`, and every other name of
`GITHOOKS_NAMES` to `ChainHook`. `GITHOOKS_NAMES` is the githooks names (git-scm githooks, HOOKS), a copy of
`setup_hooks.GITHOOKS_NAMES`. `ChainHook.no_commit` returns `self.chain(common=common, data=None)` (AC-2.8). Its `check`
raises today's `HookNameError`, so in a committed install the program still runs as `pre-commit` or `pre-push` only
(UB-1). A name outside `HOOKS` raises `HookNameError`, as today.

**The install-mode record.** The program carries copies of `install_mode`'s `RECORD_FILENAME`, `FIELD_MODE`,
`MODE_NO_COMMIT` and `MODES`, which a test holds equal (DL-004). With no record, the install is not no-commit.
Otherwise the record is read as `install_mode._recorded_mode` reads it: UTF-8 JSON holding one object whose `mode` is
one of `MODES`. Anything else raises `ModeRecordError`, which prints
`ERROR: <record> is not a readable install-mode record: <problem>` and exits 1 (AC-2.6).

**The chain record.** The program carries copies of `setup_hooks`' `CHAIN_RECORD_FILENAME`
(`framework-hooks-chain.json`), `FIELD_SCOPE`, `FIELD_VALUE` and `FRAMEWORK_HOOKS_DIR_NAME` (`framework-hooks`), which
a test holds equal. The grammar is UTF-8 JSON holding one object whose `scope` and `value` members are each a string or
null. With no record, or with a null `value`, no value is recorded. Anything else raises `ChainRecordError`, which
prints `ERROR: <record> is not a readable hook chain record: <problem>` and exits 1 (AC-2.6). The program reads
`value` only; `scope` is there for people.

The new errors under `GitHookError` are `ModeRecordError`, `ChainRecordError`, `InterpreterNotFoundError`,
`MissingChecksError` and `ChecksBlockedError`. The module docstring's first sentence names the framework hook
directory beside `.githooks`, and it gains a paragraph, "THE NO-COMMIT MODE", that names the branch, the two records,
the chain and the mirror names.

### C2 — The chained hook (DL-005, DL-017)

`GitHook.chain(*, common, data)` returns the chained hook's exit status, or 0 when nothing is chained.

1. **The chained directory.** `chained_directory(*, top, common, value)` gives it: `common / "hooks"` when `value` is
   None, else `value`, joined to `top` when it is relative. For an empty `value` it returns None, so nothing is
   chained and no mirror name is found. This deviates from git, which would look for `/<name>` (DL-017). The hook
   passes `top=Path.cwd()`: git has already set the working directory to the one it runs the hook in, the root of the
   work tree or `$GIT_DIR` for the hooks of a received push (git-scm githooks, DESCRIPTION), and git takes a relative
   value from there (git-scm git-config, `core.hooksPath`). The recorded value is the one `--type=path` listed, so git
   has already expanded a leading `~`. `hooks` is one of the paths git keeps in the common directory (DL-003, `path.c`
   `common_list`), so a linked worktree's default is the same directory.
2. **Present and runnable.** `hook = <directory>/<this hook's name>`. When it is not a file, nothing is chained. Where
   `os.name != "nt"`, the same holds when `os.access(path=hook, mode=os.X_OK)` is False (git-scm githooks: "Hooks that
   don't have the executable bit set are ignored"). A value such as `/dev/null`, which disables every hook (git-scm
   git-config), names no file there, so it chains nothing.
3. **No recursion.** A chained hook for which `hook.samefile(other_path=self.program)` is true chains nothing
   (AC-2.4). Every copy of the program reads the one chain record, so a chain through another copy stops at that copy;
   a chained directory that is the framework hook directory is the first case.
4. **The argument list.** `chained_argv(*, hook, arguments, windows)` builds it. `windows` defaults to
   `os.name == "nt"`, so the rows for each branch run on every OS.
   - Not Windows: `[str(hook), *arguments]`. The kernel reads the `#!` line.
   - Windows, with a first line that starts with `#!`: `first_line(*, hook)` reads at most `MAX_PATH - 1` bytes, as
     `parse_interpreter` reads (git-for-windows `compat/mingw.c`), and decodes them as UTF-8 with `errors="replace"`.
     With no `\r` or `\n` within them there is no name. Otherwise the name is the text of the line after its last `/`
     (else its last `\`), cut at the first space; a line with neither gives no name. Where the name is `env`, it
     becomes the word after `env` on the line. `path_lookup(*, name, search_path)` finds it as Git for Windows
     `path_lookup(interpr, 1)` does (`compat/mingw.c` `path_lookup`, `lookup_prog`): over the entries of
     `search_path` (`PATH`, split on `os.pathsep`) in order, skipping an entry that is not absolute, the first
     `<entry>/<name>.exe` that is a file, or `<entry>/<name>` where the name ends in `.exe`, compared without case. The
     working directory is never searched, so `shutil.which`, which on Windows searches it first, is not used
     (docs.python.org `shutil.which`). `lookup`, a module-level seam, is bound to `path_lookup`;
     `first_line` is looked up at call time too, so a row replaces it. When the interpreter is found, the list is
     `[found, hook.as_posix(), *arguments]`: the `/`-separated path git passes (git `hook.c` `find_hook`), which a
     husky stub splits on `/`. When it is not found, `InterpreterNotFoundError` prints
     `ERROR: <hook> names the interpreter <name> on its first line, which is not on PATH` and exits 1 (AC-2.5).
     Where `found` is git's MSYS2 shell, a path whose last parts are `usr`, `bin` and `sh.exe`, each after a separator
     and compared without case (`compat/mingw.c` `is_msys2_sh`), the hook is started with the command line that git's
     `quote_arg_msys2` builds from every element of the list, `found` included: one holding whitespace, `\`, `"`, `{`,
     `'`, `?`, `*` or `~` goes in `"`, with a `\` before each `\` and `"`; an empty one is `""`; any other is left as
     it is. Every other Windows start keeps the list, whose MS C runtime quoting (docs.python.org `subprocess`) matches
     git's `quote_arg_msvc` (review/best-practice/verify-01.md#B1).
   - Windows, with any other first line, or no name: `[str(hook), *arguments]`, started with `executable=hook` so that
     CreateProcess runs the file as named.
5. **The start.** `run_child` gains the keywords `executable`, `data` and `retry_argv`. With `data` (pre-push), the
   bytes go to the chained hook's standard input through `subprocess.run(input=...)`. Without it, standard input is
   inherited. `chain` starts no shell and passes no `env` or `cwd`, so the environment git set (`GIT_INDEX_FILE` and
   the rest) and the working directory pass through (AC-2.1). Where `os.name != "nt"`, `chain` passes
   `retry_argv=["/bin/sh", str(hook), *arguments]`: a start that raises an `OSError` whose `errno` is `errno.ENOEXEC`
   starts `retry_argv` instead, with the same `data`, as git's `start_command` retries through `SHELL_PATH` (git
   `run-command.c` `prepare_cmd`, `start_command`; AC-2.7). Any other `OSError` raises today's `ChildStartError`. The
   status is `run_child`'s, and a non-zero status ends the hook with that status (AC-2.3).

### C3 — The no-commit stages (DL-006, DL-002, DL-008, DL-013)

**pre-commit and the mirror names (AC-3.1, AC-3.2, AC-2.8).** `PreCommitHook.no_commit` and `ChainHook.no_commit`
return `self.chain(common=common, data=None)`. They resolve no framework root, look for no tool, read no
`.pre-commit-config.yaml` and no `.secrets.baseline`, and print nothing of their own.

**pre-push (AC-4.1 to AC-4.5).** `PrePushHook.no_commit` works in this order:

1. `status = self.chain(common=common, data=self.pushed)`. A non-zero status is returned at once.
2. `root = framework_root(common=common)` (UB-4).
3. `python = find_tool(root=root, program="python")`. When it is None, today's `MissingToolError` is raised with
   `MESSAGE_NO_PYTHON` and `MESSAGE_NO_COMMIT_VENV_REMEDY`: `Create the venv: python -m venv venv, then <venv python> -m
   pip install ruff mypy "bandit[toml]" detect-secrets pytest pytest-xdist (prompts/setup-claude.txt Rule 8, Part 4)`
   (AC-4.4).
4. `checks = root / "scripts" / "run_checks.py"` and `runner = root / RUNNER_RELATIVE`. The first that is not a file
   raises `MissingChecksError` naming it (AC-4.4).
5. It prints `LINE_FULL_CHECKS`, then runs `run_child(argv=(str(python), str(checks), "--group", "lint", "--group",
   "types", "--group", "security"))` and then `run_child(argv=(str(python), str(runner)))`, both always, from the
   inherited working directory, which is the work tree's top (AC-4.1). Both get this program's environment less
   `GIT_LOCAL_ENV` and the `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` pairs: copies of `setup_hooks.GIT_LOCAL_ENV`
   and `GIT_CONFIG_PAIR_PREFIXES`, which a test holds equal, as the template imports nothing from the framework. A git
   call of the checks in another repository then finds that repository, as it does from the main checkout (git-scm
   githooks; AC-6.1; review/devops/verify-01.md#B1). The chained hook keeps the inherited environment (AC-2.1).
   `run_tests.py` with no argument runs its bounded workers in one host-wide suite slot (`run_tests.py` module
   docstring, `suite_semaphore.py`); the push runs neither `--workers auto` nor the `tests` group (DL-013).
6. A non-zero status of either raises `ChecksBlockedError`, and the hook exits 1 (AC-4.2). Two statuses 0 print
   `LINE_CHECKS_PASSED` and return 0 (AC-4.3).

It reads no `ci-outage-mode` marker and runs no `pre-commit` stage (AC-4.5, DL-008). With no framework
`.pre-commit-config.yaml`, `memory-reconcile` does not run. The secret scan runs in the `security` group:
`NoCommitCommands.detect_secrets` scans the tracked files of the checked-out work tree against a copy of the target's
baseline, and passes with a note where the target configures no scan (DL-006, AC-3.3).

| Line | Stream |
|---|---|
| `LINE_FULL_CHECKS`: `pre-push: running the full checks locally (scripts/run_checks.py --group lint --group types --group security, then scripts/run_tests.py): stage 1, until the companion CI of #175 runs them` | standard output |
| `LINE_CHECKS_PASSED`: `pre-push: the full checks passed (a local run: stage 1, until the companion CI of #175).` | standard output |
| `ChecksBlockedError`: an empty line, `pre-push: BLOCKED — the full checks did not pass.`, then `          This verdict is a local run (stage 1, until the companion CI of #175). Fix every failure it lists, then push once.` | standard error |
| `MissingChecksError`: `ERROR: <path> is not a file, so the full checks cannot run.` | standard error |
| the record and interpreter errors of C1 and C2 | standard error |

### C4 — The setup step: `--hook-source` (DL-003, DL-009, DL-012, DL-014, DL-016)

The new constants are `FRAMEWORK_HOOKS_DIR_NAME`, `CHAIN_RECORD_FILENAME`, `FIELD_SCOPE`, `FIELD_VALUE`,
`HOOK_NAMES = ("pre-commit", "pre-push")`, `GITHOOKS_NAMES` (git-scm githooks, HOOKS) and
`OPTION_HOOK_SOURCE = "--hook-source"`. The new errors under `SetupHooksError` are `NoHookSourceError` (no option, or a
source file that is missing), `NoFrameworkHooksError` (C5), and `WorktreeValueError` (the effective value before any
write has the `worktree` scope, AC-1.8, AC-5.5), which keeps the base `stderr_line`: its message alone.

Three functions are generalised for both modes:

- `resolves(*, top, value, hooks)` takes the directory to compare with. The committed callers pass `top / ".githooks"`,
  so their comparison is today's (UB-2).
- `write_local(*, git, value)` runs `git config --local core.hooksPath <value>`. Its step name, and so the message of
  `GitWriteError`, names the value.
- `NotEffectiveError.stderr_line` ends with `, which outranks the local <value written>`.

Three are new, shared by `enable` and the repair:

- `read_chain(*, common)` reads the chain record by C1's grammar; a record that does not match raises
  `SetupHooksError` naming it.
- `chained_directory(*, top, common, value)` is C2 step 1's rule, in its own copy, held to the same answers by
  `test_both_chained_directory_rules_agree` (AC-2.1).
- `mirror_names(*, chained, hooks)` gives the `GITHOOKS_NAMES` outside `HOOK_NAMES` that `chained` holds as a file,
  and with `hooks` given, only those that `hooks` does not hold. Its callers join a relative value to the work tree's
  top (`top=root`), also for a received push's hooks (§ Residuals).

`enable(*, root, git, hook_source=None)` works in this order:

1. It reads the common directory, as today.
2. In a no-commit install with `hook_source` None, it returns `EnableResult(skipped=True)` and writes nothing. This is
   the installer's in-process call (UB-3).
3. In a no-commit install with a source, it runs
   `_enable_no_commit(root=root, common=common, git=git, source=hook_source)`:
   1. When `DIR/pre-commit` or `DIR/pre-push` is not a file, it raises `NoHookSourceError` naming that path (AC-1.7).
   2. It reads `before = effective(git=git)`. When `before.scope` is `worktree`, it raises `WorktreeValueError` with
      `core.hooksPath is <value> from the worktree scope, which outranks any local value` (AC-1.8, DL-014).
   3. It creates `hooks = common / "framework-hooks"`, then tests whether `before` resolves to it, so a value naming
      a deleted `hooks` still resolves to it (AC-1.5; DL-022; review/adversarial-verifier/verify-iteration-01.md#V1).
      The chained directory is `chained_directory(top=root, common=common, value=...)`, given `before`'s value when
      it does not resolve, else `read_chain`'s value.
   4. It copies both files into `hooks` and `DIR/pre-commit` under each of `mirror_names(chained=<that directory>)`
      with `shutil.copyfile`, replacing what is there. Where `os.name != "nt"`, it calls
      `_add_execute_bits(hooks=hooks)` (AC-1.1, AC-1.9). A directory or copy that fails raises `SetupHooksError`
      naming the path and `_reason(error=error)`, as `_add_execute_bits` does.
   5. When `before` does not resolve to `hooks`, it calls `write_chain(common=common, replaced=before)` (AC-1.2).
      Otherwise the record stays as it is (AC-1.5).
   6. It calls `write_local(git=git, value=hooks.as_posix())`. `hooks` is absolute, because `common_dir` resolves it.
      It then reads the value back. A value that does not resolve to `hooks` raises `NotEffectiveError` (AC-1.3,
      AC-1.4).
   7. It returns `EnableResult(skipped=False, replaced=<before, when it did not resolve>, directory=hooks,
      mirrored=<the mirror names>)`.

   It never calls `_hooks_directory` or `baseline_missing`, and it writes only in `common` (AC-1.6). Because of this
   order, a refused value leaves nothing written, git never names a directory that lacks a hook, and git never names
   the new directory before the record of what it replaced exists.
4. Otherwise it runs today's steps (UB-2) and does not read `hook_source`.

`write_chain(*, common, replaced)` writes one JSON object, `{"scope": <scope or null>, "value": <value or null>}`, with
indent 2 and a line feed, as `install_mode` writes its record. It writes as `framework_settings.write_atomically`
writes, in its own copy: a `tempfile.mkstemp` file in `common`, removed when the write or the move fails, moved into
place with `os.replace`, which is retried on `PermissionError` as `framework_settings._replace` retries it. An `OSError`
of the write or the move raises `SetupHooksError` naming the record, so the command line writes the reason on standard
error and `--session-start` prints `SESSION_FAILED` (AC-5.3). `EnableResult` gains `directory: Optional[Path] = None`
and `mirrored: Tuple[str, ...] = ()`.

**The command line.** `--hook-source DIR` (`type=Path`, resolved against the working directory) is passed to `enable`.
A `skipped` result means a no-commit install without the option: it writes `MESSAGE_NO_SOURCE` on standard error and
exits 1 (AC-1.7). `LINE_NO_COMMIT` goes. For a result with `directory`, `command_lines` prints one line and no note: a
replaced system value is chained, not overridden.

| Form | Lines |
|---|---|
| command line, no-commit | `core.hooksPath: set the local value to <dir>`, plus `, replacing the <scope> value <value>` when it replaced one, plus `; also chains <names>` when it made mirror copies |
| command line, no-commit, standard error | `this is a no-commit install: run python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`; `<DIR>/pre-commit is not a file`; `core.hooksPath is <value> from the worktree scope, which outranks any local value`; `core.hooksPath is still <value> from the <scope> scope, which outranks the local <dir>`; `git config --local core.hooksPath <dir> failed: <git's error>`; `<path>: <reason>` |

In the module docstring, the first line and `_parser`'s description name `.githooks` or, in a no-commit install, the
framework hook directory. USAGE gains the option and loses "on a no-commit install it writes nothing and says so".
FILES gains `framework-hooks/` and `framework-hooks-chain.json`, and its install-mode entry says that a no-commit
install takes the framework hook directory. EXIT CODES says that `--session-start` exits 3 only outside the top level.

### C5 — The session-start repair and the gate (DL-007, DL-012, DL-014, DL-016)

`session_start(*, cwd, git)` works in this order:

1. With no work tree, or a top level that is not `cwd`, it returns status 3 and prints nothing (UB-8).
2. It reads the mode. A record that is not readable gives status 1 and the failure line (UB-5).
3. In a no-commit install, it runs `_repair_no_commit(root=cwd, common=common, git=git)`:
   1. When `<common>/framework-hooks/pre-commit` or `pre-push` is not a file, it raises `NoFrameworkHooksError` naming
      that path, before any write (AC-5.3).
   2. It reads `before = effective(git=git)`. A `worktree` scope raises `WorktreeValueError` as C4 step 3.2 does, before
      any write (AC-5.5).
   3. It takes the chained directory as C4 step 3.3 does, and copies `framework-hooks/pre-commit` under each of
      `mirror_names(chained=<that directory>, hooks=<common>/framework-hooks)` with `shutil.copyfile`, then
      `shutil.copymode`, which keeps the source's mode (AC-5.6, DL-022).
   4. When `before` resolves to the framework hook directory and no copy was added, it returns None: status 0,
      nothing printed (AC-5.1).
   5. When `before` does not resolve, it calls `write_chain(common=common, replaced=before)`, then `write_local` with
      the absolute directory, then reads the value back (AC-5.2).
   6. It returns the repaired line.

   Each failure, an `OSError` mapped to `SetupHooksError` included, prints the failure line, `SESSION_FAILED` (AC-5.3).
4. Otherwise it runs today's `_repair` (UB-2).

As today, it changes no executable bit of an existing file and prints no note.

| `--session-start`, no-commit | Line |
|---|---|
| repaired | `GIT HOOKS: set the local core.hooksPath to <dir>, replacing the <scope> value <value>`, or `GIT HOOKS: set the local core.hooksPath to <dir>; no value was set`, plus `; also chains <names>` when it added mirror copies; with only copies added, `GIT HOOKS: <dir> also chains <names>` |
| failure | `GIT HOOKS NOT ENABLED: <reason>. Run: <setup command> --hook-source <staging>/templates/githooks`, the reason one of `<dir>/pre-commit is not a file`, `<path>: <reason>`, git's error, `core.hooksPath is <value> from the worktree scope, which outranks any local value`, `core.hooksPath is still <value> from the <scope> scope` |

**`gate_git_hooks.py`.** The code paths do not change. Its docstring's first sentence names the framework hook
directory of a no-commit install, and it now says that the child's exit 3 means only "not the top level". A no-commit
install now gives status 0 or 1, so the gate passes on the child's line, followed by the interpreter line when
`GIT_HOOK_INTERPRETER` is not usable (AC-5.4). `INTERPRETER_LINE` reads "the git hooks start with" instead of "the
tracked hooks start with", and its pin in `test_gate_git_hooks.py` follows.

### C6 — `gate_tdd.py`

The refusal in `run` becomes: `` spec-tdd-gate: `<bypass>` points git at hooks other than the ones the setup step
installed — every verification this project runs at commit and push time is bypassed by it. Fix the reported issue
instead; the project's hooks are not an obstacle. `` (AC-7.5), the prefix being `HOOK`. In the module docstring, "not
the tracked ones" becomes "not the installed ones". The classification does not change (UB-7).
`python scripts/setup_hooks.py --hook-source ...` holds no git word, and the step's own git calls are its children, not
agent commands (#209 design C4, Q5).

### C7 — The setup prompt

These are the new rows of Rule 8 in `prompts/setup-claude.txt`. Rule 8 keeps its sentence "no Part's own text changes
for it".

| Row (step cell) | Branch cell |
|---|---|
| Part 2.2 items 1, 2, 4 (step cell unchanged) | shipped command: Part 2.3's `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks` places the hooks in `<git common dir>/framework-hooks/`; no `.pre-commit-config.yaml`, `.githooks/` or `.secrets.baseline` is written, and the secret scan of the checked-out tracked files runs at the push, in `scripts/run_checks.py`, where the target has a `.secrets.baseline` |
| Part 2.3: `core.hooksPath` | shipped command: `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`, run from the target root, sets the local `core.hooksPath` to the absolute `<git common dir>/framework-hooks` and records the value it replaced; the framework hooks run that value's hooks (else `.git/hooks`) first, under each name it holds. With the value set, `pre-commit install` refuses ("Cowardly refusing to install hooks with `core.hooksPath` set."), and a value that husky's `prepare` rewrites is replaced and chained at the next session start |
| Part 11 checklist items 3 and 5a's pre-push sentence | shipped command: item 3 checks that `git config --get core.hooksPath` prints the absolute `<git common dir>/framework-hooks`, that a commit runs the target's own pre-commit hook and no framework check, and that a push runs `scripts/run_checks.py` and `scripts/run_tests.py` locally and says the verdict is a local run; item 5a's pre-push sentence is left out, because the push reads no marker |
| Part 11 checklist items 5b, 14 | skipped: #172 |

The closing "lacks capabilities" paragraph does not change, because it names no #179. In Part 12.1, the bullet for
`gate_git_hooks.py` loses "; a no-commit install is skipped", which would be false (AC-7.4).

### Data flow

1. **Setup (Rule 8, Part 2.3).** `install_mode.py set --mode no-commit` (Rule 6). Part 2.2 item 3 copies
   `scripts/setup_hooks.py` untracked. Then `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`
   writes `framework-hooks/` with its mirror copies, the chain record and the local value.
2. **Commit.** Git runs `<common>/framework-hooks/pre-commit`, then any mirrored hook of the commit, such as
   `commit-msg`. The program finds `no-commit`, chains `<chained directory>/<its name>` and exits with that hook's
   status.
3. **Push.** Git runs `framework-hooks/pre-push` with the remote's name and location as arguments and the ref lines on
   standard input (git-scm githooks, pre-push). The program reads the lines and chains `pre-push` with the same
   arguments and bytes. Then it runs the full checks.
4. **Session start.** The gate runs `<framework root>/scripts/setup_hooks.py --session-start`, which adds missing
   mirror copies and records and replaces a value that husky rewrote.

### Patterns followed

- One program that takes its stage from its name, with a template-method `run` that picks the branch (#209 design C1,
  DL-004).
- Copied constants that a test holds equal, as `setup_hooks.py` holds `install_mode`'s and
  `framework_settings.GIT_LOCAL_ENV`.
- Records in the git common directory, which every worktree shares (`install_mode.py` FILES, `ci-outage-mode`).
- Strategy for the git runner, unchanged (`GitRunner`).
- A platform switch passed as a parameter, so that every branch has rows on every OS (`chained_argv`'s `windows`).

### Deviations flagged

1. **The setup step writes in the git common directory**: the hook copies and the chain record, beside `install_mode`'s
   records. It never writes the work tree (AC-1.6).
2. **Behaviour changes on a no-commit install.** The command line without `--hook-source` now exits 1; it exited 0 with
   "left untouched". `--session-start` now exits 0 or 1; it exited 3. The callers are Rule 8, which C7 rewrites, the
   gate, whose handling of 0 and 1 already fits, and `prompts/update.txt` step 3, whose no-commit run is #183's.
3. **More copied constants and one copied rule.** The hook program carries `install_mode`'s record constants,
   `setup_hooks`' chain and environment constants and `GITHOOKS_NAMES`; `setup_hooks` carries the chained-directory
   rule.
4. **The Windows interpreter rule** follows `parse_interpreter` and `path_lookup` with `exe_only`, but resolves the
   word after `env` itself, because Git for Windows runs its own `env.exe` and this program does not, and it skips a
   `PATH` entry that is not absolute.
5. **Every no-commit push runs the full checks locally**: the cost #166 decision 2 accepted for stage 1 (DL-013).
6. **A malformed install-mode record now makes every hook exit 1**, a committed install's too, as `setup_hooks.py` and
   `run_checks.py` already refuse it (UB-1 covers an absent or `committed` record).
7. **Ids whose meaning changed in a revision.** Iteration 01: AC-2.2 (every hook but pre-push passes on its input),
   AC-2.4 (the own-file guard replaces the directory guard), AC-2.5 (the PATH-only lookup and the `/` path), AC-3.2 and
   AC-3.3 ("the hook program itself"), AC-4.2 to AC-4.4 and the glossary's full checks (DL-013), AC-5.1 (no mirror copy
   missing), AC-5.3 (any write), AC-6.1 (the framework root's full checks), UB-1 (an absent or `committed` record); new:
   AC-1.8, AC-1.9, AC-2.7, AC-2.8, AC-5.5, AC-5.6. Iteration 02: AC-1.2 and AC-5.2 (the `worktree` scope excluded).
   Iteration 03: AC-5.6 (its clause on the order before the chain record removed; C5 keeps the order, DL-018); the
   glossary's chained directory (a received push's hooks join a relative value to `$GIT_DIR`).

## Testing Strategy

**Seams.** `test/git_hook_stubs.py` `copy_tools` gives a layout's venv the recording `python` and `pre-commit`, whose
calls `calls.log` records (#209); the no-commit rows copy both, so a stage call would be recorded. The recorder also
writes a `CWD|` line, which `parse_calls` keeps as `RecordedCall.cwd`. `set_statuses` also takes a key
`python <script file name>`, the file name of the call's first argument, whose status the recorder takes before its
program's. A **chained stub** is a hook that a row writes into a chained directory. It starts with
`#!/usr/bin/env python` and is executable where `os.name != "nt"`. It appends its arguments, the top that
`git rev-parse --show-toplevel` prints, its `GIT_INDEX_FILE`, the value of a sentinel variable the row puts in git's
child mapping, and the bytes of its standard input to a log beside itself, then exits with the status in a file the
row writes. **`AnsweringGit`** is a `GitRunner` that passes every call to `LocalGit` and answers the read-back read
with a row's entries. For the pure rows, the template is loaded in process with `importlib.machinery.SourceFileLoader`,
because it has no `.py` suffix. The isolation is #209's: `GIT_CONFIG_SYSTEM`, `GIT_CONFIG_GLOBAL` and
`GIT_CEILING_DIRECTORIES`, set through `pytest.MonkeyPatch`, or in child mappings only. CI runs `test/` on Linux only,
so the e2e is what starts a chained hook through C2's Windows rule on Windows.

| Layer | Module | How |
|---|---|---|
| Hook program | `test/test_git_hooks.py` (changed) | real `git commit` and `git push`, the templates copied into `<common>/framework-hooks` and named by `-c core.hooksPath=`; a no-commit record; chained stubs; `chained_argv`, `path_lookup` and the record readers in process |
| Setup step | `src/payload/test/test_setup_hooks.py` (changed) | real git in `tmp_path`; the command line as a child; `--hook-source` naming this checkout's `templates/githooks`; `enable` and `session_start` in process with `AnsweringGit` |
| Session-start gate | `src/hooks/tests/test_gate_git_hooks.py` (changed) | a temporary project holding the setup step; `which` patched |
| Bypass gate | `src/hooks/tests/test_bypass_spellings.py` (changed) | `classify` and `run` |
| Texts | `test/test_install_mode_texts.py` (changed) | Rule 8's table and Part 12.1 |
| End to end | `test/e2e_installer/e2e_no_commit_git_hooks.py` (new) | below |

**End to end.** The `installer-e2e` job runs `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`.
`test/e2e_installer/pytest.ini` already collects `e2e_*.py`, so the workflow does not change. The module follows
`e2e_git_hooks.py`. It loads `test_framework_update_check_e2e.py` and
`git_hook_stubs.py` by path, builds its world once and lazily, records every step and judges it in the rows. Every
fixture git call carries `UpdateProject.identity` (hooks off) and an empty `core.excludesFile`. Every judged command is
a literal with no `-c` option and no `--no-verify`.

The world:

- **Isolation.** An empty `system.gitconfig`, and a `global.gitconfig` that holds only `init.defaultBranch` and the
  user. Each child gets them in its own mapping, as `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL`.
- **Target.** `target/` is a repository of its own, with a tracked `README.md` and one commit. `.git/hooks/pre-commit`,
  `.git/hooks/commit-msg` and `.git/hooks/pre-push` are `#!/bin/sh` scripts, executable where `os.name != "nt"`. Each
  one appends its name, its arguments, the top that `git rev-parse --show-toplevel` prints, and its standard input to a
  log in the world, outside the target. Each one exits 1 while a fail marker beside the log exists.
- **The no-commit install.** From the target's top, `python <checkout>/src/payload/scripts/install_mode.py set --mode
  no-commit`, then `exclude /venv /scripts/run_checks.py /scripts/run_tests.py /.husky`. `copy_tools` puts the
  recording `python` into `target/venv/`, and `target/scripts/run_checks.py` and `target/scripts/run_tests.py` are
  stand-in files, so the push's full checks are two recorded calls. The e2e proves the hook wiring; the two scripts
  themselves are #180's.
- **A bare `remote.git`**, added as `origin`.

The sequence:

1. Setup: `python <checkout>/src/payload/scripts/setup_hooks.py --hook-source <checkout>/templates/githooks`, from the
   target's top.
2. `git config --get core.hooksPath`, read right before each judged command.
3. `module.py`, holding `import os` and `x=1`, is added; ruff's profile would remove the import and reformat the
   assignment. Then a judged `git commit -m <message>`.
4. With the fail marker present, a judged `git commit --allow-empty -m <message>`. Then the marker is removed.
5. `git worktree add` of a new branch beside the target, then a judged `git commit --allow-empty -m <message>` there.
6. A judged `git push origin main`, from the target.
7. Husky: `.husky/_/pre-commit`, a recording `#!/bin/sh` hook that exits 0, and the fixture's
   `git config --local core.hooksPath .husky/_`. Then `python <checkout>/src/payload/scripts/setup_hooks.py
   --session-start` from the target's top, and a judged `git commit --allow-empty -m <message>`.
8. `git status --porcelain --untracked-files=all`, in the target and in the linked worktree.

The rows:

- `test_setup_sets_the_absolute_value_and_writes_nothing_in_the_tree` (AC-1.3, AC-1.6, AC-1.9). Setup exits 0, and
  its line names `commit-msg`. Every value step 2 reads is `<common>/framework-hooks`, which holds `pre-commit`,
  `pre-push` and `commit-msg`. No `.githooks/`, `.pre-commit-config.yaml` or `.secrets.baseline` exists in either work
  tree, and step 8 prints nothing in either.
- `test_the_commit_runs_the_targets_hooks_and_leaves_the_file_as_written` (AC-2.1, AC-2.8, AC-3.1, AC-3.2). Step 3
  exits 0. The log holds one pre-commit entry with no arguments and the target's top, and one commit-msg entry whose
  one argument is the message file git names. `calls.log` holds no call. The bytes of `module.py` in the work tree and
  in `HEAD` are the bytes written.
- `test_a_failing_target_hook_refuses_the_commit` (AC-2.3). Step 4 exits non-zero, and `HEAD` is unchanged.
- `test_a_linked_worktree_commit_runs_the_same_hooks` (AC-6.1). Step 5 exits 0, and the log holds a pre-commit entry
  with the linked worktree's top.
- `test_the_push_chains_gits_arguments_and_input_and_runs_the_full_checks` (AC-2.1, AC-2.2, AC-4.1, AC-4.3). Step 6
  exits 0. The pre-push entry's arguments are `origin` and the remote's location as git passes it, and its input is
  `refs/heads/main <HEAD> refs/heads/main <zero object name>` and a line feed. `calls.log` holds, from the venv
  `python`, the `<target>/scripts/run_checks.py` call with the three groups and then one `<target>/scripts/run_tests.py`
  call, each with the target's top as its `cwd`. The output holds `LINE_CHECKS_PASSED`, and the remote's `main` is the
  target's `HEAD`.
- `test_a_husky_value_is_replaced_at_session_start_and_chained` (AC-5.2). The repair exits 0 and prints one line that
  names the directory and `local value .husky/_`. Step 7's commit exits 0. `.husky/_/pre-commit`'s log holds its
  entry, and the log of `.git/hooks/pre-commit` gains none.

**Existing tests that change.**

- `test_setup_hooks.py`: `test_a_no_commit_install_is_left_untouched` gives way to the AC-1.7 and AC-5 rows below, and
  `LINE_NO_COMMIT` goes. The rows for `resolves` pass the `.githooks` directory.
- `test_gate_git_hooks.py`: `test_the_gate_leaves_a_no_commit_install_untouched` gives way to the AC-5.4 rows, and the
  `INTERPRETER_LINE` pin reads "the git hooks".
- `test_install_mode_texts.py`: in `DIVERGING_STEPS`, the hook files row and the Part 2.3 row take `SHIPPED_COMMAND` and
  name `--hook-source`. The Part 11 row splits into "items 3, 5a" (`SHIPPED_COMMAND`) and "items 5b, 14" (`SKIPPED`,
  naming #172). `SKIP_ISSUES` drops 179, and the module docstring follows.
- `test_bypass_spellings.py`: `ALLOWED` gains
  `python scripts/setup_hooks.py --hook-source ../staging/templates/githooks`.
- `git_hook_stubs.py`: the `CWD|` line and `RecordedCall.cwd`, which the rows that build `RecordedCall` values pass,
  and the `python <script file name>` status key, which `refuse_unknown_programs` admits when its first word is in
  `TOOL_PROGRAMS`; the module docstring and `RECORDER_TEMPLATE`'s comment name it.

## Correctness Properties

Every entry is an example test unless it says otherwise. "Listing" is
`git config --show-scope --get-all core.hooksPath`. Each no-commit row fails on today's code, which rejects
`--hook-source` and chains nothing.

- **AC-1.1:** `test_no_commit_setup_places_both_hooks`. After the command line with `--hook-source`, both copies hold
  the source's bytes. Where `os.name != "nt"`, their modes carry the execute bits; on Windows, the modes are unchanged.
  A second run over edited copies restores the source's bytes.
- **AC-1.2 (property-based, over the replaced value):** `test_no_commit_setup_records_whatever_value_it_replaces`. For
  drawn foreign values at system or global scope (absolute, relative, `~/` and with spaces: #209's `foreign_cases`),
  the chain record holds the scope the fixture wrote and the value it wrote, a leading `~/` expanded against the
  child mapping's `HOME`. With no value set, it holds null for both. With an empty global value, and a `commit-msg` at
  the work tree's top and in `<common>/hooks`, the command line exits 0, the record holds `global` and the empty
  string, not null, and the framework hook directory holds no `commit-msg`. Examples are bounded.
  `test_a_failed_record_write_leaves_the_value` (AC-1.2, AC-5.2): with a directory at
  `<common>/framework-hooks-chain.json`, the command line, and `--session-start` after a local `.husky/_`, each exit 1
  naming the record, and `<common>/config`'s bytes are unchanged.
- **AC-1.3:** `test_no_commit_setup_writes_the_absolute_value`. `git config --local --get core.hooksPath` is the
  absolute framework hook directory in forward slashes, the listing ends with it, and the one printed line names it and
  the replaced scope and value.
- **AC-1.4:** `test_no_commit_setup_reports_a_value_read_back_that_does_not_resolve`. `enable` with an `AnsweringGit`
  whose read-back lists a `worktree` value elsewhere raises `NotEffectiveError`, whose `stderr_line` holds `is still`,
  that value, `worktree` and `outranks the local <dir>`.
- **AC-1.5:** `test_no_commit_setup_run_again_keeps_the_chain_record`. A second run, after a first one that replaced a
  global value, leaves the record's bytes unchanged.
- **AC-1.6:** `test_no_commit_setup_writes_nothing_in_the_work_tree`. The command line exits 0 and both copies are in
  `<common>/framework-hooks`. The list of files under the work tree and their bytes are equal before and after, and
  `git status --porcelain --untracked-files=all` prints nothing. The e2e repeats this.
- **AC-1.7:** `test_no_commit_setup_without_a_hook_source_names_the_option` and
  `test_a_missing_source_hook_fails_naming_it`. Each exits 1 and names the option or the path on standard error. The
  config bytes, the listing and the list of files in the common directory are unchanged.
- **AC-1.8:** `test_no_commit_setup_refuses_a_worktree_value_before_any_write`. With `extensions.worktreeConfig` set
  and a `--worktree` value, the command line exits 1, and its standard error is the one line
  `core.hooksPath is <value> from the worktree scope, which outranks any local value` (DL-016). `<common>/config`'s
  bytes are unchanged, and neither `framework-hooks` nor the chain record exists.
- **AC-1.9:** `test_no_commit_setup_mirrors_the_chained_hook_names`. With a chained directory holding `commit-msg`,
  `prepare-commit-msg` and a file `h`, the framework hook directory holds the source's `pre-commit` bytes under the two
  hook names, with the execute bits where `os.name != "nt"`, and no `h`; the line names both names.
  `test_a_failed_mirror_copy_writes_no_chain_record`: with a chained `commit-msg` and a directory at
  `<common>/framework-hooks/commit-msg`, the command line exits 1 naming that path, no chain record exists, and
  `<common>/config`'s bytes are unchanged.
- **AC-2.1:** `test_the_chained_directory_follows_the_chain_record`. Its rows are: no record, a null value, an absolute
  value, a `~/` value set before setup, and a relative value read from the main checkout and from a linked worktree.
  In each, the commit exits 0, and its stub log names the directory the row expects, the arguments git gave, the top,
  `GIT_INDEX_FILE` as git set it and the row's sentinel value. One more row starts the `commit-msg` mirror copy
  directly (`World.run_fed`) with `<common>` as its working directory, as git starts a received push's hooks, under a
  record holding the relative value `.husky/_`: the stub at `<common>/.husky/_/commit-msg` logs, and the one at
  `<top>/.husky/_/commit-msg` does not. The e2e repeats the commit rows with `#!/bin/sh` hooks.
  `test_both_chained_directory_rules_agree`: for each of these rows and an empty value, the template's
  `chained_directory` and `setup_hooks.chained_directory` give the same answer.
- **AC-2.2:** `test_no_commit_hooks_pass_their_standard_input_byte_for_byte`. Each hook is started directly
  (`World.run_fed`): pre-push with an input that is larger than a pipe buffer and holds every byte value, pre-commit
  with a named non-empty input. In each, the chained stub's logged bytes equal the input.
- **AC-2.3:** `test_a_failing_chained_hook_fails_the_hook_with_its_status`. For each hook, a stub that exits 3 makes
  the commit or the push exit non-zero. Started directly, the hook exits 3, and the pre-push records no full-checks
  call.
- **AC-2.4:** `test_a_missing_or_ignored_chained_hook_chains_nothing`. Its rows are: no file; a file without the
  execute bit, which chains nothing where `os.name != "nt"` and is chained on Windows; a record that names the
  framework hook directory; a record that names a directory holding another copy of the program; and an empty
  recorded value, with stubs at the work tree's top and in `<common>/hooks`. Each row runs a commit and a push. Each
  exits 0, no stub log is written where nothing is chained, and each push records the two full-checks calls once for
  each copy of the program it ran.
- **AC-2.5:** `test_the_first_line_names_the_interpreter_as_git_for_windows_reads_it` calls `chained_argv(windows=True)`
  with `lookup` patched. Its first lines are `#!/bin/sh`, `#!/bin/sh -e`, `#!/usr/bin/env python`,
  `#!/usr/bin/env bash -x`, `#!C:/Python/python.exe`, `#!C:\Python\python.exe` (the name `python.exe`), a line with a
  CRLF ending, a line with bytes that are not UTF-8, `#!sh` (no name), a `#!` line with no line end within the bytes
  read (no name), and a line with no `#!`. The rows where a name is found run again with `hook` the `PureWindowsPath`
  `C:\t\.git\hooks\pre-commit` and `first_line` patched to return what it returns for the row's file; the list's
  second element is then `C:/t/.git/hooks/pre-commit`. `test_path_lookup_searches_absolute_path_entries_only`: with
  a `search_path` of one absolute and one relative directory, and the working directory a third, an `sh.exe` in the
  absolute entry is found and `python.exe` is found as `<entry>/python.exe`; an `sh.cmd` there, an `sh.exe` in the
  relative entry and one in the working directory are not. `test_an_interpreter_not_on_path_fails_naming_it`:
  `lookup` returning None raises, naming the interpreter and the hook.
- **AC-2.6:** `test_a_malformed_record_fails_the_hook_naming_it`. Its rows are `install_mode`'s malformed records
  (#209's `MALFORMED_RECORDS`), and chain records with a value that is not a string, with an array, and with bytes that
  are not UTF-8. Each commit exits 1, standard error names the record, and no stub log is written.
  `test_the_copied_record_constants_equal_their_sources` reads `install_mode.py`, `setup_hooks.py` and the template
  with `ast`, and holds `setup_hooks.GITHOOKS_NAMES` equal to the keys of the template's `HOOKS` and
  `setup_hooks.HOOK_NAMES` to its `HOOK_PRE_COMMIT` and `HOOK_PRE_PUSH`.
- **AC-2.7:** `test_a_chained_hook_without_a_shebang_runs_through_sh`. Where `os.name != "nt"`, an executable stub of
  shell commands with no `#!` line is chained: the commit exits 0, and the stub's log holds its entry.
- **AC-2.8:** `test_a_mirror_copy_chains_its_own_name_only`. With a framework `commit-msg` copy and a chained
  `commit-msg` stub, the commit exits 0, the stub log holds one entry whose argument is the message file, and
  `calls.log` holds no call. Started directly under a `committed` record, the copy exits 1 naming itself (UB-1).
- **AC-3.1:** In AC-2.1's rows the venv holds both tools; each commit exits 0, and `calls.log` holds no call.
- **AC-3.2:** `test_no_commit_hooks_write_nothing_in_the_work_tree`. After a commit and a push, the stub logged both,
  `calls.log` holds only the two full-checks calls, the work tree's files and bytes are unchanged, and the status
  prints nothing. The e2e repeats this.
- **AC-3.3:** `test_no_commit_hooks_need_no_secrets_baseline`. Its rows have no `.secrets.baseline`, and one whose bytes
  are not JSON. In both, the commit and the push exit 0, the stub logged both, and `calls.log` holds only the two
  full-checks calls.
- **AC-4.1, AC-4.3:** `test_no_commit_pre_push_runs_the_full_checks_as_a_local_run`. After a stub exits 0, `calls.log`
  holds, from the root's venv `python`, `<root>/scripts/run_checks.py --group lint --group types --group security` and
  then `<root>/scripts/run_tests.py` with no argument, each with the top as its `cwd`, and the output holds
  `LINE_FULL_CHECKS` and `LINE_CHECKS_PASSED`. The e2e repeats this.
- **AC-4.2:** `test_red_full_checks_refuse_the_push_as_a_local_run`. Its rows, set through the
  `python <script file name>` status key, are `run_checks.py` red, `run_tests.py` red, and both red. In each, the push
  exits non-zero, `calls.log` holds both calls, standard error holds `BLOCKED`, "local run" and #175, and the remote's
  ref is unchanged.
- **AC-4.4:** `test_a_missing_venv_python_or_check_script_fails_the_push`. Its rows are no venv `python`, no
  `run_checks.py` and no `run_tests.py`. Each exits 1, naming the venv or the path; the first's `pip install` words
  equal those of Rule 8's Part 4 row.
- **AC-4.5:** `test_no_commit_pre_push_reads_no_outage_marker`. With `ci-outage-mode` present, stand-ins for both
  scripts and both tools in the venv, the push exits 0, `calls.log` holds only the two full-checks calls, and the
  output holds neither `LINE_OUTAGE_ACTIVE` nor a line of the marker.
- **AC-5.1:** `test_session_start_is_silent_where_the_framework_hooks_are_enabled`. After setup over a chained
  `commit-msg`, `--session-start` exits 0 and prints nothing, and the bytes of `<common>/config` and of the chain
  record, and the list of files in `framework-hooks`, are unchanged. The same holds from a linked worktree (AC-6.2).
- **AC-5.2:** `test_session_start_replaces_and_records_a_rewritten_value`. Its rows are a local `.husky/_`, a global
  value, and no value set. Each prints the repaired line, naming the replaced scope and value or saying that no value
  was set. The record holds the replaced value, and the listing ends with the directory. The e2e repeats the husky row.
- **AC-5.3:** `test_session_start_reports_missing_framework_hooks`: with one copy deleted, exit 1 and one line naming
  the path and `--hook-source`; the config bytes and the record are unchanged.
  `test_session_start_reports_a_no_commit_write_git_refuses`: with `<common>/config.lock` present, exit 1 and one line
  naming git's error. `test_session_start_reports_a_value_read_back_that_does_not_resolve`: `session_start` with an
  `AnsweringGit` whose read-back lists a `worktree` value elsewhere returns 1 and prints one line holding `is still`,
  that value and `worktree`. AC-1.2's failed record write covers an `OSError`.
- **AC-5.4:** `test_the_gate_passes_on_a_no_commit_repair` and
  `test_the_gate_names_the_interpreter_for_a_no_commit_install`. The gate's output is the child's line, followed by the
  interpreter line where `which` gives None.
- **AC-5.5:** `test_session_start_refuses_a_worktree_value_before_any_write`. After setup, with
  `extensions.worktreeConfig` and a `--worktree` value, exit 1 and one `SESSION_FAILED` line whose reason is AC-1.8's
  line; the config bytes, the record and the list of files in `framework-hooks` are unchanged.
- **AC-5.6:** `test_session_start_adds_missing_mirror_copies`. After setup, a `commit-msg` is added to the chained
  directory. `--session-start` exits 0, its one line names `commit-msg`, and the copy holds the framework `pre-commit`'s
  bytes and, where `os.name != "nt"`, its mode. A second run prints nothing.
- **AC-6.1:** `test_a_linked_worktree_runs_the_same_no_commit_hooks`. A commit and a push from a linked worktree log the
  stub with that worktree's top, and record the two full-checks calls from the main checkout's venv with the linked
  worktree's top as their `cwd`. The e2e repeats the commit.
- **AC-6.2:** `test_no_commit_setup_from_a_linked_worktree_uses_the_same_directory`. Run from a linked worktree, the
  setup step writes the common directory's `framework-hooks`, the record and the shared local value, and a later run
  from the main checkout keeps them.
- **AC-7.1 to AC-7.3:** `test_rule_8_has_a_row_for_each_diverging_step`, with the changed `DIVERGING_STEPS`, and
  `test_every_row_of_rule_8_takes_one_branch`. The Part 2.3 row names `--hook-source`, `absolute`, `framework-hooks`,
  `.git/hooks`, `Cowardly refusing`, `husky` and `session start`. The items 3, 5a row names `core.hooksPath`,
  `framework-hooks`, `own pre-commit hook`, `run_checks.py` and `local run`.
- **AC-7.4:** `test_every_row_of_rule_8_takes_one_branch`, with `SKIP_ISSUES` without 179, and a row asserting that no
  cell of Rule 8 holds `#179`. `test_no_text_says_the_gate_skips_a_no_commit_install`: no sentence of the prompt holds
  both `gate_git_hooks.py` and "no-commit install is skipped".
- **AC-7.5:** `test_the_hooks_path_refusal_names_no_hooks_directory`. The reason `run` gives for
  `git config core.hooksPath x` and for `-c core.hooksPath=x` holds no `.githooks`.
- **UB-1:** the existing rows of `test_git_hooks.py`, run with no record and with a `committed` record, and AC-2.8's
  committed row.
- **UB-2:** the existing command-line and session-start rows of `test_setup_hooks.py`, plus one committed row given
  `--hook-source` naming a path that does not exist, whose writes equal those of a run without it.
- **UB-3:** `test_the_installer_call_skips_a_no_commit_install`. `enable(root, git)` with no source returns `skipped`,
  and the listing, the config bytes and the list of files in the common directory are unchanged.
- **UB-4 (property-based, existing):** `test/test_framework_root_agreement.py`. Plus two no-commit pre-push rows: with a
  root record, the full-checks calls come from the recorded root's venv; with an unusable record, the push exits 1
  naming it.
- **UB-5:** `test_an_unreadable_record_fails_both_forms_and_writes_nothing`, unchanged.
- **UB-6:** the existing rows of `src/payload/test/test_run_checks.py` and `test/test_git_hooks_texts.py`, and the
  unchanged `DIVERGING_STEPS` of `test_install_mode_texts.py`.
- **UB-7:** `test_bypass_spellings.py`: the refused spellings, unchanged, and `ALLOWED` with the `--hook-source`
  command.
- **UB-8:** `test_session_start_does_not_judge_outside_git`,
  `test_session_start_does_not_judge_a_subdirectory_of_a_work_tree`, the gate's `test_the_gate_does_not_judge_*` rows
  and `test_the_selftest_passes_with_the_gate_installed`, all unchanged.

## Security Considerations

- **What is written.** The setup step and the repair write in the clone's git common directory only: the local
  `core.hooksPath`, which is always the absolute framework hook directory; the chain record; and the hook copies.
  Nothing is written at system or global scope, nothing is unset, and nothing is written in the work tree (AC-1.6).
- **The chained hook gains no trust.** It is the hook git would have run without the framework: a value from the
  clone's own configuration scopes, or `.git/hooks`, under a name git itself runs. A value is only joined, resolved and
  compared, and never reaches a shell. A chain through another copy of the program stops at the copy whose chained
  hook is itself (AC-2.4). On Windows, the interpreter is a name looked up in the absolute `PATH` entries only, `.exe`
  only, as `path_lookup` looks it up with `exe_only`; no file of the work tree is searched (AC-2.5). The program
  starts `git` the same way: on Windows every git query of the hook runs the absolute path that `path_lookup` finds
  for `git`, never the bare name, so a `git.exe` at the work tree's top, which CreateProcess would find first
  (Microsoft Learn `NeedCurrentDirectoryForExePathW`), never runs; with none found, the query raises `GitQueryError`
  with `MESSAGE_GIT_NOT_STARTED`. Outside Windows the bare name stays: `subprocess` starts it as `os.execvpe` does,
  over `PATH` only (docs.python.org `subprocess`; review/security/verify-01.md#V-A1).
- **The hook source.** The operator names it: the `templates/githooks` of the release export that Rule 7 pins. Its
  files are copied byte for byte.
- **The full checks** run the target's own configured tools and its suite, which CI would run, from the framework
  root's venv.
- **Secrets.** There is no scan at the commit. At the push, the `security` group scans the checked-out tracked files
  (C3, DL-006). Other pushed commits and refs are not scanned (§ Residuals); the leak guard is #176.
- **Agent bypass.** `gate_tdd` still refuses an agent's `core.hooksPath` writes (UB-7). The repair's writes are its
  own children.
- **No credential and no network.** The e2e passes git's configuration files in child mappings only
  (`no-environment-vars.md`).

## Operability

- **Release.** The change reaches an install through a release that carries it, and Rule 8 runs the export's setup
  step. This repository is a committed install, and its toolchain copies change only when that release is promoted.
- **An existing no-commit clone** has no hooks until the operator, or the next setup, runs Part 2.3's command. Its
  session start reports the missing framework hooks and names that command (AC-5.3).
- **Logs.** The setup step reports through its exit status and its lines, and the repair through the gate's session
  context. The hooks report on their own streams.
- **Rollback.** Revert the PR. The reverted setup step leaves a no-commit install untouched, so the operator cleans
  each clone that is already set up, from the work tree's top (`gate_tdd` refuses an agent's `core.hooksPath` write,
  UB-7). First, delete `<git common dir>/framework-hooks/`: while its copies exist, a session-start repair of the
  unreverted release writes the value back (AC-5.2). Then, where `git config --local --get core.hooksPath` still
  prints the absolute path of `<git common dir>/framework-hooks`, in forward slashes (AC-1.3): when the chain record's
  scope is `local`, run `git config --local core.hooksPath <its value>`; otherwise run
  `git config --local --unset core.hooksPath`. Any other local value is the target's own and stays. Last, delete
  `<git common dir>/framework-hooks-chain.json`. Until the install runs a release without this change, its session
  start prints the `GIT HOOKS NOT ENABLED` line naming `--hook-source`. The line is expected, and running its command
  undoes the rollback.

## Acceptance Criteria Mapping

| ID | Design | Test module |
|---|---|---|
| AC-1.1 to AC-1.9 | C4 | `test_setup_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-2.1 to AC-2.8 | C1, C2, C3 | `test_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-3.1 to AC-3.3 | C3 | `test_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-4.1 to AC-4.5 | C3 | `test_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-5.1 to AC-5.6 | C5 | `test_setup_hooks.py`, `test_gate_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-6.1, AC-6.2 | C2, C4, C5 | `test_git_hooks.py`, `test_setup_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-7.1 to AC-7.4 | C7 | `test_install_mode_texts.py` |
| AC-7.5 | C6 | `test_bypass_spellings.py` |
| UB-1, UB-4 | C1, C3 | `test_git_hooks.py`, `test_framework_root_agreement.py` |
| UB-2, UB-3, UB-5 | C4, C5 | `test_setup_hooks.py` |
| UB-6 | C7 | `test_run_checks.py`, `test_git_hooks_texts.py`, `test_install_mode_texts.py` |
| UB-7 | C6 | `test_bypass_spellings.py` |
| UB-8 | C5 | `test_setup_hooks.py`, `test_gate_git_hooks.py` |

## Residuals

- Findings-ledger rows: a recorded system or global value changed after setup stays chained until setup runs again;
  until the next session start, git runs husky's hooks alone after its rewrite, and no target hook of a new name; a
  chained `<name>.exe` (`hook.c` `find_hook`, `STRIP_EXTENSION`) is not chained; concurrent pushes share the root's
  `reports/` and its baseline copy; a push lasts as long as the full checks and may wait for a suite slot; in a target
  with no collectable test every push is refused, as `run_tests.py` returns pytest's exit 5 ("no-commit checks", #180);
  a received push's hooks chain a relative value from `$GIT_DIR`, but their mirror names are judged from the top.
- A `command`-scope value at setup or repair is recorded, then outranks the local value read back: ledger row, DL-017.
- The push-time secret scan covers the checked-out tracked files; other pushed commits and refs: the leak guard #176.
- Other issues: the no-commit update #183; the companion CI #175; the Kiro setup prompt #194; the per-issue worktree's
  install, and `run_checks.py`'s framework files and reports resolved in a linked worktree with no root record, #178.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, decision 2 of #166, the option chosen:

> Companion CI, local runs in stage 1

2026-12-31, the backlog run that picked #179:

> /auto-work
