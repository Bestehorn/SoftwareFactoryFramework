"""Tests of the installer engine's plan categories, ``framework_installer.planning`` (issue #168, ``tasks.md`` task
4.1; AC-4.5, AC-4.6; design § Data flow "``make_plan``" and ``plan`` step 4, D11, § Correctness Properties), and of the
plan per ownership class (issue #170, ``tasks.md`` task 3.1; AC-1.3, AC-2.1, AC-2.2, AC-3.1, AC-3.4, AC-5.1, AC-5.2,
AC-6.1, AC-6.2, AC-7.3, UB-3, UB-10; design D5, § Correctness Properties).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_lock.py`` loads it. The engine is loaded by ``load_installer(monkeypatch=...)`` in each
test's own body, inside its ``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a
``@given`` function (the ``tasks.md`` preamble). ``planning.py`` is the first engine module each test imports, so a
missing ``planning.py`` fails each test on that assertion; ``lock.py`` and ``release.py`` come next, for the inputs.
Each name a test reads is asserted defined before it is read. The module is pure (design § Components): no test here
starts git or reads a file.

The interface these tests fix for ``framework_installer.planning`` (design § Components names the symbols; this is the
interface task 4.3 builds):

* ``Category``: an ``enum.Enum`` whose members, in definition order, have the values ``replace``, ``add``, ``remove``,
  ``merge`` and ``changed since install``: the words ``plan`` prints, in the order it prints them (§ Data flow, ``plan``
  step 4; issue #170 D5 adds ``MERGE`` between ``REMOVE`` and ``CHANGED_SINCE_INSTALL``, AC-3.1).
* ``PlanEntry``: one path the plan names, with ``category`` (a ``Category`` member) and ``path`` (its install path,
  ``str``).
* ``Plan``: ``make_plan``'s answer. ``entries`` holds its ``PlanEntry`` objects, a list or a tuple, each path once,
  ordered by category in ``Category``'s order and then by path (``sorted`` order of the ``str`` paths).
* ``make_plan(*, lock, states, target)``:

  * ``lock`` is a ``lock.Lock`` (``files``: install path to source path; ``digests``: install path to
    ``checksums.digest`` of its installed content; ``left_to_merge`` a subset of ``files``).
  * ``states`` maps install path to a state word, ``same``, ``differs`` or ``missing`` (the values of
    ``project.STATE_*``). It holds every path ``lock.files`` records, with its state against its recorded digest
    (§ Data flow, ``plan`` step 3), and every install path of ``target`` that ``lock.files`` does not record:
    ``missing`` when the project has no file there, and ``same`` or ``differs`` (its state against the target's
    digest) when it has one, as ``project.Project.state_of`` answers either way.
  * ``target`` is the target release's ``release.ReleaseFile`` objects, one per install path, in any order. The tests
    build each with its four fields by keyword (``install_path``, ``source_path``, ``content``, ``executable``).
  * A path's category depends on its state, on whether the lock and the target hold it, and on whether the target's
    installed content differs from what the lock records (its digest, D11). Neither its source path nor the lock's
    ``left_to_merge`` takes part: AC-4.5 and AC-4.6 speak of installed content only.
  * Issue #170 D5 adds three keywords, each with an empty default, so every call above stays valid (UB-3, UB-10):
    ``backups``, the tolerant paths whose Kiro backup matches the recorded digest (D8); ``unapplied``, the paths with
    an overlay that does not apply (D7); and ``structured``, each judged structured path's
    ``structured.StructuredOutcome`` (D4). The tests pass the first two as ``frozenset`` objects of install paths and
    the third as a ``dict``. A structured path has no state in ``states`` and no file in ``target``: its outcome
    stands for both (D4, § Data flow ``plan`` step 3). A locked path's class is ``lock.class_of(path)``, a target
    path's the ``file_class`` of its ``release.ReleaseFile`` (AC-1.3).

The oracle: AC-4.5's four clauses and AC-4.6's predicate, written here as predicates over one path's case (the
installed content the lock records for it, the file's state, and the installed content the target holds there), never
through engine code. The lock's digests are the test's own ``hashlib`` SHA-256s. No content holds CR LF, as no release
blob does (D11), so "the target release's installed content for the path is different" is a byte comparison that a
digest comparison agrees with. ``replace`` and ``remove`` read "the file does not differ" as the state ``same``: a
missing file is the ``changed since install`` clause's ("the file differs or is missing"), which keeps the clauses
disjoint, as "exactly one of these categories" requires (§ Data flow "``make_plan``" step 2). The four clauses and
AC-4.6's predicate are asserted to partition every generated case, and ``SCENARIOS`` states the expected category of
each combination as a literal the predicates are checked against.

Rows (one Hypothesis domain for both, § Correctness Properties AC-4.5 and AC-4.6):

* ``test_categories_match_clauses`` (AC-4.5): Hypothesis over locked entries × file states (``same``, ``differs``,
  ``missing``) × target entries (kept, changed, dropped, added) × project files at added paths, with the source path
  moved or kept and the path left to the merge or not: every path ``make_plan`` names is named once, satisfies its
  category's clause and no other clause, and the entries are ordered by category, then path.
* ``test_unchanged_paths_unnamed`` (AC-4.6): over the same domain, every path of the lock or the target that
  ``make_plan`` does not name satisfies AC-4.6's predicate, every path that satisfies no clause is unnamed, and no path
  outside the lock and the target is named.

Each property also runs ``SCENARIOS``' explicit example, which holds every combination at once, so each category and
the unnamed case are exercised on every run. Those locks record no class, so these two rows are #168's, unchanged; the
one change is the pin ``CATEGORY_WORDS``, which gains ``merge`` after ``remove`` (design § Testing Strategy "Pins that
change": the exact-sequence assertion still fails on any other set or order).

Rows of issue #170 (D5; § Correctness Properties: the domain is finite, so every combination is a parametrized case):

* ``test_category_table_per_class``: one path per case, over every combination of D5's inputs. A ``files`` path the
  lock records with no class or with each class but ``structured`` (D1) × its state × the target holding no file
  there, the recorded content or other content × in ``backups`` or not × in ``unapplied`` or not. A target path the
  lock does not record, its row giving no class or each of the four row classes (D2) × its state × ``backups`` ×
  ``unapplied``. A structured path the lock records as ``structured``, as ``project`` or not at all × its D4 outcome
  (``merge``, None, ``changed since install``) × ``backups`` × ``unapplied``; and a structured path the lock records
  that is not judged (no outcome, D4 "Paths judged"). A locked path's target file gives a row class other than the
  lock's (``DECOY_ROW_CLASSES``), so only the lock's class can give the answer (AC-1.3). The oracle is D5 restated,
  never engine code: "Precedence" in its order (``project``; ``seeded`` with a file at the path; a path in
  ``unapplied``; then the class rule) and "The rules" as literal grids (``LOCKED_RULES``, ``TOLERANT_IN_BACKUPS``,
  ``TARGET_RULES``, ``OUTCOME_RULES``). The precedence applies as D5 states it, also to combinations no caller
  passes (a path in ``unapplied`` with no target file, a structured path in ``unapplied``).
* ``test_merge_prints_after_remove_before_changed`` (AC-3.1): one plan naming a path in each category, a merged file
  and a structured path among the ``merge`` ones and among the ``changed since install`` ones, whose paths sorted
  alone are not in print order: the plan's entries are the literal ``PRINTED_ORDER``.

Before it calls ``make_plan``, each #170 row asserts that ``make_plan`` takes the three keywords with empty defaults
(``inspect.signature``), and the print-order row first asserts that ``Category`` has ``MERGE``, so before task 3.5
each fails on an assertion, never on a ``TypeError`` or an ``AttributeError``.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_planning.py`` (pure: no git, no network).
"""

from __future__ import annotations

import enum
import hashlib
import importlib.util
import inspect
import itertools
import sys
from collections import Counter
from collections.abc import Sized
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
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

# --- The engine's names (design § Components) -----------------------------------------------------------------------
PLANNING_MODULE = "planning"
LOCK_MODULE = "lock"
RELEASE_MODULE = "release"
NAME_CATEGORY = "Category"
NAME_PLAN_ENTRY = "PlanEntry"
NAME_PLAN = "Plan"
NAME_MAKE_PLAN = "make_plan"
PLANNING_NAMES = (NAME_CATEGORY, NAME_PLAN_ENTRY, NAME_PLAN, NAME_MAKE_PLAN)
NAME_LOCK = "Lock"
NAME_RELEASE_FILE = "ReleaseFile"
ATTRIBUTE_ENTRIES = "entries"
ATTRIBUTE_CATEGORY = "category"
ATTRIBUTE_PATH = "path"
ENTRY_ATTRIBUTES = (ATTRIBUTE_CATEGORY, ATTRIBUTE_PATH)

# --- The categories, in print order (AC-4.5; § Data flow, `plan` step 4) --------------------------------------------
REPLACE = "replace"
ADD = "add"
REMOVE = "remove"
#: Issue #170 D5: printed after `remove` and before `changed since install` (AC-3.1).
MERGE = "merge"
CHANGED = "changed since install"
CATEGORY_WORDS: Tuple[str, ...] = (REPLACE, ADD, REMOVE, MERGE, CHANGED)
#: The label of AC-4.6's predicate among the oracle's answers: a path no category names.
UNNAMED = "unnamed (AC-4.6)"

# --- The file states (design § Data flow, `plan` step 3; `project.STATE_*`) -----------------------------------------
SAME = "same"
DIFFERS = "differs"
MISSING = "missing"
STATE_WORDS: Tuple[str, ...] = (SAME, DIFFERS, MISSING)

# --- What the target release holds at a path (§ Correctness Properties AC-4.5) --------------------------------------
TARGET_KEPT = "kept"
TARGET_CHANGED = "changed"
TARGET_DROPPED = "dropped"
TARGET_ADDED = "added"
TARGET_KINDS: Tuple[str, ...] = (TARGET_KEPT, TARGET_CHANGED, TARGET_DROPPED, TARGET_ADDED)

# --- The lock and the target the cases build ------------------------------------------------------------------------
LOCK_TAG = fx.OLDER_TAG
LOCK_GROUPS: Tuple[str, ...] = (fx.GROUP_GITHUB,)
LOCKED_SOURCE = "release/{path}"
MOVED_SOURCE = "release/moved/{path}"
LF = b"\n"
CRLF = b"\r\n"
#: Appended to a content to make the target's changed content when the drawn one equals the recorded one.
TARGET_EDIT = b"# changed by the target release\n"
#: Install paths: the fixture's, and paths whose `sorted` order tests the order by path (a capital, a space, a
#: non-ASCII name).
PATH_POOL: Tuple[str, ...] = (
    *sorted(fx.INSTALL_SOURCES),
    ".claude/rules/Zeta.md",
    ".kiro/agents/added two.json",
    "docs/r\u00e8gles.md",
    "scripts/a b.py",
)
#: Installed contents, few enough that a drawn pair is often equal; none holds CR LF (D11).
CONTENT_POOL: Tuple[bytes, ...] = (b"", fx.TOOL_OLDER, fx.TOOL_NEWER, fx.HOUSE_RULES, fx.GUIDE_OLDER_KIRO)
CONTENT_MAX_SIZE = 24
PROPERTY_EXAMPLES = 300


# --- One path's case ------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class PathCase:
    """One install path of a plan's inputs: the installed content the lock records for it (None: the lock does not
    record it), the installed content the target release holds there (None: the target has no file there), the
    file's state word, whether the target's source path differs from the lock's, and whether the lock lists the path
    as left to the merge."""

    path: str
    locked: Optional[bytes]
    target: Optional[bytes]
    state: str
    source_moved: bool
    left_to_merge: bool

    def locked_source(self) -> str:
        return LOCKED_SOURCE.format(path=self.path)

    def target_source(self) -> str:
        return (MOVED_SOURCE if self.source_moved else LOCKED_SOURCE).format(path=self.path)

    def describe(self) -> str:
        return f"lock {self.locked!r}, target {self.target!r}, state {self.state}, source moved {self.source_moved}"


def path_case(
    *, path: str, kind: str, content: bytes, other: bytes, state: str, source_moved: bool, left_to_merge: bool
) -> PathCase:
    """The case of `path` for a target `kind`: the lock records `content` unless the target adds the path, and the
    target keeps `content`, changes it (to `other`, or `other` edited when that equals `content`), drops it, or adds
    `other`."""
    changed = other if other != content else other + TARGET_EDIT
    targets: Dict[str, Optional[bytes]] = {
        TARGET_KEPT: content,
        TARGET_CHANGED: changed,
        TARGET_DROPPED: None,
        TARGET_ADDED: other,
    }
    locked = None if kind == TARGET_ADDED else content
    return PathCase(
        path=path,
        locked=locked,
        target=targets[kind],
        state=state,
        source_moved=source_moved,
        left_to_merge=left_to_merge and locked is not None,
    )


# --- The oracle: AC-4.5's clauses and AC-4.6's predicate ------------------------------------------------------------


def is_locked(*, case: PathCase) -> bool:
    """The lock records the path."""
    return case.locked is not None


def in_target(*, case: PathCase) -> bool:
    """The target release has a framework file at the path."""
    return case.target is not None


def file_does_not_differ(*, case: PathCase) -> bool:
    """The file is there and matches its recorded digest (a missing file is the `changed since install` clause's)."""
    return case.state == SAME


def replace_clause(*, case: PathCase) -> bool:
    """`replace`: the lock records the path, the file does not differ, and the target release's installed content
    for the path is different."""
    return (
        is_locked(case=case) and file_does_not_differ(case=case) and in_target(case=case) and case.target != case.locked
    )


def add_clause(*, case: PathCase) -> bool:
    """`add`: the target release has a framework file at a path the lock does not record, and the project has no file
    at that path."""
    return in_target(case=case) and not is_locked(case=case) and case.state == MISSING


def remove_clause(*, case: PathCase) -> bool:
    """`remove`: the lock records the path, the file does not differ, and the target release has no framework file at
    the path."""
    return is_locked(case=case) and file_does_not_differ(case=case) and not in_target(case=case)


def changed_clause(*, case: PathCase) -> bool:
    """`changed since install`: the lock records the path and the file differs or is missing; or the target release
    adds the path and the project already holds a file there; whatever the target release holds for the path."""
    locked_and_changed = is_locked(case=case) and case.state in (DIFFERS, MISSING)
    added_over_a_file = in_target(case=case) and not is_locked(case=case) and case.state != MISSING
    return locked_and_changed or added_over_a_file


def unchanged_predicate(*, case: PathCase) -> bool:
    """AC-4.6: a path whose file does not differ and whose installed content the target release keeps."""
    return (
        is_locked(case=case) and file_does_not_differ(case=case) and in_target(case=case) and case.target == case.locked
    )


CLAUSES: Mapping[str, Callable[..., bool]] = {
    REPLACE: replace_clause,
    ADD: add_clause,
    REMOVE: remove_clause,
    CHANGED: changed_clause,
}


def clauses_satisfied(*, case: PathCase) -> List[str]:
    """The categories whose AC-4.5 clause `case` satisfies, in print order."""
    return [word for word, clause in CLAUSES.items() if clause(case=case)]


def oracle_answers(*, case: PathCase) -> List[str]:
    """The clauses `case` satisfies, and `UNNAMED` when it satisfies AC-4.6's predicate."""
    answers = clauses_satisfied(case=case)
    if unchanged_predicate(case=case):
        answers.append(UNNAMED)
    return answers


def partition_failures(*, cases: Sequence[PathCase]) -> List[str]:
    """Each case that satisfies not exactly one of the four clauses and AC-4.6's predicate: the oracle's own check."""
    return [
        f"{case.path!r} ({case.describe()}) satisfies {answers}"
        for case in cases
        for answers in (oracle_answers(case=case),)
        if len(answers) != 1
    ]


# --- The literal scenarios ------------------------------------------------------------------------------------------


class Scenario(NamedTuple):
    """One combination of the domain and the category AC-4.5 or AC-4.6 gives it (`UNNAMED` for AC-4.6)."""

    kind: str
    state: str
    expected: str
    source_moved: bool = False


SCENARIOS: Tuple[Scenario, ...] = (
    Scenario(kind=TARGET_KEPT, state=SAME, expected=UNNAMED),
    Scenario(kind=TARGET_KEPT, state=SAME, expected=UNNAMED, source_moved=True),
    Scenario(kind=TARGET_KEPT, state=DIFFERS, expected=CHANGED),
    Scenario(kind=TARGET_KEPT, state=MISSING, expected=CHANGED),
    Scenario(kind=TARGET_CHANGED, state=SAME, expected=REPLACE),
    Scenario(kind=TARGET_CHANGED, state=SAME, expected=REPLACE, source_moved=True),
    Scenario(kind=TARGET_CHANGED, state=DIFFERS, expected=CHANGED),
    Scenario(kind=TARGET_CHANGED, state=MISSING, expected=CHANGED),
    Scenario(kind=TARGET_DROPPED, state=SAME, expected=REMOVE),
    Scenario(kind=TARGET_DROPPED, state=DIFFERS, expected=CHANGED),
    Scenario(kind=TARGET_DROPPED, state=MISSING, expected=CHANGED),
    Scenario(kind=TARGET_ADDED, state=MISSING, expected=ADD),
    Scenario(kind=TARGET_ADDED, state=SAME, expected=CHANGED),
    Scenario(kind=TARGET_ADDED, state=DIFFERS, expected=CHANGED),
)


def scenario_cases() -> List[PathCase]:
    """`SCENARIOS` as one plan's inputs, on the pool's paths in reverse order (so the input is not in print order),
    every other locked path left to the merge."""
    paths = list(reversed(PATH_POOL))
    assert len(paths) >= len(SCENARIOS), "the path pool is smaller than the scenarios"
    return [
        path_case(
            path=path,
            kind=scenario.kind,
            content=fx.TOOL_OLDER,
            other=fx.TOOL_NEWER,
            state=scenario.state,
            source_moved=scenario.source_moved,
            left_to_merge=index % 2 == 0,
        )
        for index, (path, scenario) in enumerate(zip(paths, SCENARIOS))
    ]


def oracle_disagreements() -> List[str]:
    """Each scenario whose literal category the predicates do not give alone: the scenarios and the oracle state one
    rule."""
    return [
        f"{scenario}: the predicates answer {answers}, the literal says [{scenario.expected!r}]"
        for scenario, case in zip(SCENARIOS, scenario_cases())
        for answers in (oracle_answers(case=case),)
        if answers != [scenario.expected]
    ]


# --- The domain -----------------------------------------------------------------------------------------------------


def holds_no_crlf(content: bytes) -> bool:
    return CRLF not in content


def case_path(case: PathCase) -> str:
    return case.path


CONTENTS = st.one_of(
    st.sampled_from(CONTENT_POOL),
    st.binary(max_size=CONTENT_MAX_SIZE).filter(holds_no_crlf),
)
PATH_CASES = st.builds(
    path_case,
    path=st.sampled_from(PATH_POOL),
    kind=st.sampled_from(TARGET_KINDS),
    content=CONTENTS,
    other=CONTENTS,
    state=st.sampled_from(STATE_WORDS),
    source_moved=st.booleans(),
    left_to_merge=st.booleans(),
)
PLAN_INPUTS = st.lists(elements=PATH_CASES, max_size=len(PATH_POOL), unique_by=case_path)


# --- Running the engine ---------------------------------------------------------------------------------------------


class Engine(NamedTuple):
    """The engine modules a plan reads: `planning`, and `lock` and `release` for its inputs."""

    planning: ModuleType
    lock: ModuleType
    release: ModuleType


def engine_of(*, installer: Any) -> Engine:
    """`planning.py` first, so its absence is the assertion that fails; then the modules of the inputs."""
    planning = installer.module(name=PLANNING_MODULE, names=PLANNING_NAMES)
    lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK,))
    release_module = installer.module(name=RELEASE_MODULE, names=(NAME_RELEASE_FILE,))
    return Engine(planning=planning, lock=lock_module, release=release_module)


def category_order_failures(*, planning: ModuleType) -> List[str]:
    """How `Category` departs from an `enum.Enum` of the five words in print order."""
    category = planning.Category
    if not (isinstance(category, type) and issubclass(category, enum.Enum)):
        return [f"Category is {category!r}, not an enum.Enum"]
    words = [member.value for member in category]
    if words != list(CATEGORY_WORDS):
        return [f"Category's values are {words}, not {list(CATEGORY_WORDS)} in print order"]
    return []


def sha256_hex(*, data: bytes) -> str:
    """The SHA-256 of `data` (which holds no CR LF) as lower-case hexadecimal digits."""
    hasher = hashlib.sha256()
    hasher.update(data)
    return hasher.hexdigest()


def build_lock(*, engine: Engine, cases: Sequence[PathCase]) -> Any:
    """The lock the cases record: each locked path's source and digest, and the paths left to the merge."""
    locked = [case for case in cases if case.locked is not None]
    return engine.lock.Lock(
        release_tag=LOCK_TAG,
        groups=LOCK_GROUPS,
        files={case.path: case.locked_source() for case in locked},
        digests={case.path: sha256_hex(data=case.locked) for case in locked if case.locked is not None},
        left_to_merge=tuple(case.path for case in locked if case.left_to_merge),
    )


def build_target(*, engine: Engine, cases: Sequence[PathCase]) -> List[Any]:
    """The target release's files the cases hold, in the cases' order."""
    return [
        engine.release.ReleaseFile(
            install_path=case.path, source_path=case.target_source(), content=case.target, executable=False
        )
        for case in cases
        if case.target is not None
    ]


def entry_fields(*, planning: ModuleType, plan: Any) -> List[Tuple[str, str]]:
    """`plan`'s entries as (category word, path), in its order; it is asserted a `Plan` of `PlanEntry` objects whose
    categories are `Category` members."""
    assert isinstance(plan, planning.Plan), f"make_plan returned {type(plan).__name__}, not a Plan"
    entries = getattr(plan, ATTRIBUTE_ENTRIES, None)
    assert isinstance(entries, (list, tuple)), f"Plan.entries is {type(entries).__name__}, not a list or a tuple"
    strays = [type(entry).__name__ for entry in entries if not isinstance(entry, planning.PlanEntry)]
    assert strays == [], f"Plan.entries holds {strays}, not PlanEntry objects"
    lacking = sorted({name for entry in entries for name in ENTRY_ATTRIBUTES if not hasattr(entry, name)})
    assert lacking == [], f"a PlanEntry carries no {lacking}"
    foreign = [entry.category for entry in entries if not isinstance(entry.category, planning.Category)]
    assert foreign == [], f"PlanEntry categories {foreign!r} are not Category members"
    return [(entry.category.value, entry.path) for entry in entries]


def planned(*, engine: Engine, cases: Sequence[PathCase]) -> List[Tuple[str, str]]:
    """What `make_plan` names for the cases' lock, states and target, as (category word, path) in its order."""
    plan = engine.planning.make_plan(
        lock=build_lock(engine=engine, cases=cases),
        states={case.path: case.state for case in cases},
        target=build_target(engine=engine, cases=cases),
    )
    return entry_fields(planning=engine.planning, plan=plan)


# --- What the properties judge --------------------------------------------------------------------------------------


def repeat_failures(*, named: Sequence[Tuple[str, str]]) -> List[str]:
    """The paths the plan names more than once."""
    counts = Counter(path for _, path in named)
    return [f"make_plan names {path!r} {count} times" for path, count in sorted(counts.items()) if count > 1]


def clause_failures(*, cases: Sequence[PathCase], named: Sequence[Tuple[str, str]]) -> List[str]:
    """Each named path that does not satisfy exactly its category's clause (AC-4.5), or that is no input's."""
    by_path = {case.path: case for case in cases}
    failures = repeat_failures(named=named)
    for word, path in named:
        case = by_path.get(path)
        if case is None:
            failures.append(f"make_plan names {path!r} ({word!r}), which neither the lock nor the target holds")
            continue
        satisfied = clauses_satisfied(case=case)
        if satisfied != [word]:
            failures.append(f"{path!r} is named {word!r} but satisfies the clauses {satisfied} ({case.describe()})")
    return failures


def print_position(entry: Tuple[str, str]) -> Tuple[int, str]:
    """An entry's place in print order: its category's place, then its path."""
    word, path = entry
    rank = CATEGORY_WORDS.index(word) if word in CATEGORY_WORDS else len(CATEGORY_WORDS)
    return rank, path


def order_failures(*, named: Sequence[Tuple[str, str]]) -> List[str]:
    """The plan's entries, when they are not ordered by category and then by path."""
    expected = sorted(named, key=print_position)
    return [] if list(named) == expected else [f"the entries are in the order {list(named)}, not {expected}"]


def unnamed_failures(*, cases: Sequence[PathCase], named: Sequence[Tuple[str, str]]) -> List[str]:
    """Each input path left unnamed that does not satisfy AC-4.6's predicate, each path that satisfies no clause and
    is named, and each named path that is no input's."""
    named_paths = {path for _, path in named}
    failures: List[str] = []
    for case in cases:
        if case.path not in named_paths and not unchanged_predicate(case=case):
            failures.append(f"{case.path!r} is unnamed, but it is not unchanged (AC-4.6): {case.describe()}")
        if case.path in named_paths and not clauses_satisfied(case=case):
            failures.append(f"{case.path!r} satisfies no clause, yet it is named: {case.describe()}")
    strays = sorted(named_paths - {case.path for case in cases})
    if strays:
        failures.append(f"make_plan names {strays}, which neither the lock nor the target holds")
    return failures


# --- AC-4.5: every named path satisfies exactly its category's clause -----------------------------------------------


def test_categories_match_clauses() -> None:
    """AC-4.5, § Data flow "`make_plan`" and `plan` step 4: every path `make_plan` names satisfies its category's
    clause and no other's, each path is named once, and the entries are ordered by category, then by path."""
    assert oracle_disagreements() == [], "the scenarios and the test's predicates state different rules"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        engine = engine_of(installer=installer)
        assert category_order_failures(planning=engine.planning) == []

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(cases=PLAN_INPUTS)
        @hypothesis.example(cases=scenario_cases())
        def the_clause_property(cases: List[PathCase]) -> None:
            assert partition_failures(cases=cases) == [], "the test's predicates do not partition the cases"
            named = planned(engine=engine, cases=cases)
            assert clause_failures(cases=cases, named=named) == []
            assert order_failures(named=named) == []

        the_clause_property()


# --- AC-4.6: an unchanged path is named in no category --------------------------------------------------------------


def test_unchanged_paths_unnamed() -> None:
    """AC-4.6: over AC-4.5's domain, a path `make_plan` leaves unnamed is one whose file does not differ and whose
    installed content the target keeps, and a path that satisfies no clause of AC-4.5 is never named."""
    assert oracle_disagreements() == [], "the scenarios and the test's predicates state different rules"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        engine = engine_of(installer=installer)

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(cases=PLAN_INPUTS)
        @hypothesis.example(cases=scenario_cases())
        def the_unchanged_property(cases: List[PathCase]) -> None:
            assert partition_failures(cases=cases) == [], "the test's predicates do not partition the cases"
            named = planned(engine=engine, cases=cases)
            assert unnamed_failures(cases=cases, named=named) == []

        the_unchanged_property()


# --- Issue #170: the engine's new names (design D5, D4) -------------------------------------------------------------
NAME_MERGE = "MERGE"
STRUCTURED_MODULE = "structured"
NAME_STRUCTURED_OUTCOME = "StructuredOutcome"
KEYWORD_BACKUPS = "backups"
KEYWORD_UNAPPLIED = "unapplied"
KEYWORD_STRUCTURED = "structured"
NEW_KEYWORDS: Tuple[str, ...] = (KEYWORD_BACKUPS, KEYWORD_UNAPPLIED, KEYWORD_STRUCTURED)

# --- The classes, as the lock and a layout row write them (design D1, D2): the test's literals ----------------------
CLASS_MANAGED = "managed"
CLASS_MERGED = "merged"
CLASS_STRUCTURED = "structured"
CLASS_SEEDED = "seeded"
CLASS_PROJECT = "project"
CLASS_TOLERANT = "tolerant"
#: A lock that records no class for the path, or a row that gives none: either is `managed` (UB-3, D2).
NO_CLASS = "no-class"
#: A structured path the lock does not record: the target's `structured` member alone names it (D4 "Paths judged").
NOT_RECORDED = "not-recorded"
#: The classes a lock records for a `files` path (D1: `structured` is never a `files` key's).
LOCKED_FILE_CLASSES: Tuple[str, ...] = (
    NO_CLASS,
    CLASS_MANAGED,
    CLASS_MERGED,
    CLASS_TOLERANT,
    CLASS_SEEDED,
    CLASS_PROJECT,
)
#: The classes a target row gives (D2: `ROW_CLASSES`, or no `class` member).
ROW_FILE_CLASSES: Tuple[str, ...] = (NO_CLASS, CLASS_MANAGED, CLASS_MERGED, CLASS_TOLERANT, CLASS_SEEDED)
#: What the lock records for a structured path (D1: a `framework_entries` key is `structured` or `project`).
STRUCTURED_RECORDS: Tuple[str, ...] = (NOT_RECORDED, CLASS_STRUCTURED, CLASS_PROJECT)
#: The class a locked path's target file gives in its row: never the lock's class, so a plan that took the row's class
#: for a locked path answers otherwise in some case of each class (AC-1.3).
DECOY_ROW_CLASSES: Mapping[str, str] = {
    NO_CLASS: CLASS_SEEDED,
    CLASS_MANAGED: CLASS_SEEDED,
    CLASS_MERGED: CLASS_MANAGED,
    CLASS_TOLERANT: CLASS_SEEDED,
    CLASS_SEEDED: CLASS_MANAGED,
    CLASS_PROJECT: CLASS_MERGED,
}

# --- What the target holds at a locked path (D5 "The rules": `T` against `R`) ---------------------------------------
#: No `T`: the target does not install the path.
TARGET_ABSENT = "target-absent"
#: `T` matches `R`: the target installs the recorded content.
TARGET_EQUAL = "target-equal"
#: `T` differs from `R`.
TARGET_OTHER = "target-other"
LOCKED_TARGETS: Tuple[str, ...] = (TARGET_ABSENT, TARGET_EQUAL, TARGET_OTHER)

# --- A structured path's D4 outcome ---------------------------------------------------------------------------------
OUTCOME_MERGE = "outcome-merge"
OUTCOME_NONE = "outcome-none"
OUTCOME_CHANGED = "outcome-changed"
#: A recorded structured path with no outcome: its tree is not present, so D4 does not judge it.
NOT_JUDGED = "not-judged"
JUDGED_OUTCOMES: Tuple[str, ...] = (OUTCOME_MERGE, OUTCOME_NONE, OUTCOME_CHANGED)
#: Each judged outcome's `StructuredOutcome.category` (D4: `merge`, `changed since install`, or None for unnamed).
OUTCOME_CATEGORIES: Mapping[str, Optional[str]] = {OUTCOME_MERGE: MERGE, OUTCOME_NONE: None, OUTCOME_CHANGED: CHANGED}

# --- The kinds of path a case holds ---------------------------------------------------------------------------------
LOCKED_FILE = "locked-file"
TARGET_FILE = "target-file"
STRUCTURED_FILE = "structured-file"
BOOLEANS: Tuple[bool, ...] = (False, True)
IN_BACKUPS = "in-backups"
IN_UNAPPLIED = "in-unapplied"
CASE_ID_SEPARATOR = "_"

# --- The inputs the cases build -------------------------------------------------------------------------------------
CLASSED_PATH = ".claude/rules/classed.md"
STRUCTURED_PATH = "CLAUDE.md"
STRUCTURED_IDENTITIES: Tuple[Tuple[str, ...], ...] = (("## Always",),)
#: The content the lock records for a locked path (its digest is `R`); the target's other content.
RECORDED_CONTENT = fx.TOOL_OLDER
OTHER_CONTENT = fx.TOOL_NEWER
#: The union a `merge` outcome carries (D4: the bytes `apply` writes).
UNION_CONTENT = b"## Always\n"
PROJECT_REASON = "the project keeps its own copy"


# --- The oracle: D5 "The rules", restated as literal grids ----------------------------------------------------------

#: A locked path that is `managed` or has no class (D5 row "managed (and no class)", AC-2.1, AC-2.2, UB-3); a locked
#: `tolerant` path not in `backups` (AC-6.2): (state, target) to category.
MANAGED_LOCKED: Mapping[Tuple[str, str], str] = {
    (SAME, TARGET_ABSENT): REMOVE,
    (SAME, TARGET_EQUAL): UNNAMED,
    (SAME, TARGET_OTHER): REPLACE,
    (DIFFERS, TARGET_ABSENT): CHANGED,
    (DIFFERS, TARGET_EQUAL): CHANGED,
    (DIFFERS, TARGET_OTHER): CHANGED,
    (MISSING, TARGET_ABSENT): CHANGED,
    (MISSING, TARGET_EQUAL): CHANGED,
    (MISSING, TARGET_OTHER): CHANGED,
}
#: A locked `merged` path (D5 row "merged", AC-3.1, AC-3.4).
MERGED_LOCKED: Mapping[Tuple[str, str], str] = {
    (SAME, TARGET_ABSENT): REMOVE,
    (SAME, TARGET_EQUAL): UNNAMED,
    (SAME, TARGET_OTHER): REPLACE,
    (DIFFERS, TARGET_ABSENT): CHANGED,
    (DIFFERS, TARGET_EQUAL): UNNAMED,
    (DIFFERS, TARGET_OTHER): MERGE,
    (MISSING, TARGET_ABSENT): CHANGED,
    (MISSING, TARGET_EQUAL): CHANGED,
    (MISSING, TARGET_OTHER): CHANGED,
}
#: A locked `tolerant` path in `backups` (D5 row "tolerant": `differs` and in `backups`, AC-6.1; otherwise as managed).
TOLERANT_IN_BACKUPS: Mapping[Tuple[str, str], str] = {
    (SAME, TARGET_ABSENT): REMOVE,
    (SAME, TARGET_EQUAL): UNNAMED,
    (SAME, TARGET_OTHER): REPLACE,
    (DIFFERS, TARGET_ABSENT): REMOVE,
    (DIFFERS, TARGET_EQUAL): REPLACE,
    (DIFFERS, TARGET_OTHER): REPLACE,
    (MISSING, TARGET_ABSENT): CHANGED,
    (MISSING, TARGET_EQUAL): CHANGED,
    (MISSING, TARGET_OTHER): CHANGED,
}
#: A locked `seeded` path with no file there (D5 row "seeded", AC-5.1); a present one is "Precedence" step 2's.
SEEDED_LOCKED_MISSING: Mapping[Tuple[str, str], str] = {
    (MISSING, TARGET_ABSENT): UNNAMED,
    (MISSING, TARGET_EQUAL): ADD,
    (MISSING, TARGET_OTHER): ADD,
}
#: A locked path's grid by its class; `project` is "Precedence" step 1's alone, `tolerant` in `backups` is above.
LOCKED_RULES: Mapping[str, Mapping[Tuple[str, str], str]] = {
    NO_CLASS: MANAGED_LOCKED,
    CLASS_MANAGED: MANAGED_LOCKED,
    CLASS_MERGED: MERGED_LOCKED,
    CLASS_TOLERANT: MANAGED_LOCKED,
    CLASS_SEEDED: SEEDED_LOCKED_MISSING,
}
#: A target path the lock does not record, by its row's class (D5 column "Target path the lock does not record"):
#: state to category; `seeded` with a file there is "Precedence" step 2's.
MANAGED_TARGET: Mapping[str, str] = {MISSING: ADD, SAME: CHANGED, DIFFERS: CHANGED}
SEEDED_TARGET_MISSING: Mapping[str, str] = {MISSING: ADD}
TARGET_RULES: Mapping[str, Mapping[str, str]] = {
    NO_CLASS: MANAGED_TARGET,
    CLASS_MANAGED: MANAGED_TARGET,
    CLASS_MERGED: MANAGED_TARGET,
    CLASS_TOLERANT: MANAGED_TARGET,
    CLASS_SEEDED: SEEDED_TARGET_MISSING,
}
#: A structured path, by its D4 outcome (D5 row "structured", AC-4.2), recorded or not.
OUTCOME_RULES: Mapping[str, str] = {
    OUTCOME_MERGE: MERGE,
    OUTCOME_NONE: UNNAMED,
    OUTCOME_CHANGED: CHANGED,
    NOT_JUDGED: UNNAMED,
}


# --- One case of D5's domain ----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ClassCase:
    """One path of D5's domain: its `path_kind` (a locked `files` path, a target path the lock does not record, or a
    structured path), its `path_class` (the lock's for a recorded path, the row's for a target path), and the inputs
    of its kind: the file's `state` and what the `target` holds (files; a target path's file is always there), the D4
    `outcome` (structured paths), and whether the path is `in_backups` and `in_unapplied`."""

    path_kind: str
    path_class: str
    state: str = ""
    target: str = ""
    outcome: str = ""
    in_backups: bool = False
    in_unapplied: bool = False

    def path(self) -> str:
        return STRUCTURED_PATH if self.path_kind == STRUCTURED_FILE else CLASSED_PATH

    def recorded(self) -> bool:
        """The lock records the path: in `files`, or in `framework_entries`."""
        return self.path_kind == LOCKED_FILE or (self.path_kind == STRUCTURED_FILE and self.path_class != NOT_RECORDED)

    def case_id(self) -> str:
        flags = [IN_BACKUPS] if self.in_backups else []
        flags += [IN_UNAPPLIED] if self.in_unapplied else []
        parts = [self.path_kind, self.path_class, self.state, self.target, self.outcome, *flags]
        return CASE_ID_SEPARATOR.join(part for part in parts if part)


def class_case_id(case: ClassCase) -> str:
    return case.case_id()


def class_cases() -> List[ClassCase]:
    """Every combination of D5's inputs, one path a case (the module docstring's domain)."""
    locked = [
        ClassCase(
            path_kind=LOCKED_FILE,
            path_class=path_class,
            state=state,
            target=target,
            in_backups=in_backups,
            in_unapplied=in_unapplied,
        )
        for path_class, state, target, in_backups, in_unapplied in itertools.product(
            LOCKED_FILE_CLASSES, STATE_WORDS, LOCKED_TARGETS, BOOLEANS, BOOLEANS
        )
    ]
    added = [
        ClassCase(
            path_kind=TARGET_FILE, path_class=path_class, state=state, in_backups=in_backups, in_unapplied=in_unapplied
        )
        for path_class, state, in_backups, in_unapplied in itertools.product(
            ROW_FILE_CLASSES, STATE_WORDS, BOOLEANS, BOOLEANS
        )
    ]
    judged = [
        ClassCase(
            path_kind=STRUCTURED_FILE,
            path_class=record,
            outcome=outcome,
            in_backups=in_backups,
            in_unapplied=in_unapplied,
        )
        for record, outcome, in_backups, in_unapplied in itertools.product(
            STRUCTURED_RECORDS, JUDGED_OUTCOMES, BOOLEANS, BOOLEANS
        )
    ]
    unjudged = [
        ClassCase(path_kind=STRUCTURED_FILE, path_class=record, outcome=NOT_JUDGED)
        for record in (CLASS_STRUCTURED, CLASS_PROJECT)
    ]
    return [*locked, *added, *judged, *unjudged]


CLASS_CASES: Tuple[ClassCase, ...] = tuple(class_cases())


def rule_word(*, case: ClassCase) -> str:
    """D5 "Precedence" step 4: the class rule's answer for `case`, from the literal grids."""
    if case.path_kind == LOCKED_FILE:
        tolerant_restored = case.path_class == CLASS_TOLERANT and case.in_backups
        grid = TOLERANT_IN_BACKUPS if tolerant_restored else LOCKED_RULES[case.path_class]
        return grid[(case.state, case.target)]
    if case.path_kind == TARGET_FILE:
        return TARGET_RULES[case.path_class][case.state]
    return OUTCOME_RULES[case.outcome]


def expected_word(*, case: ClassCase) -> str:
    """D5 "Precedence", in its order: `UNNAMED` for a path no category names."""
    if case.path_class == CLASS_PROJECT:
        return UNNAMED  # step 1 (AC-5.2)
    if case.path_class == CLASS_SEEDED and case.state in (SAME, DIFFERS):
        return UNNAMED  # step 2: a seeded file is at the path (AC-5.1)
    if case.in_unapplied:
        return CHANGED  # step 3 (AC-7.3)
    return rule_word(case=case)


def expected_entries(*, case: ClassCase) -> List[Tuple[str, str]]:
    """What the plan names for `case`'s one path: nothing, or its category."""
    word = expected_word(case=case)
    return [] if word == UNNAMED else [(word, case.path())]


# --- Running the engine on a case -----------------------------------------------------------------------------------


def keyword_failures(*, planning: ModuleType) -> List[str]:
    """Each of D5's three inputs `make_plan` does not take, or takes without an empty default (UB-3, UB-10: every
    call written before them stays valid)."""
    parameters = inspect.signature(planning.make_plan).parameters
    failures: List[str] = []
    for name in NEW_KEYWORDS:
        parameter = parameters.get(name)
        if parameter is None:
            failures.append(f"make_plan takes no {name!r} (design D5)")
            continue
        default = parameter.default
        if default is inspect.Parameter.empty or not isinstance(default, Sized) or len(default) != 0:
            failures.append(f"make_plan's {name!r} has the default {default!r}, not an empty collection (design D5)")
    return failures


def class_release_file(*, engine: Engine, path: str, content: bytes, row_class: str) -> Any:
    """The target's file at `path`, its row giving `row_class` (`NO_CLASS`: the field left to its default)."""
    source = LOCKED_SOURCE.format(path=path)
    if row_class == NO_CLASS:
        return engine.release.ReleaseFile(install_path=path, source_path=source, content=content, executable=False)
    return engine.release.ReleaseFile(
        install_path=path, source_path=source, content=content, executable=False, file_class=row_class
    )


def class_lock(*, engine: Engine, case: ClassCase) -> Any:
    """The lock of `case`: its `files` path or its `framework_entries` path when it records one, with its class
    (none for `NO_CLASS`) and, for `project`, a reason (D1 "Rules")."""
    path = case.path()
    classes: Dict[str, str] = {}
    reasons: Dict[str, str] = {}
    if case.recorded() and case.path_class != NO_CLASS:
        classes[path] = case.path_class
    if case.recorded() and case.path_class == CLASS_PROJECT:
        reasons[path] = PROJECT_REASON
    files: Dict[str, str] = {}
    digests: Dict[str, str] = {}
    entries: Dict[str, Tuple[Tuple[str, ...], ...]] = {}
    if case.path_kind == LOCKED_FILE:
        files[path] = LOCKED_SOURCE.format(path=path)
        digests[path] = sha256_hex(data=RECORDED_CONTENT)
    elif case.recorded():
        entries[path] = STRUCTURED_IDENTITIES
    return engine.lock.Lock(
        release_tag=LOCK_TAG,
        groups=LOCK_GROUPS,
        files=files,
        digests=digests,
        left_to_merge=(),
        classes=classes,
        reasons=reasons,
        framework_entries=entries,
    )


def class_target(*, engine: Engine, case: ClassCase) -> List[Any]:
    """The target's files for `case`: a target path's file with other content; a locked path's file per `target`,
    its row giving `DECOY_ROW_CLASSES`' class; none for a structured path."""
    if case.path_kind == TARGET_FILE:
        return [class_release_file(engine=engine, path=case.path(), content=OTHER_CONTENT, row_class=case.path_class)]
    if case.path_kind != LOCKED_FILE or case.target == TARGET_ABSENT:
        return []
    content = RECORDED_CONTENT if case.target == TARGET_EQUAL else OTHER_CONTENT
    decoy = DECOY_ROW_CLASSES[case.path_class]
    return [class_release_file(engine=engine, path=case.path(), content=content, row_class=decoy)]


def class_states(*, case: ClassCase) -> Dict[str, str]:
    """The state of `case`'s file path; a structured path has none (D4: its outcome stands for it)."""
    return {} if case.path_kind == STRUCTURED_FILE else {case.path(): case.state}


def class_outcomes(*, structured: ModuleType, case: ClassCase) -> Dict[str, Any]:
    """The D4 outcome of `case`'s structured path, when it is judged; none otherwise."""
    if case.path_kind != STRUCTURED_FILE or case.outcome == NOT_JUDGED:
        return {}
    category = OUTCOME_CATEGORIES[case.outcome]
    content = UNION_CONTENT if category == MERGE else None
    return {case.path(): structured.StructuredOutcome(category=category, content=content)}


def paths_if(*, path: str, flag: bool) -> FrozenSet[str]:
    """`{path}` when `flag`, else the empty set: the case's membership of `backups` or `unapplied`."""
    return frozenset({path}) if flag else frozenset()


def class_planned(*, engine: Engine, structured: ModuleType, case: ClassCase) -> List[Tuple[str, str]]:
    """What `make_plan` names for `case`'s inputs, as (category word, path) in its order."""
    plan = engine.planning.make_plan(
        lock=class_lock(engine=engine, case=case),
        states=class_states(case=case),
        target=class_target(engine=engine, case=case),
        backups=paths_if(path=case.path(), flag=case.in_backups),
        unapplied=paths_if(path=case.path(), flag=case.in_unapplied),
        structured=class_outcomes(structured=structured, case=case),
    )
    return entry_fields(planning=engine.planning, plan=plan)


# --- AC-1.3, AC-2.x, AC-3.1, AC-3.4, AC-5.x, AC-6.x, AC-7.3, UB-3: the category per class ---------------------------


@pytest.mark.parametrize(argnames="case", argvalues=CLASS_CASES, ids=class_case_id)
def test_category_table_per_class(case: ClassCase) -> None:
    """Design D5, § Correctness Properties (exhaustive examples): `make_plan` names the case's one path as D5's
    precedence and rules table state, by the lock's class for a locked path and the row's for a target path (AC-1.3),
    and names nothing else."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        engine = engine_of(installer=installer)
        assert keyword_failures(planning=engine.planning) == []
        structured = installer.module(name=STRUCTURED_MODULE, names=(NAME_STRUCTURED_OUTCOME,))
        named = class_planned(engine=engine, structured=structured, case=case)
        assert named == expected_entries(case=case), f"D5 names {expected_word(case=case)!r} for {case.case_id()}"


# --- AC-3.1: `merge` prints after `remove` and before `changed since install` ---------------------------------------
#: The print-order plan's paths. Sorted by path alone they are not in print order, and in `merge` and in
#: `changed since install` a structured path sorts beside a file path.
ORDER_REPLACED = ".kiro/z-replaced.md"
ORDER_ADDED = ".kiro/y-added.md"
ORDER_REMOVED = ".kiro/x-removed.md"
ORDER_MERGED = ".kiro/w-merged.md"
ORDER_STRUCTURED_MERGE = ".gitignore"
ORDER_CHANGED = ".claude/v-changed.md"
ORDER_STRUCTURED_CHANGED = "CLAUDE.md"
ORDER_KEPT = ".kiro/u-kept.md"
ORDER_GITIGNORE_IDENTITIES: Tuple[Tuple[str, ...], ...] = (("tmp/",),)
ORDER_GITIGNORE_UNION = b"tmp/\nreports/\n"
#: The literal print order (§ Data flow, `plan` step 4; AC-3.1).
PRINTED_ORDER: Tuple[Tuple[str, str], ...] = (
    (REPLACE, ORDER_REPLACED),
    (ADD, ORDER_ADDED),
    (REMOVE, ORDER_REMOVED),
    (MERGE, ORDER_STRUCTURED_MERGE),
    (MERGE, ORDER_MERGED),
    (CHANGED, ORDER_CHANGED),
    (CHANGED, ORDER_STRUCTURED_CHANGED),
)


def order_lock(*, engine: Engine) -> Any:
    """The print-order plan's lock: managed files, one merged file, and one structured path."""
    locked = (ORDER_REPLACED, ORDER_REMOVED, ORDER_MERGED, ORDER_CHANGED, ORDER_KEPT)
    return engine.lock.Lock(
        release_tag=LOCK_TAG,
        groups=LOCK_GROUPS,
        files={path: LOCKED_SOURCE.format(path=path) for path in locked},
        digests={path: sha256_hex(data=RECORDED_CONTENT) for path in locked},
        left_to_merge=(),
        classes={
            ORDER_REPLACED: CLASS_MANAGED,
            ORDER_REMOVED: CLASS_MANAGED,
            ORDER_MERGED: CLASS_MERGED,
            ORDER_CHANGED: CLASS_MANAGED,
            ORDER_KEPT: CLASS_MANAGED,
            ORDER_STRUCTURED_MERGE: CLASS_STRUCTURED,
        },
        framework_entries={ORDER_STRUCTURED_MERGE: ORDER_GITIGNORE_IDENTITIES},
    )


def order_target(*, engine: Engine) -> List[Any]:
    """The print-order plan's target files: replaced, merged and added with other content, the changed and the kept
    paths with the recorded content, the removed path absent."""
    contents = {
        ORDER_REPLACED: (OTHER_CONTENT, CLASS_MANAGED),
        ORDER_MERGED: (OTHER_CONTENT, CLASS_MERGED),
        ORDER_ADDED: (OTHER_CONTENT, CLASS_MANAGED),
        ORDER_CHANGED: (RECORDED_CONTENT, CLASS_MANAGED),
        ORDER_KEPT: (RECORDED_CONTENT, CLASS_MANAGED),
    }
    return [
        class_release_file(engine=engine, path=path, content=content, row_class=row_class)
        for path, (content, row_class) in contents.items()
    ]


def test_merge_prints_after_remove_before_changed() -> None:
    """AC-3.1, design D5: `Category.MERGE` lies between `REMOVE` and `CHANGED_SINCE_INSTALL`, and a plan naming a
    path in each category prints `merge` (a merged file's and a structured path's) after `remove` and before
    `changed since install`, each category's paths by path: the literal `PRINTED_ORDER`."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        engine = engine_of(installer=installer)
        assert hasattr(engine.planning.Category, NAME_MERGE), "Category has no member MERGE (design D5)"
        assert engine.planning.Category.MERGE.value == MERGE
        assert category_order_failures(planning=engine.planning) == []
        assert keyword_failures(planning=engine.planning) == []
        structured = installer.module(name=STRUCTURED_MODULE, names=(NAME_STRUCTURED_OUTCOME,))
        plan = engine.planning.make_plan(
            lock=order_lock(engine=engine),
            states={
                ORDER_REPLACED: SAME,
                ORDER_REMOVED: SAME,
                ORDER_MERGED: DIFFERS,
                ORDER_CHANGED: DIFFERS,
                ORDER_KEPT: SAME,
                ORDER_ADDED: MISSING,
            },
            target=order_target(engine=engine),
            backups=frozenset(),
            unapplied=frozenset(),
            structured={
                ORDER_STRUCTURED_MERGE: structured.StructuredOutcome(category=MERGE, content=ORDER_GITIGNORE_UNION),
                ORDER_STRUCTURED_CHANGED: structured.StructuredOutcome(category=CHANGED),
            },
        )
        assert entry_fields(planning=engine.planning, plan=plan) == list(PRINTED_ORDER)
