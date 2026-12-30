"""The installer engine's plan categories (issue #168, design § Data flow "``make_plan``" and ``plan`` step 4, D11;
AC-4.5, AC-4.6), per ownership class (issue #170, design D5; AC-1.3, AC-2.1, AC-2.2, AC-3.1, AC-3.4, AC-5.1, AC-5.2,
AC-6.1, AC-6.2, AC-7.3, UB-3).

``make_plan`` names the paths an update from the locked release to a target release touches, each in one
``Category``, and leaves every other path unnamed (AC-4.6). Its inputs are the project's ``lock.Lock``, the state of
each path (``same``, ``differs`` or ``missing``, the plain ``str`` values of ``project.STATE_*``) and the target
release's ``release.ReleaseFile`` objects, and three with empty defaults (D5): ``backups``, the tolerant paths whose
Kiro backup matches the recorded digest (D8); ``unapplied``, the paths with an overlay that does not apply (D7); and
``structured``, each judged structured path's ``structured.StructuredOutcome`` (D4).

A locked path's class is ``lock.class_of(path)`` (AC-1.3), a target path the lock does not record has its
``ReleaseFile``'s ``file_class``, and each class but ``structured`` is a ``ClassRule`` of ``RULES``. D5 "Precedence":

1. ``project``: no category (AC-5.2);
2. ``seeded`` with a file at the path: no category (AC-5.1);
3. any other path in ``unapplied``: ``changed since install`` (AC-7.3);
4. then the class rule. ``ManagedRule`` (``managed``, and a path with no class: #168's categories, UB-3):

   * a locked path that is missing or differs is ``changed since install``; one that is ``same`` is ``replace`` when
     the target keeps it with a different digest, ``remove`` when the target lacks it, and unnamed when the digests
     are equal;
   * a target path that is not locked is ``add`` when no file is there, and ``changed since install`` when one is.

   ``MergedRule`` names a locked path that differs ``merge``, unnamed when the target's digest is the recorded one and
   ``changed since install`` when the target lacks it; a missing one is ``changed since install`` (AC-3.1, AC-3.4).
   ``TolerantRule`` names a locked path that differs and is in ``backups`` ``remove`` when the target lacks it, else
   ``replace`` (AC-6.1). ``SeededRule`` names a path with no file ``add`` when the target holds it (AC-5.1).
   ``ProjectRule`` names nothing. A structured path takes its D4 outcome's category: ``merge``, ``changed since
   install`` or none (AC-4.2).

The target's installed content is compared with the lock by ``checksums.digest`` (D11), never by its source path, and
the lock's ``left_to_merge`` takes no part: AC-4.5 and AC-4.6 speak of installed content only. ``Plan.entries`` names
each path once, ordered by category in ``Category``'s order (the order ``plan`` prints) and then by path.

Standard library only, and pure (design § Components): no process, no git runner and no file. ``lock.Lock``,
``release.ReleaseFile`` and ``structured.StructuredOutcome`` are read for their fields alone, so they are imported for
the type checker only.
"""

from __future__ import annotations

import abc
import enum
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Collection, Dict, FrozenSet, Iterable, Mapping, Optional, Tuple

from framework_installer.checksums import digest
from framework_installer.errors import InstallerError
from framework_installer.ownership import (
    CLASS_MANAGED,
    CLASS_MERGED,
    CLASS_PROJECT,
    CLASS_SEEDED,
    CLASS_TOLERANT,
)
from framework_installer.structured import CATEGORY_CHANGED_SINCE_INSTALL, CATEGORY_MERGE

if TYPE_CHECKING:
    from framework_installer.lock import Lock
    from framework_installer.release import ReleaseFile
    from framework_installer.structured import StructuredOutcome

# --- A path's state (design § Data flow, `plan` step 3; the values of `project.STATE_*`) ----------------------------
STATE_SAME = "same"
STATE_DIFFERS = "differs"
STATE_MISSING = "missing"
STATE_WORDS: FrozenSet[str] = frozenset({STATE_SAME, STATE_DIFFERS, STATE_MISSING})


# --- The plan -------------------------------------------------------------------------------------------------------


class Category(enum.Enum):
    """The category of a path the plan names (AC-4.5); the definition order is the order `plan` prints them in, with
    `merge` after `remove` and before `changed since install` (issue #170 D5, AC-3.1)."""

    REPLACE = "replace"
    ADD = "add"
    REMOVE = "remove"
    MERGE = "merge"
    CHANGED_SINCE_INSTALL = "changed since install"


#: Each category's place in print order (§ Data flow, `plan` step 4).
PRINT_ORDER: Mapping[Category, int] = MappingProxyType({category: rank for rank, category in enumerate(Category)})
#: The category of each word a structured path's D4 outcome may give (`structured.CATEGORY_*`).
OUTCOME_CATEGORIES: Mapping[str, Category] = MappingProxyType(
    {CATEGORY_MERGE: Category.MERGE, CATEGORY_CHANGED_SINCE_INSTALL: Category.CHANGED_SINCE_INSTALL}
)
#: The empty defaults of `make_plan`'s `backups` and `unapplied` (D5: every call written before them stays valid).
NO_PATHS: FrozenSet[str] = frozenset()
#: The empty default of `make_plan`'s `structured`.
NO_OUTCOMES: Mapping[str, StructuredOutcome] = MappingProxyType({})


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


# --- The rules per class (design D5 "Precedence", "The rules") ------------------------------------------------------


@dataclass(frozen=True)
class LockedPath:
    """A path the lock records in `files`: its file's `state`, its `recorded` digest (`R`), the target's file there
    (`target`, None when the target does not install it: no `T`), and whether it is `restored`, in `backups` (D8)."""

    state: str
    recorded: str
    target: Optional[ReleaseFile]
    restored: bool


class ClassRule(abc.ABC):
    """The plan's rule for one ownership class (design D5): "Precedence" steps 1 to 3, then the class's row of
    "The rules", for a locked path and for a target path the lock does not record. None is an unnamed path."""

    def keeps(self, *, state: str) -> bool:
        """D5 "Precedence" steps 1 and 2: whether the class leaves a path whose file is in `state` unnamed, before
        `unapplied` is read; only `project` and `seeded` do."""
        return False

    @abc.abstractmethod
    def locked(self, *, path: LockedPath) -> Optional[Category]:
        """The class's category for the locked path `path` (D5 column "Locked path")."""

    @abc.abstractmethod
    def added(self, *, state: str) -> Optional[Category]:
        """The class's category for a target path the lock does not record, whose file is in `state` (D5 column
        "Target path the lock does not record")."""

    def planned_locked(self, *, path: LockedPath, unapplied: bool) -> Optional[Category]:
        """The category of the locked path `path`, by D5 "Precedence" in its order; `unapplied`: an overlay of the
        path does not apply (D7)."""
        if self.keeps(state=path.state):
            return None
        if unapplied:
            return Category.CHANGED_SINCE_INSTALL
        return self.locked(path=path)

    def planned_added(self, *, state: str, unapplied: bool) -> Optional[Category]:
        """The category of a target path the lock does not record, whose file is in `state`, by D5 "Precedence" in
        its order."""
        if self.keeps(state=state):
            return None
        if unapplied:
            return Category.CHANGED_SINCE_INSTALL
        return self.added(state=state)


class ManagedRule(ClassRule):
    """`managed`, and a path the lock records no class for (D5 row "managed (and no class)", AC-2.1, AC-2.2, UB-3):
    #168's categories."""

    def locked(self, *, path: LockedPath) -> Optional[Category]:
        return locked_category(state=path.state, recorded=path.recorded, target=path.target)

    def added(self, *, state: str) -> Optional[Category]:
        return added_category(state=state)


class MergedRule(ManagedRule):
    """`merged` (D5 row "merged", AC-3.1, AC-3.4): `same` as managed; `missing` is `changed since install`; `differs`
    is `changed since install` with no `T`, unnamed when `T` matches `R`, else `merge`."""

    def locked(self, *, path: LockedPath) -> Optional[Category]:
        if path.state == STATE_SAME:
            return super().locked(path=path)
        if path.state == STATE_MISSING or path.target is None:
            return Category.CHANGED_SINCE_INSTALL
        if digest(data=path.target.content) == path.recorded:
            return None
        return Category.MERGE


class TolerantRule(ManagedRule):
    """`tolerant` (D5 row "tolerant"): `differs` and in `backups` is `remove` with no `T`, else `replace` (AC-6.1);
    otherwise as managed (AC-6.2)."""

    def locked(self, *, path: LockedPath) -> Optional[Category]:
        if path.state == STATE_DIFFERS and path.restored:
            return Category.REMOVE if path.target is None else Category.REPLACE
        return super().locked(path=path)


class SeededRule(ClassRule):
    """`seeded` (D5 row "seeded", AC-5.1): a file at the path is unnamed whatever the target holds ("Precedence" step
    2); with no file, `add` when the target installs the path, else unnamed."""

    def keeps(self, *, state: str) -> bool:
        return state != STATE_MISSING

    def locked(self, *, path: LockedPath) -> Optional[Category]:
        if path.state != STATE_MISSING or path.target is None:
            return None
        return Category.ADD

    def added(self, *, state: str) -> Optional[Category]:
        return Category.ADD if state == STATE_MISSING else None


class ProjectRule(ClassRule):
    """`project` (D5 row "project", "Precedence" step 1, AC-5.2): never named."""

    def keeps(self, *, state: str) -> bool:
        return True

    def locked(self, *, path: LockedPath) -> Optional[Category]:
        return None

    def added(self, *, state: str) -> Optional[Category]:
        return None


#: Each class's rule (D5); `structured` is planned from the D4 outcomes (`structured_category`).
RULES: Mapping[str, ClassRule] = MappingProxyType(
    {
        CLASS_MANAGED: ManagedRule(),
        CLASS_MERGED: MergedRule(),
        CLASS_TOLERANT: TolerantRule(),
        CLASS_SEEDED: SeededRule(),
        CLASS_PROJECT: ProjectRule(),
    }
)


def rule_of(*, file_class: str, path: str) -> ClassRule:
    """The rule of the class `file_class` of the file path `path`; a class `RULES` holds no rule for raises."""
    rule = RULES.get(file_class)
    if rule is None:
        raise InstallerError(message=f"the plan has the class {file_class!r} for {path!r}, not one of {sorted(RULES)}")
    return rule


def structured_category(
    *, file_class: str, outcome: StructuredOutcome, unapplied: bool, path: str
) -> Optional[Category]:
    """The category of the judged structured path `path`, whose lock class is `file_class` and whose D4 outcome is
    `outcome` (D5 row "structured", AC-4.2), by "Precedence" in its order; an outcome word that is neither `merge` nor
    `changed since install` raises."""
    if file_class == CLASS_PROJECT:
        return None
    if unapplied:
        return Category.CHANGED_SINCE_INSTALL
    if outcome.category is None:
        return None
    category = OUTCOME_CATEGORIES.get(outcome.category)
    if category is None:
        words = sorted(OUTCOME_CATEGORIES)
        raise InstallerError(message=f"the plan has the outcome {outcome.category!r} for {path!r}, not one of {words}")
    return category


def _print_position(entry: PlanEntry) -> Tuple[int, str]:
    """An entry's place in print order: its category's place, then its path."""
    return PRINT_ORDER[entry.category], entry.path


def _locked_categories(
    *,
    lock: Lock,
    states: Mapping[str, str],
    target_files: Mapping[str, ReleaseFile],
    backups: Collection[str],
    unapplied: Collection[str],
) -> Dict[str, Optional[Category]]:
    """The category of each path `lock.files` records, by its class in the lock (AC-1.3)."""
    categories: Dict[str, Optional[Category]] = {}
    for path in lock.files:
        locked = LockedPath(
            state=state_of(states=states, path=path),
            recorded=lock.digests[path],
            target=target_files.get(path),
            restored=path in backups,
        )
        rule = rule_of(file_class=lock.class_of(path=path), path=path)
        categories[path] = rule.planned_locked(path=locked, unapplied=path in unapplied)
    return categories


def _added_categories(
    *, lock: Lock, states: Mapping[str, str], target_files: Mapping[str, ReleaseFile], unapplied: Collection[str]
) -> Dict[str, Optional[Category]]:
    """The category of each target path `lock.files` does not record, by its `ReleaseFile`'s class."""
    return {
        path: rule_of(file_class=file.file_class, path=path).planned_added(
            state=state_of(states=states, path=path), unapplied=path in unapplied
        )
        for path, file in target_files.items()
        if path not in lock.files
    }


def make_plan(
    *,
    lock: Lock,
    states: Mapping[str, str],
    target: Iterable[ReleaseFile],
    backups: Collection[str] = NO_PATHS,
    unapplied: Collection[str] = NO_PATHS,
    structured: Mapping[str, StructuredOutcome] = NO_OUTCOMES,
) -> Plan:
    """The plan from `lock` to the target release's files `target` (one per install path, in any order), where
    `states` gives the state of every path `lock.files` records and of every target path it does not; `backups`,
    `unapplied` and `structured` are D5's inputs (the module docstring). A structured path has no state and no file in
    `target`: its outcome stands for both, and a structured path with no outcome is unnamed (D4 "Paths judged")."""
    target_files: Dict[str, ReleaseFile] = {file.install_path: file for file in target}
    categories = _locked_categories(
        lock=lock, states=states, target_files=target_files, backups=backups, unapplied=unapplied
    )
    categories.update(_added_categories(lock=lock, states=states, target_files=target_files, unapplied=unapplied))
    for path, outcome in structured.items():
        categories[path] = structured_category(
            file_class=lock.class_of(path=path), outcome=outcome, unapplied=path in unapplied, path=path
        )
    entries = [PlanEntry(category=category, path=path) for path, category in categories.items() if category is not None]
    return Plan(entries=tuple(sorted(entries, key=_print_position)))
