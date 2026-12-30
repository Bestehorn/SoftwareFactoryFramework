"""End-to-end check of the framework root (issue #182, AC-5.1 and AC-5.2, with AC-1.1, AC-1.2 and AC-2.1; design
§ End-to-end check, D5, D7).

``test/e2e_installer/pytest.ini`` collects this module; the default collection never does. At import it loads one
helper module by path, ``src/payload/test/test_framework_update_check_e2e.py``, under its own ``sys.modules`` key (as
``e2e_installer._load_by_path`` loads it), for ``child_environment``, ``run_bounded``, ``CHILD_TIMEOUT_SECONDS`` and
``UpdateProject.identity``; it loads nothing from ``e2e_installer.py`` and imports no framework module: every script
runs as a child ``sys.executable``.

The world (``FrameworkRootWorld``), built in each test's ``tmp_path`` inside the test body:

1. The root, ``tmp_path/root``, a plain directory: ``src/hooks/*.py`` copied to ``.claude/hooks/``, the tree of
   ``src/payload/scripts/`` to ``scripts/`` without ``__pycache__``, and ``config/framework.json`` holding
   ``{"delivery": {"host": "github"}}``; no credentials file.
2. The target, ``tmp_path/target``: a git repository with one committed file and the root record
   ``json.dumps({"root": <the root as_posix>})`` in ``.git/framework-root.json``.

The runs, each a child process whose working directory is the target:

3. A gate: the PreToolUse args of the block that ``root/.claude/hooks/hooks.py registration`` prints, started with
   ``sys.executable`` in place of the registered ``command``, ``CLAUDE_PROJECT_DIR`` the target in the child's
   environment only, and a Bash payload of ``git worktree add ../x -b issue-7-x``. The root's claim gate reads the
   root's settings and runs the root's ``github_wrapper.py``, which refuses for the missing credential before any
   request: exit 0, ``claim-before-worktree: no verdict for issue #7`` on standard error, and a ``NO_VERDICT`` line for
   ``issue=7`` in ``root/.claude/agent-state/issue-work-orchestrator/.hook-decisions/``.
4. A ledger write, ``root/scripts/memory_compile.py ledger add``: exit 0 and the row in
   ``root/docs/findings-ledger.md``, none in the target.
5. A settings read, ``root/scripts/framework_settings.py get delivery.host``: exit 0 and
   ``"github" (config/framework.json)``.
6. The target is clean: ``git status --porcelain --untracked-files=all`` with an empty ``core.excludesFile`` outside
   the target prints nothing.

Rows:

* ``test_a_gate_runs_from_the_framework_root`` (AC-1.1, AC-1.2, AC-5.1): steps 1 to 3.
* ``test_a_ledger_write_lands_under_the_framework_root`` (AC-2.1, AC-5.1): steps 1, 2 and 4.
* ``test_a_settings_read_comes_from_the_framework_root`` (AC-2.1, AC-5.1): steps 1, 2 and 5.
* ``test_the_target_clone_stays_clean`` (AC-5.1, AC-5.2): steps 1 to 6, each run's assertions, then the status.

Every git call passes ``-C <target>``, ``UpdateProject.identity``'s options (hooks off, a fixed user, no signing, no
newline conversion) and the empty ``core.excludesFile``, so neither a global ignore list nor a global setting hides or
invents a change. Everything is local: no network, no forge, no credential, and no variable of this process's
environment is set.

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on Ubuntu
and Windows). Needs git on PATH.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Sequence

# --- The helper module, loaded by path ------------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
UPDATE_E2E_PATH = CHECKOUT / "src" / "payload" / "test" / "test_framework_update_check_e2e.py"
#: This module's `sys.modules` key for the update check's end-to-end module, distinct from the name a collection would
#: give it and from the installer check's key.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_framework_root_e2e"


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file `path` as the module `name`, once per process; it is registered in `sys.modules` before it runs, so
    its dataclasses resolve their module."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, "__file__", ""))).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


update_e2e = _load_by_path(path=UPDATE_E2E_PATH, name=UPDATE_E2E_MODULE)

# --- The sources the root is built from (design § End-to-end check, step 1) -----------------------------------------
HOOKS_SOURCE = CHECKOUT / "src" / "hooks"
SCRIPTS_SOURCE = CHECKOUT / "src" / "payload" / "scripts"
PYTHON_PATTERN = "*.py"
PYCACHE_DIR_NAME = "__pycache__"
MISSING_SOURCE = "{path} is not a file: the root is built from this checkout's sources (design § End-to-end check)"

# --- The world's directories and files ------------------------------------------------------------------------------
ROOT_DIR_NAME = "root"
TARGET_DIR_NAME = "target"
GIT_OPTIONS_DIR_NAME = "git-options"
NO_EXCLUDES_NAME = "no-excludes"
CLAUDE_DIR_NAME = ".claude"
HOOKS_RELATIVE = Path(CLAUDE_DIR_NAME) / "hooks"
DISPATCHER_NAME = "hooks.py"
SCRIPTS_DIR_NAME = "scripts"
MEMORY_COMPILE_NAME = "memory_compile.py"
SETTINGS_SCRIPT_NAME = "framework_settings.py"
#: The scripts steps 4 and 5 run from the root's `scripts/`.
RUN_SCRIPTS = (MEMORY_COMPILE_NAME, SETTINGS_SCRIPT_NAME)
SETTINGS_RELATIVE = "config/framework.json"
LEDGER_RELATIVE = "docs/findings-ledger.md"
GIT_DIR_NAME = ".git"
#: The root record (design D1): its name in the git common directory and its one member.
ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
#: D1's printable ASCII, space through tilde: a root path outside it cannot be written as a usable record.
PRINTABLE_FIRST = " "
PRINTABLE_LAST = "~"
TARGET_FILE_NAME = "README.md"
TARGET_FILE_TEXT = "# The target clone\n"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
JSON_INDENT = 2

# --- The root's settings and the settings read (steps 1 and 5) ------------------------------------------------------
FIELD_DELIVERY = "delivery"
FIELD_HOST = "host"
HOST_GITHUB = "github"
SETTINGS_GET = "get"
SETTINGS_KEY = "delivery.host"
#: What `get delivery.host` prints: the value as JSON and its origin, named relative to the root it was read from (D8).
SETTINGS_LINE = f'"{HOST_GITHUB}" ({SETTINGS_RELATIVE})'

# --- The ledger write (step 4) --------------------------------------------------------------------------------------
LEDGER_ADD = ("ledger", "add")
LEDGER_SUBJECT = "framework root"
LEDGER_FINDING = "a ledger row written from the target clone"
LEDGER_EVIDENCE = "the framework root end-to-end check"
LEDGER_WHY = "a fixture row"
LEDGER_STATUS = "open"
LEDGER_OPTIONS = (
    ("--subject", LEDGER_SUBJECT),
    ("--finding", LEDGER_FINDING),
    ("--evidence", LEDGER_EVIDENCE),
    ("--why", LEDGER_WHY),
)
#: The row `ledger add` writes is `| <date> | <subject> | <finding> | <evidence> | <why> | <status> |`; this is its
#: end after the date cell, the status the default.
LEDGER_ROW_END = f" | {LEDGER_SUBJECT} | {LEDGER_FINDING} | {LEDGER_EVIDENCE} | {LEDGER_WHY} | {LEDGER_STATUS} |"
ROW_START = "| "

# --- The registration and the gate (step 3) -------------------------------------------------------------------------
REGISTRATION = "registration"
FIELD_HOOKS = "hooks"
FIELD_COMMAND = "command"
FIELD_ARGS = "args"
EVENT_PRE_TOOL_USE = "PreToolUse"
#: The `command` of the shared registration, which this check replaces with `sys.executable`.
REGISTERED_COMMAND = "python"
#: The variable Claude Code sets for a hook: the directory the session started in.
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
FIELD_SESSION_ID = "session_id"
FIELD_CWD = "cwd"
FIELD_EVENT = "hook_event_name"
FIELD_TOOL_NAME = "tool_name"
FIELD_TOOL_INPUT = "tool_input"
FIELD_TOOL_COMMAND = "command"
SESSION_ID = "e2e18200-1111-2222-3333-444455556666"
SHELL_TOOL = "Bash"
ISSUE_NUMBER = 7
WORKTREE_COMMAND = f"git worktree add ../x -b issue-{ISSUE_NUMBER}-x"
EXIT_ALLOW = 0
EXIT_SUCCESS = 0
CLAIM_GATE = "claim-before-worktree"
NO_VERDICT = "NO_VERDICT"
NO_VERDICT_NOTICE = f"{CLAIM_GATE}: no verdict for issue #{ISSUE_NUMBER}"
ISSUE_DETAIL = f"issue={ISSUE_NUMBER}"
#: The hook decision log under an agent-state directory (`hooklib.decision_log`): one `<date>.log` per UTC day, each
#: line the stamp, the gate, the decision and the detail, TAB-separated.
DECISIONS_RELATIVE = Path(CLAUDE_DIR_NAME) / "agent-state" / "issue-work-orchestrator" / ".hook-decisions"
DECISION_LOG_PATTERN = "*.log"
DECISION_SEPARATOR = "\t"
DECISION_FIELDS = 4
GATE_FIELD = 1
DECISION_FIELD = 2
DETAIL_FIELD = 3

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: the target clone and its status need it"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
DIRECTORY_FLAG = "-C"
EXCLUDES_SETTING = "core.excludesFile={path}"
INIT: Sequence[str] = ("init", "--quiet")
ADD: Sequence[str] = ("add", "--")
COMMIT: Sequence[str] = ("commit", "--quiet", "-m", "Start the target clone")
STATUS: Sequence[str] = ("status", "--porcelain", "--untracked-files=all")


# --- The world ------------------------------------------------------------------------------------------------------


def write_text(*, path: Path, text: str) -> None:
    """Write `text` byte for byte, LF line endings, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


class FrameworkRootWorld:
    """The framework root and the target clone of design § End-to-end check under one temporary directory, and the
    child processes of steps 3 to 6."""

    def __init__(self, *, base: Path) -> None:
        self.base = base
        self.root = base / ROOT_DIR_NAME
        self.target = base / TARGET_DIR_NAME
        self.git_options = update_e2e.UpdateProject(root=base / GIT_OPTIONS_DIR_NAME, client=update_e2e.CLAUDE_CLIENT)
        self.no_excludes = base / NO_EXCLUDES_NAME

    def build(self) -> FrameworkRootWorld:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        for source in (HOOKS_SOURCE / DISPATCHER_NAME, *(SCRIPTS_SOURCE / name for name in RUN_SCRIPTS)):
            assert source.is_file(), MISSING_SOURCE.format(path=source)
        self.git_options.no_hooks.mkdir(parents=True)
        write_text(path=self.no_excludes, text="")
        self.build_root()
        self.build_target()
        return self

    def build_root(self) -> None:
        """Step 1: the hooks, the scripts and the settings, and no credentials file."""
        hooks = self.root / HOOKS_RELATIVE
        hooks.mkdir(parents=True)
        for source in sorted(HOOKS_SOURCE.glob(pattern=PYTHON_PATTERN)):
            shutil.copy2(src=str(source), dst=str(hooks / source.name))
        shutil.copytree(
            src=str(SCRIPTS_SOURCE),
            dst=str(self.root / SCRIPTS_DIR_NAME),
            ignore=shutil.ignore_patterns(PYCACHE_DIR_NAME),
        )
        settings = {FIELD_DELIVERY: {FIELD_HOST: HOST_GITHUB}}
        write_text(path=self.root / SETTINGS_RELATIVE, text=json.dumps(obj=settings, indent=JSON_INDENT) + LINE_FEED)

    def build_target(self) -> None:
        """Step 2: a repository with one committed file and the root record naming the root."""
        self.target.mkdir()
        self.git(args=INIT)
        write_text(path=self.target / TARGET_FILE_NAME, text=TARGET_FILE_TEXT)
        self.git(args=[*ADD, TARGET_FILE_NAME])
        self.git(args=COMMIT)
        value = self.root.as_posix()
        outside = sorted({character for character in value if not PRINTABLE_FIRST <= character <= PRINTABLE_LAST})
        assert not outside, f"the root {value} holds {outside}, outside the record's printable ASCII (design D1)"
        write_text(path=self.target / GIT_DIR_NAME / ROOT_RECORD_NAME, text=json.dumps(obj={ROOT_MEMBER: value}))

    def git(self, *, args: Sequence[str]) -> str:
        """One git command in the target, with the empty excludes file and the identity options; a failure is an
        assertion that names it."""
        excludes = [COMMAND_FLAG, EXCLUDES_SETTING.format(path=self.no_excludes.as_posix())]
        argv = [GIT_PROGRAM, *excludes, *self.git_options.identity(), DIRECTORY_FLAG, self.target.as_posix(), *args]
        completed = update_e2e.run_bounded(argv=argv, cwd=self.base)
        assert completed.returncode == GIT_SUCCESS, (
            f"git {' '.join(args)} failed; {update_e2e.outcome(completed=completed)}"
        )
        return str(completed.stdout)

    def pre_tool_use_args(self) -> List[str]:
        """The args of the PreToolUse hook of the block the root's dispatcher prints for `registration`."""
        dispatcher = self.root / HOOKS_RELATIVE / DISPATCHER_NAME
        assert dispatcher.is_file(), MISSING_SOURCE.format(path=dispatcher)
        completed = update_e2e.run_bounded(argv=[sys.executable, str(dispatcher), REGISTRATION], cwd=self.root)
        assert completed.returncode == EXIT_SUCCESS, (
            f"the root's registration fails; {update_e2e.outcome(completed=completed)}"
        )
        try:
            block = json.loads(s=completed.stdout)
        except ValueError as error:
            raise AssertionError(f"the root's registration prints no JSON ({error}): {completed.stdout!r}") from error
        entries = block.get(FIELD_HOOKS, {}).get(EVENT_PRE_TOOL_USE, []) if isinstance(block, dict) else []
        hooks = [hook for entry in entries for hook in entry.get(FIELD_HOOKS, [])]
        assert len(hooks) == 1, f"the registration holds one {EVENT_PRE_TOOL_USE} hook, not {hooks}"
        hook = hooks[0]
        assert hook.get(FIELD_COMMAND) == REGISTERED_COMMAND, f"the {EVENT_PRE_TOOL_USE} hook is {hook}"
        args = hook.get(FIELD_ARGS)
        assert isinstance(args, list) and all(isinstance(arg, str) for arg in args), f"its args are {args!r}"
        return [str(arg) for arg in args]

    def gate(self) -> subprocess.CompletedProcess[str]:
        """Step 3: the registered PreToolUse hook as Claude Code starts it, `sys.executable` for its `command`, with
        `CLAUDE_PROJECT_DIR` the target in the child's environment only and the worktree command as its payload."""
        argv = [sys.executable, *self.pre_tool_use_args()]
        environment: Dict[str, str] = {**update_e2e.child_environment(), PROJECT_DIR_VARIABLE: str(self.target)}
        payload = {
            FIELD_SESSION_ID: SESSION_ID,
            FIELD_CWD: str(self.target),
            FIELD_EVENT: EVENT_PRE_TOOL_USE,
            FIELD_TOOL_NAME: SHELL_TOOL,
            FIELD_TOOL_INPUT: {FIELD_TOOL_COMMAND: WORKTREE_COMMAND},
        }
        timeout = update_e2e.CHILD_TIMEOUT_SECONDS
        try:
            return subprocess.run(
                args=argv,
                cwd=str(self.target),
                env=environment,
                input=json.dumps(obj=payload),
                capture_output=True,
                encoding=TEXT_ENCODING,
                errors=DECODE_ERRORS,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as expired:
            raise AssertionError(f"the gate in {self.target} did not end within {timeout} s") from expired

    def decision_lines(self) -> List[str]:
        """Every line of the hook decision log under the root's agent state, oldest file first."""
        directory = self.root / DECISIONS_RELATIVE
        if not directory.is_dir():
            return []
        return [
            line
            for path in sorted(directory.glob(pattern=DECISION_LOG_PATTERN))
            for line in path.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines()
        ]

    def ledger_add(self) -> subprocess.CompletedProcess[str]:
        """Step 4: the root's `memory_compile.py ledger add` from the target."""
        script = self.root / SCRIPTS_DIR_NAME / MEMORY_COMPILE_NAME
        assert script.is_file(), MISSING_SOURCE.format(path=script)
        options = [part for option in LEDGER_OPTIONS for part in option]
        completed: subprocess.CompletedProcess[str] = update_e2e.run_bounded(
            argv=[sys.executable, str(script), *LEDGER_ADD, *options], cwd=self.target
        )
        return completed

    def settings_get(self) -> subprocess.CompletedProcess[str]:
        """Step 5: the root's `framework_settings.py get delivery.host` from the target."""
        script = self.root / SCRIPTS_DIR_NAME / SETTINGS_SCRIPT_NAME
        assert script.is_file(), MISSING_SOURCE.format(path=script)
        completed: subprocess.CompletedProcess[str] = update_e2e.run_bounded(
            argv=[sys.executable, str(script), SETTINGS_GET, SETTINGS_KEY], cwd=self.target
        )
        return completed

    def status(self) -> str:
        """Step 6: `git status --porcelain --untracked-files=all` of the target."""
        return self.git(args=STATUS)


def build_world(*, tmp_path: Path) -> FrameworkRootWorld:
    return FrameworkRootWorld(base=tmp_path).build()


# --- The judges -----------------------------------------------------------------------------------------------------


def is_claim_no_verdict(*, line: str) -> bool:
    """`line` is the claim gate's `NO_VERDICT` decision for issue 7."""
    fields = line.split(sep=DECISION_SEPARATOR, maxsplit=DECISION_FIELDS - 1)
    return (
        len(fields) == DECISION_FIELDS
        and fields[GATE_FIELD] == CLAIM_GATE
        and fields[DECISION_FIELD] == NO_VERDICT
        and fields[DETAIL_FIELD].split()[:1] == [ISSUE_DETAIL]
    )


def gate_failures(*, world: FrameworkRootWorld, completed: subprocess.CompletedProcess[str]) -> List[str]:
    """Step 3: the gate exited 0, said on standard error that it reached no verdict for issue 7, and logged that under
    the root's agent state, which only the root's dispatcher reading the root's settings and running the root's
    wrapper does (AC-1.1, AC-1.2; design D5)."""
    failures: List[str] = []
    if completed.returncode != EXIT_ALLOW:
        failures.append(
            f"the gate exits {completed.returncode}, not {EXIT_ALLOW}; {update_e2e.outcome(completed=completed)}"
        )
    if NO_VERDICT_NOTICE not in completed.stderr:
        failures.append(
            f"the gate's standard error holds no {NO_VERDICT_NOTICE!r}: the root's claim gate did not run the root's "
            f"wrapper; {update_e2e.outcome(completed=completed)}"
        )
    lines = world.decision_lines()
    if not any(is_claim_no_verdict(line=line) for line in lines):
        failures.append(
            f"{world.root / DECISIONS_RELATIVE} holds no {NO_VERDICT} line of {CLAIM_GATE} for {ISSUE_DETAIL}: the "
            f"gate did not log under the framework root; its lines: {lines}"
        )
    return failures


def ledger_failures(*, world: FrameworkRootWorld, completed: subprocess.CompletedProcess[str]) -> List[str]:
    """Step 4: `ledger add` exited 0 and wrote its row into the root's ledger, and the target holds no ledger
    (AC-2.1)."""
    failures: List[str] = []
    if completed.returncode != EXIT_SUCCESS:
        failures.append(
            f"ledger add exits {completed.returncode}, not {EXIT_SUCCESS}; {update_e2e.outcome(completed=completed)}"
        )
    ledger = world.root / LEDGER_RELATIVE
    lines = ledger.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines() if ledger.is_file() else []
    if not any(line.startswith(ROW_START) and line.endswith(LEDGER_ROW_END) for line in lines):
        failures.append(f"{ledger} holds no row ending {LEDGER_ROW_END!r}: its lines are {lines}")
    if (world.target / LEDGER_RELATIVE).exists():
        failures.append(f"{world.target / LEDGER_RELATIVE} exists: the row was written into the target clone")
    return failures


def settings_failures(*, completed: subprocess.CompletedProcess[str]) -> List[str]:
    """Step 5: `get delivery.host` exited 0 and printed the root's value with its origin (AC-2.1)."""
    failures: List[str] = []
    if completed.returncode != EXIT_SUCCESS:
        failures.append(
            f"get {SETTINGS_KEY} exits {completed.returncode}, not {EXIT_SUCCESS}; "
            f"{update_e2e.outcome(completed=completed)}"
        )
    if completed.stdout.splitlines() != [SETTINGS_LINE]:
        failures.append(
            f"get {SETTINGS_KEY} prints {completed.stdout.splitlines()}, not [{SETTINGS_LINE!r}]: the setting was not "
            f"read from the framework root; {update_e2e.outcome(completed=completed)}"
        )
    return failures


def status_failures(*, world: FrameworkRootWorld) -> List[str]:
    """Step 6: the target's status prints nothing (AC-5.2)."""
    status = world.status()
    if not status:
        return []
    return [
        f"git status --porcelain --untracked-files=all of {world.target} prints {status.splitlines()}, not nothing: "
        "a file leaked into the target clone"
    ]


# --- The rows -------------------------------------------------------------------------------------------------------


def test_a_gate_runs_from_the_framework_root(tmp_path: Path) -> None:
    """Steps 1 to 3 (AC-1.1, AC-1.2, AC-5.1): the registered PreToolUse hook, started from the target, runs the root's
    dispatcher, whose claim gate takes the root's wrapper, reports no verdict for issue 7 on standard error and logs a
    `NO_VERDICT` line under the root's agent state."""
    world = build_world(tmp_path=tmp_path)
    failures = gate_failures(world=world, completed=world.gate())
    assert failures == [], LINE_FEED.join(failures)


def test_a_ledger_write_lands_under_the_framework_root(tmp_path: Path) -> None:
    """Steps 1, 2 and 4 (AC-2.1, AC-5.1): the root's `memory_compile.py ledger add`, run from the target, writes its
    row into the root's `docs/findings-ledger.md` and nothing into the target."""
    world = build_world(tmp_path=tmp_path)
    failures = ledger_failures(world=world, completed=world.ledger_add())
    assert failures == [], LINE_FEED.join(failures)


def test_a_settings_read_comes_from_the_framework_root(tmp_path: Path) -> None:
    """Steps 1, 2 and 5 (AC-2.1, AC-5.1): the root's `framework_settings.py get delivery.host`, run from the target,
    prints the root's `"github"` and names `config/framework.json` as its origin."""
    world = build_world(tmp_path=tmp_path)
    failures = settings_failures(completed=world.settings_get())
    assert failures == [], LINE_FEED.join(failures)


def test_the_target_clone_stays_clean(tmp_path: Path) -> None:
    """Steps 1 to 6 (AC-5.1, AC-5.2): after the gate, the ledger write and the settings read, each acting on the
    framework root, `git status --porcelain --untracked-files=all` of the target prints nothing."""
    world = build_world(tmp_path=tmp_path)
    failures = gate_failures(world=world, completed=world.gate())
    failures.extend(ledger_failures(world=world, completed=world.ledger_add()))
    failures.extend(settings_failures(completed=world.settings_get()))
    failures.extend(status_failures(world=world))
    assert failures == [], LINE_FEED.join(failures)
