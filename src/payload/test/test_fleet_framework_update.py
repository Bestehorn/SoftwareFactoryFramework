"""Unit tests of the fleet keeper's framework-update stage (issue #167, tier S): ``change.md`` AC-1 to AC-5, UB-2 and
UB-4, with DL-001, DL-003, DL-007, DL-008, DL-011, DL-012 and DL-013 of its decision log.

Loading, as ``test_fleet_keeper.py`` loads the keeper: ``fleet_keeper_fixtures.py`` is loaded by path at import, and
each row loads the keeper with ``fx.load_package(monkeypatch=...)`` in its own body, then asserts each module it reads
with ``Package.module``, the stage module first. Until ``fleet_keeper/stages/framework_update.py`` exists in the
scripts directory every row that reads the stage fails on that assertion; ``test_status_writes_an_update_line_per_
outcome`` reads no stage and fails on its own assertion until plain ``fleet.py status`` writes the ``update`` line.
The rows build ``loop.Keeper`` as ``test_fleet_keeper.py`` ``build_keeper`` builds it, with a ``NullAdapter``, an
``fx.FakeClock`` and their stages, and run ``run_one()`` or ``run()`` through ``fx.bounded_call``. ``subprocess.run``
is the recording double ``RunDouble`` through ``monkeypatch``, so no row starts a process, and each row that runs a
step sets ``sys._xoptions`` itself. Every host root, project and framework root lies under ``tmp_path``.

The interface the rows hold (where ``change.md`` leaves a name or a shape open, the choice is stated here):

* ``fleet_keeper.stages.framework_update``: ``STAGE`` ``framework-update``, ``CLASS`` ``act`` (``stage.CLASS_ACT``),
  ``ORDER`` an ``int`` above ``stages.project_state.ORDER`` and ``run(*, tick)``, as ``stage.check_stage_module``
  accepts them; ``TIME_SHARE`` a number above 0 and below 1; ``EXIT_AVAILABLE``, the stage's own 10, equal to the
  ``EXIT_AVAILABLE`` that the scripts directory's ``framework_update_check.py`` assigns, read from its AST.
* A step is one call of ``subprocess.run``, looked up on ``subprocess`` when the step runs. Its ``args`` (or its one
  positional argument) is a list of strings: ``sys.executable``, then ``interpreter.marker_options()``, then the path
  of the script in ``scripts/`` of the entry's framework root (``registry.Project.framework_root``, which
  ``hooklib.framework_root`` gives; either spelling of that path), then the step's arguments: none for the check step
  (``framework_update_check.py``), ``file`` for the file step (``framework_update_issue.py``). Its keywords: ``cwd``
  the entry's directory; ``stdin`` ``subprocess.DEVNULL``; ``capture_output=True``, or ``stdout`` and ``stderr`` both
  ``subprocess.PIPE``; none of ``text``, ``encoding``, ``errors`` and ``universal_newlines`` true; ``check`` and
  ``shell`` absent or false; no ``env``; ``timeout`` a number above 0, what is left of the stage's limit, which is
  ``TIME_SHARE`` of ``tick.remaining()`` at the stage's start, the time read on ``tick.monotonic``.
* The stage serves the tick's entries in the order of ``tick.projects`` (the registry's, by path): each entry that is
  ``available`` and whose framework root's ``scripts/`` holds the check script gets the check step, and the file step
  after it in the same tick when the check exits ``EXIT_AVAILABLE``; a script whose ``Path.is_file`` raises
  ``OSError`` counts as absent. No step starts once ``tick.expired`` is set or nothing is left of the limit; an entry
  whose check did not start keeps ``update_check`` None. Each tick's limit is taken at that tick's stage start, none
  kept from an earlier tick. The stage itself writes no file: while its ``run`` runs, no call opens a file in a mode or
  with flags that write, and no call of ``os`` or ``Path`` creates, removes or renames a file or a directory.
* ``stage.ProjectEntry.update_check`` is None until the stage serves the entry in its tick, then an object whose
  attributes ``step`` (``check`` or ``file``, the step that ran last), ``exit_status`` (an ``int``; None for a step
  that raised), ``line`` (a non-empty ``str``) and ``at`` (the tick's ``started_at``) are the entry's outcome.
  ``line`` is the first line of the step's standard output that holds more than white space (DL-013), decoded as
  UTF-8 with replacement, stripped; for a step that printed none it is the stage's own text, which names the exit
  status as a whole number, or the class name of the exception (``OSError``, ``TimeoutExpired``), and holds nothing
  of the standard error.
* ``ProjectEntry.snapshot_entry()`` holds the member ``update_check``: null for an entry the stage did not serve in the
  tick, else an object of exactly ``step``, ``exit_status``, ``line`` and ``at``.
* A step that printed no line is logged at WARNING in one record whose message names the entry's directory, the step
  as a word (``check``, ``file``), the exit status as a whole number or the exception's class name, and the step's
  standard error, decoded with replacement and stripped: for a step that outlived its timeout, the standard error the
  ``TimeoutExpired`` carries, which ``subprocess.run`` attaches before it re-raises.
* Plain ``fleet.py status`` writes, right after the ``project`` line of each snapshot entry whose ``update_check`` is
  an object, one ``Name: value`` line named ``update`` (the name read as ``test_fleet_keeper.py`` reads one) whose
  value holds the entry's ``directory`` as the snapshot holds it, the outcome's ``line`` and its ``at``, and, apart
  from those three, the ``step`` and the ``exit_status`` (in decimal) as words; it writes no other ``update`` line.
  How a null ``exit_status`` is spelt there is left open.

Rows:

* ``test_the_stage_meets_the_contract`` (AC-1, DL-001, DL-003).
* ``test_exit_available_is_the_checks`` (AC-2, DL-008).
* ``test_only_an_available_project_with_the_script_is_checked`` (AC-1, AC-5, DL-007).
* ``test_a_script_whose_existence_cannot_be_told_is_not_checked`` (AC-1, DL-007).
* ``test_every_tick_runs_the_check`` (AC-1).
* ``test_the_stage_is_held_after_a_failure_and_in_safe_mode`` (AC-1).
* ``test_available_files_the_update_issue_in_the_same_tick`` (AC-2, UB-2, DL-011).
* ``test_no_other_exit_runs_the_file_step`` (AC-2).
* ``test_off_runs_no_file_step`` (AC-4).
* ``test_a_failing_step_leaves_the_tick_healthy`` (AC-3, DL-011).
* ``test_each_timeout_is_what_is_left_of_the_limit`` (AC-3, DL-003).
* ``test_the_limit_is_a_share_of_what_remains_at_the_stage_start`` (AC-3, DL-003).
* ``test_each_tick_takes_a_limit_of_its_own`` (AC-3, AC-1, DL-003).
* ``test_no_step_starts_once_the_limit_is_spent`` (AC-3, DL-012).
* ``test_no_check_starts_once_an_earlier_check_spent_the_limit`` (AC-3, DL-012).
* ``test_no_step_starts_once_the_tick_has_expired`` (AC-3, DL-012).
* ``test_the_line_is_the_first_line_holding_more_than_white_space`` (AC-5, DL-013).
* ``test_the_snapshot_and_status_show_the_outcome`` (AC-5).
* ``test_status_writes_an_update_line_per_outcome`` (AC-5).
* ``test_a_tick_writes_only_fleet_state`` (UB-4).
* ``test_the_stage_writes_no_file`` (UB-4).
* ``test_the_stage_makes_no_write_while_it_runs`` (UB-4).

Run: ``python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_framework_update.py``.
"""

from __future__ import annotations

import ast
import builtins
import errno
import importlib.util
import io
import json
import logging
import os
import re
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import pytest

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "fleet_keeper_fixtures.py"
FIXTURES_MODULE = "fleet_keeper_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their classes."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
SPACE = " "
#: What ``getattr`` answers for a member a value lacks.
MISSING: Any = object()

# --- The keeper's modules and the names the rows read ---------------------------------------------------------------
NAME_STAGE = "STAGE"
NAME_CLASS = "CLASS"
NAME_ORDER = "ORDER"
NAME_RUN = "run"
NAME_TIME_SHARE = "TIME_SHARE"
NAME_EXIT_AVAILABLE = "EXIT_AVAILABLE"
FRAMEWORK_UPDATE_MODULE = "stages.framework_update"
FRAMEWORK_UPDATE_NAMES = (NAME_STAGE, NAME_CLASS, NAME_ORDER, NAME_TIME_SHARE, NAME_EXIT_AVAILABLE, NAME_RUN)
PROJECT_STATE_MODULE = "stages.project_state"
PROJECT_STATE_NAMES = (NAME_STAGE, NAME_CLASS, NAME_ORDER, NAME_RUN)
LOOP_MODULE = "loop"
LOOP_NAMES = ("Keeper",)
DISCOVERY_MODULE = "discovery"
DISCOVERY_NAMES = ("Discovered",)
CONFIG_MODULE = "config"
CONFIG_NAMES = ("KeeperConfig",)
CLI_MODULE = "cli"
CLI_NAMES = ("CommandContext", "main", "EXIT_OK")
PATHS_MODULE = "paths"
PATHS_NAMES = ("HostPaths", "project_state_dir")
REGISTRY_MODULE = "registry"
REGISTRY_NAMES = ("register",)
NULL_MODULE = "adapters.null"
NULL_NAMES = ("NullAdapter",)
STAGE_MODULE = "stage"
STAGE_NAMES = ("check_stage_module", "CLASS_ACT")
INTERPRETER_MODULE = "interpreter"
INTERPRETER_NAMES = ("TEST_MARKER_OPTION", "marker_options")
INSTALLED_HOOKS_MODULE = "installed_hooks"
INSTALLED_HOOKS_NAMES = ("InstalledHooks",)
FORGE_MODULE = "forge"
FORGE_NAMES = ("ForgeClient", "IssueRecord")
STATUS_COMMAND_MODULE = "commands.status"
STATUS_COMMAND_NAMES = ("COMMAND", "register", "run")
NAME_FRAMEWORK_ROOT = "framework_root"
HOOKLIB_NAMES = ("FLEET_TICK_DEADLINE_SECONDS", "FLEET_DIRNAME", NAME_FRAMEWORK_ROOT)

# --- The stage (change.md AC-1, AC-2; DL-001, DL-008) ---------------------------------------------------------------
FRAMEWORK_UPDATE_STAGE = "framework-update"
CLASS_ACT = "act"
CLASS_OBSERVE = "observe"
SCRIPTS_DIRNAME = "scripts"
CHECK_SCRIPT = "framework_update_check.py"
FILE_SCRIPT = "framework_update_issue.py"
SCRIPTS = (CHECK_SCRIPT, FILE_SCRIPT)
CHECK_ARGUMENTS: Tuple[str, ...] = ()
FILE_ARGUMENTS: Tuple[str, ...] = ("file",)
STEP_CHECK = "check"
STEP_FILE = "file"
#: The product check whose ``EXIT_AVAILABLE`` the stage's own constant must equal (DL-008).
PRODUCT_CHECK = fx.SCRIPTS_DIR / CHECK_SCRIPT
STUB_SCRIPT_SOURCE = '"""A stub of the framework-update rows: a subprocess.run double answers for it."""\n'
GITHUB_WRAPPER = "github_wrapper.py"

# --- The exit statuses and the lines of the two steps (framework_update_check.py, framework_update_issue.py) --------
EXIT_AVAILABLE = 10
EXIT_CURRENT = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_HELD = 11
EXIT_BUSY = 12
EXIT_OFF = 13
EXIT_NOT_CONFIGURED = 14
EXIT_FILED = 0
LINE_CURRENT = "current v2026.12.31 (listed)"
LINE_AVAILABLE = "available v2026.12.31; installed v2026.12.30 (listed)"
LINE_HELD = "held v2026.12.31: cooldown until 2027-01-07 (listed)"
LINE_CHECK_BUSY = "busy: another check of this clone is running"
LINE_OFF = "off: update.mode is off; nothing checked"
LINE_CHECK_NOT_CONFIGURED = "not configured: update.source_url is empty"
LINE_IN_PROGRESS = "in-progress v2026.12.31: issue #7 (created)"
LINE_FILE_BUSY = "busy: another update step of this clone is running"
LINE_FILE_NOT_CONFIGURED = "not configured: delivery.trunk"
SECOND_LINE = "a second line, which the outcome does not keep"
#: The lines that hold no more than white space before a step's first line in the first-line row (DL-013).
BLANK_LINE = ""
WHITE_SPACE_LINE = " \t "
PADDING = "  "
USAGE_STDERR = b"usage: framework_update_check.py [-h] {record-source} ...\n"
USAGE_MARKER = "usage: framework_update_check.py"
#: A check's standard error that is no UTF-8 (DL-011), and the text the WARNING record names, decoded and stripped.
CHECK_ERROR_STDERR = b"STDERR OF THE CHECK \xff\xfe: the listing was refused\n"
CHECK_ERROR_MARKER = "STDERR OF THE CHECK"
CHECK_ERROR_TEXT = CHECK_ERROR_STDERR.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).strip()
FILE_ERROR_STDERR = b"STDERR OF THE FILE STEP: the forge refused the label\n"
FILE_ERROR_MARKER = "STDERR OF THE FILE STEP"
FILE_ERROR_TEXT = FILE_ERROR_STDERR.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).strip()
#: What a check that outlived its timeout wrote to its standard error, no UTF-8 (DL-011), as ``subprocess.run`` hands
#: it to the ``TimeoutExpired`` it re-raises, and the text the WARNING record names, decoded and stripped.
TIMEOUT_STDOUT = b""
TIMEOUT_STDERR = b"STDERR OF THE TIMED-OUT CHECK \xff: the listing did not answer\n"
TIMEOUT_MARKER = "STDERR OF THE TIMED-OUT CHECK"
TIMEOUT_TEXT = TIMEOUT_STDERR.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).strip()
OS_ERROR_MESSAGE = "the interpreter of the framework-update rows cannot be started"
CAUSE_OS_ERROR = "OSError"
CAUSE_TIMEOUT = "TimeoutExpired"

# --- subprocess.run's keywords (docs.python.org/3/library/subprocess.html) ------------------------------------------
KEYWORD_ARGS = "args"
KEYWORD_CWD = "cwd"
KEYWORD_STDIN = "stdin"
KEYWORD_STDOUT = "stdout"
KEYWORD_STDERR = "stderr"
KEYWORD_CAPTURE_OUTPUT = "capture_output"
KEYWORD_TIMEOUT = "timeout"
KEYWORD_CHECK = "check"
KEYWORD_SHELL = "shell"
KEYWORD_ENV = "env"
KEYWORD_PROJECT_DIR = "project_dir"
#: The keywords that make ``subprocess.run`` decode the streams itself; the stage captures bytes (DL-011).
TEXT_KEYWORDS = ("text", "encoding", "errors", "universal_newlines")
ATTRIBUTE_RUN = "run"
ATTRIBUTE_XOPTIONS = "_xoptions"
ATTRIBUTE_IS_FILE = "is_file"
REFUSED_IS_FILE = "the framework-update rows refuse to tell whether this script exists"
INTERPRETER_OPTION_FLAG = "-X"

# --- The write spy (UB-4; docs.python.org/3/library/functions.html#open, os.html#os.open, pathlib.html) -------------
ATTRIBUTE_OPEN = "open"
KEYWORD_FILE = "file"
KEYWORD_MODE = "mode"
KEYWORD_FLAGS = "flags"
KEYWORD_PATH = "path"
DEFAULT_OPEN_MODE = "r"
NO_OPEN_FLAGS = 0
#: The characters of an ``open`` mode that write, append, create or update a file.
WRITING_MODE_CHARACTERS = frozenset("wax+")
#: The ``os.open`` flags that write, append, create or truncate a file.
WRITING_OPEN_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
#: Where an ``open`` is looked up when it is called: the name ``open`` of the builtins, ``io.open`` (which
#: ``Path.open`` and ``tempfile`` call) and ``Path.open``; each takes its file and then its mode.
OPEN_TARGETS: Tuple[Tuple[Any, str], ...] = ((builtins, "builtins.open"), (io, "io.open"), (Path, "Path.open"))
#: The ``os`` functions that create, remove or rename a file or a directory.
OS_WRITING_FUNCTIONS = ("remove", "unlink", "rename", "replace", "mkdir", "makedirs", "rmdir")
#: The ``Path`` methods that write, create, remove or rename a file or a directory.
PATH_WRITING_METHODS = ("write_text", "write_bytes", "touch", "mkdir", "unlink", "rmdir", "rename", "replace")
OS_PREFIX = "os"
PATH_PREFIX = "Path"

# --- The keeper, its snapshot (design D15 of #107) and its plain status (D14) ---------------------------------------
HOST_ROOT_DIRNAME = "host-root"
HOST_ROOT_OPTION = "--host-root"
VERB_KEEP = "keep"
VERB_STATUS = "status"
FIELD_PROJECTS = "projects"
FIELD_DIRECTORY = "directory"
FIELD_STATE = "state"
FIELD_MODE = "mode"
FIELD_LAST_TICK = "last_tick"
FIELD_STARTED_AT = "started_at"
FIELD_OUTCOME = "outcome"
FIELD_STAGES = "stages"
FIELD_STAGE = "stage"
FIELD_CLASS = "class"
FIELD_RESULT = "result"
FIELD_UPDATE_CHECK = "update_check"
FIELD_STEP = "step"
FIELD_EXIT_STATUS = "exit_status"
FIELD_LINE = "line"
FIELD_AT = "at"
OUTCOME_MEMBERS = (FIELD_STEP, FIELD_EXIT_STATUS, FIELD_LINE, FIELD_AT)
ATTRIBUTE_UPDATE_CHECK = "update_check"
ATTRIBUTE_VALUE = "value"
OUTCOME_HEALTHY = "healthy"
OUTCOME_FAILING = "failing"
RESULT_RAN = "ran"
RESULT_HELD = "held"
RESULT_ERROR = "error"
MODE_SAFE = "safe"
MODE_STOPPED = "stopped"
STATE_OK = "ok"
LINE_PROJECT = "project"
LINE_UPDATE = "update"
PLAIN_SEPARATOR = ": "
NAME_SPACING = r"[\s_-]+"
TOKEN_SEPARATORS = r"[\s,;:=()\[\]{}'\"]+"
JSON_INDENT = 2
STATUS_STAMP = "2026-12-31T12:00:00Z"

# --- Time (design D7, D8 of #107; DL-003) ---------------------------------------------------------------------------
TICK_START = 0
SECOND_TICK_OFFSET = 60
TWO_TICKS_STOP_AT = 90
EXPECTED_FORGE_PASSES = [True, False]
TIME_TOLERANCE = 1e-5
#: The each-timeout row's clock moves on by an eighth of the stage's limit at each step.
STEP_SHARES = 8
#: The share row's earlier stage spends a quarter of the tick's deadline before the stage starts.
SPENT_SHARES = 4
NO_SECONDS_SPENT = 0.0
EXIT_STOPPED = 0

# --- The fake stages of the rows ------------------------------------------------------------------------------------
OBSERVER_STAGE = "observer"
SPENDER_STAGE = "spends-time"
READ_BEFORE_STAGE = "reads-the-tree-before"
READ_AFTER_STAGE = "reads-the-tree-after"
FAILS_ONCE_STAGE = "fails-once"
FAILS_ONCE_MESSAGE = "the first tick of the framework-update rows fails here"
LEAVE_AFTER_HEALTHY_TICKS = 3


# --- Shared helpers -------------------------------------------------------------------------------------------------


def is_number(*, value: Any) -> bool:
    """`value` is an ``int`` or a ``float``, and no ``bool``."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def number_of(*, value: Any) -> Optional[float]:
    """`value` as a ``float`` when ``is_number`` holds for it, else None."""
    return float(value) if is_number(value=value) else None


def path_spellings(*, path: Path) -> Tuple[str, ...]:
    """The ways a message may name `path`: as given and resolved, each in the native and the POSIX spelling and with
    its backslashes doubled as ``repr`` doubles them, longest first."""
    resolved = path.resolve()
    spellings = {str(path), path.as_posix(), str(resolved), resolved.as_posix()}
    spellings |= {spelling.replace("\\", "\\\\") for spelling in spellings}
    return tuple(sorted(spellings, key=len, reverse=True))


def names_path(*, text: str, path: Path) -> bool:
    """`text` names `path` in one of its spellings."""
    return any(spelling in text for spelling in path_spellings(path=path))


def without_path(*, text: str, path: Path) -> str:
    """`text` with each spelling of `path` taken out, so a number or a word read from it is not the path's."""
    for spelling in path_spellings(path=path):
        text = text.replace(spelling, SPACE)
    return text


def names_number(*, text: str, number: int) -> bool:
    """`text` holds `number` as a whole number, not as part of a longer one."""
    return re.search(pattern=rf"(?<![0-9]){number}(?![0-9])", string=text) is not None


def names_word(*, text: str, word: str) -> bool:
    """`text` holds `word` as a word of its own."""
    return re.search(pattern=rf"\b{re.escape(pattern=word)}\b", string=text) is not None


def printed(*, text: str, end: str = LINE_FEED) -> bytes:
    """`text` as a step prints it: one line, UTF-8, ending in `end`."""
    return (text + end).encode(encoding=TEXT_ENCODING)


def assigned_numbers(*, path: Path, name: str) -> List[int]:
    """Every ``int`` constant (no ``bool``) a module-level statement of `path` assigns to `name`, read from its AST
    (the precedent of ``test_fleet_keeper.py`` ``assigned_strings``)."""
    tree = ast.parse(source=path.read_text(encoding=TEXT_ENCODING), filename=str(path))
    found: List[int] = []
    for node in tree.body:
        targets: List[ast.expr] = []
        value: Optional[ast.expr] = None
        if isinstance(node, ast.Assign):
            targets, value = list(node.targets), node.value
        elif isinstance(node, ast.AnnAssign):
            targets, value = [node.target], node.value
        named = any(isinstance(target, ast.Name) and target.id == name for target in targets)
        constant = value.value if isinstance(value, ast.Constant) else None
        if named and isinstance(constant, int) and not isinstance(constant, bool):
            found.append(constant)
    return found


# --- The keeper of a row (test_fleet_keeper.py build_keeper) --------------------------------------------------------


@dataclass(frozen=True)
class UpdateKit:
    """The modules a row reads, each asserted by ``Package.module``, the stage first, and the hooks as ``fleet.py``
    hands them to ``cli.main``."""

    update: ModuleType
    loop: ModuleType
    discovery: ModuleType
    config: ModuleType
    cli: ModuleType
    paths: ModuleType
    registry: ModuleType
    null: ModuleType
    stage: ModuleType
    interpreter: ModuleType
    hooklib: ModuleType
    hooks: Any


def keeper_hooks(*, package: Any) -> Tuple[ModuleType, Any]:
    """``hooklib``, with each name the rows read of it, and the ``InstalledHooks`` of this checkout's hooks."""
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=INSTALLED_HOOKS_NAMES)
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=HOOKLIB_NAMES)
    supervisor = package.hooks_module(name=fx.SUPERVISOR)
    return hooklib, installed_hooks.InstalledHooks(directory=fx.HOOKS_DIR, hooklib=hooklib, supervisor=supervisor)


def update_kit(*, package: Any) -> UpdateKit:
    """The kit of a row: the framework-update stage asserted first, then what a ``Keeper`` is built from."""
    update = package.module(name=FRAMEWORK_UPDATE_MODULE, names=FRAMEWORK_UPDATE_NAMES)
    hooklib, hooks = keeper_hooks(package=package)
    return UpdateKit(
        update=update,
        loop=package.module(name=LOOP_MODULE, names=LOOP_NAMES),
        discovery=package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES),
        config=package.module(name=CONFIG_MODULE, names=CONFIG_NAMES),
        cli=package.module(name=CLI_MODULE, names=CLI_NAMES),
        paths=package.module(name=PATHS_MODULE, names=PATHS_NAMES),
        registry=package.module(name=REGISTRY_MODULE, names=REGISTRY_NAMES),
        null=package.module(name=NULL_MODULE, names=NULL_NAMES),
        stage=package.module(name=STAGE_MODULE, names=STAGE_NAMES),
        interpreter=package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES),
        hooklib=hooklib,
        hooks=hooks,
    )


def discovered(*, kit: UpdateKit, modules: Sequence[Any] = ()) -> Any:
    """A ``discovery.Discovered`` of `modules` and no failure."""
    return kit.discovery.Discovered(modules=tuple(modules), failures=())


def deadline_of(*, kit: UpdateKit) -> float:
    """The tick deadline every row's keeper runs with, ``hooklib.FLEET_TICK_DEADLINE_SECONDS``."""
    return float(kit.hooklib.FLEET_TICK_DEADLINE_SECONDS)


def limit_of(*, kit: UpdateKit, spent: float = NO_SECONDS_SPENT) -> float:
    """The stage's limit in a row whose clock moved on by `spent` seconds in the tick before the stage started:
    ``TIME_SHARE`` of the tick's remaining time then, the deadline less `spent`; the whole deadline by default
    (DL-003)."""
    return float(kit.update.TIME_SHARE) * (deadline_of(kit=kit) - spent)


def build_keeper(
    *,
    kit: UpdateKit,
    root: Path,
    clock: Any,
    stages: Sequence[Any],
    forges: Sequence[Any] = (),
    config: Any = None,
    adapter: Any = None,
) -> Any:
    """A ``Keeper`` of the host root `root`, its directories created, built as start-up builds it: the context of a
    ``keep`` run, the default config unless `config`, a ``NullAdapter`` unless `adapter`, the stages `stages`, the
    forges `forges`, no runtime, the deadline ``hooklib.FLEET_TICK_DEADLINE_SECONDS``."""
    host_paths = kit.paths.HostPaths(root=root)
    host_paths.create_directories()
    context = kit.cli.CommandContext(
        hooks=kit.hooks,
        scripts_dir=fx.SCRIPTS_DIR,
        host_root=root,
        host_paths=host_paths,
        delegated=False,
        argv=(HOST_ROOT_OPTION, str(root), VERB_KEEP),
        commands=discovered(kit=kit),
    )
    return kit.loop.Keeper(
        context=context,
        config=kit.config.KeeperConfig() if config is None else config,
        clock=clock,
        adapter=kit.null.NullAdapter() if adapter is None else adapter,
        stages=discovered(kit=kit, modules=stages),
        forges=discovered(kit=kit, modules=forges),
        runtimes=discovered(kit=kit),
        deadline_seconds=deadline_of(kit=kit),
    )


def register_projects(*, kit: UpdateKit, root: Path, projects: Iterable[Path]) -> None:
    """Each of `projects` registered with the host root `root`, its directories created (design D4 of #107)."""
    host_paths = kit.paths.HostPaths(root=root)
    host_paths.create_directories()
    for directory in projects:
        kit.registry.register(paths=host_paths, directory=directory)


def write_scripts(*, framework_root: Path) -> None:
    """Both scripts of the steps as stubs in ``scripts/`` of `framework_root`, as an install holds them."""
    scripts = framework_root / SCRIPTS_DIRNAME
    scripts.mkdir(parents=True, exist_ok=True)
    for script in SCRIPTS:
        (scripts / script).write_text(data=STUB_SCRIPT_SOURCE, encoding=TEXT_ENCODING)


def served_project(*, root: Path) -> Path:
    """The main checkout `root` (``fx.project``), its own framework root, holding both scripts; answers it
    resolved."""
    project: Path = fx.project(root=root, checkout=True, wrapper=None)
    write_scripts(framework_root=project)
    return project


def with_marker(*, monkeypatch: pytest.MonkeyPatch, interpreter: ModuleType) -> Tuple[str, ...]:
    """``sys._xoptions`` holding the test marker alone; answers what ``marker_options()`` must then give."""
    marker = interpreter.TEST_MARKER_OPTION
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value={marker: True})
    return (INTERPRETER_OPTION_FLAG, marker)


def without_marker(*, monkeypatch: pytest.MonkeyPatch) -> Tuple[str, ...]:
    """``sys._xoptions`` empty; answers what ``marker_options()`` must then give: nothing."""
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value={})
    return ()


def outcome_of(*, outcome: Any) -> Any:
    """A ``TickOutcome``'s value: an ``Enum`` member's ``value``, else the outcome itself."""
    return getattr(outcome, ATTRIBUTE_VALUE, outcome)


def run_tick(*, keeper: Any, clock: Any) -> Any:
    """``keeper.run_one()``, bounded, the clock halted when the bound runs out; answers the outcome's value."""
    return outcome_of(outcome=fx.bounded_call(call=keeper.run_one, on_overrun=clock.halt))


def run_loop(*, keeper: Any, clock: Any) -> Any:
    """``keeper.run()``, bounded, the clock halted when the bound runs out."""
    return fx.bounded_call(call=keeper.run, on_overrun=clock.halt)


def clock_problems(*, label: str, clock: Any) -> List[str]:
    """The clock halted, or a scripted action raised."""
    problems = [f"{label}: {clock.halted}"] if clock.halted else []
    return problems + [f"{label}: {error}" for error in clock.errors]


def read_json_object(*, path: Path) -> Dict[str, Any]:
    """The JSON object the file `path` holds; empty when it holds none or cannot be read."""
    try:
        document = json.loads(s=path.read_text(encoding=TEXT_ENCODING))
    except (OSError, ValueError):
        return {}
    return document if isinstance(document, dict) else {}


def read_snapshot(*, kit: UpdateKit, root: Path) -> Dict[str, Any]:
    """The status snapshot under the host root `root`; empty when there is none."""
    return read_json_object(path=kit.paths.HostPaths(root=root).status)


def last_tick_of(*, snapshot: Mapping[str, Any]) -> Dict[str, Any]:
    """The snapshot's ``last_tick``; empty when it holds none."""
    last = snapshot.get(FIELD_LAST_TICK)
    return last if isinstance(last, dict) else {}


def stage_results(*, snapshot: Mapping[str, Any]) -> Dict[Any, Tuple[Any, Any]]:
    """Each stage of the snapshot's last tick, by its ``stage``: its ``class`` and its ``result``."""
    entries = last_tick_of(snapshot=snapshot).get(FIELD_STAGES)
    if not isinstance(entries, list):
        return {}
    return {
        entry.get(FIELD_STAGE): (entry.get(FIELD_CLASS), entry.get(FIELD_RESULT))
        for entry in entries
        if isinstance(entry, dict)
    }


def healthy_problems(*, label: str, outcome: Any, snapshot: Mapping[str, Any]) -> List[str]:
    """``run_one`` answered ``healthy`` and the snapshot's last tick is ``healthy`` (AC-3)."""
    if outcome == OUTCOME_HEALTHY and last_tick_of(snapshot=snapshot).get(FIELD_OUTCOME) == OUTCOME_HEALTHY:
        return []
    return [f"{label}: the tick answered {outcome!a}, its last tick {last_tick_of(snapshot=snapshot)!a}, not healthy"]


def stage_result_problems(*, label: str, snapshot: Mapping[str, Any], result: str) -> List[str]:
    """The snapshot's last tick shows the framework-update stage, class ``act``, with `result`."""
    found = stage_results(snapshot=snapshot).get(FRAMEWORK_UPDATE_STAGE)
    if found == (CLASS_ACT, result):
        return []
    return [f"{label}: the stage {FRAMEWORK_UPDATE_STAGE} is {found!a} in the last tick, not {(CLASS_ACT, result)!a}"]


# --- The subprocess.run double --------------------------------------------------------------------------------------


@dataclass
class ProcessCall:
    """One call of the ``subprocess.run`` double: its positional and its keyword arguments."""

    arguments: Tuple[Any, ...]
    keywords: Dict[str, Any]

    def argv(self) -> Any:
        """The argument vector, given first or as ``args``."""
        return self.arguments[0] if self.arguments else self.keywords.get(KEYWORD_ARGS)

    def script(self) -> str:
        """The name of the step's script the argv names, empty when it names neither."""
        argv = self.argv()
        items = argv if isinstance(argv, (list, tuple)) else []
        names = [Path(item).name for item in items if isinstance(item, str)]
        return next((name for name in names if name in SCRIPTS), "")

    def directory(self) -> Optional[Path]:
        """The working directory the call names; None without one."""
        cwd = self.keywords.get(KEYWORD_CWD)
        return None if cwd is None else Path(str(cwd))

    def shown(self) -> Tuple[str, str]:
        """The call as a message shows it: its working directory and its script."""
        return str(self.directory()), self.script()


@dataclass(frozen=True)
class StepAnswer:
    """What the double answers one call: a ``CompletedProcess`` of `returncode` and the bytes of both streams, or,
    with `raises`, the exception ``raises(call=...)`` builds."""

    returncode: int = 0
    stdout: bytes = b""
    stderr: bytes = b""
    raises: Optional[Callable[..., BaseException]] = None


class RunDouble:
    """A recording ``subprocess.run``: each call recorded, then `hook` (``hook(call=...)``) run, then answered from
    the answers of its working directory and script, in order, the last one repeated; a call with none answers exit 0
    with no output."""

    def __init__(
        self, *, answers: Mapping[Tuple[Path, str], Sequence[StepAnswer]], hook: Optional[Callable[..., None]] = None
    ) -> None:
        self.answers: Dict[Tuple[Path, str], List[StepAnswer]] = {key: list(value) for key, value in answers.items()}
        self.hook = hook
        self.calls: List[ProcessCall] = []

    def __call__(self, *arguments: Any, **keywords: Any) -> subprocess.CompletedProcess[bytes]:
        call = ProcessCall(arguments=arguments, keywords=dict(keywords))
        self.calls.append(call)
        if self.hook is not None:
            self.hook(call=call)
        answer = self.answer_for(call=call)
        if answer.raises is not None:
            raise answer.raises(call=call)
        return subprocess.CompletedProcess(
            args=call.argv(), returncode=answer.returncode, stdout=answer.stdout, stderr=answer.stderr
        )

    def answer_for(self, *, call: ProcessCall) -> StepAnswer:
        """The next answer scripted for `call`'s working directory and script."""
        directory = call.directory()
        queue = None if directory is None else self.answers.get((directory, call.script()))
        if not queue:
            return StepAnswer()
        return queue.pop(0) if len(queue) > 1 else queue[0]


def install_double(*, monkeypatch: pytest.MonkeyPatch, double: RunDouble) -> RunDouble:
    """`double` as ``subprocess.run`` until the row ends; answers it."""
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=double)
    return double


def os_error(*, call: ProcessCall) -> BaseException:
    """The ``OSError`` of a step that cannot be started."""
    return OSError(OS_ERROR_MESSAGE)  # OSError takes its message positionally


def timeout_expired(*, call: ProcessCall) -> BaseException:
    """The ``TimeoutExpired`` of a step that outlived its ``timeout``, as ``subprocess.run`` re-raises it: carrying the
    streams it captured before the child was killed (``exc.stdout, exc.stderr = process.communicate()`` on Windows,
    ``_communicate``'s own on POSIX), no standard output and ``TIMEOUT_STDERR``."""
    timeout = number_of(value=call.keywords.get(KEYWORD_TIMEOUT))
    return subprocess.TimeoutExpired(
        cmd=call.argv(), timeout=0.0 if timeout is None else timeout, output=TIMEOUT_STDOUT, stderr=TIMEOUT_STDERR
    )


class ClockMove:
    """A double's hook: the clock moved on by `seconds` at each of the first `count` calls, every call when None."""

    def __init__(self, *, clock: Any, seconds: float, count: Optional[int] = None) -> None:
        self.clock = clock
        self.seconds = seconds
        self.count = count
        self.seen = 0

    def __call__(self, *, call: ProcessCall) -> None:
        self.seen += 1
        if self.count is None or self.seen <= self.count:
            self.clock.advance(seconds=self.seconds)


class ExpireOnFirstCall:
    """A double's hook: at the first call, the ``expired`` event of the tick the observer stage saw last is set."""

    def __init__(self, *, observer: Any) -> None:
        self.observer = observer
        self.seen = 0

    def __call__(self, *, call: ProcessCall) -> None:
        self.seen += 1
        if self.seen == 1:
            self.observer.TICKS[-1].expired.set()


class FrameworkRoots:
    """A double of ``hooklib.framework_root``: the framework root a row gives a project directory, else what the real
    function answers."""

    def __init__(self, *, real: Callable[..., Path], roots: Mapping[Path, Path]) -> None:
        self.real = real
        self.roots = dict(roots)

    def __call__(self, *arguments: Any, **keywords: Any) -> Path:
        project_dir = keywords.get(KEYWORD_PROJECT_DIR, arguments[0] if arguments else None)
        given = self.roots.get(Path(str(project_dir)))
        return given if given is not None else self.real(*arguments, **keywords)


class FailOnce:
    """A fake stage's action that raises on its first call alone."""

    def __init__(self) -> None:
        self.calls = 0

    def run(self, *, tick: Any) -> None:
        """One call: the first raises ``RuntimeError``."""
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError(FAILS_ONCE_MESSAGE)


class SpendTime:
    """A fake stage's action that takes `seconds` of the tick: the clock moved on by them at each call."""

    def __init__(self, *, clock: Any, seconds: float) -> None:
        self.clock = clock
        self.seconds = seconds

    def run(self, *, tick: Any) -> None:
        """One call: the clock moved on."""
        self.clock.advance(seconds=self.seconds)


class SpendEachTick:
    """A fake stage's action that takes, at its n-th call, the n-th of `seconds` of the tick: the clock moved on by
    them when they are more than none; nothing after the last."""

    def __init__(self, *, clock: Any, seconds: Sequence[float]) -> None:
        self.clock = clock
        self.seconds = tuple(seconds)
        self.calls = 0

    def run(self, *, tick: Any) -> None:
        """One call: the clock moved on by this call's seconds."""
        index = self.calls
        self.calls += 1
        if index < len(self.seconds) and self.seconds[index] > NO_SECONDS_SPENT:
            self.clock.advance(seconds=self.seconds[index])


class TreeReading:
    """A fake stage's action that reads every file under `root` with its bytes (``fx.tree_bytes``) at each call."""

    def __init__(self, *, root: Path) -> None:
        self.root = root
        self.readings: List[Dict[str, bytes]] = []

    def run(self, *, tick: Any) -> None:
        """One call: the tree read."""
        self.readings.append(fx.tree_bytes(root=self.root))


class IsFileRefusal:
    """``Path.is_file`` as ``refuse_is_file`` replaces it: for `path` it raises ``PermissionError`` and counts the
    refusal in ``refused``; for every other path it is `original`'s."""

    def __init__(self, *, path: Path, original: Callable[..., bool]) -> None:
        self.path = path
        self.original = original
        self.refused = 0

    def answer(self, *, candidate: Path, keywords: Mapping[str, Any]) -> bool:
        """``Path.is_file`` of `candidate`: refused when it is the path, else the real one."""
        if candidate == self.path:
            self.refused += 1
            # OSError takes errno, strerror and filename positionally.
            raise PermissionError(errno.EACCES, REFUSED_IS_FILE, str(candidate))
        # The unbound method takes its path positionally.
        return self.original(candidate, **keywords)


def refuse_is_file(*, monkeypatch: pytest.MonkeyPatch, path: Path) -> IsFileRefusal:
    """``Path.is_file`` replaced until the row ends by an ``IsFileRefusal`` of `path` (precedent
    ``fx.refuse_opening``)."""
    refusal = IsFileRefusal(path=path, original=Path.is_file)

    def refusing_is_file(self: Path, **keywords: Any) -> bool:
        return refusal.answer(candidate=self, keywords=keywords)

    monkeypatch.setattr(target=Path, name=ATTRIBUTE_IS_FILE, value=refusing_is_file)
    return refusal


# --- The write spy (UB-4) -------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FileWrite:
    """One call the write spy recorded: the stage in whose run it came, the call, what it names and its thread."""

    stage: str
    operation: str
    target: str
    thread: str


class WriteSpy:
    """The calls that write while a stage runs: armed for a stage's ``STAGE``, it records each call a double of
    ``spy_on_writes`` reports, from any thread; disarmed, it records none. Each double then makes the real call."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.stage: Optional[str] = None
        self.writes: List[FileWrite] = []

    def arm(self, *, stage: str) -> None:
        """Each later call recorded for `stage`."""
        with self.lock:
            self.stage = stage

    def disarm(self) -> None:
        """No later call recorded."""
        with self.lock:
            self.stage = None

    def saw(self, *, operation: str, target: Any) -> None:
        """The call `operation` naming `target`, recorded while armed."""
        thread = threading.current_thread().name
        with self.lock:
            if self.stage is not None:
                self.writes.append(FileWrite(stage=self.stage, operation=operation, target=str(target), thread=thread))

    def writes_of(self, *, stage: str) -> List[FileWrite]:
        """The calls recorded for `stage`, in order."""
        with self.lock:
            return [write for write in self.writes if write.stage == stage]


def first_argument(*, arguments: Sequence[Any], keywords: Mapping[str, Any], name: str) -> Any:
    """What a call names: its first positional argument, else its keyword `name`; None without either."""
    return arguments[0] if arguments else keywords.get(name)


def writing_mode(*, mode: Any) -> bool:
    """`mode`, an ``open`` mode, writes, appends, creates or updates a file."""
    return isinstance(mode, str) and not WRITING_MODE_CHARACTERS.isdisjoint(mode)


def spy_on_open(*, monkeypatch: pytest.MonkeyPatch, spy: WriteSpy, target: Any, label: str) -> None:
    """`target`'s ``open`` replaced until the row ends by one that reports to `spy` each opening in a mode that writes,
    then opens as the real one; it takes the file, then the mode, each positionally or by name."""
    real = getattr(target, ATTRIBUTE_OPEN)

    def spied_open(*arguments: Any, **keywords: Any) -> Any:
        mode = keywords.get(KEYWORD_MODE, arguments[1] if len(arguments) > 1 else DEFAULT_OPEN_MODE)
        if writing_mode(mode=mode):
            opened = first_argument(arguments=arguments, keywords=keywords, name=KEYWORD_FILE)
            spy.saw(operation=f"{label}({mode})", target=opened)
        return real(*arguments, **keywords)

    monkeypatch.setattr(target=target, name=ATTRIBUTE_OPEN, value=spied_open)


def spy_on_os_open(*, monkeypatch: pytest.MonkeyPatch, spy: WriteSpy) -> None:
    """``os.open`` replaced until the row ends by one that reports to `spy` each opening with flags that write, then
    opens as the real one; it takes the path, then the flags, each positionally or by name."""
    real = os.open

    def spied_os_open(*arguments: Any, **keywords: Any) -> Any:
        flags = keywords.get(KEYWORD_FLAGS, arguments[1] if len(arguments) > 1 else NO_OPEN_FLAGS)
        if isinstance(flags, int) and flags & WRITING_OPEN_FLAGS:
            opened = first_argument(arguments=arguments, keywords=keywords, name=KEYWORD_PATH)
            spy.saw(operation=f"{OS_PREFIX}.{ATTRIBUTE_OPEN}({flags:#x})", target=opened)
        return real(*arguments, **keywords)

    monkeypatch.setattr(target=os, name=ATTRIBUTE_OPEN, value=spied_os_open)


def spy_on_call(*, monkeypatch: pytest.MonkeyPatch, spy: WriteSpy, target: Any, name: str, label: str) -> None:
    """`target`'s `name` replaced until the row ends by one that reports each call to `spy`, then makes the real call;
    what it names is its first argument (a ``Path`` method's own path), else its first keyword's value."""
    real = getattr(target, name)

    def spied_call(*arguments: Any, **keywords: Any) -> Any:
        spy.saw(operation=label, target=arguments[0] if arguments else next(iter(keywords.values()), None))
        return real(*arguments, **keywords)

    monkeypatch.setattr(target=target, name=name, value=spied_call)


def spy_on_writes(*, monkeypatch: pytest.MonkeyPatch) -> WriteSpy:
    """A ``WriteSpy``, disarmed, to which every call that writes reports until the row ends: an ``open`` of
    ``OPEN_TARGETS`` in a mode that writes, ``os.open`` with flags that write, and each of ``OS_WRITING_FUNCTIONS`` and
    ``PATH_WRITING_METHODS``."""
    spy = WriteSpy()
    for target, label in OPEN_TARGETS:
        spy_on_open(monkeypatch=monkeypatch, spy=spy, target=target, label=label)
    spy_on_os_open(monkeypatch=monkeypatch, spy=spy)
    for name in OS_WRITING_FUNCTIONS:
        spy_on_call(monkeypatch=monkeypatch, spy=spy, target=os, name=name, label=f"{OS_PREFIX}.{name}")
    for name in PATH_WRITING_METHODS:
        spy_on_call(monkeypatch=monkeypatch, spy=spy, target=Path, name=name, label=f"{PATH_PREFIX}.{name}")
    return spy


def watch_stage(*, monkeypatch: pytest.MonkeyPatch, module: ModuleType, spy: WriteSpy) -> None:
    """`module`'s ``run`` replaced until the row ends by one that arms `spy` for the module's ``STAGE`` around the real
    ``run`` alone, and disarms it however that run ends."""
    real_run = getattr(module, NAME_RUN)
    stage_name = str(getattr(module, NAME_STAGE))

    def watched_run(*, tick: Any) -> None:
        spy.arm(stage=stage_name)
        try:
            real_run(tick=tick)
        finally:
            spy.disarm()

    monkeypatch.setattr(target=module, name=NAME_RUN, value=watched_run)


# --- The steps a row expects (AC-1, AC-2, AC-3) ---------------------------------------------------------------------


@dataclass(frozen=True)
class ExpectedStep:
    """One step a row expects: its project directory, its script in ``scripts/`` of `framework_root`, its
    arguments."""

    project: Path
    script: str
    arguments: Tuple[str, ...]
    framework_root: Path

    @property
    def script_path(self) -> Path:
        """The script's path under the framework root."""
        return self.framework_root / SCRIPTS_DIRNAME / self.script


def check_step(*, project: Path, framework_root: Optional[Path] = None) -> ExpectedStep:
    """The check step of `project`, its framework root `framework_root`, or the project itself when None."""
    root = project if framework_root is None else framework_root
    return ExpectedStep(project=project, script=CHECK_SCRIPT, arguments=CHECK_ARGUMENTS, framework_root=root)


def file_step(*, project: Path) -> ExpectedStep:
    """The file step of `project`, its own framework root."""
    return ExpectedStep(project=project, script=FILE_SCRIPT, arguments=FILE_ARGUMENTS, framework_root=project)


def step_of(*, project: Path, script: str) -> ExpectedStep:
    """The step of `project` that runs `script`."""
    return check_step(project=project) if script == CHECK_SCRIPT else file_step(project=project)


def argv_problems(*, label: str, call: ProcessCall, step: ExpectedStep, marker: Sequence[str]) -> List[str]:
    """The argv is a list of strings: this interpreter, `marker`, the step's script under its framework root (either
    spelling) and its arguments, given as ``args`` or as the one positional argument (AC-1)."""
    argv = call.argv()
    expected = [sys.executable, *marker, str(step.script_path), *step.arguments]
    if not isinstance(argv, (list, tuple)) or not all(isinstance(item, str) for item in argv):
        return [f"{label}: the argv {argv!a} is no list of strings (AC-1)"]
    items = list(argv)
    head = len(marker) + 1
    same = (
        len(items) == len(expected)
        and items[:head] == expected[:head]
        and Path(items[head]) == step.script_path
        and items[head + 1 :] == expected[head + 1 :]
    )
    problems = [] if same else [f"{label}: the argv is {items!a}, not {expected!a} (AC-1)"]
    if len(call.arguments) > 1:
        problems.append(f"{label}: subprocess.run got the positional arguments {call.arguments!a} (AC-1)")
    return problems


def stream_problems(*, label: str, call: ProcessCall) -> List[str]:
    """No standard input; both streams captured as bytes, never decoded by ``subprocess.run`` (AC-1, DL-011)."""
    keywords = call.keywords
    problems: List[str] = []
    if keywords.get(KEYWORD_STDIN) != subprocess.DEVNULL:
        problems.append(f"{label}: stdin is {keywords.get(KEYWORD_STDIN)!a}, not subprocess.DEVNULL (AC-1)")
    piped = keywords.get(KEYWORD_STDOUT) == subprocess.PIPE and keywords.get(KEYWORD_STDERR) == subprocess.PIPE
    if keywords.get(KEYWORD_CAPTURE_OUTPUT) is not True and not piped:
        problems.append(f"{label}: the two streams are not captured; the keywords are {sorted(keywords)!a} (AC-1)")
    decoding = [name for name in TEXT_KEYWORDS if keywords.get(name)]
    if decoding:
        problems.append(f"{label}: subprocess.run decodes the streams ({decoding!a}), not the stage (DL-011)")
    return problems


def keyword_problems(*, label: str, call: ProcessCall, step: ExpectedStep) -> List[str]:
    """The working directory is the project's; no ``check``, no shell, no ``env`` (AC-1)."""
    keywords = call.keywords
    problems: List[str] = []
    if call.directory() != step.project:
        problems.append(f"{label}: cwd is {keywords.get(KEYWORD_CWD)!a}, not the project {str(step.project)!a}")
    if keywords.get(KEYWORD_CHECK, False) is not False:
        problems.append(f"{label}: check is {keywords.get(KEYWORD_CHECK)!a}, not False (AC-1)")
    if keywords.get(KEYWORD_SHELL, False) is not False:
        problems.append(f"{label}: shell is {keywords.get(KEYWORD_SHELL)!a}, not False (AC-1)")
    if KEYWORD_ENV in keywords:
        problems.append(f"{label}: env is given, {keywords.get(KEYWORD_ENV)!a} (AC-1)")
    return problems


def timeout_problems(*, label: str, call: ProcessCall, limit: float) -> List[str]:
    """The ``timeout`` is a number above 0 and at most the stage's limit (AC-3, DL-003)."""
    given = call.keywords.get(KEYWORD_TIMEOUT)
    timeout = number_of(value=given)
    if timeout is not None and 0 < timeout <= limit + TIME_TOLERANCE:
        return []
    return [f"{label}: the timeout is {given!a}, not above 0 and at most the stage's limit {limit:g} s (AC-3)"]


def calls_problems(
    *, label: str, calls: Sequence[ProcessCall], expected: Sequence[ExpectedStep], marker: Sequence[str], limit: float
) -> List[str]:
    """The double was called exactly for the steps `expected`, in order, each call shaped as the module docstring
    states."""
    found = [(call.directory(), call.script()) for call in calls]
    if found != [(step.project, step.script) for step in expected]:
        wanted = [(str(step.project), step.script) for step in expected]
        return [f"{label}: the steps run were {[call.shown() for call in calls]!a}, not {wanted!a}"]
    problems: List[str] = []
    for index, (call, step) in enumerate(zip(calls, expected)):
        where = f"{label}, call {index} ({step.script} of {step.project.name})"
        problems += argv_problems(label=where, call=call, step=step, marker=marker)
        problems += stream_problems(label=where, call=call)
        problems += keyword_problems(label=where, call=call, step=step)
        problems += timeout_problems(label=where, call=call, limit=limit)
    return problems


def timeouts_problems(*, label: str, calls: Sequence[ProcessCall], expected: Sequence[float]) -> List[str]:
    """Each call's ``timeout`` is what is left of the stage's limit when it starts: `expected`, in order (AC-3)."""
    found = [call.keywords.get(KEYWORD_TIMEOUT) for call in calls]
    numbers = [number_of(value=value) for value in found]
    close = len(numbers) == len(expected) and all(
        number is not None and abs(number - wanted) <= TIME_TOLERANCE for number, wanted in zip(numbers, expected)
    )
    return [] if close else [f"{label}: the timeouts are {found!a}, not what is left of the limit, {expected!a}"]


# --- The outcomes a row expects (AC-5) ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """An entry's expected outcome: its step and exit status, and its line: `line` exactly, the step's first line,
    or, when None, the stage's own text, naming the exit status or the class name `cause` and never `stderr`."""

    step: str
    exit_status: Optional[int]
    line: Optional[str] = None
    cause: Optional[str] = None
    stderr: str = ""


def line_problems(*, label: str, line: Any, expected: Outcome, project: Path) -> List[str]:
    """The outcome's ``line`` as `expected` states it (AC-5)."""
    if not isinstance(line, str) or not line:
        return [f"{label}: the outcome's line is {line!a}, no text (AC-5)"]
    if expected.line is not None:
        if line == expected.line:
            return []
        return [f"{label}: the outcome's line is {line!a}, not the step's first line {expected.line!a} (AC-5)"]
    own = without_path(text=line, path=project)
    problems: List[str] = []
    if expected.exit_status is not None and not names_number(text=own, number=expected.exit_status):
        problems.append(f"{label}: the stage's line {line!a} does not name the exit status {expected.exit_status}")
    if expected.cause is not None and expected.cause not in line:
        problems.append(f"{label}: the stage's line {line!a} does not name the cause {expected.cause} (AC-3)")
    if expected.stderr and expected.stderr in line:
        problems.append(f"{label}: the line {line!a} holds the step's standard error {expected.stderr!a} (AC-5)")
    return problems


def outcome_problems(*, label: str, values: Mapping[str, Any], expected: Outcome, at: str, project: Path) -> List[str]:
    """The outcome's members `values` are `expected`'s, its ``at`` the tick's start `at` (AC-5)."""
    problems: List[str] = []
    if values.get(FIELD_STEP) != expected.step:
        problems.append(f"{label}: the outcome's step is {values.get(FIELD_STEP)!a}, not {expected.step!a} (AC-5)")
    status = values.get(FIELD_EXIT_STATUS)
    if isinstance(status, bool) or status != expected.exit_status:
        problems.append(f"{label}: the outcome's exit status is {status!a}, not {expected.exit_status!a} (AC-5)")
    if values.get(FIELD_AT) != at:
        problems.append(f"{label}: the outcome's at is {values.get(FIELD_AT)!a}, not the tick's started_at {at!a}")
    return problems + line_problems(label=label, line=values.get(FIELD_LINE), expected=expected, project=project)


def snapshot_entries(*, snapshot: Mapping[str, Any]) -> Dict[Path, Dict[str, Any]]:
    """The snapshot's project entries, by their directory."""
    entries = snapshot.get(FIELD_PROJECTS)
    return {
        Path(str(entry.get(FIELD_DIRECTORY))): entry
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict)
    }


def entry_member_problems(
    *, label: str, entry: Mapping[str, Any], expected: Optional[Outcome], at: str, project: Path
) -> List[str]:
    """The snapshot entry's ``update_check``: null for `expected` None, else an object of exactly the four members
    holding `expected` (AC-5, DL-012)."""
    value = entry.get(FIELD_UPDATE_CHECK, MISSING)
    if value is MISSING:
        return [f"{label}: the snapshot entry {entry!a} has no member {FIELD_UPDATE_CHECK} (AC-5)"]
    if expected is None:
        return [] if value is None else [f"{label}: the unserved entry's update_check is {value!a}, not null (AC-5)"]
    if not isinstance(value, dict) or sorted(value) != sorted(OUTCOME_MEMBERS):
        return [f"{label}: update_check is {value!a}, not an object of exactly {list(OUTCOME_MEMBERS)} (AC-5)"]
    return outcome_problems(label=label, values=value, expected=expected, at=at, project=project)


def snapshot_outcome_problems(
    *, label: str, snapshot: Mapping[str, Any], expected: Mapping[Path, Optional[Outcome]], at: str
) -> List[str]:
    """The snapshot holds an entry per project of `expected`, each with the ``update_check`` it states (AC-5)."""
    entries = snapshot_entries(snapshot=snapshot)
    problems: List[str] = []
    for project, outcome in expected.items():
        entry = entries.get(project)
        if entry is None:
            problems.append(f"{label}: the snapshot has no entry of {str(project)!a}: {snapshot.get(FIELD_PROJECTS)!a}")
            continue
        where = f"{label}, {project.name}"
        problems += entry_member_problems(label=where, entry=entry, expected=outcome, at=at, project=project)
    return problems


def project_entry_problems(*, label: str, entry: Any, expected: Optional[Outcome], at: str, project: Path) -> List[str]:
    """The tick's ``ProjectEntry.update_check``: None for `expected` None, else an object whose four attributes hold
    `expected` (AC-5)."""
    value = getattr(entry, ATTRIBUTE_UPDATE_CHECK, MISSING)
    if value is MISSING:
        return [f"{label}: the tick's ProjectEntry {entry!a} has no update_check (AC-5)"]
    if expected is None:
        return [] if value is None else [f"{label}: the unserved ProjectEntry's update_check is {value!a}, not None"]
    missing = [name for name in OUTCOME_MEMBERS if not hasattr(value, name)]
    if missing:
        return [f"{label}: the ProjectEntry's update_check {value!a} has no {missing} (AC-5)"]
    values = {name: getattr(value, name) for name in OUTCOME_MEMBERS}
    return outcome_problems(label=label, values=values, expected=expected, at=at, project=project)


def tick_entry_problems(*, observer: Any, expected: Mapping[Path, Optional[Outcome]], at: str) -> List[str]:
    """The one tick a later observe stage saw holds, in its ``projects``, each outcome of `expected` (AC-5)."""
    if len(observer.TICKS) != 1:
        return [f"the later observe stage saw {len(observer.TICKS)} ticks, not one"]
    projects = observer.TICKS[0].projects
    problems: List[str] = []
    for project, outcome in expected.items():
        entry = projects.get(project)
        label = f"the tick's entry of {project.name}"
        problems += project_entry_problems(label=label, entry=entry, expected=outcome, at=at, project=project)
    return problems


# --- The WARNING records (AC-3) -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class WarnedStep:
    """A step that printed no line, as its WARNING record must name it: the step, its exit status or the class name
    of its exception, and its standard error, decoded with replacement and stripped."""

    step: str
    exit_status: Optional[int] = None
    cause: Optional[str] = None
    stderr: str = ""


def names_warned(*, message: str, project: Path, warned: WarnedStep) -> bool:
    """`message` names `project`, and, apart from the project's path, the step, its status or cause and its standard
    error."""
    if not names_path(text=message, path=project):
        return False
    own = without_path(text=message, path=project)
    status_named = warned.exit_status is None or names_number(text=own, number=warned.exit_status)
    cause_named = warned.cause is None or warned.cause in own
    return names_word(text=own, word=warned.step) and status_named and cause_named and warned.stderr in own


def warning_problems(*, records: Sequence[logging.LogRecord], expected: Sequence[Tuple[Path, WarnedStep]]) -> List[str]:
    """For each step of `expected` a WARNING record names it (AC-3)."""
    messages = [record.getMessage() for record in records if record.levelno == logging.WARNING]
    return [
        f"no WARNING record names {str(project)!a}, the step {warned.step!a}, the status {warned.exit_status!a} or "
        f"the cause {warned.cause!a}, and the standard error {warned.stderr!a}; the WARNING records are {messages!a}"
        for project, warned in expected
        if not any(names_warned(message=message, project=project, warned=warned) for message in messages)
    ]


# --- Plain status (AC-5) --------------------------------------------------------------------------------------------


def line_name(*, name: str) -> str:
    """A plain line's name without case, ``_`` and ``-`` read as spaces."""
    return re.sub(pattern=NAME_SPACING, repl=SPACE, string=name.strip().lower())


def plain_lines(*, text: str) -> List[Tuple[str, str]]:
    """The ``Name: value`` lines of `text`, in order, each name read by ``line_name``."""
    found: List[Tuple[str, str]] = []
    for line in text.splitlines():
        name, separator, value = line.partition(PLAIN_SEPARATOR)
        if separator and name.strip():
            found.append((line_name(name=name), value.strip()))
    return found


def value_tokens(*, value: str) -> List[str]:
    """The words of a line's value, without case."""
    return [token.lower() for token in re.split(pattern=TOKEN_SEPARATORS, string=value) if token]


def update_value_problems(*, label: str, value: str, entry: Mapping[str, Any], outcome: Mapping[str, Any]) -> List[str]:
    """The ``update`` line's value holds the entry's directory, the outcome's line and its at, and, apart from them,
    its step and exit status as words (AC-5)."""
    texts = [str(entry.get(FIELD_DIRECTORY)), str(outcome.get(FIELD_LINE)), str(outcome.get(FIELD_AT))]
    missing = [text for text in texts if text not in value]
    rest = value
    for text in texts:
        rest = rest.replace(text, SPACE)
    words = value_tokens(value=rest)
    missing += [
        str(outcome.get(name))
        for name in (FIELD_STEP, FIELD_EXIT_STATUS)
        if str(outcome.get(name)).lower() not in words
    ]
    return [] if not missing else [f"{label}: the update line {value!a} does not name {missing!a} (AC-5)"]


def update_lines_problems(*, label: str, text: str, entries: Sequence[Any]) -> List[str]:
    """Plain status wrote one ``project`` line per entry and, right after the line of each entry whose
    ``update_check`` is an object, one ``update`` line naming it; no other ``update`` line (AC-5)."""
    lines = plain_lines(text=text)
    projects = [index for index, (name, _) in enumerate(lines) if name == LINE_PROJECT]
    if len(projects) != len(entries):
        return [f"{label}: status wrote the project lines {[lines[i] for i in projects]!a}, not one per {entries!a}"]
    expected: Dict[int, Tuple[Mapping[str, Any], Mapping[str, Any]]] = {}
    for index, entry in zip(projects, entries):
        outcome = entry.get(FIELD_UPDATE_CHECK) if isinstance(entry, dict) else None
        if isinstance(outcome, dict):
            expected[index + 1] = (entry, outcome)
    found = [index for index, (name, _) in enumerate(lines) if name == LINE_UPDATE]
    if found != sorted(expected):
        return [
            f"{label}: status wrote update lines at {found} of {lines!a}, not one right after the project line of "
            f"each entry holding an update_check, at {sorted(expected)} (AC-5)"
        ]
    problems: List[str] = []
    for index, (entry, outcome) in expected.items():
        problems += update_value_problems(label=label, value=lines[index][1], entry=entry, outcome=outcome)
    return problems


def run_status(*, cli: ModuleType, hooks: Any, root: Path, capsys: pytest.CaptureFixture[str]) -> Tuple[Any, str]:
    """Plain ``fleet.py --host-root <root> status`` in process (``cli.main``): its exit code and standard output."""
    capsys.readouterr()
    code = cli.main(argv=[HOST_ROOT_OPTION, str(root), VERB_STATUS], hooks=hooks, scripts_dir=fx.SCRIPTS_DIR)
    return code, capsys.readouterr().out


# --- AC-1, AC-2: the stage's contract and its constants -------------------------------------------------------------


def test_the_stage_meets_the_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1 (DL-001, DL-003): ``stage.check_stage_module`` accepts the stage and answers ``(framework-update,)``; its
    ``CLASS`` is ``act``, its ``ORDER`` an ``int`` above ``project_state.ORDER``, so it runs after the project-state
    stage, and its ``TIME_SHARE`` a number above 0 and below 1."""
    package = fx.load_package(monkeypatch=monkeypatch)
    update = package.module(name=FRAMEWORK_UPDATE_MODULE, names=FRAMEWORK_UPDATE_NAMES)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    stage = package.module(name=STAGE_MODULE, names=STAGE_NAMES)
    claimed = tuple(stage.check_stage_module(module=update))
    problems = [] if claimed == (FRAMEWORK_UPDATE_STAGE,) else [f"the stage claims {claimed!a} (AC-1)"]
    if update.CLASS != CLASS_ACT or update.CLASS != stage.CLASS_ACT:
        problems.append(f"the stage's CLASS is {update.CLASS!a}, not {CLASS_ACT!a} (DL-001)")
    order = update.ORDER
    if not is_number(value=order) or not isinstance(order, int) or order <= project_state.ORDER:
        problems.append(f"the stage's ORDER is {order!a}, not an int above project_state's {project_state.ORDER!a}")
    share = update.TIME_SHARE
    if not is_number(value=share) or not 0 < share < 1:
        problems.append(f"the stage's TIME_SHARE is {share!a}, not a number above 0 and below 1 (AC-3, DL-003)")
    assert not problems, LINE_FEED.join(problems)


def test_exit_available_is_the_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2 (DL-008): the stage's own ``EXIT_AVAILABLE`` is 10, the one ``int`` the product check assigns to its
    module-level ``EXIT_AVAILABLE``, read from that file's AST (the keeper imports no script, P-5.1 of #107)."""
    package = fx.load_package(monkeypatch=monkeypatch)
    update = package.module(name=FRAMEWORK_UPDATE_MODULE, names=FRAMEWORK_UPDATE_NAMES)
    assigned = assigned_numbers(path=PRODUCT_CHECK, name=NAME_EXIT_AVAILABLE)
    assert assigned == [EXIT_AVAILABLE], f"{PRODUCT_CHECK} assigns EXIT_AVAILABLE {assigned}, not [{EXIT_AVAILABLE}]"
    stage_value = update.EXIT_AVAILABLE
    assert is_number(value=stage_value) and stage_value == assigned[0], (
        f"the stage's EXIT_AVAILABLE is {stage_value!a}, not the check's {assigned[0]} (DL-008)"
    )


# --- AC-1: which projects are checked, on which ticks ---------------------------------------------------------------


def test_only_an_available_project_with_the_script_is_checked(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1, AC-5 (DL-007), with the test marker in ``sys._xoptions``: of three registered projects, one without
    ``.git`` (its framework root holding the script), one available whose framework root holds no script, and one
    available whose framework root is another directory holding it (``hooklib.framework_root`` replaced), a ``run_one``
    tick runs one step: the check of the last, as the module docstring states, its script under that framework root,
    ``-X <marker>`` after the interpreter, in the project's own directory. The snapshot shows that project's outcome,
    ``check``, 0 and the first line, and ``update_check`` null for the other two; the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = with_marker(monkeypatch=monkeypatch, interpreter=kit.interpreter)
    base = tmp_path.resolve()
    unavailable: Path = fx.project(root=base / "a-unavailable", checkout=False, wrapper=None)
    write_scripts(framework_root=unavailable)
    without: Path = fx.project(root=base / "b-without-script", checkout=True, wrapper=None)
    served: Path = fx.project(root=base / "c-served", checkout=True, wrapper=None)
    framework_root = base / "c-framework-root"
    write_scripts(framework_root=framework_root)
    roots = FrameworkRoots(real=kit.hooklib.framework_root, roots={served: framework_root})
    monkeypatch.setattr(target=kit.hooklib, name=NAME_FRAMEWORK_ROOT, value=roots)
    answers = {(served, CHECK_SCRIPT): [StepAnswer(returncode=EXIT_CURRENT, stdout=printed(text=LINE_CURRENT))]}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(unavailable, without, served))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the three projects"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    expected_steps = [check_step(project=served, framework_root=framework_root)]
    problems += calls_problems(
        label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit_of(kit=kit)
    )
    expected = {
        unavailable: None,
        without: None,
        served: Outcome(step=STEP_CHECK, exit_status=EXIT_CURRENT, line=LINE_CURRENT),
    }
    at = clock.stamp_at(offset=TICK_START)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    problems += stage_result_problems(label=label, snapshot=snapshot, result=RESULT_RAN)
    assert not problems, LINE_FEED.join(problems)


def test_a_script_whose_existence_cannot_be_told_is_not_checked(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-1 (DL-007): of two available projects whose framework roots hold both scripts, the first's
    ``Path.is_file`` of its check script raises ``PermissionError`` (an ``OSError``), every other ``is_file`` answering
    as it does. A ``run_one`` tick asks that call at least once and counts the script as absent: one step runs, the
    second project's check; the first's ``update_check`` is null, the second's its outcome; the stage ``ran`` and the
    tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    untold = served_project(root=base / "a-untold")
    served = served_project(root=base / "b-served")
    current = StepAnswer(returncode=EXIT_CURRENT, stdout=printed(text=LINE_CURRENT))
    answers = {(project, CHECK_SCRIPT): [current] for project in (untold, served)}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(untold, served))
    refusal = refuse_is_file(monkeypatch=monkeypatch, path=untold / SCRIPTS_DIRNAME / CHECK_SCRIPT)
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the untold script"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    if refusal.refused < 1:
        problems.append(f"{label}: no Path.is_file of {str(refusal.path)!a} was asked, so no OSError was raised")
    problems += stage_result_problems(label=label, snapshot=snapshot, result=RESULT_RAN)
    problems += calls_problems(
        label=label, calls=double.calls, expected=[check_step(project=served)], marker=marker, limit=limit_of(kit=kit)
    )
    expected = {untold: None, served: Outcome(step=STEP_CHECK, exit_status=EXIT_CURRENT, line=LINE_CURRENT)}
    at = clock.stamp_at(offset=TICK_START)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    assert not problems, LINE_FEED.join(problems)


def test_every_tick_runs_the_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1, AC-3, without the test marker: ``run()`` on a ``FakeClock`` stopped at +90 s ticks at +0 s, a forge pass,
    and at +60 s, not one; each tick runs the check of the one served project once, its argv holding no ``-X``, so the
    stage keeps no cadence of its own, and each check's ``timeout`` is the whole limit of its own tick, nothing of the
    first tick's limit kept; the last snapshot's outcome is the second tick's (``at`` its ``started_at``)."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    served = served_project(root=tmp_path.resolve() / "served")
    answers = {(served, CHECK_SCRIPT): [StepAnswer(returncode=EXIT_CURRENT, stdout=printed(text=LINE_CURRENT))]}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = tmp_path.resolve() / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served,))
    observer = fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER - 1)
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(observer, kit.update))
    clock.at(offset=TWO_TICKS_STOP_AT, action=keeper.request_stop)
    code = run_loop(keeper=keeper, clock=clock)
    label = "the two ticks"
    problems = clock_problems(label=label, clock=clock)
    if code != EXIT_STOPPED:
        problems.append(f"{label}: run() answered {code!a}, not {EXIT_STOPPED}")
    passes = [tick.forge_pass for tick in observer.TICKS]
    if passes != EXPECTED_FORGE_PASSES:
        problems.append(f"{label}: the ticks' forge passes were {passes!a}, not {EXPECTED_FORGE_PASSES!a}")
    expected_steps = [check_step(project=served), check_step(project=served)]
    limit = limit_of(kit=kit)
    problems += calls_problems(label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit)
    problems += timeouts_problems(label=label, calls=double.calls, expected=[limit, limit])
    problems += snapshot_outcome_problems(
        label=label,
        snapshot=read_snapshot(kit=kit, root=root),
        expected={served: Outcome(step=STEP_CHECK, exit_status=EXIT_CURRENT, line=LINE_CURRENT)},
        at=clock.stamp_at(offset=SECOND_TICK_OFFSET),
    )
    assert not problems, LINE_FEED.join(problems)


def test_the_stage_is_held_after_a_failure_and_in_safe_mode(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1 (``stage.runnable``), with ``enter_after_failing_ticks`` 1: an observe stage ordered before the stage raises
    in the first ``run_one`` tick, which is failing, and the stage is ``held`` after it; in the second tick that stage
    runs, the keeper is in safe mode and the stage is ``held`` again. Neither tick runs a step, and neither snapshot
    shows an outcome for the served project."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    without_marker(monkeypatch=monkeypatch)
    served = served_project(root=tmp_path.resolve() / "served")
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers={}))
    root = tmp_path.resolve() / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served,))
    failing = FailOnce()
    failer = fx.fake_stage(
        name=FAILS_ONCE_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER - 1, run=failing.run
    )
    config = kit.config.KeeperConfig(enter_after_failing_ticks=1, leave_after_healthy_ticks=LEAVE_AFTER_HEALTHY_TICKS)
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(failer, kit.update), config=config)
    first = run_tick(keeper=keeper, clock=clock)
    after_failure = read_snapshot(kit=kit, root=root)
    second = run_tick(keeper=keeper, clock=clock)
    in_safe_mode = read_snapshot(kit=kit, root=root)
    problems = clock_problems(label="the held ticks", clock=clock)
    seen = [
        (first, stage_results(snapshot=after_failure).get(FAILS_ONCE_STAGE)),
        (second, stage_results(snapshot=in_safe_mode).get(FAILS_ONCE_STAGE), in_safe_mode.get(FIELD_MODE)),
    ]
    wanted = [
        (OUTCOME_FAILING, (CLASS_OBSERVE, RESULT_ERROR)),
        (OUTCOME_HEALTHY, (CLASS_OBSERVE, RESULT_RAN), MODE_SAFE),
    ]
    if seen != wanted:
        problems.append(f"the two ticks were {seen!a}, not {wanted!a}: a failing tick, then one in safe mode")
    for label, snapshot in (("after a failure", after_failure), ("in safe mode", in_safe_mode)):
        problems += stage_result_problems(label=label, snapshot=snapshot, result=RESULT_HELD)
        at = last_tick_of(snapshot=snapshot).get(FIELD_STARTED_AT, "")
        problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected={served: None}, at=str(at))
    if double.calls:
        problems.append(f"a held stage ran the steps {[call.shown() for call in double.calls]!a} (AC-1)")
    assert not problems, LINE_FEED.join(problems)


# --- AC-2, AC-4: the file step --------------------------------------------------------------------------------------


def test_available_files_the_update_issue_in_the_same_tick(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-2, UB-2 (DL-011): the check exits ``EXIT_AVAILABLE`` and the same ``run_one`` tick runs the file step,
    ``framework_update_issue.py file`` and no other argument, each step's ``timeout`` the whole limit since the clock
    did not move; each step ends its line with CR LF, which the outcome drops. The outcome is the file step's,
    ``file``, 0 and its line; the ``NullAdapter`` was never called (no leg, no model session); the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    served = served_project(root=tmp_path.resolve() / "served")
    answers = {
        (served, CHECK_SCRIPT): [
            StepAnswer(returncode=EXIT_AVAILABLE, stdout=printed(text=LINE_AVAILABLE, end=CARRIAGE_RETURN_LINE_FEED))
        ],
        (served, FILE_SCRIPT): [
            StepAnswer(returncode=EXIT_FILED, stdout=printed(text=LINE_IN_PROGRESS, end=CARRIAGE_RETURN_LINE_FEED))
        ],
    }
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = tmp_path.resolve() / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served,))
    adapter = kit.null.NullAdapter()
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,), adapter=adapter)
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the available check"
    limit = limit_of(kit=kit)
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    expected_steps = [check_step(project=served), file_step(project=served)]
    problems += calls_problems(label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit)
    problems += timeouts_problems(label=label, calls=double.calls, expected=[limit, limit])
    problems += snapshot_outcome_problems(
        label=label,
        snapshot=snapshot,
        expected={served: Outcome(step=STEP_FILE, exit_status=EXIT_FILED, line=LINE_IN_PROGRESS)},
        at=clock.stamp_at(offset=TICK_START),
    )
    if adapter.calls:
        problems.append(f"{label}: the stage reached the OS adapter: {adapter.calls!a} (AC-2: no leg)")
    assert not problems, LINE_FEED.join(problems)


#: Each exit status but ``EXIT_AVAILABLE`` and the line its check prints, None for one that prints none.
OTHER_EXITS: Mapping[int, Optional[str]] = {
    EXIT_CURRENT: LINE_CURRENT,
    EXIT_ERROR: None,
    EXIT_USAGE: None,
    EXIT_HELD: LINE_HELD,
    EXIT_BUSY: LINE_CHECK_BUSY,
    EXIT_OFF: LINE_OFF,
    EXIT_NOT_CONFIGURED: LINE_CHECK_NOT_CONFIGURED,
}


def other_exit_problems(*, kit: UpdateKit, monkeypatch: pytest.MonkeyPatch, base: Path, status: int) -> List[str]:
    """One ``run_one`` tick of its own host root whose one project's check exits `status`, printing its line of
    ``OTHER_EXITS`` or, for none, only the usage text on standard error: no file step, the outcome the check's."""
    line = OTHER_EXITS[status]
    served = served_project(root=base / "served")
    answer = StepAnswer(returncode=status, stdout=b"" if line is None else printed(text=line), stderr=USAGE_STDERR)
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers={(served, CHECK_SCRIPT): [answer]}))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served,))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = f"the check exiting {status}"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += calls_problems(
        label=label, calls=double.calls, expected=[check_step(project=served)], marker=(), limit=limit_of(kit=kit)
    )
    expected = Outcome(step=STEP_CHECK, exit_status=status, line=line, stderr=USAGE_MARKER)
    at = clock.stamp_at(offset=TICK_START)
    return problems + snapshot_outcome_problems(label=label, snapshot=snapshot, expected={served: expected}, at=at)


def test_no_other_exit_runs_the_file_step(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-2: for each check exit status of ``OTHER_EXITS`` (0, 1, 2 and 11 to 14), each in a ``run_one`` tick of its
    own, the check runs and no file step follows; the outcome is the check's, its first line, or for 1 and 2, which
    print none, the stage's text naming the status and not the standard error; each tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    without_marker(monkeypatch=monkeypatch)
    problems: List[str] = []
    for status in OTHER_EXITS:
        base = tmp_path.resolve() / f"exit-{status}"
        problems += other_exit_problems(kit=kit, monkeypatch=monkeypatch, base=base, status=status)
    assert not problems, LINE_FEED.join(problems)


def test_off_runs_no_file_step(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-4: the check exits ``EXIT_OFF`` (13) printing its off line; no file step runs, and the outcome is ``check``,
    13 and that line; the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    served = served_project(root=tmp_path.resolve() / "served")
    answers = {(served, CHECK_SCRIPT): [StepAnswer(returncode=EXIT_OFF, stdout=printed(text=LINE_OFF))]}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = tmp_path.resolve() / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served,))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the check that is off"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += calls_problems(
        label=label, calls=double.calls, expected=[check_step(project=served)], marker=marker, limit=limit_of(kit=kit)
    )
    problems += snapshot_outcome_problems(
        label=label,
        snapshot=snapshot,
        expected={served: Outcome(step=STEP_CHECK, exit_status=EXIT_OFF, line=LINE_OFF)},
        at=clock.stamp_at(offset=TICK_START),
    )
    assert not problems, LINE_FEED.join(problems)


# --- AC-3: a failing step, the time limit and the tick's expiry -----------------------------------------------------

AVAILABLE_ANSWER = StepAnswer(returncode=EXIT_AVAILABLE, stdout=printed(text=LINE_AVAILABLE))
FILED_ANSWER = StepAnswer(returncode=EXIT_FILED, stdout=printed(text=LINE_IN_PROGRESS))


@dataclass(frozen=True)
class FailureCase:
    """One project of the failing-step row: its directory's name, the answers of its scripts, the scripts it must
    run in order, its outcome and, for a step that prints no line, what its WARNING record names."""

    dirname: str
    answers: Tuple[Tuple[str, StepAnswer], ...]
    scripts: Tuple[str, ...]
    outcome: Outcome
    warned: Optional[WarnedStep] = None


FAILURE_CASES: Tuple[FailureCase, ...] = (
    FailureCase(
        dirname="a-check-error",
        answers=((CHECK_SCRIPT, StepAnswer(returncode=EXIT_ERROR, stderr=CHECK_ERROR_STDERR)),),
        scripts=(CHECK_SCRIPT,),
        outcome=Outcome(step=STEP_CHECK, exit_status=EXIT_ERROR, stderr=CHECK_ERROR_MARKER),
        warned=WarnedStep(step=STEP_CHECK, exit_status=EXIT_ERROR, stderr=CHECK_ERROR_TEXT),
    ),
    FailureCase(
        dirname="b-check-busy",
        answers=((CHECK_SCRIPT, StepAnswer(returncode=EXIT_BUSY, stdout=printed(text=LINE_CHECK_BUSY))),),
        scripts=(CHECK_SCRIPT,),
        outcome=Outcome(step=STEP_CHECK, exit_status=EXIT_BUSY, line=LINE_CHECK_BUSY),
    ),
    FailureCase(
        dirname="c-check-not-configured",
        answers=(
            (CHECK_SCRIPT, StepAnswer(returncode=EXIT_NOT_CONFIGURED, stdout=printed(text=LINE_CHECK_NOT_CONFIGURED))),
        ),
        scripts=(CHECK_SCRIPT,),
        outcome=Outcome(step=STEP_CHECK, exit_status=EXIT_NOT_CONFIGURED, line=LINE_CHECK_NOT_CONFIGURED),
    ),
    FailureCase(
        dirname="d-file-error",
        answers=(
            (CHECK_SCRIPT, AVAILABLE_ANSWER),
            (FILE_SCRIPT, StepAnswer(returncode=EXIT_ERROR, stderr=FILE_ERROR_STDERR)),
        ),
        scripts=(CHECK_SCRIPT, FILE_SCRIPT),
        outcome=Outcome(step=STEP_FILE, exit_status=EXIT_ERROR, stderr=FILE_ERROR_MARKER),
        warned=WarnedStep(step=STEP_FILE, exit_status=EXIT_ERROR, stderr=FILE_ERROR_TEXT),
    ),
    FailureCase(
        dirname="e-file-busy",
        answers=(
            (CHECK_SCRIPT, AVAILABLE_ANSWER),
            (FILE_SCRIPT, StepAnswer(returncode=EXIT_BUSY, stdout=printed(text=LINE_FILE_BUSY))),
        ),
        scripts=(CHECK_SCRIPT, FILE_SCRIPT),
        outcome=Outcome(step=STEP_FILE, exit_status=EXIT_BUSY, line=LINE_FILE_BUSY),
    ),
    FailureCase(
        dirname="f-file-not-configured",
        answers=(
            (CHECK_SCRIPT, AVAILABLE_ANSWER),
            (FILE_SCRIPT, StepAnswer(returncode=EXIT_NOT_CONFIGURED, stdout=printed(text=LINE_FILE_NOT_CONFIGURED))),
        ),
        scripts=(CHECK_SCRIPT, FILE_SCRIPT),
        outcome=Outcome(step=STEP_FILE, exit_status=EXIT_NOT_CONFIGURED, line=LINE_FILE_NOT_CONFIGURED),
    ),
    FailureCase(
        dirname="g-check-cannot-start",
        answers=((CHECK_SCRIPT, StepAnswer(raises=os_error)),),
        scripts=(CHECK_SCRIPT,),
        outcome=Outcome(step=STEP_CHECK, exit_status=None, cause=CAUSE_OS_ERROR),
        warned=WarnedStep(step=STEP_CHECK, cause=CAUSE_OS_ERROR),
    ),
    FailureCase(
        dirname="h-check-timed-out",
        answers=((CHECK_SCRIPT, StepAnswer(raises=timeout_expired)),),
        scripts=(CHECK_SCRIPT,),
        outcome=Outcome(step=STEP_CHECK, exit_status=None, cause=CAUSE_TIMEOUT, stderr=TIMEOUT_MARKER),
        warned=WarnedStep(step=STEP_CHECK, cause=CAUSE_TIMEOUT, stderr=TIMEOUT_TEXT),
    ),
)


def test_a_failing_step_leaves_the_tick_healthy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3 (DL-011): one ``run_one`` tick over the eight projects of ``FAILURE_CASES``, in path order: a check that
    exits 1 printing nothing, with a standard error that is no UTF-8; checks exiting 12 and 14; three checks exiting 10
    whose file step exits 1 printing nothing, 12 and 14; a check whose ``subprocess.run`` raises ``OSError``, and one
    raising ``TimeoutExpired`` carrying the standard error it captured, no UTF-8 (``timeout_expired``). Every project
    is served, each step shaped as the module docstring states, the stage ``ran`` and the tick is healthy; each outcome
    is as its case states, its line holding no standard error, and each step that printed no line has its WARNING
    record, naming its standard error, the timed-out check's included."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    caplog.set_level(level=logging.WARNING)
    base = tmp_path.resolve()
    projects = {case.dirname: served_project(root=base / case.dirname) for case in FAILURE_CASES}
    answers = {(projects[case.dirname], script): [answer] for case in FAILURE_CASES for script, answer in case.answers}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=projects.values())
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the failing steps"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += stage_result_problems(label=label, snapshot=snapshot, result=RESULT_RAN)
    expected_steps = [
        step_of(project=projects[case.dirname], script=script) for case in FAILURE_CASES for script in case.scripts
    ]
    problems += calls_problems(
        label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit_of(kit=kit)
    )
    expected = {projects[case.dirname]: case.outcome for case in FAILURE_CASES}
    at = clock.stamp_at(offset=TICK_START)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    warned = [(projects[case.dirname], case.warned) for case in FAILURE_CASES if case.warned is not None]
    problems += warning_problems(records=caplog.records, expected=warned)
    assert not problems, LINE_FEED.join(problems)


def test_each_timeout_is_what_is_left_of_the_limit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-3 (DL-003): two projects whose check exits 10 and whose file step exits 0, the clock moving on by an eighth
    of the limit at each step: the four steps run, in order, with the timeouts of the limit less 0, 1, 2 and 3 eighths
    of it, ``TIME_SHARE`` of the remaining time at the stage's start, read on ``tick.monotonic``; both outcomes are the
    file step's and the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    first, second = served_project(root=base / "a-first"), served_project(root=base / "b-second")
    clock = fx.FakeClock()
    limit = limit_of(kit=kit)
    answers = {
        key: [answer]
        for project in (first, second)
        for key, answer in (((project, CHECK_SCRIPT), AVAILABLE_ANSWER), ((project, FILE_SCRIPT), FILED_ANSWER))
    }
    hook = ClockMove(clock=clock, seconds=limit / STEP_SHARES)
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers, hook=hook))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(first, second))
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the moving clock"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    expected_steps = [
        step for project in (first, second) for step in (check_step(project=project), file_step(project=project))
    ]
    problems += calls_problems(label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit)
    left = [limit - index * limit / STEP_SHARES for index in range(len(expected_steps))]
    problems += timeouts_problems(label=label, calls=double.calls, expected=left)
    filed = Outcome(step=STEP_FILE, exit_status=EXIT_FILED, line=LINE_IN_PROGRESS)
    at = clock.stamp_at(offset=TICK_START)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected={first: filed, second: filed}, at=at)
    assert not problems, LINE_FEED.join(problems)


def test_the_limit_is_a_share_of_what_remains_at_the_stage_start(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-3 (DL-003): an observe stage ordered before the stage takes a quarter of the tick's deadline, so the stage
    starts with three quarters of it left; the check exits 10 and the file step 0, the clock moving on by an eighth of
    the stage's limit at each step. The limit is ``TIME_SHARE`` of what remained at the stage's start, not of the whole
    deadline: the two timeouts are that limit and that limit less an eighth of it; the outcome is the file step's and
    the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    served = served_project(root=tmp_path.resolve() / "served")
    clock = fx.FakeClock()
    spent = deadline_of(kit=kit) / SPENT_SHARES
    limit = limit_of(kit=kit, spent=spent)
    answers = {(served, CHECK_SCRIPT): [AVAILABLE_ANSWER], (served, FILE_SCRIPT): [FILED_ANSWER]}
    hook = ClockMove(clock=clock, seconds=limit / STEP_SHARES)
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers, hook=hook))
    root = tmp_path.resolve() / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served,))
    spender = SpendTime(clock=clock, seconds=spent)
    earlier = fx.fake_stage(name=SPENDER_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER - 1, run=spender.run)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(earlier, kit.update))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the clock moved before the stage"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    if len(earlier.TICKS) != 1:
        problems.append(f"{label}: the earlier stage ran in {len(earlier.TICKS)} ticks, not one")
    expected_steps = [check_step(project=served), file_step(project=served)]
    problems += calls_problems(label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit)
    problems += timeouts_problems(label=label, calls=double.calls, expected=[limit, limit - limit / STEP_SHARES])
    problems += snapshot_outcome_problems(
        label=label,
        snapshot=snapshot,
        expected={served: Outcome(step=STEP_FILE, exit_status=EXIT_FILED, line=LINE_IN_PROGRESS)},
        at=clock.stamp_at(offset=TICK_START),
    )
    assert not problems, LINE_FEED.join(problems)


def test_each_tick_takes_a_limit_of_its_own(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-3, AC-1 (DL-003): two ``run_one`` ticks of one keeper, the second a minute after the first ended on its
    clock; an observe stage ordered before the stage takes a quarter of the tick's deadline in the first tick and
    nothing in the second, and the check exits 0 in both. Each tick's limit is ``TIME_SHARE`` of what remained of that
    tick at the stage's start, so the first step of each tick, its check, has the timeout of that share of three
    quarters of the deadline, then of the whole deadline: no limit is kept from an earlier tick. Both ticks are
    healthy and the snapshot's outcome is the second tick's."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    served = served_project(root=tmp_path.resolve() / "served")
    answers = {(served, CHECK_SCRIPT): [StepAnswer(returncode=EXIT_CURRENT, stdout=printed(text=LINE_CURRENT))]}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = tmp_path.resolve() / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served,))
    clock = fx.FakeClock()
    spent = deadline_of(kit=kit) / SPENT_SHARES
    spender = SpendEachTick(clock=clock, seconds=(spent, NO_SECONDS_SPENT))
    earlier = fx.fake_stage(name=SPENDER_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER - 1, run=spender.run)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(earlier, kit.update))
    first = run_tick(keeper=keeper, clock=clock)
    clock.advance(seconds=SECOND_TICK_OFFSET)
    second_start = clock.offset
    second = run_tick(keeper=keeper, clock=clock)
    label = "the limit of each tick"
    problems = clock_problems(label=label, clock=clock)
    if [first, second] != [OUTCOME_HEALTHY, OUTCOME_HEALTHY]:
        problems.append(f"{label}: the ticks answered {[first, second]!a}, not healthy twice")
    if len(earlier.TICKS) != len(spender.seconds):
        problems.append(f"{label}: the earlier stage ran in {len(earlier.TICKS)} ticks, not {len(spender.seconds)}")
    limits = [limit_of(kit=kit, spent=spent), limit_of(kit=kit)]
    expected_steps = [check_step(project=served), check_step(project=served)]
    problems += calls_problems(
        label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=max(limits)
    )
    problems += timeouts_problems(label=label, calls=double.calls, expected=limits)
    problems += snapshot_outcome_problems(
        label=label,
        snapshot=read_snapshot(kit=kit, root=root),
        expected={served: Outcome(step=STEP_CHECK, exit_status=EXIT_CURRENT, line=LINE_CURRENT)},
        at=clock.stamp_at(offset=second_start),
    )
    assert not problems, LINE_FEED.join(problems)


def test_no_step_starts_once_the_limit_is_spent(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-3 (DL-012): of two projects, the first's check exits 10 while the clock moves past the stage's limit, though
    not to the tick's deadline. No step starts after it: no file step for the first, nothing for the second. The first
    keeps the check's outcome, ``at`` still the tick's ``started_at``; the second's ``update_check`` is null; the stage
    ``ran`` and the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    first, second = served_project(root=base / "a-first"), served_project(root=base / "b-second")
    clock = fx.FakeClock()
    limit = limit_of(kit=kit)
    past = limit + (deadline_of(kit=kit) - limit) / 2
    answers = {(project, CHECK_SCRIPT): [AVAILABLE_ANSWER] for project in (first, second)}
    hook = ClockMove(clock=clock, seconds=past, count=1)
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers, hook=hook))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(first, second))
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the spent limit"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += stage_result_problems(label=label, snapshot=snapshot, result=RESULT_RAN)
    problems += calls_problems(
        label=label, calls=double.calls, expected=[check_step(project=first)], marker=marker, limit=limit
    )
    problems += timeouts_problems(label=label, calls=double.calls, expected=[limit])
    expected = {first: Outcome(step=STEP_CHECK, exit_status=EXIT_AVAILABLE, line=LINE_AVAILABLE), second: None}
    at = clock.stamp_at(offset=TICK_START)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    assert not problems, LINE_FEED.join(problems)


def test_no_check_starts_once_an_earlier_check_spent_the_limit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-3 (DL-012): of two projects, the first's check exits 0, so no file step follows, while the clock moves past
    the stage's limit, though not to the tick's deadline. The second's check finds nothing left of the limit and does
    not start: one step runs, the first keeps the check's outcome and the second, left without a step, has no outcome:
    its ``update_check`` is None in the tick an observe stage ordered after the stage sees, and null in the snapshot.
    The stage ``ran`` and the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    first, second = served_project(root=base / "a-first"), served_project(root=base / "b-second")
    clock = fx.FakeClock()
    limit = limit_of(kit=kit)
    past = limit + (deadline_of(kit=kit) - limit) / 2
    current = StepAnswer(returncode=EXIT_CURRENT, stdout=printed(text=LINE_CURRENT))
    answers = {(project, CHECK_SCRIPT): [current] for project in (first, second)}
    hook = ClockMove(clock=clock, seconds=past, count=1)
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers, hook=hook))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(first, second))
    observer = fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER + 1)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update, observer))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the limit an earlier check spent"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += stage_result_problems(label=label, snapshot=snapshot, result=RESULT_RAN)
    problems += calls_problems(
        label=label, calls=double.calls, expected=[check_step(project=first)], marker=marker, limit=limit
    )
    problems += timeouts_problems(label=label, calls=double.calls, expected=[limit])
    expected = {first: Outcome(step=STEP_CHECK, exit_status=EXIT_CURRENT, line=LINE_CURRENT), second: None}
    at = clock.stamp_at(offset=TICK_START)
    problems += tick_entry_problems(observer=observer, expected=expected, at=at)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    assert not problems, LINE_FEED.join(problems)


def test_no_step_starts_once_the_tick_has_expired(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-3 (DL-012): of two projects, the first's check exits 10 and, while it runs, the tick's ``expired`` event is
    set (an observe stage ordered before the stage gives the double the tick). No step starts after it: no file step,
    nothing for the second project, whose ``update_check`` is null; the first keeps the check's outcome; the tick is
    healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    first, second = served_project(root=base / "a-first"), served_project(root=base / "b-second")
    observer = fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER - 1)
    answers = {(project, CHECK_SCRIPT): [AVAILABLE_ANSWER] for project in (first, second)}
    hook = ExpireOnFirstCall(observer=observer)
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers, hook=hook))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(first, second))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(observer, kit.update))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the expired tick"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += calls_problems(
        label=label, calls=double.calls, expected=[check_step(project=first)], marker=marker, limit=limit_of(kit=kit)
    )
    expected = {first: Outcome(step=STEP_CHECK, exit_status=EXIT_AVAILABLE, line=LINE_AVAILABLE), second: None}
    at = clock.stamp_at(offset=TICK_START)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    assert not problems, LINE_FEED.join(problems)


# --- AC-5: the outcome in the tick, the snapshot and plain status ---------------------------------------------------


def test_the_line_is_the_first_line_holding_more_than_white_space(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """AC-5 (DL-013): one ``run_one`` tick over two projects whose check prints lines holding no more than white space
    before its answer: the first's check exits 0 printing a blank line first, the second's exits 11 printing a line of
    spaces and a tab, a blank line, then its answer padded with spaces, each line ending in CR LF. Each outcome's line
    is the first line holding more than white space, stripped, never the stage's own text; the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    blank_first = served_project(root=base / "a-blank-first")
    white_space_first = served_project(root=base / "b-white-space-first")
    blank_stdout = printed(text=BLANK_LINE) + printed(text=LINE_CURRENT) + printed(text=SECOND_LINE)
    white_space_stdout = b"".join(
        printed(text=text, end=CARRIAGE_RETURN_LINE_FEED)
        for text in (WHITE_SPACE_LINE, BLANK_LINE, f"{PADDING}{LINE_HELD}{PADDING}", SECOND_LINE)
    )
    answers = {
        (blank_first, CHECK_SCRIPT): [StepAnswer(returncode=EXIT_CURRENT, stdout=blank_stdout)],
        (white_space_first, CHECK_SCRIPT): [StepAnswer(returncode=EXIT_HELD, stdout=white_space_stdout)],
    }
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(blank_first, white_space_first))
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the white space before the first line"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    expected_steps = [check_step(project=blank_first), check_step(project=white_space_first)]
    problems += calls_problems(
        label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit_of(kit=kit)
    )
    expected = {
        blank_first: Outcome(step=STEP_CHECK, exit_status=EXIT_CURRENT, line=LINE_CURRENT),
        white_space_first: Outcome(step=STEP_CHECK, exit_status=EXIT_HELD, line=LINE_HELD),
    }
    at = clock.stamp_at(offset=TICK_START)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    assert not problems, LINE_FEED.join(problems)


def test_the_snapshot_and_status_show_the_outcome(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-5: a ``run_one`` tick over a served project whose check exits 10 and whose file step exits 0 printing two
    lines, and a project without ``.git``: an observe stage ordered after the stage sees the served
    ``ProjectEntry.update_check`` (``file``, 0, the first line, the tick's ``started_at``) and None for the other; the
    snapshot shows the same, null for the other; plain ``fleet.py status`` exits 0 and writes one ``update`` line, right
    after the served project's ``project`` line, naming its directory, line, step, exit status and ``at``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    package.module(name=STATUS_COMMAND_MODULE, names=STATUS_COMMAND_NAMES)
    without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    served = served_project(root=base / "a-served")
    unserved: Path = fx.project(root=base / "b-unavailable", checkout=False, wrapper=None)
    write_scripts(framework_root=unserved)
    two_lines = printed(text=LINE_IN_PROGRESS) + printed(text=SECOND_LINE)
    answers = {
        (served, CHECK_SCRIPT): [AVAILABLE_ANSWER],
        (served, FILE_SCRIPT): [StepAnswer(returncode=EXIT_FILED, stdout=two_lines)],
    }
    install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(served, unserved))
    observer = fx.fake_stage(name=OBSERVER_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER + 1)
    clock = fx.FakeClock()
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(kit.update, observer))
    monkeypatch.chdir(path=base)
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the shown outcome"
    expected = {served: Outcome(step=STEP_FILE, exit_status=EXIT_FILED, line=LINE_IN_PROGRESS), unserved: None}
    at = clock.stamp_at(offset=TICK_START)
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += tick_entry_problems(observer=observer, expected=expected, at=at)
    problems += snapshot_outcome_problems(label=label, snapshot=snapshot, expected=expected, at=at)
    code, out = run_status(cli=kit.cli, hooks=kit.hooks, root=root, capsys=capsys)
    if code != kit.cli.EXIT_OK:
        problems.append(f"{label}: status exited {code!a}, not {kit.cli.EXIT_OK}")
    entries = snapshot.get(FIELD_PROJECTS)
    problems += update_lines_problems(label=label, text=out, entries=entries if isinstance(entries, list) else [])
    if len([name for name, _ in plain_lines(text=out) if name == LINE_UPDATE]) != 1:
        problems.append(f"{label}: plain status wrote {plain_lines(text=out)!a}, not exactly one update line (AC-5)")
    assert not problems, LINE_FEED.join(problems)


def status_entries(*, base: Path) -> List[Dict[str, Any]]:
    """The projects of the status row's snapshot: an outcome of the check, an entry whose ``update_check`` is null,
    an entry of a keeper that wrote none, and an outcome of the file step."""

    def entry(*, name: str) -> Dict[str, Any]:
        return {FIELD_DIRECTORY: str(base / name), FIELD_STATE: STATE_OK}

    return [
        {
            **entry(name="a-off"),
            FIELD_UPDATE_CHECK: {
                FIELD_STEP: STEP_CHECK,
                FIELD_EXIT_STATUS: EXIT_OFF,
                FIELD_LINE: LINE_OFF,
                FIELD_AT: STATUS_STAMP,
            },
        },
        {**entry(name="b-unserved"), FIELD_UPDATE_CHECK: None},
        entry(name="c-older-keeper"),
        {
            **entry(name="d-filed"),
            FIELD_UPDATE_CHECK: {
                FIELD_STEP: STEP_FILE,
                FIELD_EXIT_STATUS: EXIT_FILED,
                FIELD_LINE: LINE_IN_PROGRESS,
                FIELD_AT: STATUS_STAMP,
            },
        },
    ]


def test_status_writes_an_update_line_per_outcome(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-5, plain ``fleet.py status`` alone, over a snapshot written by the row: of its four projects, the first
    holding the check's outcome 13 and the fourth the file step's outcome 0 each get one ``update`` line right after
    their ``project`` line, naming the directory, the line, the step, the exit status and ``at``; the second, whose
    ``update_check`` is null, and the third, which has none, get none. Status exits 0."""
    package = fx.load_package(monkeypatch=monkeypatch)
    cli = package.module(name=CLI_MODULE, names=CLI_NAMES)
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    package.module(name=STATUS_COMMAND_MODULE, names=STATUS_COMMAND_NAMES)
    _, hooks = keeper_hooks(package=package)
    base = tmp_path.resolve()
    root = base / HOST_ROOT_DIRNAME
    host_paths = paths.HostPaths(root=root)
    host_paths.create_directories()
    entries = status_entries(base=base)
    document = {
        FIELD_MODE: MODE_STOPPED,
        FIELD_LAST_TICK: {FIELD_STARTED_AT: STATUS_STAMP, FIELD_OUTCOME: OUTCOME_HEALTHY},
        FIELD_PROJECTS: entries,
    }
    host_paths.status.write_text(data=json.dumps(obj=document, indent=JSON_INDENT), encoding=TEXT_ENCODING)
    monkeypatch.chdir(path=base)
    code, out = run_status(cli=cli, hooks=hooks, root=root, capsys=capsys)
    problems = [] if code == cli.EXIT_OK else [f"status exited {code!a}, not {cli.EXIT_OK}"]
    problems += update_lines_problems(label="the written snapshot", text=out, entries=entries)
    assert not problems, LINE_FEED.join(problems)


# --- UB-4: what a tick writes ---------------------------------------------------------------------------------------


def test_a_tick_writes_only_fleet_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """UB-4 (#107 UB-5): two ``run_one`` ticks with the project-state stage and a ``FakeForge`` before the stage, over a
    checkout holding ``scripts/github_wrapper.py`` and both scripts: the first check exits 10 and the file step 0, the
    second check exits 0. The three steps run, both ticks are healthy, and every file added, removed or rewritten under
    ``tmp_path`` (``fx.tree_bytes`` before and after) lies under the host root's ``fleet/`` or the checkout's fleet
    state directory (``paths.project_state_dir``)."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    forge_module = package.module(name=FORGE_MODULE, names=FORGE_NAMES)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    checkout: Path = fx.project(root=base / "served", checkout=True, wrapper=GITHUB_WRAPPER)
    write_scripts(framework_root=checkout)
    current = StepAnswer(returncode=EXIT_CURRENT, stdout=printed(text=LINE_CURRENT))
    answers = {(checkout, CHECK_SCRIPT): [AVAILABLE_ANSWER, current], (checkout, FILE_SCRIPT): [FILED_ANSWER]}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(checkout,))
    clock = fx.FakeClock()
    forge = fx.fake_forge(forge=forge_module)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(project_state, kit.update), forges=(forge,))
    before = fx.tree_bytes(root=base)
    outcomes = [run_tick(keeper=keeper, clock=clock), run_tick(keeper=keeper, clock=clock)]
    after = fx.tree_bytes(root=base)
    label = "the two written ticks"
    problems = clock_problems(label=label, clock=clock)
    if outcomes != [OUTCOME_HEALTHY, OUTCOME_HEALTHY]:
        problems.append(f"{label}: the ticks answered {outcomes!a}, not healthy twice")
    expected_steps = [check_step(project=checkout), file_step(project=checkout), check_step(project=checkout)]
    problems += calls_problems(
        label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit_of(kit=kit)
    )
    state_dir = kit.paths.project_state_dir(framework_root=checkout)
    allowed = tuple(
        f"{directory.relative_to(base).as_posix()}/" for directory in (root / kit.hooklib.FLEET_DIRNAME, state_dir)
    )
    rewritten = {name for name in set(before) & set(after) if before[name] != after[name]}
    changed = sorted((set(before) ^ set(after)) | rewritten)
    outside = [name for name in changed if not name.startswith(allowed)]
    if outside:
        problems.append(f"{label}: the ticks changed {outside!a} under {str(base)!a}, outside {list(allowed)!a} (UB-4)")
    assert not problems, LINE_FEED.join(problems)


def stage_write_problems(
    *, label: str, before: TreeReading, after: TreeReading, base: Path, directories: Sequence[Path]
) -> List[str]:
    """Each reading was taken once; the one `before` the stage holds a file under each of `directories`, so it shows
    them; and the one `after` it is the same, file for file and byte for byte (UB-4)."""
    if len(before.readings) != 1 or len(after.readings) != 1:
        return [f"{label}: the tree was read {len(before.readings)} and {len(after.readings)} times, not once each"]
    first, last = before.readings[0], after.readings[0]
    problems: List[str] = []
    for directory in directories:
        prefix = f"{directory.relative_to(base).as_posix()}/"
        if not any(name.startswith(prefix) for name in first):
            problems.append(f"{label}: the reading before the stage holds no file under {prefix!a}: {sorted(first)!a}")
    rewritten = {name for name in set(first) & set(last) if first[name] != last[name]}
    changed = sorted((set(first) ^ set(last)) | rewritten)
    if changed:
        problems.append(f"{label}: the stage changed {changed!a} under {str(base)!a}; it writes no file (UB-4)")
    return problems


def test_the_stage_writes_no_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """UB-4: one ``run_one`` tick of the project-state stage with a ``FakeForge``, an observe stage ordered right before
    the stage, the stage, and an observe stage ordered right after it, over a checkout holding
    ``scripts/github_wrapper.py`` and both scripts, its check exiting 10 and its file step 0. Each observe stage reads
    every file under ``tmp_path`` (``fx.tree_bytes``), and the first reading holds files under the host root's
    ``fleet/`` and the checkout's fleet state directory (``paths.project_state_dir``). Both steps run, the tick is
    healthy, and the two readings are the same: the stage alone added, removed or rewrote no file anywhere, under
    those two directories included."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    forge_module = package.module(name=FORGE_MODULE, names=FORGE_NAMES)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    checkout: Path = fx.project(root=base / "served", checkout=True, wrapper=GITHUB_WRAPPER)
    write_scripts(framework_root=checkout)
    answers = {(checkout, CHECK_SCRIPT): [AVAILABLE_ANSWER], (checkout, FILE_SCRIPT): [FILED_ANSWER]}
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(checkout,))
    before, after = TreeReading(root=base), TreeReading(root=base)
    reader_before = fx.fake_stage(
        name=READ_BEFORE_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER - 1, run=before.run
    )
    reader_after = fx.fake_stage(
        name=READ_AFTER_STAGE, stage_class=CLASS_OBSERVE, order=kit.update.ORDER + 1, run=after.run
    )
    clock = fx.FakeClock()
    forge = fx.fake_forge(forge=forge_module)
    stages = (project_state, reader_before, kit.update, reader_after)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=stages, forges=(forge,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the stage's own writes"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    expected_steps = [check_step(project=checkout), file_step(project=checkout)]
    problems += calls_problems(
        label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit_of(kit=kit)
    )
    directories = (root / kit.hooklib.FLEET_DIRNAME, kit.paths.project_state_dir(framework_root=checkout))
    problems += stage_write_problems(label=label, before=before, after=after, base=base, directories=directories)
    assert not problems, LINE_FEED.join(problems)


def test_the_stage_makes_no_write_while_it_runs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """UB-4 ("the stage writes no file"): one ``run_one`` tick of the project-state stage with a ``FakeForge``, then the
    stage, over two checkouts holding ``scripts/github_wrapper.py`` and both scripts: the first's check exits 10 and its
    file step 0, the second's check exits 1 printing nothing (the WARNING path). A ``WriteSpy`` (``spy_on_writes``)
    records every call that opens a file to write, append, create or update it, or creates, removes or renames a file
    or a directory, anywhere and in any thread, armed only while each stage's own ``run`` runs. It records writes in
    the project-state stage's run, which writes each checkout's issue cache and event log, so the spy sees writes made
    through those calls; it records none in the stage's run: not one that is undone before the run ends, nor one outside
    ``tmp_path``. The three steps run, the stage ``ran`` and the tick is healthy."""
    package = fx.load_package(monkeypatch=monkeypatch)
    kit = update_kit(package=package)
    project_state = package.module(name=PROJECT_STATE_MODULE, names=PROJECT_STATE_NAMES)
    forge_module = package.module(name=FORGE_MODULE, names=FORGE_NAMES)
    marker = without_marker(monkeypatch=monkeypatch)
    base = tmp_path.resolve()
    filed: Path = fx.project(root=base / "a-filed", checkout=True, wrapper=GITHUB_WRAPPER)
    failing: Path = fx.project(root=base / "b-failing", checkout=True, wrapper=GITHUB_WRAPPER)
    for checkout in (filed, failing):
        write_scripts(framework_root=checkout)
    answers = {
        (filed, CHECK_SCRIPT): [AVAILABLE_ANSWER],
        (filed, FILE_SCRIPT): [FILED_ANSWER],
        (failing, CHECK_SCRIPT): [StepAnswer(returncode=EXIT_ERROR, stderr=CHECK_ERROR_STDERR)],
    }
    double = install_double(monkeypatch=monkeypatch, double=RunDouble(answers=answers))
    root = base / HOST_ROOT_DIRNAME
    register_projects(kit=kit, root=root, projects=(filed, failing))
    spy = spy_on_writes(monkeypatch=monkeypatch)
    for module in (project_state, kit.update):
        watch_stage(monkeypatch=monkeypatch, module=module, spy=spy)
    clock = fx.FakeClock()
    forge = fx.fake_forge(forge=forge_module)
    keeper = build_keeper(kit=kit, root=root, clock=clock, stages=(project_state, kit.update), forges=(forge,))
    outcome = run_tick(keeper=keeper, clock=clock)
    snapshot = read_snapshot(kit=kit, root=root)
    label = "the writes while the stage runs"
    problems = clock_problems(label=label, clock=clock) + healthy_problems(
        label=label, outcome=outcome, snapshot=snapshot
    )
    problems += stage_result_problems(label=label, snapshot=snapshot, result=RESULT_RAN)
    expected_steps = [check_step(project=filed), file_step(project=filed), check_step(project=failing)]
    problems += calls_problems(
        label=label, calls=double.calls, expected=expected_steps, marker=marker, limit=limit_of(kit=kit)
    )
    if not spy.writes_of(stage=project_state.STAGE):
        problems.append(f"{label}: the spy recorded no write in the project-state stage's run, which writes the caches")
    own = spy.writes_of(stage=kit.update.STAGE)
    if own:
        problems.append(f"{label}: while the stage ran it made the writes {own!a}; it writes no file (UB-4)")
    assert not problems, LINE_FEED.join(problems)
