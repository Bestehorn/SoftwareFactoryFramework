"""The comment marker of issue #97: ``comment_marker.py``, shipped as one text in both wrapper packages, the
steward's own copy of its constant (design.md D1, D3; AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-2.3, UB-2), and the GitHub
wrapper's marking of every comment write in ``registry.send`` (D2; AC-2.1, AC-2.2, AC-2.3, UB-1, UB-2, UB-3).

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

What is pinned of the GitHub wrapper, each run through the product's ``github_wrapper.main(argv=...)`` in the fixture
project (``origin`` ``o/r``) against ``github_wrapper_fixtures.FakeGitHub`` (loaded by path, as
``test_github_wrapper_compat.py`` loads it):

- ``registry.COMMENT_WRITE_OPERATIONS`` equals this module's literal list of D2's five operation IDs, each a record
  ``registry.lookup`` finds with ``body`` among its ``body_params``, and every ``issues`` or ``pulls`` record whose
  method is ``POST`` or ``PATCH``, whose path has a ``comments`` segment and whose ``body_params`` hold ``body`` is in
  it (AC-2.2);
- ``comment-issue`` sends the literal marked text of its body, the marker in it once, and
  ``comment-issue 1 --body " "`` sends ``" "`` (AC-2.1);
- ``call`` of each of the five sends the literal marked text of an unmarked ``body`` and an already-marked ``body``
  byte for byte, and every other path, query and body value as given (AC-2.2, AC-2.3);
- ``call issues/update -f body=...``, ``create-pr`` and ``approve-pr`` send their text as given (UB-1);
  ``registry.send`` of a comment write with ``body=None`` sends no body (UB-2); standard output is the fake forge's
  reply as ``print_json`` writes it (UB-3).

``registry.COMMENT_WRITE_OPERATIONS`` is read only after an ``assert hasattr`` naming it. A test that sends a comment
write's text as given (a white-space body, an already-marked body) first asserts that its record is in that set, so it
proves the marking leaves the text alone rather than that no marking exists. The unchanged-behaviour cases (UB-1,
UB-2) name nothing this change adds, so they hold before it and after it.

Run: ``python scripts/run_tests.py src/payload/test/test_github_api_comment_marker.py`` (no network).
"""

from __future__ import annotations

import ast
import copy
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, Sequence, Tuple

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


# --- the GitHub wrapper marks every comment write in registry.send (D2) ----------------------------------------------

TEST_DIR = Path(__file__).resolve().parent
FIXTURES_FILE = TEST_DIR / "github_wrapper_fixtures.py"
FIXTURES_MODULE = "github_wrapper_fixtures"
FIXTURES_DESCRIPTION = "the fake GitHub host"
#: The fake GitHub host and its helpers, loaded by path once per process under the key every GitHub wrapper suite
#: shares (``test_github_wrapper_compat.py`` ``_load_fixtures``); it is neither a test module nor a package member.
fx = _load_by_path(path=FIXTURES_FILE, name=FIXTURES_MODULE, description=FIXTURES_DESCRIPTION)

WRAPPER_FILE = SCRIPTS_DIR / "github_wrapper.py"
WRAPPER_MODULE = "github_wrapper_comment_marker_under_test"
WRAPPER_MAIN = "main"
REGISTRY = "registry"
TRANSPORT = "transport"
REGISTRY_FILE = "github_api/registry.py"
#: The set D2 adds to ``github_api/registry.py``, and the attributes of each family module the scan reads.
COMMENT_WRITE_OPERATIONS = "COMMENT_WRITE_OPERATIONS"
ATTRIBUTE_FAMILY = "FAMILY"
ATTRIBUTE_OPERATIONS = "OPERATIONS"

# D2's five GitHub comment writes (requirements.md glossary "Comment write"), each the record's operation ID.
OP_CREATE_COMMENT = "issues/create-comment"
OP_UPDATE_COMMENT = "issues/update-comment"
OP_CREATE_REVIEW_COMMENT = "pulls/create-review-comment"
OP_UPDATE_REVIEW_COMMENT = "pulls/update-review-comment"
OP_CREATE_REPLY_FOR_REVIEW_COMMENT = "pulls/create-reply-for-review-comment"
COMMENT_WRITE_IDS = (
    OP_CREATE_COMMENT,
    OP_UPDATE_COMMENT,
    OP_CREATE_REVIEW_COMMENT,
    OP_UPDATE_REVIEW_COMMENT,
    OP_CREATE_REPLY_FOR_REVIEW_COMMENT,
)
#: A record outside the set that declares ``body``: the issue's own text, not a comment (UB-1).
OP_ISSUES_UPDATE = "issues/update"

# The completeness scan (tasks.md 2.1): its family, a write method, a ``comments`` path segment, a ``body`` parameter.
SCANNED_FAMILIES = frozenset({"issues", "pulls"})
WRITE_METHODS = frozenset({"POST", "PATCH"})
COMMENT_SEGMENT = "comments"
PATH_SEPARATOR = "/"

# The wrapper's words: the `call` subcommand and its options, and the subcommands this module runs with theirs.
CALL = "call"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
ASSIGNMENT_SEPARATOR = "="
COMMENT_ISSUE = "comment-issue"
CREATE_PR = "create-pr"
APPROVE_PR = "approve-pr"
OPTION_BODY = "--body"
OPTION_HEAD = "--head"
OPTION_TITLE = "--title"

STATUS_OK = 200
# The path parameters of the records the cases send, and the values the cases give them.
PATH_OWNER = "owner"
PATH_REPO = "repo"
PATH_ISSUE_NUMBER = "issue_number"
PATH_PULL_NUMBER = "pull_number"
PATH_COMMENT_ID = "comment_id"
ISSUE_NUMBER = 1
PULL_NUMBER = 77
COMMENT_ID = 9201
REVIEW_COMMENT_ID = 9301
#: A repository the call names with ``--path owner=x --path repo=y``, so the path is the given one, not the origin's.
OTHER_OWNER = "x"
OTHER_REPOSITORY = "y"

# Request and response members besides wave 1's (rest/issues.md "Create an issue comment", rest/pulls.md "Create a
# review comment for a pull request", "Create a review for a pull request", "Create a pull request").
FIELD_ID = "id"
FIELD_EVENT = "event"
FIELD_HEAD = "head"
FIELD_BASE = "base"
FIELD_COMMIT_ID = "commit_id"
FIELD_PATH = "path"
FIELD_LINE = "line"
FIELD_SIDE = "side"
REVIEW_EVENT_APPROVE = "APPROVE"
REVIEWED_FILE = "README.md"
REVIEWED_LINE = 3
SIDE_RIGHT = "RIGHT"
ISSUE_TITLE = "Wrapper rewrite"
WHITE_SPACE_BODY = " "

ISSUE_PATH = f"{fx.REPOSITORY_PATH}/issues/{ISSUE_NUMBER}"
ISSUE_COMMENTS_PATH = f"{ISSUE_PATH}/comments"


@dataclass(frozen=True)
class Exchange:
    """The one request a run is to send, ``method`` to ``path`` with no query, and the fake forge's answer to it:
    ``status`` and the JSON ``reply``."""

    method: str
    path: str
    reply: Any
    status: int = STATUS_OK

    def route(self) -> Any:
        """The fake host's route that answers this request with ``reply``."""
        return fx.StaticRouteSpec(
            method=self.method, url=self.path, replies=(fx.Reply(status=self.status, body=self.reply),)
        )


def _comment_reply(*, comment_id: int, body: str) -> Dict[str, Any]:
    """A comment as the fake forge answers a comment write: its id and its body."""
    return {FIELD_ID: comment_id, FIELD_BODY: body}


def _exit_code(*, main: Callable[..., Any], argv: Sequence[str]) -> int:
    """The exit code of ``main(argv=argv)``: its return value, or the code of the ``SystemExit`` it raises."""
    try:
        result = main(argv=list(argv))
    except SystemExit as exc:
        return int(fx.exit_code_of(exc=exc))
    assert isinstance(result, int), f"main(argv={list(argv)}) returned {result!r}, not an exit code"
    return result


def _body_sent(
    *,
    exchange: Exchange,
    argv: Sequence[str],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Any:
    """Run the product's ``main(argv=argv)`` in the fixture project under ``root``, against a fake GitHub host that
    answers ``exchange`` and refuses every socket; assert it exited 0, sent ``exchange``'s one request and printed the
    forge's reply as ``print_json`` writes it (UB-3); return the JSON body that request carried."""
    fx.refuse_connections(monkeypatch=monkeypatch)
    host = fx.enter_project(project=fx.PROJECT, root=root, monkeypatch=monkeypatch, routes=(exchange.route(),))
    wrapper = fx.load_script(path=WRAPPER_FILE, name=WRAPPER_MODULE, monkeypatch=monkeypatch)
    code = _exit_code(main=_named(module=wrapper, name=WRAPPER_MAIN), argv=argv)
    captured = capsys.readouterr()
    assert code == fx.EXIT_OK, f"the run exits {fx.EXIT_OK}, got {code}; stderr:\n{captured.err}"
    host.assert_every_request_routed()
    sent = [(request.method, request.path, request.query) for request in host.requests]
    assert sent == [(exchange.method, exchange.path, {})], (
        f"one request, {exchange.method} {exchange.path} with no query, is sent; sent {sent}"
    )
    assert captured.out == fx.printed_json(value=exchange.reply), (
        f"standard output is the forge's reply as print_json writes it (UB-3):\n{captured.out}"
    )
    return host.requests[0].json()


def _comment_write_operations(*, registry: ModuleType) -> Any:
    """``registry.COMMENT_WRITE_OPERATIONS``, read after the assertion naming it (tasks.md preamble)."""
    assert hasattr(registry, COMMENT_WRITE_OPERATIONS), (
        f"{REGISTRY_FILE} defines no {COMMENT_WRITE_OPERATIONS}, the set of D2's comment writes"
    )
    return getattr(registry, COMMENT_WRITE_OPERATIONS)


def _assert_a_comment_write(*, operation_id: str) -> None:
    """Assert ``operation_id`` is in ``registry.COMMENT_WRITE_OPERATIONS``: a text such a record sends as given is then
    left alone by the marking, not sent by a record that is never marked."""
    operations = _comment_write_operations(registry=fx.import_api_module(name=REGISTRY))
    assert operation_id in operations, f"{operation_id} is not in {REGISTRY_FILE} {COMMENT_WRITE_OPERATIONS}"


# --- AC-2.2: the set of comment writes -------------------------------------------------------------------------------


@dataclass(frozen=True)
class Given:
    """A body member other than ``body`` a call gives: its option (``-f`` text or ``-F`` JSON), name and value."""

    option: str
    name: str
    value: Any

    def argument(self) -> str:
        """The ``NAME=VALUE`` argument: the text itself for ``-f``, the value as JSON for ``-F``."""
        text = self.value if self.option == OPTION_RAW_FIELD else json.dumps(obj=self.value)
        return f"{self.name}{ASSIGNMENT_SEPARATOR}{text}"


@dataclass(frozen=True)
class CommentWriteCase:
    """One comment write of D2 sent with ``call``: its ID, method and answer status, the path values given and the
    path they make, and the other body members given."""

    operation_id: str
    method: str
    status: int
    path_values: Tuple[Tuple[str, str], ...]
    path: str
    given: Tuple[Given, ...] = ()

    def argv(self, *, body: str) -> List[str]:
        """``call <id>``, each path value, ``-f body=<body>``, then each other body member."""
        arguments = [CALL, self.operation_id]
        for name, value in self.path_values:
            arguments += [OPTION_PATH, f"{name}{ASSIGNMENT_SEPARATOR}{value}"]
        arguments += [OPTION_RAW_FIELD, f"{FIELD_BODY}{ASSIGNMENT_SEPARATOR}{body}"]
        for member in self.given:
            arguments += [member.option, member.argument()]
        return arguments

    def members(self, *, body: str) -> Dict[str, Any]:
        """The JSON body the call is to send: ``body``, then every other member as given."""
        return {FIELD_BODY: body, **{member.name: member.value for member in self.given}}

    def exchange(self, *, reply_body: str) -> Exchange:
        """The one request the call is to send, answered with a comment whose body is ``reply_body``."""
        reply = _comment_reply(comment_id=REVIEW_COMMENT_ID, body=reply_body)
        return Exchange(method=self.method, path=self.path, reply=reply, status=self.status)


#: Each ID of the set, with the path parameters its record declares besides ``owner`` and ``repo`` (the origin's,
#: but for ``issues/update-comment``, which names another repository) and, for the one record that documents more
#: than ``body``, one member of each other kind.
CALL_CASES = (
    CommentWriteCase(
        operation_id=OP_CREATE_COMMENT,
        method=fx.METHOD_POST,
        status=fx.CREATED,
        path_values=((PATH_ISSUE_NUMBER, str(ISSUE_NUMBER)),),
        path=ISSUE_COMMENTS_PATH,
    ),
    CommentWriteCase(
        operation_id=OP_UPDATE_COMMENT,
        method=fx.METHOD_PATCH,
        status=STATUS_OK,
        path_values=((PATH_OWNER, OTHER_OWNER), (PATH_REPO, OTHER_REPOSITORY), (PATH_COMMENT_ID, str(COMMENT_ID))),
        path=f"/repos/{OTHER_OWNER}/{OTHER_REPOSITORY}/issues/comments/{COMMENT_ID}",
    ),
    CommentWriteCase(
        operation_id=OP_CREATE_REVIEW_COMMENT,
        method=fx.METHOD_POST,
        status=fx.CREATED,
        path_values=((PATH_PULL_NUMBER, str(PULL_NUMBER)),),
        path=f"{fx.PULLS_PATH}/{PULL_NUMBER}/comments",
        given=(
            Given(option=OPTION_RAW_FIELD, name=FIELD_COMMIT_ID, value=fx.HEAD_SHA),
            Given(option=OPTION_RAW_FIELD, name=FIELD_PATH, value=REVIEWED_FILE),
            Given(option=OPTION_FIELD, name=FIELD_LINE, value=REVIEWED_LINE),
            Given(option=OPTION_RAW_FIELD, name=FIELD_SIDE, value=SIDE_RIGHT),
        ),
    ),
    CommentWriteCase(
        operation_id=OP_UPDATE_REVIEW_COMMENT,
        method=fx.METHOD_PATCH,
        status=STATUS_OK,
        path_values=((PATH_COMMENT_ID, str(REVIEW_COMMENT_ID)),),
        path=f"{fx.PULLS_PATH}/comments/{REVIEW_COMMENT_ID}",
    ),
    CommentWriteCase(
        operation_id=OP_CREATE_REPLY_FOR_REVIEW_COMMENT,
        method=fx.METHOD_POST,
        status=fx.CREATED,
        path_values=((PATH_PULL_NUMBER, str(PULL_NUMBER)), (PATH_COMMENT_ID, str(REVIEW_COMMENT_ID))),
        path=f"{fx.PULLS_PATH}/{PULL_NUMBER}/comments/{REVIEW_COMMENT_ID}/replies",
    ),
)
ON_EACH_CALL_CASE = pytest.mark.parametrize(
    argnames="case", argvalues=CALL_CASES, ids=[case.operation_id for case in CALL_CASES]
)


def _comment_shaped(*, registry: ModuleType) -> List[str]:
    """The ID of every record of the ``issues`` and ``pulls`` families whose method is ``POST`` or ``PATCH``, whose
    path has a ``comments`` segment and whose ``body_params`` hold ``body`` (tasks.md 2.1), sorted."""
    return sorted(
        {
            record.operation_id
            for family in registry.discover_families()
            if getattr(family, ATTRIBUTE_FAMILY) in SCANNED_FAMILIES
            for record in getattr(family, ATTRIBUTE_OPERATIONS)
            if isinstance(record, registry.RestOperation)
            and record.method in WRITE_METHODS
            and COMMENT_SEGMENT in record.path.split(sep=PATH_SEPARATOR)
            and FIELD_BODY in record.body_params
        }
    )


def test_the_comment_write_operations_are_the_five_records_of_d2() -> None:
    """AC-2.2 (D2): ``registry.COMMENT_WRITE_OPERATIONS`` holds D2's five operation IDs, each once, and nothing else;
    each is a record ``registry.lookup`` finds with ``body`` among its ``body_params``; and this module's ``call``
    cases (``CALL_CASES``) are each of them."""
    called = sorted(case.operation_id for case in CALL_CASES)
    assert called == sorted(COMMENT_WRITE_IDS), f"this module's call cases are {called}, not D2's five IDs"
    registry = fx.import_api_module(name=REGISTRY)
    without_body = [
        operation_id
        for operation_id in COMMENT_WRITE_IDS
        if FIELD_BODY not in registry.lookup(operation_id=operation_id).body_params
    ]
    assert without_body == [], f"these comment writes declare no {FIELD_BODY} body parameter: {without_body}"
    operations = _comment_write_operations(registry=registry)
    assert not isinstance(operations, str), f"{COMMENT_WRITE_OPERATIONS} is a text, {operations!r}, not a set of IDs"
    assert sorted(operations) == sorted(COMMENT_WRITE_IDS), (
        f"{COMMENT_WRITE_OPERATIONS} is {sorted(operations)}, not D2's five IDs {sorted(COMMENT_WRITE_IDS)}"
    )


def test_every_issues_or_pulls_comment_write_with_a_body_is_in_the_set() -> None:
    """AC-2.2: every ``issues`` or ``pulls`` record whose method is ``POST`` or ``PATCH``, whose path has a
    ``comments`` segment and whose ``body_params`` hold ``body`` is in ``registry.COMMENT_WRITE_OPERATIONS``, so no
    such record goes unmarked."""
    registry = fx.import_api_module(name=REGISTRY)
    shaped = _comment_shaped(registry=registry)
    unscanned = [operation_id for operation_id in COMMENT_WRITE_IDS if operation_id not in shaped]
    assert unscanned == [], f"the scan reads both families' records, so it finds each of D2's five IDs; not {unscanned}"
    operations = _comment_write_operations(registry=registry)
    missing = [operation_id for operation_id in shaped if operation_id not in operations]
    assert missing == [], f"records of a comment write's shape missing from {COMMENT_WRITE_OPERATIONS}: {missing}"


# --- AC-2.1: `comment-issue` -----------------------------------------------------------------------------------------


def test_comment_issue_sends_the_marked_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.1: ``comment-issue 1 --body <text>`` posts the literal marked text of a body that does not carry the
    comment marker, the marker in it once; standard output is the forge's reply (UB-3)."""
    reply = _comment_reply(comment_id=COMMENT_ID, body=CLAIM_MARKED)
    exchange = Exchange(method=fx.METHOD_POST, path=ISSUE_COMMENTS_PATH, reply=reply, status=fx.CREATED)
    argv = (COMMENT_ISSUE, str(ISSUE_NUMBER), OPTION_BODY, CLAIM)
    body = _body_sent(exchange=exchange, argv=argv, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert body == {FIELD_BODY: CLAIM_MARKED}, f"comment-issue sent {body!r}, not the literal marked text"
    assert body[FIELD_BODY].count(MARKER_LITERAL) == 1, f"the marker occurs other than once in {body[FIELD_BODY]!r}"


def test_comment_issue_sends_a_white_space_body_as_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.1: ``comment-issue 1 --body " "``, a comment write of a body of white space only, sends ``" "``."""
    _assert_a_comment_write(operation_id=OP_CREATE_COMMENT)
    reply = _comment_reply(comment_id=COMMENT_ID, body=WHITE_SPACE_BODY)
    exchange = Exchange(method=fx.METHOD_POST, path=ISSUE_COMMENTS_PATH, reply=reply, status=fx.CREATED)
    argv = (COMMENT_ISSUE, str(ISSUE_NUMBER), OPTION_BODY, WHITE_SPACE_BODY)
    body = _body_sent(exchange=exchange, argv=argv, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert body == {FIELD_BODY: WHITE_SPACE_BODY}, f"comment-issue sent {body!r}, not the white-space body as given"


# --- AC-2.2, AC-2.3: `call` of each comment write --------------------------------------------------------------------


@ON_EACH_CALL_CASE
def test_call_of_a_comment_write_sends_the_marked_text(
    case: CommentWriteCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2: ``call`` of a comment write whose ``body`` does not carry the comment marker sends the literal marked
    text in its place, the marker in it once, and every other path, query and body value as given; standard output is
    the forge's reply (UB-3)."""
    exchange = case.exchange(reply_body=CLAIM_MARKED)
    argv = case.argv(body=CLAIM)
    body = _body_sent(exchange=exchange, argv=argv, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert body == case.members(body=CLAIM_MARKED), (
        f"call {case.operation_id} sent {body!r}, not the literal marked text and the other values as given"
    )
    assert body[FIELD_BODY].count(MARKER_LITERAL) == 1, f"the marker occurs other than once in {body[FIELD_BODY]!r}"


@ON_EACH_CALL_CASE
def test_call_of_a_comment_write_sends_a_marked_text_as_given(
    case: CommentWriteCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.3: ``call`` of a comment write whose ``body`` already carries the comment marker (a comment read back and
    sent through ``issues/update-comment``, for one) sends it byte for byte, and every other value as given."""
    _assert_a_comment_write(operation_id=case.operation_id)
    exchange = case.exchange(reply_body=CLAIM_MARKED)
    argv = case.argv(body=CLAIM_MARKED)
    body = _body_sent(exchange=exchange, argv=argv, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert body == case.members(body=CLAIM_MARKED), (
        f"call {case.operation_id} sent {body!r}, not the already-marked text byte for byte and the other values as "
        "given"
    )


# --- UB-1, UB-2: what stays as it is ---------------------------------------------------------------------------------


def test_call_of_an_issue_update_sends_its_body_as_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-1: ``call issues/update -f body=<text>`` writes the issue's own text, not a comment: it goes as given."""
    reply = fx.issue_entry(number=ISSUE_NUMBER, title=ISSUE_TITLE, body=CLAIM)
    exchange = Exchange(method=fx.METHOD_PATCH, path=ISSUE_PATH, reply=reply)
    argv = (
        CALL,
        OP_ISSUES_UPDATE,
        OPTION_PATH,
        f"{PATH_ISSUE_NUMBER}{ASSIGNMENT_SEPARATOR}{ISSUE_NUMBER}",
        OPTION_RAW_FIELD,
        f"{FIELD_BODY}{ASSIGNMENT_SEPARATOR}{CLAIM}",
    )
    body = _body_sent(exchange=exchange, argv=argv, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert body == {FIELD_BODY: CLAIM}, f"call {OP_ISSUES_UPDATE} sent {body!r}, not its text as given"


def test_create_pr_sends_its_body_as_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-1: ``create-pr --body`` writes the pull request's description, not a comment: its title, head, base and
    body go as given."""
    reply = fx.pull_entry(number=PULL_NUMBER, title=fx.PULL_TITLE, body=CLAIM)
    exchange = Exchange(method=fx.METHOD_POST, path=fx.PULLS_PATH, reply=reply, status=fx.CREATED)
    argv = (CREATE_PR, OPTION_HEAD, fx.FEATURE_BRANCH, OPTION_TITLE, fx.PULL_TITLE, OPTION_BODY, CLAIM)
    body = _body_sent(exchange=exchange, argv=argv, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    expected = {
        FIELD_TITLE: fx.PULL_TITLE,
        FIELD_HEAD: fx.FEATURE_BRANCH,
        FIELD_BASE: fx.BRANCH_MAIN,
        FIELD_BODY: CLAIM,
    }
    assert body == expected, f"create-pr sent {body!r}, not its title, head, base and body as given"


def test_approve_pr_sends_its_review_body_as_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-1: ``approve-pr --body`` submits a review, not a comment write: its event and body go as given."""
    reply = fx.review_entry(body=CLAIM)
    exchange = Exchange(method=fx.METHOD_POST, path=f"{fx.PULLS_PATH}/{PULL_NUMBER}/reviews", reply=reply)
    argv = (APPROVE_PR, str(PULL_NUMBER), OPTION_BODY, CLAIM)
    body = _body_sent(exchange=exchange, argv=argv, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert body == {FIELD_EVENT: REVIEW_EVENT_APPROVE, FIELD_BODY: CLAIM}, (
        f"approve-pr sent {body!r}, not its event and body as given"
    )


def test_send_of_a_comment_write_without_a_body_sends_no_body(monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-2: ``registry.send`` of ``issues/create-comment`` with ``body=None`` sends its ``POST`` with no body and no
    ``Content-Type``, and returns the forge's answer."""
    registry = fx.import_api_module(name=REGISTRY)
    transport = fx.import_api_module(name=TRANSPORT)
    fx.refuse_connections(monkeypatch=monkeypatch)
    reply = _comment_reply(comment_id=COMMENT_ID, body=CLAIM)
    exchange = Exchange(method=fx.METHOD_POST, path=ISSUE_COMMENTS_PATH, reply=reply, status=fx.CREATED)
    host = fx.FakeGitHub()
    exchange.route().install(host=host)
    host.install(monkeypatch=monkeypatch)
    response = registry.send(
        transport=transport.Transport(token=fx.FIXTURE_TOKEN),
        operation_id=OP_CREATE_COMMENT,
        path_params={PATH_OWNER: fx.OWNER, PATH_REPO: fx.REPOSITORY, PATH_ISSUE_NUMBER: ISSUE_NUMBER},
        body=None,
    )
    host.assert_every_request_routed()
    sent = [(request.method, request.path) for request in host.requests]
    assert sent == [(exchange.method, exchange.path)], f"one request, {exchange.method} {exchange.path}; sent {sent}"
    request = host.requests[0]
    assert request.body is None, f"send with body=None sent the body {request.body!r}"
    content_type = request.header(name=fx.HEADER_CONTENT_TYPE)
    assert content_type is None, f"send with body=None sent the Content-Type {content_type!r}"
    assert response.json() == reply, f"send returned {response.json()!r}, not the forge's answer"
