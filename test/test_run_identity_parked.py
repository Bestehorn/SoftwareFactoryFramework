"""Section 5 of the run-identity contract states the parked fleet leg's release as hooklib applies it (issue #104,
AC-4.1, AC-4.2, AC-4.3; design D3, D8).

``clients/claude/docs/run-identity.md`` section 5 is the field vocabulary an agent reads to know which values release a
Stop gate. Design D8 adds, after the ``HANDED_OFF`` row of its table, a ``Phase`` row for ``PARKED`` and a
``PARKED_ON`` row, and one consequence to the list after the table; the ``HANDED_OFF`` row keeps its ``QUEUED`` clause.
These tests hold that text to hooklib's rule (design D3):

- ``test_the_parked_row_releases_only_an_owned_fleet_leg`` (AC-4.1): one ``Phase`` row leads with a value of
  ``PARKED_PHASES``; it names ``FLEET_MODE`` as the exact mode, ``PARKED_ON`` and the next row, the ownership record
  and the keeper heartbeat by their paths under the host root, and says "not finished" for everything else.
- ``test_the_parked_row_names_exactly_the_phases_hooklib_parks`` (AC-4.1): the values that row lists before its
  ``ONLY`` are ``PARKED_PHASES``.
- ``test_the_parked_on_row_lists_the_six_forms_and_refuses_any_other_value`` (AC-4.2): one row's field is
  ``STATE_PARKED_ON``; it lists the six forms verbatim, as whole values, and says any other value releases nothing.
- ``test_each_parked_on_form_of_section_5_agrees_with_parked_on_re`` (AC-4.2): each form is in that row; with
  ``<run>`` and ``<PR>`` written as ``12`` it matches ``PARKED_ON_RE`` in full, and a numbered form as written does not.
- ``test_the_parked_rows_follow_the_handed_off_row`` (AC-4.1, AC-4.2, design D8): the ``HANDED_OFF`` row, the
  ``PARKED`` row and the ``PARKED_ON`` row are consecutive, so "the next row" of the ``PARKED`` row is ``PARKED_ON``.
- ``test_the_handed_off_row_keeps_queued_a_non_release`` (AC-4.3): the ``HANDED_OFF`` row's "everything else" cell
  names ``QUEUED`` as not finished, no row lists ``QUEUED`` as a release, and no release set of hooklib holds it.
- ``test_a_consequence_states_the_parked_fleet_leg`` (AC-4.1): one consequence names ``Phase: PARKED``; it names
  ``PARKED_ON``, the SESSION verdict, the ownership record of the session and the project, the heartbeat younger than
  twice its tick deadline (``FLEET_HEARTBEAT_STALE_SECONDS``) and the brake every other PARKED run keeps.
- ``test_queued_stays_a_non_release_in_the_fleet_mode`` (AC-4.3): that consequence says ``QUEUED`` stays a non-release
  in the fleet mode.
- ``test_the_consequence_count_agrees_with_its_list`` (design D8, "Six consequences" becoming "Seven"): the number word
  that opens the list is the number of its bullets.

Reading: section 5 runs from its ``## 5. `` heading to the next ``## `` heading. Its table is the first block of lines
that start with ``|``: a header, a separator, then rows of three cells (the field, the values that release a Stop gate,
what everything else means). A row is found by its field cell's plain text, compared upper-cased with hooklib's
``STATE_*`` key, and by the first code span of its release cell. The consequences are the top-level bullets after the
line ``<Number> consequences``. Phrases are matched on plain text: backticks dropped, whitespace runs folded to one
space, case ignored, and a phrase that starts or ends with a word character matches only as a whole token. Values (the
modes, the forms, the paths) are matched as code spans, exactly. Messages say "section 5", in ASCII, so a captured run
reads the same in any console encoding.

Loading: ``src/hooks/hooklib.py`` is loaded by path once per process, registered under a name of its own (its
dataclasses need a ``sys.modules`` entry), as ``test/test_framework_root_agreement.py`` ``load_hooklib`` loads it.
Every value compared with the text is read from that module after an ``assert hasattr`` naming it, so before a name
exists a row fails on an assertion, never on collection.

Run: ``python scripts/run_tests.py test/test_run_identity_parked.py``
"""

from __future__ import annotations

import functools
import importlib.util
import itertools
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import FrozenSet, List, Sequence, Tuple

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
CONTRACT_NAME = "clients/claude/docs/run-identity.md"
CONTRACT_PATH = REPOSITORY / "clients" / "claude" / "docs" / "run-identity.md"
HOOKLIB_PATH = REPOSITORY / "src" / "hooks" / "hooklib.py"
TEXT_ENCODING = "utf-8"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
LINE_FEED = "\n"

# --- Loading hooklib ------------------------------------------------------------------------------------------------

HOOKLIB_MODULE = "run_identity_parked_hooklib"
#: The names this module reads from hooklib, each checked before it is read.
HOOKLIB_NAMES = (
    "FLEET_MODE",
    "PARKED_PHASES",
    "PARKED_ON_RE",
    "HANDOFF_PHASES",
    "TERMINAL_PHASES",
    "STATE_PHASE",
    "STATE_PARKED_ON",
    "STATE_SESSION_ID",
    "HOST_ROOT_DIRNAME",
    "FLEET_DIRNAME",
    "FLEET_HOST_DIRNAME",
    "FLEET_LEGS_DIRNAME",
    "FLEET_HEARTBEAT_FILENAME",
    "FLEET_RECORD_SUFFIX",
    "FLEET_TICK_DEADLINE_SECONDS",
    "FLEET_HEARTBEAT_STALE_SECONDS",
)

# --- Cutting section 5 ----------------------------------------------------------------------------------------------

SECTION_5_RE = re.compile(pattern=r"^## 5\. ", flags=re.MULTILINE)
H2_RE = re.compile(pattern=r"^## ", flags=re.MULTILINE)
TABLE_MARK = "|"
TABLE_SEPARATOR_RE = re.compile(pattern=r"^\|(?:\s*:?-{3,}:?\s*\|)+\s*$")
ROW_CELLS = 3
#: Header and separator, then at least one row.
TABLE_MIN_LINES = 3
CODE_SPAN_RE = re.compile(pattern=r"`([^`\n]+)`")
CONSEQUENCES_RE = re.compile(pattern=r"^(?P<count>[A-Za-z]+) consequences\b", flags=re.MULTILINE)
COUNT_GROUP = "count"
BULLET_RE = re.compile(pattern=r"^- ", flags=re.MULTILINE)
NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
}

# --- Matching text --------------------------------------------------------------------------------------------------

WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
CODE_MARK = "`"
BLANK = " "
LEAD_CHARACTERS = 70
NO_VALUE = "(no code span)"

# --- What section 5 says (design D8; requirements AC-4.1 to AC-4.3) -------------------------------------------------

#: The word that bounds the values a `Phase` row lists: `<value> (...) releases ONLY when ...`.
ONLY_MARK = "ONLY"
NOT_FINISHED = "not finished"
WHOLE_VALUE = "whole value"
ANY_CASE = "any case"
HYPHENS_NORMALISED = "hyphens normalised"
EXACTLY = "exactly"
NEXT_ROW = "the next row"
OWNERSHIP_RECORD = "ownership record"
THIS_SESSION = "this session"
THIS_PROJECT = "this project"
LIVE_KEEPER = "live keeper"
ANY_OTHER_VALUE_RELEASES_NOTHING = "any other value releases nothing"
#: The six PARKED_ON forms (AC-4.2), as section 5 writes them.
RUN_PLACEHOLDER = "<run>"
PR_PLACEHOLDER = "<PR>"
PARKED_ON_FORMS = (
    f"ci {RUN_PLACEHOLDER}",
    f"landing #{PR_PLACEHOLDER}",
    f"trunk {RUN_PLACEHOLDER}",
    f"approval #{PR_PLACEHOLDER}",
    "answer",
    "drain",
)
PARKED_ON_FORM_IDS = ("ci-run", "landing-pr", "trunk-run", "approval-pr", "answer", "drain")
#: `<run>` and `<PR>` written as a number (design § Testing Strategy, Contract text).
NUMBER_EXAMPLE = "12"
#: The ownership record and the heartbeat as section 5 names them: under `~`, the home of the host root (design D1).
HOME_MARK = "~"
PATH_SEPARATOR = "/"
QUEUED = "QUEUED"
SESSION_VERDICT = "SESSION verdict"
SESSION_AND_PROJECT = "the session and the project"
HEARTBEAT = "heartbeat"
TWICE_ITS_TICK_DEADLINE = "twice its tick deadline"
#: "twice" (design D2: `FLEET_HEARTBEAT_STALE_SECONDS = 2 * FLEET_TICK_DEADLINE_SECONDS`).
TWICE = 2
KEEPS_ITS_BRAKE = "keeps its brake"
QUEUED_IN_THE_FLEET_MODE = "QUEUED stays a non-release in the fleet mode"


# --- Loading --------------------------------------------------------------------------------------------------------


def load_by_path(*, path: Path, name: str) -> ModuleType:
    """The module at ``path`` loaded afresh as ``name``, registered in ``sys.modules`` before it runs."""
    assert path.is_file(), f"{path} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"{path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


@functools.lru_cache(maxsize=1)
def load_hooklib() -> ModuleType:
    """``src/hooks/hooklib.py``, loaded by path once per process under a name of its own."""
    return load_by_path(path=HOOKLIB_PATH, name=HOOKLIB_MODULE)


def hooklib() -> ModuleType:
    """hooklib, checked for every name this module reads (#104 design D1 to D3)."""
    lib = load_hooklib()
    missing = [name for name in HOOKLIB_NAMES if not hasattr(lib, name)]
    assert not missing, f"hooklib defines no {missing} (#104 design D1 to D3)"
    return lib


# --- Reading text ---------------------------------------------------------------------------------------------------


def _folded(*, text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text).strip()


def _plain(*, text: str) -> str:
    """The folded text without its backticks: the form phrases are matched in."""
    return _folded(text=text.replace(CODE_MARK, ""))


def _spans(*, text: str) -> Tuple[str, ...]:
    """The code spans of ``text``, in order, as written between their backticks."""
    return tuple(match.group(1) for match in CODE_SPAN_RE.finditer(string=text))


def _holds(*, text: str, phrase: str) -> bool:
    """Whether the plain ``text`` holds ``phrase``, case ignored; at a word-character end the phrase may not continue a
    longer word or hyphenated name."""
    plain = _plain(text=phrase)
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=plain[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=plain[-1]) else ""
    pattern = re.compile(pattern=head + re.escape(pattern=plain) + tail, flags=re.IGNORECASE)
    return pattern.search(string=text) is not None


def _missing_phrases(*, text: str, phrases: Sequence[str]) -> List[str]:
    return [f"does not say {phrase!r}" for phrase in phrases if not _holds(text=text, phrase=phrase)]


def _missing_spans(*, spans: Sequence[str], values: Sequence[str]) -> List[str]:
    return [f"does not name `{value}`" for value in values if value not in spans]


def _lead(*, text: str) -> str:
    return _plain(text=text)[:LEAD_CHARACTERS]


@functools.lru_cache(maxsize=1)
def section_5() -> str:
    """section 5 of the contract, from its heading to the next ``## `` heading, line ends as line feeds."""
    assert CONTRACT_PATH.is_file(), f"{CONTRACT_NAME} does not exist"
    text = CONTRACT_PATH.read_text(encoding=TEXT_ENCODING).replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)
    starts = [match.start() for match in SECTION_5_RE.finditer(string=text)]
    assert len(starts) == 1, f"{CONTRACT_NAME}: `## 5. ` heads {len(starts)} sections, expected exactly one"
    following = H2_RE.search(string=text, pos=starts[0] + 1)
    return text[starts[0] : len(text) if following is None else following.start()]


@dataclass(frozen=True)
class TableRow:
    """One row of section 5's table: the field, the values that release a Stop gate, and what everything else means."""

    field: str
    releases: str
    otherwise: str

    @property
    def text(self) -> str:
        return BLANK.join((self.field, self.releases, self.otherwise))

    @property
    def plain(self) -> str:
        return _plain(text=self.text)

    @property
    def spans(self) -> Tuple[str, ...]:
        return (*_spans(text=self.field), *_spans(text=self.releases), *_spans(text=self.otherwise))

    @property
    def field_key(self) -> str:
        """The field as ``parse_state`` keys it: its plain text upper-cased."""
        return _plain(text=self.field).upper()

    @property
    def lead_value(self) -> str:
        """The first code span of the release cell, upper-cased; empty when it has none."""
        spans = _spans(text=self.releases)
        return spans[0].upper() if spans else ""

    @property
    def label(self) -> str:
        return f"{_plain(text=self.field)}: {self.lead_value or NO_VALUE}"


@functools.lru_cache(maxsize=1)
def table_rows() -> Tuple[TableRow, ...]:
    """The rows of section 5's table, its header and separator left out."""
    lines = section_5().split(sep=LINE_FEED)
    first = next((index for index, line in enumerate(lines) if line.startswith(TABLE_MARK)), None)
    assert first is not None, f"section 5 of {CONTRACT_NAME} holds no table"
    block = [line.strip() for line in itertools.takewhile(lambda line: line.startswith(TABLE_MARK), lines[first:])]
    assert len(block) >= TABLE_MIN_LINES, f"section 5's table has {len(block)} lines: {block}"
    assert TABLE_SEPARATOR_RE.match(string=block[1]), f"section 5's table has no separator line: {block[1]!r}"
    rows = []
    for line in block[2:]:
        cells = [cell.strip() for cell in line.strip(TABLE_MARK).split(sep=TABLE_MARK)]
        assert len(cells) == ROW_CELLS, f"section 5's table row {line!r} has {len(cells)} cells, not {ROW_CELLS}"
        rows.append(TableRow(field=cells[0], releases=cells[1], otherwise=cells[2]))
    return tuple(rows)


def _listing() -> str:
    return "; ".join(row.label for row in table_rows())


def _the_one(*, found: Sequence[Tuple[int, TableRow]], what: str) -> Tuple[int, TableRow]:
    """The single row found, with its index in the table."""
    assert len(found) == 1, (
        f"section 5 of {CONTRACT_NAME}: {len(found)} rows {what}, expected exactly one; its rows are: {_listing()}"
    )
    return found[0]


def _upper(*, values: FrozenSet[str]) -> FrozenSet[str]:
    return frozenset(value.upper() for value in values)


def phase_row(*, lib: ModuleType, phases: FrozenSet[str], what: str) -> Tuple[int, TableRow]:
    """The one ``Phase`` row whose release cell leads with a value of ``phases``."""
    wanted = _upper(values=phases)
    found = [
        (index, row)
        for index, row in enumerate(table_rows())
        if row.field_key == lib.STATE_PHASE and row.lead_value in wanted
    ]
    return _the_one(found=found, what=what)


def parked_row(*, lib: ModuleType) -> Tuple[int, TableRow]:
    return phase_row(lib=lib, phases=lib.PARKED_PHASES, what=f"for Phase {sorted(lib.PARKED_PHASES)}")


def handed_off_row(*, lib: ModuleType) -> Tuple[int, TableRow]:
    return phase_row(lib=lib, phases=lib.HANDOFF_PHASES, what=f"for Phase {sorted(lib.HANDOFF_PHASES)}")


def parked_on_row(*, lib: ModuleType) -> Tuple[int, TableRow]:
    """The one row whose field is ``PARKED_ON``."""
    found = [(index, row) for index, row in enumerate(table_rows()) if row.field_key == lib.STATE_PARKED_ON]
    return _the_one(found=found, what=f"for the field {lib.STATE_PARKED_ON}")


def record_path_text(*, lib: ModuleType) -> str:
    """``~/.sff/fleet/legs/<SESSION_ID>.json``: the ownership record of a session, from hooklib's layout (D1)."""
    record = f"<{lib.STATE_SESSION_ID}>{lib.FLEET_RECORD_SUFFIX}"
    parts = (HOME_MARK, lib.HOST_ROOT_DIRNAME, lib.FLEET_DIRNAME, lib.FLEET_LEGS_DIRNAME, record)
    return PATH_SEPARATOR.join(parts)


def heartbeat_path_text(*, lib: ModuleType) -> str:
    """``~/.sff/fleet/host/heartbeat.json``: the keeper heartbeat, from hooklib's layout (D1)."""
    parts = (HOME_MARK, lib.HOST_ROOT_DIRNAME, lib.FLEET_DIRNAME, lib.FLEET_HOST_DIRNAME, lib.FLEET_HEARTBEAT_FILENAME)
    return PATH_SEPARATOR.join(parts)


def numbered(*, form: str) -> str:
    """``form`` with ``<run>`` and ``<PR>`` written as a number."""
    return form.replace(RUN_PLACEHOLDER, NUMBER_EXAMPLE).replace(PR_PLACEHOLDER, NUMBER_EXAMPLE)


@dataclass(frozen=True)
class Consequences:
    """The list after section 5's table: the number word that opens it and its top-level bullets."""

    count_word: str
    bullets: Tuple[str, ...]


def consequences() -> Consequences:
    text = section_5()
    heads = list(CONSEQUENCES_RE.finditer(string=text))
    assert len(heads) == 1, f"section 5 of {CONTRACT_NAME}: {len(heads)} lines open `<Number> consequences`, not one"
    after = text[heads[0].end() :]
    starts = [match.start() for match in BULLET_RE.finditer(string=after)]
    assert starts, f"section 5 of {CONTRACT_NAME}: no bullet follows `{heads[0].group(0)}`"
    bullets = tuple(after[begin:end] for begin, end in zip(starts, (*starts[1:], len(after))))
    return Consequences(count_word=heads[0].group(COUNT_GROUP), bullets=bullets)


def parked_consequence(*, lib: ModuleType) -> str:
    """The plain text of the one consequence that names ``Phase: <a value of PARKED_PHASES>``."""
    phrases = [f"{lib.STATE_PHASE}: {phase}" for phase in sorted(lib.PARKED_PHASES)]
    plain_bullets = [_plain(text=bullet) for bullet in consequences().bullets]
    found = [text for text in plain_bullets if any(_holds(text=text, phrase=phrase) for phrase in phrases)]
    leads = [text[:LEAD_CHARACTERS] for text in plain_bullets]
    assert len(found) == 1, (
        f"section 5 of {CONTRACT_NAME}: {len(found)} consequences name {phrases}, expected exactly one; the "
        f"consequences open with: {leads}"
    )
    return found[0]


# --- The rows -------------------------------------------------------------------------------------------------------


def test_the_parked_row_releases_only_an_owned_fleet_leg() -> None:
    """AC-4.1: section 5 lists ``Phase: PARKED`` as a release only in the exact fleet mode, with a valid ``PARKED_ON``
    (the next row's values), while the keeper's ownership record names this session and this project under a live
    keeper heartbeat; everything else is not finished."""
    lib = hooklib()
    _, row = parked_row(lib=lib)

    gaps = _missing_spans(
        spans=row.spans,
        values=(lib.FLEET_MODE, lib.STATE_PARKED_ON, record_path_text(lib=lib), heartbeat_path_text(lib=lib)),
    )
    gaps.extend(
        _missing_phrases(
            text=row.plain,
            phrases=(
                WHOLE_VALUE,
                ANY_CASE,
                f"{EXACTLY} {lib.FLEET_MODE}",
                HYPHENS_NORMALISED,
                NEXT_ROW,
                OWNERSHIP_RECORD,
                THIS_SESSION,
                THIS_PROJECT,
                LIVE_KEEPER,
            ),
        )
    )
    if not _holds(text=_plain(text=row.otherwise), phrase=NOT_FINISHED):
        gaps.append(f"its last cell {row.otherwise!r} does not say {NOT_FINISHED!r}")
    assert not gaps, f"AC-4.1: section 5's row {row.label} does not state the PARKED release:\n" + LINE_FEED.join(gaps)


def test_the_parked_row_names_exactly_the_phases_hooklib_parks() -> None:
    """AC-4.1: the values the ``PARKED`` row lists before its ``ONLY`` are hooklib's ``PARKED_PHASES``."""
    lib = hooklib()
    _, row = parked_row(lib=lib)

    head, only, _ = row.releases.partition(ONLY_MARK)

    assert only, f"AC-4.1: section 5's row {row.label} has no {ONLY_MARK!r} after its values: {row.releases!r}"
    named = frozenset(span.upper() for span in _spans(text=head))
    assert named == _upper(values=lib.PARKED_PHASES), (
        f"AC-4.1: section 5's row {row.label} lists {sorted(named)}, hooklib parks {sorted(lib.PARKED_PHASES)}"
    )


def test_the_parked_on_row_lists_the_six_forms_and_refuses_any_other_value() -> None:
    """AC-4.2: section 5's ``PARKED_ON`` row lists ``ci <run>``, ``landing #<PR>``, ``trunk <run>``, ``approval #<PR>``,
    ``answer`` and ``drain`` verbatim, as whole values, and says any other value releases nothing."""
    lib = hooklib()
    _, row = parked_on_row(lib=lib)

    gaps = _missing_spans(spans=row.spans, values=PARKED_ON_FORMS)
    gaps.extend(_missing_phrases(text=row.plain, phrases=(WHOLE_VALUE, ANY_OTHER_VALUE_RELEASES_NOTHING)))

    assert not gaps, f"AC-4.2: section 5's row {row.label} does not state the PARKED_ON forms:\n" + LINE_FEED.join(gaps)


@pytest.mark.parametrize(argnames="form", argvalues=PARKED_ON_FORMS, ids=PARKED_ON_FORM_IDS)
def test_each_parked_on_form_of_section_5_agrees_with_parked_on_re(form: str) -> None:
    """AC-4.2: the form is in section 5's ``PARKED_ON`` row; with ``<run>`` and ``<PR>`` written as ``12`` it matches
    hooklib's ``PARKED_ON_RE`` in full, and a numbered form as written does not."""
    lib = hooklib()
    _, row = parked_on_row(lib=lib)
    assert form in row.spans, f"AC-4.2: section 5's row {row.label} does not name `{form}`; its code spans: {row.spans}"

    example = numbered(form=form)

    assert lib.PARKED_ON_RE.fullmatch(string=example), (
        f"AC-4.2: section 5's form `{form}`, written `{example}`, does not match PARKED_ON_RE "
        f"{lib.PARKED_ON_RE.pattern!r}"
    )
    if example != form:
        assert lib.PARKED_ON_RE.fullmatch(string=form) is None, (
            f"AC-4.2: section 5's form `{form}` as written matches PARKED_ON_RE {lib.PARKED_ON_RE.pattern!r}"
        )


def test_the_parked_rows_follow_the_handed_off_row() -> None:
    """AC-4.1, AC-4.2, design D8: the ``PARKED`` row comes right after the ``HANDED_OFF`` row and the ``PARKED_ON``
    row right after it, the next row the ``PARKED`` row refers to."""
    lib = hooklib()
    handed_off, _ = handed_off_row(lib=lib)
    parked, _ = parked_row(lib=lib)
    parked_on, _ = parked_on_row(lib=lib)

    order = (handed_off, parked, parked_on)

    assert order == (handed_off, handed_off + 1, handed_off + 2), (
        f"design D8: section 5's rows HANDED_OFF, PARKED and PARKED_ON stand at {order}, not consecutively; its rows "
        f"are: {_listing()}"
    )


def test_the_handed_off_row_keeps_queued_a_non_release() -> None:
    """AC-4.3: the ``HANDED_OFF`` row's last cell names ``QUEUED`` as not finished, no row of section 5 lists ``QUEUED``
    as a release, and none of hooklib's release phase sets holds it."""
    lib = hooklib()
    _, row = handed_off_row(lib=lib)

    gaps = _missing_spans(spans=_spans(text=row.otherwise), values=(QUEUED,))
    gaps.extend(_missing_phrases(text=_plain(text=row.otherwise), phrases=(NOT_FINISHED,)))
    gaps.extend(
        f"the row {other.label} lists `{QUEUED}` as a release"
        for other in table_rows()
        if QUEUED in (span.upper() for span in _spans(text=other.releases))
    )
    release_phases = (lib.TERMINAL_PHASES, lib.HANDOFF_PHASES, lib.PARKED_PHASES)
    gaps.extend(f"hooklib releases `{QUEUED}` in {sorted(phases)}" for phases in release_phases if QUEUED in phases)

    assert not gaps, f"AC-4.3: section 5 does not keep {QUEUED} a non-release:\n" + LINE_FEED.join(gaps)


def test_a_consequence_states_the_parked_fleet_leg() -> None:
    """AC-4.1: one consequence names ``Phase: PARKED`` and ``PARKED_ON``, the SESSION verdict the leg ends with, the
    ownership record naming the session and the project, the heartbeat younger than twice its tick deadline (hooklib's
    ``FLEET_HEARTBEAT_STALE_SECONDS``), and the brake any other run recording PARKED keeps."""
    lib = hooklib()
    text = parked_consequence(lib=lib)

    gaps = _missing_phrases(
        text=text,
        phrases=(
            lib.STATE_PARKED_ON,
            SESSION_VERDICT,
            OWNERSHIP_RECORD,
            SESSION_AND_PROJECT,
            HEARTBEAT,
            TWICE_ITS_TICK_DEADLINE,
            KEEPS_ITS_BRAKE,
        ),
    )
    if lib.FLEET_HEARTBEAT_STALE_SECONDS != TWICE * lib.FLEET_TICK_DEADLINE_SECONDS:
        gaps.append(
            f"hooklib's staleness bound {lib.FLEET_HEARTBEAT_STALE_SECONDS} s is not {TWICE!r} times its tick deadline "
            f"{lib.FLEET_TICK_DEADLINE_SECONDS} s"
        )

    assert not gaps, f"AC-4.1: section 5's parked-leg consequence {_lead(text=text)!r}...:\n" + LINE_FEED.join(gaps)


def test_queued_stays_a_non_release_in_the_fleet_mode() -> None:
    """AC-4.3: the parked-leg consequence says ``QUEUED`` stays a non-release in the fleet mode."""
    lib = hooklib()
    text = parked_consequence(lib=lib)

    assert _holds(text=text, phrase=QUEUED_IN_THE_FLEET_MODE), (
        f"AC-4.3: section 5's parked-leg consequence does not say {QUEUED_IN_THE_FLEET_MODE!r}: {text!r}"
    )


def test_the_consequence_count_agrees_with_its_list() -> None:
    """Design D8: the number word that opens the consequences ("Six", "Seven" once the parked leg's is added) is the
    number of its bullets."""
    found = consequences()

    word = found.count_word.lower()

    assert word in NUMBER_WORDS, f"section 5 of {CONTRACT_NAME}: `{found.count_word} consequences` is not a number word"
    leads = [_lead(text=bullet) for bullet in found.bullets]
    assert NUMBER_WORDS[word] == len(found.bullets), (
        f"section 5 of {CONTRACT_NAME}: `{found.count_word} consequences` opens {len(found.bullets)} bullets: {leads}"
    )
