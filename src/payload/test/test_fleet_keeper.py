"""Unit tests of the keeper core (issue #107). Wave 1, ``tasks.md`` task 1.1: AC-1.3, AC-2.1, AC-2.3, AC-3.1, AC-3.3,
AC-5.2, AC-5.3, AC-5.5, UB-5; design D2, D3, D4, D7, D9, D11 and § Correctness Properties P-2.1, P-2.3, P-3.1/3.3,
P-5.2 and P-5.3. Wave 2, task 2.1: AC-1.1 to AC-1.5, AC-2.2, AC-2.7, AC-3.4, AC-4.2, AC-4.4, AC-5.3 to AC-5.6; design
D4 to D6, D11 to D15 and P-1.2, P-1.4, P-2.7, P-3.4, P-5.3 to P-5.6.

Loading (``tasks.md`` § Every wave): ``fleet_keeper_fixtures.py`` is loaded by path at import, as
``test_framework_installer_lock.py`` ``_load_fixtures`` loads its fixtures, and each row loads the keeper with
``fx.load_package(monkeypatch=...)`` in its own body, a Hypothesis row inside its ``pytest.MonkeyPatch.context()`` and
never in a ``@given`` function. Until ``fleet_keeper/__init__.py`` exists under ``src/payload/scripts`` every row fails
on that assertion; each module a row reads is then asserted by ``Package.module``, with each name it reads, before the
row reads anything else of it. Every host root and copy root lies under ``tmp_path``. The real-process rows
(``test_host_lock_excludes_another_process``, ``test_delegate_runs_the_copy``) run with their working directory under
``tmp_path``; their helpers (``fx.lock_attempt``, ``fx.holding_lock``, the ``fx.stub_copy`` that ``delegate`` runs) run
in a directory under it, each bounded by ``fx.CHILD_TIMEOUT_SECONDS`` or ending by itself. No other row starts a
process: ``subprocess.run``, ``subprocess.Popen`` and ``os.killpg`` are doubles where a row reaches them.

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

What the wave-2 rows read (the interface tasks 2.2 to 2.7 build; where the design leaves a name or a shape open, the
choice is stated here and the rows hold it):

* ``errors``: ``ConfigError``, ``HostLockBusyError``, ``ForgeCallError``, ``ForgeAnswerError`` and ``NoAdapterError``,
  each a ``KeeperError``; a row reads a refusal's text as ``str(error)`` together with its ``details``.
* ``config``: ``load_config(*, path)`` answers a ``KeeperConfig`` whose fields are the two members' names,
  ``enter_after_failing_ticks`` and ``leave_after_healthy_ticks``; ``DEFAULT_ENTER_AFTER_FAILING_TICKS`` and
  ``DEFAULT_LEAVE_AFTER_HEALTHY_TICKS`` are both three.
* ``registry``: ``register(*, paths, directory)``; ``projects(*, paths)`` answers a pair, the ``Project`` entries
  (``directory``, ``framework_root``, ``available``; built as ``Project(directory=..., framework_root=...,
  available=...)``) sorted by path, and the skipped records, each with ``path`` (the record file) and ``reason`` (a
  non-empty string).
* ``host_lock``: ``HostLock(path=...)``, a context manager whose entry raises ``HostLockBusyError`` when another
  holder has the lock.
* ``release``: ``Copy(root=..., scripts_dir=..., release=...)``, ``release`` the ``hooklib.release_tag_key`` tuple or
  None; ``copy_of(*, root)``, ``highest(*, own, candidates)``, ``delegate(*, copy, argv)``, which leaves the SIGINT,
  SIGTERM and SIGBREAK handlers as it found them once it returns.
* ``adapter``: ``OsAdapter``, ``LegProcess``, ``LegCommand(argv=..., cwd=..., stream_path=...)``,
  ``select_adapter(*, discovered, platform, os_name)``, which answers the chosen module of ``discovered.modules``
  itself, and ``check_adapter_module(*, module)``. ``adapters.posix`` and ``adapters.null``: ``ADAPTER``,
  ``PLATFORMS``, ``OS_NAMES``; an adapter is built with no argument. ``NullAdapter.calls`` lists each call in order as
  a pair, ``("spawn", command)`` or ``("terminate", process)``; ``NullProcess.complete(*, exit_code)``.
* ``legs``: ``LegTable(*, adapter, on_exit)`` with ``start``, ``running()`` (entries with ``session_id`` and
  ``project``) and ``terminate``; ``LegExit`` with ``session_id``, ``project``, ``exit_code`` and ``ended_at``, a
  stamp in ``hooklib.HEARTBEAT_FORMAT``.
* ``runtime``: ``WorkerRuntime`` (a complete subclass is built with no argument), ``LegResult(error_category=...,
  usage=..., model=..., client_version=...)``, ``check_runtime_module(*, module)``.
* ``forge``: ``ForgeClient``, ``IssueRecord`` (``number``, ``labels`` and ``assignees`` as names, ``updated_at``),
  ``select_forge(*, discovered, project)`` with a ``registry.Project``, ``check_forge_module(*, module)``.
  ``forges.github``: ``FORGE``, ``WRAPPER``, ``FORGE_CLIENT``, built ``FORGE_CLIENT(wrapper=...)``;
  ``open_issues(*, project, timeout)`` takes the project DIRECTORY, a ``Path`` (D11's signature), its ``cwd``, and
  answers a tuple. The checks answer the keys of D2 (``ADAPTER.NAME``; ``FORGE`` and ``WRAPPER``; ``CLIENT``).
* ``snapshot``: ``liveness(*, heartbeat, status, now)``: ``heartbeat`` the parsed heartbeat file, None when there is
  none, ``status`` the snapshot ``read_status`` answers, ``now`` seconds since the epoch, the answer one of
  ``running``, ``stale``, ``stopped`` and ``absent``; ``write_status(*, path, status)`` answers True once written and
  False when the write fails; ``read_status(*, path)`` answers the snapshot as written, and None when the file is
  absent or holds no JSON object.

Rows:

* ``test_hooks_load_from_the_first_complete_candidate`` (P-5.2 in process, AC-5.2, D3).
* ``test_hooks_candidates_are_the_hosts_hooks_dirs`` (P-5.2, D3).
* ``test_discovery_imports_in_name_order_and_reports_failures`` (P-5.3, AC-5.3, D2).
* ``test_next_tick_follows_the_table`` (Hypothesis over timelines, P-2.1, P-2.3; AC-2.1, AC-2.3; D7).
* ``test_safe_mode_agrees_with_a_reference_model`` (Hypothesis, P-3.1/3.3; AC-3.1, AC-3.3; D9).
* ``test_marker_option_is_the_wrappers`` (AC-5.5, D11).
* ``test_host_paths_follow_hooklib`` (AC-1.3, UB-5, D4, D10 step 1).
* ``test_config_defaults_and_refusals`` (P-3.4, AC-3.4, D4).
* ``test_registry_records_and_lists_projects`` (AC-1.3, AC-4.4, D4).
* ``test_host_lock_excludes_another_process`` (P-1.2, AC-1.1, AC-1.2, D5; real processes).
* ``test_highest_copy`` (Hypothesis over tag sets, P-1.4, AC-1.4, AC-1.5, D6).
* ``test_copy_of_reads_the_markers`` (AC-1.4, D6).
* ``test_delegate_runs_the_copy`` (P-1.4, AC-1.4, D6; a real stub copy).
* ``test_adapter_selection`` (P-5.4, AC-5.4, D12).
* ``test_posix_adapter_starts_a_group_and_kills_it`` (P-5.4, AC-5.4, D12).
* ``test_null_adapter_starts_nothing`` (P-5.4, AC-5.4, D12).
* ``test_leg_table_reports_each_exit`` (AC-2.2, D12).
* ``test_runtime_requires_every_method`` (P-5.6, AC-5.6, D13).
* ``test_github_client_runs_the_project_wrapper`` (P-5.5, AC-4.2, AC-5.5, D11).
* ``test_forge_answer_parser`` (Hypothesis over answers, P-5.5, AC-5.5, D11).
* ``test_select_forge_matches_the_wrapper`` (AC-4.4, D11).
* ``test_package_contracts_refuse_a_miss`` (P-5.3, AC-5.3, D2).
* ``test_liveness_follows_the_gates`` (P-2.7, AC-2.7, D14).
* ``test_status_snapshot_round_trips`` (AC-2.7, D15).

Run: ``python scripts/run_tests.py --workers 1 src/payload/test/test_fleet_keeper.py``.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePath
from types import ModuleType
from typing import Any, Callable, Collection, Dict, List, Mapping, Optional, Sequence, Tuple, Type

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


# ====================================================================================================================
# Wave 2 (tasks.md task 2.1): the config, the registry, the host lock, the release skew, the adapters and the leg
# table, the runtime interface, the forge, liveness and the status snapshot.
# ====================================================================================================================

# --- The keeper's errors (design § Components) ----------------------------------------------------------------------
NAME_CONFIG_ERROR = "ConfigError"
NAME_HOST_LOCK_BUSY_ERROR = "HostLockBusyError"
NAME_FORGE_CALL_ERROR = "ForgeCallError"
NAME_FORGE_ANSWER_ERROR = "ForgeAnswerError"
NAME_NO_ADAPTER_ERROR = "NoAdapterError"
ATTRIBUTE_DETAILS = "details"
#: A file text that is no JSON at all.
NOT_JSON = "{not json"
#: A member the keeper does not read, beside the ones it does.
OTHER_MEMBER = "later"


def error_text(*, error: BaseException) -> str:
    """What a refusal says: its message and each of its ``details`` (``KeeperError``), one per line."""
    details = getattr(error, ATTRIBUTE_DETAILS, None) or ()
    return LINE_FEED.join([str(error), *(str(detail) for detail in details)])


def names_number(*, text: str, number: int) -> bool:
    """`text` holds `number` as a whole number, not as part of a longer one."""
    return re.search(pattern=rf"(?<![0-9]){number}(?![0-9])", string=text) is not None


def subclass_problems(*, errors: ModuleType, names: Sequence[str]) -> List[str]:
    """Each of `names` that is no ``KeeperError`` subclass (design § Components)."""
    return [
        f"{name} is no KeeperError (design § Components)"
        for name in names
        if not issubclass(getattr(errors, name), errors.KeeperError)
    ]


# --- Design D4: the host config (P-3.4) -----------------------------------------------------------------------------
CONFIG_MODULE = "config"
NAME_DEFAULT_ENTER = "DEFAULT_ENTER_AFTER_FAILING_TICKS"
NAME_DEFAULT_LEAVE = "DEFAULT_LEAVE_AFTER_HEALTHY_TICKS"
CONFIG_NAMES = ("KeeperConfig", "load_config", NAME_DEFAULT_ENTER, NAME_DEFAULT_LEAVE)
MEMBER_SAFE_MODE = "safe_mode"
FIELD_ENTER = "enter_after_failing_ticks"
FIELD_LEAVE = "leave_after_healthy_ticks"
#: The members of ``safe_mode``, which are also the fields of a ``KeeperConfig``.
CONFIG_FIELDS = (FIELD_ENTER, FIELD_LEAVE)
#: Design D4: three failing ticks enter safe mode (the report's §2), three healthy ones leave it.
DEFAULT_THRESHOLD = 3
LOADS_DIRNAME = "loads"
REFUSED_DIRNAME = "refused"
#: Each value a ``safe_mode`` member may not hold (design D4: a bool, not an int, below one), by what it is.
INVALID_THRESHOLDS: Tuple[Tuple[str, Any], ...] = (
    ("a bool", True),
    ("a string", "3"),
    ("a float", 3.0),
    ("zero", 0),
    ("negative", -2),
)


def config_text(*, value: Any) -> str:
    """A config file's text holding `value` as JSON."""
    return json.dumps(obj=value)


def threshold_config(*, member: str, value: Any) -> str:
    """A config whose ``safe_mode`` sets `member`, and only it, to `value`."""
    return config_text(value={MEMBER_SAFE_MODE: {member: value}})


def config_loads() -> Dict[str, Tuple[Optional[str], Tuple[int, int]]]:
    """Each config ``load_config`` reads: its text (None: no file) and the (enter, leave) numbers it gives."""
    defaults = (DEFAULT_THRESHOLD, DEFAULT_THRESHOLD)
    both = {OTHER_MEMBER: [1], MEMBER_SAFE_MODE: {FIELD_ENTER: 1, FIELD_LEAVE: 7, OTHER_MEMBER: True}}
    return {
        "no file": (None, defaults),
        "an empty object": (config_text(value={}), defaults),
        "an empty safe_mode": (config_text(value={MEMBER_SAFE_MODE: {}}), defaults),
        "enter alone": (threshold_config(member=FIELD_ENTER, value=5), (5, DEFAULT_THRESHOLD)),
        "leave alone": (threshold_config(member=FIELD_LEAVE, value=1), (DEFAULT_THRESHOLD, 1)),
        "both beside other members": (config_text(value=both), (1, 7)),
    }


def config_refusals() -> Dict[str, Tuple[str, Optional[str]]]:
    """Each config ``load_config`` refuses: its text and the member the refusal names (None: the file alone)."""
    refusals: Dict[str, Tuple[str, Optional[str]]] = {
        "no JSON": (NOT_JSON, None),
        "a list": (config_text(value=[MEMBER_SAFE_MODE]), None),
        "a number": (config_text(value=DEFAULT_THRESHOLD), None),
        "a safe_mode list": (config_text(value={MEMBER_SAFE_MODE: [FIELD_ENTER]}), MEMBER_SAFE_MODE),
        "a safe_mode number": (config_text(value={MEMBER_SAFE_MODE: DEFAULT_THRESHOLD}), MEMBER_SAFE_MODE),
    }
    for member in CONFIG_FIELDS:
        for label, value in INVALID_THRESHOLDS:
            refusals[f"{member} {label}"] = (threshold_config(member=member, value=value), member)
    return refusals


def config_file(*, directory: Path, text: Optional[str]) -> Path:
    """``<directory>/config.json`` holding `text`; for None, the path of a file that does not exist."""
    directory.mkdir(parents=True)
    path = directory / CONFIG_FILENAME
    if text is not None:
        path.write_text(data=text, encoding=TEXT_ENCODING)
    return path


def loaded_problems(*, case: str, config: ModuleType, path: Path, expected: Tuple[int, int]) -> List[str]:
    """How ``load_config`` of `path` differs from a ``KeeperConfig`` holding `expected` (enter, leave)."""
    try:
        loaded = config.load_config(path=path)
    except Exception as error:
        return [f"{case}: load_config raised {type(error).__name__}: {error}"]
    if not isinstance(loaded, config.KeeperConfig) or missing_members(value=loaded, names=CONFIG_FIELDS):
        return [f"{case}: load_config answered {loaded!r}, not a KeeperConfig with {CONFIG_FIELDS}"]
    numbers = (loaded.enter_after_failing_ticks, loaded.leave_after_healthy_ticks)
    return [] if numbers == expected else [f"{case}: (enter, leave) is {numbers}, not {expected} (design D4)"]


def config_refusal_problems(
    *, case: str, config: ModuleType, refusal: Type[BaseException], path: Path, member: Optional[str]
) -> List[str]:
    """How ``load_config`` of `path` differs from a `refusal` naming `path` and `member`."""
    try:
        loaded = config.load_config(path=path)
    except refusal as error:
        text = error_text(error=error)
        problems = [] if names_path(text=text, path=path) else [f"{case}: the refusal {text!r} does not name {path}"]
        if member is not None and member not in text:
            problems.append(f"{case}: the refusal {text!r} does not name the member {member}")
        return problems
    except Exception as error:
        return [f"{case}: load_config raised {type(error).__name__}: {error}, not ConfigError (design D4)"]
    return [f"{case}: load_config answered {loaded!r} for {path}, not ConfigError (design D4)"]


def test_config_defaults_and_refusals(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-3.4 (AC-3.4, design D4): both defaults are three; an absent file, an empty one and a ``safe_mode`` setting
    neither member give both defaults, a member set alone gives its value beside the other's default, and members the
    keeper does not read are left alone. A file that is no JSON object, a ``safe_mode`` that is no object, and each
    member as a bool, a string, a float, zero or below zero raise ``ConfigError`` naming the file and, below the top
    level, the member."""
    package = fx.load_package(monkeypatch=monkeypatch)
    config = package.module(name=CONFIG_MODULE, names=CONFIG_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_CONFIG_ERROR))
    problems = subclass_problems(errors=errors, names=(NAME_CONFIG_ERROR,))
    defaults = (config.DEFAULT_ENTER_AFTER_FAILING_TICKS, config.DEFAULT_LEAVE_AFTER_HEALTHY_TICKS)
    if defaults != (DEFAULT_THRESHOLD, DEFAULT_THRESHOLD):
        problems.append(f"the defaults are {defaults}, not three failing and three healthy ticks (design D4)")
    for index, (case, (text, expected)) in enumerate(config_loads().items()):
        path = config_file(directory=tmp_path / f"{LOADS_DIRNAME}-{index}", text=text)
        problems += loaded_problems(case=case, config=config, path=path, expected=expected)
    for index, (case, (text, member)) in enumerate(config_refusals().items()):
        path = config_file(directory=tmp_path / f"{REFUSED_DIRNAME}-{index}", text=text)
        problems += config_refusal_problems(
            case=case, config=config, refusal=errors.ConfigError, path=path, member=member
        )
    assert not problems, LINE_FEED.join(problems)


# --- Design D4: the project registry --------------------------------------------------------------------------------
REGISTRY_MODULE = "registry"
REGISTRY_NAMES = ("Project", "register", "projects")
RECORD_FIELD_PROJECT = "project"
PROJECT_FIELDS = ("directory", "framework_root", "available")
SKIPPED_FIELDS = ("path", "reason")
GIT_DIRNAME = ".git"
#: What a linked worktree's ``.git`` file holds.
GIT_FILE_TEXT = "gitdir: ../main/.git/worktrees/gamma\n"
REGISTER_ROOT_DIRNAME = "register-host-root"
LISTING_ROOT_DIRNAME = "listing-host-root"
CHECKOUTS_DIRNAME = "checkouts"
REGISTERED_DIRNAME = "registered"
DETOUR_DIRNAME = "detour"
PARENT_DIRNAME = ".."
LISTED_DIRNAME = "listed"
LAYOUT_GIT_DIR = "a checkout with a .git directory"
LAYOUT_GIT_FILE = "a checkout with a .git file"
LAYOUT_PLAIN = "a directory without .git"
LAYOUT_ABSENT = "no directory"
#: Each project a record names, in path order, with what its directory is.
LISTED_PROJECTS: Tuple[Tuple[str, str], ...] = (
    ("alpha", LAYOUT_GIT_DIR),
    ("beta", LAYOUT_PLAIN),
    ("delta", LAYOUT_ABSENT),
    ("gamma", LAYOUT_GIT_FILE),
)
#: Design D4: a project is available when its directory is a directory and its ``.git`` exists.
AVAILABLE_LAYOUTS = (LAYOUT_GIT_DIR, LAYOUT_GIT_FILE)
#: Each record ``projects`` lists as skipped, by file name: a relative path, a non-string, a non-object, no JSON.
SKIPPED_RECORDS: Mapping[str, str] = {
    "relative.json": json.dumps(obj={RECORD_FIELD_PROJECT: "relative/checkout"}),
    "number.json": json.dumps(obj={RECORD_FIELD_PROJECT: 7}),
    "list.json": json.dumps(obj=[RECORD_FIELD_PROJECT]),
    "garbled.json": NOT_JSON,
}


def lay_out(*, directory: Path, layout: str) -> None:
    """`directory` as `layout` names it: a checkout with a ``.git`` directory or file, a plain directory, or none."""
    if layout == LAYOUT_ABSENT:
        return
    directory.mkdir(parents=True)
    if layout == LAYOUT_GIT_DIR:
        (directory / GIT_DIRNAME).mkdir()
    elif layout == LAYOUT_GIT_FILE:
        (directory / GIT_DIRNAME).write_text(data=GIT_FILE_TEXT, encoding=TEXT_ENCODING)


def register_problems(*, registry: ModuleType, host_paths: Any, tmp_path: Path) -> List[str]:
    """D4 ``register``: a directory given through a detour is recorded once, as ``{"project": <resolved path>}`` at
    its resolved path's record; a second call leaves the record's bytes as they are and writes no other record."""
    checkout = tmp_path / CHECKOUTS_DIRNAME / REGISTERED_DIRNAME
    detour = checkout.parent / DETOUR_DIRNAME
    checkout.mkdir(parents=True)
    detour.mkdir()
    given = detour / PARENT_DIRNAME / checkout.name
    resolved = checkout.resolve()
    registry.register(paths=host_paths, directory=given)
    record = host_paths.project_record(directory=resolved)
    if not record.is_file():
        return [f"register wrote no record at {record} for {given} (design D4)"]
    content = json.loads(s=record.read_text(encoding=TEXT_ENCODING))
    expected = {RECORD_FIELD_PROJECT: str(resolved)}
    problems = [] if content == expected else [f"the record of {given} holds {content}, not {expected} (design D4)"]
    kept = json.dumps(obj={**expected, OTHER_MEMBER: True}).encode(encoding=TEXT_ENCODING)
    record.write_bytes(data=kept)
    registry.register(paths=host_paths, directory=given)
    if record.read_bytes() != kept:
        problems.append("a second register rewrote the existing record (design D4: written only when absent)")
    names = sorted(path.name for path in record.parent.iterdir())
    if names != [record.name]:
        problems.append(f"the projects directory holds {names}, not the one record {record.name}")
    return problems


def listed_problems(*, registry: ModuleType, hooklib: ModuleType, listed: Sequence[Any], tmp_path: Path) -> List[str]:
    """How the ``Project`` entries `listed` differ from ``LISTED_PROJECTS``: their directories in path order, each
    ``available`` as its layout says and each ``framework_root`` ``hooklib.framework_root``'s."""
    directories = [tmp_path / LISTED_DIRNAME / name for name, _ in LISTED_PROJECTS]
    incomplete = [project for project in listed if missing_members(value=project, names=PROJECT_FIELDS)]
    if incomplete:
        return [f"the projects {incomplete} lack one of {PROJECT_FIELDS} (design D4)"]
    shown = [Path(project.directory) for project in listed]
    if shown != directories:
        return [f"projects lists {shown}, not {directories}, sorted by path (design D4)"]
    problems = [f"{project!r} is no Project" for project in listed if not isinstance(project, registry.Project)]
    available = [project.available for project in listed]
    expected = [layout in AVAILABLE_LAYOUTS for _, layout in LISTED_PROJECTS]
    if available != expected:
        problems.append(f"available is {available} for {[layout for _, layout in LISTED_PROJECTS]}, not {expected}")
    roots = [Path(project.framework_root) for project in listed]
    expected_roots = [hooklib.framework_root(project_dir=directory) for directory in directories]
    if roots != expected_roots:
        problems.append(f"the framework roots are {roots}, not hooklib.framework_root's {expected_roots}")
    return problems


def skipped_problems(*, skipped: Sequence[Any], projects_dir: Path) -> List[str]:
    """How the skipped records differ from ``SKIPPED_RECORDS``: each record file once, each with a reason."""
    incomplete = [record for record in skipped if missing_members(value=record, names=SKIPPED_FIELDS)]
    if incomplete:
        return [f"the skipped records {incomplete} lack one of {SKIPPED_FIELDS}"]
    names = sorted(Path(record.path).name for record in skipped)
    problems = (
        [] if names == sorted(SKIPPED_RECORDS) else [f"the skipped records are {names}, not {sorted(SKIPPED_RECORDS)}"]
    )
    elsewhere = [record.path for record in skipped if Path(record.path).resolve().parent != projects_dir.resolve()]
    if elsewhere:
        problems.append(f"the skipped records {elsewhere} are not files of {projects_dir}")
    unexplained = [record.path for record in skipped if not isinstance(record.reason, str) or not record.reason]
    if unexplained:
        problems.append(f"the skipped records {unexplained} give no reason")
    return problems


def test_registry_records_and_lists_projects(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1.3 and AC-4.4 (design D4): ``register`` records a directory once, by its resolved path, and a second call
    leaves the record's bytes; ``projects`` answers the records naming an absolute path as ``Project`` entries sorted
    by path, ``available`` only for a directory holding ``.git`` (a directory or a file), ``framework_root``
    ``hooklib.framework_root``'s, and lists a relative path, a non-string, a non-object and a file that is no JSON as
    skipped records."""
    package = fx.load_package(monkeypatch=monkeypatch)
    registry = package.module(name=REGISTRY_MODULE, names=REGISTRY_NAMES)
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=("framework_root", "FLEET_DIRNAME"))
    registering = paths.HostPaths(root=tmp_path / REGISTER_ROOT_DIRNAME)
    registering.create_directories()
    problems = register_problems(registry=registry, host_paths=registering, tmp_path=tmp_path)
    listing_root = tmp_path / LISTING_ROOT_DIRNAME
    listing = paths.HostPaths(root=listing_root)
    listing.create_directories()
    projects_dir = listing_root / hooklib.FLEET_DIRNAME / PROJECTS_DIRNAME
    for name, layout in reversed(LISTED_PROJECTS):
        directory = tmp_path / LISTED_DIRNAME / name
        lay_out(directory=directory, layout=layout)
        record = json.dumps(obj={RECORD_FIELD_PROJECT: str(directory)})
        listing.project_record(directory=directory).write_text(data=record, encoding=TEXT_ENCODING)
    for name, text in SKIPPED_RECORDS.items():
        (projects_dir / name).write_text(data=text, encoding=TEXT_ENCODING)
    listed, skipped = registry.projects(paths=listing)
    problems += listed_problems(registry=registry, hooklib=hooklib, listed=list(listed), tmp_path=tmp_path)
    problems += skipped_problems(skipped=list(skipped), projects_dir=projects_dir)
    assert not problems, LINE_FEED.join(problems)


# --- Design D5: the host lock (P-1.2) -------------------------------------------------------------------------------
HOST_LOCK_MODULE = "host_lock"
HOST_LOCK_NAMES = ("HostLock",)
WORKING_DIRNAME = "cwd"


def busy_problems(*, host_lock: ModuleType, refusal: Type[BaseException], path: Path, holder: str) -> List[str]:
    """Entering a ``HostLock`` on `path` while `holder` holds it raises `refusal`; an entry that succeeds is a
    problem."""
    try:
        with host_lock.HostLock(path=path):
            return [f"a HostLock on {path} was entered while {holder} held it (design D5)"]
    except refusal:
        return []


def free_problems(*, host_lock: ModuleType, refusal: Type[BaseException], path: Path, released: str) -> List[str]:
    """Entering a ``HostLock`` on `path` succeeds once `released` let it go."""
    try:
        with host_lock.HostLock(path=path):
            return []
    except refusal:
        return [f"a HostLock on {path} was refused after {released} (design D5)"]


def test_host_lock_excludes_another_process(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-1.2 (AC-1.1, AC-1.2, design D5), with real helper processes: while a ``HostLock`` on the host lock file is
    held, another process's ``try_lock`` answers False and a second ``HostLock`` raises ``HostLockBusyError``; once it
    is released another process's answers True. While another process holds the lock, ``HostLock`` raises
    ``HostLockBusyError``; once it let go, ``HostLock`` is entered."""
    package = fx.load_package(monkeypatch=monkeypatch)
    host_lock = package.module(name=HOST_LOCK_MODULE, names=HOST_LOCK_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_HOST_LOCK_BUSY_ERROR))
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    working = tmp_path / WORKING_DIRNAME
    working.mkdir()
    monkeypatch.chdir(path=working)
    host_paths = paths.HostPaths(root=tmp_path / HOST_ROOT_DIRNAME)
    host_paths.create_directories()
    lock = host_paths.lock
    busy = errors.HostLockBusyError
    problems = subclass_problems(errors=errors, names=(NAME_HOST_LOCK_BUSY_ERROR,))
    with host_lock.HostLock(path=lock):
        if fx.lock_attempt(path=lock) is not False:
            problems.append(f"another process took the lock on {lock} while a HostLock held it (design P-1.2)")
        problems += busy_problems(host_lock=host_lock, refusal=busy, path=lock, holder="this process's HostLock")
    if fx.lock_attempt(path=lock) is not True:
        problems.append(f"another process was refused the lock on {lock} after the HostLock was left (design D5)")
    with fx.holding_lock(path=lock):
        problems += busy_problems(host_lock=host_lock, refusal=busy, path=lock, holder="another process")
    problems += free_problems(host_lock=host_lock, refusal=busy, path=lock, released="the other process")
    assert not problems, LINE_FEED.join(problems)


# --- Design D6: the release skew (P-1.4) ----------------------------------------------------------------------------
RELEASE_MODULE = "release"
NAME_COPY = "Copy"
COPY_FIELDS = ("root", "scripts_dir", "release")
NAME_RELEASE_TAG_KEY = "release_tag_key"
OWN_COPY = "own"
CANDIDATE_COPY = "candidate-{index}"
MAX_CANDIDATES = 6
#: A small tag domain, so that ties and a counter of two digits (``.10`` after ``.2``) come up often.
TAG_YEARS = (2026, 2027)
TAG_MONTHS = (11, 12)
TAG_DAYS = 3
TAG_COUNTERS = 11
#: Marker tags that are no release tag, so their copy's release is None.
UNTAGGED = ("", "main", "v2026.12", "2026.12.01")
NO_FLEET_PY_CASE = "no-fleet-py"
NO_FLEET_PY_TAG = "v2026.12.31"
#: Each copy holding ``scripts/fleet.py``: its Claude and Kiro marker tags (None: no marker) and the tag its release
#: is the key of (None: no release).
MARKER_CASES: Mapping[str, Tuple[Optional[str], Optional[str], Optional[str]]] = {
    "claude-greater": ("v2026.12.21.10", "v2026.12.21.2", "v2026.12.21.10"),
    "kiro-greater": ("v2026.11.30", "v2026.12.01", "v2026.12.01"),
    "kiro-only": (None, "v2026.12.05", "v2026.12.05"),
    "no-marker": (None, None, None),
    "no-release-tag": ("", "main", None),
}
DELEGATED_OPTION = "--delegated"
HOST_ROOT_OPTION = "--host-root"
VERB_TICK = "tick"
#: Each delegation: whether this interpreter holds the test marker, and the stub copy's exit code.
DELEGATION_CASES: Mapping[str, Tuple[bool, int]] = {"marked": (True, 37), "unmarked": (False, 0)}
#: The signals whose handlers ``delegate`` changes while it waits (design D6), where ``signal`` defines them.
DELEGATION_SIGNALS = ("SIGINT", "SIGTERM", "SIGBREAK")


def release_tag(*, year: int, month: int, day: int, counter: Optional[int]) -> str:
    """The release tag ``vYYYY.MM.DD``, with ``.N`` when `counter` is given."""
    base = f"v{year:04d}.{month:02d}.{day:02d}"
    return base if counter is None else f"{base}.{counter}"


def marker_tags() -> st.SearchStrategy[str]:
    """Marker tags: release tags of a small domain, and tags that are none."""
    tagged = st.builds(
        release_tag,
        year=st.sampled_from(elements=TAG_YEARS),
        month=st.sampled_from(elements=TAG_MONTHS),
        day=st.integers(min_value=1, max_value=TAG_DAYS),
        counter=st.one_of(st.none(), st.integers(min_value=0, max_value=TAG_COUNTERS)),
    )
    return st.one_of(tagged, st.sampled_from(elements=UNTAGGED))


def tagged_copy(*, release: ModuleType, hooklib: ModuleType, name: str, tag: str) -> Any:
    """A ``Copy`` named `name` whose release is ``hooklib.release_tag_key`` of `tag`."""
    root = Path(name)
    key = hooklib.release_tag_key(tag=tag)
    return release.Copy(root=root, scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME, release=key)


def release_rank(*, copy: Any) -> Tuple[bool, Tuple[int, ...]]:
    """How design D6 orders `copy`: by its release, None lowest."""
    return (copy.release is not None, tuple(copy.release or ()))


def highest_problems(*, own: Any, candidates: Sequence[Any], answer: Any) -> List[str]:
    """How `answer` differs from D6's choice: the highest release, None lowest, `own` on every tie with it."""
    best = max(release_rank(copy=copy) for copy in (own, *candidates))
    shown = f"own {own.release}, candidates {[candidate.release for candidate in candidates]}"
    if release_rank(copy=own) == best:
        return [] if answer is own else [f"{shown}: highest answered {answer!r}, not the own copy, which ties"]
    if not any(answer is candidate for candidate in candidates):
        return [f"{shown}: highest answered {answer!r}, none of the candidates, though one is higher"]
    if release_rank(copy=answer) != best:
        return [f"{shown}: highest answered the release {answer.release}, not the highest"]
    return []


def test_highest_copy() -> None:
    """P-1.4 and AC-1.5 (design D6), Hypothesis over tag sets: ``highest`` answers a copy of the highest release by
    ``hooklib.release_tag_key``, a copy without a release lowest, and the own copy whenever its release ties the
    highest."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        release = package.module(name=RELEASE_MODULE, names=(NAME_COPY, "highest"))
        hooklib = package.hooks_module(name=fx.HOOKLIB, names=(NAME_RELEASE_TAG_KEY,))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(
            own_tag=marker_tags(), candidate_tags=st.lists(elements=marker_tags(), max_size=MAX_CANDIDATES)
        )
        @hypothesis.example(own_tag="", candidate_tags=["", "main"])
        @hypothesis.example(own_tag="", candidate_tags=["v2026.11.01"])
        @hypothesis.example(own_tag="v2026.12.21.2", candidate_tags=["v2026.12.21.10"])
        @hypothesis.example(own_tag="v2026.12.21.10", candidate_tags=["v2026.12.21.2", "v2026.12.21.10"])
        @hypothesis.example(own_tag="v2026.12.21", candidate_tags=["v2026.12.21.0"])
        def the_order(own_tag: str, candidate_tags: List[str]) -> None:
            own = tagged_copy(release=release, hooklib=hooklib, name=OWN_COPY, tag=own_tag)
            candidates = [
                tagged_copy(release=release, hooklib=hooklib, name=CANDIDATE_COPY.format(index=index), tag=tag)
                for index, tag in enumerate(candidate_tags)
            ]
            answer = release.highest(own=own, candidates=candidates)
            problems = highest_problems(own=own, candidates=candidates, answer=answer)
            assert not problems, LINE_FEED.join(problems)

        the_order()


def marked_copy(*, root: Path, hooklib: ModuleType, tags: Tuple[Optional[str], Optional[str]]) -> Path:
    """A stub copy `root` with a Claude and a Kiro marker of the two `tags`, None leaving that marker out."""
    fx.stub_copy(root=root, exit_code=0)
    for host, tag in zip((hooklib.CLAUDE, hooklib.KIRO), tags):
        if tag is not None:
            fx.write_marker(root=root, host=host, tag=tag)
    return root


def copy_problems(*, case: str, copy: Any, root: Path, expected: Optional[Tuple[int, ...]]) -> List[str]:
    """How `copy`, ``copy_of(root=root)``, differs from the ``Copy`` of `root` with the release `expected`."""
    if copy is None or missing_members(value=copy, names=COPY_FIELDS):
        return [f"{case}: copy_of answered {copy!r}, not a Copy with {COPY_FIELDS} (design D6)"]
    problems: List[str] = []
    if Path(copy.root).resolve() != root.resolve():
        problems.append(f"{case}: the copy's root is {copy.root}, not {root}")
    scripts_dir = root / fx.COPY_SCRIPTS_DIRNAME
    if Path(copy.scripts_dir).resolve() != scripts_dir.resolve():
        problems.append(f"{case}: the copy's scripts_dir is {copy.scripts_dir}, not {scripts_dir}")
    if copy.release != expected:
        problems.append(f"{case}: the release is {copy.release}, not {expected}, the greater of the hosts' markers")
    return problems


def test_copy_of_reads_the_markers(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-1.4 (design D6): ``copy_of`` answers None for a root without ``scripts/fleet.py`` even with a marker, and for
    a root holding it a ``Copy`` of that root and its ``scripts`` directory whose release is the greater
    ``hooklib.release_tag_key`` of the Claude and the Kiro marker, either one alone, and None with no marker or with
    markers holding no release tag."""
    package = fx.load_package(monkeypatch=monkeypatch)
    release = package.module(name=RELEASE_MODULE, names=(NAME_COPY, "copy_of"))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=("CLAUDE", "KIRO", NAME_RELEASE_TAG_KEY))
    bare = tmp_path / NO_FLEET_PY_CASE
    (bare / fx.COPY_SCRIPTS_DIRNAME).mkdir(parents=True)
    fx.write_marker(root=bare, host=hooklib.CLAUDE, tag=NO_FLEET_PY_TAG)
    answer = release.copy_of(root=bare)
    problems = [] if answer is None else [f"copy_of answered {answer!r} for {bare}, which holds no scripts/fleet.py"]
    for case, (claude_tag, kiro_tag, release_tag_of) in MARKER_CASES.items():
        root = marked_copy(root=tmp_path / case, hooklib=hooklib, tags=(claude_tag, kiro_tag))
        expected = None if release_tag_of is None else hooklib.release_tag_key(tag=release_tag_of)
        problems += copy_problems(case=case, copy=release.copy_of(root=root), root=root, expected=expected)
    assert not problems, LINE_FEED.join(problems)


def signal_handlers() -> Dict[str, Any]:
    """The handler of each of ``DELEGATION_SIGNALS`` that ``signal`` defines, by name."""
    return {name: signal.getsignal(getattr(signal, name)) for name in DELEGATION_SIGNALS if hasattr(signal, name)}


def delegation_problems(
    *, case: str, answer: Any, exit_code: int, root: Path, arguments: Sequence[str], marker: str, marked: bool
) -> List[str]:
    """How the one run of the stub copy `root` differs from D6's delegation: given ``--delegated`` and `arguments`
    after its own ``scripts/fleet.py``, run with the test marker exactly when `marked`, finding the host lock free, and
    its exit code `exit_code` answered."""
    calls = fx.stub_calls(root=root)
    if len(calls) != 1:
        return [f"{case}: the stub copy ran {len(calls)} times, not once: {calls}"]
    call = calls[0]
    expected = [DELEGATED_OPTION, *arguments]
    problems: List[str] = []
    if call[fx.STUB_FIELD_ARGV] != expected:
        problems.append(f"{case}: the copy got the arguments {call[fx.STUB_FIELD_ARGV]}, not {expected}")
    script = (root / fx.COPY_SCRIPTS_DIRNAME / fx.FLEET_SCRIPT).resolve()
    if Path(call[fx.STUB_FIELD_SCRIPT]).resolve() != script:
        problems.append(f"{case}: the run was {call[fx.STUB_FIELD_SCRIPT]}, not the copy's {script}")
    if (marker in call[fx.STUB_FIELD_XOPTIONS]) != marked:
        problems.append(f"{case}: the copy ran with -X options {call[fx.STUB_FIELD_XOPTIONS]}, marker set {marked}")
    if call[fx.STUB_FIELD_LOCKED] is not True:
        problems.append(
            f"{case}: the copy's own try_lock on the host lock answered {call[fx.STUB_FIELD_LOCKED]} "
            f"({call[fx.STUB_FIELD_LOCK_ERROR]}): the delegating process must hold no lock (design D6)"
        )
    if answer != exit_code:
        problems.append(f"{case}: delegate answered {answer!r}, not the copy's exit code {exit_code}")
    return problems


def test_delegate_runs_the_copy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-1.4 (AC-1.4, design D6), with a real stub copy: ``delegate`` runs the copy's ``scripts/fleet.py`` with this
    interpreter, ``-X <marker>`` exactly while this interpreter holds the test marker, then ``--delegated`` and the
    arguments; the copy finds the host lock free; ``delegate`` answers the copy's exit code and leaves the SIGINT,
    SIGTERM and SIGBREAK handlers as it found them."""
    package = fx.load_package(monkeypatch=monkeypatch)
    release = package.module(name=RELEASE_MODULE, names=(NAME_COPY, "delegate"))
    interpreter = package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES)
    paths = package.module(name=PATHS_MODULE, names=PATHS_NAMES)
    working = tmp_path / WORKING_DIRNAME
    working.mkdir()
    monkeypatch.chdir(path=working)
    host_root = tmp_path / HOST_ROOT_DIRNAME
    host_paths = paths.HostPaths(root=host_root)
    host_paths.create_directories()
    probed = host_root.joinpath(*fx.HOST_LOCK_PARTS)
    assert host_paths.lock == probed, f"the stub copy probes {probed}, not HostPaths.lock {host_paths.lock}"
    marker = interpreter.TEST_MARKER_OPTION
    held = dict(getattr(sys, ATTRIBUTE_XOPTIONS, {}))
    others = {name: value for name, value in held.items() if name != marker}
    arguments = [HOST_ROOT_OPTION, str(host_root), VERB_TICK]
    problems: List[str] = []
    for case, (marked, exit_code) in DELEGATION_CASES.items():
        root = fx.stub_copy(root=tmp_path / case, exit_code=exit_code)
        copy = release.Copy(root=root, scripts_dir=root / fx.COPY_SCRIPTS_DIRNAME, release=None)
        xoptions = {**others, marker: True} if marked else dict(others)
        monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value=xoptions)
        before = signal_handlers()
        answer = release.delegate(copy=copy, argv=list(arguments))
        after = signal_handlers()
        if after != before:
            problems.append(f"{case}: delegate left the signal handlers {after}, not {before} (design D6)")
        problems += delegation_problems(
            case=case, answer=answer, exit_code=exit_code, root=root, arguments=arguments, marker=marker, marked=marked
        )
    assert not problems, LINE_FEED.join(problems)


# --- Design D12: the OS adapters and the leg table (P-5.4, AC-2.2) --------------------------------------------------
ADAPTER_MODULE = "adapter"
NAME_OS_ADAPTER = "OsAdapter"
NAME_LEG_PROCESS = "LegProcess"
NAME_LEG_COMMAND = "LegCommand"
ADAPTER_NAMES = (NAME_OS_ADAPTER, NAME_LEG_PROCESS, NAME_LEG_COMMAND, "select_adapter", "check_adapter_module")
ADAPTERS_PACKAGE = f"{fx.PACKAGE}{MODULE_SEPARATOR}adapters"
POSIX_MODULE = "adapters.posix"
NULL_MODULE = "adapters.null"
NAME_ADAPTER = "ADAPTER"
NAME_PLATFORMS = "PLATFORMS"
NAME_OS_NAMES = "OS_NAMES"
NAME_ADAPTER_NAME = "NAME"
ADAPTER_MODULE_NAMES = (NAME_ADAPTER, NAME_PLATFORMS, NAME_OS_NAMES)
NULL_NAMES = (*ADAPTER_MODULE_NAMES, "NullAdapter", "NullProcess")
VERB_SPAWN = "spawn"
VERB_TERMINATE = "terminate"
POSIX_OS_NAME = "posix"
#: The modules ``select_adapter`` chooses among, in name order: each one's ``PLATFORMS`` and ``OS_NAMES``.
SELECTION_PROBE = "keeper_selection_probe"
SELECTION_MODULES: Mapping[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "probe_a_sun": (("sunos5",), (POSIX_OS_NAME,)),
    "probe_b_darwin": (("darwin", "sunos5"), (POSIX_OS_NAME, "nt")),
    "probe_c_nt": ((), ("nt",)),
}
#: Each choice: ``sys.platform``, ``os.name`` and the module chosen (None: none). A ``PLATFORMS`` match wins over an
#: earlier module's ``OS_NAMES`` match; among equal matches the first in name order wins.
SELECTION_CASES: Tuple[Tuple[str, str, Optional[str]], ...] = (
    ("sunos5", POSIX_OS_NAME, "probe_a_sun"),
    ("darwin", POSIX_OS_NAME, "probe_b_darwin"),
    ("linux", POSIX_OS_NAME, "probe_a_sun"),
    ("win32", "nt", "probe_b_darwin"),
    ("plan9", "java", None),
)
#: The shipped adapters' choice: ``sys.platform``, ``os.name`` and the module chosen (None: none until A1 #111).
SHIPPED_SELECTIONS: Tuple[Tuple[str, str, Optional[str]], ...] = (
    ("linux", POSIX_OS_NAME, POSIX_MODULE),
    ("darwin", POSIX_OS_NAME, POSIX_MODULE),
    ("win32", "nt", None),
)
ATTRIBUTE_POPEN = "Popen"
ATTRIBUTE_RUN = "run"
ATTRIBUTE_KILLPG = "killpg"
ATTRIBUTE_SIGKILL = "SIGKILL"
ATTRIBUTE_NAME_OF_FILE = "name"
ATTRIBUTE_MODE = "mode"
ATTRIBUTE_CLOSE = "close"
#: The signal number of SIGKILL on POSIX, for a platform whose ``signal`` defines none.
SIGKILL_NUMBER = 9
KEYWORD_ARGS = "args"
KEYWORD_CWD = "cwd"
KEYWORD_STDIN = "stdin"
KEYWORD_STDOUT = "stdout"
KEYWORD_STDERR = "stderr"
KEYWORD_TIMEOUT = "timeout"
KEYWORD_ENV = "env"
KEYWORD_START_NEW_SESSION = "start_new_session"
FIRST_PID = 4242
LEG_ARGV = ("probe-client", "--print", "a leg")
LEG_CWD_DIRNAME = "leg-cwd"
STREAM_FILENAME = "leg-stream.jsonl"
LEG_EXIT_CODE = 3
#: How long a ``NullProcess.wait`` that must still be blocked is given to return.
WAIT_PAUSE_SECONDS = 0.2
NULL_EXIT_CODE = 5


def adapter_double(*, adapter: ModuleType, name: str) -> Any:
    """A complete ``OsAdapter`` subclass named `name`, built from the loaded module; it starts nothing."""

    def spawn(self: Any, *, command: Any) -> Any:
        raise AssertionError(f"the double {name} was asked to spawn {command!r}")

    def terminate(self: Any, *, process: Any) -> None:
        raise AssertionError(f"the double {name} was asked to terminate {process!r}")

    return type(name, (adapter.OsAdapter,), {NAME_ADAPTER_NAME: name, VERB_SPAWN: spawn, VERB_TERMINATE: terminate})


def selection_probe(*, adapter: ModuleType, name: str, platforms: Tuple[str, ...], os_names: Tuple[str, ...]) -> Any:
    """A module of an adapters package, named `name`, whose ``ADAPTER`` is a double and which names `platforms` and
    `os_names`."""
    module = ModuleType(name=f"{SELECTION_PROBE}{MODULE_SEPARATOR}{name}")
    members = {
        NAME_ADAPTER: adapter_double(adapter=adapter, name=name),
        NAME_PLATFORMS: platforms,
        NAME_OS_NAMES: os_names,
    }
    vars(module).update(members)
    return module


def module_label(*, module: Any) -> str:
    """A module by its name, anything else as it shows."""
    return str(getattr(module, ATTRIBUTE_NAME, repr(module)))


def choice_problems(
    *, adapter: ModuleType, discovered: Any, choices: Sequence[Tuple[str, str, Any]], label: str
) -> List[str]:
    """How ``select_adapter`` over `discovered` differs from each of `choices` (platform, os name, module or None)."""
    problems: List[str] = []
    for platform, os_name, expected in choices:
        answer = adapter.select_adapter(discovered=discovered, platform=platform, os_name=os_name)
        if answer is not expected:
            problems.append(
                f"{label}: select_adapter chose {module_label(module=answer)} for ({platform!r}, {os_name!r}), "
                f"not {module_label(module=expected)} (design D12: PLATFORMS, then OS_NAMES, in name order)"
            )
    return problems


def shipped_problems(*, adapter: ModuleType, discovery: ModuleType, posix: ModuleType) -> List[str]:
    """The shipped adapters discover as ``null`` and ``posix`` with no failure, and ``posix`` is chosen by
    ``os.name`` alone."""
    discovered = discovery.discover(package=ADAPTERS_PACKAGE, check=adapter.check_adapter_module)
    names = [module_label(module=module) for module in discovered.modules]
    expected = [f"{fx.PACKAGE}{MODULE_SEPARATOR}{module}" for module in (NULL_MODULE, POSIX_MODULE)]
    problems = [] if names == expected else [f"the shipped adapters discover as {names}, not {expected}"]
    if discovered.failures:
        problems.append(f"the shipped adapters fail discovery: {list(discovered.failures)}")
    choices = [
        (platform, os_name, None if chosen is None else posix) for platform, os_name, chosen in SHIPPED_SELECTIONS
    ]
    return problems + choice_problems(adapter=adapter, discovered=discovered, choices=choices, label="shipped")


def test_adapter_selection(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-5.4 (AC-5.4, design D12): ``select_adapter`` answers the first module of ``discovered`` whose ``PLATFORMS``
    holds the platform, else the first whose ``OS_NAMES`` holds the os name, else None, and defaults to
    ``sys.platform`` and ``os.name``. The shipped ``null`` and ``posix`` adapters pass the adapter check; ``posix`` is
    chosen on every POSIX platform and nothing on Windows."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    package.module(name=NULL_MODULE, names=NULL_NAMES)
    posix = package.module(name=POSIX_MODULE, names=ADAPTER_MODULE_NAMES)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    probes = {
        name: selection_probe(adapter=adapter, name=name, platforms=platforms, os_names=os_names)
        for name, (platforms, os_names) in SELECTION_MODULES.items()
    }
    discovered = discovery.Discovered(modules=tuple(probes.values()), failures=())
    choices = [
        (platform, os_name, None if chosen is None else probes[chosen]) for platform, os_name, chosen in SELECTION_CASES
    ]
    problems = choice_problems(adapter=adapter, discovered=discovered, choices=choices, label="probes")
    nothing = discovery.Discovered(modules=(), failures=())
    problems += choice_problems(
        adapter=adapter, discovered=nothing, choices=[(sys.platform, os.name, None)], label="no adapter module"
    )
    by_default = adapter.select_adapter(discovered=discovered)
    explicit = adapter.select_adapter(discovered=discovered, platform=sys.platform, os_name=os.name)
    if by_default is not explicit:
        problems.append(
            f"select_adapter chose {by_default!r} by default, not sys.platform's and os.name's {explicit!r}"
        )
    problems += shipped_problems(adapter=adapter, discovery=discovery, posix=posix)
    assert not problems, LINE_FEED.join(problems)


@dataclass
class ProcessCall:
    """One call of a ``subprocess`` double: its positional and its keyword arguments."""

    arguments: Tuple[Any, ...]
    keywords: Dict[str, Any]

    def argv(self) -> Any:
        """The argument vector, given first or as ``args``."""
        return self.arguments[0] if self.arguments else self.keywords.get(KEYWORD_ARGS)


@dataclass
class ChildDouble:
    """What the ``Popen`` double answers: a child `pid` whose exit code is `returncode`, None while it runs."""

    pid: int
    returncode: Optional[int] = None

    def poll(self) -> Optional[int]:
        return self.returncode

    def wait(self, timeout: Optional[float] = None) -> int:
        assert self.returncode is not None, f"the double child {self.pid} was waited for while it runs"
        return self.returncode


class PopenDouble:
    """``subprocess.Popen`` replaced: records each call and answers a running ``ChildDouble`` of the next pid."""

    def __init__(self) -> None:
        self.calls: List[ProcessCall] = []
        self.children: List[ChildDouble] = []

    def __call__(self, *arguments: Any, **keywords: Any) -> ChildDouble:
        self.calls.append(ProcessCall(arguments=arguments, keywords=dict(keywords)))
        child = ChildDouble(pid=FIRST_PID + len(self.children))
        self.children.append(child)
        return child

    def close_streams(self) -> None:
        """Every standard output a call was given closed, as the test's own clean-up."""
        for call in self.calls:
            close = getattr(call.keywords.get(KEYWORD_STDOUT), ATTRIBUTE_CLOSE, None)
            if callable(close):
                close()


class KillpgDouble:
    """``os.killpg`` replaced: records each (group, signal) and raises `refusal` when one is set."""

    def __init__(self) -> None:
        self.calls: List[Tuple[Any, ...]] = []
        self.refusal: Optional[BaseException] = None

    def __call__(self, *arguments: Any, **keywords: Any) -> None:
        self.calls.append((*arguments, *keywords.values()))
        if self.refusal is not None:
            raise self.refusal


def refuse_popen(*arguments: Any, **keywords: Any) -> Any:
    """``subprocess.Popen`` for a row in which nothing may start."""
    raise AssertionError(f"a process was started: {arguments} {keywords}")


def stream_problems(*, stream: Any, path: Path) -> List[str]:
    """The standard output a leg was given is the file `path`, opened for binary writing."""
    name = getattr(stream, ATTRIBUTE_NAME_OF_FILE, None)
    if not isinstance(name, (str, PurePath)) or Path(name).resolve() != path.resolve():
        return [f"the leg's standard output is {stream!r}, not the file {path} (design D12)"]
    mode = str(getattr(stream, ATTRIBUTE_MODE, ""))
    writing = "b" in mode and ("w" in mode or "a" in mode)
    problems = [] if writing else [f"{path} is open in mode {mode!r}, not for binary writing (design D12)"]
    if not path.is_file():
        problems.append(f"{path} does not exist once the leg was spawned")
    return problems


def popen_call_problems(*, call: ProcessCall, command: Any) -> List[str]:
    """How the ``Popen`` call of a POSIX spawn differs from D12's: the argv as a list, the cwd, no standard input,
    standard error into standard output, a new session, no ``env``."""
    keywords = call.keywords
    problems: List[str] = []
    if call.argv() != list(command.argv) or not isinstance(call.argv(), list):
        problems.append(f"Popen was given {call.argv()!r}, not the list {list(command.argv)}")
    cwd = keywords.get(KEYWORD_CWD)
    if not isinstance(cwd, (str, PurePath)) or Path(cwd) != Path(command.cwd):
        problems.append(f"Popen was given the cwd {cwd!r}, not {command.cwd}")
    if keywords.get(KEYWORD_STDIN) != subprocess.DEVNULL:
        problems.append(f"Popen was given stdin {keywords.get(KEYWORD_STDIN)!r}, not subprocess.DEVNULL")
    if keywords.get(KEYWORD_STDERR) != subprocess.STDOUT:
        problems.append(f"Popen was given stderr {keywords.get(KEYWORD_STDERR)!r}, not subprocess.STDOUT")
    if keywords.get(KEYWORD_START_NEW_SESSION) is not True:
        problems.append(f"Popen was given start_new_session {keywords.get(KEYWORD_START_NEW_SESSION)!r}, not True")
    if KEYWORD_ENV in keywords:
        problems.append("Popen was given an env (design P-5.1: no env=)")
    return problems + stream_problems(stream=keywords.get(KEYWORD_STDOUT), path=Path(command.stream_path))


def leg_process_problems(*, adapter: ModuleType, process: Any, child: ChildDouble) -> List[str]:
    """The ``LegProcess`` a POSIX spawn answers carries the child's pid and answers its ``poll`` and ``wait``."""
    if not isinstance(process, adapter.LegProcess):
        return [f"spawn answered {process!r}, no LegProcess (design D12)"]
    problems = [] if process.pid == child.pid else [f"the LegProcess pid is {process.pid}, not {child.pid}"]
    if process.poll() is not None:
        problems.append(f"the LegProcess polls {process.poll()!r} while its child runs")
    child.returncode = LEG_EXIT_CODE
    if (process.poll(), process.wait()) != (LEG_EXIT_CODE, LEG_EXIT_CODE):
        problems.append(f"the LegProcess answers {process.poll()!r} and {process.wait()!r}, not {LEG_EXIT_CODE}")
    return problems


def termination_problems(*, os_adapter: Any, popen: PopenDouble, killpg: KillpgDouble, command: Any) -> List[str]:
    """``terminate`` sends SIGKILL to the leg's group only while ``poll`` answers None and absorbs a
    ``ProcessLookupError``; the first spawn's leg has exited already."""
    problems: List[str] = []
    if killpg.calls:
        problems.append(f"terminate of an exited leg called killpg {killpg.calls} (design D12: only while running)")
    running = os_adapter.spawn(command=command)
    os_adapter.terminate(process=running)
    expected = [(popen.children[-1].pid, getattr(signal, ATTRIBUTE_SIGKILL))]
    if killpg.calls != expected:
        problems.append(f"terminate of a running leg called killpg {killpg.calls}, not {expected}")
    gone = os_adapter.spawn(command=command)
    killpg.refusal = ProcessLookupError(f"no process group {popen.children[-1].pid}")
    try:
        os_adapter.terminate(process=gone)
    except ProcessLookupError as error:
        problems.append(f"terminate let {error!r} through (design D12: the group is gone)")
    if len(killpg.calls) != len(expected) + 1:
        problems.append(f"terminate of a leg whose group is gone called killpg {killpg.calls[len(expected) :]}")
    return problems


def test_posix_adapter_starts_a_group_and_kills_it(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.4 (AC-5.4, design D12), with ``Popen`` and ``killpg`` doubles on every platform: ``posix`` names no platform
    and the os name ``posix``; ``spawn`` calls ``Popen`` with the argv as a list, the cwd, ``stdin=DEVNULL``, standard
    output into the stream file opened for binary writing, ``stderr=STDOUT`` and ``start_new_session=True``, and
    answers a ``LegProcess`` of the child; ``terminate`` sends SIGKILL to the group only while ``poll`` answers None,
    and absorbs a ``ProcessLookupError``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    posix = package.module(name=POSIX_MODULE, names=ADAPTER_MODULE_NAMES)
    popen = PopenDouble()
    killpg = KillpgDouble()
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=popen)
    monkeypatch.setattr(target=os, name=ATTRIBUTE_KILLPG, value=killpg, raising=False)
    sigkill = getattr(signal, ATTRIBUTE_SIGKILL, SIGKILL_NUMBER)
    monkeypatch.setattr(target=signal, name=ATTRIBUTE_SIGKILL, value=sigkill, raising=False)
    problems: List[str] = []
    if (posix.PLATFORMS, posix.OS_NAMES) != ((), (POSIX_OS_NAME,)):
        problems.append(f"posix names {posix.PLATFORMS} and {posix.OS_NAMES}, not () and ('posix',) (design D12)")
    if not issubclass(posix.ADAPTER, adapter.OsAdapter):
        problems.append(f"posix.ADAPTER {posix.ADAPTER!r} is no OsAdapter")
    cwd = tmp_path / LEG_CWD_DIRNAME
    cwd.mkdir()
    command = adapter.LegCommand(argv=LEG_ARGV, cwd=cwd, stream_path=tmp_path / STREAM_FILENAME)
    os_adapter = posix.ADAPTER()
    try:
        process = os_adapter.spawn(command=command)
        if len(popen.calls) != 1:
            problems.append(f"spawn called Popen {len(popen.calls)} times, not once")
        else:
            problems += popen_call_problems(call=popen.calls[0], command=command)
            problems += leg_process_problems(adapter=adapter, process=process, child=popen.children[0])
        os_adapter.terminate(process=process)
        problems += termination_problems(os_adapter=os_adapter, popen=popen, killpg=killpg, command=command)
    finally:
        popen.close_streams()
    assert not problems, LINE_FEED.join(problems)


def null_calls_problems(*, calls: Sequence[Any], expected: Sequence[Tuple[str, Any]]) -> List[str]:
    """``NullAdapter.calls`` holds `expected` in order: each verb, and each command or process itself."""
    pairs = [tuple(call) for call in calls]
    matches = len(pairs) == len(expected) and all(
        len(pair) == 2 and pair[0] == verb and pair[1] is subject for pair, (verb, subject) in zip(pairs, expected)
    )
    return [] if matches else [f"NullAdapter.calls is {pairs}, not {list(expected)} in order (design D12)"]


def null_process_problems(*, adapter: ModuleType, null: ModuleType, processes: Sequence[Any]) -> List[str]:
    """Each spawn answered a distinct running ``NullProcess``, a ``LegProcess`` with an ``int`` pid."""
    problems = [
        f"spawn answered {process!r}, no running NullProcess with an int pid"
        for process in processes
        if not (isinstance(process, null.NullProcess) and isinstance(process, adapter.LegProcess))
        or not isinstance(process.pid, int)
        or process.poll() is not None
    ]
    if len({id(process) for process in processes}) != len(processes):
        problems.append("two spawns answered the same NullProcess")
    return problems


def null_wait_problems(*, process: Any) -> List[str]:
    """``wait`` of a ``NullProcess`` blocks until ``complete(exit_code=...)``, then answers that code, as ``poll``
    does."""
    results: List[Any] = []
    waiter = threading.Thread(target=lambda: results.append(process.wait()), daemon=True)
    waiter.start()
    waiter.join(timeout=WAIT_PAUSE_SECONDS)
    problems = [] if waiter.is_alive() else [f"NullProcess.wait returned {results} before complete"]
    process.complete(exit_code=NULL_EXIT_CODE)
    waiter.join(timeout=fx.CHILD_TIMEOUT_SECONDS)
    if waiter.is_alive() or results != [NULL_EXIT_CODE]:
        problems.append(f"after complete, NullProcess.wait answered {results}, not [{NULL_EXIT_CODE}]")
    if process.poll() != NULL_EXIT_CODE:
        problems.append(f"after complete, NullProcess.poll answers {process.poll()!r}, not {NULL_EXIT_CODE}")
    return problems


def test_null_adapter_starts_nothing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.4 (AC-5.4, design D12): ``null`` names no platform and no os name; ``NullAdapter`` starts no process,
    records each ``spawn`` and ``terminate`` in order and answers a running ``NullProcess`` per spawn, whose ``wait``
    ``complete(exit_code=...)`` ends."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    null = package.module(name=NULL_MODULE, names=NULL_NAMES)
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=refuse_popen)
    problems: List[str] = []
    if (null.PLATFORMS, null.OS_NAMES) != ((), ()):
        problems.append(f"null names {null.PLATFORMS} and {null.OS_NAMES}, not () and () (design D12)")
    if null.ADAPTER is not null.NullAdapter or not issubclass(null.NullAdapter, adapter.OsAdapter):
        problems.append(f"null.ADAPTER is {null.ADAPTER!r}, not NullAdapter, an OsAdapter")
    first_command = adapter.LegCommand(argv=LEG_ARGV, cwd=tmp_path, stream_path=tmp_path / STREAM_FILENAME)
    second_command = adapter.LegCommand(argv=LEG_ARGV[:1], cwd=tmp_path, stream_path=tmp_path / STREAM_FILENAME)
    null_adapter = null.NullAdapter()
    first = null_adapter.spawn(command=first_command)
    second = null_adapter.spawn(command=second_command)
    problems += null_process_problems(adapter=adapter, null=null, processes=(first, second))
    null_adapter.terminate(process=first)
    third = null_adapter.spawn(command=first_command)
    null_adapter.terminate(process=third)
    expected = [
        (VERB_SPAWN, first_command),
        (VERB_SPAWN, second_command),
        (VERB_TERMINATE, first),
        (VERB_SPAWN, first_command),
        (VERB_TERMINATE, third),
    ]
    problems += null_calls_problems(calls=list(null_adapter.calls), expected=expected)
    problems += null_wait_problems(process=second)
    assert not problems, LINE_FEED.join(problems)


LEGS_MODULE = "legs"
LEGS_NAMES = ("LegTable", "LegExit")
NAME_HEARTBEAT_FORMAT = "HEARTBEAT_FORMAT"
LEG_EXIT_FIELDS = ("session_id", "project", "exit_code", "ended_at")
RUNNING_FIELDS = ("session_id", "project")
FIRST_SESSION = "leg-session-1"
SECOND_SESSION = "leg-session-2"
FIRST_LEG_EXIT = 7
KILLED_LEG_EXIT = -9
#: A stamp is whole seconds, so the window it must lie in is widened by one each way.
STAMP_SLACK_SECONDS = 1


class ExitRecorder:
    """The ``on_exit`` of a ``LegTable``: records each ``LegExit`` given, positionally or by name."""

    def __init__(self) -> None:
        self.exits: List[Any] = []
        self.condition = threading.Condition()

    def __call__(self, *arguments: Any, **keywords: Any) -> None:
        with self.condition:
            self.exits.extend([*arguments, *keywords.values()])
            self.condition.notify_all()

    def wait_for(self, *, count: int) -> bool:
        """Whether `count` exits arrived within the bound."""
        with self.condition:
            return self.condition.wait_for(predicate=lambda: len(self.exits) >= count, timeout=fx.CHILD_TIMEOUT_SECONDS)


def running_problems(*, table: Any, expected: Sequence[Tuple[str, Path]], label: str) -> List[str]:
    """``running()`` lists exactly `expected`, each (session id, project)."""
    entries = list(table.running())
    incomplete = [entry for entry in entries if missing_members(value=entry, names=RUNNING_FIELDS)]
    if incomplete:
        return [f"{label}: the running entries {incomplete} lack one of {RUNNING_FIELDS} (design D12)"]
    shown = [(entry.session_id, Path(entry.project)) for entry in entries]
    return [] if shown == list(expected) else [f"{label}: running() lists {shown}, not {list(expected)}"]


def stamp_problems(*, stamp: Any, stamp_format: str, began: float, ended: float) -> List[str]:
    """`stamp` is a `stamp_format` stamp, read as UTC, between `began` and `ended`."""
    try:
        moment = datetime.strptime(str(stamp), stamp_format).replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return [f"ended_at {stamp!r} is no {stamp_format} stamp"]
    if not isinstance(stamp, str) or not began - STAMP_SLACK_SECONDS <= moment <= ended + STAMP_SLACK_SECONDS:
        return [f"ended_at {stamp!r} is not a stamp of the leg's exit, between {began} and {ended}"]
    return []


def exit_problems(
    *, legs: ModuleType, leg_exit: Any, expected: Tuple[str, Path, int], stamp_format: str, window: Tuple[float, float]
) -> List[str]:
    """`leg_exit` is the ``LegExit`` of `expected` (session id, project, exit code), stamped within `window`."""
    if not isinstance(leg_exit, legs.LegExit) or missing_members(value=leg_exit, names=LEG_EXIT_FIELDS):
        return [f"on_exit was given {leg_exit!r}, not a LegExit with {LEG_EXIT_FIELDS} (design D12)"]
    shown = (leg_exit.session_id, Path(leg_exit.project), leg_exit.exit_code)
    problems = [] if shown == expected else [f"the LegExit holds {shown}, not {expected}"]
    began, ended = window
    return problems + stamp_problems(stamp=leg_exit.ended_at, stamp_format=stamp_format, began=began, ended=ended)


def no_adapter_problems(*, legs: ModuleType, refusal: Type[BaseException], command: Any, project: Path) -> List[str]:
    """With no adapter, ``start`` raises ``NoAdapterError`` and lists nothing running."""
    recorder = ExitRecorder()
    table = legs.LegTable(adapter=None, on_exit=recorder)
    try:
        table.start(session_id=FIRST_SESSION, project=project, command=command)
    except refusal:
        return running_problems(table=table, expected=(), label="no adapter")
    return ["a LegTable with no adapter started a leg (design D12: NoAdapterError)"]


def test_leg_table_reports_each_exit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-2.2 (design D12), over ``NullAdapter``: ``start`` spawns through the adapter and lists the leg in
    ``running()``; a completed ``NullProcess`` leaves ``running()`` and reaches ``on_exit`` as ``LegExit(session_id,
    project, exit_code, ended_at)``, ``ended_at`` a ``hooklib.HEARTBEAT_FORMAT`` stamp of the exit; ``terminate``
    goes through the adapter with the leg's process; with no adapter ``start`` raises ``NoAdapterError``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    adapter = package.module(name=ADAPTER_MODULE, names=ADAPTER_NAMES)
    null = package.module(name=NULL_MODULE, names=NULL_NAMES)
    legs = package.module(name=LEGS_MODULE, names=LEGS_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_NO_ADAPTER_ERROR))
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=(NAME_HEARTBEAT_FORMAT,))
    stamp_format = hooklib.HEARTBEAT_FORMAT
    project = tmp_path / PROJECT_DIRNAME
    command = adapter.LegCommand(argv=LEG_ARGV, cwd=project, stream_path=tmp_path / STREAM_FILENAME)
    null_adapter = null.NullAdapter()
    recorder = ExitRecorder()
    table = legs.LegTable(adapter=null_adapter, on_exit=recorder)
    began = time.time()
    first = table.start(session_id=FIRST_SESSION, project=project, command=command)
    problems = subclass_problems(errors=errors, names=(NAME_NO_ADAPTER_ERROR,))
    problems += null_calls_problems(calls=list(null_adapter.calls), expected=[(VERB_SPAWN, command)])
    problems += running_problems(table=table, expected=[(FIRST_SESSION, project)], label="started")
    first.complete(exit_code=FIRST_LEG_EXIT)
    arrived = recorder.wait_for(count=1)
    window = (began, time.time())
    if not arrived:
        problems.append("on_exit was not called within the bound after the first leg completed")
    else:
        problems += running_problems(table=table, expected=(), label="exited")
        problems += exit_problems(
            legs=legs,
            leg_exit=recorder.exits[0],
            expected=(FIRST_SESSION, project, FIRST_LEG_EXIT),
            stamp_format=stamp_format,
            window=window,
        )
    second = table.start(session_id=SECOND_SESSION, project=project, command=command)
    table.terminate(session_id=SECOND_SESSION)
    calls = list(null_adapter.calls)
    if not calls or tuple(calls[-1])[0] != VERB_TERMINATE or tuple(calls[-1])[1] is not second:
        problems.append(f"terminate made the adapter calls {calls}, ending without ('terminate', the second leg)")
    second.complete(exit_code=KILLED_LEG_EXIT)
    if not recorder.wait_for(count=2) or len(recorder.exits) != 2:
        problems.append(f"on_exit got {recorder.exits}, not one exit per leg")
    problems += no_adapter_problems(legs=legs, refusal=errors.NoAdapterError, command=command, project=project)
    assert not problems, LINE_FEED.join(problems)


# --- Design D13: the WorkerRuntime interface (P-5.6) ----------------------------------------------------------------
RUNTIME_MODULE = "runtime"
RUNTIME_NAMES = ("WorkerRuntime", "LegResult", "check_runtime_module")
RUNTIME_METHODS = ("start_command", "resume_command", "read_result", "hooks_live")
NAME_CLIENT = "CLIENT"
PROBE_CLIENT = "probe-client"
#: The doubles' class names, which name no method, so a ``TypeError`` naming one names the missing method.
COMPLETE_RUNTIME = "CompleteRuntime"
INCOMPLETE_RUNTIME = "IncompleteRuntime"
LEG_RESULT_VALUES: Mapping[str, Any] = {
    "error_category": "rate-limit",
    "usage": {"input_tokens": 3, "output_tokens": 5},
    "model": "probe-model",
    "client_version": "1.0.0",
}


def runtime_double(*, runtime: ModuleType, lacking: Optional[str]) -> Any:
    """A ``WorkerRuntime`` subclass built from the loaded module, defining every D13 method but `lacking`."""

    def answer(self: Any, **arguments: Any) -> Any:
        return None

    namespace: Dict[str, Any] = {NAME_CLIENT: PROBE_CLIENT}
    namespace.update({method: answer for method in RUNTIME_METHODS if method != lacking})
    name = COMPLETE_RUNTIME if lacking is None else INCOMPLETE_RUNTIME
    return type(name, (runtime.WorkerRuntime,), namespace)


def test_runtime_requires_every_method(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-5.6 (AC-5.6, design D13): a ``WorkerRuntime`` defining every D13 method is built with no argument; one lacking
    any of them raises a ``TypeError`` naming the method; ``LegResult`` carries ``error_category``, ``usage``,
    ``model`` and ``client_version``."""
    package = fx.load_package(monkeypatch=monkeypatch)
    runtime = package.module(name=RUNTIME_MODULE, names=RUNTIME_NAMES)
    problems: List[str] = []
    try:
        runtime_double(runtime=runtime, lacking=None)()
    except TypeError as error:
        problems.append(f"a WorkerRuntime defining every method could not be built: {error}")
    for method in RUNTIME_METHODS:
        try:
            built = runtime_double(runtime=runtime, lacking=method)()
        except TypeError as error:
            if method not in str(error):
                problems.append(f"the TypeError for a runtime lacking {method} does not name it: {error}")
        else:
            problems.append(f"a WorkerRuntime lacking {method} was built: {built!r} (design P-5.6)")
    result = runtime.LegResult(**LEG_RESULT_VALUES)
    shown = {name: getattr(result, name, None) for name in LEG_RESULT_VALUES}
    if shown != dict(LEG_RESULT_VALUES):
        problems.append(f"LegResult holds {shown}, not {dict(LEG_RESULT_VALUES)}")
    assert not problems, LINE_FEED.join(problems)


# --- Design D11: the forge client (P-5.5, AC-4.2, AC-4.4) -----------------------------------------------------------
FORGE_MODULE = "forge"
FORGE_NAMES = ("ForgeClient", "IssueRecord", "select_forge", "check_forge_module")
GITHUB_MODULE = "forges.github"
NAME_FORGE = "FORGE"
NAME_WRAPPER = "WRAPPER"
NAME_FORGE_CLIENT = "FORGE_CLIENT"
GITHUB_NAMES = (NAME_FORGE, NAME_WRAPPER, NAME_FORGE_CLIENT)
FORGES_PACKAGE = f"{fx.PACKAGE}{MODULE_SEPARATOR}forges"
GITHUB_FORGE = "github"
GITHUB_WRAPPER = "github_wrapper.py"
GITLAB_WRAPPER = "gitlab_wrapper.py"
ISSUE_LIST_ARGUMENTS = ("issue", "list", "--state", "open")
FORGE_TIMEOUT = 12.5
REFUSED_EXIT = 77
REFUSED_STDERR = "the wrapper refused the origin"
ANSWER_NUMBER = "number"
ANSWER_LABELS = "labels"
ANSWER_ASSIGNEES = "assignees"
ANSWER_UPDATED_AT = "updated_at"
ANSWER_TITLE = "title"
ANSWER_BODY = "body"
LABEL_NAME = "name"
LABEL_COLOR = "color"
ASSIGNEE_LOGIN = "login"
ASSIGNEE_ID = "id"
ISSUE_RECORD_FIELDS = (ANSWER_NUMBER, ANSWER_LABELS, ANSWER_ASSIGNEES, ANSWER_UPDATED_AT)
#: What the GitHub REST API answers beyond what the cache keeps (AC-4.3), and an issue with none of it.
ISSUE_ANSWER: List[Dict[str, Any]] = [
    {
        ANSWER_NUMBER: 12,
        ANSWER_TITLE: "a title the cache never holds",
        ANSWER_BODY: "a body the cache never holds",
        ANSWER_LABELS: [{LABEL_NAME: "zeta", LABEL_COLOR: "ffffff"}, {LABEL_NAME: "alpha"}],
        ANSWER_ASSIGNEES: [{ASSIGNEE_LOGIN: "octocat", ASSIGNEE_ID: 1}, {ASSIGNEE_LOGIN: "hubot"}],
        ANSWER_UPDATED_AT: "2026-12-30T10:00:00Z",
    },
    {ANSWER_NUMBER: 7, ANSWER_LABELS: [], ANSWER_ASSIGNEES: [], ANSWER_UPDATED_AT: "2026-12-29T09:00:00Z"},
]
MARKER_CASES_OF_RUN: Mapping[str, bool] = {"marked": True, "unmarked": False}
#: Hypothesis: the strings an answer holds start with this, so a refusal that quotes one is caught.
SECRET_PREFIX = "secret-"  # pragma: allowlist secret
SECRET_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
MAX_ENTRIES = 5
MAX_NAMES = 3
MAX_ISSUE_NUMBER = 10**6

IssueSummary = Tuple[int, Tuple[str, ...], Tuple[str, ...], str]


class RunDouble:
    """``subprocess.run`` replaced: records each call and answers ``stdout``, ``stderr`` and ``returncode``, or raises
    ``failure``."""

    def __init__(self) -> None:
        self.calls: List[ProcessCall] = []
        self.stdout = ""
        self.stderr = ""
        self.returncode = 0
        self.failure: Optional[BaseException] = None

    def reset(
        self, *, stdout: str, returncode: int = 0, stderr: str = "", failure: Optional[BaseException] = None
    ) -> None:
        """No call recorded, and the next answer set."""
        self.calls = []
        self.stdout = stdout
        self.returncode = returncode
        self.stderr = stderr
        self.failure = failure

    def __call__(self, *arguments: Any, **keywords: Any) -> subprocess.CompletedProcess[str]:
        call = ProcessCall(arguments=arguments, keywords=dict(keywords))
        self.calls.append(call)
        if self.failure is not None:
            raise self.failure
        return subprocess.CompletedProcess(
            args=call.argv(), returncode=self.returncode, stdout=self.stdout, stderr=self.stderr
        )


def answer_summary(*, entry: Mapping[str, Any]) -> IssueSummary:
    """What the cache keeps of one answer entry: the number, the label names, the assignee logins, the update time."""
    labels = tuple(sorted(label[LABEL_NAME] for label in entry[ANSWER_LABELS]))
    assignees = tuple(sorted(assignee[ASSIGNEE_LOGIN] for assignee in entry[ANSWER_ASSIGNEES]))
    return (entry[ANSWER_NUMBER], labels, assignees, entry[ANSWER_UPDATED_AT])


def record_summary(*, record: Any) -> IssueSummary:
    """The same of one ``IssueRecord``, its names in sorted order."""
    return (record.number, tuple(sorted(record.labels)), tuple(sorted(record.assignees)), record.updated_at)


def records_problems(*, case: str, forge: ModuleType, records: Any, expected: Sequence[IssueSummary]) -> List[str]:
    """`records` is a tuple of frozen ``IssueRecord`` holding exactly `expected` and no title or body (AC-4.3)."""
    if not isinstance(records, tuple) or not all(isinstance(record, forge.IssueRecord) for record in records):
        return [f"{case}: open_issues answered {records!r}, not a tuple of IssueRecord (design D11)"]
    incomplete = [record for record in records if missing_members(value=record, names=ISSUE_RECORD_FIELDS)]
    if incomplete:
        return [f"{case}: the records {incomplete} lack one of {ISSUE_RECORD_FIELDS}"]
    summaries = sorted(record_summary(record=record) for record in records)
    problems = [] if summaries == sorted(expected) else [f"{case}: the records are {summaries}, not {sorted(expected)}"]
    kept = [record for record in records if hasattr(record, ANSWER_TITLE) or hasattr(record, ANSWER_BODY)]
    if kept:
        problems.append(f"{case}: the records {kept} keep a title or a body (AC-4.3)")
    for record in records[:1]:
        try:
            setattr(record, ANSWER_NUMBER, 0)
        except AttributeError:
            continue
        problems.append(f"{case}: an IssueRecord's number was set: it is not frozen (design D11)")
    return problems


def run_call_problems(*, case: str, run: RunDouble, expected: List[str], project: Path) -> List[str]:
    """The one ``subprocess.run`` call is D11's: exactly the list `expected`, the project as cwd, no standard input,
    the timeout given, no ``env``."""
    if len(run.calls) != 1:
        return [f"{case}: open_issues called subprocess.run {len(run.calls)} times, not once"]
    call = run.calls[0]
    problems = [] if call.argv() == expected else [f"{case}: the wrapper ran as {call.argv()!r}, not {expected}"]
    cwd = call.keywords.get(KEYWORD_CWD)
    if not isinstance(cwd, (str, PurePath)) or Path(cwd) != project:
        problems.append(f"{case}: the wrapper ran in {cwd!r}, not the project {project}")
    if call.keywords.get(KEYWORD_STDIN) != subprocess.DEVNULL:
        problems.append(f"{case}: the wrapper got stdin {call.keywords.get(KEYWORD_STDIN)!r}, not subprocess.DEVNULL")
    if call.keywords.get(KEYWORD_TIMEOUT) != FORGE_TIMEOUT:
        problems.append(f"{case}: the wrapper got the timeout {call.keywords.get(KEYWORD_TIMEOUT)!r}")
    if KEYWORD_ENV in call.keywords:
        problems.append(f"{case}: the wrapper was given an env (design D11: no env=)")
    return problems


def timeout_problems(*, client: Any, run: RunDouble, refusal: Type[BaseException], project: Path) -> List[str]:
    """A wrapper run that overruns its timeout raises ``ForgeCallError``."""
    expired = subprocess.TimeoutExpired(cmd=[GITHUB_WRAPPER], timeout=FORGE_TIMEOUT)
    run.reset(stdout="", failure=expired)
    try:
        answer = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
    except refusal:
        return []
    except Exception as error:
        return [f"a timed-out wrapper raised {type(error).__name__}: {error}, not ForgeCallError (design D11)"]
    return [f"a timed-out wrapper answered {answer!r}, not ForgeCallError (design D11)"]


def refused_problems(*, client: Any, run: RunDouble, refusal: Type[BaseException], project: Path) -> List[str]:
    """A wrapper exiting non-zero raises ``ForgeCallError`` carrying its exit code and standard error, even when its
    standard output is a valid answer."""
    run.reset(stdout=json.dumps(obj=ISSUE_ANSWER), returncode=REFUSED_EXIT, stderr=REFUSED_STDERR)
    try:
        answer = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
    except refusal as error:
        text = error_text(error=error)
        if names_number(text=text, number=REFUSED_EXIT) and REFUSED_STDERR in text:
            return []
        return [f"the refusal {text!r} lacks the exit code {REFUSED_EXIT} or the standard error {REFUSED_STDERR!r}"]
    except Exception as error:
        return [f"a wrapper exiting {REFUSED_EXIT} raised {type(error).__name__}: {error}, not ForgeCallError"]
    return [f"a wrapper exiting {REFUSED_EXIT} answered {answer!r}, not ForgeCallError (design D11)"]


def github_module_problems(*, forge: ModuleType, github: ModuleType) -> List[str]:
    """``forges.github`` names the GitHub forge and wrapper and a ``ForgeClient`` of that forge."""
    problems = (
        []
        if (github.FORGE, github.WRAPPER) == (GITHUB_FORGE, GITHUB_WRAPPER)
        else [
            f"forges.github names {github.FORGE!r} and {github.WRAPPER!r}, not {GITHUB_FORGE!r} and {GITHUB_WRAPPER!r}"
        ]
    )
    client_class = github.FORGE_CLIENT
    if not isinstance(client_class, type) or not issubclass(client_class, forge.ForgeClient):
        return problems + [f"forges.github.FORGE_CLIENT {client_class!r} is no ForgeClient (design D11)"]
    if getattr(client_class, NAME_FORGE, None) != GITHUB_FORGE:
        problems.append(f"FORGE_CLIENT.FORGE is {getattr(client_class, NAME_FORGE, None)!r}, not {GITHUB_FORGE!r}")
    return problems


def test_github_client_runs_the_project_wrapper(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.5 (AC-4.2, AC-5.5, design D11), with a ``subprocess.run`` double: ``open_issues`` runs the wrapper once as
    exactly ``[sys.executable, *marker_options(), <wrapper>, "issue", "list", "--state", "open"]``, the marker exactly
    while this interpreter holds it, in the project directory, with ``stdin=DEVNULL``, the timeout given and no
    ``env``, and answers a tuple of frozen ``IssueRecord`` holding each issue's number, label names, assignee logins
    and update time; a ``TimeoutExpired`` and a non-zero exit raise ``ForgeCallError``, the latter with the exit code
    and standard error."""
    package = fx.load_package(monkeypatch=monkeypatch)
    forge = package.module(name=FORGE_MODULE, names=FORGE_NAMES)
    github = package.module(name=GITHUB_MODULE, names=GITHUB_NAMES)
    errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_FORGE_CALL_ERROR))
    interpreter = package.module(name=INTERPRETER_MODULE, names=INTERPRETER_NAMES)
    problems = subclass_problems(errors=errors, names=(NAME_FORGE_CALL_ERROR,))
    problems += github_module_problems(forge=forge, github=github)
    project = tmp_path / PROJECT_DIRNAME
    project.mkdir()
    wrapper = project / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER
    run = RunDouble()
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=run)
    client = github.FORGE_CLIENT(wrapper=wrapper)
    marker = interpreter.TEST_MARKER_OPTION
    others = {name: value for name, value in dict(getattr(sys, ATTRIBUTE_XOPTIONS, {})).items() if name != marker}
    expected_records = [answer_summary(entry=entry) for entry in ISSUE_ANSWER]
    for case, marked in MARKER_CASES_OF_RUN.items():
        xoptions = {**others, marker: True} if marked else dict(others)
        monkeypatch.setattr(target=sys, name=ATTRIBUTE_XOPTIONS, value=xoptions)
        run.reset(stdout=json.dumps(obj=ISSUE_ANSWER))
        records = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
        options = [INTERPRETER_OPTION_FLAG, marker] if marked else []
        expected = [sys.executable, *options, str(wrapper), *ISSUE_LIST_ARGUMENTS]
        problems += run_call_problems(case=case, run=run, expected=expected, project=project)
        problems += records_problems(case=case, forge=forge, records=records, expected=expected_records)
    problems += timeout_problems(client=client, run=run, refusal=errors.ForgeCallError, project=project)
    problems += refused_problems(client=client, run=run, refusal=errors.ForgeCallError, project=project)
    assert not problems, LINE_FEED.join(problems)


@dataclass(frozen=True)
class AnswerCase:
    """One wrapper answer: its standard output, the summaries it parses to (None: refused), the entry index and the
    field a refusal must name (None: none to name) and every string value of the answer, which it must not name."""

    stdout: str
    expected: Optional[Tuple[IssueSummary, ...]]
    index: Optional[int]
    field: Optional[str]
    values: Tuple[str, ...]


def secret_values(*, value: Any) -> List[str]:
    """Every string of `value` that starts with ``SECRET_PREFIX``, its keys included."""
    if isinstance(value, str):
        return [value] if value.startswith(SECRET_PREFIX) else []
    if isinstance(value, dict):
        return [text for key, item in value.items() for text in secret_values(value=key) + secret_values(value=item)]
    if isinstance(value, list):
        return [text for item in value for text in secret_values(value=item)]
    return []


def valid_case(*, entries: Sequence[Mapping[str, Any]]) -> AnswerCase:
    """The answer of `entries`, all valid: it parses to their summaries."""
    summaries = tuple(sorted(answer_summary(entry=entry) for entry in entries))
    return AnswerCase(stdout=json.dumps(obj=list(entries)), expected=summaries, index=None, field=None, values=())


def refused_case(*, value: Any, index: Optional[int], field: Optional[str]) -> AnswerCase:
    """The answer of `value`, which holds one defect: the refusal names `index` and `field` where given."""
    values = tuple(secret_values(value=value))
    return AnswerCase(stdout=json.dumps(obj=value), expected=None, index=index, field=field, values=values)


def secret_texts() -> st.SearchStrategy[str]:
    """Strings no refusal may quote."""
    return st.text(alphabet=SECRET_ALPHABET, min_size=1, max_size=10).map(lambda text: f"{SECRET_PREFIX}{text}")


def issue_entries() -> st.SearchStrategy[Dict[str, Any]]:
    """Valid answer entries, with and without the members the cache does not keep."""
    labels = st.fixed_dictionaries(mapping={LABEL_NAME: secret_texts()}, optional={LABEL_COLOR: secret_texts()})
    assignees = st.fixed_dictionaries(
        mapping={ASSIGNEE_LOGIN: secret_texts()},
        optional={ASSIGNEE_ID: st.integers(min_value=1, max_value=MAX_ISSUE_NUMBER)},
    )
    return st.fixed_dictionaries(
        mapping={
            ANSWER_NUMBER: st.integers(min_value=1, max_value=MAX_ISSUE_NUMBER),
            ANSWER_LABELS: st.lists(elements=labels, max_size=MAX_NAMES),
            ANSWER_ASSIGNEES: st.lists(elements=assignees, max_size=MAX_NAMES),
            ANSWER_UPDATED_AT: secret_texts(),
        },
        optional={ANSWER_TITLE: secret_texts(), ANSWER_BODY: secret_texts()},
    )


def wrong_values(*, field: str) -> st.SearchStrategy[Any]:
    """Values `field` may not hold: for ``number`` anything but an ``int`` that is no ``bool``; for ``updated_at``
    anything but a string; for ``labels`` and ``assignees`` anything but a list of objects with a string ``name`` or
    ``login``."""
    texts = secret_texts()
    if field == ANSWER_NUMBER:
        floats = st.floats(allow_nan=False, allow_infinity=False)
        return st.one_of(st.booleans(), texts, floats, st.none(), st.lists(elements=texts, max_size=2))
    if field == ANSWER_UPDATED_AT:
        return st.one_of(st.integers(), st.none(), st.booleans(), st.lists(elements=texts, max_size=2))
    member = LABEL_NAME if field == ANSWER_LABELS else ASSIGNEE_LOGIN
    return st.one_of(
        texts,
        st.none(),
        texts.map(lambda text: {member: text}),
        st.lists(elements=texts, min_size=1, max_size=2),
        st.just([{}]),
        st.one_of(st.integers(), st.none(), st.booleans()).map(lambda value: [{member: value}]),
    )


@st.composite
def field_corrupted(draw: Callable[[st.SearchStrategy[Any]], Any]) -> AnswerCase:
    """An answer one of whose entries lacks a field or holds a wrong value in it."""
    entries = draw(st.lists(elements=issue_entries(), min_size=1, max_size=MAX_ENTRIES))
    index = draw(st.integers(min_value=0, max_value=len(entries) - 1))
    field = draw(st.sampled_from(elements=ISSUE_RECORD_FIELDS))
    corrupted = dict(entries[index])
    if draw(st.booleans()):
        del corrupted[field]
    else:
        corrupted[field] = draw(wrong_values(field=field))
    entries[index] = corrupted
    return refused_case(value=entries, index=index, field=field)


@st.composite
def entry_corrupted(draw: Callable[[st.SearchStrategy[Any]], Any]) -> AnswerCase:
    """An answer one of whose entries is no object."""
    entries: List[Any] = draw(st.lists(elements=issue_entries(), max_size=MAX_ENTRIES))
    index = draw(st.integers(min_value=0, max_value=len(entries)))
    texts = secret_texts()
    entries.insert(index, draw(st.one_of(texts, st.integers(), st.none(), st.lists(elements=texts, max_size=2))))
    return refused_case(value=entries, index=index, field=None)


def top_corrupted() -> st.SearchStrategy[AnswerCase]:
    """An answer that is no JSON list: another JSON value, or no JSON at all."""
    texts = secret_texts()
    other_json = st.one_of(texts, st.integers(), st.none(), st.dictionaries(keys=texts, values=texts, max_size=3)).map(
        lambda value: refused_case(value=value, index=None, field=None)
    )
    not_json = st.one_of(texts, st.just(NOT_JSON), st.just("")).map(
        lambda text: AnswerCase(
            stdout=text, expected=None, index=None, field=None, values=tuple(secret_values(value=text))
        )
    )
    return st.one_of(other_json, not_json)


def answer_cases() -> st.SearchStrategy[AnswerCase]:
    """Valid answers and answers holding one defect."""
    valid = st.lists(elements=issue_entries(), max_size=MAX_ENTRIES).map(lambda entries: valid_case(entries=entries))
    return st.one_of(valid, field_corrupted(), entry_corrupted(), top_corrupted())


def refusal_text_problems(*, case: AnswerCase, text: str) -> List[str]:
    """A refusal of `case` names its entry index and its field and quotes no string of the answer."""
    if case.expected is not None:
        return [f"the valid answer {case.stdout!r} was refused: {text!r}"]
    problems: List[str] = []
    if case.index is not None and not names_number(text=text, number=case.index):
        problems.append(f"the refusal {text!r} of {case.stdout!r} does not name the entry {case.index}")
    if case.field is not None and case.field not in text:
        problems.append(f"the refusal {text!r} of {case.stdout!r} does not name the field {case.field}")
    leaked = [value for value in case.values if value in text]
    if leaked:
        problems.append(f"the refusal {text!r} quotes {leaked} of the answer (design D11: never a value)")
    return problems


def answer_problems(
    *, client: Any, run: RunDouble, refusal: Type[BaseException], case: AnswerCase, project: Path
) -> List[str]:
    """How ``open_issues`` of the wrapper answer `case` differs from D11: valid parses to its summaries, any other
    raises ``ForgeAnswerError`` naming the entry's index and the field and no value."""
    run.reset(stdout=case.stdout)
    try:
        records = client.open_issues(project=project, timeout=FORGE_TIMEOUT)
    except refusal as error:
        return refusal_text_problems(case=case, text=error_text(error=error))
    except Exception as error:
        return [f"the answer {case.stdout!r} raised {type(error).__name__}: {error}, not ForgeAnswerError"]
    if case.expected is None:
        return [f"the answer {case.stdout!r} was accepted as {records!r}, not refused with ForgeAnswerError"]
    summaries = tuple(sorted(record_summary(record=record) for record in records))
    return [] if summaries == case.expected else [f"{case.stdout!r} parsed to {summaries}, not {case.expected}"]


def test_forge_answer_parser(tmp_path: Path) -> None:
    """P-5.5 (AC-5.5, design D11), Hypothesis over wrapper answers: a JSON list of objects each with an ``int`` (not
    ``bool``) ``number``, ``labels`` objects with a string ``name``, ``assignees`` objects with a string ``login`` and a
    string ``updated_at`` parses to their summaries whatever else the entries hold; an answer with one defect — no
    JSON list, an entry that is no object, a field missing or of the wrong shape — raises ``ForgeAnswerError`` naming
    the entry's index and the field, and quoting no string of the answer."""
    with pytest.MonkeyPatch.context() as patch:
        package = fx.load_package(monkeypatch=patch)
        github = package.module(name=GITHUB_MODULE, names=GITHUB_NAMES)
        errors = package.module(name=ERRORS_MODULE, names=(NAME_KEEPER_ERROR, NAME_FORGE_ANSWER_ERROR))
        assert issubclass(errors.ForgeAnswerError, errors.KeeperError), "ForgeAnswerError is no KeeperError"
        run = RunDouble()
        patch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=run)
        project = tmp_path / PROJECT_DIRNAME
        client = github.FORGE_CLIENT(wrapper=project / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER)
        refusal = errors.ForgeAnswerError
        secret = f"{SECRET_PREFIX}value"

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(case=answer_cases())
        @hypothesis.example(case=valid_case(entries=ISSUE_ANSWER))
        @hypothesis.example(
            case=refused_case(
                value=[ISSUE_ANSWER[1], {**ISSUE_ANSWER[0], ANSWER_NUMBER: True}], index=1, field=ANSWER_NUMBER
            )
        )
        @hypothesis.example(
            case=refused_case(
                value=[{**ISSUE_ANSWER[1], ANSWER_LABELS: [{LABEL_NAME: 7}]}], index=0, field=ANSWER_LABELS
            )
        )
        @hypothesis.example(case=refused_case(value=[ISSUE_ANSWER[1], ISSUE_ANSWER[1], secret], index=2, field=None))
        @hypothesis.example(case=refused_case(value={ANSWER_NUMBER: secret}, index=None, field=None))
        def the_parser(case: AnswerCase) -> None:
            problems = answer_problems(client=client, run=run, refusal=refusal, case=case, project=project)
            assert not problems, LINE_FEED.join(problems)

        the_parser()


#: Each framework root of ``select_forge``: the wrappers its ``scripts`` holds, and whether the GitHub client is due.
NO_WRAPPER_CASE = "no-wrapper"
FORGE_ROOTS: Mapping[str, Tuple[Tuple[str, ...], bool]] = {
    "github": ((GITHUB_WRAPPER,), True),
    NO_WRAPPER_CASE: ((), False),
    "gitlab": ((GITLAB_WRAPPER,), False),
    "both-wrappers-no-host": ((GITLAB_WRAPPER, GITHUB_WRAPPER), False),
}
CHECKOUT_ONLY_CASE = "github-in-the-checkout-only"
FORGE_ROOTS_DIRNAME = "forge-roots"
CHECKOUT_DIRNAME = "checkout"
EMPTY_ANSWER = "[]"


def chosen_problems(
    *, case: str, client: Any, github: ModuleType, run: RunDouble, wrapper: Optional[Path]
) -> List[str]:
    """`client` is None when `wrapper` is None, else a GitHub client that runs `wrapper`."""
    if wrapper is None:
        return [] if client is None else [f"{case}: select_forge chose {client!r}, though no GitHub wrapper applies"]
    if not isinstance(client, github.FORGE_CLIENT):
        return [f"{case}: select_forge chose {client!r}, not the GitHub client of {wrapper}"]
    run.reset(stdout=EMPTY_ANSWER)
    client.open_issues(project=wrapper.parent.parent, timeout=FORGE_TIMEOUT)
    argv = run.calls[0].argv() if run.calls else []
    return [] if str(wrapper) in list(argv) else [f"{case}: the chosen client ran {argv}, not the wrapper {wrapper}"]


def test_select_forge_matches_the_wrapper(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AC-4.4 (design D11): ``fleet_keeper.forges`` discovers ``github`` alone with no failure; ``select_forge``
    answers the GitHub client of the framework root's ``scripts/github_wrapper.py`` when ``hooklib.project_wrapper``
    chooses it, and None with no wrapper, with ``gitlab_wrapper.py`` (chosen first when no ``delivery.host`` is set)
    and with a wrapper in the checkout but not in its framework root."""
    package = fx.load_package(monkeypatch=monkeypatch)
    forge = package.module(name=FORGE_MODULE, names=FORGE_NAMES)
    github = package.module(name=GITHUB_MODULE, names=GITHUB_NAMES)
    registry = package.module(name=REGISTRY_MODULE, names=REGISTRY_NAMES)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    run = RunDouble()
    monkeypatch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=run)
    discovered = discovery.discover(package=FORGES_PACKAGE, check=forge.check_forge_module)
    names = [module_label(module=module) for module in discovered.modules]
    expected_names = [f"{fx.PACKAGE}{MODULE_SEPARATOR}{GITHUB_MODULE}"]
    problems = [] if names == expected_names else [f"fleet_keeper.forges discovers {names}, not {expected_names}"]
    if discovered.failures:
        problems.append(f"fleet_keeper.forges fails discovery: {list(discovered.failures)}")
    for case, (wrappers, chosen) in FORGE_ROOTS.items():
        root = tmp_path / FORGE_ROOTS_DIRNAME / case
        (root / fx.COPY_SCRIPTS_DIRNAME).mkdir(parents=True)
        for wrapper_name in wrappers:
            (root / fx.COPY_SCRIPTS_DIRNAME / wrapper_name).write_text(data="", encoding=TEXT_ENCODING)
        project = registry.Project(directory=root, framework_root=root, available=True)
        client = forge.select_forge(discovered=discovered, project=project)
        wrapper = root / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER if chosen else None
        problems += chosen_problems(case=case, client=client, github=github, run=run, wrapper=wrapper)
    checkout = tmp_path / FORGE_ROOTS_DIRNAME / CHECKOUT_DIRNAME
    (checkout / fx.COPY_SCRIPTS_DIRNAME).mkdir(parents=True)
    (checkout / fx.COPY_SCRIPTS_DIRNAME / GITHUB_WRAPPER).write_text(data="", encoding=TEXT_ENCODING)
    framework_root = tmp_path / FORGE_ROOTS_DIRNAME / NO_WRAPPER_CASE
    project = registry.Project(directory=checkout, framework_root=framework_root, available=True)
    client = forge.select_forge(discovered=discovered, project=project)
    problems += chosen_problems(case=CHECKOUT_ONLY_CASE, client=client, github=github, run=run, wrapper=None)
    assert not problems, LINE_FEED.join(problems)


# --- Design D2: the adapter, forge and runtime contracts (P-5.3) ----------------------------------------------------
ADAPTER_PROBE_HEADER = '''"""A throwaway adapters module of the keeper suite."""

from fleet_keeper.adapter import OsAdapter


class ProbeAdapter(OsAdapter):
    NAME = {key!r}

    def spawn(self, *, command):
        raise NotImplementedError(command)

    def terminate(self, *, process):
        raise NotImplementedError(process)


class NotAnAdapter:
    NAME = {key!r}

'''
FORGE_PROBE_HEADER = '''"""A throwaway forges module of the keeper suite."""

from fleet_keeper.forge import ForgeClient


class ProbeForgeClient(ForgeClient):
    FORGE = {key!r}

    def open_issues(self, *, project, timeout):
        raise NotImplementedError(project)


class NotAForgeClient:
    FORGE = {key!r}

'''
RUNTIME_PROBE_HEADER = '''"""A throwaway runtimes module of the keeper suite."""

from fleet_keeper.runtime import WorkerRuntime


class ProbeRuntime(WorkerRuntime):
    CLIENT = {key!r}

    def start_command(self, *, project, issue, session_id, stream_path):
        raise NotImplementedError(project)

    def resume_command(self, *, project, session_id, event, stream_path):
        raise NotImplementedError(project)

    def read_result(self, *, exit_code, stream_path):
        raise NotImplementedError(stream_path)

    def hooks_live(self, *, project, session_id):
        raise NotImplementedError(project)


class NotARuntime:
    CLIENT = {key!r}

'''
NAME_RUNTIME = "RUNTIME"
RUNTIMES_MODULE = "runtimes"
COMPLETE_PROBE_MODULE = "a_complete"
LACKING_PROBE_MODULE = "b_lacks_{member}"
WRONG_PROBE_MODULE = "c_wrong_{member}"
PROBE_KEY_TEXT = "probe-{module}"
PROBE_WRAPPER_TEXT = "{module}_wrapper.py"
CONTRACTS_ROOT_DIRNAME = "contracts-root"


@dataclass(frozen=True)
class ContractProbe:
    """A throwaway package for one D2 contract: the check's module and name, each module's source header, the members
    of a complete module (name to source expression), a wrong expression per member, and the keys a complete module
    claims (formats of ``key`` and ``wrapper``)."""

    package: str
    module: str
    check: str
    header: str
    members: Mapping[str, str]
    wrong: Mapping[str, str]
    keys: Tuple[str, ...]


CONTRACT_PROBES: Tuple[ContractProbe, ...] = (
    ContractProbe(
        package="keeper_adapter_probe",
        module=ADAPTER_MODULE,
        check="check_adapter_module",
        header=ADAPTER_PROBE_HEADER,
        members={NAME_ADAPTER: "ProbeAdapter", NAME_PLATFORMS: "()", NAME_OS_NAMES: "('posix',)"},
        wrong={NAME_ADAPTER: "NotAnAdapter", NAME_PLATFORMS: "'posix'", NAME_OS_NAMES: "('posix', 7)"},
        keys=("{key}",),
    ),
    ContractProbe(
        package="keeper_forge_probe",
        module=FORGE_MODULE,
        check="check_forge_module",
        header=FORGE_PROBE_HEADER,
        members={NAME_FORGE: "{key!r}", NAME_WRAPPER: "{wrapper!r}", NAME_FORGE_CLIENT: "ProbeForgeClient"},
        wrong={NAME_FORGE: "7", NAME_WRAPPER: "None", NAME_FORGE_CLIENT: "NotAForgeClient"},
        keys=("{key}", "{wrapper}"),
    ),
    ContractProbe(
        package="keeper_runtime_probe",
        module=RUNTIME_MODULE,
        check="check_runtime_module",
        header=RUNTIME_PROBE_HEADER,
        members={NAME_CLIENT: "{key!r}", NAME_RUNTIME: "ProbeRuntime"},
        wrong={NAME_CLIENT: "7", NAME_RUNTIME: "NotARuntime"},
        keys=("{key}",),
    ),
)


def probe_module_source(*, probe: ContractProbe, module: str, lacking: str = "", wrong: str = "") -> str:
    """A module of `probe`'s package: the complete members, but `lacking` left out and `wrong` given its wrong
    expression."""
    key = PROBE_KEY_TEXT.format(module=module)
    wrapper = PROBE_WRAPPER_TEXT.format(module=module)
    lines = [probe.header.format(key=key)]
    for member, expression in probe.members.items():
        if member == lacking:
            continue
        chosen = probe.wrong[member] if member == wrong else expression
        lines.append(f"{member} = {chosen.format(key=key, wrapper=wrapper)}\n")
    return "".join(lines)


def probe_modules(*, probe: ContractProbe) -> Dict[str, str]:
    """The complete module, and per member one lacking it and one holding a wrong value, by module name."""
    modules = {COMPLETE_PROBE_MODULE: probe_module_source(probe=probe, module=COMPLETE_PROBE_MODULE)}
    for member in probe.members:
        lacking = LACKING_PROBE_MODULE.format(member=member.lower())
        modules[lacking] = probe_module_source(probe=probe, module=lacking, lacking=member)
        wrong = WRONG_PROBE_MODULE.format(member=member.lower())
        modules[wrong] = probe_module_source(probe=probe, module=wrong, wrong=member)
    return modules


def contract_problems(
    *, discovery: ModuleType, check: Any, probe: ContractProbe, modules: Collection[str]
) -> List[str]:
    """Discovery of `probe`'s package with its check keeps the complete module alone, fails every other with a
    reason, and the check answers the complete module's keys."""
    discovered = discovery.discover(package=probe.package, check=check)
    dotted = {module: f"{probe.package}{MODULE_SEPARATOR}{module}" for module in modules}
    kept = [module_label(module=module) for module in discovered.modules]
    complete = dotted[COMPLETE_PROBE_MODULE]
    problems = [] if kept == [complete] else [f"{probe.check} kept {kept}, not {complete} alone (design D2)"]
    failed = [str(failure.module) for failure in discovered.failures]
    misses = sorted(name for module, name in dotted.items() if module != COMPLETE_PROBE_MODULE)
    if failed != misses:
        problems.append(f"{probe.check} failed {failed}, not every module missing its contract, {misses}")
    unexplained = [str(failure.module) for failure in discovered.failures if not str(failure.reason)]
    if unexplained:
        problems.append(f"{probe.check} failed {unexplained} with no reason")
    key = PROBE_KEY_TEXT.format(module=COMPLETE_PROBE_MODULE)
    wrapper = PROBE_WRAPPER_TEXT.format(module=COMPLETE_PROBE_MODULE)
    expected = {text.format(key=key, wrapper=wrapper) for text in probe.keys}
    claimed = set(check(module=sys.modules[complete])) if complete in sys.modules else set()
    if claimed != expected:
        problems.append(f"{probe.check} answers the keys {sorted(claimed)}, not {sorted(expected)} (design D2)")
    return problems


def test_package_contracts_refuse_a_miss(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """P-5.3 (AC-5.3, design D2), over throwaway packages: ``check_adapter_module``, ``check_forge_module`` and
    ``check_runtime_module`` accept a module meeting D2's contract and answer its keys (``ADAPTER.NAME``; ``FORGE``
    and ``WRAPPER``; ``CLIENT``), and refuse, so discovery skips and reports, a module lacking any one member or
    holding a wrong one: an ``ADAPTER`` that is no ``OsAdapter``, ``PLATFORMS`` or ``OS_NAMES`` that is no tuple of
    strings, a ``FORGE`` or ``WRAPPER`` that is no string, a ``FORGE_CLIENT`` that is no ``ForgeClient``, a ``CLIENT``
    that is no string, a ``RUNTIME`` that is no ``WorkerRuntime``. The shipped ``fleet_keeper.runtimes`` holds no
    runtime and fails nothing."""
    package = fx.load_package(monkeypatch=monkeypatch)
    discovery = package.module(name=DISCOVERY_MODULE, names=DISCOVERY_NAMES)
    contracts = {probe.module: package.module(name=probe.module, names=(probe.check,)) for probe in CONTRACT_PROBES}
    runtimes = package.module(name=RUNTIMES_MODULE)
    root = tmp_path / CONTRACTS_ROOT_DIRNAME
    sources = {probe.package: probe_modules(probe=probe) for probe in CONTRACT_PROBES}
    for probe in CONTRACT_PROBES:
        fx.throwaway_package(root=root, name=probe.package, modules=sources[probe.package])
        package.restore_on_undo(name=probe.package)
    monkeypatch.syspath_prepend(path=str(root))
    problems: List[str] = []
    for probe in CONTRACT_PROBES:
        check = getattr(contracts[probe.module], probe.check)
        problems += contract_problems(discovery=discovery, check=check, probe=probe, modules=sources[probe.package])
    runtime_check = contracts[RUNTIME_MODULE].check_runtime_module
    shipped = discovery.discover(package=module_label(module=runtimes), check=runtime_check)
    if shipped.modules or shipped.failures:
        problems.append(f"fleet_keeper.runtimes holds {list(shipped.modules)} and fails {list(shipped.failures)}")
    assert not problems, LINE_FEED.join(problems)


# --- Design D14: liveness (P-2.7) -----------------------------------------------------------------------------------
SNAPSHOT_MODULE = "snapshot"
SNAPSHOT_NAMES = ("liveness", "write_status", "read_status")
LIVENESS_HOOKLIB_NAMES = (
    "FLEET_FIELD_KEEPER_ID",
    "FLEET_FIELD_BEAT_AT",
    "FLEET_HEARTBEAT_STALE_SECONDS",
    NAME_HEARTBEAT_FORMAT,
)
LIVE_RUNNING = "running"
LIVE_STALE = "stale"
LIVE_STOPPED = "stopped"
LIVE_ABSENT = "absent"
FIELD_MODE = "mode"
MODE_RUNNING = "running"
MODE_SAFE = "safe"
MODE_STOPPED = "stopped"
#: The heartbeat's fields, ``hooklib.FLEET_FIELD_KEEPER_ID`` and ``FLEET_FIELD_BEAT_AT`` (the row pins them equal).
FIELD_KEEPER_ID = "keeper_id"
FIELD_BEAT_AT = "beat_at"
FIELD_PID = "pid"
BEAT_STAMP = "2026-12-31T12:00:00Z"
KEEPER_ID = "keeper-4242-0001"


def beat(*, keeper_id: Any = KEEPER_ID, beat_at: Any = BEAT_STAMP) -> Dict[str, Any]:
    """A heartbeat's content: ``keeper_id`` and ``beat_at``."""
    return {FIELD_KEEPER_ID: keeper_id, FIELD_BEAT_AT: beat_at}


def liveness_cases(*, stale_seconds: int) -> List[Tuple[str, Any, Optional[Dict[str, Any]], int, str]]:
    """Each case: its name, the heartbeat (None: no file), the snapshot (None: none), ``now`` as seconds after the
    beat, and the liveness due (design D14, the gates' checks 8 and 9)."""
    stopped = {FIELD_MODE: MODE_STOPPED}
    return [
        ("a beat now", beat(), None, 0, LIVE_RUNNING),
        ("a beat at the bound before now", beat(), None, stale_seconds, LIVE_RUNNING),
        ("a beat at the bound after now", beat(), None, -stale_seconds, LIVE_RUNNING),
        ("a beat past the bound before now", beat(), None, stale_seconds + 1, LIVE_STALE),
        ("a beat past the bound after now", beat(), None, -stale_seconds - 1, LIVE_STALE),
        ("a beat with other members", {**beat(), FIELD_PID: FIRST_PID}, None, 0, LIVE_RUNNING),
        ("a beat beside a stopped snapshot", beat(), stopped, 0, LIVE_RUNNING),
        ("an empty keeper_id", beat(keeper_id=""), None, 0, LIVE_STALE),
        ("an empty beat_at", beat(beat_at=""), None, 0, LIVE_STALE),
        ("no keeper_id", {FIELD_BEAT_AT: BEAT_STAMP}, None, 0, LIVE_STALE),
        ("a keeper_id that is no string", beat(keeper_id=7), None, 0, LIVE_STALE),
        ("a beat_at that is no stamp", beat(beat_at="yesterday"), None, 0, LIVE_STALE),
        ("a beat_at of another format", beat(beat_at="2026-12-31 12:00:00"), None, 0, LIVE_STALE),
        ("a heartbeat that is no object", [KEEPER_ID, BEAT_STAMP], None, 0, LIVE_STALE),
        ("a stale beat beside a stopped snapshot", beat(), stopped, stale_seconds + 1, LIVE_STALE),
        ("no heartbeat, a stopped snapshot", None, stopped, 0, LIVE_STOPPED),
        ("no heartbeat, a running snapshot", None, {FIELD_MODE: MODE_RUNNING}, 0, LIVE_ABSENT),
        ("no heartbeat, a safe snapshot", None, {FIELD_MODE: MODE_SAFE}, 0, LIVE_ABSENT),
        ("no heartbeat, no snapshot", None, None, 0, LIVE_ABSENT),
    ]


def test_liveness_follows_the_gates(monkeypatch: pytest.MonkeyPatch) -> None:
    """P-2.7 (AC-2.7, design D14): ``liveness`` answers ``running`` for a heartbeat whose ``keeper_id`` and ``beat_at``
    are non-empty strings and whose ``beat_at`` parses with ``hooklib.HEARTBEAT_FORMAT`` within
    ``hooklib.FLEET_HEARTBEAT_STALE_SECONDS`` of ``now`` either way, ``stale`` for any other heartbeat, ``stopped`` with
    no heartbeat and a ``mode: stopped`` snapshot, and ``absent`` otherwise."""
    package = fx.load_package(monkeypatch=monkeypatch)
    snapshot = package.module(name=SNAPSHOT_MODULE, names=SNAPSHOT_NAMES)
    hooklib = package.hooks_module(name=fx.HOOKLIB, names=LIVENESS_HOOKLIB_NAMES)
    fields = (hooklib.FLEET_FIELD_KEEPER_ID, hooklib.FLEET_FIELD_BEAT_AT)
    assert fields == (FIELD_KEEPER_ID, FIELD_BEAT_AT), (
        f"the heartbeat fields are {fields}, not the ones the cases write"
    )
    beat_time = datetime.strptime(BEAT_STAMP, hooklib.HEARTBEAT_FORMAT).replace(tzinfo=timezone.utc).timestamp()
    problems: List[str] = []
    for case, heartbeat, status, offset, expected in liveness_cases(
        stale_seconds=hooklib.FLEET_HEARTBEAT_STALE_SECONDS
    ):
        answer = snapshot.liveness(heartbeat=heartbeat, status=status, now=beat_time + offset)
        if answer != expected:
            problems.append(f"{case}: liveness answered {answer!r}, not {expected!r} (design D14)")
    assert not problems, LINE_FEED.join(problems)


# --- Design D15: the status snapshot --------------------------------------------------------------------------------
SNAPSHOT_DIRNAME = "snapshots"
UNREADABLE_SNAPSHOTS: Mapping[str, str] = {
    "no JSON": NOT_JSON,
    "a list": json.dumps(obj=[MODE_RUNNING]),
    "a string": json.dumps(obj=MODE_RUNNING),
}


#: A snapshot holding every field of D15's table, as the file holds it; ``status_sample`` sets its ``mode``.
STATUS_SAMPLE_TEXT = """{
  "format": 1, "keeper_id": "keeper-4242-0001", "pid": 4242, "copy": "/copies/main", "release": "v2026.12.31",
  "started_at": "2026-12-31T12:00:00Z", "mode": "running", "failing_ticks": 0, "healthy_ticks": 2,
  "conditions": ["PAUSE"],
  "last_tick": {
    "started_at": "2026-12-31T12:00:00Z", "ended_at": "2026-12-31T12:00:07Z", "forge_pass": true,
    "outcome": "healthy", "stages": [{"stage": "forge-pass", "class": "observe", "result": "ran"}], "errors": []
  },
  "last_forge_pass_at": "2026-12-31T12:00:00Z", "adapter": null, "discovery_failures": [], "skipped_records": [],
  "projects": [
    {"directory": "/checkouts/alpha", "available": true, "forge": "github", "state": "ok", "open_issues": 2,
     "fleet_runs": 0, "reason": ""}
  ],
  "legs": [{"session_id": "leg-session-1", "project": "/checkouts/alpha", "pid": 4243}],
  "idle": false
}"""


def status_sample(*, mode: str) -> Dict[str, Any]:
    """The snapshot of ``STATUS_SAMPLE_TEXT`` in `mode`."""
    sample: Dict[str, Any] = json.loads(s=STATUS_SAMPLE_TEXT)
    sample[FIELD_MODE] = mode
    return sample


def written_problems(*, snapshot: ModuleType, path: Path, status: Dict[str, Any], label: str) -> List[str]:
    """``write_status`` writes `status` to `path` as JSON and answers True; ``read_status`` answers it back."""
    written = snapshot.write_status(path=path, status=status)
    if written is not True:
        return [f"{label}: write_status answered {written!r}, not True"]
    held = json.loads(s=path.read_text(encoding=TEXT_ENCODING)) if path.is_file() else None
    problems = [] if held == status else [f"{label}: {path} holds {held}, not {status}"]
    read = snapshot.read_status(path=path)
    if read != status:
        problems.append(f"{label}: read_status answered {read!r}, not what was written")
    return problems


def test_status_snapshot_round_trips(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """D15 (AC-2.7): ``read_status`` answers None with no file; ``write_status`` writes the snapshot as JSON, a second
    write replacing the first, and answers True, and ``read_status`` answers what was written; a file that is no JSON
    object reads as None; a write onto a non-empty directory answers False."""
    package = fx.load_package(monkeypatch=monkeypatch)
    snapshot = package.module(name=SNAPSHOT_MODULE, names=SNAPSHOT_NAMES)
    directory = tmp_path / SNAPSHOT_DIRNAME
    directory.mkdir()
    path = directory / STATUS_FILENAME
    absent = snapshot.read_status(path=path)
    problems = [] if absent is None else [f"read_status answered {absent!r} with no file, not None"]
    problems += written_problems(snapshot=snapshot, path=path, status=status_sample(mode=MODE_RUNNING), label="first")
    problems += written_problems(snapshot=snapshot, path=path, status=status_sample(mode=MODE_STOPPED), label="second")
    for case, text in UNREADABLE_SNAPSHOTS.items():
        path.write_text(data=text, encoding=TEXT_ENCODING)
        read = snapshot.read_status(path=path)
        if read is not None:
            problems.append(f"{case}: read_status answered {read!r}, not None")
    blocked = directory / CONFIG_FILENAME
    blocked.mkdir()
    (blocked / STATUS_FILENAME).write_text(data="{}", encoding=TEXT_ENCODING)
    refused = snapshot.write_status(path=blocked, status=status_sample(mode=MODE_RUNNING))
    if refused is not False:
        problems.append(f"write_status onto the non-empty directory {blocked} answered {refused!r}, not False")
    assert not problems, LINE_FEED.join(problems)
