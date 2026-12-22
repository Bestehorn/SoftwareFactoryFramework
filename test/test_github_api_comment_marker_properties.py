"""The Hypothesis properties of the comment marker (issue #97, design.md D1, D3 and § Correctness Properties; AC-1.1,
AC-2.1, AC-2.3, AC-3.3) on both copies of ``comment_marker.py``, ``github_api/comment_marker.py`` and
``gitlab_api/comment_marker.py``, and on the merge steward's own marking, ``marked_text`` in ``merge_steward.py``.

The comment marker is this module's literal ``MARKER``, ``<!-- software-factory-framework -->``, and the marked text
of a text ``T`` is this module's own oracle (``_marked_literal``): ``T`` when ``T`` carries the marker or holds only
white space, else ``T``, a blank line (``SEPARATOR``) and the marker. Each property holds on each module named:

- ``carries_marker(body=...)`` (AC-1.1), on each copy: true for any ``a + MARKER + b``; false for any text drawn
  without ``<``, near misses of the marker among them;
- ``marked_text(text=...)`` (AC-2.1, AC-2.3), on each copy and on the steward: for any text without the marker that
  holds a character other than white space, the text, the separator and the marker, the marker exactly once; for any
  text of white space only (``""``, ``" "`` and ``"\\n\\t"`` among the examples), the text itself; for any text
  carrying the marker, the text itself; and for any text, ``marked_text`` of its marked text is its marked text;
- the steward's readers (AC-3.3), over sequences of comments built from its record lines (``merge-steward: landed
  <hex> (PR #<n>, ...)``, ``merge-steward: queued PR #<n>``, ``merge-steward: claim-started <time>``, other
  ``merge-steward:`` notes) and arbitrary lines, some comments already marked, each sequence marked by each of the
  three writers: ``last_landing``, ``claim_started`` and each comment's matches of ``LANDED_PR_RE`` and ``QUEUED_RE``
  are the same on the marked as on the unmarked sequence, a hand-off note whose last line is its ``claim-started`` line
  among the examples; and for a PR that left the queue, ``Steward.wait_landed`` ends the same way on both sequences,
  and the excerpt it prints after its ``returned:`` line is, on the marked sequence, the marked text of the comment it
  selects on the unmarked one (the last that starts with ``merge-steward:``), cut to its first ``EXCERPT_CHARACTERS``
  characters as ``wait_landed`` cuts it.

Every module is loaded by path inside the test body (``_load_by_path``) under its own ``sys.modules`` key, the
steward's apart from the ``merge_steward`` key of ``src/payload/test/test_merge_steward.py``, as
``test/test_github_api_ci_properties.py`` loads its contract copies; so while a copy is not written every test of it
fails on the assertion that names the file, never the collection. The steward's ``marked_text``, which this change
adds to an existing module, is read after an ``assert hasattr(...)`` that names it (``_named``). No module under test
imports a wrapper package, so no test puts the scripts directory on ``sys.path``.

``wait_landed`` runs against ``ReturnedPrHost``, an in-memory tracker of one open PR that is not queued, as
``test_merge_steward.py``'s ``FakeHost`` stands in for the forge; such a wait ends on its first poll, so it runs no
git command and never sleeps, and needs no fake clock. Its standard output is collected with
``contextlib.redirect_stdout``, because Hypothesis refuses the function-scoped ``capsys`` fixture in a ``@given`` test.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the examples of the same functions are ``src/payload/test/test_github_api_comment_marker.py``'s and
``src/payload/test/test_merge_steward.py``'s.

Run: ``python scripts/run_tests.py test/test_github_api_comment_marker_properties.py`` (no network).
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import pytest
from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
COMMENT_MARKER_FILE = "comment_marker.py"
STEWARD_FILE = "merge_steward.py"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
STEWARD_ID = "merge_steward"
PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
WRITER_IDS = (GITHUB_PACKAGE, GITLAB_PACKAGE, STEWARD_ID)
COPY_DESCRIPTION = "the comment marker copy"
STEWARD_DESCRIPTION = "the merge steward"

#: The comment marker, the separator before it and the white space test, as design.md D1 states them; this module's
#: own literals, never read from a module under test.
MARKER = "<!-- software-factory-framework -->"
SEPARATOR = "\n\n"
#: Every character ``str.isspace`` holds for, the white space ``str.strip`` removes: a text of only these holds no
#: character other than white space.
WHITE_SPACE = "".join(chr(code) for code in range(sys.maxunicode + 1) if chr(code).isspace())

# The names D1 gives the copies' functions and D3 the steward's.
CARRIES_MARKER = "carries_marker"
MARKED_TEXT = "marked_text"


@dataclass(frozen=True)
class MarkingModule:
    """One module that writes the marked text: its file, the fixed ``sys.modules`` key it is loaded under by path, and
    what the assertion that names a missing file calls it."""

    path: Path
    module: str
    description: str


GITHUB_COPY = MarkingModule(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / COMMENT_MARKER_FILE,
    module="github_comment_marker_properties",
    description=COPY_DESCRIPTION,
)
GITLAB_COPY = MarkingModule(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / COMMENT_MARKER_FILE,
    module="gitlab_comment_marker_properties",
    description=COPY_DESCRIPTION,
)
STEWARD = MarkingModule(
    path=SCRIPTS_DIR / STEWARD_FILE, module="merge_steward_comment_marker_properties", description=STEWARD_DESCRIPTION
)
MARKER_COPIES = (GITHUB_COPY, GITLAB_COPY)
WRITERS = (GITHUB_COPY, GITLAB_COPY, STEWARD)
ON_EACH_COPY = pytest.mark.parametrize(argnames="marker_copy", argvalues=MARKER_COPIES, ids=PACKAGES)
ON_EACH_WRITER = pytest.mark.parametrize(argnames="writer", argvalues=WRITERS, ids=WRITER_IDS)

#: Examples per property: each runs in microseconds, the reader properties included, so the module runs in seconds.
TEXT_EXAMPLES = 60
SEQUENCE_EXAMPLES = 50

# --- strategies of texts ---------------------------------------------------------------------------------------------

#: Pieces of a text: the marker's parts, near misses of it (one character short at either end), a steward line, and
#: white space of ASCII and beyond it, so drawn texts hold the marker's shape, a blank line or only white space.
TEXT_PIECES = (
    "<!--",
    "-->",
    " software-factory-framework ",
    "<!-- software-factory-framework",
    "software-factory-framework -->",
    MARKER[:-1],
    MARKER[1:],
    "merge-steward: landed 0123abc (PR #7, direct merge)",
    "\n",
    "\r\n",
    " ",
    "\t",
    "\u00a0",
    "\u3000",
)
TEXTS = st.lists(elements=st.text(max_size=8) | st.sampled_from(elements=TEXT_PIECES), max_size=6).map(pack="".join)
#: Texts that carry the marker: any text, the marker, any text.
CARRYING_TEXTS = st.tuples(TEXTS, TEXTS).map(  # positional: st.tuples takes *args
    pack=lambda parts: parts[0] + MARKER + parts[1]
)
VISIBLE_CHARACTERS = st.characters(exclude_characters=WHITE_SPACE)
#: Texts that hold a character other than white space: any text, one such character, any text.
VISIBLE_TEXTS = st.tuples(TEXTS, VISIBLE_CHARACTERS, TEXTS).map(pack="".join)  # positional: st.tuples takes *args
WHITE_SPACE_TEXTS = st.text(alphabet=WHITE_SPACE, max_size=8)
#: Pieces without `<`: the marker without its first character, its other parts, and a full-width less-than sign.
NO_BRACKET_PIECES = (
    MARKER[1:],
    "!--",
    "-->",
    " software-factory-framework ",
    "\uff1c!-- software-factory-framework -->",
)
NO_BRACKET_TEXTS = st.lists(
    elements=st.text(alphabet=st.characters(exclude_characters="<"), max_size=8)
    | st.sampled_from(elements=NO_BRACKET_PIECES),
    max_size=6,
).map(pack="".join)
ANY_TEXTS = TEXTS | CARRYING_TEXTS | WHITE_SPACE_TEXTS


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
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


def _module(*, source: MarkingModule) -> ModuleType:
    """The module of ``source``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=source.path, name=source.module, description=source.description)


def _named(*, module: ModuleType, name: str) -> Any:
    """The member ``name`` of ``module``; one it does not define fails the calling test on this assertion."""
    assert hasattr(module, name), f"{Path(str(module.__file__)).relative_to(ROOT).as_posix()} defines no {name}"
    return getattr(module, name)


def _marked_text_of(*, writer: MarkingModule) -> Any:
    """``marked_text`` of ``writer``: a copy's (D1) or the steward's (D3)."""
    return _named(module=_module(source=writer), name=MARKED_TEXT)


def _marked_literal(*, text: str) -> str:
    """The marked text of ``text`` as the glossary and D1 state it: ``text`` when it carries the marker or holds only
    white space, else ``text``, the separator and the marker."""
    if MARKER in text or not text.strip():
        return text
    return text + SEPARATOR + MARKER


# --- AC-1.1: the reader ----------------------------------------------------------------------------------------------


@ON_EACH_COPY
# The first example loads the copy; a deadline would time that one-time cost against the later examples and report it
# as unreliable timing, which is not what the property states.
@settings(deadline=None, max_examples=TEXT_EXAMPLES)
@given(before=TEXTS, after=TEXTS)
def test_a_text_holding_the_marker_carries_it(marker_copy: MarkingModule, before: str, after: str) -> None:
    """AC-1.1 property: for any ``a`` and ``b``, ``carries_marker(body=a + MARKER + b)`` is true."""
    carries_marker = _named(module=_module(source=marker_copy), name=CARRIES_MARKER)
    body = before + MARKER + after
    assert carries_marker(body=body) is True, f"carries_marker({body!r}) is not true"


@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=TEXT_EXAMPLES)
@given(body=NO_BRACKET_TEXTS)
@example(body="")
@example(body=MARKER[1:])
def test_a_text_without_an_opening_bracket_does_not_carry_the_marker(marker_copy: MarkingModule, body: str) -> None:
    """AC-1.1 property: for any text drawn without ``<``, the marker without its ``<`` among them,
    ``carries_marker(body=...)`` is false."""
    carries_marker = _named(module=_module(source=marker_copy), name=CARRIES_MARKER)
    assert carries_marker(body=body) is False, f"carries_marker({body!r}) is not false"


# --- AC-2.1, AC-2.3: the marked text ---------------------------------------------------------------------------------


@ON_EACH_WRITER
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=TEXT_EXAMPLES)
@given(text=VISIBLE_TEXTS)
@example(text="merge-steward: queued PR #7")
@example(text="Done.\n")
def test_marked_text_appends_the_marker_once_after_a_blank_line(writer: MarkingModule, text: str) -> None:
    """AC-2.1 property: for any text without the marker that holds a character other than white space,
    ``marked_text`` gives the text, ``SEPARATOR`` and ``MARKER``, the marker exactly once."""
    assume(MARKER not in text)
    marked_text = _marked_text_of(writer=writer)
    marked = marked_text(text=text)
    assert marked == text + SEPARATOR + MARKER, f"marked_text({text!r}) is {marked!r}"
    assert marked.count(MARKER) == 1, f"marked_text({text!r}) holds the marker {marked.count(MARKER)} times"


@ON_EACH_WRITER
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=TEXT_EXAMPLES)
@given(text=WHITE_SPACE_TEXTS)
@example(text="")
@example(text=" ")
@example(text="\n\t")
def test_marked_text_returns_a_text_of_white_space_as_given(writer: MarkingModule, text: str) -> None:
    """AC-2.1 property: for any text made only of white space, ``marked_text`` gives the text itself."""
    marked_text = _marked_text_of(writer=writer)
    assert marked_text(text=text) == text, f"marked_text({text!r}) is not {text!r}"


@ON_EACH_WRITER
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=TEXT_EXAMPLES)
@given(text=CARRYING_TEXTS)
@example(text=MARKER)
@example(text="merge-steward: queued PR #7" + SEPARATOR + MARKER)
def test_marked_text_returns_a_text_carrying_the_marker_as_given(writer: MarkingModule, text: str) -> None:
    """AC-2.3 property: for any text carrying the marker, ``marked_text`` gives the text itself."""
    marked_text = _marked_text_of(writer=writer)
    assert marked_text(text=text) == text, f"marked_text({text!r}) is not {text!r}"


@ON_EACH_WRITER
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=TEXT_EXAMPLES)
@given(text=ANY_TEXTS)
def test_marking_a_marked_text_changes_nothing(writer: MarkingModule, text: str) -> None:
    """AC-2.3 property: for any text ``T``, ``marked_text(marked_text(T)) == marked_text(T)``, and that is the marked
    text of ``T`` (``_marked_literal``)."""
    marked_text = _marked_text_of(writer=writer)
    once = marked_text(text=text)
    assert once == _marked_literal(text=text), f"marked_text({text!r}) is {once!r}"
    assert marked_text(text=once) == once, f"marked_text({once!r}) is not {once!r}"


# --- AC-3.3: the steward's readers -----------------------------------------------------------------------------------

LF = "\n"
CR = "\r"
STEWARD_PREFIX = "merge-steward:"
RETURNED_PREFIX = "returned: "
#: How many characters of the selected comment ``wait_landed`` prints after its ``returned:`` line.
EXCERPT_CHARACTERS = 600
HEX_DIGITS = "0123456789abcdef"
FILLER = "x"
#: The steward's record lines (``merge_steward.py``: the landing record of a train and of a direct merge,
#: ``QUEUED_LINE``) and an agent's hand-off line (``.claude/docs/delivery.md``).
LANDED_LINE = "merge-steward: landed {sha} (PR #{number}, {tail})"
LANDED_TAILS = ("train run https://ci/steward-run", "train run n/a", "direct merge")
QUEUED_LINE = "merge-steward: queued PR #{number}"
CLAIM_STARTED_LINE = "merge-steward: claim-started {time}"
#: The steward's own form of a time (``iso``): UTC to the second, then ``Z``.
STEWARD_TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
#: A word in which ``parse_iso`` reads no time.
UNREADABLE_TIME = "soon"


def _steward_time(*, moment: datetime) -> str:
    """``moment`` as the steward writes a time (``iso``)."""
    return moment.strftime(STEWARD_TIME_FORMAT)


def _offset_time(*, moment: datetime) -> str:
    """``moment`` in ISO 8601 with its offset, ``+00:00``."""
    return moment.isoformat()


def _unreadable_time(*, moment: datetime) -> str:
    """No time at all: a word ``parse_iso`` cannot read, whatever ``moment`` is."""
    return UNREADABLE_TIME


#: The forms a claim time is written in.
CLAIM_TIME_FORMS: Tuple[Callable[..., str], ...] = (_steward_time, _offset_time, _unreadable_time)
FIRST_CLAIM = datetime(year=2026, month=1, day=1)
LAST_CLAIM = datetime(year=2027, month=12, day=31)
#: The PR ``wait_landed`` waits for; drawn records name it among others, so some of its comments record its landing.
WAITED_PR = 7
PR_NUMBERS = st.integers(min_value=1, max_value=12)
HEAD_SHA = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret
#: The state ``HostAPI.pr_state`` gives an open PR.
OPEN_STATE = "open"

# The label keys of the steward's settings (``STEWARD_DEFAULTS``) that ``_returned`` reads.
KEY_FAILED_LABEL = "failed_label"
KEY_CONFLICT_LABEL = "conflict_label"
#: The labels of a PR that left the queue: none, or the label of a red or a conflicting train, or both.
RETURN_LABEL_KEYS = ((), (KEY_FAILED_LABEL,), (KEY_CONFLICT_LABEL,), (KEY_FAILED_LABEL, KEY_CONFLICT_LABEL))
#: ``wait_landed``'s bounds: a returned PR's wait ends on its first poll, long before either.
WAIT_TIMEOUT_SECONDS = 5.0
POLL_SECONDS = 0.01

# The readers of AC-3.3, by what each returns.
READER_LAST_LANDING = "last_landing"
READER_CLAIM_STARTED = "claim_started"
READER_LANDED_PR = "LANDED_PR_RE matches per comment"
READER_QUEUED = "QUEUED_RE matches per comment"

#: Characters and pieces of an arbitrary line: hex digits, the punctuation of a record, `<` and `!` of an HTML
#: comment, CR and LF, and fragments of the record lines and of the marker, so arbitrary lines hold near misses.
ARBITRARY_CHARACTERS = ("a", "f", "x", "0", "7", " ", "#", "(", ")", ":", "-", "<", "!", ">", "\t", CR, LF)
ARBITRARY_PIECES = (
    STEWARD_PREFIX,
    "merge-steward: landed ",
    "merge-steward: queued PR #",
    "merge-steward: claim-started ",
    " (PR #",
    "0123abc",
    "<!--",
    "-->",
    MARKER,
    "\u00a0",
)


def _landed_line(*, sha: str, number: int, tail: str) -> str:
    """The steward's landing record of PR ``number`` as ``sha``."""
    return LANDED_LINE.format(sha=sha, number=number, tail=tail)


def _claim_started_line(*, moment: datetime, form: int) -> str:
    """An agent's ``claim-started`` line, its time ``moment`` written in the form ``form`` (``CLAIM_TIME_FORMS``)."""
    return CLAIM_STARTED_LINE.format(time=CLAIM_TIME_FORMS[form](moment=moment))


def _comment(*, lines: Sequence[str], line_end: str, final_line_end: bool, pre_marked: bool) -> str:
    """A comment of ``lines`` joined with ``line_end``, with one after the last when ``final_line_end``; when
    ``pre_marked``, its marked text, as a wrapper posts it and the steward reads it back."""
    text = line_end.join(lines) + (line_end if final_line_end and lines else "")
    return _marked_literal(text=text) if pre_marked else text


LANDED_LINES = st.builds(
    _landed_line,  # positional: st.builds takes its target positional-only
    sha=st.text(alphabet=HEX_DIGITS, min_size=7, max_size=40),
    number=PR_NUMBERS,
    tail=st.sampled_from(elements=LANDED_TAILS),
)
QUEUED_LINES = PR_NUMBERS.map(pack=lambda number: QUEUED_LINE.format(number=number))
CLAIM_STARTED_LINES = st.builds(
    _claim_started_line,  # positional: st.builds takes its target positional-only
    moment=st.datetimes(min_value=FIRST_CLAIM, max_value=LAST_CLAIM, timezones=st.just(value=timezone.utc)),
    form=st.integers(min_value=0, max_value=len(CLAIM_TIME_FORMS) - 1),
)
ARBITRARY_LINES = st.lists(
    elements=st.text(alphabet=ARBITRARY_CHARACTERS, max_size=6) | st.sampled_from(elements=ARBITRARY_PIECES),
    max_size=4,
).map(pack="".join)
#: Other steward notes (a return, a refusal): the steward's prefix and an arbitrary line.
STEWARD_NOTES = ARBITRARY_LINES.map(pack=lambda text: f"{STEWARD_PREFIX} {text}")
#: Lines long enough that a comment of them reaches the excerpt's cut, before or inside its marker.
FILLER_LINES = st.integers(min_value=0, max_value=EXCERPT_CHARACTERS + 40).map(pack=lambda count: FILLER * count)
COMMENTS = st.builds(
    _comment,  # positional: st.builds takes its target positional-only
    lines=st.lists(
        elements=LANDED_LINES | QUEUED_LINES | CLAIM_STARTED_LINES | STEWARD_NOTES | ARBITRARY_LINES | FILLER_LINES,
        max_size=5,
    ),
    line_end=st.sampled_from(elements=(LF, CR + LF)),
    final_line_end=st.booleans(),
    # One comment in four was posted marked already.
    pre_marked=st.sampled_from(elements=(False, False, False, True)),
)
SEQUENCES = st.lists(elements=COMMENTS, max_size=6)

#: A hand-off note whose last line is its ``claim-started`` line (``.claude/docs/delivery.md``), after the landing.
HANDOFF_NOTE = (
    f"Handed off: PR #{WAITED_PR} is queued.\n"
    f"{QUEUED_LINE.format(number=WAITED_PR)}\n"
    f"{CLAIM_STARTED_LINE.format(time='2026-12-22T09:15:00Z')}"
)
LANDING_RECORD = _landed_line(sha="0123abc", number=WAITED_PR, tail=LANDED_TAILS[0])
#: How far before the excerpt's cut a steward note ends, so the cut falls inside the marker of its marked text.
CUT_MARGIN = 20
CUT_NOTE_HEAD = QUEUED_LINE.format(number=WAITED_PR) + LF
CUT_NOTE = CUT_NOTE_HEAD + FILLER * (EXCERPT_CHARACTERS - CUT_MARGIN - len(CUT_NOTE_HEAD))


def _marked_sequence(*, writer: MarkingModule, comments: Sequence[str]) -> List[str]:
    """``comments``, each marked by ``writer``'s ``marked_text``; each must be its marked text (``_marked_literal``),
    or the readers would be compared on texts that are not marked."""
    marked_text = _marked_text_of(writer=writer)
    marked = [marked_text(text=text) for text in comments]
    assert marked == [_marked_literal(text=text) for text in comments], f"the marked texts of {comments!r}"
    return marked


def _readings(*, steward: ModuleType, comments: Sequence[str]) -> Dict[str, Any]:
    """What each reader of AC-3.3 gives for ``comments``: ``last_landing`` and ``claim_started`` over the sequence,
    and each comment's matches of ``LANDED_PR_RE`` (as ``landing_of`` and ``check_handoff`` read them) and of
    ``QUEUED_RE`` (as ``_prs_in_flight`` and ``check_handoff`` read them)."""
    landed_pr = steward.LANDED_PR_RE
    queued = steward.QUEUED_RE
    return {
        READER_LAST_LANDING: steward.last_landing(comments=list(comments)),
        READER_CLAIM_STARTED: steward.claim_started(comments=list(comments)),
        READER_LANDED_PR: [[match.groups() for match in landed_pr.finditer(string=text)] for text in comments],
        READER_QUEUED: [queued.findall(string=text) for text in comments],
    }


@ON_EACH_WRITER
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=SEQUENCE_EXAMPLES)
@given(comments=SEQUENCES)
@example(comments=[LANDING_RECORD, HANDOFF_NOTE])
@example(comments=[HANDOFF_NOTE + LF])
def test_the_steward_readers_read_a_marked_sequence_as_the_unmarked_one(
    writer: MarkingModule, comments: List[str]
) -> None:
    """AC-3.3 property: for any sequence of comments of record lines and arbitrary lines, ``last_landing``,
    ``claim_started`` and each comment's ``LANDED_PR_RE`` and ``QUEUED_RE`` matches are the same on the sequence
    marked by ``writer`` as on the sequence itself."""
    steward = _module(source=STEWARD)
    marked = _marked_sequence(writer=writer, comments=comments)
    assert _readings(steward=steward, comments=marked) == _readings(steward=steward, comments=comments)


class ReturnedPrHost:
    """The tracker ``wait_landed`` polls for one open PR that is not queued: its comments, as given, and the PR. A
    returned PR's wait reads nothing else, so this host has no other ``HostAPI`` method."""

    def __init__(self, *, pull_request: Any, comments: Sequence[str]) -> None:
        self.pull_request = pull_request
        self.comments = list(comments)

    def pr_comment_texts(self, number: int) -> List[str]:
        assert number == self.pull_request.number, f"wait_landed read the comments of PR #{number}"
        return list(self.comments)

    def pr_state(self, number: int) -> str:
        assert number == self.pull_request.number, f"wait_landed read the state of PR #{number}"
        return OPEN_STATE

    def pr(self, number: int) -> Any:
        assert number == self.pull_request.number, f"wait_landed read PR #{number}"
        return self.pull_request


def _wait_landed(*, steward: ModuleType, comments: Sequence[str], label_keys: Sequence[str]) -> Tuple[int, str]:
    """The exit and the standard output of ``Steward.wait_landed`` for ``WAITED_PR``, open, carrying the labels of
    ``label_keys`` and not the queue label, with ``comments`` on it. A returned PR's wait runs no git command, so the
    steward is given no ``Git``."""
    configured = steward.Settings(
        merge="steward",
        verification="watcher",
        trunk="main",
        host="github",
        remote="origin",
        steward=dict(steward.STEWARD_DEFAULTS),
    )
    pull_request = steward.PullRequest(
        number=WAITED_PR,
        title=f"Change {WAITED_PR}",
        head_sha=HEAD_SHA,
        base_ref="main",
        draft=False,
        body=f"Refs #{100 + WAITED_PR}",
        url=f"https://host/pr/{WAITED_PR}",
        labels=[configured.label(key=key) for key in label_keys],
    )
    host = ReturnedPrHost(pull_request=pull_request, comments=comments)
    waiter = steward.Steward(settings=configured, git=None, host=host, report=steward.Report())
    output = io.StringIO()
    with contextlib.redirect_stdout(new_target=output):
        code = waiter.wait_landed(number=WAITED_PR, timeout_seconds=WAIT_TIMEOUT_SECONDS, poll_seconds=POLL_SECONDS)
    return code, output.getvalue()


def _printed_excerpt(*, selected: Optional[str]) -> str:
    """What ``wait_landed`` prints after its ``returned:`` line for the comment it ``selected``: its first
    ``EXCERPT_CHARACTERS`` characters and a line end, nothing when it selected none."""
    return "" if selected is None else selected[:EXCERPT_CHARACTERS] + LF


@ON_EACH_WRITER
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=SEQUENCE_EXAMPLES)
@given(comments=SEQUENCES, label_keys=st.sampled_from(elements=RETURN_LABEL_KEYS))
@example(comments=[CUT_NOTE], label_keys=())
@example(comments=[CUT_NOTE, "A person's reply."], label_keys=(KEY_FAILED_LABEL,))
@example(comments=[HANDOFF_NOTE, LANDING_RECORD], label_keys=())
def test_wait_landed_prints_the_marked_text_of_the_comment_it_selects(
    writer: MarkingModule, comments: List[str], label_keys: Tuple[str, ...]
) -> None:
    """AC-3.3 property: for any comments on a PR that left the queue, ``wait_landed`` ends the same way on the
    comments marked by ``writer`` as on the comments themselves; when it reports the return, the excerpt it prints
    after its ``returned:`` line is, on the marked comments, the marked text of the comment it selects on the
    unmarked ones, the last that starts with ``merge-steward:``, cut to ``EXCERPT_CHARACTERS`` characters."""
    steward = _module(source=STEWARD)
    marked = _marked_sequence(writer=writer, comments=comments)
    unmarked_code, unmarked_output = _wait_landed(steward=steward, comments=comments, label_keys=label_keys)
    marked_code, marked_output = _wait_landed(steward=steward, comments=marked, label_keys=label_keys)
    assert marked_code == unmarked_code, (
        f"wait_landed exits {marked_code} on {marked!r}, {unmarked_code} on {comments!r}"
    )
    if unmarked_code == steward.EXIT_OK:
        # A landing record of the waited PR is among its comments: the wait reports that landing on both.
        assert marked_output == unmarked_output
        return
    assert unmarked_code == steward.EXIT_WAIT_NOT_SUCCESS, f"wait_landed exits {unmarked_code} on {comments!r}"
    returned_line, _, unmarked_excerpt = unmarked_output.partition(LF)
    assert returned_line.startswith(RETURNED_PREFIX), unmarked_output
    said = [text for text in comments if text.startswith(STEWARD_PREFIX)]
    selected = said[-1] if said else None
    # The oracle's selection is wait_landed's on the unmarked comments.
    assert unmarked_excerpt == _printed_excerpt(selected=selected)
    marked_selected = None if selected is None else _marked_literal(text=selected)
    assert marked_output == returned_line + LF + _printed_excerpt(selected=marked_selected)
