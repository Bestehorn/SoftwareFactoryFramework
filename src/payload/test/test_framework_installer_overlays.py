"""Tests of the installer engine's overlays, ``framework_installer.overlays`` (issue #170, ``tasks.md`` task 1.2;
AC-7.2, AC-7.3; design D7 "Shape", "Placeholder" and "Application", § Correctness Properties AC-7.2).

Loading: as in ``test_framework_installer_layout.py``, the shared ``framework_installer_fixtures.py`` is loaded by path
at import, and the engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body, inside its
``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given`` function (the
``tasks.md`` preamble). ``overlays`` is the first engine module each test imports, so a missing module fails each test
on that assertion; each name, keyword and attribute a test reads is asserted before it is read. The module is pure
(design § Components): no test here starts git or reads a file.

The interface these tests fix for ``framework_installer.overlays`` (design § Components names the symbols; this is the
interface task 1.11 builds):

* ``KIND_REPLACE``, ``KIND_FRONT_MATTER``, ``KIND_PARAMETER`` and ``KIND_EXCLUDE`` are D7's kinds, ``replace``,
  ``front-matter``, ``parameter`` and ``exclude``. ``FIELD_PATH``, ``FIELD_KIND``, ``FIELD_TEXT``,
  ``FIELD_REPLACEMENT``, ``FIELD_LINE``, ``FIELD_NAME`` and ``FIELD_VALUE`` are the members of an overlay object,
  ``path``, ``kind``, ``text``, ``replacement``, ``line``, ``name`` and ``value``.
* ``Overlay`` is one item of the lock's ``overlays``, built by keyword: ``path`` (an install path), ``kind`` (a kind)
  and ``members``, a mapping of each member of its kind to its string (``text`` and ``replacement`` for ``replace``,
  ``line`` for ``front-matter``, ``name`` and ``value`` for ``parameter``, none for ``exclude``). One ``members``
  mapping holds whatever members a lock item has, so ``overlay_problems`` judges a missing or an extra member on the
  ``Overlay`` that ``render_lock`` is given as on the one ``read_lock`` read (D1 "Rules": ``render_lock`` refuses what
  ``read_lock`` refuses).
* ``overlaid(*, files, overlays)``: ``files`` is a list of ``release.ReleaseFile``, each content as
  ``release.release_file`` gives it (after the row's rewrite); ``overlays`` is a list of ``Overlay`` in the lock's
  order. It returns an ``OverlaidFiles``: ``files`` holds each file no ``exclude`` names, once per install path, equal
  to the given ``ReleaseFile`` with its ``content`` alone changed; ``unapplied`` is a collection of the install paths
  with an overlay that does not apply (AC-7.3).

The oracles are this module's literals, and for the two properties the relations § Correctness Properties AC-7.2
states: ``layout.apply_rewrite``'s result for the pair (an existing engine function, not the code under test), and the
content's segments joined by the value, which the strategy builds itself. No content holds a CR, as no release blob
holds CR LF (#168 D11) and no overlay string holds a CR (D7 "Shape").

Rows:

* ``test_literal_replacement_is_apply_rewrite`` (AC-7.2): Hypothesis over content holding ``text`` (UTF-8 text and
  bytes that are not UTF-8) and ``(text, replacement)``: the overlaid path's content is ``apply_rewrite``'s for that
  pair, the path is not in ``unapplied``, and a file holding the same content that no overlay names is unchanged.
* ``test_parameter_replaces_each_placeholder`` (AC-7.2): Hypothesis over content built as segments joined by
  ``{{name}}``, the segments holding near misses (``{name}``, ``{{ name }}``, the bare name, other placeholders), and a
  value that holds no ``{{name}}``: the content is the segments joined by the value, no ``{{name}}`` remains, and the
  path is not in ``unapplied``.
* ``test_front_matter_line_is_added`` (AC-7.2): literal results. The line is added as the last line of the front
  matter, before its closing ``---`` (also when the body holds a later ``---`` or the line); a front matter that holds
  the line already is unchanged. None is in ``unapplied``.
* ``test_overlay_that_does_not_apply`` (AC-7.3): a ``replace`` whose text the content lacks, a ``parameter`` whose
  placeholder it lacks, and a ``front-matter`` for content without front matter (none at all, one never closed, a
  ``---`` line that is not the first): each path is in ``unapplied``, its content keeps the overlays before and after
  the one that does not apply, and a file without overlays is neither changed nor in ``unapplied``.
* ``test_exclusion_removes_the_file`` (AC-7.2): the excluded path is absent from ``files``; every other file keeps its
  fields, an overlay of another path still applies, and ``unapplied`` is empty.
* ``test_overlays_apply_in_lock_order_after_rewrite`` (AC-7.2): the fixture's Kiro guide, built by
  ``release.release_file`` through the fixture layout's ``kiro`` rewrite, then a ``replace`` that writes ``{{team}}``
  and a ``parameter`` that fills it. Both match only the rewritten text. In the lock's order the literal result holds
  the value; reversed, the parameter does not apply, the path is in ``unapplied`` and the literal result holds
  ``{{team}}``.
* ``test_overlay_shape_is_refused`` (AC-7.1, D7 "Shape"; verify-01 F-4, mutants O1 to O7): one case per rule, each
  case id naming the mutant that accepts it: a path that is not a string, a path ``paths.checked_path`` refuses, a
  member that is not a string, a member that is not UTF-8 text, an empty ``text`` and an empty ``line``, a ``line`` of
  two lines, and a ``name`` that is no parameter name. ``overlay_problems`` gives exactly one problem line, ending in
  the rule the case breaks (a refused path's line is ``checked_path``'s own refusal), and ``overlaid`` raises an
  ``InstallerError`` whose ``details`` are that line.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_overlays.py`` (pure: no git, no network).
"""

from __future__ import annotations

import dataclasses
import importlib.util
import inspect
import string
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, Sequence, Tuple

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
OVERLAYS_MODULE = "overlays"
RELEASE_MODULE = "release"
LAYOUT_MODULE = "layout"
GIT_MODULE = "git"
ERRORS_MODULE = "errors"
NAME_INSTALLER_ERROR = "InstallerError"
NAME_OVERLAY = "Overlay"
NAME_OVERLAID = "overlaid"
NAME_OVERLAID_FILES = "OverlaidFiles"
NAME_OVERLAY_PROBLEMS = "overlay_problems"
NAME_RELEASE_FILE = "ReleaseFile"
NAME_MAPPED_BLOB = "MappedBlob"
NAME_RELEASE_FILE_FUNCTION = "release_file"
NAME_PARSE_LAYOUT = "parse_layout"
NAME_APPLY_REWRITE = "apply_rewrite"
NAME_TREE_ENTRY = "TreeEntry"

# --- D7 "Shape": the kinds and the members of an overlay object, as the lock spells them ----------------------------
KIND_REPLACE = "replace"
KIND_FRONT_MATTER = "front-matter"
KIND_PARAMETER = "parameter"
KIND_EXCLUDE = "exclude"
FIELD_PATH = "path"
FIELD_KIND = "kind"
FIELD_TEXT = "text"
FIELD_REPLACEMENT = "replacement"
FIELD_LINE = "line"
FIELD_NAME = "name"
FIELD_VALUE = "value"
#: Each constant `overlays` defines for D7's table, and the word the lock spells it with.
SHAPE_CONSTANTS: Mapping[str, str] = {
    "KIND_REPLACE": KIND_REPLACE,
    "KIND_FRONT_MATTER": KIND_FRONT_MATTER,
    "KIND_PARAMETER": KIND_PARAMETER,
    "KIND_EXCLUDE": KIND_EXCLUDE,
    "FIELD_PATH": FIELD_PATH,
    "FIELD_KIND": FIELD_KIND,
    "FIELD_TEXT": FIELD_TEXT,
    "FIELD_REPLACEMENT": FIELD_REPLACEMENT,
    "FIELD_LINE": FIELD_LINE,
    "FIELD_NAME": FIELD_NAME,
    "FIELD_VALUE": FIELD_VALUE,
}
OVERLAYS_NAMES: Tuple[str, ...] = (
    NAME_OVERLAY,
    NAME_OVERLAID,
    NAME_OVERLAID_FILES,
    NAME_OVERLAY_PROBLEMS,
    *SHAPE_CONSTANTS,
)
#: The keywords `Overlay` and `overlaid` take, and the attributes of an `OverlaidFiles` (the interface above).
KEYWORD_PATH = "path"
KEYWORD_KIND = "kind"
KEYWORD_MEMBERS = "members"
OVERLAY_KEYWORDS: FrozenSet[str] = frozenset({KEYWORD_PATH, KEYWORD_KIND, KEYWORD_MEMBERS})
KEYWORD_FILES = "files"
KEYWORD_OVERLAYS = "overlays"
OVERLAID_KEYWORDS: FrozenSet[str] = frozenset({KEYWORD_FILES, KEYWORD_OVERLAYS})
ATTRIBUTE_FILES = "files"
ATTRIBUTE_UNAPPLIED = "unapplied"

# --- D7 "Placeholder" -----------------------------------------------------------------------------------------------
PLACEHOLDER_OPEN = "{{"
PLACEHOLDER_CLOSE = "}}"

# --- Contents -------------------------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
CARRIAGE_RETURN = "\r"
CARRIAGE_RETURN_BYTE = b"\r"
#: The source path every literal file gives; `overlaid` keeps it as it is.
SOURCE_PATH = "release/{path}"
#: The fixture's Kiro guide's tree entry: a plain file, as the fixture framework commits it.
MODE_FILE = "100644"
KIND_BLOB = "blob"

# --- The install paths of the literal cases (none under a framework directory `test/test_layout.py` checks) ---------
AGENT_PATH = ".claude/agents/reviewer.md"
TOOL_PATH = "scripts/tool.py"
BYSTANDER_PATH = "scripts/bystander.py"

# --- Hypothesis domains (§ Correctness Properties AC-7.2) -----------------------------------------------------------
PROPERTY_EXAMPLES = 200
TEXT_MAX_SIZE = 8
FRAGMENT_MAX_SIZE = 6
PIECES_MAX_COUNT = 8
SEGMENT_MAX_FRAGMENTS = 4
SEGMENTS_MIN_COUNT = 2
SEGMENTS_MAX_COUNT = 5
NAME_REST_MAX_SIZE = 6
#: Overlay strings and release text: UTF-8 text without a CR (D7 "Shape").
OVERLAY_CHARACTERS = st.characters(codec=TEXT_ENCODING, exclude_characters=CARRIAGE_RETURN)
OVERLAY_TEXTS = st.text(alphabet=OVERLAY_CHARACTERS, max_size=TEXT_MAX_SIZE)
SEARCHED_TEXTS = st.text(alphabet=OVERLAY_CHARACTERS, min_size=1, max_size=TEXT_MAX_SIZE)
#: Text without a CR and without a brace, so it forms no placeholder on its own.
PLAIN_CHARACTERS = st.characters(
    codec=TEXT_ENCODING, exclude_characters=f"{CARRIAGE_RETURN}{PLACEHOLDER_OPEN[0]}{PLACEHOLDER_CLOSE[0]}"
)
PLAIN_TEXTS = st.text(alphabet=PLAIN_CHARACTERS, max_size=TEXT_MAX_SIZE)
#: D7's parameter names, `[A-Za-z_][A-Za-z0-9_]*`.
NAME_FIRST_CHARACTERS = f"{string.ascii_letters}_"
NAME_REST_CHARACTERS = f"{string.ascii_letters}{string.digits}_"


def _utf8(text: str) -> bytes:
    """`text` as UTF-8 (a strategy's `map` calls it positionally)."""
    return text.encode(encoding=TEXT_ENCODING)


def _holds_no_carriage_return(data: bytes) -> bool:
    """`data` holds no CR (a strategy's `filter` calls it positionally)."""
    return CARRIAGE_RETURN_BYTE not in data


def _joined(parts: Sequence[str]) -> str:
    """`parts` joined with nothing between them (a strategy's `map` calls it positionally)."""
    return "".join(parts)


def placeholder_of(name: str) -> str:
    """D7's placeholder of the parameter `name`: `{{name}}` (a strategy's `map` calls it positionally)."""
    return f"{PLACEHOLDER_OPEN}{name}{PLACEHOLDER_CLOSE}"


TEXT_BYTES = OVERLAY_TEXTS.map(pack=_utf8)
#: Bytes that are not UTF-8 text, which a release blob may hold: a `replace` works on bytes, as `apply_rewrite` does.
FOREIGN_BYTES = st.binary(max_size=FRAGMENT_MAX_SIZE).filter(condition=_holds_no_carriage_return)
PARAMETER_NAMES = st.tuples(
    st.sampled_from(elements=NAME_FIRST_CHARACTERS),
    st.text(alphabet=NAME_REST_CHARACTERS, max_size=NAME_REST_MAX_SIZE),
).map(pack=_joined)


def near_misses(*, name: str) -> Tuple[str, ...]:
    """Texts that look like the placeholder of `name` and are not it, and the braces alone."""
    return (
        f"{{{name}}}",
        f"{PLACEHOLDER_OPEN} {name} {PLACEHOLDER_CLOSE}",
        f"{PLACEHOLDER_OPEN}{name}{PLACEHOLDER_CLOSE[0]}",
        f"{PLACEHOLDER_OPEN[0]}{name}{PLACEHOLDER_CLOSE}",
        PLACEHOLDER_OPEN,
        PLACEHOLDER_CLOSE,
        f"{PLACEHOLDER_OPEN}{PLACEHOLDER_CLOSE}",
    )


# --- Overlays as the lock records them (D7 "Shape") -----------------------------------------------------------------


@dataclass(frozen=True)
class OverlayRecord:
    """One overlay as the lock records it: its install path, its kind and its kind's members, in the test's words."""

    path: str
    kind: str
    members: Tuple[Tuple[str, str], ...] = ()


def replace_overlay(*, path: str, text: str, replacement: str) -> OverlayRecord:
    return OverlayRecord(path=path, kind=KIND_REPLACE, members=((FIELD_TEXT, text), (FIELD_REPLACEMENT, replacement)))


def front_matter_overlay(*, path: str, line: str) -> OverlayRecord:
    return OverlayRecord(path=path, kind=KIND_FRONT_MATTER, members=((FIELD_LINE, line),))


def parameter_overlay(*, path: str, name: str, value: str) -> OverlayRecord:
    return OverlayRecord(path=path, kind=KIND_PARAMETER, members=((FIELD_NAME, name), (FIELD_VALUE, value)))


def exclude_overlay(*, path: str) -> OverlayRecord:
    return OverlayRecord(path=path, kind=KIND_EXCLUDE)


# --- The property cases ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ReplacementCase:
    """A content that holds `text`, and the pair of a `replace` overlay."""

    content: bytes
    text: str
    replacement: str


@st.composite
def replacement_cases(draw: st.DrawFn) -> ReplacementCase:
    """§ Correctness Properties AC-7.2: content with `text` in it, at least once, among UTF-8 text, more copies of
    `text` and bytes that are not UTF-8; a replacement that may be empty or hold `text`."""
    text = draw(strategy=SEARCHED_TEXTS)
    searched = _utf8(text=text)
    replacement = draw(strategy=st.one_of(OVERLAY_TEXTS, st.just(value=f"{text}{text}"), st.just(value="")))
    pieces: List[bytes] = draw(
        strategy=st.lists(
            elements=st.one_of(st.just(value=searched), TEXT_BYTES, FOREIGN_BYTES), max_size=PIECES_MAX_COUNT
        )
    )
    position = draw(strategy=st.integers(min_value=0, max_value=len(pieces)))
    pieces.insert(position, searched)  # list.insert takes its arguments positionally only
    return ReplacementCase(content=b"".join(pieces), text=text, replacement=replacement)


#: Three occurrences, two of them adjacent, and a replacement that holds the text.
REPLACEMENT_EXAMPLE = ReplacementCase(content=b"alpha beta alphaalpha \xff\n", text="alpha", replacement="alpha alpha")


@dataclass(frozen=True)
class ParameterCase:
    """A content built as segments joined by `{{name}}`, the parameter's value, and the segments joined by the value:
    what the content is once each placeholder is replaced."""

    name: str
    value: str
    content: bytes
    expected: bytes


@st.composite
def parameter_cases(draw: st.DrawFn) -> ParameterCase:
    """§ Correctness Properties AC-7.2: content holding `{{name}}` at least once, between segments of plain text, the
    bare name, near misses and other placeholders; a value that holds no `{{name}}`. A drawn case whose segments
    hold `{{name}}`, or whose joined result forms one across a seam, is outside the domain and rejected."""
    name = draw(strategy=PARAMETER_NAMES)
    placeholder = placeholder_of(name=name)
    misses = near_misses(name=name)
    fragments = st.one_of(
        PLAIN_TEXTS,
        st.just(value=name),
        st.sampled_from(elements=misses),
        PARAMETER_NAMES.map(pack=placeholder_of),
    )
    segment = st.lists(elements=fragments, max_size=SEGMENT_MAX_FRAGMENTS).map(pack=_joined)
    segments: List[str] = draw(
        strategy=st.lists(elements=segment, min_size=SEGMENTS_MIN_COUNT, max_size=SEGMENTS_MAX_COUNT)
    )
    value = draw(strategy=st.one_of(OVERLAY_TEXTS, st.just(value=name), st.sampled_from(elements=misses)))
    content = placeholder.join(segments)
    expected = value.join(segments)
    hypothesis.assume(content.count(placeholder) == len(segments) - 1)
    hypothesis.assume(placeholder not in expected)
    return ParameterCase(name=name, value=value, content=_utf8(text=content), expected=_utf8(text=expected))


#: Two placeholders side by side, the bare name and two near misses that stay.
PARAMETER_EXAMPLE = ParameterCase(
    name="agent",
    value="reviewer",
    content=b"name: {{agent}}\nagent {agent} {{ agent }} {{agent}}{{agent}}\n",
    expected=b"name: reviewer\nagent {agent} {{ agent }} reviewerreviewer\n",
)

# --- The front-matter literals (D7: `line` added as the last line of the front matter, unless it holds it) -----------
FRONT_MATTER_LINE = "model: opus"


@dataclass(frozen=True)
class LiteralCase:
    """One literal case: a content and the content `overlaid` gives for it."""

    case: str
    content: bytes
    expected: bytes


FRONT_MATTER_CASES: Tuple[LiteralCase, ...] = (
    LiteralCase(
        case="added-before-the-closing-line",
        content=b"---\nname: reviewer\ndescription: Reviews a spec.\n---\n# Reviewer\n",
        expected=b"---\nname: reviewer\ndescription: Reviews a spec.\nmodel: opus\n---\n# Reviewer\n",
    ),
    LiteralCase(
        case="a-later-rule-in-the-body",
        content=b"---\nname: reviewer\n---\n# Reviewer\n\n---\n\nMore.\n",
        expected=b"---\nname: reviewer\nmodel: opus\n---\n# Reviewer\n\n---\n\nMore.\n",
    ),
    LiteralCase(
        case="an-empty-front-matter",
        content=b"---\n---\nBody.\n",
        expected=b"---\nmodel: opus\n---\nBody.\n",
    ),
    LiteralCase(
        case="the-line-in-the-body-only",
        content=b"---\nname: reviewer\n---\nmodel: opus\n",
        expected=b"---\nname: reviewer\nmodel: opus\n---\nmodel: opus\n",
    ),
    LiteralCase(
        case="already-the-last-line",
        content=b"---\nname: reviewer\nmodel: opus\n---\nBody.\n",
        expected=b"---\nname: reviewer\nmodel: opus\n---\nBody.\n",
    ),
    LiteralCase(
        case="already-an-earlier-line",
        content=b"---\nmodel: opus\nname: reviewer\n---\nBody.\n",
        expected=b"---\nmodel: opus\nname: reviewer\n---\nBody.\n",
    ),
)

# --- AC-7.3's cases: an overlay that does not apply between two that do ---------------------------------------------
AGENT_PARAMETER = "agent"
AGENT_VALUE = "reviewer"
WITH_FRONT_MATTER = b"---\nname: {{agent}}\n---\nRun the alpha step.\n"
WITHOUT_FRONT_MATTER = b"Run the alpha step as {{agent}}.\n"
NEVER_CLOSED = b"---\nname: {{agent}}\nRun the alpha step.\n"
NOT_AT_THE_START = b"# Reviewer\n---\nname: {{agent}}\n---\nRun the alpha step.\n"


@dataclass(frozen=True)
class UnappliedCase:
    """One of AC-7.3's cases: a content at `AGENT_PATH`, its overlays in the lock's order (the middle one does not
    apply), and the content that keeps the two that do."""

    case: str
    content: bytes
    overlays: Tuple[OverlayRecord, ...]
    expected: bytes


def _fill_agent() -> OverlayRecord:
    return parameter_overlay(path=AGENT_PATH, name=AGENT_PARAMETER, value=AGENT_VALUE)


def _alpha_to_beta() -> OverlayRecord:
    return replace_overlay(path=AGENT_PATH, text="alpha", replacement="beta")


def _add_model() -> OverlayRecord:
    return front_matter_overlay(path=AGENT_PATH, line=FRONT_MATTER_LINE)


UNAPPLIED_CASES: Tuple[UnappliedCase, ...] = (
    UnappliedCase(
        case="a-replace-whose-text-is-absent",
        content=WITH_FRONT_MATTER,
        overlays=(_fill_agent(), replace_overlay(path=AGENT_PATH, text="gamma", replacement="delta"), _add_model()),
        expected=b"---\nname: reviewer\nmodel: opus\n---\nRun the alpha step.\n",
    ),
    UnappliedCase(
        case="a-parameter-whose-placeholder-is-absent",
        content=WITH_FRONT_MATTER,
        overlays=(_alpha_to_beta(), parameter_overlay(path=AGENT_PATH, name="team", value="platform"), _add_model()),
        expected=b"---\nname: {{agent}}\nmodel: opus\n---\nRun the beta step.\n",
    ),
    UnappliedCase(
        case="a-front-matter-line-for-content-without-front-matter",
        content=WITHOUT_FRONT_MATTER,
        overlays=(_alpha_to_beta(), _add_model(), _fill_agent()),
        expected=b"Run the beta step as reviewer.\n",
    ),
    UnappliedCase(
        case="a-front-matter-line-for-a-front-matter-never-closed",
        content=NEVER_CLOSED,
        overlays=(_alpha_to_beta(), _add_model(), _fill_agent()),
        expected=b"---\nname: reviewer\nRun the beta step.\n",
    ),
    UnappliedCase(
        case="a-front-matter-line-for-a-rule-that-is-not-the-first-line",
        content=NOT_AT_THE_START,
        overlays=(_alpha_to_beta(), _add_model(), _fill_agent()),
        expected=b"# Reviewer\n---\nname: reviewer\n---\nRun the beta step.\n",
    ),
)
BYSTANDER_CONTENT = b"Run the alpha step as {{agent}}.\n"

# --- The exclusion --------------------------------------------------------------------------------------------------
TOOL_CONTENT = b"STEP = 'alpha'\n"
TOOL_REPLACED = b"STEP = 'beta'\n"
EXCLUDED_CONTENT = b"---\nname: reviewer\n---\nRun the alpha step.\n"

# --- The order and the rewrite (the fixture's Kiro guide, `fx.GUIDE_OLDER` through the `kiro` rewrite) ---------------
TEAM_PARAMETER = "team"
TEAM_VALUE = "platform"
#: A text the `kiro` rewrite writes, which the release blob does not hold.
REWRITTEN_TEXT = ".kiro/steering/"
ORDER_OVERLAYS: Tuple[OverlayRecord, ...] = (
    replace_overlay(path=fx.GUIDE_TARGET, text=REWRITTEN_TEXT, replacement=".kiro/steering/{{team}}/"),
    parameter_overlay(path=fx.GUIDE_TARGET, name=TEAM_PARAMETER, value=TEAM_VALUE),
)
IN_LOCK_ORDER = b"Read .kiro/steering/platform/house rules.md, run .kiro/hooks-bin/hooks.py, see .kiro/docs/.\n"
IN_REVERSED_ORDER = b"Read .kiro/steering/{{team}}/house rules.md, run .kiro/hooks-bin/hooks.py, see .kiro/docs/.\n"

# --- D7 "Shape": the overlays the shape refuses (verify-01 F-4, mutants O1 to O7) -------------------------------------
#: How `overlay_problems` names an overlay's path, as `paths.checked_path` names it in its refusal.
PATH_WHAT = "the overlay path"
#: D7's parameter names, as the problem line of a `name` that is none spells the rule.
PARAMETER_NAME_PATTERN = "[A-Za-z_][A-Za-z0-9_]*"
#: A lock path that is a JSON number, and a lock member that is JSON `null`.
NUMBER_PATH = 7
NULL_MEMBER = None
#: A path the path rule refuses, and `checked_path`'s reason for it.
DOTTED_PATH = "scripts/../tool.py"
DOTTED_REASON = "it has the component '..'"
#: A JSON string can hold a lone surrogate, which no UTF-8 text holds.
LONE_SURROGATE = "\ud800"
LINE_FEED = "\n"
TWO_LINES = f"{FRONT_MATTER_LINE}{LINE_FEED}name: reviewer"
NOT_A_PARAMETER_NAME = "team-name"
SHAPE_TEXT = "alpha"
SHAPE_REPLACEMENT = "beta"


@dataclass(frozen=True)
class ShapeCase:
    """One overlay that breaks one rule of D7 "Shape": the case id (its mutant first), the overlay's path, kind and
    members as a lock item may hold them, and the end of the one problem line `overlay_problems` gives for it."""

    case: str
    path: object
    kind: str
    members: Tuple[Tuple[str, object], ...]
    problem: str


def shape_case_id(case: ShapeCase) -> str:
    """The pytest id of `case` (pytest calls it positionally)."""
    return case.case


SHAPE_CASES: Tuple[ShapeCase, ...] = (
    ShapeCase(
        case="O1-a-path-that-is-not-a-string",
        path=NUMBER_PATH,
        kind=KIND_EXCLUDE,
        members=(),
        problem=f"{PATH_WHAT} {NUMBER_PATH!r} is not a string",
    ),
    ShapeCase(
        case="O2-a-path-checked-path-refuses",
        path=DOTTED_PATH,
        kind=KIND_EXCLUDE,
        members=(),
        problem=f"{PATH_WHAT} {DOTTED_PATH!r} is refused: {DOTTED_REASON}",
    ),
    ShapeCase(
        case="O3-a-member-that-is-not-a-string",
        path=TOOL_PATH,
        kind=KIND_REPLACE,
        members=((FIELD_TEXT, SHAPE_TEXT), (FIELD_REPLACEMENT, NULL_MEMBER)),
        problem=f"{FIELD_REPLACEMENT} is not a string",
    ),
    ShapeCase(
        case="O4-a-member-that-is-not-utf-8-text",
        path=TOOL_PATH,
        kind=KIND_REPLACE,
        members=((FIELD_TEXT, SHAPE_TEXT), (FIELD_REPLACEMENT, f"{SHAPE_REPLACEMENT}{LONE_SURROGATE}")),
        problem=f"{FIELD_REPLACEMENT} is not {TEXT_ENCODING} text",
    ),
    ShapeCase(
        case="O5-an-empty-text",
        path=TOOL_PATH,
        kind=KIND_REPLACE,
        members=((FIELD_TEXT, ""), (FIELD_REPLACEMENT, SHAPE_REPLACEMENT)),
        problem=f"{FIELD_TEXT} is empty",
    ),
    ShapeCase(
        case="O5-an-empty-line",
        path=AGENT_PATH,
        kind=KIND_FRONT_MATTER,
        members=((FIELD_LINE, ""),),
        problem=f"{FIELD_LINE} is empty",
    ),
    ShapeCase(
        case="O6-a-line-of-two-lines",
        path=AGENT_PATH,
        kind=KIND_FRONT_MATTER,
        members=((FIELD_LINE, TWO_LINES),),
        problem=f"{FIELD_LINE} is more than one line",
    ),
    ShapeCase(
        case="O7-a-name-that-is-no-parameter-name",
        path=TOOL_PATH,
        kind=KIND_PARAMETER,
        members=((FIELD_NAME, NOT_A_PARAMETER_NAME), (FIELD_VALUE, TEAM_VALUE)),
        problem=f"{FIELD_NAME} {NOT_A_PARAMETER_NAME!r} is not a parameter name ({PARAMETER_NAME_PATTERN})",
    ),
)


# --- The engine, loaded in a test's body ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """What one `overlaid` call gives: its files by install path, and its unapplied paths."""

    files: Mapping[str, Any]
    unapplied: FrozenSet[str]


class Engine:
    """The engine modules a test reads, each asserted by `load_engine` before any test reads it."""

    def __init__(
        self, *, overlays: ModuleType, release: ModuleType, layout: ModuleType, git: ModuleType, errors: ModuleType
    ) -> None:
        self.overlays = overlays
        self.release = release
        self.layout = layout
        self.git = git
        self.errors = errors

    def overlay(self, *, record: OverlayRecord) -> Any:
        """`record` as an `overlays.Overlay`, built by keyword."""
        return self.overlays.Overlay(path=record.path, kind=record.kind, members=dict(record.members))

    def file_of(self, *, path: str, content: bytes, executable: bool = False) -> Any:
        """A `release.ReleaseFile` at `path` holding `content`, built with its four fields by keyword."""
        return self.release.ReleaseFile(
            install_path=path, source_path=SOURCE_PATH.format(path=path), content=content, executable=executable
        )

    def run(self, *, files: Sequence[Any], records: Sequence[OverlayRecord]) -> Outcome:
        """`overlaid` of `files` with `records` in their order; each install path it gives is given once."""
        result = self.overlays.overlaid(files=list(files), overlays=[self.overlay(record=record) for record in records])
        assert isinstance(result, self.overlays.OverlaidFiles), (
            f"overlaid returned {type(result).__name__}, not an OverlaidFiles (design D7 'Application')"
        )
        for attribute in (ATTRIBUTE_FILES, ATTRIBUTE_UNAPPLIED):
            assert hasattr(result, attribute), f"OverlaidFiles has no {attribute} (design D7 'Application')"
        given = list(result.files)
        paths = [file.install_path for file in given]
        assert len(paths) == len(set(paths)), f"overlaid gave an install path more than once: {sorted(paths)}"
        return Outcome(files={file.install_path: file for file in given}, unapplied=frozenset(result.unapplied))


def keywords_of(*, target: Any) -> FrozenSet[str]:
    """The parameter names of the callable `target` (a class's are its constructor's)."""
    return frozenset(inspect.signature(target).parameters)


def load_engine(*, monkeypatch: pytest.MonkeyPatch) -> Engine:
    """The engine through `fx.load_installer`: `overlays` first, its D7 constants and keywords asserted, then the
    existing `release`, `layout` and `git` modules the cases build their inputs and oracles with, and `errors` for the
    refusal of a broken shape."""
    installer = fx.load_installer(monkeypatch=monkeypatch)
    overlays = installer.module(name=OVERLAYS_MODULE, names=OVERLAYS_NAMES)
    constants = {name: getattr(overlays, name) for name in SHAPE_CONSTANTS}
    assert constants == dict(SHAPE_CONSTANTS), f"overlays spells D7's kinds and members {constants}"
    missing_overlay = sorted(OVERLAY_KEYWORDS - keywords_of(target=overlays.Overlay))
    assert missing_overlay == [], f"Overlay takes no keyword {missing_overlay} (the interface this module fixes)"
    missing_overlaid = sorted(OVERLAID_KEYWORDS - keywords_of(target=overlays.overlaid))
    assert missing_overlaid == [], f"overlaid takes no keyword {missing_overlaid} (design D7 'Application')"
    release = installer.module(
        name=RELEASE_MODULE, names=(NAME_RELEASE_FILE, NAME_MAPPED_BLOB, NAME_RELEASE_FILE_FUNCTION)
    )
    layout = installer.module(name=LAYOUT_MODULE, names=(NAME_PARSE_LAYOUT, NAME_APPLY_REWRITE))
    git = installer.module(name=GIT_MODULE, names=(NAME_TREE_ENTRY,))
    errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
    return Engine(overlays=overlays, release=release, layout=layout, git=git, errors=errors)


def with_content(*, file: Any, content: bytes) -> Any:
    """`file` with its content alone changed."""
    return dataclasses.replace(file, content=content)  # dataclasses.replace takes the object positionally only


# --- AC-7.2: the literal replacement --------------------------------------------------------------------------------


def test_literal_replacement_is_apply_rewrite() -> None:
    """AC-7.2, § Correctness Properties AC-7.2, design D7: over content holding `text`, a `replace` overlay gives the
    content `layout.apply_rewrite` gives for `(text, replacement)`, the path is not in `unapplied`, and a file holding
    the same content that no overlay names keeps it."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(monkeypatch=patch)

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(case=replacement_cases())
        @hypothesis.example(case=REPLACEMENT_EXAMPLE)
        def the_apply_rewrite_property(case: ReplacementCase) -> None:
            overlaid_file = engine.file_of(path=TOOL_PATH, content=case.content, executable=True)
            bystander = engine.file_of(path=BYSTANDER_PATH, content=case.content)
            record = replace_overlay(path=TOOL_PATH, text=case.text, replacement=case.replacement)
            outcome = engine.run(files=(overlaid_file, bystander), records=(record,))
            rewritten = engine.layout.apply_rewrite(content=case.content, replacements=[(case.text, case.replacement)])
            expected = {TOOL_PATH: with_content(file=overlaid_file, content=rewritten), BYSTANDER_PATH: bystander}
            assert outcome.files == expected, f"overlaid gave {outcome.files} for {case}, not {expected}"
            assert outcome.unapplied == frozenset(), f"overlaid named {sorted(outcome.unapplied)} unapplied for {case}"

        the_apply_rewrite_property()


# --- AC-7.2: the parameter ------------------------------------------------------------------------------------------


def test_parameter_replaces_each_placeholder() -> None:
    """AC-7.2, § Correctness Properties AC-7.2, design D7 "Placeholder": over content holding `{{name}}` and a value
    that holds no `{{name}}`, a `parameter` overlay replaces each placeholder with the value and nothing else, no
    `{{name}}` remains, and the path is not in `unapplied`."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(monkeypatch=patch)

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(case=parameter_cases())
        @hypothesis.example(case=PARAMETER_EXAMPLE)
        def the_placeholder_property(case: ParameterCase) -> None:
            overlaid_file = engine.file_of(path=TOOL_PATH, content=case.content)
            record = parameter_overlay(path=TOOL_PATH, name=case.name, value=case.value)
            outcome = engine.run(files=(overlaid_file,), records=(record,))
            assert list(outcome.files) == [TOOL_PATH], f"overlaid gave the paths {sorted(outcome.files)} for {case}"
            content = outcome.files[TOOL_PATH].content
            placeholder = _utf8(text=placeholder_of(name=case.name))
            assert placeholder not in content, f"{content!r} still holds {placeholder!r} ({case})"
            assert outcome.files[TOOL_PATH] == with_content(file=overlaid_file, content=case.expected), (
                f"overlaid gave {content!r} for {case}, not {case.expected!r}"
            )
            assert outcome.unapplied == frozenset(), f"overlaid named {sorted(outcome.unapplied)} unapplied for {case}"

        the_placeholder_property()


# --- AC-7.2: the front-matter line ----------------------------------------------------------------------------------


def test_front_matter_line_is_added() -> None:
    """AC-7.2, design D7: a `front-matter` overlay adds its line as the last line of the front matter, before the
    closing `---` line, and leaves a front matter that already holds the line unchanged; none is unapplied."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(monkeypatch=patch)
        outcomes: Dict[str, Tuple[bytes, FrozenSet[str]]] = {}
        for literal in FRONT_MATTER_CASES:
            outcome = engine.run(
                files=(engine.file_of(path=AGENT_PATH, content=literal.content),),
                records=(front_matter_overlay(path=AGENT_PATH, line=FRONT_MATTER_LINE),),
            )
            assert list(outcome.files) == [AGENT_PATH], f"{literal.case}: overlaid gave {sorted(outcome.files)}"
            outcomes[literal.case] = (outcome.files[AGENT_PATH].content, outcome.unapplied)
    expected: Dict[str, Tuple[bytes, FrozenSet[str]]] = {
        literal.case: (literal.expected, frozenset()) for literal in FRONT_MATTER_CASES
    }
    assert outcomes == expected, f"the front-matter overlay gave {outcomes}, not {expected}"


# --- AC-7.3: an overlay that does not apply -------------------------------------------------------------------------


def test_overlay_that_does_not_apply() -> None:
    """AC-7.3, design D7 "Application": a `replace` whose text the content lacks, a `parameter` whose placeholder it
    lacks, and a `front-matter` line for content without front matter each leave the content as the other overlays
    make it and put the path in `unapplied`; a file without overlays is unchanged and not unapplied."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(monkeypatch=patch)
        bystander = engine.file_of(path=BYSTANDER_PATH, content=BYSTANDER_CONTENT)
        outcomes: Dict[str, Tuple[Dict[str, Any], FrozenSet[str]]] = {}
        expected: Dict[str, Tuple[Dict[str, Any], FrozenSet[str]]] = {}
        for unapplied in UNAPPLIED_CASES:
            agent = engine.file_of(path=AGENT_PATH, content=unapplied.content)
            outcome = engine.run(files=(agent, bystander), records=unapplied.overlays)
            outcomes[unapplied.case] = (dict(outcome.files), outcome.unapplied)
            expected[unapplied.case] = (
                {AGENT_PATH: with_content(file=agent, content=unapplied.expected), BYSTANDER_PATH: bystander},
                frozenset({AGENT_PATH}),
            )
    wrong = {case: outcomes[case] for case in expected if outcomes[case] != expected[case]}
    assert wrong == {}, f"overlaid gave {wrong} for AC-7.3's cases, not {expected}"


# --- AC-7.2: the exclusion ------------------------------------------------------------------------------------------


def test_exclusion_removes_the_file() -> None:
    """AC-7.2, design D7 "Application": an `exclude` takes its path out of the files; every other file keeps its
    fields, an overlay of another path still applies, and nothing is unapplied."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(monkeypatch=patch)
        tool = engine.file_of(path=TOOL_PATH, content=TOOL_CONTENT, executable=True)
        excluded = engine.file_of(path=AGENT_PATH, content=EXCLUDED_CONTENT)
        bystander = engine.file_of(path=BYSTANDER_PATH, content=BYSTANDER_CONTENT)
        records = (
            replace_overlay(path=TOOL_PATH, text="alpha", replacement="beta"),
            front_matter_overlay(path=AGENT_PATH, line=FRONT_MATTER_LINE),
            exclude_overlay(path=AGENT_PATH),
        )
        outcome = engine.run(files=(tool, excluded, bystander), records=records)
        expected = {TOOL_PATH: with_content(file=tool, content=TOOL_REPLACED), BYSTANDER_PATH: bystander}
    assert AGENT_PATH not in outcome.files, f"overlaid kept the excluded {AGENT_PATH}: {outcome.files[AGENT_PATH]}"
    assert dict(outcome.files) == expected, f"overlaid gave {outcome.files}, not {expected}"
    assert outcome.unapplied == frozenset(), f"overlaid named {sorted(outcome.unapplied)} unapplied"


# --- AC-7.2: the lock's order, after the row's rewrite --------------------------------------------------------------


def test_overlays_apply_in_lock_order_after_rewrite() -> None:
    """AC-7.2, design D7 "Application": overlays apply to the content `release.release_file` gives after the row's
    rewrite, in the lock's order: a `replace` that writes `{{team}}` then a `parameter` that fills it give the value;
    reversed, the parameter finds no placeholder, the path is unapplied and `{{team}}` stays."""
    assert _utf8(text=REWRITTEN_TEXT) not in fx.GUIDE_OLDER, "the case needs a text only the kiro rewrite writes"
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(monkeypatch=patch)
        layout = engine.layout.parse_layout(content=fx.FIXTURE_LAYOUT_BYTES)
        rows = [row for row in layout.rows if row.source == fx.DOCS_PREFIX]
        assert len(rows) == 1, f"the fixture layout has {len(rows)} rows of {fx.DOCS_PREFIX}, not one"
        blob = engine.release.MappedBlob(
            row=rows[0],
            entry=engine.git.TreeEntry(mode=MODE_FILE, kind=KIND_BLOB, path=fx.GUIDE_SOURCE),
            install_path=fx.GUIDE_TARGET,
        )
        guide = engine.release.release_file(tag=fx.OLDER_TAG, layout=layout, blob=blob, content=fx.GUIDE_OLDER)
        assert guide.content == fx.GUIDE_OLDER_KIRO, f"release_file gave {guide.content!r}, not the rewritten guide"
        in_order = engine.run(files=(guide,), records=ORDER_OVERLAYS)
        reversed_order = engine.run(files=(guide,), records=tuple(reversed(ORDER_OVERLAYS)))
        expected_in_order = {fx.GUIDE_TARGET: with_content(file=guide, content=IN_LOCK_ORDER)}
        expected_reversed = {fx.GUIDE_TARGET: with_content(file=guide, content=IN_REVERSED_ORDER)}
    assert dict(in_order.files) == expected_in_order, f"in the lock's order overlaid gave {in_order.files}"
    assert in_order.unapplied == frozenset(), f"in the lock's order overlaid named {sorted(in_order.unapplied)}"
    assert dict(reversed_order.files) == expected_reversed, f"reversed, overlaid gave {reversed_order.files}"
    assert reversed_order.unapplied == frozenset({fx.GUIDE_TARGET}), (
        f"reversed, the parameter finds no {{{{team}}}}, so {fx.GUIDE_TARGET} is unapplied, not "
        f"{sorted(reversed_order.unapplied)}"
    )


# --- AC-7.1: the shape an overlay must have -------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case", argvalues=SHAPE_CASES, ids=shape_case_id)
def test_overlay_shape_is_refused(case: ShapeCase) -> None:
    """verify-01 F-4, mutants O1 to O7 (the case id names its mutant); AC-7.1, design D7 "Shape": an overlay that
    breaks one rule of the shape gets exactly one problem line from `overlay_problems`, ending in the rule it breaks
    (O1 a path that is not a string, O2 `paths.checked_path`'s own refusal of the path, O3 a member that is not a
    string, O4 one that is not UTF-8 text, O5 an empty `text` or `line`, O6 a `line` of two lines, O7 a `name` that is
    no parameter name), and `overlaid` refuses it with an `InstallerError` whose details are that line. Each mutant
    accepts its case: `overlay_problems` gives no line, and `overlaid` raises nothing."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(monkeypatch=patch)
        overlay = engine.overlays.Overlay(path=case.path, kind=case.kind, members=dict(case.members))
        problems = list(engine.overlays.overlay_problems(overlay=overlay))
        assert len(problems) == 1 and problems[0].endswith(case.problem), (
            f"overlay_problems gave {problems} for {case}, not one line ending in {case.problem!r} (D7 'Shape')"
        )
        with pytest.raises(expected_exception=engine.errors.InstallerError) as refusal:
            engine.overlays.overlaid(files=[], overlays=[overlay])
    assert refusal.value.details == tuple(problems), (
        f"overlaid refused {case} with the details {refusal.value.details}, not {problems}"
    )
