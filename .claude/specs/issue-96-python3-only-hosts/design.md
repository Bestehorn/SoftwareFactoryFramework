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
replacing each other", code.claude.com settings-reference `hooks`). A per-host entry steps aside, exits 0 at once,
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

class HookSetupError(Exception):            # the base of the hook-setup errors
    def __init__(self, message: str, details: Optional[Dict[str, Optional[str]]] = None) -> None: ...
class InterpreterNotFoundError(HookSetupError): ...

def is_store_alias(path: str) -> bool: ...  # today's `_probe_interpreter` predicate, moved here unchanged (UB-3)
def hook_interpreter(which: Callable[[str], Optional[str]] = shutil.which) -> HookInterpreter: ...
```

`hook_interpreter` looks up each name of `HOOK_INTERPRETERS` in order — on Windows as `<name>.exe`, because exec form
starts only a real executable there and `shutil.which` would also match a `.bat` or `.cmd` shim (pyenv-win installs
`.bat` shims) — and returns the first that resolves to a path `is_store_alias` rejects not. Otherwise it raises
`InterpreterNotFoundError`, whose message names both names and what each resolved to (`details`: name → path or
`None`). It only looks names up and never starts an interpreter, so it is cheap at every hook start and never triggers
the macOS `/usr/bin/python3` developer-tools dialog. `which` is the test seam. It is defined before `selftest()`,
which stays the module's last definition. `python_interpreter` is unchanged (UB-4). The module docstring drops the
claim that `python` resolves on every machine (AC-4.3).

`local_settings_file(project_dir) -> Path` (also in `hooklib`): on Windows, or when `<project>/.git` is not a file,
`<project>/.claude/settings.local.json`; in a linked worktree on macOS or Linux, the main checkout's — the `gitdir:`
line of `<project>/.git` names the worktree's git dir, its `commondir` file names the common git dir, whose parent is
the main checkout (code.claude.com settings, "Where Claude Code keeps the local file in a git repository"). Any read
or parse failure falls back to the project's own file.

### D2 — The registration (`src/hooks/hooks.py`)

- `SHARED_INTERPRETER = "python"`, pinned by a test to `lib.HOOK_INTERPRETERS[0]`; a constant of `hooks.py` because
  the shared block is printed even when `hooklib` cannot be imported, as today.
- `PER_HOST_MARKER = "--per-host"`; settings field names used by the new code are module constants (`FIELD_HOOKS`,
  `FIELD_COMMAND`, `FIELD_ARGS`), per `coding-standards.md` rule 1.
- `registration_block(project_dir_placeholder=..., interpreter: Optional[str] = None)`. With no interpreter, or the
  shared one, it prints today's block byte for byte (AC-2.1). With another name it prints the per-host block: the same
  events, matchers and timeouts, `command` = that name, `args` = today's args plus `PER_HOST_MARKER` (AC-1.1, AC-3.3).
- `_is_per_host_entry(entry)`: a framework entry whose hook's `args` hold the launcher and end with the marker.
- `_launch_fields` reads the event as the argument after the launcher, not the last one, so one comparison serves the
  shared and the per-host block. `registration_check` itself is otherwise unchanged (UB-2).

### D3 — `registration --local` (`local_registration(project_dir, interpreter) -> Tuple[int, str]`)

`main()` resolves (`InterpreterNotFoundError` → exit 2, AC-3.2; no library → exit 2, AC-3.5) and passes the answer, so
tests call `local_registration` with a fixed answer.

1. The file is `local_settings_file(project_dir)`, the project being `installed_project_dir()`, else the current
   directory, as `--check` uses. Absent → an empty object, created only if step 3 adds entries (AC-2.2).
2. The file, its `hooks` value and each event value must be an object, an object and an array; anything else, or
   unreadable JSON → exit 2, the file untouched (AC-1.5). Remove every per-host entry (`_is_per_host_entry`) from
   every event array, dropping an array that becomes empty and a `hooks` object that becomes empty. Every other key
   and entry stays in place — a project's own hook and a pasted copy of the shared entry included (Claude Code runs an
   identical handler once across settings files, code.claude.com hooks "Hook handler fields").
3. If the answer is not `SHARED_INTERPRETER`, append the per-host block's entry to each of its events (AC-1.1).
4. Write only when the content changed, through `lib.write_json_atomic(path=..., data=..., sort_keys=False)`: the
   helper gains a `sort_keys: bool = True` keyword (its callers unchanged) and removes its temp file when the write
   fails, as `gate_scoped_temp` does. Exit 0, the message naming the interpreter, the file and what changed.

### D4 — The step-aside (AC-2.3)

`main()` strips a trailing `PER_HOST_MARKER` before it dispatches. When the marker was present, `hooklib` imported, and
`hook_interpreter()` answers `SHARED_INTERPRETER`, the shared entry is starting the same event on this host: `main()`
reads stdin to its end (the harness writes the payload whatever the hook does) and returns 0 with no output. When the
resolver raises it dispatches as usual. Without the library it dispatches the degraded path, as the shared entry does
on that host; that a broken library and a host that gained `python` coincide is a residual.

### D5 — `registration --check`, the self-test, `hooks.py interpreter`

- `per_host_check(project_dir, interpreter) -> Tuple[bool, str]`: the per-host entries of the local settings file must
  equal the per-host block when `interpreter.name` is not shared, and be absent when it is. The report names the file
  and the remedy, `<interpreter.name> .claude/hooks/hooks.py registration --local`.
- `main()`'s `--check` branch: `registration_check` as today, then, when the library imports and the resolver answers,
  `per_host_check`; a failure turns a 0 into 1 and appends its report (AC-1.4). A resolver error does the same with
  its message; no library → the report says the per-host half was not checked, the code stays (AC-3.5).
- `_selftest_checks`: its two interpreter lines become "the hook interpreter resolves on PATH" (detail: name → path)
  and "the hook interpreter is a working interpreter" (`_probe_interpreter(path)`, which now calls
  `lib.is_store_alias`). On `InterpreterNotFoundError` the first line FAILs with today's Store-alias remedy when `details` holds a path
  `is_store_alias` accepts, else with today's "no python on PATH" text (AC-3.2). The scratch-project spawns use the
  resolved path and, when the name is not shared, end with the marker, so the self-test exercises the entry that runs
  on this host (AC-1.3).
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
  `python`, and drop the claim that `python` resolves on every machine (AC-4.3).

### D7 — The texts (AC-4)

- `prompts/setup-claude.txt` Part 6.2 and its registration step, and `prompts/update.txt` where it re-pastes the
  block and runs `selftest` / `registration --check`: the block names `python` and is shared; run
  `python .claude/hooks/hooks.py registration --local` — `python3 …` on a host without `python` — then `selftest`, on
  every machine; on a host without `python` it records `python3` entries in the local settings file.
- `prompts/setup-kiro.txt`: before Part 8A copies the descriptors, `hooks.py interpreter` (started with whichever of
  `python`, `python3` the host has) must print `python`; otherwise stop — Kiro has no per-host layer for an agent's
  hooks, so on that host no gate would start — and make `python` resolve first. Its "Why `python`" paragraph drops
  "resolves on PATH on every machine".

## Test plan

Tests in `src/hooks/tests/test_dispatcher.py` unless named; "subprocess" marks a real child process (no pytest
marker). The restricted PATHs are scratch directories holding exactly the interpreter names a case needs: on POSIX a
symlink per name to `sys.executable`; on Windows a `sys.executable -m venv --without-pip` whose `Scripts` keeps only
the redirector, copied to `python3.exe` and/or kept as `python.exe`, beside its `pyvenv.cfg` (the redirector starts
`home`'s `python.exe` whatever its own name, CPython `PC/venvlauncher.c`). A child is spawned by the absolute path
`shutil.which(command, path=restricted)` returns, asserted to lie inside the scratch directory, with `args`, the
payload on stdin, `PATH=restricted` and `CLAUDE_PROJECT_DIR` of a scratch project with the framework installed.

- AC-3.1, AC-3.2, UB-3 — `test_the_resolver_prefers_python_then_python3`: a fake `which` per case — both, only
  python3, the Store alias for python, a `.bat` hit on Windows, neither (raises; the message names both).
- AC-3.1 — `test_only_the_resolver_looks_an_interpreter_up`: an AST scan of the shipped `src/hooks/*.py` finds
  `shutil.which` called only inside `hook_interpreter`.
- AC-2.1, AC-3.3 — `test_registration_block_is_the_launcher_in_exec_form` unchanged, plus
  `test_the_per_host_block_differs_only_by_command_and_marker`.
- AC-1.1, AC-1.5, AC-2.2, AC-3.2 — `test_local_registration_writes_removes_and_preserves`: a fixed answer; python3
  writes the entries beside an `env` block, a project entry whose args name a `*hooks.py` script, and a pasted shared
  entry; python removes only the per-host entries; an absent file stays absent; a file holding a list, a `hooks`
  array, an event object each exit 2 untouched; a resolver error exits 2 and writes nothing.
- AC-1.4, UB-2 — `test_registration_check_reports_per_host_drift`: `per_host_check` with fixed answers on missing,
  stale and equal entries; `registration_check`'s codes unchanged. The two existing `--check` tests stay green: the
  in-process one is unchanged (it never resolves), the command-line one's child gets the python-only PATH.
- D1 — `test_the_local_settings_file_of_a_linked_worktree`: a scratch repository with a linked worktree; the main
  checkout's file on POSIX, the worktree's own on Windows; an unreadable `.git` file falls back.
- AC-1.2, AC-5.1 (subprocess) — `test_a_python3_only_path_starts_the_per_host_entry`: on a python3-only PATH, run
  `registration --local` with the scratch `python3`; `which("python")` is `None`; the written per-host entry, spawned
  as above, blocks `git commit --no-verify` (exit 2, `forbidden`).
- AC-5.2 (subprocess) — `test_a_python_only_path_starts_the_shared_entry`: the shared entry blocks the same command.
- AC-2.3, AC-5.2 (subprocess) — `test_a_per_host_entry_steps_aside_on_a_both_path`: the per-host entry with the
  blocking payload exits 0 with empty stdout and stderr and no new decision-log line.
- UB-5 (subprocess) — the existing fail-open test gains a per-host spawn without a dispatcher: exit 0.
- AC-1.3, AC-2.4 (subprocess) — `test_the_selftest_judges_the_per_host_record`: `hooks.py selftest` in an installed
  scratch project, run by the scratch interpreter under the python3-only PATH (FAIL naming `registration --local`
  before it runs, PASS after) and under the python-only PATH (the new line PASS, the interpreter lines naming
  `python`).
- UB-4 — `test_python_interpreter_is_unchanged`: the venv interpreter when present, else `sys.executable`.
- AC-3.4 — `test/test_kiro_hook_commands.py`: every `clients/kiro/agents/*.json` hook command equals
  `kiro_command(event)`.
- AC-4.1..AC-4.3 — `test/test_setup_prompts_hook_interpreter.py`: in `setup-claude.txt` Part 6.2 and `update.txt`'s
  registration step, `registration --local` precedes that step's `selftest`; in `setup-kiro.txt` `hooks.py
  interpreter` precedes the `mkdir -p .kiro/agents` of 8A.1; no prompt and neither docstring says `python` resolves on
  every machine.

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
- Claude Code before v2.1.211, and the home-directory and file-ownership cases its documentation lists, keep the
  local file in the starting directory; `local_settings_file` does not model them. Hook loading from the main
  checkout's local file is documented through permission approvals only.
- A Windows host whose only Python is the install manager's alias is judged the Store alias, as `selftest` does today
  (UB-3); a `python` that resolves but does not run (or is Python 2) leaves the host ungated, as today.
- Rollback: an older dispatcher ignores the marker, so a host that gained `python` runs each gate twice until the
  per-host entries are removed by hand; concurrent writes to the local file by Claude Code or `scoped-temp-init` can
  lose one write.
