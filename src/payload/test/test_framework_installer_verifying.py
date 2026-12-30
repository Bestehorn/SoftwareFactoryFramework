"""Tests of the installer engine's verify reports, ``framework_installer.verifying`` (issue #168, ``tasks.md`` task 4.2;
AC-6.1, AC-6.3, AC-6.4; design § Data flow ``verify --offline`` and ``verify``, D10, D11 and § Correctness Properties;
and issue #171, ``tasks.md`` task 3.1, for the history report: AC-4.1, design D7).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_lock.py`` loads it. The engine is loaded by ``load_installer(monkeypatch=...)`` in each
test's own body, inside its ``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a
``@given`` function (the ``tasks.md`` preamble), and ``verifying.py`` is the first engine module each test imports, so a
missing ``verifying.py`` fails each test on that assertion. Each name a test reads is asserted defined before it is
read.

The interface these tests fix for ``framework_installer.verifying`` (design § Components names the symbols; task 4.4
builds this):

* ``VerifyReport``: one verify report. How it is built is not fixed here: ``check_offline`` and ``check_release``
  return one each.

  * ``entries``: the paths the report names, each a ``(word, path)`` pair of two ``str`` (a ``tuple``, or a
    ``NamedTuple`` of two fields), ordered by path; a report names a path at most once. The words are those of
    § Data flow: ``missing`` and ``differs`` for a locked file that is missing or differs from its recorded digest
    and that the lock does not list as left to the update run's merge; ``left to merge`` for such a file that the
    lock lists (AC-6.1); ``release differs`` for a lock entry whose source path or recorded digest is not the
    release's (AC-6.4).
  * ``drift``: a ``bool``, true exactly when an entry's word is ``missing``, ``differs`` or ``release differs``. It is
    D10's drift status 20; a ``left to merge`` entry alone is not drift (AC-6.1).
  * ``lines()``: the report's lines, one per entry in the order of ``entries``, each the word, a TAB and the path, as
    ``plan`` prints its lines (§ Data flow ``plan`` step 4), with no line feed. A path can hold a space and a word
    can hold one (``left to merge``), so the TAB is what separates them.

* ``check_offline(*, lock, project)``: the report of ``verify --offline`` (§ Data flow, step 2). ``lock`` is a
  ``lock.Lock`` and ``project`` a ``project.Project``. For each install path of ``lock.files`` it takes
  ``project.state_of(path=..., digest=lock.digests[path])``: a ``same`` path is not named, and a ``missing`` or
  ``differs`` path is named by that word, or ``left to merge`` when ``lock.left_to_merge`` lists it. A file at a path
  the lock does not record is never named, and a file that matches its digest except for CRLF line endings is
  ``same`` (D11, AC-6.3). It starts no process.
* ``check_release(*, lock, release_files)``: the release half of ``verify`` (§ Data flow ``verify``).
  ``release_files`` are the ``release.ReleaseFile`` objects ``read_release`` gives for the lock's tag, the present
  trees and the lock's groups. Each lock entry is matched with the ``ReleaseFile`` of its install path, and it is
  named ``release differs`` when its ``files`` source path is not that file's ``source_path`` or its recorded digest
  is not ``checksums.digest(data=...)`` of that file's ``content``, whether or not ``left_to_merge`` lists it. An
  entry equal to its ``ReleaseFile`` is not named. A lock entry no ``ReleaseFile`` matches is not fixed here.
* ``check_history(lock=..., previous=...)`` (issue #171, design D7, AC-4.1): the history half of ``verify``. ``lock``
  is a ``lock.Lock`` and ``previous`` the release tag the previous commit's lock records, or None when there is none
  (D7 "Nothing to compare": ``VerifyCommand.previous_release`` gives None, and § Data flow ``verify`` passes it to
  ``check_history``). The report names one entry, the word ``unheld rollback`` (``WORD_UNHELD_ROLLBACK``) with
  ``previous`` as its path, exactly when ``lock.release_tag`` orders before ``previous`` by ``release_tag_key`` and
  ``previous`` is not in ``lock.holds``; otherwise, and without ``previous``, it names nothing. ``WORD_UNHELD_ROLLBACK``
  joins ``DRIFT_WORDS``, so such a report is drift.

Rows:

* ``test_offline_report`` (AC-6.1): Hypothesis over the fixture's install paths of the older release, each locked or
  not, each with a file on disk that is absent, as recorded, CRLF, edited, emptied, with lone CRs or the newer
  release's content, and each locked path listed in ``left_to_merge`` or not. In a fresh temporary project root per
  example, read through ``Project(root=...)``, the ``missing``/``differs`` entries are the locked paths that are
  missing or differ (the test's own CR LF reading and ``hashlib`` digest) and are not listed, the ``left to merge``
  entries are those that are listed, no other word appears, the entries are ordered by path, ``drift`` is true exactly
  when the first set is non-empty, and ``lines()`` are the word, a TAB and the path.
* ``test_crlf_not_named`` (AC-6.3, D11): Hypothesis over LF contents (no CR LF; lone CRs among them, as a release blob
  holds no CR LF) at the fixture's install paths, each written with some, all or none of its LFs as CR LF and listed
  or not: none of them is named, while a control file beside them whose content differs is named ``differs``.
* ``test_release_report`` (AC-6.4): over ``make_framework``'s older release read with ``read_release`` from the
  project's cache for both trees and the ``github`` group, a lock equal to the fixture's literal install (sources from
  ``INSTALL_SOURCES``, digests the test's own ``hashlib`` digests of ``INSTALLED``) is named nowhere, and a lock with
  one entry's source path changed, one entry's digest changed (another release's content), one entry with both changed
  (the Kiro rewrite's un-rewritten blob as its digest) and one listed entry with its digest changed names exactly those
  four ``release differs``; a listed entry equal to its ``ReleaseFile`` is not named.
* ``test_check_history`` (AC-4.1, D7): ``WORD_UNHELD_ROLLBACK`` is ``unheld rollback`` and ``DRIFT_WORDS`` is the three
  words above and it. Over the literal ``HISTORY_CASES`` (moved back with no hold, held, holding only other tags or a
  tag of equal order but other text; the same tag; an equal order; moved forward; a counter ``.9`` before ``.10``,
  which orders the other way as text) and a Hypothesis property over a lock tag, a previous tag and holds drawn from
  ``TAG_ORDER``, the report names ``unheld rollback`` and the previous tag exactly when the test's own order puts the
  lock's tag before it and the holds do not hold it, its ``drift`` is true exactly then, and its ``lines()`` are the
  word, a TAB and the tag. Each lock carries the fixture's install as its entries, so a report naming a file fails.
* ``test_check_history_without_previous`` (AC-4.1 with D7 "Nothing to compare"): ``previous`` None names nothing, for
  every lock tag of ``TAG_ORDER``, with no hold and with every one.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_verifying.py`` (needs git on PATH for
``test_release_report``; no network).
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import inspect
import itertools
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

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
VERIFYING_MODULE = "verifying"
LOCK_MODULE = "lock"
PROJECT_MODULE = "project"
RELEASE_MODULE = "release"
GIT_MODULE = "git"
NAME_VERIFY_REPORT = "VerifyReport"
NAME_CHECK_OFFLINE = "check_offline"
NAME_CHECK_RELEASE = "check_release"
NAME_LOCK = "Lock"
NAME_PROJECT = "Project"
NAME_READ_RELEASE = "read_release"
NAME_CACHE_GIT = "CacheGit"
METHOD_ENSURE = "ensure"
METHOD_ENSURE_RELEASE = "ensure_release"
CACHE_METHODS = (METHOD_ENSURE, METHOD_ENSURE_RELEASE)
ATTRIBUTE_ENTRIES = "entries"
ATTRIBUTE_DRIFT = "drift"
METHOD_LINES = "lines"

# --- The report's words (design § Data flow, `verify --offline` and `verify`) ---------------------------------------
MISSING = "missing"
DIFFERS = "differs"
SAME = "same"
LEFT_TO_MERGE = "left to merge"
RELEASE_DIFFERS = "release differs"
OFFLINE_WORDS = frozenset({MISSING, DIFFERS, LEFT_TO_MERGE})
#: The words that are drift (D10's status 20); `left to merge` is not (AC-6.1).
DRIFT_WORDS = frozenset({MISSING, DIFFERS, RELEASE_DIFFERS})
LINE_SEPARATOR = "\t"

# --- The lock the tests build (design § Lock and checksum file) -----------------------------------------------------
LOCK_TAG = fx.OLDER_TAG
LOCK_GROUPS: Tuple[str, ...] = (fx.GROUP_GITHUB,)
ALL_TREES: Tuple[str, ...] = (fx.TREE_CLAUDE, fx.TREE_KIRO)
ALL_PARTS: Tuple[str, ...] = (fx.TREE_SHARED, fx.GROUP_GITHUB, fx.TREE_CLAUDE, fx.TREE_KIRO)
#: What an install of the older release for both trees and the group records, install path to installed content.
RECORDED: Mapping[str, bytes] = fx.installed_files(tag=fx.OLDER_TAG, parts=ALL_PARTS)
NEWER_CONTENTS: Mapping[str, bytes] = fx.installed_files(tag=fx.NEWER_TAG, parts=ALL_PARTS)
PATHS: Tuple[str, ...] = tuple(sorted(RECORDED))
LF = b"\n"
CR = b"\r"
CRLF = b"\r\n"
LOCAL_EDIT = b"A local edit\n"
EXAMPLE_ROOT = "example-{index}"

# --- How a path's file stands on disk (`test_offline_report`) -------------------------------------------------------
DISK_NONE = "no file"
DISK_EXACT = "as recorded"
DISK_CRLF = "every LF as CR LF"
DISK_EDITED = "a line added"
DISK_EMPTIED = "emptied"
DISK_LONE_CR = "each LF a lone CR"
DISK_NEWER = "the newer release's"
DISK_VARIANTS: Tuple[str, ...] = (
    DISK_NONE,
    DISK_EXACT,
    DISK_CRLF,
    DISK_EDITED,
    DISK_EMPTIED,
    DISK_LONE_CR,
    DISK_NEWER,
)
#: One path's case: whether the lock records it, how its file stands on disk, whether `left_to_merge` lists it.
PathCase = Tuple[bool, str, bool]

# --- The control file of `test_crlf_not_named` ----------------------------------------------------------------------
CONTROL_TARGET = "scripts/control.py"
CONTROL_SOURCE = f"{fx.SCRIPTS_SOURCE_PREFIX}control.py"
CONTROL_RECORDED = b"CONTROL = 'recorded'\n"
CONTROL_ON_DISK = b"CONTROL = 'edited'\n"

# --- The lock edits of `test_release_report` ------------------------------------------------------------------------
#: Lock entries whose recorded source path is not the release's.
SOURCE_EDITS: Mapping[str, str] = {
    fx.TOOL_TARGET: fx.UNMAPPED_SOURCE,
    fx.GUIDE_TARGET: f"{fx.DOCS_PREFIX}other.md",
}
#: Lock entries whose recorded digest is that of another content than the release installs: another release's, the
#: Kiro rewrite's un-rewritten blob, a local edit.
DIGEST_EDITS: Mapping[str, bytes] = {
    fx.HOOKS_TARGET: fx.HOOKS_NEWER,
    fx.GUIDE_TARGET: fx.GUIDE_OLDER,
    fx.HOUSE_RULES_TARGET: fx.HOUSE_RULES + LOCAL_EDIT,
}
#: The entries the lock lists as left to the merge: one with its digest changed, one equal to its release file.
RELEASE_LISTED: Tuple[str, ...] = (fx.HOUSE_RULES_TARGET, fx.AGENT_TARGET)
RELEASE_DIFFERS_PATHS: Tuple[str, ...] = tuple(sorted({*SOURCE_EDITS, *DIGEST_EDITS}))

# --- The property domains -------------------------------------------------------------------------------------------
PROPERTY_EXAMPLES = 150
SEGMENT_MAX_SIZE = 16
SEGMENTS_MAX = 6
MASK_MAX_SIZE = 8
#: Line texts with a lone CR inside them; none ends in CR, so a join with LF makes no CR LF.
SEGMENT_EXAMPLES: Tuple[bytes, ...] = (b"", b" ", b"a\rb", b"\r ", b"# House rules")


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def lf_reading(*, data: bytes) -> bytes:
    """`data` with each CR LF read as LF (design D11, the reading of `test/test_toolchain_integrity.py`)."""
    return data.replace(CRLF, LF)


def lf_digest(*, data: bytes) -> str:
    """The SHA-256 of `data` with each CR LF read as LF, as lower-case hexadecimal digits (D11)."""
    hasher = hashlib.sha256()
    hasher.update(lf_reading(data=data))
    return hasher.hexdigest()


def expected_state(*, on_disk: Optional[bytes], recorded: bytes) -> str:
    """A locked path's state by the test's own reading: no file is `missing`, a file whose CR LF reading equals the
    recorded content's is `same`, and any other file `differs`."""
    if on_disk is None:
        return MISSING
    return SAME if lf_reading(data=on_disk) == lf_reading(data=recorded) else DIFFERS


def build_lock(
    *, lock_module: ModuleType, files: Mapping[str, str], digests: Mapping[str, str], listed: Sequence[str]
) -> Any:
    """The engine's `Lock` of the older release with the `github` group, `files` and `digests`, `listed` left to the
    merge."""
    return lock_module.Lock(
        release_tag=LOCK_TAG,
        groups=LOCK_GROUPS,
        files=dict(files),
        digests=dict(digests),
        left_to_merge=tuple(listed),
    )


def by_path(entry: Tuple[str, str]) -> Tuple[str, str]:
    """The order of a report's entries: by path."""
    word, path = entry
    return path, word


def numbered_roots(*, base: Path) -> Iterator[Path]:
    """A fresh project root under `base` for each example of a property."""
    for index in itertools.count():
        root = base / EXAMPLE_ROOT.format(index=index)
        root.mkdir(parents=True)
        yield root


# --- Reading a report -----------------------------------------------------------------------------------------------


def entries_of(*, report: Any, report_class: type) -> List[Tuple[str, str]]:
    """A `VerifyReport`'s entries as `(word, path)` pairs, in its order; the report is asserted a `VerifyReport` whose
    entries are pairs of two `str`."""
    assert isinstance(report, report_class), f"the check returned {type(report).__name__}, not a VerifyReport"
    assert hasattr(report, ATTRIBUTE_ENTRIES), "a VerifyReport carries no entries (the interface above)"
    entries = list(getattr(report, ATTRIBUTE_ENTRIES))
    malformed = [
        entry
        for entry in entries
        if not isinstance(entry, tuple) or len(entry) != 2 or not all(isinstance(part, str) for part in entry)
    ]
    assert malformed == [], f"a VerifyReport's entries are (word, path) pairs of two str, not {malformed!r}"
    return [(word, path) for word, path in entries]


def drift_of(*, report: Any) -> bool:
    """A `VerifyReport`'s `drift`, asserted a `bool`."""
    assert hasattr(report, ATTRIBUTE_DRIFT), "a VerifyReport carries no drift (the interface above)"
    drift = report.drift
    assert isinstance(drift, bool), f"a VerifyReport's drift is {drift!r}, not a bool"
    return drift


def lines_of(*, report: Any) -> List[str]:
    """A `VerifyReport`'s `lines()`."""
    assert callable(getattr(report, METHOD_LINES, None)), "a VerifyReport defines no method lines (the interface above)"
    return list(report.lines())


def expected_lines(*, entries: Sequence[Tuple[str, str]]) -> List[str]:
    """The lines of `entries`: the word, a TAB and the path, as `plan` prints its lines."""
    return [f"{word}{LINE_SEPARATOR}{path}" for word, path in entries]


def report_failures(*, report: Any, report_class: type, expected: Sequence[Tuple[str, str]]) -> List[str]:
    """Each way `report` departs from naming exactly `expected` (in order), its `drift` and its `lines()`."""
    entries = entries_of(report=report, report_class=report_class)
    failures: List[str] = []
    if entries != list(expected):
        failures.append(f"the report names {entries}, not {list(expected)}")
    expected_drift = any(word in DRIFT_WORDS for word, _ in expected)
    drift = drift_of(report=report)
    if drift is not expected_drift:
        failures.append(f"the report's drift is {drift}, not {expected_drift}, for the entries {list(expected)}")
    lines = lines_of(report=report)
    if lines != expected_lines(entries=expected):
        failures.append(f"the report's lines are {lines!r}, not {expected_lines(entries=expected)!r}")
    return failures


# --- AC-6.1: the offline report -------------------------------------------------------------------------------------


def disk_bytes(*, variant: str, path: str) -> Optional[bytes]:
    """What the project holds at `path` for `variant`, against the content the lock records there; None for no
    file."""
    recorded = RECORDED[path]
    variants: Dict[str, Optional[bytes]] = {
        DISK_NONE: None,
        DISK_EXACT: recorded,
        DISK_CRLF: recorded.replace(LF, CRLF),
        DISK_EDITED: recorded + LOCAL_EDIT,
        DISK_EMPTIED: b"",
        DISK_LONE_CR: recorded.replace(LF, CR),
        DISK_NEWER: NEWER_CONTENTS.get(path, b""),
    }
    return variants[variant]


def expected_offline(*, cases: Mapping[str, PathCase]) -> List[Tuple[str, str]]:
    """AC-6.1 by the test's own reading: each locked path that is missing or differs, named `left to merge` when it
    is listed and by its state otherwise, ordered by path."""
    entries: List[Tuple[str, str]] = []
    for path in sorted(cases):
        locked, variant, listed = cases[path]
        if not locked:
            continue
        state = expected_state(on_disk=disk_bytes(variant=variant, path=path), recorded=RECORDED[path])
        if state != SAME:
            entries.append((LEFT_TO_MERGE if listed else state, path))
    return entries


def write_project(*, root: Path, cases: Mapping[str, PathCase]) -> None:
    """Each case's file under `root`, locked or not; a `no file` case writes nothing."""
    for path, (_, variant, _) in cases.items():
        data = disk_bytes(variant=variant, path=path)
        if data is not None:
            fx.write_bytes(path=root / path, data=data)


def offline_lock(*, lock_module: ModuleType, cases: Mapping[str, PathCase]) -> Any:
    """The lock of the locked cases: the fixture's sources, the recorded contents' digests, the listed ones left to
    the merge."""
    locked = [path for path, (is_locked, _, _) in cases.items() if is_locked]
    listed = [path for path in locked if cases[path][2]]
    return build_lock(
        lock_module=lock_module,
        files={path: fx.INSTALL_SOURCES[path] for path in locked},
        digests={path: lf_digest(data=RECORDED[path]) for path in locked},
        listed=listed,
    )


def offline_failures(*, entries: Sequence[Tuple[str, str]], expected: Sequence[Tuple[str, str]]) -> List[str]:
    """Each clause of AC-6.1 the named entries break: the `missing`/`differs` set, the `left to merge` set, no other
    word, and the order by path."""
    failures: List[str] = []
    named_drift = {(word, path) for word, path in entries if word in (MISSING, DIFFERS)}
    wanted_drift = {(word, path) for word, path in expected if word in (MISSING, DIFFERS)}
    if named_drift != wanted_drift:
        failures.append(f"the missing/differs entries are {sorted(named_drift)}, not {sorted(wanted_drift)}")
    named_merge = {path for word, path in entries if word == LEFT_TO_MERGE}
    wanted_merge = {path for word, path in expected if word == LEFT_TO_MERGE}
    if named_merge != wanted_merge:
        failures.append(f"the left to merge entries are {sorted(named_merge)}, not {sorted(wanted_merge)}")
    foreign = sorted({word for word, _ in entries} - OFFLINE_WORDS)
    if foreign:
        failures.append(f"the offline report names the words {foreign}")
    if list(entries) != sorted(entries, key=by_path) or len({path for _, path in entries}) != len(entries):
        failures.append(f"the entries {list(entries)} are not ordered by path, one per path")
    return failures


PATH_CASES = st.tuples(st.booleans(), st.sampled_from(DISK_VARIANTS), st.booleans())
PROJECT_CASES = st.fixed_dictionaries(mapping={path: PATH_CASES for path in PATHS})
#: Every state on each side of `left_to_merge`, and a file the lock does not record.
MIXED_CASES: Dict[str, PathCase] = {
    fx.TOOL_TARGET: (True, DISK_EXACT, False),
    fx.PRE_COMMIT_TARGET: (True, DISK_NONE, False),
    fx.GITHUB_TOOL_TARGET: (True, DISK_NONE, True),
    fx.HOOKS_TARGET: (True, DISK_NEWER, False),
    fx.UTIL_TARGET: (True, DISK_LONE_CR, True),
    fx.HOUSE_RULES_TARGET: (True, DISK_EDITED, True),
    fx.DROPPED_RULE_TARGET: (False, DISK_EDITED, False),
    fx.AGENT_TARGET: (True, DISK_CRLF, True),
    fx.GUIDE_TARGET: (True, DISK_EMPTIED, False),
}
#: Every locked path differs and is listed: left to merge everywhere, and no drift.
ALL_LISTED_CASES: Dict[str, PathCase] = {path: (True, DISK_EDITED, True) for path in PATHS}


def test_offline_report(tmp_path: Path) -> None:
    """AC-6.1, § Data flow `verify --offline`: the `missing`/`differs` entries are the locked paths that are missing or
    differ and are not listed, the `left to merge` entries those that are listed, and the report is drift exactly when
    the first set is non-empty."""
    assert {word for word, _ in expected_offline(cases=MIXED_CASES)} == OFFLINE_WORDS, "the mixed case misses a word"
    assert all(word == LEFT_TO_MERGE for word, _ in expected_offline(cases=ALL_LISTED_CASES)), "a listed path drifts"
    roots = numbered_roots(base=tmp_path)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        verifying = installer.module(name=VERIFYING_MODULE, names=(NAME_VERIFY_REPORT, NAME_CHECK_OFFLINE))
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK,))
        project = installer.module(name=PROJECT_MODULE, names=(NAME_PROJECT,))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(cases=PROJECT_CASES)
        @hypothesis.example(cases=MIXED_CASES)
        @hypothesis.example(cases=ALL_LISTED_CASES)
        def the_offline_report(cases: Dict[str, PathCase]) -> None:
            root = next(roots)
            write_project(root=root, cases=cases)
            lock = offline_lock(lock_module=lock_module, cases=cases)
            report = verifying.check_offline(lock=lock, project=project.Project(root=root))
            expected = expected_offline(cases=cases)
            entries = entries_of(report=report, report_class=verifying.VerifyReport)
            failures = offline_failures(entries=entries, expected=expected)
            failures.extend(report_failures(report=report, report_class=verifying.VerifyReport, expected=expected))
            assert failures == [], f"check_offline for the cases {cases}: {failures}"

        the_offline_report()


# --- AC-6.3: CRLF line endings are not drift ------------------------------------------------------------------------


def ends_without_cr(segment: bytes) -> bool:
    """A line text that neither holds CR LF nor ends in CR, so joining such texts with LF makes no CR LF."""
    return CRLF not in segment and not segment.endswith(CR)


def lf_content(segments: List[bytes]) -> bytes:
    return LF.join(segments)


def holds_no_crlf(content: bytes) -> bool:
    return CRLF not in content


def with_crlf(*, content: bytes, mask: Sequence[bool]) -> bytes:
    """`content` with its LFs as CR LF where `mask` (repeated as needed) says so, and as LF elsewhere."""
    lines = content.split(sep=LF)
    joined = lines[0]
    for index, line in enumerate(lines[1:]):
        joined += (CRLF if mask[index % len(mask)] else LF) + line
    return joined


SEGMENTS = st.one_of(st.binary(max_size=SEGMENT_MAX_SIZE), st.sampled_from(SEGMENT_EXAMPLES)).filter(ends_without_cr)
LF_CONTENTS = st.one_of(
    st.lists(elements=SEGMENTS, max_size=SEGMENTS_MAX).map(lf_content),
    st.sampled_from(tuple(RECORDED.values())),
).filter(holds_no_crlf)
MASKS = st.lists(elements=st.booleans(), min_size=1, max_size=MASK_MAX_SIZE)
CRLF_FILES = st.dictionaries(
    keys=st.sampled_from(PATHS), values=st.tuples(LF_CONTENTS, MASKS, st.booleans()), min_size=1
)
#: Every fixture file as recorded, with every LF as CR LF, half of them listed.
ALL_CRLF_FILES: Dict[str, Tuple[bytes, List[bool], bool]] = {
    path: (RECORDED[path], [True], index % 2 == 0) for index, path in enumerate(PATHS)
}


def test_crlf_not_named(tmp_path: Path) -> None:
    """AC-6.3, D11: a file equal to its recorded content except for CRLF line endings is never named, listed or not;
    a control file beside it whose content differs is named `differs`."""
    roots = numbered_roots(base=tmp_path)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        verifying = installer.module(name=VERIFYING_MODULE, names=(NAME_VERIFY_REPORT, NAME_CHECK_OFFLINE))
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK,))
        project = installer.module(name=PROJECT_MODULE, names=(NAME_PROJECT,))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(files=CRLF_FILES)
        @hypothesis.example(files=ALL_CRLF_FILES)
        def the_crlf_property(files: Dict[str, Tuple[bytes, List[bool], bool]]) -> None:
            root = next(roots)
            on_disk = {path: with_crlf(content=content, mask=mask) for path, (content, mask, _) in files.items()}
            unread = [path for path, data in on_disk.items() if lf_reading(data=data) != files[path][0]]
            assert unread == [], f"the test's CRLF forms of {unread} do not read back as their content"
            for path, data in {**on_disk, CONTROL_TARGET: CONTROL_ON_DISK}.items():
                fx.write_bytes(path=root / path, data=data)
            recorded = {**{path: content for path, (content, _, _) in files.items()}, CONTROL_TARGET: CONTROL_RECORDED}
            lock = build_lock(
                lock_module=lock_module,
                files={**{path: fx.INSTALL_SOURCES[path] for path in files}, CONTROL_TARGET: CONTROL_SOURCE},
                digests={path: lf_digest(data=content) for path, content in recorded.items()},
                listed=[path for path, (_, _, listed) in files.items() if listed],
            )
            report = verifying.check_offline(lock=lock, project=project.Project(root=root))
            entries = entries_of(report=report, report_class=verifying.VerifyReport)
            named = sorted(path for _, path in entries if path != CONTROL_TARGET)
            assert named == [], f"files equal to their recorded content but for CR LF are named: {entries}"
            assert entries == [(DIFFERS, CONTROL_TARGET)], f"the edited control file is not the one entry: {entries}"

        the_crlf_property()


# --- AC-6.4: the lock against its release ---------------------------------------------------------------------------


def literal_release() -> List[Tuple[str, str, bytes]]:
    """The fixture's older release for both trees and the group: install path, source path, installed content."""
    return sorted((path, fx.INSTALL_SOURCES[path], content) for path, content in RECORDED.items())


def equal_lock(*, lock_module: ModuleType) -> Any:
    """The lock an install of the older release for both trees and the group records, one equal entry listed."""
    return build_lock(
        lock_module=lock_module,
        files={path: fx.INSTALL_SOURCES[path] for path in RECORDED},
        digests={path: lf_digest(data=content) for path, content in RECORDED.items()},
        listed=(fx.AGENT_TARGET,),
    )


def edited_lock(*, lock_module: ModuleType) -> Any:
    """The installed lock with `SOURCE_EDITS` and `DIGEST_EDITS` applied, `RELEASE_LISTED` left to the merge."""
    files = {path: SOURCE_EDITS.get(path, fx.INSTALL_SOURCES[path]) for path in RECORDED}
    digests = {path: lf_digest(data=DIGEST_EDITS.get(path, content)) for path, content in RECORDED.items()}
    return build_lock(lock_module=lock_module, files=files, digests=digests, listed=RELEASE_LISTED)


def edit_defects() -> List[str]:
    """Each edit of `test_release_report` that changes nothing: a source path or digest equal to the release's."""
    defects = [path for path, source in SOURCE_EDITS.items() if source == fx.INSTALL_SOURCES[path]]
    defects.extend(
        path for path, content in DIGEST_EDITS.items() if lf_digest(data=content) == lf_digest(data=RECORDED[path])
    )
    return defects


def test_release_report(tmp_path: Path) -> None:
    """AC-6.4, § Data flow `verify`: `check_release` names `release differs` every lock entry whose source path or
    recorded digest is not its `ReleaseFile`'s, listed or not, and names no entry equal to its `ReleaseFile`."""
    assert edit_defects() == [], "an edit of the test leaves its entry equal to the release"
    unchanged: Set[str] = set(RECORDED) - set(RELEASE_DIFFERS_PATHS)
    assert fx.AGENT_TARGET in unchanged, "the listed entry equal to its release file is edited"
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    fixture = fx.make_project(tmp_path=tmp_path, trees=ALL_TREES)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        verifying = installer.module(name=VERIFYING_MODULE, names=(NAME_VERIFY_REPORT, NAME_CHECK_RELEASE))
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK,))
        release_module = installer.module(name=RELEASE_MODULE, names=(NAME_READ_RELEASE,))
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        for method in CACHE_METHODS:
            assert callable(getattr(git.CacheGit, method, None)), f"CacheGit defines no method {method} (design D8)"
        cache = git.CacheGit.ensure(root=fixture.root, common_dir=fixture.root / fx.GIT_DIR_NAME, source=framework.url)
        cache.ensure_release(tag=LOCK_TAG, source=framework.url)
        release_files = release_module.read_release(cache=cache, tag=LOCK_TAG, trees=ALL_TREES, groups=LOCK_GROUPS)
        read = sorted((item.install_path, item.source_path, item.content) for item in release_files)
        equal_report = verifying.check_release(lock=equal_lock(lock_module=lock_module), release_files=release_files)
        edited_report = verifying.check_release(lock=edited_lock(lock_module=lock_module), release_files=release_files)
        report_class = verifying.VerifyReport
    assert read == literal_release(), f"read_release gave {read}, not the fixture's literal {literal_release()}"
    equal_failures = report_failures(report=equal_report, report_class=report_class, expected=[])
    assert equal_failures == [], f"a lock equal to its release: {equal_failures}"
    expected = [(RELEASE_DIFFERS, path) for path in RELEASE_DIFFERS_PATHS]
    edited_failures = report_failures(report=edited_report, report_class=report_class, expected=expected)
    assert edited_failures == [], (
        f"a lock with the sources of {sorted(SOURCE_EDITS)} and the digests of {sorted(DIGEST_EDITS)} edited: "
        f"{edited_failures}"
    )


# --- AC-4.1: the history report (issue #171, design D7) ---------------------------------------------------------------
NAME_CHECK_HISTORY = "check_history"
NAME_WORD_UNHELD_ROLLBACK = "WORD_UNHELD_ROLLBACK"
NAME_DRIFT_WORDS = "DRIFT_WORDS"
HISTORY_NAMES: Tuple[str, ...] = (NAME_VERIFY_REPORT, NAME_CHECK_HISTORY, NAME_WORD_UNHELD_ROLLBACK, NAME_DRIFT_WORDS)
#: The keywords `check_history` is called with (D7, `check_history(lock, previous)`).
HISTORY_PARAMETERS: Tuple[str, ...] = ("lock", "previous")
#: The `Lock` field of the release tags a lock holds (#171 D1).
FIELD_HOLDS = "holds"
UNHELD_ROLLBACK = "unheld rollback"
#: The engine's drift words once `unheld rollback` joins them (D7).
HISTORY_DRIFT_WORDS: FrozenSet[str] = DRIFT_WORDS | {UNHELD_ROLLBACK}
EARLIER_YEAR_TAG = "v1999.12.31"
EQUAL_TO_NEWER_TAG = "v2000.01.03.0"
COUNTER_ONE_TAG = "v2000.01.03.1"
COUNTER_NINE_TAG = "v2000.01.03.9"
COUNTER_TEN_TAG = "v2000.01.03.10"
#: Release tags and their order by the test's own reading, `(year, month, day, N)` with N = 0 when absent: a counter
#: orders as an integer, so `.10` comes after `.9` though it sorts before it as text, and `v2000.01.03.0` orders equal
#: to `v2000.01.03`.
TAG_ORDER: Mapping[str, Tuple[int, int, int, int]] = {
    EARLIER_YEAR_TAG: (1999, 12, 31, 0),
    fx.OLDER_TAG: (2000, 1, 2, 0),
    fx.NEWER_TAG: (2000, 1, 3, 0),
    EQUAL_TO_NEWER_TAG: (2000, 1, 3, 0),
    COUNTER_ONE_TAG: (2000, 1, 3, 1),
    COUNTER_NINE_TAG: (2000, 1, 3, 9),
    COUNTER_TEN_TAG: (2000, 1, 3, 10),
    fx.SIDE_TAG: (2000, 1, 4, 0),
    fx.ABSENT_TAG: (2000, 1, 5, 0),
}
HISTORY_TAGS: Tuple[str, ...] = tuple(sorted(TAG_ORDER))
NO_HOLDS: FrozenSet[str] = frozenset()
#: One case of the history report: the lock's tag, the previous commit's lock's tag (None: no previous), the holds.
HistoryCase = Tuple[str, Optional[str], FrozenSet[str]]
#: Each side of AC-4.1's condition, by name.
HISTORY_CASES: Mapping[str, HistoryCase] = {
    "moved back with no hold": (fx.OLDER_TAG, fx.NEWER_TAG, NO_HOLDS),
    "moved back and held": (fx.OLDER_TAG, fx.NEWER_TAG, frozenset({fx.NEWER_TAG})),
    "moved back, held among other holds": (fx.OLDER_TAG, fx.NEWER_TAG, frozenset({fx.NEWER_TAG, fx.SIDE_TAG})),
    "moved back holding other tags only": (fx.OLDER_TAG, fx.NEWER_TAG, frozenset({fx.SIDE_TAG, COUNTER_ONE_TAG})),
    "moved back holding an equal order's other text": (fx.OLDER_TAG, fx.NEWER_TAG, frozenset({EQUAL_TO_NEWER_TAG})),
    "moved back across a year": (EARLIER_YEAR_TAG, fx.ABSENT_TAG, NO_HOLDS),
    "the same tag": (fx.NEWER_TAG, fx.NEWER_TAG, NO_HOLDS),
    "an equal order": (EQUAL_TO_NEWER_TAG, fx.NEWER_TAG, NO_HOLDS),
    "moved forward": (fx.NEWER_TAG, fx.OLDER_TAG, NO_HOLDS),
    "a counter .9 before .10": (COUNTER_NINE_TAG, COUNTER_TEN_TAG, NO_HOLDS),
    "a counter .10 after .9": (COUNTER_TEN_TAG, COUNTER_NINE_TAG, NO_HOLDS),
}
HISTORY_TAG_VALUES = st.sampled_from(elements=HISTORY_TAGS)
HISTORY_CASE_VALUES = st.tuples(HISTORY_TAG_VALUES, HISTORY_TAG_VALUES, st.frozensets(elements=HISTORY_TAG_VALUES))


def tag_order_defects() -> List[str]:
    """Each tag of `TAG_ORDER` whose text does not spell its order: `v`, the date's digits and the counter, which a tag
    of counter 0 may leave out."""
    defects: List[str] = []
    for tag, (year, month, day, counter) in TAG_ORDER.items():
        date_text = f"v{year:04d}.{month:02d}.{day:02d}"
        spellings = {f"{date_text}.{counter}"} | ({date_text} if counter == 0 else set())
        if tag not in spellings:
            defects.append(tag)
    return defects


def expected_history(*, case: HistoryCase) -> List[Tuple[str, str]]:
    """AC-4.1 by the test's own reading: `unheld rollback` and the previous tag when the lock's tag orders before it
    and the lock does not hold it (D7: `previous` is not in `lock.holds`); nothing otherwise, and nothing without a
    previous tag (D7 "Nothing to compare")."""
    release_tag, previous, holds = case
    if previous is None or previous in holds or TAG_ORDER[release_tag] >= TAG_ORDER[previous]:
        return []
    return [(UNHELD_ROLLBACK, previous)]


def history_lock(*, lock_module: ModuleType, case: HistoryCase) -> Any:
    """The engine's `Lock` of the case's tag holding the case's holds, with the fixture's install of the older release
    as its entries, so a history report that names a file is caught."""
    release_tag, _, holds = case
    return lock_module.Lock(
        release_tag=release_tag,
        groups=LOCK_GROUPS,
        files={path: fx.INSTALL_SOURCES[path] for path in RECORDED},
        digests={path: lf_digest(data=content) for path, content in RECORDED.items()},
        left_to_merge=(fx.AGENT_TARGET,),
        holds=tuple(sorted(holds)),
    )


def history_interface_failures(*, verifying: ModuleType, lock_module: ModuleType) -> List[str]:
    """Each keyword the history tests pass that the engine does not take: `check_history`'s `lock` and `previous`
    (D7) and the `Lock` field `holds` (#171 D1)."""
    parameters = inspect.signature(obj=verifying.check_history).parameters
    missing = [name for name in HISTORY_PARAMETERS if name not in parameters]
    failures = [f"check_history takes no keyword {name} (design D7)" for name in missing]
    if FIELD_HOLDS not in {field.name for field in dataclasses.fields(lock_module.Lock)}:
        failures.append(f"Lock has no field {FIELD_HOLDS} (design D1)")
    return failures


def history_failures(*, verifying: ModuleType, lock_module: ModuleType, case: HistoryCase) -> List[str]:
    """Each way `check_history` of `case` departs from AC-4.1 by the test's own reading: its entries, its `drift`
    (an `unheld rollback` is drift, D7) and its `lines()`."""
    release_tag, previous, holds = case
    report = verifying.check_history(lock=history_lock(lock_module=lock_module, case=case), previous=previous)
    expected = expected_history(case=case)
    failures: List[str] = []
    entries = entries_of(report=report, report_class=verifying.VerifyReport)
    if entries != expected:
        failures.append(f"the report names {entries}, not {expected}")
    expected_drift = any(word in HISTORY_DRIFT_WORDS for word, _ in expected)
    drift = drift_of(report=report)
    if drift is not expected_drift:
        failures.append(f"the report's drift is {drift}, not {expected_drift}")
    lines = lines_of(report=report)
    if lines != expected_lines(entries=expected):
        failures.append(f"the report's lines are {lines!r}, not {expected_lines(entries=expected)!r}")
    where = f"check_history of a lock of {release_tag} holding {sorted(holds)}, the previous tag {previous}"
    return [f"{where}: {failure}" for failure in failures]


def test_check_history() -> None:
    """AC-4.1, D7: `check_history` names `unheld rollback` and the previous tag, the tag in the entry's path, exactly
    when the lock's tag orders before it and the lock does not hold it; `WORD_UNHELD_ROLLBACK` joins `DRIFT_WORDS`."""
    assert tag_order_defects() == [], f"the test's tag order does not spell its tags: {tag_order_defects()}"
    sides = {name: bool(expected_history(case=case)) for name, case in HISTORY_CASES.items()}
    assert set(sides.values()) == {True, False}, f"the literal cases miss a side of AC-4.1: {sides}"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        verifying = installer.module(name=VERIFYING_MODULE, names=HISTORY_NAMES)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK,))
        assert verifying.WORD_UNHELD_ROLLBACK == UNHELD_ROLLBACK, (
            f"WORD_UNHELD_ROLLBACK is {verifying.WORD_UNHELD_ROLLBACK!r}, not {UNHELD_ROLLBACK!r} (AC-4.1)"
        )
        drift_words = set(verifying.DRIFT_WORDS)
        assert drift_words == HISTORY_DRIFT_WORDS, (
            f"DRIFT_WORDS is {sorted(drift_words)}, not {sorted(HISTORY_DRIFT_WORDS)} (D7: the word joins them)"
        )
        interface = history_interface_failures(verifying=verifying, lock_module=lock_module)
        assert interface == [], f"the history interface: {interface}"
        literal = {
            name: history_failures(verifying=verifying, lock_module=lock_module, case=case)
            for name, case in HISTORY_CASES.items()
        }
        broken = {name: failures for name, failures in literal.items() if failures}
        assert broken == {}, f"check_history over the literal cases: {broken}"

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(case=HISTORY_CASE_VALUES)
        def the_history_property(case: HistoryCase) -> None:
            failures = history_failures(verifying=verifying, lock_module=lock_module, case=case)
            assert failures == [], f"check_history for the case {case}: {failures}"

        the_history_property()


def test_check_history_without_previous() -> None:
    """AC-4.1 with D7 "Nothing to compare": with no previous tag (`VerifyCommand.previous_release` gives None, and
    § Data flow `verify` passes it on), `check_history` names nothing, whatever the lock's tag and holds."""
    cases: List[HistoryCase] = [
        (release_tag, None, holds) for release_tag in HISTORY_TAGS for holds in (NO_HOLDS, frozenset(HISTORY_TAGS))
    ]
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        verifying = installer.module(name=VERIFYING_MODULE, names=HISTORY_NAMES)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK,))
        interface = history_interface_failures(verifying=verifying, lock_module=lock_module)
        assert interface == [], f"the history interface: {interface}"
        failures = [
            failure
            for case in cases
            for failure in history_failures(verifying=verifying, lock_module=lock_module, case=case)
        ]
    assert failures == [], f"check_history without a previous tag: {failures}"
