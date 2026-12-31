"""Unit tests of the keeper core (issue #107). Wave 1, ``tasks.md`` task 1.1: AC-1.3, AC-2.1, AC-2.3, AC-3.1, AC-3.3,
AC-5.2, AC-5.3, AC-5.5, UB-5; design D2, D3, D4, D7, D9, D11 and § Correctness Properties P-2.1, P-2.3, P-3.1/3.3,
P-5.2 and P-5.3.

Loading (``tasks.md`` § Every wave): ``fleet_keeper_fixtures.py`` is loaded by path at import, as
``test_framework_installer_lock.py`` ``_load_fixtures`` loads its fixtures, and each row loads the keeper with
``fx.load_package(monkeypatch=...)`` in its own body, a Hypothesis row inside its ``pytest.MonkeyPatch.context()`` and
never in a ``@given`` function. Until ``fleet_keeper/__init__.py`` exists under ``src/payload/scripts`` every row fails
on that assertion; each module a row reads is then asserted by ``Package.module``, with each name it reads. Every host
root and copy root lies under ``tmp_path``, and no row starts a process.

What the rows read (design § Components; the interface tasks 1.2 to 1.5 build):

* ``errors``: ``KeeperError`` and its subclass ``HooksImportError``.
* ``installed_hooks``: ``HOOKS_CANDIDATES``, the copy-relative hooks directories in the order D3 tries them;
  ``load(*, scripts_dir)``, an ``InstalledHooks`` whose ``directory`` is the hooks directory it chose and whose
  ``hooklib`` and ``supervisor`` are the modules it imported from there; a refusal is a ``HooksImportError`` whose
  message names the directory, or every candidate when none holds both files.
* ``discovery``: ``discover(*, package, check)``, ``package`` the dotted name of the package. ``check(module)`` raises
  on a contract miss and otherwise answers the keys the module claims, a tuple of strings (D2's keys: ``COMMAND``,
  ``STAGE``, ``ADAPTER.NAME``, ``FORGE`` and ``WRAPPER``, ``CLIENT``). ``Discovered.modules`` is the sequence of the
  modules kept, in name order; ``Discovered.failures`` the sequence of ``DiscoveryFailure``, each with ``package``
  (the name given), ``module`` (its name, bare or dotted) and ``reason``.
* ``schedule``: ``TICK_INTERVAL_SECONDS`` (60, AC-2.1) and ``FORGE_PASS_INTERVAL_SECONDS`` (300, AC-2.3);
  ``next_tick(*, now, last_tick_started, last_forge_pass_started, exit_pending)``, both starts None before the first
  tick, answers a ``TickDecision`` with ``due``, ``forge_pass`` and ``wait_seconds``, the rest of the interval when the
  tick is not due.
* ``safe_mode``: ``SafeMode(*, enter_after, leave_after)`` with ``active``, ``failing_streak`` and ``healthy_streak``;
  ``record(*, healthy)`` changes what the cell of D9's table names and nothing else.
* ``interpreter``: ``TEST_MARKER_OPTION`` and ``marker_options()``.
* ``paths``: ``HostPaths(root=...)`` with the paths ``heartbeat``, ``lock``, ``status`` and ``config``, the methods
  ``condition_file(name=...)`` and ``project_record(directory=...)``, and ``create_directories()``, D4's creation of
  each missing host directory; ``project_state_dir(*, framework_root)``, D10 step 1's directory.

Rows:

* ``test_hooks_load_from_the_first_complete_candidate`` (P-5.2 in process, AC-5.2, D3).
* ``test_hooks_candidates_are_the_hosts_hooks_dirs`` (P-5.2, D3).
* ``test_discovery_imports_in_name_order_and_reports_failures`` (P-5.3, AC-5.3, D2).
* ``test_next_tick_follows_the_table`` (Hypothesis over timelines, P-2.1, P-2.3; AC-2.1, AC-2.3; D7).
* ``test_safe_mode_agrees_with_a_reference_model`` (Hypothesis, P-3.1/3.3; AC-3.1, AC-3.3; D9).
* ``test_marker_option_is_the_wrappers`` (AC-5.5, D11).
* ``test_host_paths_follow_hooklib`` (AC-1.3, UB-5, D4, D10 step 1).

Run: ``python scripts/run_tests.py src/payload/test/test_fleet_keeper.py``.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path, PurePath
from types import ModuleType
from typing import Any, Collection, Dict, List, Mapping, Optional, Sequence, Tuple, Type

import hypothesis
import pytest
from hypothesis import strategies as st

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
ATTRIBUTE_FILE = "__file__"
ATTRIBUTE_NAME = "__name__"
LINE_FEED = "\n"

# --- The keeper's modules and names (design § Components) -----------------------------------------------------------
ERRORS_MODULE = "errors"
NAME_KEEPER_ERROR = "KeeperError"
NAME_HOOKS_IMPORT_ERROR = "HooksImportError"
ERROR_NAMES = (NAME_KEEPER_ERROR, NAME_HOOKS_IMPORT_ERROR)

INSTALLED_HOOKS_MODULE = "installed_hooks"
NAME_HOOKS_CANDIDATES = "HOOKS_CANDIDATES"
INSTALLED_HOOKS_NAMES = (NAME_HOOKS_CANDIDATES, "InstalledHooks", "load")
FIELD_DIRECTORY = "directory"
FIELD_HOOKLIB = "hooklib"
FIELD_SUPERVISOR = "supervisor"
INSTALLED_HOOKS_FIELDS = (FIELD_DIRECTORY, FIELD_HOOKLIB, FIELD_SUPERVISOR)
#: Each module `InstalledHooks` carries, by its field, and the module name it must have.
INSTALLED_HOOKS_MODULES: Tuple[Tuple[str, str], ...] = ((FIELD_HOOKLIB, fx.HOOKLIB), (FIELD_SUPERVISOR, fx.SUPERVISOR))

DISCOVERY_MODULE = "discovery"
DISCOVERY_NAMES = ("discover", "Discovered", "DiscoveryFailure")
DISCOVERED_FIELDS = ("modules", "failures")
FAILURE_FIELDS = ("package", "module", "reason")
DUPLICATE_REASON = "duplicate"

SCHEDULE_MODULE = "schedule"
NAME_TICK_INTERVAL = "TICK_INTERVAL_SECONDS"
NAME_FORGE_PASS_INTERVAL = "FORGE_PASS_INTERVAL_SECONDS"
SCHEDULE_NAMES = (NAME_TICK_INTERVAL, NAME_FORGE_PASS_INTERVAL, "TickDecision", "next_tick")
DECISION_FIELDS = ("due", "forge_pass", "wait_seconds")

SAFE_MODE_MODULE = "safe_mode"
SAFE_MODE_NAMES = ("SafeMode",)
SAFE_MODE_FIELDS = ("active", "failing_streak", "healthy_streak")

INTERPRETER_MODULE = "interpreter"
NAME_TEST_MARKER_OPTION = "TEST_MARKER_OPTION"
INTERPRETER_NAMES = (NAME_TEST_MARKER_OPTION, "marker_options")

PATHS_MODULE = "paths"
PATHS_NAMES = ("HostPaths", "project_state_dir")
HOST_PATHS_MEMBERS = (
    "heartbeat",
    "lock",
    "status",
    "config",
    "condition_file",
    "project_record",
    "create_directories",
)

# --- hooklib's names the rows compare with (src/hooks/hooklib.py) ---------------------------------------------------
HOOKLIB_HOST_NAMES = ("CLAUDE", "KIRO")
HOOKLIB_PATH_NAMES = ("fleet_heartbeat_path", "FLEET_DIRNAME", "FLEET_HOST_DIRNAME", "agent_state_dir")

# --- Design D3: the copies of the loading row -----------------------------------------------------------------------
#: Each copy that loads: its hooks directories with their files, and the directory the hooks must load from.
LOADING_CASES: Mapping[str, Tuple[Mapping[str, Tuple[str, ...]], str]] = {
    "claude-hooks-lack-supervisor": (
        {fx.CLAUDE_HOOKS: (fx.HOOKLIB_FILE,), fx.KIRO_HOOKS: fx.COMPLETE_HOOKS},
        fx.KIRO_HOOKS,
    ),
    "claude-hooks-lack-hooklib": (
        {fx.CLAUDE_HOOKS: (fx.SUPERVISOR_FILE,), fx.KIRO_HOOKS: fx.COMPLETE_HOOKS},
        fx.KIRO_HOOKS,
    ),
    "both-complete": (
        {fx.CLAUDE_HOOKS: fx.COMPLETE_HOOKS, fx.KIRO_HOOKS: fx.COMPLETE_HOOKS},
        fx.CLAUDE_HOOKS,
    ),
}
PRODUCT_CASE = "product-layout"
#: Each copy that is refused: its hooks directories with their files, and the directories the refusal must name.
REFUSAL_CASES: Mapping[str, Tuple[Mapping[str, Tuple[str, ...]], Tuple[str, ...]]] = {
    "none-complete": ({fx.CLAUDE_HOOKS: (fx.HOOKLIB_FILE,)}, (fx.CLAUDE_HOOKS, fx.KIRO_HOOKS)),
    "foreign-hooklib": ({fx.CLAUDE_HOOKS: (fx.FOREIGN_HOOKLIB, fx.SUPERVISOR_FILE)}, (fx.CLAUDE_HOOKS,)),
}

# --- Design D2: the discovery row's throwaway package ---------------------------------------------------------------
PROBE_PACKAGE = "keeper_discovery_probe"
PROBE_ROOT_DIRNAME = "probe-root"
PROBE_KEY = "KEY"
PROBE_RECORD = "IMPORTED"
PROBE_INIT = (
    '"""The discovery row\'s throwaway package: each module appends its name on import."""\n\n'
    f"{PROBE_RECORD}: list = []\n"
)
PROBE_RECORDING = f"from {PROBE_PACKAGE} import {PROBE_RECORD}\n\n{PROBE_RECORD}.append(__name__)\n"
MODULE_FIRST = "a_first"
MODULE_IMPORT_ERROR = "b_import_error"
MODULE_CHECK_ERROR = "c_check_error"
MODULE_DUPLICATE = "d_duplicate"
MODULE_LAST = "e_last"
MODULE_PRIVATE = "_private"
MODULE_LATER = "f_later"
KEY_ALPHA = "alpha"
KEY_EPSILON = "epsilon"
KEY_PRIVATE = "private"
KEY_PHI = "phi"
IMPORT_ERROR_TYPE = "RuntimeError"
IMPORT_ERROR_MESSAGE = "b_import_error cannot be imported"
CONTRACT_MISS = "{module} claims no {key}"
MODULE_SEPARATOR = "."


def probe_source(*, key: Optional[str] = None, raises: str = "") -> str:
    """A module of the probe package: it records its import, then claims `key` or raises `raises` (a RuntimeError)."""
    lines = [PROBE_RECORDING]
    if key is not None:
        lines.append(f"{PROBE_KEY} = {key!r}\n")
    if raises:
        lines.append(f"raise {IMPORT_ERROR_TYPE}({raises!r})\n")
    return "".join(lines)


def probe_name(*, module: str) -> str:
    """The dotted name of the probe package's module `module`."""
    return f"{PROBE_PACKAGE}{MODULE_SEPARATOR}{module}"


PROBE_MODULES: Mapping[str, str] = {
    fx.INIT_MODULE: PROBE_INIT,
    MODULE_FIRST: probe_source(key=KEY_ALPHA),
    MODULE_IMPORT_ERROR: probe_source(raises=IMPORT_ERROR_MESSAGE),
    MODULE_CHECK_ERROR: probe_source(),
    MODULE_DUPLICATE: probe_source(key=KEY_ALPHA),
    MODULE_LAST: probe_source(key=KEY_EPSILON),
    MODULE_PRIVATE: probe_source(key=KEY_PRIVATE),
}
#: Each module discovery must report, in name order, with the texts its reason must hold.
EXPECTED_FAILURES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (MODULE_IMPORT_ERROR, (IMPORT_ERROR_TYPE, IMPORT_ERROR_MESSAGE)),
    (
        MODULE_CHECK_ERROR,
        ("ContractMissError", CONTRACT_MISS.format(module=probe_name(module=MODULE_CHECK_ERROR), key=PROBE_KEY)),
    ),
    (MODULE_DUPLICATE, (DUPLICATE_REASON,)),
)

# --- Design D7: the cadence (AC-2.1 "every minute", AC-2.3 "five minutes or more") ---------------------------------
TICK_INTERVAL = 60
FORGE_PASS_INTERVAL = 300
START_SECONDS = 1000
BOUNDARY_ADVANCES = (0, 1, 59, 60, 61, 240, 299, 300, 301)
#: A leg exit is pending at one step in four, so runs of interval ticks reach the forge-pass interval.
EXIT_WEIGHTS = (False, False, False, True)
MAX_STEPS = 40
WAIT_TOLERANCE = 1e-9
PROPERTY_EXAMPLES = 300
EVERY_MINUTE: List[Tuple[int, bool]] = [(0, False)] + [(TICK_INTERVAL, False)] * 6
EXIT_DURING_INTERVAL: List[Tuple[int, bool]] = [(0, False), (30, True), (30, False), (30, False)]
JUST_SHORT: List[Tuple[int, bool]] = [(0, False), (59, False), (1, False), (239, False), (1, False), (60, False)]

# --- Design D9: safe mode -------------------------------------------------------------------------------------------
MAX_THRESHOLD = 6
MAX_TICKS = 60
FAILING = False
HEALTHY = True

# --- Design D11: the wrappers' test marker --------------------------------------------------------------------------
WRAPPER_FAMILIES = ("github_api", "gitlab_api")
COMMANDS_DIRNAME = "commands"
COMMON_FILENAME = "_common.py"
WRAPPER_COMMON_FILES: Tuple[Path, ...] = tuple(
    fx.SCRIPTS_DIR / family / COMMANDS_DIRNAME / COMMON_FILENAME for family in WRAPPER_FAMILIES
)
INTERPRETER_OPTION_FLAG = "-X"
ATTRIBUTE_XOPTIONS = "_xoptions"
#: An interpreter option other than the marker, held in `sys._xoptions` in both cases of the marker row.
OTHER_XOPTION = "utf8"

# --- Design D4: the host paths --------------------------------------------------------------------------------------
HOST_ROOT_DIRNAME = "host-root"
MISSING_ROOT_DIRNAME = "missing-host-root"
PARTIAL_ROOT_DIRNAME = "partial-host-root"
PROJECT_DIRNAME = "project"
LOCK_FILENAME = "keeper.lock"
STATUS_FILENAME = "status.json"
CONFIG_FILENAME = "config.json"
PROJECTS_DIRNAME = "projects"
RECORD_SUFFIX = ".json"
CONDITION_NAMES = ("STOP", "DRAIN", "PAUSE")
#: D10 step 1: the fleet state directory under the agent-state directory.
PROJECT_STATE_DIRNAME = "fleet"
DIRECTORY_MODE = 0o700
DEFAULT_MKDIR_MODE = 0o777
ATTRIBUTE_MKDIR = "mkdir"
CASE_MISSING_ROOT = "missing root"
CASE_SECOND_RUN = "second run"
CASE_PARTIAL = "partial root"


# --- Shared helpers -------------------------------------------------------------------------------------------------


def path_spellings(*, path: Path) -> Tuple[str, ...]:
    """The ways a message may name `path`: as given and resolved, each in the native and the POSIX spelling."""
    resolved = path.resolve()
    return tuple(dict.fromkeys((str(path), path.as_posix(), str(resolved), resolved.as_posix())))


def names_path(*, text: str, path: Path) -> bool:
    """`text` names `path` in one of its spellings."""
    return any(spelling in text for spelling in path_spellings(path=path))


def missing_members(*, value: Any, names: Sequence[str]) -> List[str]:
    """The names of `names` that `value` has no attribute for."""
    return [name for name in names if not hasattr(value, name)]


# --- Design D3: loading the hooks -----------------------------------------------------------------------------------


def load_hooks(*, installed_hooks: ModuleType, scripts_dir: Path) -> Any:
    """``installed_hooks.load(scripts_dir=...)`` as ``fleet.py`` runs it (design D1): the copy's ``scripts`` first on
    ``sys.path``, no ``hooklib`` or ``supervisor`` in ``sys.modules``; both restored afterwards (P-5.2)."""
    with pytest.MonkeyPatch.context() as patch:
        fx.set_aside_modules(monkeypatch=patch, names=fx.HOOKS_MODULES)
        patch.syspath_prepend(path=str(scripts_dir))
        return installed_hooks.load(scripts_dir=scripts_dir)


def hooks_refusal(*, installed_hooks: ModuleType, refusal: Type[BaseException], scripts_dir: Path) -> str:
    """The message of the `refusal` that ``installed_hooks.load`` raises for `scripts_dir`, run as `load_hooks` runs
    it; a load that answers fails the test."""
    with pytest.MonkeyPatch.context() as patch:
        fx.set_aside_modules(monkeypatch=patch, names=fx.HOOKS_MODULES)
        patch.syspath_prepend(path=str(scripts_dir))
        with pytest.raises(expected_exception=refusal) as raised:
            installed_hooks.load(scripts_dir=scripts_dir)
    return str(raised.value)


def hooks_problems(*, case: str, hooks: Any, expected: Path) -> List[str]:
    """How `hooks`, an answer of ``load``, differs from hooks loaded from `expected` (D3: its ``directory``, and each
    module's name and ``__file__`` in that directory)."""
    missing = missing_members(value=hooks, names=INSTALLED_HOOKS_FIELDS)
    if missing:
        return [f"{case}: the InstalledHooks {hooks!r} has no {missing} (design D3)"]
    problems: List[str] = []
    if Path(hooks.directory).resolve() != expected.resolve():
        problems.append(f"{case}: the hooks loaded from {hooks.directory}, not from {expected}")
    for field, module_name in INSTALLED_HOOKS_MODULES:
        module = getattr(hooks, field)
        name = getattr(module, ATTRIBUTE_NAME, None)
        location = Path(str(getattr(module, ATTRIBUTE_FILE, ""))).resolve()
        if name != module_name or location.parent != expected.resolve():
            problems.append(f"{case}: {field} is {name} from {location}, not {module_name} from {expected}")
    return problems


def test_hooks_load_from_the_first_complete_candidate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.2 in process (AC-5.2, design D3). Each case loads with no ``hooklib`` or ``supervisor`` in ``sys.modules``
    and restores both afterwards. A copy whose ``.claude/hooks`` lacks ``supervisor.py``, and once more one whose
    ``.claude/hooks`` lacks ``hooklib.py``, beside a complete ``.kiro/hooks-bin`` loads from ``.kiro/hooks-bin``; with
    both complete it loads from ``.claude/hooks``; ``src/payload/scripts``, the product layout, loads ``src/hooks``.
    Each answer's ``directory`` is that directory, and its ``hooklib`` and ``supervisor`` are imported from it. A copy
    whose lone ``.claude/hooks`` lacks ``supervisor.py`` raises ``HooksImportError`` naming both candidates; a
    ``.claude/hooks`` holding ``supervisor.py`` and a ``hooklib.py`` that is not this checkout's raises it naming that
    directory."""
    package = fx.load_package(monkeypatch=monkeypatch)
    errors = package.module(name=ERRORS_MODULE, names=ERROR_NAMES)
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=INSTALLED_HOOKS_NAMES)
    assert issubclass(errors.HooksImportError, errors.KeeperError), "HooksImportError is no KeeperError (§ Components)"
    problems: List[str] = []
    for case, (directories, chosen) in LOADING_CASES.items():
        root = fx.hooks_copy(root=tmp_path / case, directories=directories)
        hooks = load_hooks(installed_hooks=installed_hooks, scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME)
        problems += hooks_problems(case=case, hooks=hooks, expected=root / chosen)
    product = load_hooks(installed_hooks=installed_hooks, scripts_dir=fx.SCRIPTS_DIR)
    problems += hooks_problems(case=PRODUCT_CASE, hooks=product, expected=fx.HOOKS_DIR)
    for case, (directories, named) in REFUSAL_CASES.items():
        root = fx.hooks_copy(root=tmp_path / case, directories=directories)
        message = hooks_refusal(
            installed_hooks=installed_hooks,
            refusal=errors.HooksImportError,
            scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME,
        )
        unnamed = [relative for relative in named if not names_path(text=message, path=root / relative)]
        if unnamed:
            problems.append(f"{case}: the refusal {message!r} does not name {unnamed} under {root}")
    assert not problems, LINE_FEED.join(problems)


def test_hooks_candidates_are_the_hosts_hooks_dirs(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-5.2 (design D3): ``HOOKS_CANDIDATES``, repeated as constants because ``hooklib`` is not importable before
    ``load``, are ``hooklib.CLAUDE.hooks_dir`` and then ``hooklib.KIRO.hooks_dir``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    installed_hooks = package.module(name=INSTALLED_HOOKS_MODULE, names=(NAME_HOOKS_CANDIDATES,))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=HOOKLIB_HOST_NAMES)
    candidates = [PurePath(candidate).as_posix() for candidate in installed_hooks.HOOKS_CANDIDATES]
    hosts = [hooklib.CLAUDE.hooks_dir, hooklib.KIRO.hooks_dir]
    assert candidates == hosts, f"HOOKS_CANDIDATES are {candidates}, not the hosts' hooks directories {hosts}"


# --- Design D2: discovery -------------------------------------------------------------------------------------------


class ProbeError(Exception):
    """The base of the discovery row's own exceptions."""

    def __init__(self, message: str, details: Optional[Dict[str, str]] = None) -> None:
        super().__init__(message)
        self.details = details


class ContractMissError(ProbeError):
    """The probe check's refusal of a module that claims no key."""


class ProbeCheck:
    """The `check` the discovery row hands ``discover``: it records each module it is called on, refuses a module
    without ``KEY`` and answers the one key a module claims."""

    def __init__(self) -> None:
        self.checked: List[str] = []

    def __call__(self, module: ModuleType) -> Tuple[str, ...]:
        self.checked.append(module.__name__)
        key = getattr(module, PROBE_KEY, None)
        if not isinstance(key, str):
            raise ContractMissError(message=CONTRACT_MISS.format(module=module.__name__, key=PROBE_KEY))
        return (key,)


def bare_name(*, module: object) -> str:
    """The last part of a module's name, given bare or dotted."""
    return str(module).rpartition(MODULE_SEPARATOR)[2]


def failure_problems(*, label: str, failures: Sequence[Any]) -> List[str]:
    """How `failures` differ from ``EXPECTED_FAILURES``: the failing modules in name order, each of the probe package,
    with each text its reason must hold."""
    incomplete = [failure for failure in failures if missing_members(value=failure, names=FAILURE_FIELDS)]
    if incomplete:
        return [f"{label}: the failures {incomplete} lack one of {FAILURE_FIELDS} (design D2)"]
    shown = [(bare_name(module=failure.module), failure.package, str(failure.reason)) for failure in failures]
    if [module for module, _, _ in shown] != [module for module, _ in EXPECTED_FAILURES]:
        return [f"{label}: the failures are {shown}, not of {[module for module, _ in EXPECTED_FAILURES]} in order"]
    problems: List[str] = []
    for (module, package, reason), (_, texts) in zip(shown, EXPECTED_FAILURES):
        absent = [text for text in texts if text not in reason]
        if package != PROBE_PACKAGE or absent:
            problems.append(f"{label}: {module} fails in {package!r} with {reason!r}, which lacks {absent}")
    return problems


def discovered_problems(*, label: str, discovered: Any, kept: Sequence[str]) -> List[str]:
    """How `discovered` differs from one that keeps the probe modules `kept`, in name order, and reports
    ``EXPECTED_FAILURES``."""
    missing = missing_members(value=discovered, names=DISCOVERED_FIELDS)
    if missing:
        return [f"{label}: the Discovered {discovered!r} has no {missing} (design D2)"]
    modules = [module.__name__ if isinstance(module, ModuleType) else repr(module) for module in discovered.modules]
    expected = [probe_name(module=module) for module in kept]
    problems = [] if modules == expected else [f"{label}: discovery kept {modules}, not {expected}"]
    return problems + failure_problems(label=label, failures=list(discovered.failures))


def test_discovery_imports_in_name_order_and_reports_failures(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.3 (AC-5.3, design D2), over a throwaway package whose modules record their import. ``discover`` imports the
    modules not starting with ``_`` in name order and never imports ``_private``; a module whose import raises, one
    the check refuses and one claiming the key an earlier module holds are each a ``DiscoveryFailure`` (the type and
    message of the exception; ``duplicate``) and are not kept; the check sees every imported module in name order. A
    module written after the first ``discover`` is kept by the next."""
    package = fx.load_package(monkeypatch=monkeypatch)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    root = tmp_path / PROBE_ROOT_DIRNAME
    directory = fx.throwaway_package(root=root, name=PROBE_PACKAGE, modules=PROBE_MODULES)
    package.restore_on_undo(name=PROBE_PACKAGE)
    monkeypatch.syspath_prepend(path=str(root))
    check = ProbeCheck()
    first = discovery.discover(package=PROBE_PACKAGE, check=check)
    problems = discovered_problems(label="first discover", discovered=first, kept=(MODULE_FIRST, MODULE_LAST))
    imported = list(getattr(sys.modules.get(PROBE_PACKAGE), PROBE_RECORD, ()))
    in_order = [MODULE_FIRST, MODULE_IMPORT_ERROR, MODULE_CHECK_ERROR, MODULE_DUPLICATE, MODULE_LAST]
    if imported != [probe_name(module=module) for module in in_order]:
        problems.append(f"discovery imported {imported}, not {in_order} in that order")
    checked = [MODULE_FIRST, MODULE_CHECK_ERROR, MODULE_DUPLICATE, MODULE_LAST]
    if check.checked != [probe_name(module=module) for module in checked]:
        problems.append(f"the check saw {check.checked}, not {checked} in that order")
    if probe_name(module=MODULE_PRIVATE) in sys.modules:
        problems.append(f"discovery imported {probe_name(module=MODULE_PRIVATE)}, a private module")
    fx.write_module(directory=directory, module=MODULE_LATER, source=probe_source(key=KEY_PHI))
    second = discovery.discover(package=PROBE_PACKAGE, check=ProbeCheck())
    kept = (MODULE_FIRST, MODULE_LAST, MODULE_LATER)
    problems += discovered_problems(label="second discover", discovered=second, kept=kept)
    assert not problems, LINE_FEED.join(problems)


# --- Design D7: the cadence -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TableDecision:
    """What the table of design D7 answers: due, a forge pass, and when not due the seconds left of the interval."""

    due: bool
    forge_pass: bool
    wait_seconds: Optional[float]


@dataclass(frozen=True)
class Timeline:
    """The loop's state ``next_tick`` reads: the start of the last tick and of the last forge pass, None before."""

    last_tick_started: Optional[float] = None
    last_forge_pass_started: Optional[float] = None

    def after(self, *, now: float, decision: TableDecision) -> Timeline:
        """The state after `decision` at `now`: a due tick starts then, a forge pass too when it is one."""
        if not decision.due:
            return self
        forge_pass_started = now if decision.forge_pass else self.last_forge_pass_started
        return Timeline(last_tick_started=now, last_forge_pass_started=forge_pass_started)


def table_decision(*, now: float, timeline: Timeline, exit_pending: bool) -> TableDecision:
    """Design D7's table: no tick yet or an exit pending, a forge pass at once; an interval since the last tick, due,
    and a forge pass when the forge-pass interval has passed since the last one; otherwise the rest of the interval."""
    last_tick = timeline.last_tick_started
    if last_tick is None or exit_pending:
        return TableDecision(due=True, forge_pass=True, wait_seconds=None)
    if now - last_tick >= TICK_INTERVAL:
        last_forge_pass = timeline.last_forge_pass_started
        forge_pass = last_forge_pass is None or now - last_forge_pass >= FORGE_PASS_INTERVAL
        return TableDecision(due=True, forge_pass=forge_pass, wait_seconds=None)
    return TableDecision(due=False, forge_pass=False, wait_seconds=TICK_INTERVAL - (now - last_tick))


def ask_next_tick(*, schedule: ModuleType, now: float, timeline: Timeline, exit_pending: bool) -> Any:
    """``schedule.next_tick`` at `now` for `timeline`."""
    return schedule.next_tick(
        now=now,
        last_tick_started=timeline.last_tick_started,
        last_forge_pass_started=timeline.last_forge_pass_started,
        exit_pending=exit_pending,
    )


def decision_problems(*, answer: Any, expected: TableDecision, step: str) -> List[str]:
    """How the ``TickDecision`` `answer` differs from the table: ``due``; ``forge_pass`` of a due tick; ``wait_seconds``
    of a tick not due."""
    missing = missing_members(value=answer, names=DECISION_FIELDS)
    if missing:
        return [f"{step}: the TickDecision {answer!r} has no {missing}"]
    if answer.due != expected.due:
        return [f"{step}: due is {answer.due}, the table says {expected.due}"]
    if expected.due and answer.forge_pass != expected.forge_pass:
        return [f"{step}: forge_pass is {answer.forge_pass}, the table says {expected.forge_pass}"]
    if expected.wait_seconds is not None and abs(answer.wait_seconds - expected.wait_seconds) > WAIT_TOLERANCE:
        return [f"{step}: wait_seconds is {answer.wait_seconds}, the rest of the interval is {expected.wait_seconds}"]
    return []


def timeline_problems(*, schedule: ModuleType, steps: Sequence[Tuple[int, bool]]) -> List[str]:
    """Walk `steps` (seconds to advance, an exit pending): each answer of ``next_tick`` is the table's, a tick not due
    is due once its wait has passed (one interval after the last start), and a due tick starts at once. The first
    difference ends the walk."""
    timeline = Timeline()
    now = float(START_SECONDS)
    for index, (advance, exit_pending) in enumerate(steps):
        now += advance
        expected = table_decision(now=now, timeline=timeline, exit_pending=exit_pending)
        answer = ask_next_tick(schedule=schedule, now=now, timeline=timeline, exit_pending=exit_pending)
        step = f"step {index} at {now} after {timeline}, exit pending {exit_pending}"
        problems = decision_problems(answer=answer, expected=expected, step=step)
        if not problems and expected.wait_seconds is not None:
            later = now + expected.wait_seconds
            waited = ask_next_tick(schedule=schedule, now=later, timeline=timeline, exit_pending=False)
            problems = decision_problems(
                answer=waited,
                expected=table_decision(now=later, timeline=timeline, exit_pending=False),
                step=f"{step}, asked again at {later}",
            )
        if problems:
            return problems
        timeline = timeline.after(now=now, decision=expected)
    return []


def timelines() -> st.SearchStrategy[List[Tuple[int, bool]]]:
    """Timelines of the loop: each step advances some seconds, often to an interval's edge, and may bring an exit."""
    advances = st.one_of(
        st.sampled_from(elements=BOUNDARY_ADVANCES),
        st.integers(min_value=0, max_value=2 * FORGE_PASS_INTERVAL),
    )
    step = st.tuples(advances, st.sampled_from(elements=EXIT_WEIGHTS))
    return st.lists(elements=step, min_size=1, max_size=MAX_STEPS)


def test_next_tick_follows_the_table() -> None:
    """P-2.1 and P-2.3 (AC-2.1, AC-2.3, design D7), Hypothesis over timelines: ``TICK_INTERVAL_SECONDS`` is a minute
    and ``FORGE_PASS_INTERVAL_SECONDS`` five; at every step ``next_tick`` answers the table, so the first tick and a
    tick with an exit pending are forge passes, an interval tick is one only when the forge-pass interval has passed
    since the last, and a tick is not due before an interval has passed since the last start; a tick that is not due
    waits the rest of the interval, and is due when that wait has passed."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        schedule = package.module(name=SCHEDULE_MODULE, names=SCHEDULE_NAMES)
        intervals = (schedule.TICK_INTERVAL_SECONDS, schedule.FORGE_PASS_INTERVAL_SECONDS)
        assert intervals == (TICK_INTERVAL, FORGE_PASS_INTERVAL), (
            f"the intervals are {intervals}, not a minute and five minutes (AC-2.1, AC-2.3)"
        )

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(steps=timelines())
        @hypothesis.example(steps=EVERY_MINUTE)
        @hypothesis.example(steps=EXIT_DURING_INTERVAL)
        @hypothesis.example(steps=JUST_SHORT)
        def the_table(steps: List[Tuple[int, bool]]) -> None:
            problems = timeline_problems(schedule=schedule, steps=steps)
            assert not problems, LINE_FEED.join(problems)

        the_table()


# --- Design D9: safe mode -------------------------------------------------------------------------------------------


@dataclass
class SafeModeModel:
    """The table of design D9 as a reference: each tick changes what its cell names and nothing else."""

    enter_after: int
    leave_after: int
    active: bool = False
    failing_streak: int = 0
    healthy_streak: int = 0

    def record(self, *, healthy: bool) -> None:
        if self.active:
            self.record_safe(healthy=healthy)
        else:
            self.record_normal(healthy=healthy)

    def record_normal(self, *, healthy: bool) -> None:
        """Normal: a healthy tick resets the failing streak; a failing one adds to it, and at ``enter_after`` enters
        safe mode with both streaks reset."""
        if healthy:
            self.failing_streak = 0
            return
        self.failing_streak += 1
        if self.failing_streak >= self.enter_after:
            self.reset(active=True)

    def record_safe(self, *, healthy: bool) -> None:
        """Safe: a failing tick resets the healthy streak; a healthy one adds to it, and at ``leave_after`` leaves safe
        mode with both streaks reset."""
        if not healthy:
            self.healthy_streak = 0
            return
        self.healthy_streak += 1
        if self.healthy_streak >= self.leave_after:
            self.reset(active=False)

    def reset(self, *, active: bool) -> None:
        self.active = active
        self.failing_streak = 0
        self.healthy_streak = 0

    def state(self) -> Tuple[bool, int, int]:
        return (self.active, self.failing_streak, self.healthy_streak)


def safe_mode_problems(
    *, safe_mode_module: ModuleType, enter_after: int, leave_after: int, ticks: Sequence[bool]
) -> List[str]:
    """How ``SafeMode`` differs from the reference after each of `ticks` (True healthy), and before the first; the
    first difference ends the walk."""
    actual = safe_mode_module.SafeMode(enter_after=enter_after, leave_after=leave_after)
    missing = missing_members(value=actual, names=SAFE_MODE_FIELDS)
    if missing:
        return [f"the SafeMode {actual!r} has no {missing} (design D9)"]
    model = SafeModeModel(enter_after=enter_after, leave_after=leave_after)
    for count in range(len(ticks) + 1):
        if count:
            actual.record(healthy=ticks[count - 1])
            model.record(healthy=ticks[count - 1])
        held = (actual.active, actual.failing_streak, actual.healthy_streak)
        if held != model.state():
            return [
                f"after {list(ticks[:count])} (enter_after {enter_after}, leave_after {leave_after}) SafeMode holds "
                f"(active, failing_streak, healthy_streak) {held}; the table says {model.state()}"
            ]
    return []


def test_safe_mode_agrees_with_a_reference_model() -> None:
    """P-3.1/3.3 (AC-3.1, AC-3.3, design D9), Hypothesis over thresholds and tick sequences: ``SafeMode`` starts
    normal with both streaks zero and, after every tick, holds the ``active``, ``failing_streak`` and
    ``healthy_streak`` of the reference model of D9's table."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        safe_mode_module = package.module(name=SAFE_MODE_MODULE, names=SAFE_MODE_NAMES)

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(
            enter_after=st.integers(min_value=1, max_value=MAX_THRESHOLD),
            leave_after=st.integers(min_value=1, max_value=MAX_THRESHOLD),
            ticks=st.lists(elements=st.booleans(), max_size=MAX_TICKS),
        )
        @hypothesis.example(enter_after=3, leave_after=3, ticks=[FAILING, FAILING, FAILING])
        @hypothesis.example(enter_after=3, leave_after=3, ticks=[FAILING] * 3 + [HEALTHY] * 3)
        @hypothesis.example(enter_after=3, leave_after=2, ticks=[FAILING, FAILING, HEALTHY, FAILING] + [FAILING] * 2)
        @hypothesis.example(enter_after=1, leave_after=2, ticks=[FAILING, HEALTHY, FAILING, HEALTHY, HEALTHY])
        def the_model(enter_after: int, leave_after: int, ticks: List[bool]) -> None:
            problems = safe_mode_problems(
                safe_mode_module=safe_mode_module, enter_after=enter_after, leave_after=leave_after, ticks=ticks
            )
            assert not problems, LINE_FEED.join(problems)

        the_model()


# --- Design D11: the test marker ------------------------------------------------------------------------------------


def statement_strings(*, node: ast.stmt, name: str) -> List[str]:
    """The string constant a module-level assignment `node` gives `name`, as a list of at most one."""
    targets: List[ast.expr]
    value: Optional[ast.expr]
    if isinstance(node, ast.Assign):
        targets, value = list(node.targets), node.value
    elif isinstance(node, ast.AnnAssign):
        targets, value = [node.target], node.value
    else:
        return []
    named = any(isinstance(target, ast.Name) and target.id == name for target in targets)
    if named and isinstance(value, ast.Constant) and isinstance(value.value, str):
        return [value.value]
    return []


def assigned_strings(*, path: Path, name: str) -> List[str]:
    """Every string constant a module-level statement of `path` assigns to `name`, read from its AST."""
    tree = ast.parse(source=path.read_text(encoding=TEXT_ENCODING), filename=str(path))
    return [value for node in tree.body for value in statement_strings(node=node, name=name)]


def test_marker_option_is_the_wrappers(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.5 (design D11): ``TEST_MARKER_OPTION`` is the one string each wrapper family's ``commands/_common.py``
    assigns to its own ``TEST_MARKER_OPTION``, read from the AST of ``github_api`` and ``gitlab_api``. With
    ``sys._xoptions`` holding another option only, ``marker_options()`` is empty; holding the marker too, it is
    ``("-X", TEST_MARKER_OPTION)``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    interpreter = package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES)
    marker = interpreter.TEST_MARKER_OPTION
    wrappers = {
        path.relative_to(fx.SCRIPTS_DIR).as_posix(): assigned_strings(path=path, name=NAME_TEST_MARKER_OPTION)
        for path in WRAPPER_COMMON_FILES
    }
    differing = {name: values for name, values in wrappers.items() if values != [marker]}
    assert not differing, f"the keeper's marker {marker!r} is not the one each wrapper assigns: {differing}"
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value={OTHER_XOPTION: True})
    unset = tuple(interpreter.marker_options())
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value={OTHER_XOPTION: True, marker: True})
    held = tuple(interpreter.marker_options())
    expected = ((), (INTERPRETER_OPTION_FLAG, marker))
    assert (unset, held) == expected, f"marker_options() answers {unset} without the marker and {held} with it"


# --- Design D4: the host paths --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class MkdirCall:
    """One call of the ``Path.mkdir`` double: the directory and the mode it was given."""

    path: Path
    mode: int


def record_mkdir(*, monkeypatch: pytest.MonkeyPatch, calls: List[MkdirCall]) -> None:
    """Replace ``Path.mkdir`` with a double that records each call in `calls` and makes the directory."""
    real_mkdir = Path.mkdir

    def recording_mkdir(
        self: Path, mode: int = DEFAULT_MKDIR_MODE, parents: bool = False, exist_ok: bool = False
    ) -> None:
        calls.append(MkdirCall(path=self, mode=mode))
        real_mkdir(self, mode=mode, parents=parents, exist_ok=exist_ok)

    monkeypatch.setattr(target=Path, name=ATTRIBUTE_MKDIR, value=recording_mkdir)


def record_name(*, directory: Path) -> str:
    """D4: a project record's file name, the SHA-256 hex of the path string and ``.json``."""
    hasher = hashlib.sha256()
    hasher.update(str(directory).encode(encoding=TEXT_ENCODING))
    return f"{hasher.hexdigest()}{RECORD_SUFFIX}"


def table_problems(*, host_paths: Any, hooklib: ModuleType, root: Path, project: Path) -> List[str]:
    """How `host_paths` differs from D4's table: the heartbeat is ``hooklib.fleet_heartbeat_path``'s, the lock, the
    status, the config and the condition files lie in ``fleet/host``, a project record in ``fleet/projects``."""
    missing = missing_members(value=host_paths, names=HOST_PATHS_MEMBERS)
    if missing:
        return [f"the HostPaths {host_paths!r} has no {missing} (design D4)"]
    host_dir = root / hooklib.FLEET_DIRNAME / hooklib.FLEET_HOST_DIRNAME
    expected: Dict[str, Path] = {
        "heartbeat": hooklib.fleet_heartbeat_path(host_root=root),
        "lock": host_dir / LOCK_FILENAME,
        "status": host_dir / STATUS_FILENAME,
        "config": host_dir / CONFIG_FILENAME,
        "project_record": root / hooklib.FLEET_DIRNAME / PROJECTS_DIRNAME / record_name(directory=project),
    }
    actual: Dict[str, Any] = {
        "heartbeat": host_paths.heartbeat,
        "lock": host_paths.lock,
        "status": host_paths.status,
        "config": host_paths.config,
        "project_record": host_paths.project_record(directory=project),
    }
    for name in CONDITION_NAMES:
        expected[f"condition_file({name})"] = host_dir / name
        actual[f"condition_file({name})"] = host_paths.condition_file(name=name)
    return [
        f"HostPaths {key} is {actual[key]}, not {expected[key]} (design D4)"
        for key in expected
        if actual[key] != expected[key]
    ]


def host_levels(*, root: Path, hooklib: ModuleType) -> Tuple[Path, ...]:
    """The directories D4 creates under the host root `root`, the root included."""
    fleet = root / hooklib.FLEET_DIRNAME
    return (root, fleet, fleet / hooklib.FLEET_HOST_DIRNAME, fleet / PROJECTS_DIRNAME)


def creation_problems(*, case: str, calls: Sequence[MkdirCall], expected: Collection[Path]) -> List[str]:
    """How `calls` differ from D4's creation of the missing directories `expected`: one call on each, every call with
    ``mode=0o700``, and no directory created before its parent."""
    created = [call.path for call in calls]
    problems: List[str] = []
    if sorted(created) != sorted(expected):
        problems.append(f"{case}: Path.mkdir was called on {created}, not once on each of {sorted(expected)}")
    modes = [(call.path, oct(call.mode)) for call in calls if call.mode != DIRECTORY_MODE]
    if modes:
        problems.append(f"{case}: Path.mkdir was not given mode=0o700 for {modes}")
    early = [path for index, path in enumerate(created) if path.parent in created[index + 1 :]]
    if early:
        problems.append(f"{case}: {early} were created before their parent directory")
    return problems


def directory_problems(*, paths: ModuleType, hooklib: ModuleType, tmp_path: Path) -> List[str]:
    """D4's directory creation through a ``Path.mkdir`` double: for a missing host root, each of its four levels
    once, from the root down, each ``mode=0o700``; nothing on a second run; for a root whose ``fleet/host`` exists,
    ``fleet/projects`` alone."""
    missing_root = tmp_path / MISSING_ROOT_DIRNAME
    partial_root = tmp_path / PARTIAL_ROOT_DIRNAME
    (partial_root / hooklib.FLEET_DIRNAME / hooklib.FLEET_HOST_DIRNAME).mkdir(parents=True)
    missing = paths.HostPaths(root=missing_root)
    partial = paths.HostPaths(root=partial_root)
    calls: List[MkdirCall] = []
    recorded: Dict[str, List[MkdirCall]] = {}
    with pytest.MonkeyPatch.context() as patch:
        record_mkdir(monkeypatch=patch, calls=calls)
        for case, host_paths in ((CASE_MISSING_ROOT, missing), (CASE_SECOND_RUN, missing), (CASE_PARTIAL, partial)):
            host_paths.create_directories()
            recorded[case] = list(calls)
            calls.clear()
    levels = host_levels(root=missing_root, hooklib=hooklib)
    problems = creation_problems(case=CASE_MISSING_ROOT, calls=recorded[CASE_MISSING_ROOT], expected=levels)
    problems += creation_problems(case=CASE_SECOND_RUN, calls=recorded[CASE_SECOND_RUN], expected=())
    partial_levels = host_levels(root=partial_root, hooklib=hooklib)
    problems += creation_problems(case=CASE_PARTIAL, calls=recorded[CASE_PARTIAL], expected=partial_levels[-1:])
    absent = [level for level in (*levels, *partial_levels) if not level.is_dir()]
    if absent:
        problems.append(f"after create_directories, {absent} are not directories")
    return problems


def test_host_paths_follow_hooklib(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1.3 and UB-5 (design D4, D10 step 1): ``HostPaths``' heartbeat is ``hooklib.fleet_heartbeat_path``'s; its
    lock, status, config and STOP, DRAIN and PAUSE files lie under ``hooklib.FLEET_DIRNAME`` and
    ``FLEET_HOST_DIRNAME``, and a project's record under ``fleet/projects``, named by the SHA-256 hex of the path
    string. Creating the directories calls a ``Path.mkdir`` double once per missing level, from the host root down,
    each with ``mode=0o700``, and no more. ``project_state_dir`` is ``hooklib.agent_state_dir`` of the framework root
    plus ``fleet``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=HOOKLIB_PATH_NAMES)
    root = tmp_path / HOST_ROOT_DIRNAME
    project = (tmp_path / PROJECT_DIRNAME).resolve()
    problems = table_problems(host_paths=paths.HostPaths(root=root), hooklib=hooklib, root=root, project=project)
    state_dir = paths.project_state_dir(framework_root=project)
    expected_state_dir = hooklib.agent_state_dir(directory=project) / PROJECT_STATE_DIRNAME
    if state_dir != expected_state_dir:
        problems.append(f"project_state_dir is {state_dir}, not {expected_state_dir} (design D10 step 1)")
    problems += directory_problems(paths=paths, hooklib=hooklib, tmp_path=tmp_path)
    assert not problems, LINE_FEED.join(problems)
