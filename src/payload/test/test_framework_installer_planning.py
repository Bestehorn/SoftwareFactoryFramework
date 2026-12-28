"""Tests of the installer engine's plan categories, ``framework_installer.planning`` (issue #168, ``tasks.md`` task
4.1; AC-4.5, AC-4.6; design § Data flow "``make_plan``" and ``plan`` step 4, D11, § Correctness Properties).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_lock.py`` loads it. The engine is loaded by ``load_installer(monkeypatch=...)`` in each
test's own body, inside its ``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a
``@given`` function (the ``tasks.md`` preamble). ``planning.py`` is the first engine module each test imports, so a
missing ``planning.py`` fails each test on that assertion; ``lock.py`` and ``release.py`` come next, for the inputs.
Each name a test reads is asserted defined before it is read. The module is pure (design § Components): no test here
starts git or reads a file.

The interface these tests fix for ``framework_installer.planning`` (design § Components names the symbols; this is the
interface task 4.3 builds):

* ``Category``: an ``enum.Enum`` whose members, in definition order, have the values ``replace``, ``add``, ``remove``
  and ``changed since install``: the words ``plan`` prints, in the order it prints them (§ Data flow, ``plan`` step 4).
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
the unnamed case are exercised on every run.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_planning.py`` (pure: no git, no network).
"""

from __future__ import annotations

import enum
import hashlib
import importlib.util
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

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
CHANGED = "changed since install"
CATEGORY_WORDS: Tuple[str, ...] = (REPLACE, ADD, REMOVE, CHANGED)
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
    """How `Category` departs from an `enum.Enum` of the four words in print order."""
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
