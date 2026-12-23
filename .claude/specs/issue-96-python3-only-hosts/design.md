# Design — issue #96: start every gate on hosts that have only python3

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-002 onward).

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — the operator
>
> `/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
> `.claude/agents/issue-work-orchestrator.md`. The run selected issue #96
> (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/96) after #101 closed; the issue body is the ask.
>
> ## 2026-12-23 — the orchestrator
>
> Selected #96 (no open blocked-by edge; it unblocks four fleet issues), claimed it, classified it tier M and derived
> the spec from the issue body with a research burst over the hook launch semantics of both clients and the
> interpreter names each operating system ships.

## Overview

One resolver in `hooklib` answers which interpreter a hook starts on this host: `python` when it resolves to an
executable exec form can start, else `python3`. The shared registration in the tracked `.claude/settings.json` keeps
naming `python`, so a python host is untouched. On a host whose answer is `python3`, `hooks.py registration --local`
writes the same entries, naming `python3` and ending with a per-host marker, into the local settings file Claude Code
reads for the project. Claude Code runs the entries of both files side by side ("Hooks merge across files rather than
replacing each other", code.claude.com settings-reference `hooks`). A per-host hook steps aside, exits 0 at once,
whenever the answer is `python`, so a host that later gains `python` never runs a gate twice. The self-test and
`registration --check` judge the per-host record through the same resolver. Kiro has no per-host layer for an agent's
hooks (DL-003), so its descriptors keep `python`, built by the same builder, and `setup-kiro.txt` checks the host.

## Design

### D1 — The resolver (`src/hooks/hooklib.py`)

```python
HOOK_INTERPRETERS = ("python", "python3")   # the order is the preference; [0] is the shared interpreter

@dataclass(frozen=True)
class HookInterpreter:
    name: str   # what a registration names as `command`
    path: str   # the executable that name resolved to on this PATH

class HookInterpreterError(Exception):      # the base of the hook-interpreter errors
    def __init__(self, message: str, details: Optional[Dict[str, Optional[str]]] = None) -> None: ...
class HookInterpreterNotFoundError(HookInterpreterError): ...

def is_store_alias(path: str) -> bool: ...  # today's `_probe_interpreter` predicate, moved here unchanged (UB-3)
def hook_interpreter(which: Callable[[str], Optional[str]] = shutil.which) -> HookInterpreter: ...
def local_settings_file(project_dir: Path) -> Path: ...
```

`hook_interpreter` looks up each name of `HOOK_INTERPRETERS` in order — on Windows as `<name>.exe`, because exec form
starts only a real executable there and `shutil.which` would also match a `.bat` or `.cmd` shim (pyenv-win installs
`.bat` shims) — and returns the first that resolves to a path for which `is_store_alias` is false. Otherwise it
raises `HookInterpreterNotFoundError`, whose message names both names and what each resolved to (`details`: name →
path or `None`). It only looks names up and never starts an interpreter, so it is cheap at every hook start and never
triggers the macOS `/usr/bin/python3` developer-tools dialog. `which` is the test seam. Every new definition precedes
`selftest()`, which stays the module's last definition. `python_interpreter` is unchanged (UB-4). The module
docstring drops "resolves on PATH on every machine" (AC-4.3).

`local_settings_file` returns `<root>/.claude/settings.local.json`. `<root>` is `project_dir` on Windows, or when
`<project>/.git` is not a file. Otherwise it is the parent of the resolved common dir, when that directory is named
`.git` and differs from the resolved git dir the `.git` file names: the main checkout of a linked worktree
(code.claude.com settings, "Where Claude Code keeps the local file in a git repository"). `_git_common_dir_noexec`
already reads,
without starting a process, the `gitdir:` line (relative to the directory holding `.git`) and the `commondir` file
(relative to the worktree's git dir, gitrepository-layout); its git-dir half becomes `_git_dir_noexec(project_dir)`,
which both call, so `refs_fingerprint` is unchanged. A `None` answer, or any other layout (a bare repository, a
`--separate-git-dir` checkout, whatever its git dir is named), falls back to `project_dir`.

### D2 — The registration (`src/hooks/hooks.py`)

- `SHARED_INTERPRETER = "python"`, pinned by a test to `lib.HOOK_INTERPRETERS[0]`; a constant of `hooks.py` because
  the shared block is printed even when `hooklib` cannot be imported, as today.
- `PER_HOST_MARKER = "--per-host"`; settings field names used by the new code are module constants (`FIELD_HOOKS`,
  `FIELD_COMMAND`, `FIELD_ARGS`), per `coding-standards.md` rule 1.
- `registration_block(project_dir_placeholder=..., interpreter: Optional[str] = None)`. With no interpreter, or the
  shared one, it prints today's block byte for byte (AC-2.1). With another name it prints the per-host block: the same
  events, matchers and timeouts, `command` = that name, `args` = today's args plus `PER_HOST_MARKER` (AC-1.1, AC-3.3).
- `_is_per_host_hook(hook)`: a hook whose `args` hold the launcher and end with the marker. A per-host entry is an
  entry holding one.
- `_launch_fields` reads the event as the argument after the launcher, not the last one, so one comparison serves the
  shared and the per-host block. `registration_check` itself is otherwise unchanged (UB-2).

### D3 — `registration --local` (`local_registration(project_dir, interpreter) -> Tuple[int, str]`)

`main()` resolves (`HookInterpreterNotFoundError` → exit 2, AC-3.2; no library → exit 2 naming `LIB_ERROR`, AC-3.5)
and passes the answer, so tests call `local_registration` with a fixed answer.

1. The file is `local_settings_file(project_dir)`, the project being `installed_project_dir()`, else the current
   directory, as `--check` uses. Absent → an empty object, created only if step 3 adds entries (AC-2.2).
2. The file, its `hooks` value and each event value must be an object, an object and an array; anything else, or
   unreadable JSON → exit 2 naming the file, which stays untouched (AC-1.5). From each entry's `hooks` array remove
   every per-host hook, then drop every entry, event array and `hooks` object that the removal empties. An entry that
   is not an object or whose `hooks` is not an array stays as it is, as does every other key and hook — a project's
   own hook and a pasted copy of the shared entry included (Claude Code runs an identical handler once across settings
   files, code.claude.com hooks "Hook handler fields").
3. If the answer is not `SHARED_INTERPRETER`, append the per-host block's entry to each of its events (AC-1.1).
4. Write only when the content changed, through `lib.write_json_atomic(path=..., data=..., sort_keys=False)`: the
   helper gains a `sort_keys: bool = True` keyword (its callers unchanged) and removes its temp file when the write
   fails, as `gate_scoped_temp` does. A `False` return exits 2 naming the file, which stays as it was (AC-1.1's exit
   0 reports a write that happened or was not needed); otherwise exit 0, the message naming the interpreter, the file
   and what changed.

### D4 — The step-aside (AC-2.3)

`main()` strips a trailing `PER_HOST_MARKER` before it dispatches. When the marker was present, `hooklib` imported, and
`hook_interpreter()` answers `SHARED_INTERPRETER`, the shared entry is starting the same event on this host: `main()`
reads stdin to its end (the harness writes the payload whatever the hook does) and returns 0 with no output. When the
resolver raises it dispatches as usual. Without the library it dispatches the degraded path, as the shared entry does
on that host (Residuals).

### D5 — `registration --check`, the self-test, `hooks.py interpreter`

- `per_host_check(project_dir, interpreter) -> Tuple[bool, str]`: the per-host entries of the local settings file must
  equal the per-host block when `interpreter.name` is not shared, and be absent when it is. The report names the file
  and the remedy, `<interpreter.name> .claude/hooks/hooks.py registration --local`.
- `main()`'s `--check` branch: `registration_check` as today, then, when the library imports and the resolver answers,
  `per_host_check`; a failure turns a 0 into 1 and appends its report (AC-1.4). A resolver error does the same with
  its message; no library → the report says the per-host half was not checked, the code stays (AC-3.5).
- `_selftest_checks`: its two interpreter lines become "the hook interpreter `<name>` resolves on PATH" (detail: the
  path) and "the hook interpreter `<name>` is a working interpreter" (`_probe_interpreter(path)`, which now calls
  `lib.is_store_alias`). On `HookInterpreterNotFoundError` the first line names `python or python3` and FAILs with
  today's Store-alias remedy when `details` holds a path `is_store_alias` accepts, else with today's "no python on
  PATH" text (AC-3.2). The scratch-project spawns use the resolved path and, when the name is not shared, end with the
  marker, so the self-test exercises the entry that runs on this host (AC-1.3).
- A new line "the registered hooks start on this host": PASS on a shared host or when `per_host_check` passes; FAIL
  with its report otherwise; omitted when no project is installed, like `_registration_line` (AC-1.3, AC-2.4).
- `hooks.py interpreter` prints `<name> <path>` and exits 0, or the resolver's message to stderr and exits 2.
- The module docstring and the unknown-event message name `registration --local` and `interpreter`.

### D6 — Kiro (`src/hooks/kiro_hooks.py`, `clients/kiro/agents/*.json`)

- `KIRO_LAUNCHER`: the one-line program the descriptors carry today, moved into a constant.
- `kiro_command(event, interpreter=hooks.SHARED_INTERPRETER) -> str`:
  `f'{interpreter} {" ".join(hooks.INTERPRETER_FLAGS)} -c "{KIRO_LAUNCHER}" {event}'`.
- Every descriptor hook command equals `kiro_command(<its event>)` (AC-3.4); today's strings already do, so no
  descriptor changes. The docstring's usage lines show the descriptor form, state that the host must resolve
  `python`, and drop "`python` resolves on PATH" (AC-4.3).

### D7 — The texts (AC-4)

- `prompts/setup-claude.txt` Part 6.2, before the sentence holding `hooks.py selftest`, Part 12.1, before the
  `selftest` command line of its bash block, and Part 12.2, where the block replaces the `hooks` object: the block
  names `python` and is shared; on every machine run `python .claude/hooks/hooks.py registration --local` (on a host
  without `python`, `python3 .claude/hooks/hooks.py registration --local`) and then `selftest`, both without
  activating the project's venv first (they need only the standard library): the command judges the PATH of the
  shell that runs it, the hooks start with Claude Code's own environment, and a venv's `bin` always holds a `python`;
  on a host without `python` it records `python3` entries in the local settings file.
- `prompts/update.txt`: item 6 ("The hooks are Python."), where the block is re-pasted, gives the same reason and
  says the command runs at step 9. Step 9 runs it in the main checkout after the fast-forward and before that step's
  `selftest`, both without the venv activated, as setup-claude.txt says. On every machine it runs after that
  machine's fast-forward, including the PR's single post-merge step.
  It never runs in the update worktree: run from a linked worktree on macOS or Linux it writes the main checkout's
  local settings file, whose running sessions reload it at once while their dispatcher is the previous release. Item
  8 ("Prove it.") adds that on a host without `python` the self-test's per-host line and the per-host half of
  `registration --check`, there and in the setup prompt's checklist, judge the local settings file's record (on macOS
  and Linux the main checkout's) against the new release. In the update worktree that line's FAIL, and an exit 1
  from the per-host half alone, are expected; their `registration --local` remedy, like the command of setup-claude.txt
  Part 6.2, Part 12.1 and Part 12.2 applied there in step 5, waits for step 9, which brings the record current.
- `prompts/setup-kiro.txt`: before Part 8A copies the descriptors, on macOS and Linux, `hooks.py interpreter` (started
  with whichever of `python`, `python3` the host has) must print `python`; otherwise stop — Kiro has no per-host
  layer for an agent's hooks, so on that host no gate would start — and make `python` resolve first. Its "Why
  `python`" paragraph drops "resolves on PATH on every machine".

## Test plan

Tests in `src/hooks/tests/test_hook_interpreter.py` (the D1 rows) and `src/hooks/tests/test_dispatcher.py` (the rest)
unless named; "subprocess" marks a real child process (no pytest marker). The restricted PATHs are scratch directories
holding exactly the interpreter names a case needs: on POSIX a symlink per name to `sys.executable`; on Windows a
`sys.executable -m venv --without-pip` whose `Scripts` keeps only the redirector, copied to `python3.exe` and/or kept
as `python.exe`, beside its `pyvenv.cfg` (the redirector starts `home`'s `python.exe` whatever its own name, CPython
`PC/venvlauncher.c`). A child is spawned by the absolute path `shutil.which(command, path=restricted)` returns,
asserted to lie inside the scratch directory, with `args`, the payload on stdin, `PATH=restricted` and
`CLAUDE_PROJECT_DIR` of a scratch project with the framework installed.

D1 rows (`test_hook_interpreter.py`):

- AC-3.1, AC-3.2, UB-3 — `test_the_resolver_prefers_python_then_python3`: a fake `which` per case — both, only
  python3, the Store alias for python, a `.bat` hit on Windows, neither (raises; the message names both).
- D1 — `test_the_local_settings_file_of_a_linked_worktree`: a scratch repository with a linked worktree; the main
  checkout's file on POSIX, the worktree's own on Windows; an unreadable `.git` file, a common dir not named `.git`
  and a main checkout made by `git init --separate-git-dir <dir>/.git` keep the project's own file; the worktree's
  `refs_fingerprint` is not `None` and equals the main checkout's.
- UB-4 — `test_python_interpreter_is_unchanged`: the venv interpreter when present, else `sys.executable`.

Dispatcher rows (`test_dispatcher.py`):

- AC-3.1 — `test_only_the_resolver_looks_an_interpreter_up`: an AST scan of the top-level `*.py` of the hooks
  directory (`HOOKS_DIR.glob("*.py")`, as `_install` copies), leaving out project gates (`hooks._is_project_gate`),
  finds no `shutil.which` call outside `hook_interpreter`. `tests/` is left out: its spawn helper resolves the
  harness's `command` with `shutil.which`, as AC-5.1 requires, and is not a hook.
- AC-2.1, AC-3.3, UB-1 — `test_registration_block_is_the_launcher_in_exec_form` unchanged, plus
  `test_the_per_host_block_differs_only_by_command_and_marker`, which also asserts
  `registration_block(interpreter='python') == registration_block()`,
  `SHARED_INTERPRETER == lib.HOOK_INTERPRETERS[0]`, each shared entry's `timeout` equal to
  `REGISTRATION_TIMEOUTS[event]` and its matcher equal to `tool_matcher(event, HERE)`.
- AC-1.1, AC-1.5, AC-2.2, AC-3.2 — `test_local_registration_writes_removes_and_preserves`: a fixed answer; python3
  writes the entries beside an `env` block, a project entry whose args name a `*hooks.py` script, and a pasted shared
  entry; python removes only the per-host hooks, keeping a project hook added to a per-host entry; an absent file
  stays absent; a file holding a list, a `hooks` array, an event object each exit 2 untouched; a `write_json_atomic`
  that returns `False` exits 2 naming the file; a resolver error exits 2 and writes nothing.
- AC-1.4, UB-2 — `test_registration_check_reports_per_host_drift`: `per_host_check` with fixed answers on missing,
  stale and equal entries; `main` with `registration --check` and the printed block pasted: resolver fixed to
  `python3`, exit 1 naming `registration --local`, then 0 after `local_registration`; resolver fixed to `python` with
  per-host entries present, exit 1. The three existing `--check` tests stay green: the two in-process ones are
  unchanged (they call `registration_check`), the command-line one's child gets the python-only PATH.
- AC-3.2 — `test_a_host_without_an_interpreter_is_reported`: `hooks.lib.hook_interpreter` raises
  `HookInterpreterNotFoundError`; with a `WindowsApps` path in `details`, the first interpreter line of
  `_selftest_checks` FAILs with today's Store-alias remedy; with every value `None`, with "no python on PATH". `main`
  with `interpreter` exits 2, stderr holding the raised error's message; given a fixed answer it prints
  `<name> <path>` and exits 0.
- AC-3.5 — `test_without_the_library_the_per_host_commands_refuse`: with `hooks.lib` set to `None` and `LIB_ERROR`
  set, `main` with `registration --local` and with `interpreter` exits 2 naming `LIB_ERROR`, and no local settings
  file appears; `--check`, over the block printed in that state, exits 0 and says the per-host half was not checked.
- AC-1.2, AC-5.1 (subprocess) — `test_a_python3_only_path_starts_the_per_host_entry`: on a python3-only PATH, run
  `registration --local` with the scratch `python3`; `which("python")` is `None`; the written per-host entry, spawned
  as above, blocks `git commit --no-verify` (exit 2, `forbidden`).
- AC-5.2 (subprocess) — `test_a_python_only_path_starts_the_shared_entry`: the shared entry blocks the same command.
- AC-2.3, AC-5.2 (subprocess) — `test_a_per_host_entry_steps_aside_on_a_both_path`: the per-host entry with the
  blocking payload exits 0 with empty stdout and stderr, and the scratch project's file list, leaving out
  `__pycache__` directories (`-I` does not imply `-B`), is the same before and after.
- UB-5 (subprocess) — the existing fail-open test gains a per-host spawn without a dispatcher: exit 0.
- AC-1.3, AC-2.4 (subprocess) — `test_the_selftest_judges_the_per_host_record`: `hooks.py selftest` in an installed
  scratch project, run by the scratch interpreter. Under the python3-only PATH the interpreter lines name `python3`,
  "PreToolUse blocks `git commit --no-verify`" is PASS, and the new line is FAIL naming `registration --local`, then
  PASS after it runs; under the python-only PATH the interpreter lines name `python` and the new line is PASS.

Text rows (`test/`):

- AC-3.4 — `test/test_kiro_hook_commands.py`: every `clients/kiro/agents/*.json` hook command equals
  `kiro_command(event)`.
- AC-4.1..AC-4.3 — `test/test_setup_prompts_hook_interpreter.py`:
  `python3 .claude/hooks/hooks.py registration --local` precedes the sentence holding `hooks.py selftest` in
  `setup-claude.txt` Part 6.2, the `selftest` command
  line of Part 12.1's bash block and the `selftest` of `update.txt` step 9; Part 12.2 holds it; step 9 names
  `every machine`; Part 6.2 and step 9 name `venv`; in `setup-kiro.txt` the paragraph holding
  `hooks.py interpreter` names `macOS` and `Linux` and precedes the `mkdir -p .kiro/agents` of 8A.1; no prompt and
  neither module docstring holds "resolves on PATH on every machine" or "`python` resolves on PATH".

The Kiro pin and the phrase tests live in `test/` because the hooks suite is also installed into projects, where
`clients/` and `prompts/` do not exist.

## End-to-end check

E2E: the subprocess rows above start a registered entry as Claude Code does under a python3-only, a python-only and a
both PATH; they run in CI's `verify` job (`.github/workflows/ci.yml`, `run_checks.py --group tests`, which collects
`src/hooks/tests`), with no skip on any platform.

## Residuals

- A python3-only Kiro host cannot start the Kiro gates (DL-003); findings-ledger row and a note on #96.
- On a python3-only Claude host the shared `python` entry fails to start beside the per-host entry — a non-blocking
  error and a `hook failed` notice per event (DL-002).
- Nothing writes the per-host record by itself (no hook can start on such a host to do it): a fresh clone there is
  ungated until `registration --local` runs, and after a release that changes the registration the record is stale
  until it runs again; `selftest` and `--check` report both.
- On macOS and Linux every checkout of a clone shares one per-host record, while the block derives its matchers from
  the gates of the checkout that wrote it. A worktree whose gates or release differ fails `per_host_check`, and its
  `registration --local` remedy, run there, rewrites the record for every checkout. A checkout whose dispatcher lacks
  an event the record holds exits 2 on it (`main`'s unknown-event branch), which Claude Code reads as a block on
  every event that can block (code.claude.com hooks, exit code 2), and so does one rolled back to such a release.
- Claude Code before v2.1.211, and the home-directory and file-ownership cases its documentation lists, keep the
  local file in the starting directory; `local_settings_file` does not model them, so there `selftest` and `--check`
  judge a file Claude Code does not load, in the ownership case another user's. Hook loading from the main checkout's
  local file is documented through permission approvals only.
- A Windows host whose only Python is the install manager's alias is judged the Store alias, as `selftest` does today
  (UB-3); `setup-kiro.txt` runs its interpreter check on macOS and Linux only, because on Windows it would stop this
  host. A `python` that resolves but does not run (or is Python 2) leaves the host ungated, as today.
- A host that gained `python` while its hook library cannot be imported runs the degraded path twice: the per-host
  hook cannot ask the resolver, so it dispatches beside the shared entry (D4).
- Rollback: an older dispatcher ignores the marker, so a host that gained `python` runs each gate twice until the
  per-host entries are removed by hand; concurrent writes to the local file by Claude Code or `scoped-temp-init` can
  lose one write.
