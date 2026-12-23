# Design — issue #96: start every gate on hosts that have only python3

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-002, DL-003).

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

One resolver in `hooklib` answers which interpreter a hook starts on this host: `python` when it resolves to a real
file, else `python3`. The shared registration in the tracked `.claude/settings.json` keeps naming `python`, so a
python host is untouched. On a host whose answer is `python3`, `hooks.py registration --local` writes the same
entries into the gitignored `.claude/settings.local.json`, naming `python3` and ending with a per-host marker. Claude
Code runs the entries of both files side by side ("Hooks merge across files rather than replacing each other",
code.claude.com settings-reference `hooks`). The per-host entries step aside, exit 0 at once, whenever `python`
resolves, so a host that later gains `python` never runs a gate twice. The self-test and `registration --check`
judge the per-host record through the same resolver. Kiro has no per-host layer for an agent's hooks (DL-003), so its
descriptors keep `python`, built by the same builder, and `setup-kiro.txt` checks the host through the resolver.

## Design

### D1 — The resolver (`src/hooks/hooklib.py`)

```python
HOOK_INTERPRETERS = ("python", "python3")   # the order is the preference; [0] is the shared interpreter

@dataclass(frozen=True)
class HookInterpreter:
    name: str   # what a registration names as `command`
    path: str   # what that name resolved to on this PATH

class InterpreterNotFound(Exception):
    def __init__(self, message: str, details: Optional[Dict[str, Optional[str]]] = None) -> None: ...

def is_store_alias(path: str) -> bool: ...        # "WindowsApps" in path — today's `_probe_interpreter` test
def hook_interpreter(which: Callable[[str], Optional[str]] = shutil.which) -> HookInterpreter: ...
```

`hook_interpreter` returns the first name of `HOOK_INTERPRETERS` that `which` resolves to a path that is not the
Microsoft Store alias, and raises `InterpreterNotFound` otherwise; its message names both names and what each
resolved to (`details` maps name → path or `None`). It only looks names up: it never starts an interpreter, so it is
cheap enough for every hook start and never triggers the macOS `/usr/bin/python3` developer-tools dialog. The `which`
parameter is the test seam. It is defined before `selftest()`, which stays the module's last definition
(`test_hook_state_lib.py`). `python_interpreter` is unchanged (UB-4).

### D2 — The registration (`src/hooks/hooks.py`)

- `SHARED_INTERPRETER = "python"`, pinned by a test to `lib.HOOK_INTERPRETERS[0]`; it is a constant of `hooks.py`
  because the shared block is printed even when `hooklib` cannot be imported, as today.
- `PER_HOST_MARKER = "--per-host"`.
- `registration_block(project_dir_placeholder=..., interpreter: Optional[str] = None)`. With no interpreter, or the
  shared one, it prints today's block byte for byte (AC-2.1). With another name it prints the per-host block: the
  same events, matchers and timeouts, `command` = that name, `args` = today's args plus `PER_HOST_MARKER` (AC-1.1,
  AC-3.3).
- `_launch_fields` reads the event as the argument after the launcher, not the last one, and reports whether the
  marker is present, so one comparison serves both files.

### D3 — `registration --local` (`local_registration(project_dir) -> Tuple[int, str]`)

1. Resolve; on `InterpreterNotFound` exit 2 with its message and write nothing (AC-3.2).
2. Read `<project>/.claude/settings.local.json`. Absent → an empty object, created only if step 4 adds entries.
   Unreadable, or not a JSON object → exit 2, the file untouched (UB-3).
3. Remove every framework entry (`_is_framework_entry`) from every event list of `hooks`; drop an event list that
   becomes empty and a `hooks` object that becomes empty. Every other key and entry stays in its place (UB-3).
4. If the answer is not `SHARED_INTERPRETER`, add the per-host block's entry for each event (AC-1.1); else add nothing
   (AC-2.2).
5. Write only when the content changed, atomically (temp file in the same directory + `os.replace`, the temp removed
   on failure, as `gate_scoped_temp` does), `indent=2`, key order preserved. Exit 0, the message naming the
   interpreter and what changed.

The project is `installed_project_dir()`, else the current directory, as `--check` uses. On macOS and Linux a worktree
session reads the main checkout's local file (code.claude.com settings, "Where Claude Code keeps the local file in a
git repository", v2.1.211), so one run in the main checkout covers every worktree session on that host.

### D4 — The step-aside (AC-2.3)

`main()` strips a trailing `PER_HOST_MARKER` before it dispatches. When the marker was present, `hooklib` imported, and
`hook_interpreter()` answers `SHARED_INTERPRETER`, the shared entry is starting the same event on this host: `main()`
reads stdin to its end (the harness writes the payload whatever the hook does) and returns 0 with no output. When the
resolver raises, or `hooklib` cannot be imported, it dispatches as usual: a per-host entry whose host lost every
interpreter cannot be running, and the degraded path decides as today.

### D5 — `registration --check` and the self-test

- `per_host_check(project_dir, interpreter) -> Tuple[bool, str]`: the framework entries of the local file must equal
  the per-host block when `interpreter.name` is not shared, and be absent when it is. Reports name the remedy,
  `<interpreter> .claude/hooks/hooks.py registration --local`, with the interpreter that runs on this host.
- `registration --check` keeps today's comparison of `settings.json` and its codes (UB-2), then adds the per-host
  result: drift, or a resolver error, turns a 0 into 1 and appends the report.
- `_selftest_checks`: the two lines on `python` become "the hook interpreter resolves on PATH" (detail: name → path;
  FAIL with today's Store-alias remedy on `InterpreterNotFound`, AC-3.2) and "the hook interpreter is a working
  interpreter" (`_probe_interpreter(path)`, using `lib.is_store_alias`). The scratch-project spawns use the resolved
  path and, on a per-host host, end with the marker, so the self-test exercises the entry that runs there (AC-1.3).
- A new line "the registered hooks start on this host": PASS on a shared host, or when `per_host_check` passes; FAIL
  with its report otherwise; omitted when no project is installed, like `_registration_line` (AC-1.3, AC-2.4).

### D6 — `hooks.py interpreter`

Prints `<name> <path>` and exits 0, or prints the resolver's message to stderr and exits 2. It is how
`setup-kiro.txt` checks a Kiro host (AC-4.2) and how an operator sees the answer without reading code.

### D7 — Kiro (`src/hooks/kiro_hooks.py`, `clients/kiro/agents/*.json`)

- `KIRO_LAUNCHER`: the one-line program the descriptors carry today, moved into a constant.
- `kiro_command(event, interpreter=hooks.SHARED_INTERPRETER) -> str`:
  `f'{interpreter} {" ".join(hooks.INTERPRETER_FLAGS)} -c "{KIRO_LAUNCHER}" {event}'`.
- Every descriptor hook command equals `kiro_command(<its event>)` (AC-3.4); today's strings already do, so no
  descriptor changes. The module docstring names the launcher form and the host requirement, and drops the claim
  that `python` resolves on every machine (AC-4.3).

### D8 — The texts (AC-4)

- `prompts/setup-claude.txt` Part 6.2 and the registration step: the block names `python` and is shared; on a host
  without `python`, `python3 .claude/hooks/hooks.py registration --local` records `python3` entries in the local file;
  run `registration --local` then `selftest` on every machine. The "why python" paragraph keeps its measured history
  and drops "resolves on PATH on every machine".
- `prompts/update.txt`: where it re-pastes the block and runs `selftest` / `registration --check`, the same step.
- `prompts/setup-kiro.txt`: before Part 8A copies the descriptors, `python3 src/hooks/hooks.py interpreter` (or
  `python …` on a host that has it) must print `python`; otherwise stop: Kiro has no per-host layer for an agent's
  hooks, a failing `preToolUse` command blocks the tool, so the host must make `python` resolve first.

## Test plan

Unit tests in `src/hooks/tests/test_dispatcher.py` unless named otherwise; `e2e` marks a real subprocess.

- AC-3.1, AC-3.2 — `test_the_resolver_prefers_python_then_python3`: a fake `which` per case — both, only python3, the
  Store alias for python, neither (raises, names both).
- AC-2.1, AC-3.3 — `test_registration_block_is_the_launcher_in_exec_form` unchanged, plus
  `test_the_per_host_block_differs_only_by_command_and_marker`.
- AC-1.1, AC-2.2, UB-3 — `test_local_registration_writes_removes_and_preserves`: a fake resolver; python3 writes the
  entries beside an `env` block and a project entry; python removes them; an absent file stays absent; a file holding
  a list exits 2 untouched.
- AC-1.3, UB-2 — `test_registration_check_reports_per_host_drift`: missing, stale and equal local entries; the shared
  file's codes unchanged.
- AC-2.3 (e2e) — `test_a_per_host_entry_steps_aside_when_python_resolves`: on a python-only PATH, exit 0, empty stdout
  and stderr, no decision-log line.
- AC-1.2, AC-5.1 (e2e) — `test_a_python3_only_path_starts_the_per_host_entry`: `shutil.which` finds no `python` for
  the shared entry; the per-host entry, resolved and spawned as the harness does, blocks `git commit --no-verify`.
- AC-2.2, AC-5.2 (e2e) — `test_a_python_only_path_starts_the_shared_entry`: the shared entry blocks the same command.
- AC-3.4 — `test/test_kiro_hook_commands.py`: every `clients/kiro/agents/*.json` hook command equals
  `kiro_command(event)`.
- AC-4.1..AC-4.3 — phrase tests in the same module: the prompts name `registration --local` before `selftest`,
  `hooks.py interpreter` before Part 8A, and no longer say `python` resolves on every machine.
- UB-1, UB-5 — the existing `test_dispatcher.py` cases (the launcher fails open; the registration) stay green
  unchanged.

The restricted PATHs: a scratch directory holding only one interpreter name — on POSIX a symlink named `python3` (or
`python`) to `sys.executable`; on Windows a `python -m venv --without-pip` whose `Scripts` keeps only the redirector,
renamed to `python3.exe` (or kept as `python.exe`), beside its `pyvenv.cfg`. The child gets that PATH and
`CLAUDE_PROJECT_DIR` of a scratch project with the framework installed (`_install`). The Kiro pin and phrase tests
live in `test/` because the hooks suite is also installed into projects, where `clients/` and `prompts/` do not exist.

## End-to-end check

E2E: the three `e2e` rows above launch a registered entry as a real subprocess under a python3-only PATH and a
python-only PATH; they run in CI's `verify` job (`.github/workflows/ci.yml`, `run_checks.py --group tests`), with no
skip on any platform.

## Residuals

- A python3-only Kiro host cannot start the Kiro gates (DL-003); findings-ledger row and a note on #96.
- On a python3-only Claude host the shared `python` entry fails to start beside the per-host entry — a non-blocking
  error and a `hook failed` notice per event; Claude Code offers no layer that removes a project-file hook (DL-002).
- Windows worktree sessions read their own local file; a Windows host whose `python` is only the Store alias but has
  a real `python3` gets per-host entries the fresh worktree lacks (the main checkout's sessions are covered).
- Whether Claude Code loads hooks from the main checkout's local file in a worktree session is documented through
  permissions only.
