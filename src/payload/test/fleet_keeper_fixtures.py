"""Shared fixtures of the keeper suite (issue #107, design § Testing Strategy "Unit tests", ``tasks.md`` § Every wave).

Loaded by path (``importlib.util.spec_from_file_location``) and registered in ``sys.modules`` under its own name, as
``test_framework_installer_lock.py`` ``_load_fixtures`` loads ``framework_installer_fixtures.py``; never collected,
since its name matches no ``test_*.py`` pattern. It holds no test and imports only the standard library and pytest at
module level. A module a later issue adds to one of the keeper's discovered packages brings its own test module, which
loads this one the same way (design § Testing Strategy).

Loading the keeper: ``load_package(monkeypatch=...)`` takes the ``pytest.MonkeyPatch`` of the calling row (the
``monkeypatch`` fixture, or for a Hypothesis row the ``pytest.MonkeyPatch.context()`` it opens in its own body). It
asserts that ``fleet_keeper/__init__.py`` under ``src/payload/scripts`` is a file, puts ``src/payload/scripts`` and
``src/hooks`` first on ``sys.path``, sets aside each cached ``fleet_keeper`` (or submodule), ``hooklib`` or
``supervisor`` module imported from another directory, and imports the package. When the monkeypatch is undone, every
``sys.modules`` entry of those names is as it was before the call: an entry set aside is back, and a module first
imported since, absent before, is gone (``watch_modules``). ``Package.module(name=..., names=...)`` imports one keeper
module, and ``Package.hooks_module(name=..., names=...)`` ``hooklib`` or ``supervisor`` from ``src/hooks``, each
asserting the file, the file it was imported from and each name a row reads, as ``framework_installer_fixtures``
``import_checked`` does.

Copies and packages under ``tmp_path``:

* ``hooks_copy(root=..., directories=...)``: a copy root with an empty ``scripts/`` and each hooks directory
  ``directories`` names (``CLAUDE_HOOKS``, ``KIRO_HOOKS``, relative to the root), holding the named files copied from
  ``src/hooks/``, or for ``FOREIGN_HOOKLIB`` a ``hooklib.py`` that is not this checkout's (design D3).
* ``throwaway_package(root=..., name=..., modules=...)``: ``<root>/<name>/``, a package of the given module sources for
  discovery (design D2); ``write_module`` adds one more module to it. ``Package.restore_on_undo(name=...)`` puts the
  package's ``sys.modules`` entries back as they were when the monkeypatch is undone.
* ``set_aside_modules(monkeypatch=..., names=...)``: the named modules and their submodules removed from
  ``sys.modules`` until the monkeypatch is undone, which restores every entry, a name absent before included (P-5.2).
"""

from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path
from types import ModuleType
from typing import Callable, Collection, Dict, Mapping, Sequence, Tuple

import pytest

# --- Where the keeper and the hooks live ----------------------------------------------------------------------------
PAYLOAD_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_ROOT / "scripts"
HOOKS_DIR = PAYLOAD_ROOT.parent / "hooks"
PACKAGE = "fleet_keeper"
PACKAGE_DIR = SCRIPTS_DIR / PACKAGE
INIT_MODULE = "__init__"
SCRIPT_SUFFIX = ".py"
INIT_FILENAME = f"{INIT_MODULE}{SCRIPT_SUFFIX}"
PACKAGE_INIT = PACKAGE_DIR / INIT_FILENAME
MODULE_SEPARATOR = "."
ATTRIBUTE_FILE = "__file__"
#: The two hooks modules the keeper imports by name once ``installed_hooks.load`` placed them (design D3).
HOOKLIB = "hooklib"
SUPERVISOR = "supervisor"
HOOKS_MODULES: Tuple[str, ...] = (HOOKLIB, SUPERVISOR)
#: The module names ``load_package`` watches: the package, its submodules, and the hooks modules.
KEEPER_MODULE_ROOTS: Tuple[str, ...] = (PACKAGE, *HOOKS_MODULES)
#: The key of the one entry a ``watch_modules`` hook holds.
UNDO_KEY = "restore"

MISSING_PACKAGE = f"{PACKAGE_INIT} is not a file: the keeper package is not written yet (issue #107, design D1)"
MISSING_MODULE = "{path} is not a file: {module} is not written yet (issue #107, design § Components)"
FOREIGN_MODULE = "{module} was imported from {loaded}, not from {path}"
UNDEFINED_NAME = "{module} defines no {name} (issue #107, design § Components)"
NOT_A_HOOKS_MODULE = "{name} is not one of the hooks modules the keeper imports, {modules} (design D3)"
MISSING_HOOKS_FILE = "{path} is not a file of the hooks to copy"

# --- A copy root (design D3) ----------------------------------------------------------------------------------------
#: The copy-relative hooks directories of the two hosts, `hooklib.CLAUDE` and `hooklib.KIRO` `hooks_dir`.
CLAUDE_HOOKS = ".claude/hooks"
KIRO_HOOKS = ".kiro/hooks-bin"
COPY_SCRIPTS_DIRNAME = "scripts"
HOOKLIB_FILE = f"{HOOKLIB}{SCRIPT_SUFFIX}"
SUPERVISOR_FILE = f"{SUPERVISOR}{SCRIPT_SUFFIX}"
#: Both files a complete hooks directory holds.
COMPLETE_HOOKS: Tuple[str, ...] = (HOOKLIB_FILE, SUPERVISOR_FILE)
#: The name ``hooks_copy`` reads as "a ``hooklib.py`` that is not this checkout's": no file of ``src/hooks`` has it.
FOREIGN_HOOKLIB = "foreign hooklib"
FOREIGN_HOOKLIB_SOURCE = (
    '"""A hooklib of another framework: it defines none of the names the keeper reads."""\n\nFOREIGN = True\n'
)
TEXT_ENCODING = "utf-8"
THROWAWAY_INIT_SOURCE = '"""A throwaway package of the keeper suite."""\n'


# --- Restoring sys.modules ------------------------------------------------------------------------------------------


def is_under(*, name: str, roots: Collection[str]) -> bool:
    """`name` is one of `roots` or a submodule of one."""
    return any(name == root or name.startswith(f"{root}{MODULE_SEPARATOR}") for root in roots)


class UndoHook(Dict[str, bool]):
    """A one-entry mapping that ``monkeypatch.setitem`` fills: undoing that setitem deletes the entry, which runs
    `action`. It is how a restore joins the undo of a monkeypatch the caller owns."""

    def __init__(self, *, action: Callable[[], None]) -> None:
        super().__init__()
        self.action = action

    def __delitem__(self, key: str) -> None:
        super().__delitem__(key)
        self.action()


class ModuleSnapshot:
    """The ``sys.modules`` entries of `roots` and their submodules as they are when it is taken."""

    def __init__(self, *, roots: Tuple[str, ...]) -> None:
        self.roots = roots
        self.entries: Dict[str, ModuleType] = {
            name: module for name, module in list(sys.modules.items()) if is_under(name=name, roots=roots)
        }

    def restore(self) -> None:
        """Every entry of `roots` back as it was: each one taken put back, each one absent then removed."""
        for name in [name for name in list(sys.modules) if is_under(name=name, roots=self.roots)]:
            if name not in self.entries:
                del sys.modules[name]
        sys.modules.update(self.entries)


def watch_modules(*, monkeypatch: pytest.MonkeyPatch, roots: Sequence[str]) -> ModuleSnapshot:
    """A snapshot of the entries of `roots`, restored when `monkeypatch` is undone. Undo runs the setitems of a
    monkeypatch in reverse, so a hook registered before the caller's own changes to ``sys.modules`` runs after their
    undo and leaves the snapshot's state."""
    snapshot = ModuleSnapshot(roots=tuple(roots))
    monkeypatch.setitem(dic=UndoHook(action=snapshot.restore), name=UNDO_KEY, value=True)
    return snapshot


def set_aside_modules(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str]) -> None:
    """Each of `names` and its submodules out of ``sys.modules`` until `monkeypatch` is undone, which puts every entry
    of them back as it was, a name absent before included (design P-5.2)."""
    watch_modules(monkeypatch=monkeypatch, roots=names)
    for name in [name for name in list(sys.modules) if is_under(name=name, roots=names)]:
        monkeypatch.delitem(dic=sys.modules, name=name)


# --- Loading the keeper ---------------------------------------------------------------------------------------------


def home_of(*, name: str) -> Path:
    """The directory the module `name` must come from: the package's for the keeper, ``src/hooks`` for the hooks."""
    return PACKAGE_DIR if is_under(name=name, roots=(PACKAGE,)) else HOOKS_DIR


def loaded_from(*, module: ModuleType, directory: Path) -> bool:
    """`module` was imported from a file under `directory`."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    if not isinstance(location, str):
        return False
    return directory.resolve() in Path(location).resolve().parents


def import_checked(*, module_name: str, path: Path, names: Sequence[str]) -> ModuleType:
    """`module_name`, asserted to be imported from `path`, with each of `names` asserted defined."""
    assert path.is_file(), MISSING_MODULE.format(path=path, module=module_name)
    module = importlib.import_module(name=module_name)
    loaded = Path(str(getattr(module, ATTRIBUTE_FILE, ""))).resolve()
    assert loaded == path.resolve(), FOREIGN_MODULE.format(module=module_name, loaded=loaded, path=path)
    for name in names:
        assert hasattr(module, name), UNDEFINED_NAME.format(module=module_name, name=name)
    return module


def module_path(*, directory: Path, name: str) -> Path:
    """The file of the module `name`, dotted relative to the package in `directory`: ``<a>/<b>.py``, or for a
    subpackage ``<a>/<b>/__init__.py``."""
    base = directory.joinpath(*name.split(sep=MODULE_SEPARATOR))
    package_init = base / INIT_FILENAME
    if package_init.is_file():
        return package_init
    return base.parent / f"{base.name}{SCRIPT_SUFFIX}"


class Package:
    """The keeper package imported from ``src/payload/scripts``, its modules and the hooks modules on demand."""

    def __init__(self, *, package: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
        self.package = package
        self.monkeypatch = monkeypatch

    def module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        """``fleet_keeper.<name>``, from this checkout's package directory, with each of `names` defined."""
        return import_checked(
            module_name=f"{PACKAGE}{MODULE_SEPARATOR}{name}",
            path=module_path(directory=PACKAGE_DIR, name=name),
            names=names,
        )

    def hooks_module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        """``hooklib`` or ``supervisor`` from this checkout's ``src/hooks``, with each of `names` defined."""
        assert name in HOOKS_MODULES, NOT_A_HOOKS_MODULE.format(name=name, modules=HOOKS_MODULES)
        return import_checked(module_name=name, path=HOOKS_DIR / f"{name}{SCRIPT_SUFFIX}", names=names)

    def restore_on_undo(self, *, name: str) -> None:
        """The module `name` and its submodules back in ``sys.modules`` as they are now, once the monkeypatch is
        undone (a throwaway package's)."""
        watch_modules(monkeypatch=self.monkeypatch, roots=(name,))


def load_package(*, monkeypatch: pytest.MonkeyPatch) -> Package:
    """The keeper package, imported from ``src/payload/scripts`` with that directory and ``src/hooks`` first on
    ``sys.path`` until `monkeypatch` is undone; a cached keeper or hooks module from another directory is set aside
    until then, and every ``sys.modules`` entry of them is restored then, a name absent now included."""
    assert PACKAGE_INIT.is_file(), MISSING_PACKAGE
    watch_modules(monkeypatch=monkeypatch, roots=KEEPER_MODULE_ROOTS)
    monkeypatch.syspath_prepend(path=str(HOOKS_DIR))
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))
    for name, module in list(sys.modules.items()):
        if is_under(name=name, roots=KEEPER_MODULE_ROOTS) and not loaded_from(
            module=module, directory=home_of(name=name)
        ):
            monkeypatch.delitem(dic=sys.modules, name=name)
    package = import_checked(module_name=PACKAGE, path=PACKAGE_INIT, names=())
    return Package(package=package, monkeypatch=monkeypatch)


# --- Copies and throwaway packages under tmp_path -------------------------------------------------------------------


def copy_hooks_file(*, directory: Path, name: str) -> None:
    """`name` copied from ``src/hooks`` into `directory`, or for ``FOREIGN_HOOKLIB`` a ``hooklib.py`` of another
    framework written there."""
    if name == FOREIGN_HOOKLIB:
        (directory / HOOKLIB_FILE).write_text(data=FOREIGN_HOOKLIB_SOURCE, encoding=TEXT_ENCODING)
        return
    source = HOOKS_DIR / name
    assert source.is_file(), MISSING_HOOKS_FILE.format(path=source)
    shutil.copyfile(src=source, dst=directory / name)


def hooks_copy(*, root: Path, directories: Mapping[str, Sequence[str]]) -> Path:
    """The copy root `root`: an empty ``scripts/``, and each hooks directory of `directories` (relative to `root`)
    holding its named files (design D3). Answers `root`."""
    (root / COPY_SCRIPTS_DIRNAME).mkdir(parents=True, exist_ok=True)
    for relative, names in directories.items():
        directory = root / relative
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            copy_hooks_file(directory=directory, name=name)
    return root


def write_module(*, directory: Path, module: str, source: str) -> Path:
    """``<directory>/<module>.py`` holding `source`."""
    path = directory / f"{module}{SCRIPT_SUFFIX}"
    path.write_text(data=source, encoding=TEXT_ENCODING)
    return path


def throwaway_package(*, root: Path, name: str, modules: Mapping[str, str]) -> Path:
    """``<root>/<name>/``, a package holding one ``<module>.py`` per entry of `modules` (module name to source) and an
    ``__init__.py`` (the ``__init__`` entry, else a docstring alone); `root` is what a row puts on ``sys.path``."""
    directory = root / name
    directory.mkdir(parents=True, exist_ok=True)
    for module, source in {INIT_MODULE: THROWAWAY_INIT_SOURCE, **modules}.items():
        write_module(directory=directory, module=module, source=source)
    return directory
