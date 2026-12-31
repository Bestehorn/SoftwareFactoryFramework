"""The OS adapter interface and its choice (issue #107, AC-5.4, design D12 and D2's adapter check).

A leg is a worker process the keeper starts and watches. Every OS-specific step of it sits behind this interface, so
the keeper itself is not a program of one operating system:

* ``LegCommand(argv=..., cwd=..., stream_path=...)``: what a worker runtime asks to start (design D13), the argument
  vector, the working directory and the file its standard output and standard error stream into.
* ``LegProcess`` (abstract): a started leg, its ``pid``, ``wait()`` answering its exit code once it exits and
  ``poll()`` answering it, or None while it runs.
* ``OsAdapter`` (abstract): ``NAME`` (its discovery key), ``spawn(*, command)`` answering a ``LegProcess``, and
  ``terminate(*, process)``, which ends the leg with everything it started. An adapter is built with no argument.

The adapters are the modules of ``fleet_keeper.adapters``, found by ``discovery.discover`` with
``check_adapter_module``, D2's contract: ``ADAPTER`` a concrete subclass of ``OsAdapter`` whose ``NAME`` is a
non-empty string, and ``PLATFORMS`` and ``OS_NAMES`` tuples of strings. The check answers the key ``(ADAPTER.NAME,)``
and raises a ``KeeperError`` naming the module and the member it misses, so discovery skips and reports that module
(``KeeperError`` itself: ``errors`` names no subclass for a contract miss). ``required_member``, ``class_member``,
``text_member`` and ``texts_member`` are the member checks D2's checks of this chain share; ``runtime``'s check uses
them too.

``select_adapter(*, discovered, platform, os_name)`` answers the first module of ``discovered.modules``, which are in
name order, whose ``PLATFORMS`` holds ``platform``, else the first whose ``OS_NAMES`` holds ``os_name``, else None:
no adapter serves this platform, the status snapshot shows none and ``legs.LegTable.start`` raises
``NoAdapterError``. ``platform`` and ``os_name`` left None read ``sys.platform`` and ``os.name`` when called. K1 ships
``adapters/posix.py`` (the os name ``posix``) and ``adapters/null.py`` (no platform, no os name, for tests); A1 #111
adds ``adapters/windows.py``. Standard library only, Python 3.9.
"""

from __future__ import annotations

import inspect
import os
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import ClassVar, Optional, Tuple, cast

from fleet_keeper.discovery import Discovered
from fleet_keeper.errors import KeeperError

# --- D2's adapter contract --------------------------------------------------------------------------------------------
MEMBER_ADAPTER = "ADAPTER"
MEMBER_PLATFORMS = "PLATFORMS"
MEMBER_OS_NAMES = "OS_NAMES"
#: The class attribute of an adapter that is its discovery key.
ATTRIBUTE_NAME = "NAME"
#: The names of the methods a class leaves abstract (``abc``).
ATTRIBUTE_ABSTRACT_METHODS = "__abstractmethods__"
#: The members ``select_adapter`` reads, in the order it reads them: a platform match wins over an os-name match.
SELECTION_MEMBERS: Tuple[str, ...] = (MEMBER_PLATFORMS, MEMBER_OS_NAMES)

# --- Messages of a contract miss --------------------------------------------------------------------------------------
MEMBER_SEPARATOR = "."
LIST_SEPARATOR = ", "
MISSING_MEMBER = "{owner} defines no {member}"
NOT_A_SUBCLASS = "{owner}.{member} is {value!r}, no subclass of {base}"
ABSTRACT_CLASS = "{owner}.{member} {value} cannot be built: it leaves {methods} abstract"
NOT_A_TEXT = "{owner}.{member} is no non-empty string"
NOT_TEXTS = "{owner}.{member} is no tuple of strings"


@dataclass(frozen=True)
class LegCommand:
    """What starts a leg: the argument vector `argv`, the working directory `cwd`, and `stream_path`, the file its
    standard output and standard error stream into (design D12)."""

    argv: Tuple[str, ...]
    cwd: Path
    stream_path: Path


class LegProcess(ABC):
    """A started leg: its process id, its exit code once it exits (design D12)."""

    @property
    @abstractmethod
    def pid(self) -> int:
        """The leg's process id."""

    @abstractmethod
    def wait(self) -> int:
        """The leg's exit code, once it has exited; blocks until then."""

    @abstractmethod
    def poll(self) -> Optional[int]:
        """The leg's exit code, or None while it runs."""


class OsAdapter(ABC):
    """How legs start and end on one operating system (design D12). A subclass sets ``NAME``, its discovery key, and
    is built with no argument."""

    NAME: ClassVar[str]

    @abstractmethod
    def spawn(self, *, command: LegCommand) -> LegProcess:
        """`command` started as a leg."""

    @abstractmethod
    def terminate(self, *, process: LegProcess) -> None:
        """The leg `process` ended with everything it started; a leg that has exited already is left alone."""


def owner_name(*, module: ModuleType) -> str:
    """The dotted name of `module`, as a contract miss names it."""
    return module.__name__


def required_member(*, module: ModuleType, member: str) -> object:
    """`module`'s `member`; raises ``KeeperError`` naming both when `module` defines none."""
    if not hasattr(module, member):
        raise KeeperError(message=MISSING_MEMBER.format(owner=owner_name(module=module), member=member))
    value: object = getattr(module, member)
    return value


def class_member(*, module: ModuleType, member: str, base: type) -> type:
    """`module`'s `member`, a subclass of `base` that can be built; raises ``KeeperError`` naming the module and the
    member otherwise."""
    value = required_member(module=module, member=member)
    owner = owner_name(module=module)
    if not isinstance(value, type) or not issubclass(value, base):
        raise KeeperError(message=NOT_A_SUBCLASS.format(owner=owner, member=member, value=value, base=base.__name__))
    if inspect.isabstract(object=value):
        methods = LIST_SEPARATOR.join(sorted(getattr(value, ATTRIBUTE_ABSTRACT_METHODS, ())))
        raise KeeperError(message=ABSTRACT_CLASS.format(owner=owner, member=member, value=value, methods=methods))
    return value


def text_member(*, owner: str, member: str, value: object) -> str:
    """`value`, the member `member` of `owner`, when it is a non-empty string; raises ``KeeperError`` otherwise."""
    if not isinstance(value, str) or not value:
        raise KeeperError(message=NOT_A_TEXT.format(owner=owner, member=member))
    return value


def texts_member(*, module: ModuleType, member: str) -> Tuple[str, ...]:
    """`module`'s `member`, a tuple of strings (empty allowed); raises ``KeeperError`` naming both otherwise."""
    value = required_member(module=module, member=member)
    if not isinstance(value, tuple) or not all(isinstance(item, str) for item in value):
        raise KeeperError(message=NOT_TEXTS.format(owner=owner_name(module=module), member=member))
    return cast(Tuple[str, ...], value)


def check_adapter_module(*, module: ModuleType) -> Tuple[str, ...]:
    """D2's adapter contract: `module`'s ``ADAPTER`` is a concrete ``OsAdapter`` whose ``NAME`` is a non-empty
    string, its ``PLATFORMS`` and ``OS_NAMES`` are tuples of strings. Answers ``(ADAPTER.NAME,)``; raises
    ``KeeperError`` naming the module and the member it misses."""
    adapter_class = class_member(module=module, member=MEMBER_ADAPTER, base=OsAdapter)
    owner = f"{owner_name(module=module)}{MEMBER_SEPARATOR}{MEMBER_ADAPTER}"
    name = text_member(owner=owner, member=ATTRIBUTE_NAME, value=getattr(adapter_class, ATTRIBUTE_NAME, None))
    for member in SELECTION_MEMBERS:
        texts_member(module=module, member=member)
    return (name,)


def select_adapter(
    *, discovered: Discovered, platform: Optional[str] = None, os_name: Optional[str] = None
) -> Optional[ModuleType]:
    """The adapter module of `discovered` for `platform` and `os_name` (``sys.platform`` and ``os.name`` when None):
    the first in name order whose ``PLATFORMS`` holds `platform`, else the first whose ``OS_NAMES`` holds `os_name`,
    else None (design D12)."""
    wanted = {
        MEMBER_PLATFORMS: sys.platform if platform is None else platform,
        MEMBER_OS_NAMES: os.name if os_name is None else os_name,
    }
    for member in SELECTION_MEMBERS:
        for module in discovered.modules:
            if wanted[member] in getattr(module, member):
                return module
    return None
