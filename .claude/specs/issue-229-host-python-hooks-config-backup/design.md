# Design — issue #229: start the git hooks with the host's Python and back up `.git/config`

Tier M. Designs every criterion of `requirements.md` (AC-1.1 to AC-5.2, UB-1 to UB-6) and nothing more. DL-003 fixes
the mechanism: one hook program whose first two lines are a fixed `#!/bin/sh` line and a line that is a shell `exec`
of the recorded command and a Python string; DL-002 puts both install modes in scope.

## User Prompts

2027-01-01. The command that started the autonomous run:

> /auto-work

The ask of issue #229, verbatim:

> The operator answered #209's open questions after it closed (PR #218); two answers are not implemented. The
> session-start repair writes `.git/config` with no backup or restore. Both tracked hooks hard-code
> `#!/usr/bin/env python`; the session start only warns when `python` fails.

The operator's answers on #209, verbatim:

> A1 (repair at session start): "Repair automatically (Recommended) — Sets the hooks path itself, only when it is
> wrong. Backs up .git/config first and restores it if the write damages it. No worker ever starts without hooks."

> A2 (how a hook starts Python): "We should have a mechanism that checks if python is installed. IN general, we
> should use python and not some versioned command like "python". The agent should try to execute the hook script
> with whatever prefix for "python" that works. We should not hard-code commands like "python3". The agent that
> installs or modified the framework should have the ability to determine which command is correct for installing
> the hooks."

> A3 (a system tool's hooks): "Replace them"

> A4 (#209 and #179): "209 first, 179 reuses (Recommended)"

## Overview

The setup step (`src/payload/scripts/setup_hooks.py`) gains two things: it selects the Python command the git hooks
start with, and it guards every `.git/config` write with a copy and a restore. The selection starts each candidate of
`HOOK_COMMANDS` in order and records the first working one in the clone's local config key `framework.gitHookCommand`.
Both tracked hook files begin with a two-line header. Their second line reads that key with one `git config` call and
`exec`s the recorded command on the hook's own file, with `python` where nothing is recorded. The session start
re-checks the recorded command and selects again when it stops working. The gate (`src/hooks/gate_git_hooks.py`) no
longer looks up an interpreter itself; it hands on the lines of its setup child. A new installer end-to-end module
proves the selection and the restore on `ubuntu-latest` and `windows-latest`.

## Architecture

### C1 — The hook header (AC-2.1; UB-2, UB-3, UB-4)

Files: `templates/githooks/pre-commit`, `templates/githooks/pre-push`; the two stay byte-identical.

- Lines one and two are the header quoted in § The header. Everything from the third line on is today's Python
  program, unchanged but for the two docstrings below, so the commit and push split (UB-2) and the no-commit chain
  (UB-3) run as they do now.
- Git runs the file as a `#!/bin/sh` script. On Windows, Git for Windows `parse_interpreter` keeps only the name
  `sh` and looks it up on PATH (git-for-windows `compat/mingw.c`). Its wrapper (`cmd/git.exe`, `bin/git.exe`) puts
  the installation's `usr/bin` on PATH (`git-wrapper.c` `ENSURE_MSYSTEM_IS_SET`). A `mingw64/bin/git.exe` started
  directly finds `sh` only where `usr/bin` is already on PATH (DL-019). The shell reads the record and `exec`s the command with `"$0"` (the hook's path as git
  gave it) and `"$@"` (git's arguments). Standard input and the working directory pass through unchanged. The
  program still takes its stage from its own file name, as pre-commit's own `resources/hook-tmpl` relies on
  (`#!/bin/sh`, then `exec "$INSTALL_PYTHON" ... "$@"`).
- Python reads line one as a comment and line two as a string statement, which becomes the module's `__doc__`. The
  program's description stays as the next string statement. It gains a paragraph, "HOW GIT STARTS IT", that states the
  header's behaviour and names `setup_hooks.RECORD_KEY`. No reader uses the template's `__doc__`: every
  `ast.get_docstring` call under `test/` reads other files. `path_lookup`'s docstring names `setup_hooks.find_command`
  as its copy, held to its answers by `test_both_path_lookups_agree`, as `chained_directory`'s names its copy.
- The header sets no `MSYS2_ARG_CONV_EXCL`. Every descendant of the hook program would inherit the variable: the
  chained hooks, pre-commit and the hooks pre-commit runs. Under it, a chained `#!/bin/sh` hook would start native
  programs without MSYS2's path conversion (msys2.org filesystem-paths; git-for-windows issue 577), which changes
  UB-3. Without it, MSYS2 converts only those of `"$0"` and `"$@"` that begin like a POSIX path (see § Residuals).

### C2 — Selection and the record (AC-1.1, AC-1.2, AC-1.3, AC-2.2, AC-3.1)

File: `src/payload/scripts/setup_hooks.py`. In `src/hooks/hooklib.py` one comment line names the copy and
`test_the_hook_commands_agree`, and `hook_interpreter`'s docstring drops its sentence on the git-hook gate.

- `HOOK_COMMANDS` is a copy of `hooklib.HOOK_INTERPRETERS`, so the candidate order starts with `python` and has one
  source. `STORE_ALIAS_MARK` is a copy of hooklib's. `test/test_git_hooks.py` holds both copies equal (§ Testing
  Strategy), because `setup_hooks.py` imports no sibling module.
- `find_command(*, name, search_path, windows)` looks over the entries of `search_path` (a `PATH` value, split on
  `os.pathsep`) in order and skips every entry that is not absolute. On Windows it returns the first
  `<entry>/<name>.exe` that is a file; elsewhere, the first `<entry>/<name>` that is a file with the execute bit. On
  Windows it is this module's copy of the hook program's `path_lookup` (`templates/githooks/pre-commit`): like it, it
  never searches the working directory (Microsoft Learn `NeedCurrentDirectoryForExePathW`). `lookup_command` is a
  module-level seam bound to `find_command` and read at call time.
- `run_probe(*, program)` is the second seam. It starts `[program, *PROBE_FLAGS, PROBE_SOURCE]`, `PROBE_FLAGS` being
  `("-I", "-c")`, with no shell, standard input from the null device, both streams captured and
  `timeout=PROBE_TIMEOUT_SECONDS`. `PROBE_SOURCE` prints `<major>.<minor>` and exits non-zero below 3.9:
  `import sys; print("%d.%d" % sys.version_info[:2]); sys.exit(sys.version_info < (3, 9))`. `-I` keeps `PYTHON*`
  variables and the working directory out of the probe (docs.python.org, command line, `-I`). A candidate is never
  started with no arguments, because the Store stub would open the Store.
- `probe(*, name, search_path) -> Probe` (a frozen dataclass of `name`, `path`, `working` and `did`) classifies one
  candidate. It stops at the first case that applies:

  | Case | `did` | Working |
  |---|---|---|
  | `lookup_command` finds nothing | `not found on PATH` | no |
  | the path holds `STORE_ALIAS_MARK` (not started) | `<path> is the Microsoft Store alias` | no |
  | `run_probe` raises `OSError` | `<path> could not start: <reason>` | no |
  | `run_probe` raises `subprocess.TimeoutExpired` | `<path> did not finish within <bound> seconds` | no |
  | exit 0 and `<major>.<minor>` at least 3.9 | `<path> runs Python <major>.<minor>` | yes |
  | `<major>.<minor>` below 3.9 | `<path> runs Python <major>.<minor>, older than 3.9` | no |
  | any other non-zero exit | `<path> exited <status>[: <standard error folded>]` | no |
  | exit 0 with no version printed | `<path> printed <output>, not a Python version` | no |

  The `<bound>` in the fourth row is the value of `PROBE_TIMEOUT_SECONDS`. `len(HOOK_COMMANDS)` times that bound is
  below `gate_git_hooks.SETUP_TIMEOUT_SECONDS`.
- `select_command(*, search_path, known)` probes each of `HOOK_COMMANDS` in order. It reuses a `Probe` that `known`
  already holds and stops at the first working one. When none works it raises `NoHookCommandError`, a new subclass
  of `SetupHooksError`, whose `details` hold one `<name>: <did>` line per candidate (see § Error handling).
- The record is `RECORD_KEY = "framework.gitHookCommand"` in the local scope. `read_record(*, git)` runs
  `git config --local --get framework.gitHookCommand`. It returns None where git exits 1 with no output; any other
  non-zero exit raises naming the read; otherwise it returns the value without its line end.
  `write_record(*, git, common, command)` writes
  `git config --local --replace-all framework.gitHookCommand <command>` through C3. `--replace-all` replaces every
  value, so a key holding several values is replaced too (git-scm git-config).

### C3 — The guarded config write (AC-4.1, AC-4.2)

File: `src/payload/scripts/setup_hooks.py`.

`_write_config(*, git, common, arguments)` stays the one place every local write passes through: `write_local`
(`core.hooksPath`), `set_push_default` and `write_record`. It gains `common`, and so do its callers `write_local`,
`set_push_default`, `_write_and_verify`, `_enable_committed` and `_repair`. At every step a runner that raises counts
as a git call that exited non-zero, its message as git's error. Its steps, in order:

1. Read `<common>/config`'s bytes and its mode (`Path.stat`), then copy the bytes aside (§ Data "The copy") and flush
   the copy to disk. If any of these fails, it removes any copy it made, as `_write_atomically` removes its temporary
   file, and raises `SetupHooksError` (`MESSAGE_NOT_COPIED`) naming the config file and the reason, and writes
   nothing.
2. List the prior settings with `git config --local --list -z` (`LIST_LOCAL`). If git exits non-zero, it removes the
   copy and raises `SetupHooksError` (`MESSAGE_LIST_FAILED`) naming the listing and git's error, and writes nothing.
3. Run the write. If it exits non-zero, git refused it and changed nothing: the step removes the copy and raises
   `GitWriteError` as today (`MESSAGE_WRITE_FAILED`, git's error or `exit status <n>` where it printed none). Nothing
   is judged or restored.
4. Judge the damage. The first that applies wins:
   - the listing after the write exited non-zero: `git cannot read <config> after it: <git's error>`;
   - a prior setting is missing after the write, or holds another value (§ Data "Prior settings"): each such key is
     named.
5. No damage: it removes the copy and returns.
6. Damage: `_restore(*, config, copy, mode)` restores the file, then the write raises `GitWriteError`. The error
   carries `restored` and `copy`, keyword arguments before `details=None` (false and None after a refused write), as
   `NotEffectiveError` carries `written`. Its message starts with today's `MESSAGE_WRITE_FAILED`
   (`<write> failed: ...`). A failed restore raises `SetupHooksError` naming the reason; `_write_config` catches it
   and raises `GitWriteError` with `restored` false.

`_restore` writes the copy's bytes as git writes its own config file (git `lockfile.h`, `config.c`):

1. Take `<common>/config.lock` with `os.open`, flags `O_WRONLY | O_CREAT | O_EXCL` plus `os.O_BINARY` where `os`
   defines it (as `tempfile`'s `_bin_openflags` adds it, so Windows writes the bytes untranslated), and mode `0o600`.
   While another writer holds it, retry `REPLACE_ATTEMPTS` times, pausing as `_replace` pauses. The last
   `FileExistsError` is a failed restore, reason `<config>.lock exists`.
2. `Path.chmod` the lock to `stat.S_IMODE` of `mode`, as `_add_execute_bits` sets a mode and as git's `config.c`
   chmods its lock to `st.st_mode & 07777`. Then write the bytes through `_fill` (write all, fsync, close).
3. Rename the lock over `config` with the existing `_replace`.
4. If step 2 or 3 fails, close the lock's descriptor where `_fill` has not, `Path.chmod` the lock step 1 took to
   `0o600` (on Windows a read-only lock cannot be removed), remove it, and fail with the reason. A lock step 1 could
   not take is never removed.

While the restore holds `config.lock`, no git writer interleaves with it. The rename replaces the file whole, so no
reader sees it half-written.

`GitWriteError`'s docstring is restated: a local write that git refused or that was a damaging write. It stays the
subclass that `test_a_failed_write_fails_the_setup_step_with_gits_error` and
`test_a_failed_push_default_write_fails_the_no_commit_setup` expect.

### C4 — The forms (AC-1.1, AC-1.3, AC-3.1 to AC-3.4, AC-4.2; UB-1, UB-5, UB-6)

Files: `src/payload/scripts/setup_hooks.py`. `framework_installer/commands.py` `enable_tracked_hooks` is unchanged:
it already raises every `SetupHooksError` again as `InstallerError(message, details)`, so `install` and `apply` fail
(AC-3.1, AC-4.2). `plan` and `install --plan-only` never call `enable` (UB-5).

- `enable` gets the common directory first. A no-commit install given no hook source returns `skipped` as today,
  with no selection and no write. Otherwise it calls `select_command(search_path=<this process's PATH>)` before any
  check or write of either mode, so no working candidate fails before the config file or the record is touched
  (AC-3.1). Then comes the mode's flow, as today. Then the last write, `write_record` of the selected command, which
  replaces any earlier record (AC-1.1). `EnableResult` gains `command: Optional[str]`.
- `command_lines` adds `LINE_COMMAND` as the last line in both modes (AC-1.3):
  `framework.gitHookCommand: set the local value to <command>, the command the git hooks start with`. This is the
  same `<key>: set the local value to <value>` form as the `core.hooksPath` and `push.default` lines.
- `session_start` keeps its order up to today's hooks-path part (`_repair` or `_repair_no_commit`), whose failure is
  still its one failure line. Where that part succeeded, `_reselect(*, common, git)` judges the command:
  - The record is read. If it is one of `HOOK_COMMANDS` and its probe is working, nothing is written or printed
    (AC-3.4).
  - A record that is not one of `HOOK_COMMANDS` is never started; it counts as not working.
  - Otherwise `select_command` runs, reusing the recorded candidate's probe. The first working candidate is recorded
    and `SESSION_COMMAND_SET` is printed (AC-3.2). If none works, the record is left unchanged and
    `SESSION_NO_COMMAND` is printed (AC-3.3). A damaging record write prints `SESSION_FAILED` naming it (AC-4.2).
  - The form now prints at most two lines: the hooks-path line, then the command line. It exits 1 where either line
    is a failure line (`SESSION_FAILED` or `SESSION_NO_COMMAND`), 0 where it judged otherwise, and 3 where it did not
    judge (only the top level is judged, UB-6).
- The module docstring's list of copies (now also `HOOK_COMMANDS` and `STORE_ALIAS_MARK`, the copies of `hooklib`'s
  `HOOK_INTERPRETERS` and `STORE_ALIAS_MARK`, and the hook program's `path_lookup` as `find_command`), USAGE, FILES
  and EXIT CODES are restated to match: the selection, the record key, the copy, and "at most one hooks-path line and
  one hook-command line".

### C5 — The gate (AC-3.2, AC-3.3; UB-6)

File: `src/hooks/gate_git_hooks.py`.

The gate no longer judges an interpreter. The setup child it runs already selects and reports, so one voice speaks
about the command. `GIT_HOOK_INTERPRETER`, `which`, `INTERPRETER_LINE`, `_interpreter_line`, `_with_interpreter_line`
and the imports only they used (`shutil`, `Callable`, `Optional`) are removed. `run` returns
`lib.allow(stdout=completed.stdout)` for the child's exit 0 and 1. Exit 3 still allows silently, and the gate's own
failure lines (no setup step, a timeout, a child that cannot start, another exit status) are unchanged. The docstring
is restated accordingly. `SETUP_TIMEOUT_SECONDS` stays.

### C6 — The texts (AC-1.3; UB-1)

Files: `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`, `docs/forLLMConsumption.md`,
`templates/README.md`.

- Part 2.2's `setup_hooks.py` bullet in both setup prompts gains one clause: the step also records the Python command
  the git hooks start with.
- Part 2.3 of both setup prompts gains one paragraph. The setup step starts each Python command of its fixed list,
  `python` first, and records the first that runs Python 3.9 or later in the local `framework.gitHookCommand`. Its
  output names that command, and it exits 1 naming each command and what it did when none works. It copies
  `.git/config` aside before each write and restores the copy when a write damages the file. No sentence added there
  names `python scripts/setup_hooks.py` (`test_part_2_3_has_the_setup_agent_run_the_setup_step`).
- The gate descriptions that say the gate prints "the setup step's one line" or "its one line" now say "its lines".
- `update.txt` step 3 gains one clause: the staged setup step also records the hook command in the clone's local
  config, which every worktree shares.
- `templates/README.md`'s `scripts/setup_hooks.py` row and Git hooks pattern paragraph gain one clause each: the step
  records the Python command the git hooks start with in the local `framework.gitHookCommand` and copies
  `.git/config` aside before each write; both hook files begin with a two-line `#!/bin/sh` header that starts that
  command.
- The map's git-hooks sentence gains one sentence on the record and the guarded write, ending: a commit that fails
  with `exec: <command>: not found` is repaired by the next session start or by running the setup step again, which
  selects anew.

### C7 — The tests and the end-to-end module (AC-5.1, AC-5.2 and the rows of § Testing Strategy)

Files: the test files of § Files. The new module is `test/e2e_installer/e2e_hook_command.py`; `pytest.ini`'s
`python_files = e2e_*.py` collects it, so the `installer-e2e` job needs no change.

## Data

**The record.** The key `framework.gitHookCommand` in `<git common dir>/config`, written and read with `--local`. For
reading, `--local` reads "only from the repository `.git/config`" (git-scm git-config), so no worktree-scope,
global, system or command-line value takes part. The main checkout and every linked worktree read the same file
(Glossary "Config file"). The value is a candidate's name, never a path: the glossary's selected command is a
candidate command, and a name goes through the same `PATH` lookup at hook time as at probe time. Several values are
read as the last (`--get` "emits the last value"). The setup command line rewrites the record on every run; the
session start rewrites it only when it is not a working candidate. With no record, the header uses `python`, which is
`HOOK_COMMANDS[0]` and today's behaviour.

**The copy.** `<git common dir>/config.framework-backup-<unique>`, made with `tempfile.mkstemp` (prefix
`BACKUP_PREFIX`, in the common directory), one per write. It holds the config file's bytes, flushed to disk before the
write starts. It is kept and named only after a damaging write, whether the restore succeeded or not, and removed in
every other case, a refused write included.

**Prior settings.** `git config --local --list -z` prints each entry as `key LF value NUL`, or `key NUL` for a key
with no value (git-scm git-config `-z`). `--local` reads no included file, because includes default off "when a
specific file is given". The entries before the write and those after it are each counted as a multiset, less every
entry whose key equals the written key compared without case. The keys the setup step writes have no subsection, so
whole-key comparison without case is exact (variable names "are case-insensitive"). A before entry whose key no after
entry holds is missing; one whose key remains with other values holds another value. Failures name no value and no
subsection: a key of three or more dot-separated parts is named `<first>.*.<last>` (`remote.*.url`,
`url.*.insteadof`), a key of two parts whole.

## The header

Lines one and two of both hook files, exactly:

```
#!/bin/sh
'''':; c=$(git config --local --get framework.gitHookCommand); exec "${c:-python}" "$0" "$@" # '''
```

- **The shell.** `''''` is two empty quoted strings, so the first word is `:`, a no-op. Then `c` takes git's answer:
  empty where the key is absent (exit 1, no output). `exec` replaces the shell with `${c:-python}`, one word, and
  `"$0" "$@"`. git's standard error is not silenced, so a config file git cannot read is named at the commit.
  Everything after `#` is a comment.
- **Python.** The line is one string statement: `'''`, then the text `':; c=...$@" # `, which ends in a space, then
  `'''`. It holds no backslash and no `'''`.
- **The tests.** `test/test_git_hooks.py` builds the expected second line from `setup_hooks.RECORD_KEY` and
  `setup_hooks.HOOK_COMMANDS[0]`, read with `ast`.

## Error handling

Each failure below reads as given on the command line's standard error (exit 1), and as the same message in the
`InstallerError` that makes `install` or `apply` fail. Where the session-start line differs, it follows the message.
Every other session-start failure reads `GIT HOOKS NOT ENABLED: <the message>. Run: <setup command>` (exit 1), which
is today's `SESSION_FAILED`.

- **No working candidate (AC-3.1, AC-3.3).** Nothing is written.
  - Command line (`MESSAGE_NO_COMMAND`): `no Python command on this PATH runs Python 3.9 or later: python: <did>;
    python3: <did>`. The `InstallerError` has one detail per candidate.
  - Session start: `GIT HOOKS CANNOT RUN: no Python command on this PATH runs Python 3.9 or later (python: <did>;
    python3: <did>); every commit and push fails until one of them runs Python 3.9 or later`. The record is
    unchanged.
- **Refused write.** Today's `MESSAGE_WRITE_FAILED`, `<write> failed: <git's error>`. The copy is removed and
  nothing is restored.
- **Damaging write, restore succeeded (AC-4.2, `MESSAGE_RESTORED`).** `<write> failed: <damage>; restored <config>
  from <copy>`.
- **Damaging write, restore failed (AC-4.2, `MESSAGE_RESTORE_FAILED`).** `<write> failed: <damage>; the restore of
  <config> failed: <reason>; the copy is <copy>`.
- **Config file cannot be read or copied before a write (`MESSAGE_NOT_COPIED`).** `<config> cannot be copied aside:
  <reason>`. Nothing is written.
- **Listing fails before a write (`MESSAGE_LIST_FAILED`).** `git config --local --list -z failed before <write>:
  <git's error>`. Nothing is written.
- **Record read fails (an exit other than 0 or 1, session start only; `MESSAGE_RECORD_READ`).**
  `git config --local --get framework.gitHookCommand exited <status>: <git's error>`.

`<damage>` is one of: `git cannot read <config> after it: <git's error>`; `the prior setting <key> is missing after
it`; `the prior setting <key> holds another value after it`. `<key>` is named as § Data "Prior settings" states.
Several keys are joined with `, `.

Successful selection prints `LINE_COMMAND` on the command line and, at session start, `SESSION_COMMAND_SET`:
`GIT HOOKS: set the local framework.gitHookCommand to <command>, the command the git hooks start with`.

At hook time, a recorded command that does not start fails the commit with the shell's own message, for example
`exec: python3: not found`. The next session start's probe finds it not working and selects again (AC-3.2).

## Security Considerations

- **What the header executes.** One `git`, then the recorded name, each looked up by `sh` on `PATH` as today's
  `/usr/bin/env` looks up `python`: a relative or empty `PATH` entry is searched in the work tree's top, unlike the
  hook program's own `lookup` and the probe's `find_command`. The recorded value is one word: `"${c:-python}"` is
  quoted, and command-substitution output is not evaluated as shell code. So a value holding spaces, `;` or `$(...)`
  names one program and runs no shell text.
- **A planted value.** Whoever can write `<common>/config` can already make git run a program of their own, for
  example through `core.hooksPath` naming their own hooks directory (git-scm githooks). The record therefore gives a
  local-config writer no capability they lack. The setup step writes only a member of `HOOK_COMMANDS`, as an argument
  list with no shell. It never starts a recorded value that is not a member: the session start replaces such a value
  with the first working candidate, so a planted value lasts only until the next session start or setup run.
- **What the probe starts.** Only an absolute path found on an absolute `PATH` entry, never a bare name, which
  Windows `CreateProcess` would also look up in the working directory (the work tree's top). The Store alias, as
  `is_store_alias` judges its path, is never started. Probes take the null device on standard input, are bounded, and
  run under `-I`.
- **Secrets in the config file.** A remote URL or `http.*.extraheader` can carry a credential. Failure texts name
  keys with their subsections masked, never a value. The copy is created by `mkstemp` (owner-only on POSIX) in the
  common directory beside the file it copies. It is kept after a damaging write, and left unnamed only where the
  process is killed, or where removing the copy fails.
- **The restore** takes `config.lock` exclusively and gives it the config file's permission bits, as git does, so it
  never produces a torn file with a concurrent git writer and the restored file keeps its mode. A write by another
  process between the copy and the restore can still be overwritten (§ Residuals).
- **Environment.** The header sets no environment variable (C1). Nothing sets a variable in a shell that outlives a
  command (`no-environment-vars.md`).

## Testing Strategy

Every suite runs through `scripts/run_tests.py`. Unit rows use real git in `tmp_path` clones isolated as each module's
docstring states. In-process rows replace `lookup_command` and `run_probe` with fakes that answer per name, so no row
depends on the Pythons of the machine running it. A row that runs the command line on this host's `PATH` asserts
first that `select_command` finds a working candidate there (`host_command()`).

The rows, by criterion. `test_setup_hooks.py` is `src/payload/test/test_setup_hooks.py`.

- **AC-1.1** (`test_setup_hooks.py`). `test_the_command_line_replaces_an_earlier_record` runs over three forms: the
  committed command line and the no-commit command line given `--hook-source`, each in process through `main`, and
  `enable`; each over an earlier `python3` record and over a key with two values. Afterwards
  `git config --local --get-all framework.gitHookCommand` prints exactly the first working fake candidate. P2 runs
  through `main` in each mode and through `enable`, and for each assignment with a working member asserts that same
  read.
- **AC-1.2** (`test_setup_hooks.py`). P2. `test_find_command_searches_absolute_path_entries_only`: a relative entry,
  `.exe` on Windows, the execute bit elsewhere. `test_run_probe_reports_this_interpreter`: `sys.executable` is
  working and reports its version.
- **AC-1.3** (`test_setup_hooks.py`). `COMMAND_CASES` and the no-commit command-line rows expect `LINE_COMMAND`
  naming `host_command()`.
- **AC-2.1** (`test/test_git_hooks.py`). `test_the_hooks_start_with_the_recorded_command`: a commit and a push on
  `git_hook_stubs.python3_only_path`'s PATH. With `python3` recorded, both exit 0 and the pre-commit and pre-push
  stage calls are recorded. The control, the same checkout with no record, fails the commit.
  `test_the_first_two_lines_are_the_header` is the restated pin below.
- **AC-2.2** (`test_setup_hooks.py`). `test_selecting_and_recording_change_no_tracked_file`: after the command line
  and a session start that selects again, `git status --porcelain` is empty and `.githooks/` holds the same bytes.
- **AC-3.1** (`test_setup_hooks.py`). `test_no_working_candidate_fails_before_any_write`: no fake probe is working.
  The command line exits 1 naming each candidate and its `did`, `enable` raises `NoHookCommandError`, the config bytes
  are unchanged, and no copy exists.
- **AC-3.1** (`src/payload/test/test_framework_installer_commands.py`). `test_install_fails_where_no_candidate_works`:
  `install` in process, with the seams of the sibling `setup_hooks` patched, exits 1 with one reason `<name>: <did>`
  per candidate, the fakes' `did` texts. `apply` takes the same `enable_tracked_hooks`, whose `SetupHooksError` the
  existing `test_apply_enables_the_tracked_hooks` locked case shows failing `apply`.
- **AC-3.2** (`test_setup_hooks.py`). `session_start` in process with no record, with a recorded `python` that is not
  working, and with a recorded non-candidate value (never probed). Each records the first working candidate and prints
  `SESSION_COMMAND_SET`.
  `test_session_start_reports_a_record_read_that_fails`: a record read exiting 1 with output, 128, or 2 with no error
  prints `SESSION_FAILED` naming `MESSAGE_RECORD_READ`, exit 1, nothing written (DL-020).
- **AC-3.3** (`test_setup_hooks.py`). No fake is working: `SESSION_NO_COMMAND` names each candidate and its `did`,
  exit 1, and the config bytes are unchanged.
- **AC-3.4** (`test_setup_hooks.py`). Recorded and working: nothing is printed about the command, only that candidate
  is probed, and the config bytes are unchanged.
- **AC-4.1** (`test_setup_hooks.py`). `test_each_write_copies_the_config_file_first`: a `CopyCheckingGit` runner
  records, at each write call, that a `config.framework-backup-*` holds the config's bytes. It runs over both modes and
  `session_start`. `test_a_config_that_cannot_be_copied_aside_writes_nothing`: a failed read, `mkstemp` or fill gives
  `MESSAGE_NOT_COPIED` with no git call, the bytes unchanged and no copy (DL-020).
- **AC-4.2** (`test_setup_hooks.py`). `test_a_damaging_write_is_restored_and_fails` uses a `DamagingGit` runner, after
  ccet's `_truncating_writer`. It passes each call to `LocalGit` and, after the chosen write, does one of three things
  to the file: truncates it to half, removes the `[remote "origin"]` section (the message names `remote.*.url` and
  `remote.*.fetch`), or changes a value. A planted `config.lock` fails the write with git's error and leaves the
  config bytes unchanged and no copy. The row runs over the writes (`core.hooksPath` in each mode, `push.default`,
  the record) and the forms. It asserts the before bytes; a message naming the write, the damage, `restored` and the
  copy; and the copy's bytes. Outside Windows it first sets the config file to `0o640` and asserts `0o640` after the
  restore. `test_a_failed_restore_names_the_copy`: the damage also plants `config.lock`, which still exists
  afterwards; a second case makes `_replace` raise `OSError`, and the failure names the copy with `restored` false and
  leaves no `config.lock`. `test_an_undamaged_write_leaves_no_copy`. P1. DL-020 adds
  `test_a_failed_listing_before_a_write_writes_nothing` (`MESSAGE_LIST_FAILED`),
  `test_a_runner_that_raises_fails_the_write_with_its_message`, `test_a_write_that_names_no_key_raises_before_any_copy`
  and `test_a_restore_failure_of_each_kind_names_the_copy` (the lock not taken, the copy unreadable, the lock's chmod
  or close failing, an interrupted fill), each leaving no `config.lock`.
- **AC-5.1, AC-5.2** (`test/e2e_installer/e2e_hook_command.py`). Below.
- **UB-1** (`test_setup_hooks.py`, `src/hooks/tests/test_gate_git_hooks.py`). The existing rows, unchanged.
- **UB-2, UB-3** (`test/test_git_hooks.py`, `test/e2e_installer/e2e_git_hooks.py`,
  `test/e2e_installer/e2e_no_commit_git_hooks.py`). The existing hook rows, now through the header. The paired
  Windows run of the chained-argument rows proves that the shell hop keeps git's arguments.
- **UB-4** (`test/test_git_hooks.py`, `test/test_git_hooks_texts.py`). `test_both_templates_are_byte_identical`, the
  parse and standard-library rows, and `test_the_row_ships_in_the_shared_tree`.
- **UB-5** (`src/payload/test/test_framework_installer_commands.py`). `test_plan_and_plan_only_write_no_git_config`
  also asserts that no `config.framework-backup-*` exists in the common directory.
- **UB-6** (`src/hooks/tests/test_gate_git_hooks.py`). The existing rows.
  `test_the_setup_childs_probes_fit_within_its_bound`: `len(HOOK_COMMANDS)` times `PROBE_TIMEOUT_SECONDS` is below
  `SETUP_TIMEOUT_SECONDS`.
- **C2's copies** (`test/test_git_hooks.py`). `test_the_hook_commands_agree`: `setup_hooks.HOOK_COMMANDS` and
  `STORE_ALIAS_MARK` equal hooklib's, read with `ast`. `test_both_path_lookups_agree`: over the layout of
  `test_path_lookup_searches_absolute_path_entries_only`, `setup_hooks.find_command(windows=True)` and the template's
  `path_lookup` give the same answer, from that row's working directory, for each member of `HOOK_COMMANDS` and for
  `sh`, `only-cmd`, `only-relative` and `only-cwd`, the names that row finds only in the absolute entry or nowhere.

**The PATH with one working candidate.** `test/git_hook_stubs.py` `python3_only_path(*, directory)` is shared by the
AC-2.1 row and AC-5.1.

- Outside Windows it makes no venv: in a new directory, `python3` is a new symlink to `Path(sys.executable).resolve()`
  and `python` a new executable `#!/bin/sh` script that exits 1, so neither resolves through the other and nothing is
  written through a link.
- On Windows it creates a venv with `sys.executable -I -m venv --without-pip`, as `recording_venv` does, and copies
  `Scripts/python.exe` to `Scripts/python3.exe`, then removes `python.exe` and `pythonw.exe`. That copy works because
  the venv redirector "looks for a nearby pyvenv.cfg to find the correct home directory, and then launches the
  original Python executable from it". The file it launches is the compile-time `python.exe`, not its own name:
  CPython `PC/venvlauncher.c` from 3.13, and `PC/launcher.c` built with `VENV_REDIRECT` before that ("an adjacent or
  one-level-higher pyvenv.cfg"). The venv's `pyvenv.cfg` lies one level above `Scripts/`.

It returns a `PATH` value: that directory (on Windows the venv's `Scripts/`), then the directory of the git that
`shutil.which` finds, then on Windows that git installation's `usr/bin` (the directory of its `sh.exe`; the fixture
refuses one holding a `python` or `python3`) and `%SystemRoot%\System32`. `test/test_git_hooks.py`
`test_the_one_candidate_path_runs_only_python3`: on that PATH, `shutil.which(cmd="python3", path=...)` started under
`-I` prints this interpreter's `<major>.<minor>`, and `python` is not found on Windows and exits 1 elsewhere. It
uses no setup-step name, so the wave's red capture shows the fixture working and the AC-2.1 row failing on the header
alone. The local Windows run proves the copy for the host's Python, and the `installer-e2e` `windows-latest` leg
proves it for the Python that job sets up. The AC-2.1 row's Windows run also proves that MSYS2's `exec` finds
`python3.exe` by the name `python3`.

**The end-to-end module** `test/e2e_installer/e2e_hook_command.py` loads `e2e_git_hooks.py` and `git_hook_stubs.py`
by path, under `sys.modules` keys of its own. It builds that module's framework release, isolation and bare remote.
The `PATH` is given only in each child's mapping (`Isolation.environment(extra=...)`).

- `test_install_records_the_one_working_command_and_the_hooks_run_under_it` (AC-5.1). A clone of the empty remote
  gets the fixture files and the recording tools. Then `framework_install.py install --release <tag> --source <url>`,
  the judged `git commit -m` and the judged `git push origin main` (no `-c`, no `--no-verify`) all run on
  `python3_only_path`'s PATH. It asserts: install, commit and push exit 0;
  `git config --local --get framework.gitHookCommand` prints `python3`; `calls.log` holds one pre-commit-stage and one
  pre-push-stage call; the remote's `main` is the clone's `HEAD`.
- `test_a_damaging_write_leaves_the_config_file_as_it_was` (AC-5.2). In that clone it snapshots `.git/config`. Then
  it runs `sys.executable -I -c DRIVER_SOURCE <clone>/scripts/setup_hooks.py` from the clone's top. The driver loads
  the installed script by path and puts a `LocalGit` subclass in its place, as `test_setup_hooks.py`
  `PushDefaultRunners` does. Right after the `git config --local core.hooksPath .githooks` write exits 0, the subclass
  truncates `.git/config` to half. The driver configures logging as `__main__` does and exits with
  `main(argv=[])`. The row asserts: exit 1; `.git/config` holds the snapshot's bytes; standard error names the write,
  `restored` and a copy path; that copy holds the snapshot's bytes.
- Both rows run in the `installer-e2e` job on `ubuntu-latest` and `windows-latest`
  (`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`).

**Pins this change restates or removes.** `tests-must-not-fail.md` requires a removed behaviour to be documented.
DL-003 supersedes #209 AC-3.4's `#!/usr/bin/env` first line and its "no template starts a shell" pin, and this
design supersedes #209's gate interpreter line (AC-3.4 to AC-3.6, #179 design C5) with AC-3.2 and AC-3.3:

- `test/test_git_hooks.py` `test_the_first_line_starts_the_hook_interpreter` becomes
  `test_the_first_two_lines_are_the_header`: line one is `#!/bin/sh` and line two is the header line built from
  `setup_hooks` constants. `hook_interpreter()`, `NAME_GIT_HOOK_INTERPRETER` and the docstring's AC-3.4 sentence go,
  and so does `load_gate` where nothing else calls it.
- `test/test_git_hooks_texts.py` `test_no_githooks_template_starts_a_shell` becomes
  `test_each_githooks_template_starts_with_the_header`. In
  `test_no_row_installs_a_shell_script_as_a_hook_or_the_setup_step` the `.githooks/` target accepts a source whose
  first two lines are the header and which parses as Python 3.9. Any other first line naming a shell is still
  refused, and the `scripts/setup_hooks.py` target is unchanged. The docstring bullets follow.
- `src/hooks/gate_git_hooks.py` `GIT_HOOK_INTERPRETER` and its other names go (C5). Its readers go or are restated:
  - `test_git_hooks.py`, above.
  - `test/e2e_installer/e2e_git_hooks.py`: `GATE_SOURCE`, `INTERPRETER_NAME` and `SHEBANG_PREFIX` go, and its
    foreign hooks start with the template's first two lines.
  - `src/hooks/tests/test_gate_git_hooks.py`: `GATE_NAMES` drops `GIT_HOOK_INTERPRETER` and `which`. `RecordingWhich`,
    `patch_which`, `interpreter_line`, `INTERPRETER_LINE`, `REAL_PYTHON`, `STORE_ALIAS`, the which-name helper and
    every row's `patch_which` call go, along with each docstring clause about the interpreter line.
- `test_the_gate_looks_up_the_hook_interpreter_name` is removed: the gate looks nothing up.
- `test_the_gate_names_a_hook_interpreter_that_is_not_usable` and
  `test_the_gate_names_the_interpreter_for_a_no_commit_install` become
  `test_the_gate_hands_on_both_lines_of_the_setup_child`, one row per mode. In a clone with no record, the gate
  hands on the repaired line and then `SESSION_COMMAND_SET` naming `host_command()`.
- The rows that keep exact outputs (`test_setup_hooks.py` `World.project()`, the gate module's project fixtures)
  write the record `host_command()` first, so the session start's command part is silent (AC-3.4).
  `test/e2e_installer/e2e_no_commit_git_hooks.py`'s setup lines after the set line become the `push.default` line,
  then `LINE_COMMAND`.

## Correctness Properties

- **P1 (AC-4.2).** Draws: a config of prior settings (sections, keys and values git writes back verbatim); a setup
  write (`core.hooksPath`, `push.default`, the record); and a damage applied to the file after git's write
  (truncation at any offset, removal of any one line, a change of any one value). For every draw, the step does one
  of two things. Either it reports no damage, and every prior setting is present with its value. Or it fails naming
  the write and `restored`, and the config file holds the bytes it held before the write. Hypothesis, over a
  module-scoped clone reset per example, in `src/payload/test/test_setup_hooks.py`.
- **P2 (AC-1.1, AC-1.2, AC-3.1).** For every assignment of the outcomes of the `probe` table to the members of
  `HOOK_COMMANDS`, enumerated exhaustively: `select_command` returns the first member whose outcome is working and
  starts no member after it; run through `main` in each install mode and through `enable`, the step leaves
  `git config --local --get-all framework.gitHookCommand` printing exactly that member. Where none works, it raises
  `NoHookCommandError` with one detail per member naming its outcome, and the command line writes neither the config
  file nor the record.

## Files

- `templates/githooks/pre-commit`
- `templates/githooks/pre-push`
- `src/payload/scripts/setup_hooks.py`
- `src/hooks/gate_git_hooks.py`
- `src/hooks/hooklib.py`
- `src/payload/test/test_setup_hooks.py`
- `src/payload/test/test_framework_installer_commands.py`
- `src/hooks/tests/test_gate_git_hooks.py`
- `src/hooks/tests/test_hook_interpreter.py` (its docstring and `names` section comment no longer say the gate asks
  for one interpreter)
- `test/test_git_hooks.py`
- `test/test_git_hooks_texts.py`
- `test/git_hook_stubs.py`
- `test/e2e_installer/e2e_hook_command.py` (new)
- `test/e2e_installer/e2e_git_hooks.py`
- `test/e2e_installer/e2e_no_commit_git_hooks.py`
- `prompts/setup-claude.txt`
- `prompts/setup-kiro.txt`
- `prompts/update.txt`
- `docs/forLLMConsumption.md`
- `templates/README.md`

## Residuals

- ccet's `set_hooks_path_safely` refuses to write while linked worktrees exist; not adopted (workers run in them).
- The agent hooks' interpreter (`src/hooks/hooks.py` `_resolve_hook_interpreter`) is unchanged. Findings-ledger row.
- A restore can overwrite a change another process made between the copy and the restore. Findings-ledger row.
- `docs/forLLMConsumption.md`'s "once per clone" `git config core.hooksPath .githooks`: routed to the promotion run.
- This repository's `.githooks/` and `scripts/setup_hooks.py` change only when a release holding this change is
  promoted with `prompts/update.txt`. Routed to that promotion run.
- On Windows the header's shell converts a hook argument that begins like a POSIX path (a pre-push remote location
  written `/x/...`) before the program sees it (msys2.org filesystem-paths). Findings-ledger row.
- A host whose only Python is the Python install manager's has no working candidate: its `python` is an app execution
  alias under `WindowsApps` (docs.python.org using/windows), which AC-1.2 passes over → findings-ledger row.
- A gate timeout that kills the setup child inside a guarded write leaves its copy, and inside `_restore` leaves
  `<common>/config.lock` → findings-ledger row.
- No framework step removes the copies kept after a damaging write (`config.framework-backup-*`) → findings-ledger row.
- The setup prompts' other `setup_hooks.py` descriptions (setup-claude's Part 12 entry and `git-hooks-path` summary,
  setup-kiro's table row, closing description and Part 2.2 README block) still name only `core.hooksPath`; C6 names
  none of them → findings-ledger row.
