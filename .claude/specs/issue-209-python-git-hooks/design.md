# Design — issue #209: enable the git hooks automatically and rewrite them in Python

Type: FEATURE. Tier: M. Scope: `requirements.md` (AC-1.1 to AC-5.3, UB-1 to UB-12), frozen. Binding decisions: DL-001 to
DL-006. The hook interpreter is `python` until Q001 is answered (DL-005).

## Overview

Three Python programs replace the bash files. The setup step has four callers.

| Piece | Source → installed path | Replaces |
|---|---|---|
| Hook program | `templates/githooks/pre-commit`, `templates/githooks/pre-push` → `.githooks/` (row unchanged) | the bash hooks |
| Setup step | `src/payload/scripts/setup_hooks.py` → `scripts/setup_hooks.py` | `templates/setup-hooks.sh.template` → `scripts/setup-hooks.sh` |
| Session-start gate | `src/hooks/gate_git_hooks.py` → `.claude/hooks/` (the existing `src/hooks/` row) | nothing (it is new) |

The callers of the setup step:

- `framework_install.py install` and `apply`, which call it in process after their last write.
- Part 2.3 of both setup prompts, which runs its command line.
- `prompts/update.txt` step 3, which also runs its command line.
- The gate, which runs its `--session-start` form as a child process.

## Design

### C1 — The hook program (Q1)

**Choice: one program in two byte-identical files.** The program takes its stage from its own file name,
`Path(__file__).name`, which is `pre-commit` or `pre-push`. Any other name exits 1 and names itself. A test holds the
two files equal. **Rejected:** two separate programs. Each would carry its own copy of the framework-root grammar, and
both copies would have to agree with the three readers.

The program has these properties:

- **Form.** The first line is `#!/usr/bin/env python`: the value of `gate_git_hooks.GIT_HOOK_INTERPRETER` (C4) follows
  `#!/usr/bin/env `. Line endings are LF. It uses only the standard library and Python 3.9 syntax. Git for Windows runs
  the `#!` line through its `env.exe` (DL-005, git-for-windows `compat/mingw.c` `parse_interpreter`). On POSIX, the
  executable bit runs it, and git ignores a hook without that bit (git-scm githooks, "Hooks that don't have the
  executable bit set are ignored").
- **Framework root (UB-5).** The program asks `git rev-parse --git-common-dir`. It joins a relative answer to the
  working directory, which git has already set to the root of the work tree (git-scm githooks, DESCRIPTION). The
  framework root is the parent of the common directory unless `<common>/framework-root.json` exists. The record is read
  by the grammar of `framework_settings.framework_roots`, which `hooklib.framework_root` and `hooks.LAUNCHER` also
  apply. A `C:/` value is accepted only where `os.name == "nt"`, and a `/` value only elsewhere, which is the platform
  test `framework_settings` uses. A record that is not usable prints
  `ERROR: <record> names no usable framework root (<v> is not a directory)` and exits 1 before any child starts. The
  parenthetical appears only when the value matched the grammar, as in the bash hooks.
- **Tools (UB-1, UB-4).** `<root>/venv/Scripts/<tool>.exe` is used first and `<root>/venv/bin/<tool>` second.
- **Config (UB-3).** The program uses `<top>/.pre-commit-config.yaml` when that file exists, where `<top>` is the answer
  of `git rev-parse --show-toplevel`. Otherwise it uses `<root>/.pre-commit-config.yaml`.
- **pre-commit (UB-1, UB-4).** With no venv `pre-commit`, the program prints the bash hook's error and its remedy, then
  exits 1. Otherwise it runs `pre-commit run --hook-stage pre-commit --config <config>` and exits with that status.
- **pre-push (UB-2, UB-4).**
  - The program first reads standard input to its end. Git writes one line per ref there (git-scm githooks, pre-push).
  - With no venv `python`, it exits 1.
  - When `pre-commit` is present, it prints the type-check line, runs
    `run --hook-stage pre-push --all-files --config <config>`, and exits with that status when the run fails.
  - When `pre-commit` is absent, it skips the type check with the bash hook's warning. The remedy line becomes
    `Run: pip install -e '.[dev]'` (AC-4.2).
  - Without `<common>/ci-outage-mode`, it prints the no-outage line and exits 0.
  - With the marker, it prints the ACTIVE banner and the marker's text, then runs `<venv python>
    <root>/scripts/run_tests.py`. A missing runner prints the error naming `src/payload/scripts/run_tests.py` and
    `python scripts/ci_outage_mode.py clear`, then exits 1. A failed run prints BLOCKED and exits 1. A run that passes
    prints the reminder to clear the marker.
- **Children and output.** Every child gets an argument list and no shell. It inherits the hook's environment and
  working directory, as the children of the bash hooks' `exec` did. Every message keeps the bash text and stream,
  except the pre-push remedy line. Standard output and standard error are reconfigured with
  `errors="backslashreplace"` and `line_buffering=True`, so a path the console cannot encode never fails a commit and
  every line is written before the next child starts.

### C2 — The setup step (Q2)

**Choice: one self-contained file, `src/payload/scripts/setup_hooks.py`, that imports only the standard library
(AC-3.2).** A shared `layout.json` row, `src/payload/scripts/setup_hooks.py` → `scripts/setup_hooks.py`, takes the
place of the `templates/setup-hooks.sh.template` row. Part 2.2 item 3 of both setup prompts copies it. Because the file
needs no sibling, it runs from `<staging>` before anything else is installed, and it runs under `-I` (C4).
**Rejected:** importing `install_mode` and `framework_installer.git`. No Kiro setup installs `install_mode.py`, and no
prompt-driven setup installs `framework_installer/`.

The module provides:

- **`SetupHooksError(message, details=None)`.** It is the base class of `NotAWorkTreeError`, `NoHooksDirectoryError`,
  `ModeRecordError`, `GitWriteError` and `NotEffectiveError`.
- **`ScopedValue(scope, value)`.**
- **A git runner (Strategy).** The `GitRunner(Protocol)`, whose `run(*, step: str, arguments: Sequence[str])` returns a
  `GitAnswer(Protocol)` whose read-only properties are `returncode`, `output` (bytes) and `errors` (text), so the frozen
  `framework_installer.git.GitResult` satisfies it. `LocalGit` and `framework_installer.git.ProjectGit` satisfy
  `GitRunner` structurally. The default runner, `LocalGit(root=root)`, runs `git`
  with an argument list and no shell. Its standard input is closed, and each call is bounded by the module's
  `GIT_TIMEOUT_SECONDS`. Its environment is the process environment without the names of
  `framework_settings.GIT_LOCAL_ENV` (a copy of that tuple, held equal by a test) and without the `GIT_CONFIG_KEY_*`
  and `GIT_CONFIG_VALUE_*` pairs. `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` pass through.
- **`effective(*, git)`.** It runs `git config --type=path -z --show-scope --get-all core.hooksPath`.
  - It reads the output as entries of `scope NUL value NUL` and returns the last entry, because the last value found
    takes precedence (git-scm git-config, FILES).
  - It returns None when git exits 1 with no output, since git "Returns error code 1 if key is not present".
  - It raises `SetupHooksError` for any other exit, naming git's error.
  - `--type=path` expands `~` as git does (git-config `--type`), and `-z` makes the output safe to parse (git-config
    `-z`).
  - The entry layout is not documented, so a test pins it against the git that runs the test.
  - These are the legacy forms that git-config lists under DEPRECATED MODES, kept because `git config get` and
    `git config set` need Git 2.46 (RelNotes 2.46.0) and the legacy forms keep working.
- **`resolves(*, top, value)`.** It is False for None and when `<top>/.githooks` is not a directory. Otherwise it is
  `(top / value).resolve() == (top / ".githooks").resolve()`, a `Path` comparison that ignores case on Windows
  (docs.python.org pathlib, General properties). Git takes a relative value from the directory hooks run
  in (git-config `core.hooksPath`), which is the root of the work tree (githooks). Joining to `top` first gives
  `resolve` an absolute path.
- **`no_commit(*, common)`.** It reads `<common>/framework-install-mode.json`. With no record, it is False. For a JSON
  object whose `mode` is one of `install_mode.MODES`, it is `mode == "no-commit"`. Anything else raises
  `ModeRecordError`, naming the record. The record name, the field and the modes equal the constants of
  `install_mode`, and a test holds them equal.
- **`enable(*, root, git)`.** This is the setup step proper. It works in this order:
  1. It asks git for the common directory, `rev-parse --git-common-dir`, read against `root`.
  2. When the install is no-commit, it returns `skipped` and writes nothing at any scope (UB-10, DL-003).
  3. When `<root>/.githooks` is not a directory, it raises `NoHooksDirectoryError` naming the path (UB-8).
  4. It records `before = effective()` and keeps the listing.
  5. It runs `git config --local core.hooksPath .githooks` (AC-1.3, UB-6). A non-zero exit raises `GitWriteError` with
     git's error.
  6. It reads `after = effective()`. When `after` does not resolve, it raises `NotEffectiveError` naming the value and
     the scope (AC-1.4, DL-006).
  7. Where `os.name != "nt"`, it adds the execute bits to each file in `.githooks` (UB-7).
  8. It returns `replaced`, which is `before` when `before` did not resolve. It also returns the system-scope value of
     the listing (UB-8). It returns whether `.secrets.baseline` is missing while `.pre-commit-config.yaml` names
     `detect-secrets` (UB-8).
- **`session_start(*, cwd, git)`.** This is the gate's form. It works in this order:
  1. When there is no work tree, or its top level is not `cwd` (compared as resolved `Path` values, as in C4 step 1),
     it returns status 3 (`EXIT_NOT_JUDGED`) and prints nothing (UB-11).
  2. When the install is no-commit, it returns status 3 (UB-10). A record that is not readable returns status 1 with
     the failure line, and nothing is written.
  3. When the effective value already resolves, it returns status 0 and prints nothing (AC-2.3).
  4. When `<top>/.githooks` is not a directory, it returns status 1 with
     `GIT HOOKS NOT ENABLED: <top>/.githooks is not a directory. Run: <setup command>`, and writes nothing (UB-8).
  5. It runs `git config --local core.hooksPath .githooks` (AC-2.1). A failure returns status 1 with git's error
     (AC-2.2).
  6. When the value read back does not resolve, it returns status 1 with that value and its scope (AC-2.2).
  7. Otherwise it returns status 0 with the repaired line (AC-2.1, DL-006).

  It does not change the executable bit or print notes. AC-2.1 names one write, and AC-2.2 allows no other change.
- **The command line.** `python scripts/setup_hooks.py` works from anywhere in a work tree, with
  `top = rev-parse --show-toplevel`. Its exit statuses are 0 for done or skipped, 1 for a failure (reason on standard
  error) and 2 for a usage error. `--session-start` prints its lines on standard output and exits 0, 1 or 3. Its
  failure line names `python scripts/setup_hooks.py` when the program is `<top>/scripts/setup_hooks.py`, and
  `python <its absolute path>` otherwise.

| Form | Lines (standard output unless stated) |
|---|---|
| command line | `core.hooksPath: set the local value to .githooks`, plus `, replacing the <scope> value <value>` when something was replaced; `note: the system core.hooksPath <value> no longer applies to this clone`; `note: .secrets.baseline is missing and .pre-commit-config.yaml runs detect-secrets: detect-secrets scan > .secrets.baseline`; on a no-commit install, `core.hooksPath: left untouched: this is a no-commit install (#179)` |
| command line, standard error | `<top>/.githooks is not a directory`; `core.hooksPath is still <value> from the <scope> scope, which outranks the local .githooks`; `git config --local core.hooksPath .githooks failed: <git's error>`; `<record> is not a readable install-mode record` |
| `--session-start` | `GIT HOOKS: set the local core.hooksPath to .githooks, replacing the <scope> value <value>`, or `...; no value was set`; failure: `GIT HOOKS NOT ENABLED: <git's error, or: core.hooksPath is still <value> from the <scope> scope, or: <top>/.githooks is not a directory>. Run: <setup command>` |

### C3 — The installer runs the setup step (Q3)

`framework_installer/commands.py` `write_all` and `apply_changes` gain a last step after their last file write, inside
the `naming_written` block: `enable_tracked_hooks(root=root)`. It calls
`setup_hooks.enable(root=root, git=ProjectGit(root=root))` and raises a `setup_hooks.SetupHooksError` again as
`InstallerError(message=error.message, details=error.details)`. As a result:

- **Isolation.** Every git call carries § Git calls' isolation: the prefix, `listing_env()` and the root. The existing
  rows `test_install_git_calls_are_isolated` and `test_apply_commits_nothing` hold unchanged.
- **Failure.** A failure after the writes becomes a `WriteError` naming the written paths (#168 AC-5.5) and exits 1
  (AC-1.1, AC-1.2, AC-1.4). The written files stand; the remedy is `python scripts/setup_hooks.py` once the named cause
  is gone, never a second `install` or `apply`.
- **Output.** On success, `install` and `apply` print nothing more. The step's notes belong to its command line.
- **What stays clean (UB-12).** `install --plan-only` returns before `write_all`, and `plan` never reaches either
  function.
- **Imports.** `setup_hooks` joins the D9 siblings that are imported by name. `framework_installer_fixtures` adds it to
  `SIBLING_MODULES`, and the docstring of `framework_install.py` names it.

**Rejected:** a child process, which would add an interpreter start and put its git calls outside the engine's
isolation. Also rejected: printing the step's lines, because a host's system value would then enter the literals of
the end-to-end check.

### C4 — The session-start gate (Q4, Q5)

`src/hooks/gate_git_hooks.py` has `HOOK = "git-hooks-path"`, `EVENT = "session-start"` and `ORDER = 40`. It runs after
`continuous-work-reinject` and shares no state with the other gates. Kiro's `agentSpawn` maps to `session-start`
(`kiro_hooks.py`), so the gate runs under Kiro too. `GIT_HOOK_INTERPRETER = "python"` is the one definition that
AC-3.4 names. A test pins the first line of both templates to it.

`run(ctx)` works in this order:

1. It asks `top = lib._git(args=["rev-parse", "--show-toplevel"], cwd=ctx.project_dir)`. When `top` is None, or names
   a directory other than `ctx.project_dir` (compared as `Path(top.strip()).resolve() == ctx.project_dir.resolve()`,
   as `resolves` compares), it returns `lib.allow()` (UB-11).
2. When `ctx.framework_root / "scripts" / "setup_hooks.py"` is not a file, it returns the failure line naming that
   path. In a no-commit install the file is present, because Part 2.2 item 3 copies it untracked (Rule 8).
3. It runs the child `[sys.executable, "-I", "-X", "utf8", <script>, "--session-start"]` from `ctx.project_dir`, with
   no shell and both streams captured as UTF-8. The child is bounded by `SETUP_TIMEOUT_SECONDS`, which a test holds
   below the timeout of the session-start registration. `-I` ignores the `PYTHON*` variables and keeps the script's
   directory off `sys.path` (docs.python.org cmdline `-I`). The setup step needs neither.
4. Status 3 returns `lib.allow()`.
5. Status 0 or 1 returns the child's standard output. The interpreter line follows it when the interpreter is not
   usable (AC-3.5, AC-3.6).
6. Any other status, `OSError` or timeout returns the failure line, with the child's standard error folded to one line
   as the reason.

The interpreter check asks the one resolver, `lib.hook_interpreter(which=which, names=(GIT_HOOK_INTERPRETER,))`.
`hooklib.hook_interpreter` gains a keyword `names` whose default is `HOOK_INTERPRETERS`, so every existing caller is
unchanged. The interpreter is usable when the call returns. On `lib.HookInterpreterNotFoundError`, the message
describes `error.details[GIT_HOOK_INTERPRETER]` with `lib._describe_resolution` (`# noqa: SLF001`, the way gates call
`lib._git`): `GIT HOOKS CANNOT RUN: the tracked hooks start with "<name>", which resolves to <not found | <path> (the
Microsoft Store alias)>; every commit and push fails until a Python 3.9 or later answers to that name.` The
module-level `which = shutil.which` is passed to the resolver and never called, and it stays the tests' seam.

Anything the gate does not expect goes to the dispatcher, which skips the gate with a stderr note and
`lib.decision_log`. Session start never blocks (`hooks.NON_BLOCKING_EVENTS`).

**Rejected:**

- The judgement in the hook runtime: that would be a second implementation of the judgement and of the mode reader.
- Loading `setup_hooks.py` into the dispatcher: its module would stay in the process that runs the later gates.

**Q5.** `gate_tdd.py` is unchanged. `_classify_simple` finds no git word in `python scripts/setup_hooks.py`, and the
step's git calls are its own children, not agent commands. `CONFIG_READ_FLAGS` already allow the reads.

### C5 — Prompts (Q6)

| Text | `prompts/setup-claude.txt` | `prompts/setup-kiro.txt` |
|---|---|---|
| Part 2.2 item 2c | the hooks are Python programs, the same file on every OS | same |
| item 2e | the reason for the rule becomes: a CRLF first line names an interpreter that does not exist | same |
| item 3 | adds `setup_hooks.py`, the setup step: Part 2.3 runs it, and `framework_install.py install` and `apply` and the session-start gate run it as well | same |
| item 5 | deleted | deleted; item 6's README snippet says that the session-start gate and the installer set `core.hooksPath`, and names `python scripts/setup_hooks.py` as the command they run |
| "ABSENT on a clone that has not run…" | becomes: absent until the setup step or the session-start gate points `core.hooksPath` at `.githooks` | same |
| Part 2.3 | the setup agent runs `python scripts/setup_hooks.py` from the target root; the `git config --local` block stays as what it runs, followed by the read-back and the exit 1 naming the value and scope; the fresh-clone bullet names the gate, `install` and `apply`; the trade-off bullet stays (DL-004); the `scripts/push_repo.ps1` remark about a clone without setup goes | same, with no `push_repo.ps1` remark |
| Rule 8 | the Part 2.2 row becomes items 1, 2, 4 without `scripts/setup-hooks.sh`; the Part 2.3 row stays (UB-10) | — |
| Part 11 item 3 | the setup agent's run of `python scripts/setup_hooks.py` in Part 2.3 exited 0 | same |
| Lists | Templates referenced drops `setup-hooks.sh.template`; Shipped Python adds `scripts/setup_hooks.py` | the same, plus the docs template's common-commands bullet goes, and the file tree and its table name `scripts/setup_hooks.py` |

`prompts/update.txt` step 3 changes as follows. The update run executes
`python <staging>/src/payload/scripts/setup_hooks.py` from the worktree root, because the worktree holds the old release
until step 5. The step also names a `scripts/setup-hooks.sh` from an earlier release as obsolete, which the update
removes (step 4's inventory, or `apply`'s `remove`).

### C6 — Removal (Q7)

The change deletes `templates/setup-hooks.sh.template` and replaces its `layout.json` row (C2). It also edits these
files:

- **`.gitattributes`.** The `templates/*.sh.template` line goes, because no template matches it afterwards. The comments
  are restated for the Python hooks. The `.githooks/**`, `templates/githooks/**` and `*.sh` rules stay.
- **`templates/README.md`.** The template row goes, a Shipped Python row "Always" for `scripts/setup_hooks.py` is added,
  and the hooks paragraph is restated.

These stay as they are until the promotion run:

- **The `scripts/toolchain_manifest.py` `LAYOUT` row** for the template, and its `test/test_toolchain_manifest.py`
  `MAPPING` row. `test_regenerating_the_committed_manifest_reproduces_it` regenerates from the committed release tag,
  which still holds the template, and the tool refuses an unmapped source. `test/test_layout.py` accepts their
  references (§ Testing Strategy).
- **`docs/forLLMConsumption.md`**, whose once-per-clone line the promotion run restates to name the setup step and its
  callers.
- **Every toolchain file.**

### Data flow

1. **`install` and `apply`:** the file writes, then `setup_hooks.enable` through `ProjectGit`, then exit.
2. **Part 2.3 and update step 3:** the command line of the setup step.
3. **Session start:** the launcher starts the dispatcher, which runs `gate_git_hooks`. The gate runs
   `setup_hooks.py --session-start`, adds the interpreter line to the child's output, and the dispatcher puts it in the
   session context.
4. **`git commit` and `git push`:** git runs `.githooks/<hook>` through `#!/usr/bin/env python`, and the hook runs the
   framework root's venv tools.

### Patterns followed

- D9: siblings imported by name.
- Strategy: the git runner, using the signature of `IsolatedGit.run`.
- A session-start gate that writes its own setting and says so once (`gate_scoped_temp.py`, DL-002).
- A gate that runs a framework-root script as a child (`gate_claim.py`, `gate_issue_loop.py`).
- A reader duplicated across runtimes is held equal by an agreement test (`test/test_framework_root_agreement.py`).

### Deviations flagged

1. **Python git hooks under `templates/githooks/`.** `file-organization.md` rule 2 places git hooks in `templates/`,
   and rule 3 keeps Python out of it. AC-3.1 follows rule 2, and the decision log records that reading.
2. **No lint discovery for the hooks.** Ruff's discovery in the lint group and `mypy src` do not select files without a
   `.py` suffix. Their unit tests and `ast.parse(..., feature_version=(3, 9))` check them instead. The docs call that
   parse a "best-effort" attempt (docs.python.org ast).
3. **`install` and `apply` write the local git config** (one key).
4. **Breaking change.** New installs and updated projects lose `scripts/setup-hooks.sh`, so anything that runs it by
   name fails. Every framework caller is rewritten (C5), and the update removes the file.
5. **Duplicated readers.** The setup step carries copies of the install-mode reader and of `GIT_LOCAL_ENV`, held equal
   by test. The hook program carries the root grammar, as the bash hooks did. The session-start gate carries the setup
   step's failure-line form and setup-command rule for its own failures, and the setup step carries the value of
   `framework_settings.GIT_TIMEOUT_SECONDS`.

## Testing Strategy

**Helper.** `test/git_hook_stubs.py` is loaded by path. `recording_venv(directory)` runs `python -m venv`, and pip is
bootstrapped by default (`venv --help`). `ensurepip` "does not access the internet" (docs.python.org ensurepip). The
helper writes a wheel with `zipfile` whose console script prints the agreement test's `STUB|`, `ARG|` and `END|` lines,
appends them to `calls.log` in its venv, and exits with a status the row sets. The venv's pip installs it with
`--no-index --no-deps`, which generates a real launcher: an `.exe` on Windows, a `#!` script on POSIX.
`copy_tools(venv, root)` copies that launcher as `pre-commit` and `python` into a layout's venv. The Python hooks start
their tools without a shell, so the `#!/bin/sh` stubs that the agreement test names `.exe` go.

| Layer | Module | Covers |
|---|---|---|
| Setup step | `src/payload/test/test_setup_hooks.py` (new) | real git in `tmp_path` |
| Gate | `src/hooks/tests/test_gate_git_hooks.py` (new) | a temp project holding the setup step; `which` patched |
| Hook program | `test/test_git_hooks.py` (new) | `git commit` and `git push` with `-c core.hooksPath=<copy of templates/githooks>`, the recording tools |
| Root agreement | `test/test_framework_root_agreement.py` (changed) | UB-5 over its layouts and drawn records; Hypothesis, bounded |
| Engine | `src/payload/test/test_framework_installer_commands.py` (changed) | in process, fixture releases |
| Texts | `test/test_git_hooks_texts.py` (new) | prompts, templates, `layout.json` |
| End to end | `test/e2e_installer/e2e_git_hooks.py` (new) | AC-5 |

Every row of the setup-step and gate modules points `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL` at files of its own
under `tmp_path` (empty unless the row sets a value) and sets `GIT_CEILING_DIRECTORIES` to `tmp_path.parent`, with
`pytest.MonkeyPatch`. Git therefore discovers a repository at or below `tmp_path` and never leaves `tmp_path` (git-scm
git, ENVIRONMENT: a ceiling is a directory git does not chdir up into, and the current directory is never excluded).

**End to end.** The CI job `installer-e2e` of `.github/workflows/ci.yml` runs
`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` on `ubuntu-latest` and `windows-latest`. Its
`pytest.ini` already collects `e2e_*.py`, so the workflow does not change. Locally the module runs through the same
command. The world is built once per module, lazily:

- **Framework.** It is built as `e2e_installer.py` builds its framework (this checkout's tracked files, CRLF read as LF,
  tagged and pushed to a bare `framework.git`), but the shipped `layout.json` is kept. Fixture git calls use
  `UpdateProject.identity`.
- **Foreign value.** `foreign.gitconfig` sets `core.hooksPath` to the absolute path, in forward slashes, of the world's
  `foreign-hooks/` directory, which lies outside both clones, along with `init.defaultBranch` and the user. It reaches
  only the mapping given to each child, as `GIT_CONFIG_GLOBAL` (git-scm git, ENVIRONMENT). `foreign-hooks/pre-commit`
  and `foreign-hooks/pre-push` use the same `#!` line and are executable. Each writes a marker and exits 1, so it is
  runnable wherever the tracked hooks are, and an absent marker means git did not choose it.
- **Remote and clones.** A bare `remote.git` serves both clones. Each clone has its own `recording_venv`. The fixture
  files are `.claude/README.md`, a `.gitignore` (`venv/`, `__pycache__/`, `tmp/`, `.claude/agent-state/`,
  `.claude/settings.local.json`) and a `.gitattributes` with `.githooks/** text eol=lf`.

The sequence:

- **AC-5.1.** Clone A is `git clone` of the empty remote, followed by
  `python <checkout>/src/payload/scripts/framework_install.py install --release <tag> --source <url>`. The test then
  runs `git add --all`, a judged `git commit -m <message>` and a judged `git push origin main`.
- **AC-5.2.** Clone B is `git clone` of the remote. The test starts the dispatcher as `hooks.py selftest`'s `spawn`
  starts it (`hooks.LAUNCHER`, `-I -X utf8`, `CLAUDE_PROJECT_DIR`, a session-start payload). Then it changes a file
  and runs a judged commit and push.
- **AC-5.3.** Every judged argument list is a literal without `-c core.hooksPath` and without `--no-verify`.
  `git config --show-scope --get-all core.hooksPath` is read right before each judged command.

A judged command or dispatcher run that does not give the expected result fails the row with its argv, exit status and
both streams, as `e2e_installer.py` `Step.described` does.

Existing tests that change:

- `test/test_layout.py` `resolves`: a token that `config/toolchain.json` `files` maps as a source also resolves. The
  pinned release holds it, which `test_toolchain_integrity.py` checks, so the manifest, the `LAYOUT` row and the
  `MAPPING` row may name the template until the promotion run drops them.
- `src/hooks/tests/test_hook_interpreter.py`: the `names` keyword of `hook_interpreter`.
- `test/test_framework_install_layout.py` `D6_SHARED`: `("src/payload/scripts/setup_hooks.py", "scripts/setup_hooks.py",
  None, False)` replaces the template row.
- `test/test_install_mode_texts.py`: the `DivergingStep` "Part 2.2 items 1, 2, 4, 5" becomes items 1, 2, 4 without
  `scripts/setup-hooks.sh`.
- `src/payload/test/framework_installer_fixtures.py`: `SIBLING_MODULES` adds `setup_hooks`.
- `test/test_framework_root_agreement.py`: the stubs come from `copy_tools`, and `hook_record_forms` drops the shell's
  `pwd` form.
- `src/hooks/tests/test_bypass_spellings.py`: `python scripts/setup_hooks.py` joins the allowed commands.
- `src/hooks/tests/test_dispatcher.py`: `_present_in_order("session-start", ...)` adds `git-hooks-path`.

## Correctness Properties

Every entry is an example test unless it says otherwise. "Listing" is
`git config --show-scope --get-all core.hooksPath`, read without the fixtures' `-c core.hooksPath`.

- **AC-1.1:** After `install`, with a foreign global value, the listing ends with `local .githooks` and the exit is 0.
  With `<common>/config.lock` present, `install` exits 1, naming every written path. The e2e check repeats the first
  half on both operating systems.
- **AC-1.2:** The same as AC-1.1 for `apply` in an update worktree.
- **AC-1.3 (property-based: "whatever foreign value"):** For drawn foreign values, `enable` leaves the effective value
  resolving to the work tree's `.githooks`, and each foreign value is still listed at its scope. The foreign values are
  drawn at system or global scope and are absolute, relative, `~/` forms, or contain spaces, printable without NUL or a
  line break. Examples are bounded.
- **AC-1.4:** With `extensions.worktreeConfig` set and a `--worktree` value, the command line exits 1, and its
  standard error names the value and `worktree`.
- **AC-1.5:** In both prompts, Part 2.3 names `python scripts/setup_hooks.py`. In Parts 2.2 and 2.3, every sentence
  that names it also names who runs it: the setup agent, `framework_install.py` or the session-start gate. No prose
  sentence holds `setup-hooks.sh` and `run` without a negation in the clause before it (`test_install_mode_texts.py`
  `_affirms`).
- **AC-1.6:** `update.txt` step 3 names `python <staging>/src/payload/scripts/setup_hooks.py` as the update run's
  command.
- **AC-2.1:** For a fresh clone with an unset value, a global foreign value and a system foreign value, the gate's
  output is the repaired line, naming the replaced scope and value or "no value was set". The listing then ends with
  `local .githooks`.
- **AC-2.2:** With `config.lock` present, the gate prints the setup command and git's error, and the config bytes and
  listing are unchanged. With a worktree-scope value, it prints the setup command, the value and `worktree`.
- **AC-2.3:** For `.githooks`, `./.githooks`, `.githooks/`, the absolute path of the work tree's `.githooks`, on Windows
  that path in another letter case, and `.githooks` read from a linked worktree, the gate's output is empty and the
  bytes of `<common>/config` are unchanged.
- **AC-3.1:** Both templates are byte-identical. Their first line is `#!/usr/bin/env ` plus `GIT_HOOK_INTERPRETER`,
  checked by AC-3.4. They parse with `feature_version=(3, 9)`, and every import is standard library, checked the way
  `test_toolchain_manifest.py` `test_the_tool_imports_only_the_standard_library` checks it. The layout row is in the
  `shared` tree.
- **AC-3.2:** `setup_hooks.py` imports only the standard library, by the same check, and its row is `shared`.
- **AC-3.3:** No `layout.json` row whose target is under `.githooks/` or is `scripts/setup_hooks.py` has a source whose
  first line names `sh` or `bash`.
- **AC-3.4:** The first line of each template equals `#!/usr/bin/env ` plus `gate_git_hooks.GIT_HOOK_INTERPRETER`, and
  the gate looks up that same name.
- **AC-3.5:** With `which` giving None, and then a `WindowsApps` path, the gate's output names the interpreter, the
  resolution, and "every commit and push fails until a Python 3.9 or later".
- **AC-3.6:** With a usable path, the output holds no interpreter line.
- **AC-4.1:** No file under `templates/githooks/` has a first line naming `bash` or `sh`. No
  `templates/setup-hooks.sh.template` exists. No `layout.json` row targets `scripts/setup-hooks.sh`. The merge needs the
  `installer-e2e` verdict on the PR head for both runners, read through the wrapper.
- **AC-4.2:** No file under `prompts/`, `clients/` or `templates/`, and none under `src/` outside `src/hooks/tests/` and
  `src/payload/test/`, holds `scripts/setup-hooks.sh`, except `update.txt`, where only the obsolete-file sentence holds
  it.
- **AC-4.3:** A fixture release with bash hooks and a `scripts/setup-hooks.sh` row is installed and committed. The test
  then unsets the local value that the checkout's `install` set, and the listing holds no `local` entry. In the update
  worktree the test runs `python <checkout>/src/payload/scripts/setup_hooks.py`, as step 3 does, and the listing then
  ends with `local .githooks`. `apply` of a release with the checkout's hooks then leaves the template bytes in
  `.githooks/` and no `scripts/setup-hooks.sh`.
- **AC-5.1 to AC-5.3:** In the e2e check, `calls.log` holds one pre-commit-stage call and one pre-push-stage call from
  each clone. No foreign marker exists. The remote's `main` equals the clone's HEAD. Before each judged command, the
  listing shows the global foreign value. Clone B's dispatcher output holds the repaired line naming `global`.
- **UB-1:** The recorded call is `run --hook-stage pre-commit --config <config>` from `venv/Scripts/pre-commit.exe`
  when that file exists, and from `venv/bin/pre-commit` otherwise.
- **UB-2:** The test writes a standard input larger than a pipe buffer through `Popen.stdin` and closes it. An
  `OSError` on that write fails the row (`BrokenPipeError` on POSIX, `EINVAL` on Windows, CPython `subprocess`
  bpo-19612), and the hook exits 0. The mypy stage's failure fails the push.
  Without the marker, no runner call is recorded. With the marker, `run_tests.py` is called, and a missing runner or a
  failing run exits 1.
- **UB-3:** The work-tree config is used when it exists, else the root's. This is covered by agreement rows.
- **UB-4:** With no venv `pre-commit`, the commit exits 1. With no venv `python`, the push exits 1. With `python` but
  no `pre-commit`, the hook prints the warning, the push exits 0, and no stage call is recorded.
- **UB-5 (property-based, existing):** Over the agreement test's layouts and drawn records, the hooks resolve the root
  that the launcher and both resolvers resolve, or exit 1 naming the record.
- **UB-6:** `git config --local --get core.hooksPath` is `.githooks`. In a linked worktree, the value resolves to that
  worktree's own `.githooks`, and with no record the pre-commit hook runs the main checkout's venv
  (`test_git_hooks.py`).
- **UB-7:** The `.githooks/` row keeps `"executable": true`. Where `os.name != "nt"`, `enable` sets the execute bits.
  On Windows, the modes are unchanged. Part 2.2 of both prompts still names `--chmod=+x` for `.githooks/`
  (`test_git_hooks_texts.py`).
- **UB-8:** With no `.githooks`, the step exits 1 naming the path. The baseline note and the system-value note appear
  under their conditions. With no `.githooks` in the work tree and a global foreign value, the gate prints the setup
  command and the path. The config bytes and the listing do not change.
- **UB-9:** The existing refused spellings are still refused, and `python scripts/setup_hooks.py` is allowed.
- **UB-10:** With a no-commit record and `which` giving None, the listing at every scope and the config bytes are
  unchanged, the gate's output is empty, and the Rule 8 Part 2.3 row is still present.
- **UB-11:** In a directory that is not the top level of a work tree, including one outside git, with `which` giving
  None, the gate's output is empty. In the subdirectory row, the enclosing work tree's value is unset, and its
  `<common>/config` bytes are unchanged; `session_start(cwd=<that subdirectory>)` also returns 3 with those bytes
  unchanged. `hooks.py selftest` passes with the gate installed.
- **UB-12:** After `plan` and `install --plan-only`, the bytes of `<common>/config` are unchanged, and no recorded git
  call is a `config` write.

## Security Considerations

- **What is written.** The only write is `core.hooksPath`, at local scope, with the fixed relative value `.githooks`.
  Nothing writes the system or global scope, nothing unsets a value, and no-commit installs are untouched (UB-10).
- **Security tools.** Overriding the hooks path of a system tool such as git-defender is today's behaviour (DL-004),
  and Part 2.3's trade-off bullet keeps it.
- **Children.** They get argument lists and no shell. The gate's child runs with `-I` and a fixed argument list, from
  the project directory. The gate's script is `<framework root>/scripts/setup_hooks.py`, the root
  `Context.framework_root` reads by the issue-182 grammar. The launcher already runs `.claude/hooks/hooks.py` from that
  root, so the record grants nothing new. A foreign `core.hooksPath` value is only compared and printed. It never
  becomes an argument, and the write is always the fixed `.githooks`.
- **The hook program.** It runs as a script, so Python puts `.githooks/` first on `sys.path` (docs.python.org cmdline).
  That directory is tracked project content, trusted as much as the hook itself.
- **Agent bypass.** `gate_tdd` is unchanged (UB-9), and the setup step's writes are not agent commands.
- **No secrets.** No credential and no network are involved. In the e2e check, `GIT_CONFIG_GLOBAL` lives only in child
  mappings (`no-environment-vars.md`).

## Operability

- **Release and promotion.** The next release tag carries the change.
  - In a lock project, the update's `plan` and `apply` are the project's installed engine of the previous release,
    which runs no setup step. `apply` replaces `.githooks/*`, adds `scripts/setup_hooks.py` and the gate, and removes
    `scripts/setup-hooks.sh` (`remove`, or `changed since install` when edited, for the merge in step 5). The value
    resolves because step 3 ran the setup step from `<staging>`. From the next update on, `apply` runs it itself (C3).
  - In a lockless project, `update.txt` step 3 runs the step from `<staging>`, and step 4 classifies the old script as
    obsolete.
  - In this repository, the promotion run installs the toolchain copies, regenerates `config/toolchain.json` with
    `python scripts/toolchain_manifest.py --release <tag>`, and drops the template's `LAYOUT` and `MAPPING` rows.
- **Logs.** The gate's lines go into the session context. A gate that raises leaves the dispatcher's stderr note and a
  `lib.decision_log` `ERROR` entry. The setup step reports through its exit status and standard error, and inside the
  installer through the engine's `WriteError`.
- **Rollback.** Revert the PR. A project that has already been updated returns to the bash files through `apply` of a
  release that carries the revert. The local value `.githooks` serves either implementation.
- **Q001.** Until it is answered, the release notes' `Operator action needed` (`docs/releasing.md`) names the hook
  interpreter: a host where it is not a usable interpreter cannot commit after the update. An answer other than
  `python` changes `GIT_HOOK_INTERPRETER` and the templates' first line together, and AC-3.4's test holds the two equal.

## Acceptance Criteria Mapping

| ID | Design | Test module |
|---|---|---|
| AC-1.1, AC-1.2 | C3 | `test_framework_installer_commands.py`, `e2e_git_hooks.py` |
| AC-1.3, AC-1.4 | C2 `enable` | `test_setup_hooks.py` |
| AC-1.5, AC-1.6 | C5 | `test_git_hooks_texts.py` |
| AC-2.1 to AC-2.3 | C2 `session_start`, C4 | `test_gate_git_hooks.py` |
| AC-3.1 | C1 | `test_git_hooks.py`, `test_git_hooks_texts.py` |
| AC-3.2, AC-3.3 | C2, `layout.json` | `test_setup_hooks.py`, `test_git_hooks_texts.py` |
| AC-3.4 to AC-3.6 | C4 | `test_gate_git_hooks.py`, `test_git_hooks_texts.py` |
| AC-4.1, AC-4.2 | C5, C6 | `test_git_hooks_texts.py`; the CI verdict |
| AC-4.3 | C3, C5 | `test_framework_installer_commands.py` |
| AC-5.1 to AC-5.3 | Testing Strategy | `e2e_git_hooks.py` (job `installer-e2e`) |
| UB-1 to UB-4 | C1 | `test_git_hooks.py` |
| UB-5, UB-6 | C1, C2 | `test_framework_root_agreement.py`, `test_setup_hooks.py`, `test_git_hooks.py` |
| UB-7, UB-8 | C2, `layout.json` | `test_setup_hooks.py`, `test_gate_git_hooks.py`, `test_framework_install_layout.py`, `test_git_hooks_texts.py` |
| UB-9 | C4 (Q5) | `test_bypass_spellings.py` |
| UB-10 | C2, C4, C5 | `test_setup_hooks.py`, `test_gate_git_hooks.py`, `test_install_mode_texts.py` |
| UB-11 | C4 | `test_gate_git_hooks.py` |
| UB-12 | C3 | `test_framework_installer_commands.py` |

## Residuals

- Chaining to a system or global hooks tool: a findings-ledger row (DL-004).
- The target project's own hooks, and the hooks of the no-commit mode: #179.
- Git 2.54 config-based hooks as a replacement for the `#!` line: a findings-ledger row.
- This repository's `.githooks/`, `scripts/setup-hooks.sh`, `config/toolchain.json`, the `toolchain_manifest.py`
  `LAYOUT` and `MAPPING` rows for the template, and the once-per-clone line of `docs/forLLMConsumption.md`: the
  promotion run of the release that holds this change.
- The extensionless hooks' lint and type checks, and `file-organization.md` rule 3's wording for them: ledger rows.
- `gate_tdd` `HOOKS_PATH_RE` does not refuse an `include.path` file that sets `core.hooksPath`: a findings-ledger row.
- Two sessions starting at once in one clone: the second meets `config.lock`, prints a false NOT ENABLED: a ledger row.
- The repair and failure lines leave no `.hook-decisions/` entry: a findings-ledger row.
- CI runs `test/` on Linux only, so on Windows the e2e check alone proves the hook program: a findings-ledger row.

## User Prompts

2026-12-30. The command that started the autonomous run:

> /auto-work

The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
`.claude/agents/issue-work-orchestrator.md` exactly."

The ask of issue #209, verbatim:

> This project and also the projects that use the framework sometimes encounter issues with committing or pushing
> to the repo as well as other issues that occur because the hooks have not been properly installed. There is a
> script for this installation. We need to automate this, because it is very annoying to find out that the workers
> have been working for quite some time and then have issues bringing their work to the repo because of the lack of
> hooks.
>
> Another issue with the hooks is that they are bash scripts (I think). As a general method, we should avoid such
> scripts and instead have something platform agnostic (like Python scripts) so that they can be executed
> everywhere. Also we do not want to maintain different hook setup scripts for different platforms. Once this is
> done and proven to work, we need to deprecate the bash (and other platform dependent) scripts.
