"""The installer engine's plan categories (issue #168, design § Data flow "``make_plan``" and ``plan`` step 4, D11;
AC-4.5, AC-4.6).

``make_plan`` names the paths an update from the locked release to a target release touches, each in one
``Category``, and leaves every other path unnamed (AC-4.6). Its inputs are the project's ``lock.Lock``, the state of
each path (``same``, ``differs`` or ``missing``, the plain ``str`` values of ``project.STATE_*``) and the target
release's ``release.ReleaseFile`` objects:

1. A locked path that is missing or differs is ``changed since install``.
2. A locked path that is ``same`` is ``replace`` when the target keeps it with a different digest, ``remove`` when the
   target lacks it, and unnamed when the digests are equal.
3. A target path that is not locked is ``add`` when no file is there, and ``changed since install`` when one is.

The target's installed content is compared with the lock by ``checksums.digest`` (D11), never by its source path, and
the lock's ``left_to_merge`` takes no part: AC-4.5 and AC-4.6 speak of installed content only. ``Plan.entries`` names
each path once, ordered by category in ``Category``'s order (the order ``plan`` prints) and then by path.

Standard library only, and pure (design § Components): no process, no git runner and no file. ``lock.Lock`` and
``release.ReleaseFile`` are read for their fields alone, so they are imported for the type checker only.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Dict, FrozenSet, Iterable, Mapping, Optional, Tuple

from framework_installer.checksums import digest
from framework_installer.errors import InstallerError

if TYPE_CHECKING:
    from framework_installer.lock import Lock
    from framework_installer.release import ReleaseFile

# --- A path's state (design § Data flow, `plan` step 3; the values of `project.STATE_*`) ----------------------------
STATE_SAME = "same"
STATE_DIFFERS = "differs"
STATE_MISSING = "missing"
STATE_WORDS: FrozenSet[str] = frozenset({STATE_SAME, STATE_DIFFERS, STATE_MISSING})


# --- The plan -------------------------------------------------------------------------------------------------------


class Category(enum.Enum):
    """The category of a path the plan names (AC-4.5); the definition order is the order `plan` prints them in."""

    REPLACE = "replace"
    ADD = "add"
    REMOVE = "remove"
    CHANGED_SINCE_INSTALL = "changed since install"


#: Each category's place in print order (§ Data flow, `plan` step 4).
PRINT_ORDER: Mapping[Category, int] = MappingProxyType({category: rank for rank, category in enumerate(Category)})


@dataclass(frozen=True)
class PlanEntry:
    """One path the plan names: its `category` and its install `path`."""

    category: Category
    path: str


@dataclass(frozen=True)
class Plan:
    """The answer of `make_plan`: its `entries`, each path once, ordered by category and then by path."""

    entries: Tuple[PlanEntry, ...]


# --- The categories (§ Data flow "`make_plan`") ---------------------------------------------------------------------


def state_of(*, states: Mapping[str, str], path: str) -> str:
    """The state word `states` gives `path`; a path with none, or with a word that is not a state, raises."""
    state = states.get(path)
    if state is None or state not in STATE_WORDS:
        raise InstallerError(message=f"the plan has the state {state!r} for {path!r}, not one of {sorted(STATE_WORDS)}")
    return state


def locked_category(*, state: str, recorded: str, target: Optional[ReleaseFile]) -> Optional[Category]:
    """The category of a path the lock records with the digest `recorded`, whose file is in `state`, where the target
    holds `target` (None: no file); None when the path is unnamed (AC-4.6)."""
    if state != STATE_SAME:
        return Category.CHANGED_SINCE_INSTALL
    if target is None:
        return Category.REMOVE
    if digest(data=target.content) != recorded:
        return Category.REPLACE
    return None


def added_category(*, state: str) -> Category:
    """The category of a target path the lock does not record, where the project's file is in `state`."""
    return Category.ADD if state == STATE_MISSING else Category.CHANGED_SINCE_INSTALL


def _print_position(entry: PlanEntry) -> Tuple[int, str]:
    """An entry's place in print order: its category's place, then its path."""
    return PRINT_ORDER[entry.category], entry.path


def make_plan(*, lock: Lock, states: Mapping[str, str], target: Iterable[ReleaseFile]) -> Plan:
    """The plan from `lock` to the target release's files `target` (one per install path, in any order), where
    `states` gives the state of every path `lock.files` records and of every target path it does not."""
    target_files: Dict[str, ReleaseFile] = {file.install_path: file for file in target}
    categories: Dict[str, Category] = {}
    for path in lock.files:
        category = locked_category(
            state=state_of(states=states, path=path), recorded=lock.digests[path], target=target_files.get(path)
        )
        if category is not None:
            categories[path] = category
    for path in target_files:
        if path not in lock.files:
            categories[path] = added_category(state=state_of(states=states, path=path))
    entries = [PlanEntry(category=category, path=path) for path, category in categories.items()]
    return Plan(entries=tuple(sorted(entries, key=_print_position)))
