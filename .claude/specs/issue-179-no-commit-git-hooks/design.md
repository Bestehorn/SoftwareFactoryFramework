# Design — issue #179: run git hooks from outside the tree and chain to the target's own

Type: FEATURE. Tier: M. Scope: `requirements.md` (AC-1.1 to AC-7.5, UB-1 to UB-8), frozen. Binding decisions: DL-001 to
DL-009.

E2E: `test/e2e_installer/e2e_no_commit_git_hooks.py`, run by the `installer-e2e` job of `.github/workflows/ci.yml` on
`ubuntu-latest` and `windows-latest`.

## Overview

| Piece | File | Change |
|---|---|---|
| Hook program | `templates/githooks/pre-commit`, `templates/githooks/pre-push` (byte-identical) | a no-commit branch: the chain, and the full checks at the push |
| Setup step | `src/payload/scripts/setup_hooks.py` | `--hook-source`; the no-commit placement, chain record and absolute value; the no-commit session-start repair |
| Session-start gate | `src/hooks/gate_git_hooks.py` | docstring only |
| TDD gate | `src/hooks/gate_tdd.py` | the text of the `core.hooksPath` refusal |
| Setup prompt | `prompts/setup-claude.txt` | Rule 8's rows; one clause of Part 12.1 |

What a no-commit clone holds in its git common directory, which every worktree shares:

| Path | Written by | Read by |
|---|---|---|
| `framework-install-mode.json` | `install_mode.py set` (unchanged) | setup step, hook program |
| `framework-hooks/pre-commit`, `framework-hooks/pre-push` | setup step | git, through the local `core.hooksPath` |
| `framework-hooks-chain.json` | setup step, session-start repair | hook program |
| `config` (local `core.hooksPath`) | setup step, session-start repair | git, setup step |
| `hooks/` | the target (git's default directory) | hook program, when no value is recorded |

## Design

### C1 — The hook program: the mode and the records (DL-004)

`GitHook.run` works in this order:

1. `read_input()`.
2. `common = git_path(flag="--git-common-dir")`.
3. When `no_commit_install(common=common)` is true, it returns `self.no_commit(common=common)` (C3).
4. Otherwise it returns `self.check(common=common, root=framework_root(common=common))`, today's path (UB-1).

`main` hands the hook's arguments (`sys.argv[1:]`) to the hook class, which keeps them as `arguments`.
`PrePushHook.read_input` still reads standard input to its end, and now keeps the bytes as `pushed` (AC-2.2). The
committed branch does not use them. The program stays Python 3.9 and standard library only (#209 AC-3.1).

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
`MissingChecksError` and `ChecksBlockedError`. The module docstring gains a paragraph, "THE NO-COMMIT MODE", that names
the branch, the two records and the chain.

### C2 — The chained hook (DL-005)

`GitHook.chain(*, common, data)` returns the chained hook's exit status, or 0 when nothing is chained.

1. **The chained directory.** It is the recorded value, joined to `Path.cwd()` when the value is relative. Git has
   already set the working directory to the root of the work tree (git-scm githooks, DESCRIPTION), and git takes a
   relative value from there (git-scm git-config, `core.hooksPath`). With no recorded value it is `common / "hooks"`.
   `hooks` is one of the paths git keeps in the common directory (DL-003, `path.c` `common_list`), so a linked
   worktree's default is the same directory.
2. **No recursion.** A chained directory that resolves to `common / "framework-hooks"` chains nothing (AC-2.4).
3. **Present and runnable.** `hook = <directory>/<this hook's name>`. When it is not a file, nothing is chained. Where
   `os.name != "nt"`, the same holds when `os.access(path=hook, mode=os.X_OK)` is False (git-scm githooks: "Hooks that
   don't have the executable bit set are ignored"). A value such as `/dev/null`, which disables every hook (git-scm
   git-config), names no file there, so it chains nothing.
4. **The argument list.** `chained_argv(*, hook, arguments, windows)` builds it. `windows` defaults to
   `os.name == "nt"`, so the rows for each branch run on every OS.
   - Not Windows: `[hook, *arguments]`. The kernel reads the `#!` line.
   - Windows, with a first line that starts with `#!`: the name is the one `parse_interpreter` gives (git-for-windows
     `compat/mingw.c`): the first line up to `\r` or `\n`, the text after its last `/` (else its last `\`), cut at the
     first space. A line with no `/` or `\` gives no name. Where the name is `env`, the name becomes the word after
     `env` on the line. Git for Windows finds the name on PATH with `path_lookup`; this program finds it with `which`,
     a module-level seam bound to `shutil.which`. When it is found, the list is `[found, str(hook), *arguments]`. When
     it is not found, `InterpreterNotFoundError` prints
     `ERROR: <hook> names the interpreter <name> on its first line, which is not on PATH` and exits 1 (AC-2.5).
   - Windows, with any other first line, or no name: `[hook, *arguments]`, started with `executable=hook` so that
     CreateProcess runs the file as named.
5. **The start.** `run_child` gains two keywords, `executable` and `data`. With `data` (pre-push), the bytes go to the
   chained hook's standard input through `subprocess.run(input=...)`. Without it (pre-commit), standard input is
   inherited. There is no shell and no `env` or `cwd` argument, so the environment git set (`GIT_INDEX_FILE` and the
   rest) and the working directory pass through (AC-2.1). An `OSError` raises today's `ChildStartError`. The status is
   `run_child`'s, and a non-zero status ends the hook with that status (AC-2.3).

### C3 — The no-commit stages (DL-006, DL-002, DL-008)

**pre-commit (AC-3.1, AC-3.2).** `PreCommitHook.no_commit` returns `self.chain(common=common, data=None)`. It resolves no
framework root, looks for no tool, reads no `.pre-commit-config.yaml` and no `.secrets.baseline`, and prints nothing of
its own.

**pre-push (AC-4.1 to AC-4.5).** `PrePushHook.no_commit` works in this order:

1. `status = self.chain(common=common, data=self.pushed)`. A non-zero status is returned at once.
2. `root = framework_root(common=common)` (UB-4).
3. `python = find_tool(root=root, program="python")`. When it is None, today's `MissingToolError` is raised with
   `MESSAGE_NO_PYTHON` and the venv remedy (AC-4.4).
4. `checks = root / "scripts" / "run_checks.py"`. When it is not a file, `MissingChecksError` is raised (AC-4.4).
5. It prints `LINE_FULL_CHECKS`, then runs `run_child(argv=(str(python), str(checks)))` from the inherited working
   directory, which is the work tree's top (AC-4.1).
6. A non-zero status raises `ChecksBlockedError`, and the hook exits 1 (AC-4.2). Status 0 prints `LINE_CHECKS_PASSED`
   and returns 0 (AC-4.3).

It reads no `ci-outage-mode` marker and runs no `pre-commit` stage (AC-4.5, DL-008). With no framework
`.pre-commit-config.yaml`, `memory-reconcile` does not run; the ledger and the lessons still roll at write time through
`memory_compile.py`. The secret scan runs inside the full checks. There, `NoCommitCommands.detect_secrets` scans against
a copy of the target's baseline, or passes with a note where the target configures no scan (DL-006, AC-3.3).

| Line | Stream |
|---|---|
| `LINE_FULL_CHECKS`: `pre-push: running the full checks locally (scripts/run_checks.py): stage 1, until the companion CI of #175 runs them` | standard output |
| `LINE_CHECKS_PASSED`: `pre-push: the full checks passed (a local run: stage 1, until the companion CI of #175).` | standard output |
| `ChecksBlockedError`: an empty line, `pre-push: BLOCKED — the full checks did not pass.`, then `          This verdict is a local run (stage 1, until the companion CI of #175). Fix every failure it lists, then push once.` | standard error |
| `MissingChecksError`: `ERROR: <root>/scripts/run_checks.py is not a file, so the full checks cannot run.` | standard error |
| the record and interpreter errors of C1 and C2 | standard error |

### C4 — The setup step: `--hook-source` (DL-003, DL-009)

The new constants are `FRAMEWORK_HOOKS_DIR_NAME`, `CHAIN_RECORD_FILENAME`, `FIELD_SCOPE`, `FIELD_VALUE`,
`HOOK_NAMES = ("pre-commit", "pre-push")` and `OPTION_HOOK_SOURCE = "--hook-source"`. The new errors under
`SetupHooksError` are `NoHookSourceError` (no option, or a source file that is missing) and `NoFrameworkHooksError`
(C5).

Three functions are generalised for both modes:

- `resolves(*, top, value, hooks)` takes the directory to compare with. The committed callers pass `top / ".githooks"`,
  so their comparison is today's (UB-2).
- `write_local(*, git, value)` runs `git config --local core.hooksPath <value>`. Its step name, and so the message of
  `GitWriteError`, names the value.
- `NotEffectiveError.stderr_line` ends with `, which outranks the local <value written>`.

`enable(*, root, git, hook_source=None)` works in this order:

1. It reads the common directory, as today.
2. In a no-commit install with `hook_source` None, it returns `EnableResult(skipped=True)` and writes nothing. This is
   the installer's in-process call (UB-3).
3. In a no-commit install with a source, it runs `_enable_no_commit(root, common, git, source)`:
   1. When `DIR/pre-commit` or `DIR/pre-push` is not a file, it raises `NoHookSourceError` naming that path, before
      any write (AC-1.7).
   2. It creates `hooks = common / "framework-hooks"` and copies both files there with `shutil.copyfile`, replacing
      what is there. Where `os.name != "nt"`, it calls `_add_execute_bits(hooks=hooks)` (AC-1.1). A copy that fails
      raises, naming the path.
   3. It reads `before = effective(git=git)`. When `before` does not resolve to `hooks`, it calls
      `write_chain(common=common, replaced=before)` (AC-1.2). When `before` resolves, the record stays as it is
      (AC-1.5).
   4. It calls `write_local(git=git, value=hooks.as_posix())`. `hooks` is absolute, because `common_dir` resolves it.
      It then reads the value back. A value that does not resolve to `hooks` raises `NotEffectiveError` (AC-1.3,
      AC-1.4).
   5. It returns `EnableResult(skipped=False, replaced=<before, when it did not resolve>, directory=hooks)`.

   It never calls `_hooks_directory` or `baseline_missing`, and it writes only in `common` (AC-1.6). Because of this
   order, git never names a directory that lacks a hook, and never names the new directory before the record of what
   it replaced exists.
4. Otherwise it runs today's steps (UB-2) and does not read `hook_source`.

`write_chain(*, common, replaced)` writes one JSON object, `{"scope": <scope or null>, "value": <value or null>}`, with
indent 2 and a line feed, as `install_mode` writes its record. It writes a temporary file in `common` and moves it into
place with `os.replace` (docs.python.org, `os.replace`). `EnableResult` gains `directory: Optional[Path] = None`.

**The command line.** `--hook-source DIR` (`type=Path`, resolved against the working directory) is passed to `enable`.
A `skipped` result means a no-commit install without the option: it writes `MESSAGE_NO_SOURCE` on standard error and
exits 1 (AC-1.7). `LINE_NO_COMMIT` goes. For a result with `directory`, `command_lines` prints one line and no note: a
replaced system value is chained, not overridden.

| Form | Lines |
|---|---|
| command line, no-commit | `core.hooksPath: set the local value to <dir>`, plus `, replacing the <scope> value <value>` when it replaced one |
| command line, no-commit, standard error | `this is a no-commit install: run python scripts/setup_hooks.py --hook-source <release export>/templates/githooks`; `<DIR>/pre-commit is not a file`; `core.hooksPath is still <value> from the <scope> scope, which outranks the local <dir>`; `git config --local core.hooksPath <dir> failed: <git's error>` |

In the module docstring, USAGE gains the option, FILES gains `framework-hooks/` and `framework-hooks-chain.json`, and
EXIT CODES says that `--session-start` exits 3 only outside the top level.

### C5 — The session-start repair and the gate (DL-007)

`session_start(*, cwd, git)` works in this order:

1. With no work tree, or a top level that is not `cwd`, it returns status 3 and prints nothing (UB-8).
2. It reads the mode. A record that is not readable gives status 1 and the failure line (UB-5).
3. In a no-commit install, it runs `_repair_no_commit(root=cwd, common=common, git=git)`:
   1. When `<common>/framework-hooks/pre-commit` or `pre-push` is not a file, it raises `NoFrameworkHooksError` naming
      that path, before any write (AC-5.3).
   2. When the effective value resolves to the framework hook directory, it returns None: status 0, nothing printed
      (AC-5.1).
   3. Otherwise it calls `write_chain(common=common, replaced=before)`, then `write_local` with the absolute directory,
      then reads the value back. It returns the repaired line (AC-5.2).

   Each failure prints `SESSION_FAILED` with the setup command followed by
   ` --hook-source <release export>/templates/githooks` (AC-5.3).
4. Otherwise it runs today's `_repair` (UB-2).

As today, it changes no executable bit and prints no note.

| `--session-start`, no-commit | Line |
|---|---|
| repaired | `GIT HOOKS: set the local core.hooksPath to <dir>, replacing the <scope> value <value>`, or `GIT HOOKS: set the local core.hooksPath to <dir>; no value was set` |
| failure | `GIT HOOKS NOT ENABLED: <dir>/pre-commit is not a file` (or git's error, or `core.hooksPath is still <value> from the <scope> scope`)`. Run: <setup command> --hook-source <release export>/templates/githooks` |

**`gate_git_hooks.py`.** The code does not change. Its docstring now says that the child's exit 3 means only "not the
top level". A no-commit install now gives status 0 or 1, so the gate passes on the child's line, followed by the
interpreter line when `GIT_HOOK_INTERPRETER` is not usable (AC-5.4). That line holds for a no-commit install too,
because the framework hooks start with the same `#!/usr/bin/env python`.

### C6 — `gate_tdd.py`

The refusal in `run` becomes: `` `<bypass>` points git at hooks other than the ones the setup step installed — every
verification this project runs at commit and push time is bypassed by it. Fix the reported issue instead; the
project's hooks are not an obstacle. `` (AC-7.5). In the module docstring, "not the tracked ones" becomes "not the
installed ones". The classification does not change (UB-7). `python scripts/setup_hooks.py --hook-source ...` holds no
git word, and the step's own git calls are its children, not agent commands (#209 design C4, Q5).

### C7 — The setup prompt

These are the new rows of Rule 8 in `prompts/setup-claude.txt`. Rule 8 keeps its sentence "no Part's own text changes
for it".

| Row (step cell) | Branch cell |
|---|---|
| Part 2.2 items 1, 2, 4 (step cell unchanged) | shipped command: Part 2.3's `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks` places both hooks in `<git common dir>/framework-hooks/`; no `.pre-commit-config.yaml`, `.githooks/` or `.secrets.baseline` is written, and the secret scan runs at the push, in `scripts/run_checks.py` |
| Part 2.3: `core.hooksPath` | shipped command: `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`, run from the target root, sets the local `core.hooksPath` to the absolute `<git common dir>/framework-hooks` and records the value it replaced; the framework hooks run that value's hooks (else `.git/hooks`) first. With the value set, `pre-commit install` refuses ("Cowardly refusing to install hooks with `core.hooksPath` set."), and a value that husky's `prepare` rewrites is replaced and chained at the next session start |
| Part 11 checklist items 3 and 5a's pre-push sentence | shipped command: item 3 checks that `git config --get core.hooksPath` prints the absolute `<git common dir>/framework-hooks`, that a commit runs the target's own pre-commit hook and no framework check, and that a push runs `scripts/run_checks.py` locally and says the verdict is a local run; item 5a's pre-push sentence is left out, because the push reads no marker |
| Part 11 checklist items 5b, 14 | skipped: #172 |

The closing "lacks capabilities" paragraph does not change, because it names no #179. In Part 12.1, the bullet for
`gate_git_hooks.py` loses "; a no-commit install is skipped", which would be false (AC-7.4). That bullet describes the
gate, not a no-commit step.

### Data flow

1. **Setup (Rule 8, Part 2.3).** `install_mode.py set --mode no-commit` (Rule 6). Part 2.2 item 3 copies
   `scripts/setup_hooks.py` untracked. Then `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`
   writes `framework-hooks/`, the chain record and the local value.
2. **Commit.** Git runs `<common>/framework-hooks/pre-commit`. The program finds `no-commit`, chains
   `<chained directory>/pre-commit` and exits with that hook's status.
3. **Push.** Git runs `framework-hooks/pre-push` with the remote's name and location as arguments and the ref lines on
   standard input (git-scm githooks, pre-push). The program reads the lines and chains `pre-push` with the same
   arguments and bytes. Then it runs the full checks.
4. **Session start.** The gate runs `<framework root>/scripts/setup_hooks.py --session-start`, which records and
   replaces a value that husky rewrote.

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
   "left untouched". `--session-start` now exits 0 or 1; it exited 3. The callers are Rule 8, which C7 rewrites, and
   the gate, whose handling of 0 and 1 already fits.
3. **More copied constants.** The hook program carries `install_mode`'s record constants and `setup_hooks`' chain
   constants.
4. **The Windows interpreter rule** follows `parse_interpreter` but resolves the word after `env` itself, because Git
   for Windows runs its own `env.exe` and this program does not.
5. **Every no-commit push runs the full checks locally.** That is the cost #166 decision 2 accepted for stage 1;
   `run_tests.py`'s host-wide suite slot bounds it.

## Testing Strategy

**Seams.** `test/git_hook_stubs.py` `copy_tools` gives a layout's venv the recording `python`, whose calls `calls.log`
records (#209). A **chained stub** is a hook that a row writes into a chained directory. It starts with
`#!/usr/bin/env python` and is executable where `os.name != "nt"`. It appends its arguments, the top that
`git rev-parse --show-toplevel` prints, and the bytes of its standard input to a log beside itself, then exits with the
status in a file the row writes. For the pure rows, the template is loaded in process with
`importlib.machinery.SourceFileLoader`, because it has no `.py` suffix. The isolation is #209's: `GIT_CONFIG_SYSTEM`,
`GIT_CONFIG_GLOBAL` and `GIT_CEILING_DIRECTORIES`, set through `pytest.MonkeyPatch`, or in child mappings only. CI runs
`test/` on Linux only, so the e2e is what starts a chained hook through C2's Windows rule on Windows.

| Layer | Module | How |
|---|---|---|
| Hook program | `test/test_git_hooks.py` (changed) | real `git commit` and `git push`, the templates copied into `<common>/framework-hooks` and named by `-c core.hooksPath=`; a no-commit record; chained stubs; `chained_argv` and the record readers in process |
| Setup step | `src/payload/test/test_setup_hooks.py` (changed) | real git in `tmp_path`; the command line as a child; `--hook-source` naming this checkout's `templates/githooks` |
| Session-start gate | `src/hooks/tests/test_gate_git_hooks.py` (changed) | a temporary project holding the setup step; `which` patched |
| Bypass gate | `src/hooks/tests/test_bypass_spellings.py` (changed) | `classify` and `run` |
| Texts | `test/test_install_mode_texts.py` (changed) | Rule 8's table and Part 12.1 |
| End to end | `test/e2e_installer/e2e_no_commit_git_hooks.py` (new) | below |

**End to end.** The `installer-e2e` job runs `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` on
`ubuntu-latest` and `windows-latest`. `test/e2e_installer/pytest.ini` already collects `e2e_*.py`, so the workflow does
not change. The module follows `e2e_git_hooks.py`. It loads `test_framework_update_check_e2e.py` and
`git_hook_stubs.py` by path, builds its world once and lazily, records every step and judges it in the rows. Every
fixture git call carries `UpdateProject.identity` (hooks off) and an empty `core.excludesFile`. Every judged command is
a literal with no `-c` option and no `--no-verify`.

The world:

- **Isolation.** An empty `system.gitconfig`, and a `global.gitconfig` that holds only `init.defaultBranch` and the
  user. Each child gets them in its own mapping, as `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL`.
- **Target.** `target/` is a repository of its own, with a tracked `README.md` and one commit. `.git/hooks/pre-commit`
  and `.git/hooks/pre-push` are `#!/bin/sh` scripts, executable where `os.name != "nt"`. Each one appends its name, its
  arguments, the top that `git rev-parse --show-toplevel` prints, and its standard input to a log in the world, outside
  the target. Each one exits 1 while a fail marker beside the log exists.
- **The no-commit install.** From the target's top, `python <checkout>/src/payload/scripts/install_mode.py set --mode
  no-commit`, then `exclude /venv /scripts/run_checks.py /.husky`. `copy_tools` puts the recording `python` into
  `target/venv/`, and `target/scripts/run_checks.py` is a stand-in file, so the push's full checks are one recorded
  call. The e2e proves the hook wiring; `run_checks.py` itself is #180's.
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

- `test_setup_sets_the_absolute_value_and_writes_nothing_in_the_tree` (AC-1.3, AC-1.6). Setup exits 0. Every listing
  before a judged command prints `<common>/framework-hooks`. No `.githooks/`, `.pre-commit-config.yaml` or
  `.secrets.baseline` exists in either work tree, and step 8 prints nothing in either.
- `test_the_commit_runs_the_targets_hook_and_leaves_the_file_as_written` (AC-2.1, AC-3.1, AC-3.2). Step 3 exits 0. The
  log holds one pre-commit entry with no arguments and the target's top. The bytes of `module.py` in the work tree and
  in `HEAD` are the bytes written.
- `test_a_failing_target_hook_refuses_the_commit` (AC-2.3). Step 4 exits non-zero, and `HEAD` is unchanged.
- `test_a_linked_worktree_commit_runs_the_same_hooks` (AC-6.1). Step 5 exits 0, and the log holds a pre-commit entry
  with the linked worktree's top.
- `test_the_push_chains_gits_arguments_and_input_and_runs_the_full_checks` (AC-2.1, AC-2.2, AC-4.1, AC-4.3). Step 6
  exits 0. The pre-push entry's arguments are `origin` and the remote's location as git passes it, and its input is
  `refs/heads/main <HEAD> refs/heads/main <zero object name>` and a line feed. `calls.log` holds one call of the venv
  `python` with `<target>/scripts/run_checks.py`, the output holds `LINE_CHECKS_PASSED`, and the remote's `main` is the
  target's `HEAD`.
- `test_a_husky_value_is_replaced_at_session_start_and_chained` (AC-5.2). The repair exits 0 and prints one line that
  names the directory and `local value .husky/_`. Step 7's commit exits 0. `.husky/_/pre-commit`'s log holds its
  entry, and the log of `.git/hooks/pre-commit` gains none.

On `windows-latest`, the framework hooks start the `#!/bin/sh` hooks through C2's Windows rule; on `ubuntu-latest`, the
kernel starts them.

**Existing tests that change.**

- `test_setup_hooks.py`: `test_a_no_commit_install_is_left_untouched` gives way to the AC-1.7 and AC-5 rows below, and
  `LINE_NO_COMMIT` goes. The rows for `resolves` pass the `.githooks` directory.
- `test_gate_git_hooks.py`: `test_the_gate_leaves_a_no_commit_install_untouched` gives way to the AC-5.4 rows.
- `test_install_mode_texts.py`: in `DIVERGING_STEPS`, the hook files row and the Part 2.3 row take `SHIPPED_COMMAND` and
  name `--hook-source`. The Part 11 row splits into "items 3, 5a" (`SHIPPED_COMMAND`, naming `core.hooksPath` and
  `run_checks.py`) and "items 5b, 14" (`SKIPPED`, naming #172). `SKIP_ISSUES` drops 179, and the module docstring
  follows.
- `test_bypass_spellings.py`: `ALLOWED` gains `python scripts/setup_hooks.py --hook-source ../staging/templates/githooks`.

## Correctness Properties

Every entry is an example test unless it says otherwise. "Listing" is
`git config --show-scope --get-all core.hooksPath`.

- **AC-1.1:** `test_no_commit_setup_places_both_hooks`. After the command line with `--hook-source`, both copies hold
  the source's bytes. Where `os.name != "nt"`, their modes carry the execute bits; on Windows, the modes are unchanged.
  A second run over edited copies restores the source's bytes.
- **AC-1.2 (property-based, over the replaced value):** `test_no_commit_setup_records_whatever_value_it_replaces`. For
  drawn foreign values at system or global scope (absolute, relative, `~/` and with spaces: #209's `foreign_cases`),
  the chain record holds the scope and the value that `effective` read before the run. With no value set, it holds null
  for both. Examples are bounded.
- **AC-1.3:** `test_no_commit_setup_writes_the_absolute_value`. `git config --local --get core.hooksPath` is the
  absolute framework hook directory in forward slashes, the listing ends with it, and the one printed line names it and
  the replaced scope and value.
- **AC-1.4:** `test_no_commit_setup_reports_a_worktree_value_that_outranks_the_write`. With `extensions.worktreeConfig`
  set and a `--worktree` value, the command line exits 1, and its standard error names the value and `worktree`.
- **AC-1.5:** `test_no_commit_setup_run_again_keeps_the_chain_record`. A second run, after a first one that replaced a
  global value, leaves the record's bytes unchanged.
- **AC-1.6:** `test_no_commit_setup_writes_nothing_in_the_work_tree`. The list of files under the work tree and their
  bytes are equal before and after, and `git status --porcelain --untracked-files=all` prints nothing. The e2e repeats
  this.
- **AC-1.7:** `test_no_commit_setup_without_a_hook_source_names_the_option` and
  `test_a_missing_source_hook_fails_naming_it`. Each exits 1 and names the option or the path on standard error. The
  config bytes, the listing and the list of files in the common directory are unchanged.
- **AC-2.1:** `test_the_chained_directory_follows_the_chain_record`. Its rows are: no record, a null value, an absolute
  value, and a relative value read from the main checkout and from a linked worktree. In each, the commit's stub log
  names the directory the row expects, the arguments git gave and the top. The e2e repeats this with `#!/bin/sh` hooks.
- **AC-2.2:** `test_no_commit_pre_push_passes_its_standard_input_byte_for_byte`. The hook is started directly
  (`World.run_fed`) with an input that is larger than a pipe buffer and holds every byte value. The chained stub's
  logged bytes equal it. In a pre-commit row, the stub reads the input the hook inherited.
- **AC-2.3:** `test_a_failing_chained_hook_fails_the_hook_with_its_status`. For each hook, a stub that exits 3 makes
  the commit or the push exit non-zero. Started directly, the hook exits 3, and the pre-push records no full-checks
  call.
- **AC-2.4:** `test_a_missing_or_ignored_chained_hook_chains_nothing`. Its rows are: no file; a file without the
  execute bit, which chains nothing where `os.name != "nt"` and is chained on Windows; and a record that names the
  framework hook directory. Each commit exits 0, and no stub log is written where nothing is chained.
- **AC-2.5:** `test_the_first_line_names_the_interpreter_as_git_for_windows_reads_it` calls `chained_argv(windows=True)`
  with `which` patched. Its first lines are `#!/bin/sh`, `#!/bin/sh -e`, `#!/usr/bin/env python`,
  `#!/usr/bin/env bash -x`, `#!C:/Python/python.exe`, a line with a CRLF ending, `#!sh` (no name) and a line with no
  `#!`. `test_an_interpreter_not_on_path_fails_naming_it`: `which` returning None raises, naming the interpreter and the
  hook.
- **AC-2.6:** `test_a_malformed_record_fails_the_hook_naming_it`. Its rows are `install_mode`'s malformed records
  (#209's `MALFORMED_RECORDS`), and chain records with a value that is not a string, with an array, and with bytes that
  are not UTF-8. Each commit exits 1, standard error names the record, and no stub log is written.
  `test_the_copied_record_constants_equal_their_sources` reads `install_mode.py`, `setup_hooks.py` and the template
  with `ast`.
- **AC-3.1:** In AC-2.1's rows, `calls.log` records no `pre-commit` stage call, and the venv holds only `python`.
- **AC-3.2:** `test_no_commit_hooks_write_nothing_in_the_work_tree`. After a commit and a push, the work tree's files
  and bytes are unchanged, and the status prints nothing. The e2e repeats this.
- **AC-3.3:** `test_no_commit_hooks_need_no_secrets_baseline`. Its rows have no `.secrets.baseline`, and one whose bytes
  are not JSON. In both, the commit and the push exit 0.
- **AC-4.1, AC-4.3:** `test_no_commit_pre_push_runs_the_full_checks_as_a_local_run`. After a stub exits 0, `calls.log`
  holds one `python <root>/scripts/run_checks.py` call from the root's venv, with the top as its directory, and the
  output holds `LINE_FULL_CHECKS` and `LINE_CHECKS_PASSED`. The e2e repeats this.
- **AC-4.2:** `test_red_full_checks_refuse_the_push_as_a_local_run`. With the recording `python` set to exit 1, the push
  exits non-zero, standard error holds `BLOCKED`, "local run" and #175, and the remote's ref is unchanged.
- **AC-4.4:** `test_a_missing_venv_python_or_run_checks_fails_the_push`. Each row exits 1, naming the venv or the path.
- **AC-4.5:** `test_no_commit_pre_push_reads_no_outage_marker`. With `ci-outage-mode` present, no `run_tests.py` call
  and no stage call is recorded.
- **AC-5.1:** `test_session_start_is_silent_where_the_framework_hooks_are_enabled`. After setup, `--session-start` exits
  0 and prints nothing, and the bytes of `<common>/config` and of the chain record are unchanged. The same holds from a
  linked worktree (AC-6.2).
- **AC-5.2:** `test_session_start_replaces_and_records_a_rewritten_value`. Its rows are a local `.husky/_`, a global
  value, and no value set. Each prints the repaired line, naming the replaced scope and value or saying that no value
  was set. The record holds the replaced value, and the listing ends with the directory. The e2e repeats the husky row.
- **AC-5.3:** `test_session_start_reports_missing_framework_hooks`: with one copy deleted, exit 1 and one line naming
  the path and `--hook-source`; the config bytes and the record are unchanged.
  `test_session_start_reports_a_no_commit_write_git_refuses`: with `<common>/config.lock` present, exit 1 and one line
  naming git's error.
- **AC-5.4:** `test_the_gate_passes_on_a_no_commit_repair` and
  `test_the_gate_names_the_interpreter_for_a_no_commit_install`. The gate's output is the child's line, followed by the
  interpreter line where `which` gives None.
- **AC-6.1:** `test_a_linked_worktree_runs_the_same_no_commit_hooks`. A commit and a push from a linked worktree log the
  stub with that worktree's top, and record the full-checks call from the main checkout's venv. The e2e repeats the
  commit.
- **AC-6.2:** `test_no_commit_setup_from_a_linked_worktree_uses_the_same_directory`. Run from a linked worktree, the
  setup step writes the common directory's `framework-hooks`, the record and the shared local value, and a later run
  from the main checkout keeps them.
- **AC-7.1 to AC-7.3:** `test_rule_8_has_a_row_for_each_diverging_step`, with the changed `DIVERGING_STEPS`, and
  `test_every_row_of_rule_8_takes_one_branch`. The Part 2.3 row also names `Cowardly refusing`, `husky` and
  `session start`.
- **AC-7.4:** `test_every_row_of_rule_8_takes_one_branch`, with `SKIP_ISSUES` without 179, and a row asserting that no
  cell of Rule 8 holds `#179`. `test_no_text_says_the_gate_skips_a_no_commit_install`: no sentence of the prompt holds
  both `gate_git_hooks.py` and "no-commit install is skipped".
- **AC-7.5:** `test_the_hooks_path_refusal_names_no_hooks_directory`. The reason `run` gives for
  `git config core.hooksPath x` and for `-c core.hooksPath=x` holds no `.githooks`.
- **UB-1:** the existing rows of `test_git_hooks.py`, run with no record and with a `committed` record.
- **UB-2:** the existing command-line and session-start rows of `test_setup_hooks.py`, plus one committed row given
  `--hook-source`, whose writes equal those of a run without it.
- **UB-3:** `test_the_installer_call_skips_a_no_commit_install`. `enable(root, git)` with no source returns `skipped`,
  and the listing, the config bytes and the list of files in the common directory are unchanged.
- **UB-4 (property-based, existing):** `test/test_framework_root_agreement.py`. Plus two no-commit pre-push rows: with a
  root record, the full-checks call comes from the recorded root's venv; with an unusable record, the push exits 1
  naming it.
- **UB-5:** `test_an_unreadable_record_fails_both_forms_and_writes_nothing`, unchanged.
- **UB-6:** the existing rows of `src/payload/test/test_run_checks.py` and `test/test_git_hooks_texts.py`, and the
  unchanged `DIVERGING_STEPS` of `test_install_mode_texts.py`.
- **UB-7:** `test_bypass_spellings.py`: the refused spellings, unchanged, and `ALLOWED` with the `--hook-source`
  command.
- **UB-8:** `test_session_start_does_not_judge_outside_git`, `test_session_start_does_not_judge_a_subdirectory_of_a_work_tree`,
  the gate's `test_the_gate_does_not_judge_*` rows and `test_the_selftest_passes_with_the_gate_installed`, all
  unchanged.

## Security Considerations

- **What is written.** The setup step and the repair write three things, all in the clone's git common directory: the
  local `core.hooksPath`, which is always the absolute framework hook directory; the chain record; and the two hook
  copies. Nothing is written at system or global scope, nothing is unset, and nothing is written in the work tree
  (AC-1.6).
- **The chained hook gains no trust.** It is the hook git would have run without the framework: a value from the
  clone's own configuration scopes, or `.git/hooks`. A value is only joined, resolved and compared, and never reaches a
  shell. The chained hook is started with an argument list. On Windows, the interpreter is a name looked up on PATH, as
  `path_lookup` looks it up.
- **The hook source.** The operator names it: the `templates/githooks` of the release export that Rule 7 pins. Its two
  files are copied byte for byte.
- **The full checks** run the target's own configured tools and its suite, which CI would run, from the framework
  root's venv.
- **Secrets.** There is no scan at the commit. A leak becomes irreversible at the push, and there the full checks scan
  against a copy of the target's baseline (DL-006). The leak guard is #176.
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
- **Rollback.** Revert the PR. A clone that is already set up keeps its copies, and their no-commit branch, until the
  setup step runs again. The chain record names the value to restore with `git config --local core.hooksPath <value>`,
  or `--unset` where it holds null.
- **Cost.** Every no-commit push runs the full checks locally (Deviation 5).

## Acceptance Criteria Mapping

| ID | Design | Test module |
|---|---|---|
| AC-1.1 to AC-1.7 | C4 | `test_setup_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-2.1 to AC-2.6 | C1, C2 | `test_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-3.1 to AC-3.3 | C3 | `test_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-4.1 to AC-4.5 | C3 | `test_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-5.1 to AC-5.4 | C5 | `test_setup_hooks.py`, `test_gate_git_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-6.1, AC-6.2 | C2, C4, C5 | `test_git_hooks.py`, `test_setup_hooks.py`, `e2e_no_commit_git_hooks.py` |
| AC-7.1 to AC-7.4 | C7 | `test_install_mode_texts.py` |
| AC-7.5 | C6 | `test_bypass_spellings.py` |
| UB-1, UB-4 | C1, C3 | `test_git_hooks.py`, `test_framework_root_agreement.py` |
| UB-2, UB-3, UB-5 | C4, C5 | `test_setup_hooks.py` |
| UB-6 | C7 | `test_run_checks.py`, `test_git_hooks_texts.py`, `test_install_mode_texts.py` |
| UB-7 | C6 | `test_bypass_spellings.py` |
| UB-8 | C5 | `test_setup_hooks.py`, `test_gate_git_hooks.py` |

## Residuals

- A recorded system or global value goes stale when an administrator changes it after setup; the old directory stays
  chained until the setup step runs again. A findings-ledger row.
- Between husky's rewrite and the next session start, git runs husky's hooks without the framework hooks. A
  findings-ledger row.
- A chained `<name>.exe`, which Git for Windows also finds (`hook.c` `find_hook`, `STRIP_EXTENSION`), is not chained. A
  findings-ledger row.
- The update of a no-commit install, which places the hooks again: #183. The leak guard that builds on these hooks:
  #176.
- The per-issue worktree's install: #178. The companion CI that takes over the local run: #175. The Kiro setup prompt:
  #194.
- This repository's installed copies: the promotion run of the release that holds this change.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, decision 2 of #166, the option chosen:

> Companion CI, local runs in stage 1

2026-12-31, the backlog run that picked #179:

> /auto-work
