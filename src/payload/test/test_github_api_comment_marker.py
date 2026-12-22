"""The comment marker of issue #97: ``comment_marker.py``, shipped as one text in both wrapper packages, and the
steward's own copy of its constant (design.md D1, D3; AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-2.3, UB-2).

What is pinned, on each copy, ``github_api/comment_marker.py`` and ``gitlab_api/comment_marker.py``:

- the two copies are byte-identical, and neither imports either wrapper package or anything relative (D1, as
  ``test_github_api_ci_contract.py`` pins ``commands/_ci_contract.py``; AC-1.3);
- ``MARKER`` is one HTML comment on one line: it matches ``<!--``, characters other than a line feed, ``-->`` whole,
  holds ``<!--`` and ``-->`` once each, and its text between them, stripped, is ``software-factory-framework``
  (AC-1.2); and it equals the steward's ``COMMENT_MARKER`` in ``src/payload/scripts/merge_steward.py`` (D3; AC-1.3);
- ``carries_marker(body=...)`` is true for a text holding the comment marker, and false for ``""``, for a text without
  it, for the marker with one character of its ``<!--`` changed and for the marker with one character of its name
  changed (AC-1.1);
- ``marked_text(text=...)`` of a text that does not carry the comment marker and holds a character other than white
  space is the literal marked text: the text, two line feeds, then ``<!-- software-factory-framework -->``, the marker
  in it once (AC-2.1); a text that carries the marker, ``""``, ``" "`` and a line feed and a tab come back as given
  (AC-2.1, AC-2.3);
- ``marked_members(members=...)`` is a new ``dict`` whose ``body`` member, when it is a ``str``, is its marked text;
  an absent or non-``str`` ``body`` and every other member are copied as given, and the given mapping is left as it
  was (D1; UB-2).

Each copy, and the steward, is loaded by path from inside each test body (``_load_by_path``), registered in
``sys.modules`` under its own key before it runs, as ``test/test_github_api_ci_properties.py`` loads its contract
copies, so while a copy is not written every test fails on the assertion naming it, never the collection; the
steward's ``COMMENT_MARKER`` is read after an ``assert hasattr`` naming it. Every expected value is this module's own
literal, never computed by the code under test. Like every suite under ``src/payload/test/``, this module is
pytest-only; the Hypothesis properties of the same functions are
``test/test_github_api_comment_marker_properties.py``'s.

Run: ``python scripts/run_tests.py src/payload/test/test_github_api_comment_marker.py`` (no network).
"""

from __future__ import annotations

import ast
import copy
import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, List, Mapping

import pytest

PAYLOAD_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_DIR / "scripts"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
#: The two wrapper packages, neither of which the comment marker module may import (D1): each project installs one.
OWN_PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
MARKER_FILE = "comment_marker.py"
MODULE_SEPARATOR = "."
SOURCE_ENCODING = "utf-8"
COPY_DESCRIPTION = "the comment marker copy"
STEWARD_FILE = SCRIPTS_DIR / "merge_steward.py"
STEWARD_MODULE = "merge_steward_comment_marker_under_test"
STEWARD_DESCRIPTION = "the merge steward"


@dataclass(frozen=True)
class MarkerCopy:
    """One copy of ``comment_marker.py``: its file and the fixed ``sys.modules`` key it is loaded under by path."""

    path: Path
    module: str


GITHUB_COPY = MarkerCopy(path=SCRIPTS_DIR / GITHUB_PACKAGE / MARKER_FILE, module="github_comment_marker_under_test")
GITLAB_COPY = MarkerCopy(path=SCRIPTS_DIR / GITLAB_PACKAGE / MARKER_FILE, module="gitlab_comment_marker_under_test")
MARKER_COPIES = (GITHUB_COPY, GITLAB_COPY)
ON_EACH_COPY = pytest.mark.parametrize(argnames="marker_copy", argvalues=MARKER_COPIES, ids=OWN_PACKAGES)

# The names D1 gives the module's members, and the name D3 gives the steward's constant.
MARKER_MEMBER = "MARKER"
CARRIES_MARKER = "carries_marker"
MARKED_TEXT = "marked_text"
MARKED_MEMBERS = "marked_members"
STEWARD_COMMENT_MARKER = "COMMENT_MARKER"

# The comment marker as this module writes it (D1), and the parts AC-1.2's oracle reads.
MARKER_LITERAL = "<!-- software-factory-framework -->"
MARKER_NAME = "software-factory-framework"
HTML_COMMENT_OPEN = "<!--"
HTML_COMMENT_CLOSE = "-->"
#: One HTML comment on one line, matched whole (design.md § Correctness Properties, AC-1.2).
ONE_LINE_HTML_COMMENT = re.compile(pattern=r"<!--[^\n]*-->")

# The members of a comment write's body the examples hold; ``body`` is the one D1 marks.
FIELD_BODY = "body"
FIELD_TITLE = "title"
FIELD_DESCRIPTION = "description"
FIELD_NUMBER = "number"
FIELD_RESOLVED = "resolved"

# A comment text and its literal marked text: the text, two line feeds, then the comment marker.
CLAIM = "Claimed by the fleet."
CLAIM_MARKED = "Claimed by the fleet.\n\n<!-- software-factory-framework -->"


@dataclass(frozen=True)
class TextExample:
    """A comment text an example hands the module."""

    label: str
    text: str


@dataclass(frozen=True)
class MarkingExample:
    """A comment text that does not carry the comment marker and holds a character other than white space, and its
    literal marked text."""

    label: str
    text: str
    marked: str


@dataclass(frozen=True)
class MembersExample:
    """The members of a comment write's body as given, and the members ``marked_members`` is to give back."""

    label: str
    given: Mapping[str, Any]
    expected: Mapping[str, Any]


#: Texts that carry the comment marker (AC-1.1).
CARRYING = (
    TextExample(label="the-marker-alone", text="<!-- software-factory-framework -->"),
    TextExample(label="a-marked-text", text=CLAIM_MARKED),
    TextExample(label="the-marker-inside-a-line", text="before <!-- software-factory-framework --> after"),
    TextExample(label="the-marker-first", text="<!-- software-factory-framework -->\nmerge-steward: queued PR #3"),
)

#: Texts that do not carry it (AC-1.1): the empty text, a plain one, the name alone, and the marker with one
#: character of its ``<!--``, of its name or of its ``-->`` changed.
NOT_CARRYING = (
    TextExample(label="empty", text=""),
    TextExample(label="a-plain-text", text="Claimed by a person."),
    TextExample(label="the-name-alone", text="software-factory-framework"),
    TextExample(label="opener-first-character-changed", text="(!-- software-factory-framework -->"),
    TextExample(label="opener-last-character-changed", text="<!-~ software-factory-framework -->"),
    TextExample(label="name-character-changed", text="<!-- software-factory-framewerk -->"),
    TextExample(label="name-case-changed", text="<!-- Software-factory-framework -->"),
    TextExample(label="closer-character-changed", text="<!-- software-factory-framework -~>"),
    TextExample(label="a-text-ending-in-a-changed-marker", text="Claimed.\n\n<!-~ software-factory-framework -->"),
)

#: Texts ``marked_text`` marks (AC-2.1), each with its literal marked text.
MARKING = (
    MarkingExample(label="one-line", text=CLAIM, marked=CLAIM_MARKED),
    MarkingExample(
        label="lines-ending-in-a-line-feed",
        text="First line.\nSecond line.\n",
        marked="First line.\nSecond line.\n\n\n<!-- software-factory-framework -->",
    ),
    MarkingExample(
        label="a-steward-record-line",
        text="merge-steward: landed 4273cbb (PR #12)",
        marked="merge-steward: landed 4273cbb (PR #12)\n\n<!-- software-factory-framework -->",
    ),
    MarkingExample(
        label="surrounding-white-space",
        text="  indented  ",
        marked="  indented  \n\n<!-- software-factory-framework -->",
    ),
    MarkingExample(
        label="a-changed-marker",
        text="<!-~ software-factory-framework -->",
        marked="<!-~ software-factory-framework -->\n\n<!-- software-factory-framework -->",
    ),
    MarkingExample(
        label="non-ascii",
        text="Erledigt: Grüße.",
        marked="Erledigt: Grüße.\n\n<!-- software-factory-framework -->",
    ),
)

#: Texts ``marked_text`` gives back as given (AC-2.1, AC-2.3): every text of ``CARRYING``, one holding the marker
#: twice, and the texts of white space only.
GIVEN_BACK = (
    *CARRYING,
    TextExample(
        label="the-marker-twice",
        text="<!-- software-factory-framework -->\n\n<!-- software-factory-framework -->",
    ),
    TextExample(label="empty", text=""),
    TextExample(label="a-space", text=" "),
    TextExample(label="a-line-feed-and-a-tab", text="\n\t"),
)

#: The members ``marked_members`` is given and gives back (D1; AC-2.1, AC-2.3, UB-2).
MEMBERS = (
    MembersExample(
        label="a-text-body-and-other-members",
        given={FIELD_BODY: CLAIM, FIELD_TITLE: "Keep this title", FIELD_NUMBER: 7},
        expected={FIELD_BODY: CLAIM_MARKED, FIELD_TITLE: "Keep this title", FIELD_NUMBER: 7},
    ),
    MembersExample(
        label="a-marked-body",
        given={FIELD_BODY: CLAIM_MARKED, FIELD_RESOLVED: False},
        expected={FIELD_BODY: CLAIM_MARKED, FIELD_RESOLVED: False},
    ),
    MembersExample(label="a-white-space-body", given={FIELD_BODY: " "}, expected={FIELD_BODY: " "}),
    MembersExample(label="no-body", given={FIELD_RESOLVED: True}, expected={FIELD_RESOLVED: True}),
    MembersExample(label="no-members", given={}, expected={}),
    MembersExample(
        label="other-text-members-only",
        given={FIELD_TITLE: CLAIM, FIELD_DESCRIPTION: CLAIM},
        expected={FIELD_TITLE: CLAIM, FIELD_DESCRIPTION: CLAIM},
    ),
    MembersExample(
        label="a-null-body",
        given={FIELD_BODY: None, FIELD_RESOLVED: True},
        expected={FIELD_BODY: None, FIELD_RESOLVED: True},
    ),
    MembersExample(label="a-boolean-body", given={FIELD_BODY: True}, expected={FIELD_BODY: True}),
    MembersExample(label="an-integer-body", given={FIELD_BODY: 7}, expected={FIELD_BODY: 7}),
    MembersExample(label="an-array-body", given={FIELD_BODY: [CLAIM]}, expected={FIELD_BODY: [CLAIM]}),
    MembersExample(
        label="an-object-body",
        given={FIELD_BODY: {FIELD_BODY: CLAIM}},
        expected={FIELD_BODY: {FIELD_BODY: CLAIM}},
    ),
)


def _relative(*, path: Path) -> str:
    """``path`` relative to ``src/payload/``, as a failure message names it."""
    return path.relative_to(PAYLOAD_DIR).as_posix()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _marker_module(*, marker_copy: MarkerCopy) -> ModuleType:
    """The comment marker copy ``marker_copy``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=marker_copy.path, name=marker_copy.module, description=COPY_DESCRIPTION)


def _steward() -> ModuleType:
    """``src/payload/scripts/merge_steward.py``, loaded by path under this module's own key (``_load_by_path``)."""
    return _load_by_path(path=STEWARD_FILE, name=STEWARD_MODULE, description=STEWARD_DESCRIPTION)


def _named(*, module: ModuleType, name: str) -> Any:
    """The member ``name`` of ``module``; one it does not define fails the calling test on this assertion."""
    assert hasattr(module, name), f"{_relative(path=Path(str(module.__file__)))} defines no {name}"
    return getattr(module, name)


def _function(*, marker_copy: MarkerCopy, name: str) -> Callable[..., Any]:
    """The function ``name`` of the comment marker copy ``marker_copy``."""
    member = _named(module=_marker_module(marker_copy=marker_copy), name=name)
    assert callable(member), f"{_relative(path=marker_copy.path)} {name} is {member!r}, not a function"
    return member


def _own_package_imports(*, tree: ast.Module) -> List[str]:
    """Each import in ``tree`` of ``github_api`` or ``gitlab_api`` (as the first dotted part), and each relative
    import, by its line."""
    found = []
    for node in ast.walk(node=tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            found.append(f"line {node.lineno}: a relative import")
            continue
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or ""]
        else:
            continue
        found += [
            f"line {node.lineno}: {module}"
            for module in modules
            if module.split(sep=MODULE_SEPARATOR)[0] in OWN_PACKAGES
        ]
    return found


# --- the comment marker module, both copies, and the steward's constant (D1, D3) -------------------------------------


def test_the_two_comment_marker_copies_are_one_text() -> None:
    """AC-1.3 (D1): both packages ship ``comment_marker.py``, byte for byte the same file."""
    for marker_copy in MARKER_COPIES:
        assert marker_copy.path.is_file(), f"{COPY_DESCRIPTION} {_relative(path=marker_copy.path)} does not exist"
    assert GITHUB_COPY.path.read_bytes() == GITLAB_COPY.path.read_bytes(), (
        f"{_relative(path=GITHUB_COPY.path)} and {_relative(path=GITLAB_COPY.path)} differ; they are one text"
    )


@ON_EACH_COPY
def test_a_comment_marker_copy_imports_neither_package(marker_copy: MarkerCopy) -> None:
    """D1: ``comment_marker.py`` imports only the standard library and nothing of its own package, so one text serves
    both packages, of which a project installs only one."""
    assert marker_copy.path.is_file(), f"{COPY_DESCRIPTION} {_relative(path=marker_copy.path)} does not exist"
    tree = ast.parse(source=marker_copy.path.read_text(encoding=SOURCE_ENCODING), filename=str(marker_copy.path))
    found = _own_package_imports(tree=tree)
    assert not found, f"{_relative(path=marker_copy.path)} imports a wrapper package: {found}"


@ON_EACH_COPY
def test_the_marker_is_one_html_comment_naming_the_framework(marker_copy: MarkerCopy) -> None:
    """AC-1.2: ``MARKER`` matches ``<!--``, characters other than a line feed, ``-->`` whole, holds ``<!--`` and
    ``-->`` once each, and its text between them, stripped, is ``software-factory-framework``."""
    marker = _named(module=_marker_module(marker_copy=marker_copy), name=MARKER_MEMBER)
    assert isinstance(marker, str), f"{MARKER_MEMBER} is {marker!r}, not a text"
    assert ONE_LINE_HTML_COMMENT.fullmatch(string=marker), f"{marker!r} is not one HTML comment on one line"
    assert marker.count(HTML_COMMENT_OPEN) == 1, f"{marker!r} holds {HTML_COMMENT_OPEN} more than once"
    assert marker.count(HTML_COMMENT_CLOSE) == 1, f"{marker!r} holds {HTML_COMMENT_CLOSE} more than once"
    named = marker[len(HTML_COMMENT_OPEN) : -len(HTML_COMMENT_CLOSE)].strip()
    assert named == MARKER_NAME, f"{marker!r} names {named!r}, not {MARKER_NAME!r}"


@ON_EACH_COPY
def test_the_marker_is_the_steward_comment_marker(marker_copy: MarkerCopy) -> None:
    """AC-1.3 (D3): the copy's ``MARKER`` equals the steward's ``COMMENT_MARKER``, so ``github_api``, ``gitlab_api``
    and ``merge_steward.py`` hold one comment marker text."""
    steward = _steward()
    assert hasattr(steward, STEWARD_COMMENT_MARKER), (
        f"{_relative(path=STEWARD_FILE)} defines no {STEWARD_COMMENT_MARKER}"
    )
    steward_marker = getattr(steward, STEWARD_COMMENT_MARKER)
    marker = _named(module=_marker_module(marker_copy=marker_copy), name=MARKER_MEMBER)
    assert marker == steward_marker, (
        f"{_relative(path=marker_copy.path)} {MARKER_MEMBER} is {marker!r}, the steward's "
        f"{STEWARD_COMMENT_MARKER} {steward_marker!r}"
    )


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=CARRYING, ids=[example.label for example in CARRYING])
def test_carries_marker_is_true_for_a_text_holding_the_marker(marker_copy: MarkerCopy, example: TextExample) -> None:
    """AC-1.1: a text in which the comment marker occurs, wherever it occurs, carries it."""
    carries_marker = _function(marker_copy=marker_copy, name=CARRIES_MARKER)
    assert carries_marker(body=example.text) is True, f"{CARRIES_MARKER} of {example.text!r} is not true"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=NOT_CARRYING, ids=[example.label for example in NOT_CARRYING])
def test_carries_marker_is_false_for_a_text_without_the_marker(marker_copy: MarkerCopy, example: TextExample) -> None:
    """AC-1.1: the empty text, a plain text, the name alone and the marker with one character of its ``<!--``, its
    name or its ``-->`` changed do not carry the comment marker."""
    carries_marker = _function(marker_copy=marker_copy, name=CARRIES_MARKER)
    assert carries_marker(body=example.text) is False, f"{CARRIES_MARKER} of {example.text!r} is not false"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=MARKING, ids=[example.label for example in MARKING])
def test_marked_text_adds_the_marker_once_after_a_blank_line(marker_copy: MarkerCopy, example: MarkingExample) -> None:
    """AC-2.1 (D1): a text that does not carry the comment marker and holds a character other than white space comes
    back as the literal marked text, the text unchanged, two line feeds, then the marker, which occurs in it once."""
    marked_text = _function(marker_copy=marker_copy, name=MARKED_TEXT)
    marked = marked_text(text=example.text)
    assert marked == example.marked, f"{MARKED_TEXT} of {example.text!r} is {marked!r}, not {example.marked!r}"
    assert marked.count(MARKER_LITERAL) == 1, f"{MARKER_LITERAL} occurs {marked.count(MARKER_LITERAL)} times"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=GIVEN_BACK, ids=[example.label for example in GIVEN_BACK])
def test_marked_text_gives_back_a_marked_or_white_space_text(marker_copy: MarkerCopy, example: TextExample) -> None:
    """AC-2.1, AC-2.3 (D1): a text that carries the comment marker, and a text of white space only, comes back as
    given."""
    marked_text = _function(marker_copy=marker_copy, name=MARKED_TEXT)
    marked = marked_text(text=example.text)
    assert marked == example.text, f"{MARKED_TEXT} of {example.text!r} is {marked!r}, not the text as given"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=MEMBERS, ids=[example.label for example in MEMBERS])
def test_marked_members_marks_only_a_text_body(marker_copy: MarkerCopy, example: MembersExample) -> None:
    """D1, AC-2.1, AC-2.3, UB-2: ``marked_members`` gives a new ``dict`` whose ``body``, when it is a ``str``, is its
    marked text; an absent or non-``str`` ``body`` and every other member are copied as given, and the given mapping
    is left as it was."""
    marked_members = _function(marker_copy=marker_copy, name=MARKED_MEMBERS)
    members = copy.deepcopy(x=dict(example.given))
    before = copy.deepcopy(x=members)
    result = marked_members(members=members)
    assert isinstance(result, dict), f"{MARKED_MEMBERS} gave {result!r}, not a dict"
    assert result == dict(example.expected), f"{MARKED_MEMBERS} of {before!r} is {result!r}"
    assert result is not members, f"{MARKED_MEMBERS} gave back the mapping it was given, not a copy"
    assert members == before, f"{MARKED_MEMBERS} changed the mapping it was given from {before!r} to {members!r}"
