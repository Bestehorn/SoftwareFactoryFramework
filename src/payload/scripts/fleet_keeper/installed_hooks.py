"""The installed hooks of the keeper's own copy (issue #107, AC-5.2, design D3).

``load(scripts_dir=...)`` finds the hooks directory of the copy whose ``scripts`` directory holds the running
``fleet.py`` and imports ``hooklib`` and ``supervisor`` from it, so the keeper's code and its hooks come from one copy.
The copy root is ``scripts_dir.parent``; the candidates, in the order tried, are:

1. ``HOOKS_CANDIDATES`` under the copy root: ``.claude/hooks``, then ``.kiro/hooks-bin``. They are the ``hooks_dir``
   of ``hooklib.CLAUDE`` and ``hooklib.KIRO``, repeated as constants because ``hooklib`` is not importable before this
   module has placed it; a unit test pins them equal.
2. ``src/hooks`` of the repository when ``scripts_dir`` is the repository's ``src``, ``payload``, ``scripts`` (the
   product layout, ``product_hooks_dir``), used by the unit tests and by a run from this repository's sources.

The first candidate holding both ``hooklib.py`` and ``supervisor.py`` is resolved and inserted into ``sys.path`` right
after ``scripts_dir`` (first when ``sys.path`` does not hold it); ``importlib.import_module`` loads ``hooklib`` and
then ``supervisor``. Each module's ``__file__`` must resolve into that directory, ``hooklib`` must define every name of
``REQUIRED_HOOKLIB_NAMES`` (the ``hooklib`` names design D4 to D14 have the core read) and ``supervisor`` every name of
``REQUIRED_SUPERVISOR_NAMES``. ``hooklib`` is checked before ``supervisor`` is imported, so a foreign ``hooklib`` is
refused before ``supervisor`` runs against it. Otherwise ``HooksImportError`` names the directory, or every candidate
when none holds both files. A refusal takes the inserted ``sys.path`` entry out again and puts the ``sys.modules``
entries of both modules back as they were.

``InstalledHooks(directory, hooklib, supervisor)`` reaches stages as ``TickContext.hooks`` (design D7). Standard
library only; the module imports neither ``hooklib`` nor ``supervisor`` by name.
"""

from __future__ import annotations

import importlib
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import List, Mapping, Optional, Tuple

from fleet_keeper.errors import HooksImportError

logger = logging.getLogger(name=__name__)

# --- The two hooks modules (design D3) ------------------------------------------------------------------------------
HOOKLIB_MODULE = "hooklib"
SUPERVISOR_MODULE = "supervisor"
#: The modules in the order ``load`` imports them.
HOOKS_MODULES: Tuple[str, ...] = (HOOKLIB_MODULE, SUPERVISOR_MODULE)
MODULE_SUFFIX = ".py"
#: The files a complete hooks directory holds.
HOOKS_FILES: Tuple[str, ...] = tuple(f"{name}{MODULE_SUFFIX}" for name in HOOKS_MODULES)
ATTRIBUTE_FILE = "__file__"

# --- The candidates (design D3) -------------------------------------------------------------------------------------
#: ``hooklib.CLAUDE.hooks_dir`` and ``hooklib.KIRO.hooks_dir``, relative to the copy root.
CLAUDE_HOOKS_DIR = ".claude/hooks"
KIRO_HOOKS_DIR = ".kiro/hooks-bin"
HOOKS_CANDIDATES: Tuple[str, ...] = (CLAUDE_HOOKS_DIR, KIRO_HOOKS_DIR)
#: The last parts of ``scripts_dir`` in the product layout, and the hooks directory beside ``payload`` there.
PRODUCT_SCRIPTS_PARTS: Tuple[str, ...] = ("src", "payload", "scripts")
PRODUCT_HOOKS_DIRNAME = "hooks"

# --- What the keeper reads of the hooks (design D3) -----------------------------------------------------------------
#: The ``hooklib`` names the core reads: D4 host paths and the registry, D6 the release markers, D7 the heartbeat, D8
#: and D14 its staleness, D10 the run files, D11 the project's wrapper.
REQUIRED_HOOKLIB_NAMES: Tuple[str, ...] = (
    "FLEET_DIRNAME",
    "FLEET_HOST_DIRNAME",
    "HostRootUnavailableError",
    "default_host_root",
    "fleet_heartbeat_path",
    "framework_root",
    "write_json_atomic",
    "HOSTS",
    "local_marker",
    "marker_tag",
    "release_tag_key",
    "FLEET_FIELD_BEAT_AT",
    "FLEET_FIELD_KEEPER_ID",
    "FLEET_TICK_DEADLINE_SECONDS",
    "HEARTBEAT_FORMAT",
    "utc_stamp",
    "FLEET_HEARTBEAT_FIELDS",
    "FLEET_HEARTBEAT_STALE_SECONDS",
    "ORCHESTRATOR_DIRNAME",
    "RESUME_FILENAME",
    "RUNS_DIRNAME",
    "STATE_MODE",
    "STATE_PARKED_ON",
    "STATE_PHASE",
    "STATE_SESSION_ID",
    "StateCache",
    "agent_state_dir",
    "mode_is_fleet",
    "project_wrapper",
)
#: The ``supervisor`` names a stage calls (design D3).
REQUIRED_SUPERVISOR_NAMES: Tuple[str, ...] = ("judge",)
REQUIRED_NAMES: Mapping[str, Tuple[str, ...]] = {
    HOOKLIB_MODULE: REQUIRED_HOOKLIB_NAMES,
    SUPERVISOR_MODULE: REQUIRED_SUPERVISOR_NAMES,
}

# --- Messages -------------------------------------------------------------------------------------------------------
LIST_SEPARATOR = ", "
NO_COMPLETE_CANDIDATE = "no hooks directory of this copy holds both {files}; the candidates are {candidates}"
IMPORT_FAILED = "{directory}: importing {module} failed with {kind}: {error}"
FOREIGN_LOCATION = "{directory}: {module} was imported from {location}, not from this directory"
MISSING_NAMES = "{directory}: {module} is not this framework's, it defines no {names}"
LOG_LOADED = "hooks loaded from %s"


@dataclass(frozen=True)
class InstalledHooks:
    """The hooks the keeper runs with: the directory chosen, resolved, and the two modules imported from it."""

    directory: Path
    hooklib: ModuleType
    supervisor: ModuleType


def product_hooks_dir(*, scripts_dir: Path) -> Optional[Path]:
    """The repository's ``src/hooks`` when `scripts_dir` resolves to its ``src``, ``payload``, ``scripts``, else
    None (design D3, candidate 2)."""
    resolved = scripts_dir.resolve()
    if resolved.parts[-len(PRODUCT_SCRIPTS_PARTS) :] != PRODUCT_SCRIPTS_PARTS:
        return None
    return resolved.parent.parent / PRODUCT_HOOKS_DIRNAME


def hooks_candidates(*, scripts_dir: Path) -> Tuple[Path, ...]:
    """Every hooks directory `load` tries for the copy of `scripts_dir`, in order (design D3)."""
    copy_root = scripts_dir.parent
    candidates: List[Path] = [copy_root / relative for relative in HOOKS_CANDIDATES]
    product = product_hooks_dir(scripts_dir=scripts_dir)
    if product is not None:
        candidates.append(product)
    return tuple(candidates)


def is_complete(*, directory: Path) -> bool:
    """`directory` holds both ``hooklib.py`` and ``supervisor.py``."""
    return all((directory / name).is_file() for name in HOOKS_FILES)


def path_position(*, scripts_dir: Path) -> int:
    """The index right after `scripts_dir`'s first entry in ``sys.path``, as given or resolved; 0 without one."""
    spellings = {str(scripts_dir), str(scripts_dir.resolve())}
    for index, entry in enumerate(sys.path):
        if entry in spellings:
            return index + 1
    return 0


def import_checked(*, module_name: str, candidate: Path, directory: Path) -> ModuleType:
    """`module_name` imported by name, refused unless its file lies in `directory` (`candidate`, resolved) and it
    defines every name of its ``REQUIRED_NAMES`` entry."""
    try:
        module = importlib.import_module(name=module_name)
    except Exception as error:  # the import runs the copy's code: any failure of it refuses the copy
        message = IMPORT_FAILED.format(directory=candidate, module=module_name, kind=type(error).__name__, error=error)
        raise HooksImportError(message=message) from error
    location = getattr(module, ATTRIBUTE_FILE, None)
    if not isinstance(location, str) or Path(location).resolve().parent != directory:
        message = FOREIGN_LOCATION.format(directory=candidate, module=module_name, location=location)
        raise HooksImportError(message=message)
    missing = [name for name in REQUIRED_NAMES[module_name] if not hasattr(module, name)]
    if missing:
        message = MISSING_NAMES.format(directory=candidate, module=module_name, names=LIST_SEPARATOR.join(missing))
        raise HooksImportError(message=message)
    return module


def undo_load(*, position: int, entry: str, before: Mapping[str, Optional[ModuleType]]) -> None:
    """The ``sys.path`` entry `entry` inserted at `position` taken out, and each hooks module's ``sys.modules`` entry
    back to `before` (absent where it held None)."""
    if position < len(sys.path) and sys.path[position] == entry:
        del sys.path[position]
    for name, module in before.items():
        if module is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = module


def load_from(*, candidate: Path, scripts_dir: Path) -> InstalledHooks:
    """The hooks of the complete `candidate`, placed on ``sys.path`` right after `scripts_dir` and imported (D3)."""
    directory = candidate.resolve()
    entry = str(directory)
    position = path_position(scripts_dir=scripts_dir)
    before = {name: sys.modules.get(name) for name in HOOKS_MODULES}
    sys.path.insert(position, entry)
    importlib.invalidate_caches()
    try:
        hooklib = import_checked(module_name=HOOKLIB_MODULE, candidate=candidate, directory=directory)
        supervisor = import_checked(module_name=SUPERVISOR_MODULE, candidate=candidate, directory=directory)
    except HooksImportError:
        undo_load(position=position, entry=entry, before=before)
        raise
    return InstalledHooks(directory=directory, hooklib=hooklib, supervisor=supervisor)


def load(*, scripts_dir: Path) -> InstalledHooks:
    """The hooks of the copy whose ``scripts`` directory is `scripts_dir`, from the first complete candidate (design
    D3); ``HooksImportError`` names that candidate when its hooks are refused, or every candidate when none is
    complete."""
    candidates = hooks_candidates(scripts_dir=scripts_dir)
    for candidate in candidates:
        if is_complete(directory=candidate):
            hooks = load_from(candidate=candidate, scripts_dir=scripts_dir)
            logger.debug(LOG_LOADED, hooks.directory)
            return hooks
    named = [str(candidate) for candidate in candidates]
    message = NO_COMPLETE_CANDIDATE.format(
        files=LIST_SEPARATOR.join(HOOKS_FILES), candidates=LIST_SEPARATOR.join(named)
    )
    raise HooksImportError(message=message, details=named)
