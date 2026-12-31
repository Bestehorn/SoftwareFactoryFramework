"""Discovery of the keeper's pluggable modules (issue #107, design D2; AC-5.3).

The keeper's subcommands, tick stages, OS adapters, forge clients and worker runtimes are the modules of five
sub-packages of ``fleet_keeper`` (``commands``, ``stages``, ``adapters``, ``forges``, ``runtimes``), found by being in
the package's directory, as ``hooks.py`` ``discover_gates`` finds ``gate_*.py`` and ``github_wrapper.py``
``_discover_command_modules`` finds its subcommand modules. A later issue adds its module to one of these packages and
edits no core module.

``discover(*, package, check)`` imports the package named ``package`` (a dotted name), drops the import system's
cached directory listings with ``importlib.invalidate_caches()`` so a module written after an earlier ``discover`` in
this process is found by the next, and lists the package's modules with ``pkgutil.iter_modules`` over its
``__path__``. A name starting with ``PRIVATE_MODULE_PREFIX`` is never imported (the precedent of
``github_wrapper.py`` ``PRIVATE_MODULE_PREFIX``: a package's private helper, which its public modules import). Every
other module is imported by its dotted name, in name order, and handed to ``check``.

``check(module=...)`` is the package's module contract (the table of design D2): it raises when the module misses the
contract and otherwise answers the keys the module claims, a tuple of strings (``COMMAND``, ``STAGE``,
``ADAPTER.NAME``, ``FORGE`` and ``WRAPPER``, ``CLIENT``). An ``Exception`` raised by the import or by the check
becomes a ``DiscoveryFailure`` whose ``reason`` is the exception's type and message, and the module is skipped. A
module claiming a key that a module earlier in name order holds fails with a reason starting ``duplicate``, and is
skipped too, so the earlier module keeps the key. Each failure is logged at WARNING (design § Operability) and listed
in ``Discovered.failures``; the status snapshot carries them (design D15).

A failure to import the package itself is not a module's failure: the exception propagates to the caller, because a
keeper whose own package cannot be imported has nothing to discover.
"""

from __future__ import annotations

import importlib
import logging
import pkgutil
from dataclasses import dataclass
from types import ModuleType
from typing import Dict, List, Optional, Protocol, Sequence, Tuple

#: A module whose name starts with this is the package's private helper and is never imported by discovery.
PRIVATE_MODULE_PREFIX = "_"
MODULE_SEPARATOR = "."
#: The reason of a module claiming a key that a module earlier in name order holds.
DUPLICATE_REASON = "duplicate"
DUPLICATE_DETAIL = "{reason}: the key {key!r} is held by {holder}"
EXCEPTION_REASON = "{kind}: {message}"
LOG_FAILURE = "discovery of %s skipped %s: %s"

logger = logging.getLogger(name=__name__)


class ModuleCheck(Protocol):
    """A package's module contract: raises when `module` misses it, else answers the keys `module` claims."""

    def __call__(self, *, module: ModuleType) -> Tuple[str, ...]:
        """The keys `module` claims; raises an ``Exception`` when `module` misses the contract."""
        ...


@dataclass(frozen=True)
class DiscoveryFailure:
    """One module discovery skipped: the package name given to ``discover``, the module's dotted name and why."""

    package: str
    module: str
    reason: str


@dataclass(frozen=True)
class Discovered:
    """What ``discover`` found in one package: the modules kept and the failures, each in name order."""

    modules: Tuple[ModuleType, ...]
    failures: Tuple[DiscoveryFailure, ...]


def module_names(*, package: ModuleType) -> List[str]:
    """The names of `package`'s modules that do not start with ``PRIVATE_MODULE_PREFIX``, each once, in name order."""
    found = {info.name for info in pkgutil.iter_modules(path=package.__path__)}
    return sorted(name for name in found if not name.startswith(PRIVATE_MODULE_PREFIX))


def exception_reason(*, error: Exception) -> str:
    """The reason of a failure `error` caused: its type and its message."""
    return EXCEPTION_REASON.format(kind=type(error).__name__, message=error)


def duplicate_reason(*, keys: Sequence[str], holders: Dict[str, str]) -> Optional[str]:
    """The ``duplicate`` reason when one of `keys` is held already (`holders` maps a key to the dotted name of the
    module holding it), else None."""
    for key in keys:
        holder = holders.get(key)
        if holder is not None:
            return DUPLICATE_DETAIL.format(reason=DUPLICATE_REASON, key=key, holder=holder)
    return None


def discover(*, package: str, check: ModuleCheck) -> Discovered:
    """Every module of the package named `package` whose name does not start with ``PRIVATE_MODULE_PREFIX``,
    imported in name order and kept when `check` accepts it and none of its keys is held already; every other one is
    a ``DiscoveryFailure`` of the import's or the check's exception, or of the ``duplicate`` key (design D2)."""
    package_module = importlib.import_module(name=package)
    importlib.invalidate_caches()
    kept: List[ModuleType] = []
    failures: List[DiscoveryFailure] = []
    holders: Dict[str, str] = {}
    for name in module_names(package=package_module):
        dotted = f"{package}{MODULE_SEPARATOR}{name}"
        try:
            module = importlib.import_module(name=dotted)
            keys = tuple(check(module=module))
        except Exception as error:
            reason: Optional[str] = exception_reason(error=error)
        else:
            reason = duplicate_reason(keys=keys, holders=holders)
        if reason is not None:
            logger.warning(LOG_FAILURE, package, dotted, reason)
            failures.append(DiscoveryFailure(package=package, module=dotted, reason=reason))
            continue
        for key in keys:
            holders[key] = dotted
        kept.append(module)
    return Discovered(modules=tuple(kept), failures=tuple(failures))
