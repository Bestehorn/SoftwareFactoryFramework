"""Tests of the installer engine's project side, ``framework_installer.project`` (issue #168, ``tasks.md`` task 3.3;
AC-5.3, AC-5.5; design D2, D11, D12, § Data flow and § Security Considerations "Paths from tree listings and the lock").

Why these criteria: ``apply`` refuses every branch but D2's forms before it writes (AC-5.3), and after its first write
it names every path written when it meets an error (AC-5.5). ``BranchRule`` is the branch half of AC-5.3's check, and
``FileWriter`` is the one writer whose ``written`` list the ``WriteError`` of AC-5.5 carries (design § Data flow,
``apply`` step 4).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_git.py`` loads it. The engine is loaded by ``load_installer(monkeypatch=...)`` in each test's
own body, inside its ``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given``
function (the ``tasks.md`` preamble). A missing ``project.py`` therefore fails each test on that assertion, and each
name a test reads is asserted defined before it is read.

The interface these tests fix for ``framework_installer.project`` (design § Components names the classes):

* ``STATE_SAME = "same"``, ``STATE_DIFFERS = "differs"`` and ``STATE_MISSING = "missing"``: the words a locked path's
  state is (design § Data flow, ``plan`` step 3), plain ``str`` values, so ``planning.make_plan`` reads them without
  importing ``project.py``.
* ``Project(*, root)``: ``root``, the project root it was given. ``present_trees()``: the names of the client trees
  present at the root, ``claude`` for a ``.claude/`` directory and ``kiro`` for a ``.kiro/`` one (the layout's
  ``tree`` values, design D5; § Data flow "The present trees"). ``state_of(*, path, digest)``: ``STATE_MISSING`` when
  no file is at ``root / path``, ``STATE_SAME`` when ``checksums.digest(data=...)`` of its bytes (CR LF read as LF,
  D11) equals ``digest``, and ``STATE_DIFFERS`` otherwise. It reads and writes nothing else.
* ``BranchRule(*, release)``: ``release`` is the ``--release`` tag, already accepted by ``release_tag_key``.
  ``accepts(*, branch)`` is ``True`` exactly for D2's forms and ``False`` for every other name and for ``None``, the
  answer ``git.ProjectGit.branch()`` gives on a detached HEAD.
* ``FileWriter(*, root)``: ``write(*, path, data, executable)`` checks ``paths.target_on_disk(root=root, path=path)``,
  writes through ``framework_settings.write_atomically(path=root / path, data=data, name=...)``, called through the
  module (``import framework_settings``, as ``git.py`` imports it), then runs ``os.chmod(path=..., mode=...)`` (D12):
  0o755 when ``executable`` is true and 0o644 otherwise, and then appends ``path`` to ``written``. ``executable`` is
  ``release.ReleaseFile.executable``, true for an ls-tree mode ``100755`` or an ``executable`` row; that fold is
  ``release.py``'s (task 3.5), and these tests pass the fixture's ``EXECUTABLE_TARGETS``, which holds a path of each
  kind. ``delete(*, path)`` checks ``target_on_disk`` and removes the file. ``written`` lists the install paths
  written, in the order they were written. A refused target and a failed write each raise an
  ``errors.InstallerError`` (a ``framework_settings.SettingsError`` of ``write_atomically`` reaches the caller as one)
  and leave ``written`` as it was. Whether a deleted path enters ``written`` is not fixed here.

Rows:

* ``test_branch_rule`` (AC-5.3, D2): Hypothesis over branch names and ``--release`` tags. ``BranchRule`` accepts a
  name exactly when the oracle ``accepted_by_d2`` does: ``framework-update-<tag>`` with ``<tag>`` the ``--release``
  string itself, and ``framework-update-<YYYYMMDD>`` or ``framework-update-<YYYYMMDD>-<N>`` with ASCII digits, a
  calendar date (``datetime.date`` accepts it, the rule of ``framework_update_check.release_tag_key``) and ``N`` an
  integer of 2 or more without a leading zero. Example names on each side of each clause, a detached HEAD and the
  default branch among them, are judged the same way, so every clause is exercised on every run.
* ``test_project_names_present_trees``: in a project with no tree, with ``.claude/``, with ``.kiro/`` and with both,
  ``present_trees()`` names exactly those trees.
* ``test_state_of_reads_crlf_as_lf`` (D11): a file equal to its recorded content, with every or one LF as CR LF, is
  ``same``; another release's content, a local edit, lone CRs and an emptied file are ``differs``; a path with no file
  is ``missing``. The project is unchanged afterwards.
* ``test_file_writer_writes_and_sets_modes`` (D12): every file of the fixture's older release goes through
  ``write_atomically`` with its bytes and is then given 0o755 (an ``executable`` row's and a ``100755`` source's) or
  0o644 by ``os.chmod``, both seen through seams that delegate to the real calls; the project then holds those bytes
  and its own files, and on a POSIX host those permission bits (Windows keeps none: ``os.chmod`` sets only the
  read-only flag there, so the seam is the oracle on both hosts). ``written`` lists every path in order.
* ``test_file_writer_replaces_adds_and_deletes``: over the older release, the newer one's changed and added files are
  written and its dropped file is deleted; the project then holds the newer release's files and its own, and
  ``written`` lists the written paths in order.
* ``test_file_writer_refuses_linked_targets`` (§ Security): with ``.claude/rules`` a directory link to a directory
  outside the root (a junction on Windows, a symlink elsewhere), a write to an existing and to a new target through it
  and a delete through it are each refused with an ``InstallerError``: neither seam ran, ``written`` is empty, and the
  project and the outside directory are unchanged. A write beside the link then succeeds and is listed.
* ``test_file_writer_names_paths_written_before_a_failure`` (AC-5.5): a ``write_atomically`` seam fails the third
  write; it raises an ``InstallerError``, ``written`` lists exactly the two paths written before it, ``os.chmod`` never
  ran for the failed path, and the project holds exactly the two written files beside its own.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_project.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import stat
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple, Type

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
PROJECT_MODULE = "project"
ERRORS_MODULE = "errors"
SETTINGS_MODULE = "framework_settings"
NAME_PROJECT = "Project"
NAME_BRANCH_RULE = "BranchRule"
NAME_FILE_WRITER = "FileWriter"
NAME_STATE_SAME = "STATE_SAME"
NAME_STATE_DIFFERS = "STATE_DIFFERS"
NAME_STATE_MISSING = "STATE_MISSING"
NAME_INSTALLER_ERROR = "InstallerError"
NAME_WRITE_ATOMICALLY = "write_atomically"
NAME_SETTINGS_ERROR = "SettingsError"
METHOD_PRESENT_TREES = "present_trees"
METHOD_STATE_OF = "state_of"
METHOD_ACCEPTS = "accepts"
METHOD_WRITE = "write"
METHOD_DELETE = "delete"
ATTRIBUTE_CHMOD = "chmod"

# --- The states (design § Data flow, `plan` step 3) -----------------------------------------------------------------
SAME = "same"
DIFFERS = "differs"
MISSING = "missing"
STATE_CONSTANTS: Tuple[Tuple[str, str], ...] = (
    (NAME_STATE_SAME, SAME),
    (NAME_STATE_DIFFERS, DIFFERS),
    (NAME_STATE_MISSING, MISSING),
)
STATE_NAMES = tuple(name for name, _ in STATE_CONSTANTS)
LF = b"\n"
CR = b"\r"
CRLF = b"\r\n"

# --- The branch rule (design D2) ------------------------------------------------------------------------------------
BRANCH_PREFIX = "framework-update-"
#: The hand-run form after the prefix: `<YYYYMMDD>` and an optional `-<N>`, ASCII digits only.
HAND_RUN_RE = re.compile(pattern=r"([0-9]{4})([0-9]{2})([0-9]{2})(?:-([0-9]+))?", flags=re.ASCII)
LEADING_ZERO = "0"
LOWEST_COUNTER = 2
#: The `--release` tag the example names are judged against.
EXAMPLE_RELEASE = fx.NEWER_TAG
RELEASES: Tuple[str, ...] = (fx.NEWER_TAG, "v2026.12.27.2", "v2024.02.29")
#: Release tags that are not a `--release` of the property: another release's branch names one of these.
OTHER_TAGS: Tuple[str, ...] = (
    fx.OLDER_TAG,
    fx.SIDE_TAG,
    fx.ABSENT_TAG,
    "v2000.01.03.0",
    "v2000.01.03.2",
    "v2026.12.27",
    "v2026.12.27.3",
    "v2024.02.29.1",
)
TAG_PATTERN = r"v[0-9]{4}\.[0-9]{2}\.[0-9]{2}(?:\.[0-9]{1,3})?"
DIGITS = "0123456789"
COUNTER_MAX = 1000
PREFIX_VARIANTS: Tuple[str, ...] = (
    BRANCH_PREFIX,
    BRANCH_PREFIX,
    BRANCH_PREFIX,
    "Framework-Update-",
    "framework-update",
    "framework_update-",
    "refs/heads/framework-update-",
    "",
)
ENDING_VARIANTS: Tuple[str, ...] = ("", "", "", " ", "\n", "/x", "-2", ".")
PROPERTY_EXAMPLES = 400
#: Names on each side of each clause of D2, judged against `EXAMPLE_RELEASE`.
BRANCH_EXAMPLES: Tuple[Tuple[Optional[str], bool], ...] = (
    (f"{BRANCH_PREFIX}{EXAMPLE_RELEASE}", True),
    (f"{BRANCH_PREFIX}20261227", True),
    (f"{BRANCH_PREFIX}20240229", True),
    (f"{BRANCH_PREFIX}00010101", True),
    (f"{BRANCH_PREFIX}20261227-2", True),
    (f"{BRANCH_PREFIX}20261227-10", True),
    (f"{BRANCH_PREFIX}99991231-123", True),
    (None, False),
    ("main", False),
    ("", False),
    (f"{BRANCH_PREFIX}{fx.OLDER_TAG}", False),
    (f"{BRANCH_PREFIX}{fx.SIDE_TAG}", False),
    (f"{BRANCH_PREFIX}{EXAMPLE_RELEASE}.0", False),
    (f"{BRANCH_PREFIX}{EXAMPLE_RELEASE}-2", False),
    (f"{BRANCH_PREFIX}{EXAMPLE_RELEASE}\n", False),
    (f"{BRANCH_PREFIX}{EXAMPLE_RELEASE}/x", False),
    (f"{BRANCH_PREFIX}{EXAMPLE_RELEASE.upper()}", False),
    (f"origin/{BRANCH_PREFIX}{EXAMPLE_RELEASE}", False),
    (f"{BRANCH_PREFIX}hold", False),
    (BRANCH_PREFIX, False),
    (f"{BRANCH_PREFIX}20230229", False),
    (f"{BRANCH_PREFIX}20261301", False),
    (f"{BRANCH_PREFIX}20261200", False),
    (f"{BRANCH_PREFIX}20261232", False),
    (f"{BRANCH_PREFIX}00000101", False),
    (f"{BRANCH_PREFIX}2026122", False),
    (f"{BRANCH_PREFIX}202612270", False),
    (f"{BRANCH_PREFIX}2026-12-27", False),
    (f"{BRANCH_PREFIX}20261227-", False),
    (f"{BRANCH_PREFIX}20261227-0", False),
    (f"{BRANCH_PREFIX}20261227-1", False),
    (f"{BRANCH_PREFIX}20261227-01", False),
    (f"{BRANCH_PREFIX}20261227-02", False),
    (f"{BRANCH_PREFIX}20261227-2-3", False),
    (f"{BRANCH_PREFIX}20261227-+2", False),
    (f"{BRANCH_PREFIX}20261227- 2", False),
    (f"{BRANCH_PREFIX}20261227 ", False),
    (f"{BRANCH_PREFIX}20261227\n", False),
    (f"{BRANCH_PREFIX}20261227-2\n", False),
    (f" {BRANCH_PREFIX}20261227", False),
    ("Framework-Update-20261227", False),
    ("FRAMEWORK-UPDATE-20261227", False),
    ("framework_update-20261227", False),
    (f"refs/heads/{BRANCH_PREFIX}20261227", False),
    (f"{BRANCH_PREFIX}\uff12\uff10\uff12\uff16\uff11\uff12\uff12\uff17", False),
    (f"{BRANCH_PREFIX}20261227-\u0662", False),
)

# --- The projects ---------------------------------------------------------------------------------------------------
PROJECT_PREFIX = "project-"
BOTH_TREES: Tuple[str, ...] = (fx.TREE_CLAUDE, fx.TREE_KIRO)
TREE_MIXES: Tuple[Tuple[str, ...], ...] = ((), (fx.TREE_CLAUDE,), (fx.TREE_KIRO,), BOTH_TREES)
#: Every part an install of both trees and the `github` group writes.
ALL_PARTS: Tuple[str, ...] = (fx.TREE_SHARED, fx.GROUP_GITHUB, fx.TREE_CLAUDE, fx.TREE_KIRO)

# --- The writer (design D12) ----------------------------------------------------------------------------------------
MODE_EXECUTABLE = 0o755
MODE_PLAIN = 0o644
POSIX_NAME = "posix"
EVENT_WRITE = "write_atomically"
EVENT_CHMOD = "os.chmod"
KWARG_PATH = "path"
KWARG_DATA = "data"
KWARG_NAME = "name"
KWARG_MODE = "mode"
INJECTED_FAILURE = "{name}: cannot be written: a failure the test injects"
#: The newer release's changed and added install paths, which an update writes over the older release.
UPDATE_WRITES: Tuple[str, ...] = (
    fx.TOOL_TARGET,
    fx.HOOKS_TARGET,
    fx.GUIDE_TARGET,
    fx.ADDED_RULE_TARGET,
    fx.ADDED_AGENT_TARGET,
)
#: The install path the newer release drops, which an update deletes.
UPDATE_DELETES: Tuple[str, ...] = (fx.DROPPED_RULE_TARGET,)
#: Writes in order; the last one fails.
FAILING_SEQUENCE: Tuple[str, ...] = (fx.TOOL_TARGET, fx.PRE_COMMIT_TARGET, fx.HOOKS_TARGET)

# --- The link tree of `test_file_writer_refuses_linked_targets` -----------------------------------------------------
LINKED_DIR = ".claude/rules"
OUTSIDE_DIR = "outside"
OUTSIDE_NAME = "house rules.md"
OUTSIDE_BYTES = b"# A file outside the project root\n"
REPLACEMENT_BYTES = b"# Written through a link\n"
#: A target through the link that exists outside, and one that does not exist yet, in a directory that does not.
REFUSED_WRITES: Tuple[str, ...] = (fx.HOUSE_RULES_TARGET, f"{fx.CLAUDE_RULES_TARGET}new dir/new.md")
REFUSED_DELETES: Tuple[str, ...] = (fx.HOUSE_RULES_TARGET,)
KIND_JUNCTION = "junction"
KIND_SYMLINK = "symlink"


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def lf_digest(*, data: bytes) -> str:
    """The SHA-256 of `data` with each CR LF read as LF, as lower-case hexadecimal digits (D11)."""
    hasher = hashlib.sha256()
    hasher.update(data.replace(CRLF, LF))
    return hasher.hexdigest()


def require_methods(*, owner: Any, names: Sequence[str]) -> None:
    for name in names:
        assert callable(getattr(owner, name, None)), f"{owner.__name__} defines no method {name} (design § Components)"


def judged(*, accepted: bool) -> str:
    return "accepts" if accepted else "refuses"


def files_of(*, snapshot: Mapping[str, Optional[bytes]]) -> Dict[str, bytes]:
    """The files of a `snapshot`, path to bytes, without its directories."""
    return {path: data for path, data in snapshot.items() if data is not None}


def expected_mode(*, path: str) -> int:
    """D12's mode for a fixture install path: 0o755 for an `executable` row's and a `100755` source's, else 0o644."""
    return MODE_EXECUTABLE if path in fx.EXECUTABLE_TARGETS else MODE_PLAIN


# --- The oracle of D2 -----------------------------------------------------------------------------------------------


def calendar_date(*, year: str, month: str, day: str) -> bool:
    """The digits name a calendar date: `datetime.date` accepts them (`framework_update_check._calendar_date`)."""
    try:
        date(year=int(year), month=int(month), day=int(day))
    except ValueError:
        return False
    return True


def counter_accepted(*, counter: Optional[str]) -> bool:
    """No `-<N>`, or an `N` of 2 or more without a leading zero."""
    if counter is None:
        return True
    return not counter.startswith(LEADING_ZERO) and int(counter) >= LOWEST_COUNTER


def accepted_by_d2(*, branch: Optional[str], release: str) -> bool:
    """D2 accepts `branch` for `apply --release <release>`."""
    if branch is None or not branch.startswith(BRANCH_PREFIX):
        return False
    rest = branch[len(BRANCH_PREFIX) :]
    if rest == release:
        return True
    match = HAND_RUN_RE.fullmatch(string=rest)
    if match is None:
        return False
    year, month, day, counter = match.groups()
    return calendar_date(year=year, month=month, day=day) and counter_accepted(counter=counter)


def oracle_disagreements() -> List[str]:
    """The example names the oracle judges against their list: the examples and the oracle state one rule."""
    return [
        f"{branch!r}: the list says D2 {judged(accepted=expected)} it, the oracle does not"
        for branch, expected in BRANCH_EXAMPLES
        if accepted_by_d2(branch=branch, release=EXAMPLE_RELEASE) != expected
    ]


def date_digits(day: date) -> str:
    return f"{day.year:04d}{day.month:02d}{day.day:02d}"


def with_counter(counter: str) -> str:
    return f"-{counter}"


DATE_TEXTS = st.one_of(st.dates().map(date_digits), st.text(alphabet=DIGITS, min_size=6, max_size=10))
COUNTERS = st.one_of(
    st.integers(min_value=0, max_value=COUNTER_MAX).map(str),
    st.text(alphabet=DIGITS, max_size=4),
    st.text(max_size=3),
)
SUFFIXES = st.one_of(st.just(""), COUNTERS.map(with_counter))
TAG_TEXTS = st.one_of(st.sampled_from((*RELEASES, *OTHER_TAGS)), st.from_regex(regex=TAG_PATTERN, fullmatch=True))
REMAINDERS = st.one_of(st.tuples(DATE_TEXTS, SUFFIXES).map("".join), TAG_TEXTS, st.text(max_size=12))
BRANCHES = st.one_of(
    st.none(),
    st.text(max_size=24),
    st.tuples(st.sampled_from(PREFIX_VARIANTS), REMAINDERS, st.sampled_from(ENDING_VARIANTS)).map("".join),
)


# --- AC-5.3: the branches `apply` accepts ---------------------------------------------------------------------------


def test_branch_rule() -> None:
    """AC-5.3, design D2: `BranchRule` accepts exactly `framework-update-<tag>` with the `--release` tag and
    `framework-update-<YYYYMMDD>[-<N>]` with a calendar date and `N` an integer of 2 or more without a leading zero."""
    assert oracle_disagreements() == [], "the example names and the test's oracle state different rules"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        project = installer.module(name=PROJECT_MODULE, names=(NAME_BRANCH_RULE,))
        require_methods(owner=project.BranchRule, names=(METHOD_ACCEPTS,))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(release=st.sampled_from(RELEASES), branch=BRANCHES)
        @hypothesis.example(release=EXAMPLE_RELEASE, branch=f"{BRANCH_PREFIX}{EXAMPLE_RELEASE}")
        @hypothesis.example(release=EXAMPLE_RELEASE, branch=f"{BRANCH_PREFIX}{fx.OLDER_TAG}")
        def the_branch_rule(release: str, branch: Optional[str]) -> None:
            expected = accepted_by_d2(branch=branch, release=release)
            verdict = project.BranchRule(release=release).accepts(branch=branch)
            assert verdict is expected, (
                f"BranchRule(release={release!r}) answered {verdict!r} for {branch!r}; "
                f"D2 {judged(accepted=expected)} it"
            )

        the_branch_rule()
        rule = project.BranchRule(release=EXAMPLE_RELEASE)
        wrong = [
            (branch, judged(accepted=expected))
            for branch, expected in BRANCH_EXAMPLES
            if rule.accepts(branch=branch) is not expected
        ]
    assert wrong == [], f"BranchRule(release={EXAMPLE_RELEASE!r}) judged these names against D2: {wrong}"


# --- The project: present trees and file states ---------------------------------------------------------------------


def test_project_names_present_trees(tmp_path: Path) -> None:
    """§ Data flow "The present trees": `.claude/` and `.kiro/` are present when they exist at the root."""
    fixtures = [
        fx.make_project(tmp_path=tmp_path, trees=trees, name=f"{PROJECT_PREFIX}{index}")
        for index, trees in enumerate(TREE_MIXES)
    ]
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        project = installer.module(name=PROJECT_MODULE, names=(NAME_PROJECT,))
        require_methods(owner=project.Project, names=(METHOD_PRESENT_TREES,))
        found = []
        for fixture in fixtures:
            named = project.Project(root=fixture.root)
            found.append((fixture, sorted(named.present_trees()), Path(named.root)))
    wrong_trees = [(list(fixture.trees), present) for fixture, present, _ in found if present != sorted(fixture.trees)]
    assert wrong_trees == [], f"present_trees() named other trees than each project holds (holds, named): {wrong_trees}"
    wrong_roots = [(fixture.root, root) for fixture, _, root in found if root.resolve() != fixture.root.resolve()]
    assert wrong_roots == [], f"Project.root is not the root it was given: {wrong_roots}"


@dataclass(frozen=True)
class StateCase:
    """A locked path, the bytes the project holds there (None for no file), its recorded content and its state."""

    path: str
    on_disk: Optional[bytes]
    recorded: bytes
    state: str
    why: str


STATE_CASES: Tuple[StateCase, ...] = (
    StateCase(path=fx.TOOL_TARGET, on_disk=fx.TOOL_OLDER, recorded=fx.TOOL_OLDER, state=SAME, why="as recorded"),
    StateCase(
        path=fx.GUIDE_TARGET,
        on_disk=fx.GUIDE_OLDER_KIRO.replace(LF, CRLF),
        recorded=fx.GUIDE_OLDER_KIRO,
        state=SAME,
        why="every LF as CR LF",
    ),
    StateCase(
        path=fx.PRE_COMMIT_TARGET,
        on_disk=b"#!/bin/sh\r\nexit 0\n",
        recorded=fx.PRE_COMMIT,
        state=SAME,
        why="one LF as CR LF",
    ),
    StateCase(path=fx.GITHUB_TOOL_TARGET, on_disk=b"", recorded=b"", state=SAME, why="empty, as recorded"),
    StateCase(
        path=fx.HOOKS_TARGET, on_disk=fx.HOOKS_OLDER, recorded=fx.HOOKS_NEWER, state=DIFFERS, why="another release's"
    ),
    StateCase(
        path=fx.HOUSE_RULES_TARGET,
        on_disk=fx.HOUSE_RULES + b"A local edit\n",
        recorded=fx.HOUSE_RULES,
        state=DIFFERS,
        why="a line added",
    ),
    StateCase(
        path=fx.UTIL_TARGET, on_disk=fx.UTIL.replace(LF, CR), recorded=fx.UTIL, state=DIFFERS, why="each LF a lone CR"
    ),
    StateCase(path=fx.AGENT_TARGET, on_disk=fx.AGENT + CR, recorded=fx.AGENT, state=DIFFERS, why="a CR at the end"),
    StateCase(path=fx.DROPPED_RULE_TARGET, on_disk=b"", recorded=fx.DROPPED_RULE, state=DIFFERS, why="emptied"),
    StateCase(path=fx.ADDED_RULE_TARGET, on_disk=None, recorded=fx.ADDED_RULE, state=MISSING, why="no file"),
    StateCase(path=fx.ADDED_AGENT_TARGET, on_disk=None, recorded=b"", state=MISSING, why="no file, recorded empty"),
)


def test_state_of_reads_crlf_as_lf(tmp_path: Path) -> None:
    """§ Data flow `plan` step 3, D11: `state_of` is `missing`, `differs` or `same` against the recorded digest, with
    each CR LF of the file read as LF, and it changes nothing."""
    fixture = fx.make_project(tmp_path=tmp_path, trees=BOTH_TREES)
    for case in STATE_CASES:
        if case.on_disk is not None:
            fx.write_bytes(path=fixture.root / case.path, data=case.on_disk)
    before = fx.snapshot(root=fixture.root)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        project = installer.module(name=PROJECT_MODULE, names=(NAME_PROJECT, *STATE_NAMES))
        require_methods(owner=project.Project, names=(METHOD_STATE_OF,))
        constants = {name: getattr(project, name) for name in STATE_NAMES}
        named = project.Project(root=fixture.root)
        states = [(case, named.state_of(path=case.path, digest=lf_digest(data=case.recorded))) for case in STATE_CASES]
    assert constants == dict(STATE_CONSTANTS), f"the state constants are {constants}, not {dict(STATE_CONSTANTS)}"
    wrong = [(case.path, case.why, state, case.state) for case, state in states if state != case.state]
    assert wrong == [], f"state_of answered (path, file, answer, expected): {wrong}"
    assert fx.snapshot(root=fixture.root) == before, "state_of changed the project"


# --- The writer (design D12; AC-5.5) --------------------------------------------------------------------------------


class WriteRecord:
    """Every `write_atomically` call (with its data) and every `os.chmod` call (with its mode), in order, by the
    resolved path each was given."""

    def __init__(self) -> None:
        self.events: List[Tuple[str, Path, object]] = []

    def of(self, *, target: Path) -> List[Tuple[str, object]]:
        """The calls made for `target`, in order."""
        resolved = target.resolve()
        return [(kind, value) for kind, path, value in self.events if path == resolved]


def record_writes(*, patch: pytest.MonkeyPatch, settings: ModuleType, failing: FrozenSet[Path]) -> WriteRecord:
    """Seams on `framework_settings.write_atomically` and `os.chmod` until `patch` is undone, each delegating to the
    real call; a write to a path of `failing` (resolved) raises the `SettingsError` the real one raises instead."""
    record = WriteRecord()
    real_write = settings.write_atomically
    real_chmod = os.chmod

    def recording_write(**kwargs: Any) -> None:
        path = Path(kwargs[KWARG_PATH]).resolve()
        record.events.append((EVENT_WRITE, path, kwargs.get(KWARG_DATA)))
        if path in failing:
            raise settings.SettingsError(message=INJECTED_FAILURE.format(name=kwargs.get(KWARG_NAME)))
        real_write(**kwargs)

    def recording_chmod(*args: Any, **kwargs: Any) -> None:
        given = kwargs.get(KWARG_PATH, args[0] if args else "")
        mode = kwargs.get(KWARG_MODE, args[1] if len(args) > 1 else None)
        record.events.append((EVENT_CHMOD, Path(os.fsdecode(filename=given)).resolve(), mode))
        real_chmod(*args, **kwargs)

    patch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=recording_write)
    patch.setattr(target=os, name=ATTRIBUTE_CHMOD, value=recording_chmod)
    return record


def call_failures(*, record: WriteRecord, root: Path, files: Mapping[str, bytes]) -> List[str]:
    """Each written path whose calls are not D12's: `write_atomically` with its bytes, then `os.chmod` with its mode."""
    failures: List[str] = []
    for path, data in files.items():
        expected = [(EVENT_WRITE, data), (EVENT_CHMOD, expected_mode(path=path))]
        seen = record.of(target=root / path)
        if seen != expected:
            failures.append(f"{path}: {seen!r}, not {expected!r}")
    return failures


def disk_mode_failures(*, root: Path, paths: Sequence[str]) -> List[str]:
    """On a POSIX host, each path whose permission bits are not D12's; Windows keeps no such bits."""
    if os.name != POSIX_NAME:
        return []
    failures: List[str] = []
    for path in paths:
        actual = stat.S_IMODE((root / path).stat().st_mode)
        if actual != expected_mode(path=path):
            failures.append(f"{path}: {oct(actual)}, not {oct(expected_mode(path=path))}")
    return failures


def test_file_writer_writes_and_sets_modes(tmp_path: Path) -> None:
    """D12: `FileWriter.write` writes through `write_atomically`, then sets 0o755 for an ls-tree mode `100755` or an
    `executable` row and 0o644 otherwise, and lists each written path in `written`."""
    fixture = fx.make_project(tmp_path=tmp_path, trees=BOTH_TREES)
    files = fx.installed_files(tag=fx.OLDER_TAG, parts=ALL_PARTS)
    expected = {**files_of(snapshot=fx.snapshot(root=fixture.root)), **files}
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        project = installer.module(name=PROJECT_MODULE, names=(NAME_FILE_WRITER,))
        require_methods(owner=project.FileWriter, names=(METHOD_WRITE,))
        settings = installer.sibling(name=SETTINGS_MODULE, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
        record = record_writes(patch=patch, settings=settings, failing=frozenset())
        writer = project.FileWriter(root=fixture.root)
        for path, data in files.items():
            writer.write(path=path, data=data, executable=path in fx.EXECUTABLE_TARGETS)
        written = list(writer.written)
    assert written == list(files), f"written lists {written}, not the paths written in order {list(files)}"
    assert call_failures(record=record, root=fixture.root, files=files) == []
    assert files_of(snapshot=fx.snapshot(root=fixture.root)) == expected, "the project does not hold the written files"
    assert disk_mode_failures(root=fixture.root, paths=list(files)) == []


def test_file_writer_replaces_adds_and_deletes(tmp_path: Path) -> None:
    """`FileWriter` writes the newer release's changed and added files over the older release and deletes its dropped
    file; every other file is left as it was."""
    older = fx.installed_files(tag=fx.OLDER_TAG, parts=ALL_PARTS)
    newer = fx.installed_files(tag=fx.NEWER_TAG, parts=ALL_PARTS)
    assert sorted(set(older) - set(newer)) == sorted(UPDATE_DELETES), "UPDATE_DELETES is not what the newer drops"
    changed = sorted(path for path in newer if older.get(path) != newer[path])
    assert changed == sorted(UPDATE_WRITES), "UPDATE_WRITES is not what the newer release changes and adds"
    fixture = fx.make_project(tmp_path=tmp_path, trees=BOTH_TREES)
    for path, data in older.items():
        fx.write_bytes(path=fixture.root / path, data=data)
    before = files_of(snapshot=fx.snapshot(root=fixture.root))
    writes = {path: newer[path] for path in UPDATE_WRITES}
    expected = {**{path: data for path, data in before.items() if path not in UPDATE_DELETES}, **writes}
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        project = installer.module(name=PROJECT_MODULE, names=(NAME_FILE_WRITER,))
        require_methods(owner=project.FileWriter, names=(METHOD_WRITE, METHOD_DELETE))
        settings = installer.sibling(name=SETTINGS_MODULE, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
        record = record_writes(patch=patch, settings=settings, failing=frozenset())
        writer = project.FileWriter(root=fixture.root)
        for path in UPDATE_DELETES:
            writer.delete(path=path)
        for path, data in writes.items():
            writer.write(path=path, data=data, executable=path in fx.EXECUTABLE_TARGETS)
        written = list(writer.written)
    listed = [path for path in written if path not in UPDATE_DELETES]
    assert listed == list(UPDATE_WRITES), f"written lists {written}, not the paths written in order {UPDATE_WRITES}"
    assert files_of(snapshot=fx.snapshot(root=fixture.root)) == expected, "the project does not hold the update"
    assert call_failures(record=record, root=fixture.root, files=writes) == []
    deleted_calls = {path: record.of(target=fixture.root / path) for path in UPDATE_DELETES}
    assert deleted_calls == {path: [] for path in UPDATE_DELETES}, f"a deleted path was written: {deleted_calls}"
    assert disk_mode_failures(root=fixture.root, paths=list(UPDATE_WRITES)) == []


def make_directory_link(*, link: Path, target: Path) -> str:
    """The host's kind of directory link at `link` to `target`, and its kind: a junction on Windows, which needs no
    privilege, and a symlink elsewhere."""
    link.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":  # not os.name: mypy narrows on sys.platform, and CreateJunction is Windows-only
        import _winapi

        _winapi.CreateJunction(str(target), str(link))  # its parameters are positional-only
        return KIND_JUNCTION
    link.symlink_to(target=target, target_is_directory=True)
    return KIND_SYMLINK


def unrefused(*, writer: Any, refusal: Type[BaseException]) -> List[str]:
    """Each write and delete through the link that `writer` did not refuse with `refusal`."""
    accepted: List[str] = []
    for path in REFUSED_WRITES:
        try:
            writer.write(path=path, data=REPLACEMENT_BYTES, executable=False)
        except refusal:
            continue
        accepted.append(f"write {path}")
    for path in REFUSED_DELETES:
        try:
            writer.delete(path=path)
        except refusal:
            continue
        accepted.append(f"delete {path}")
    return accepted


def test_file_writer_refuses_linked_targets(tmp_path: Path) -> None:
    """§ Security "Paths from tree listings and the lock": `FileWriter` refuses to write or delete a target that
    `target_on_disk` refuses, before any write, and goes on writing other targets."""
    fixture = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    outside = tmp_path / OUTSIDE_DIR
    fx.write_bytes(path=outside / OUTSIDE_NAME, data=OUTSIDE_BYTES)
    kind = make_directory_link(link=fixture.root / LINKED_DIR, target=outside)
    assert fx.is_link(path=fixture.root / LINKED_DIR), f"the {kind} {LINKED_DIR} is not a link"
    project_before = fx.snapshot(root=fixture.root)
    outside_before = fx.snapshot(root=outside)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        project = installer.module(name=PROJECT_MODULE, names=(NAME_FILE_WRITER,))
        require_methods(owner=project.FileWriter, names=(METHOD_WRITE, METHOD_DELETE))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        settings = installer.sibling(name=SETTINGS_MODULE, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
        record = record_writes(patch=patch, settings=settings, failing=frozenset())
        writer = project.FileWriter(root=fixture.root)
        accepted = unrefused(writer=writer, refusal=errors.InstallerError)
        written_after_refusals = list(writer.written)
        calls_after_refusals = list(record.events)
        project_after = fx.snapshot(root=fixture.root)
        outside_after = fx.snapshot(root=outside)
        writer.write(path=fx.TOOL_TARGET, data=fx.TOOL_OLDER, executable=False)
        written = list(writer.written)
    assert accepted == [], f"FileWriter did not refuse these targets through the {kind} {LINKED_DIR}: {accepted}"
    assert written_after_refusals == [], f"written lists refused targets: {written_after_refusals}"
    assert calls_after_refusals == [], f"write_atomically or os.chmod ran for a refused target: {calls_after_refusals}"
    assert outside_after == outside_before, f"a refused call changed the directory the {kind} points at"
    assert project_after == project_before, "a refused call changed the project"
    assert written == [fx.TOOL_TARGET], f"after the refusals, written lists {written}, not [{fx.TOOL_TARGET!r}]"
    assert (fixture.root / fx.TOOL_TARGET).read_bytes() == fx.TOOL_OLDER, "the write beside the link was not made"


def test_file_writer_names_paths_written_before_a_failure(tmp_path: Path) -> None:
    """AC-5.5: when a later write fails, `FileWriter` raises an `InstallerError` and `written` names exactly the paths
    written before it."""
    fixture = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    files = fx.installed_files(tag=fx.OLDER_TAG, parts=ALL_PARTS)
    *before_failure, failing = FAILING_SEQUENCE
    before = files_of(snapshot=fx.snapshot(root=fixture.root))
    expected = {**before, **{path: files[path] for path in before_failure}}
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        project = installer.module(name=PROJECT_MODULE, names=(NAME_FILE_WRITER,))
        require_methods(owner=project.FileWriter, names=(METHOD_WRITE,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        settings = installer.sibling(name=SETTINGS_MODULE, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
        record = record_writes(patch=patch, settings=settings, failing=frozenset({(fixture.root / failing).resolve()}))
        writer = project.FileWriter(root=fixture.root)
        for path in before_failure:
            writer.write(path=path, data=files[path], executable=path in fx.EXECUTABLE_TARGETS)
        with pytest.raises(expected_exception=errors.InstallerError):
            writer.write(path=failing, data=files[failing], executable=failing in fx.EXECUTABLE_TARGETS)
        written = list(writer.written)
    assert written == before_failure, f"after the failed write of {failing}, written lists {written}"
    failed_calls = record.of(target=fixture.root / failing)
    assert failed_calls == [(EVENT_WRITE, files[failing])], f"the failed write of {failing} made {failed_calls}"
    assert files_of(snapshot=fx.snapshot(root=fixture.root)) == expected, "the project holds other files than written"
