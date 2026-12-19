"""The Hypothesis property of GitLab's section attribution, ``gitlab_log_lines`` in ``gitlab_api/commands/ci.py``
(issue #85, design.md D2, D7 and § Correctness Properties; AC-3.4).

GitLab Runner opens and closes a job log's collapsible sections with markers, read as GitLab's
``build_trace_section_regex`` reads them (D7): ``section_start`` or ``section_end``, ``:`` digits, ``:`` a name of
``[a-zA-Z0-9_.-]``, optionally an option list ``[key=value(, ?key=value)*]`` whose keys and values are ``\\w`` as Ruby
reads it, the ASCII ``[A-Za-z0-9_]``, then ``\\r\\e[0K``; a marker may carry an ``\\e[0K`` directly before it.
``gitlab_log_lines(text=..., job=...)``, the GitLab half of ``CiForge.log_lines(text, job)`` (D2), removes each marker
from its line and applies the markers, in order, to a stack of open sections.

The property: for any log of LF-terminated lines, each a sequence of text pieces and drawn markers (``_build``) —
starts and ends, with and without a leading ``\\e[0K``, with no option list or with one whose comma is followed by a
space or not, and some whose option list holds a word character Python's ``re`` reads as ``\\w`` and Ruby's does not,
which makes it no marker to GitLab — ``gitlab_log_lines`` gives one ``LogLine`` per line, numbered from one, whose
``text`` is the line with its markers removed (a text that is no marker stays, its ``\\e[0K`` sequences removed as
D7's ``strip_ansi`` removes every control sequence), and whose ``step`` is a section the reference stack
(``_reference_steps``) gives the line: a start pushes its name; an end pops back to and including the open section it
names, and an end naming none is ignored; the line belongs to the outermost section open after its markers are
applied, a line whose markers close every open section to the outermost one it closed, else to none.

Every name and expected value is this module's own literal or oracle, never read from the module under test. Each
drawn start gets a name no other start has (``_section_name``), as GitLab Runner never nests a section in one of the
same name, so "the open section it names" is one section. A text piece holds no CR, escape or byte-order mark, so
D7's shared normalisation leaves it as it is, and no ``T`` or ``Z``, so no runner line header forms; a marker's text
without its ``\\r\\e[0K`` is one of its pieces, which no marker is. The job is a ``Job`` of the GitLab contract copy,
its id, its name and its raw item (D2), none of which GitLab's attribution reads.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the shipped suite under ``src/payload/test/`` stays pytest-only. It loads ``gitlab_api`` from
``src/payload/scripts/``, put on ``sys.path`` by the ``scripts_on_path`` fixture as
``test_github_api_call_properties.py`` does. The test takes that fixture through ``usefixtures``, not as an argument,
because Hypothesis's ``function_scoped_fixture`` health check refuses a function-scoped fixture in the signature of a
``@given`` test. The test imports ``commands/ci.py`` itself, inside its body, so while the file is not written it fails
on the assertion that names it, never the collection.

Run: ``python scripts/run_tests.py test/test_gitlab_api_ci_properties.py`` (no network).
"""

from __future__ import annotations

import importlib
import string
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
PACKAGE = "gitlab_api"
COMMANDS = "commands"
CI = "ci"
CI_MODULE = f"{PACKAGE}.{COMMANDS}.{CI}"
CI_FILE = SCRIPTS_DIR / PACKAGE / COMMANDS / f"{CI}.py"
CONTRACT = "_ci_contract"
CONTRACT_MODULE = f"{PACKAGE}.{COMMANDS}.{CONTRACT}"
CONTRACT_FILE = SCRIPTS_DIR / PACKAGE / COMMANDS / f"{CONTRACT}.py"

# The names D2 gives the function under test and the contract's job.
GITLAB_LOG_LINES = "gitlab_log_lines"
JOB = "Job"

# The job the log is read for: its id, its name and its GitLab job item.
FIELD_ID = "id"
FIELD_NAME = "name"
FIELD_STATUS = "status"
JOB_ID = 7001
JOB_NAME = "tests"
JOB_ITEM: Dict[str, Any] = {FIELD_ID: JOB_ID, FIELD_NAME: JOB_NAME, FIELD_STATUS: "failed"}

# The characters and words of a section marker (D7).
LF = "\n"
CR = "\r"
ERASE_IN_LINE = "\x1b[0K"
MARKER_SUFFIX = CR + ERASE_IN_LINE
SECTION_START = "section_start"
SECTION_END = "section_end"
OPTIONS_OPEN = "["
OPTIONS_CLOSE = "]"
OPTION_ASSIGNMENT = "="
#: The separators of an option list: a comma, with or without a space after it (``logs_section_options_regex``).
OPTION_SEPARATORS = (",", ", ")
#: ``\w`` as Ruby reads it.
ASCII_WORD_CHARACTERS = string.ascii_letters + string.digits + "_"
NAME_CHARACTERS = ASCII_WORD_CHARACTERS + ".-"
#: Word characters Python's ``re`` reads as ``\w`` and Ruby's does not: a Latin small a with diaeresis, an
#: Arabic-Indic digit one, a Greek capital omega.
FOREIGN_WORD_CHARACTERS = ("\u00e4", "\u0661", "\u03a9")
#: Joins a start's drawn label and its count, so no two starts write one name.
UNIQUE_NAME_SEPARATOR = "."
#: The name of a section no start opens; it holds no ``UNIQUE_NAME_SEPARATOR``, so no start writes it.
NEVER_STARTED = "never_started"

#: The text between markers: letters, a digit, a space, the markers' own punctuation, and two markers' texts without
#: their ``\r\e[0K``, which are no markers.
TEXT_WORDS = ("a", "b", "7", " ", ":", "[", "]", "=", ",", "section_end:1:a", "section_start:2:b[k=v]")


@dataclass(frozen=True)
class OptionDraw:
    """One ``key=value`` of a marker's option list, and the separator written before it when it is not the first."""

    separator: str
    key: str
    value: str


@dataclass(frozen=True)
class MarkerDraw:
    """One section marker as drawn, before the log names its section: a start or an end, its timestamp, whether an
    ``\\e[0K`` is written directly before it, its option list, and a ``foreign`` word character written into the value
    of its option ``foreign_at`` (modulo their count), which makes a marker with options no marker to GitLab. A start's
    name is its ``label`` made unique; an end's is chosen by its ``target`` (``_section_name``)."""

    starts: bool
    timestamp: int
    erased_before: bool
    options: Tuple[OptionDraw, ...]
    foreign: Optional[str]
    foreign_at: int
    label: str
    target: int

    @property
    def readable(self) -> bool:
        """Whether GitLab reads this as a marker: its option list, when it has one, holds only ASCII word
        characters."""
        return self.foreign is None or not self.options


@dataclass(frozen=True)
class Marker:
    """A marker GitLab reads, its section named: whether it starts or ends the section, and the section's name."""

    starts: bool
    name: str


@dataclass(frozen=True)
class BuiltLog:
    """A drawn log as written: its text, each line's text with its markers removed, and each line's markers."""

    text: str
    texts: Tuple[str, ...]
    markers: Tuple[Tuple[Marker, ...], ...]


#: A piece of a drawn line: a text, or a marker.
Piece = Union[str, MarkerDraw]

WORD_TEXTS = st.text(alphabet=ASCII_WORD_CHARACTERS, min_size=1, max_size=4)
OPTIONS = st.builds(
    OptionDraw,  # positional: st.builds takes its target positional-only
    separator=st.sampled_from(elements=OPTION_SEPARATORS),
    key=WORD_TEXTS,
    value=WORD_TEXTS,
)
#: Two thirds of the drawn option lists hold only ASCII word characters, so most markers with options are markers.
FOREIGN = st.sampled_from(elements=(None,) * 2 * len(FOREIGN_WORD_CHARACTERS) + FOREIGN_WORD_CHARACTERS)
MARKERS = st.builds(
    MarkerDraw,  # positional: st.builds takes its target positional-only
    starts=st.booleans(),
    timestamp=st.integers(min_value=0, max_value=9_999_999_999),
    erased_before=st.booleans(),
    options=st.lists(elements=OPTIONS, max_size=3).map(pack=tuple),
    foreign=FOREIGN,
    foreign_at=st.integers(min_value=0, max_value=2),
    label=st.text(alphabet=NAME_CHARACTERS, min_size=1, max_size=6),
    target=st.integers(min_value=0, max_value=3),
)
TEXTS = st.lists(elements=st.sampled_from(elements=TEXT_WORDS), min_size=1, max_size=3).map(pack="".join)
LOGS = st.lists(elements=st.lists(elements=TEXTS | MARKERS, max_size=4), max_size=10)

EXAMPLE_TIMESTAMP = 1734600000
COLLAPSED = OptionDraw(separator=",", key="collapsed", value="true")


def _example_marker(
    *,
    starts: bool,
    label: str = "",
    target: int = 0,
    erased_before: bool = True,
    options: Tuple[OptionDraw, ...] = (),
    foreign: Optional[str] = None,
) -> MarkerDraw:
    """A marker of ``EXAMPLE_LOG``, its foreign character, if any, in its first option."""
    return MarkerDraw(
        starts=starts,
        timestamp=EXAMPLE_TIMESTAMP,
        erased_before=erased_before,
        options=options,
        foreign=foreign,
        foreign_at=0,
        label=label,
        target=target,
    )


#: A log as GitLab Runner writes one, run on every test run: the runner's ``step_script`` holding a nested section
#: whose options have no space after the comma, one whose options have one, an end naming no open section, a marker
#: whose option value is no ASCII word, then ``step_script``'s end and ``after_script``'s start on one line.
#: An end's ``target`` counts back from the latest start, ``NEVER_STARTED`` coming after the earliest.
EXAMPLE_LOG: List[List[Piece]] = [
    [_example_marker(starts=True, label="step_script"), "Executing step script"],
    [
        _example_marker(
            starts=True,
            label="tests",
            erased_before=False,
            options=(COLLAPSED, OptionDraw(separator=",", key="hide", value="false")),
        ),
        "$ make test",
    ],
    ["ok"],
    [_example_marker(starts=False, target=0), "done"],
    [
        _example_marker(
            starts=True, label="lint", options=(COLLAPSED, OptionDraw(separator=", ", key="a_1", value="B2"))
        )
    ],
    [_example_marker(starts=False, target=3, erased_before=False), "x"],
    [_example_marker(starts=True, label="other", options=(COLLAPSED,), foreign=FOREIGN_WORD_CHARACTERS[0]), "y"],
    [_example_marker(starts=False, target=3), _example_marker(starts=True, label="after_script"), "Running after"],
    [_example_marker(starts=False, target=0), "Job failed"],
    ["after"],
]


@pytest.fixture
def scripts_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """The product scripts directory first on ``sys.path``, so ``gitlab_api`` imports as the entry script imports it."""
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))


def _import_module(*, name: str, path: Path) -> ModuleType:
    """The module ``name`` from the product scripts directory; while its file ``path`` is not written, the calling test
    fails on this assertion, and one imported from any other directory fails it too."""
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} is not written: {path} does not exist"
    module = importlib.import_module(name=name)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == path.resolve(), f"{module.__name__} was imported from {loaded_from}, not {path}"
    return module


def _named(*, module: ModuleType, name: str) -> Any:
    """The member ``name`` of ``module``; one it does not define fails the calling test on this assertion."""
    member = getattr(module, name, None)
    assert member is not None, f"{Path(str(module.__file__)).relative_to(ROOT).as_posix()} defines no {name}"
    return member


def _job(*, contract: ModuleType) -> Any:
    """The log's job, a ``Job`` of the contract copy: its id, its name and its raw item (D2)."""
    return _named(module=contract, name=JOB)(id=JOB_ID, name=JOB_NAME, item=JOB_ITEM)


def _options_text(*, draw: MarkerDraw) -> str:
    """The option list ``draw`` writes, ``""`` when it has none."""
    if not draw.options:
        return ""
    foreign_index = draw.foreign_at % len(draw.options)
    pairs = []
    for index, option in enumerate(draw.options):
        separator = "" if index == 0 else option.separator
        foreign = draw.foreign if draw.foreign is not None and index == foreign_index else ""
        pairs.append(f"{separator}{option.key}{OPTION_ASSIGNMENT}{option.value}{foreign}")
    return OPTIONS_OPEN + "".join(pairs) + OPTIONS_CLOSE


def _marker_text(*, draw: MarkerDraw, name: str) -> str:
    """The text ``draw`` writes for the section ``name``."""
    kind = SECTION_START if draw.starts else SECTION_END
    erased = ERASE_IN_LINE if draw.erased_before else ""
    return f"{erased}{kind}:{draw.timestamp}:{name}{_options_text(draw=draw)}{MARKER_SUFFIX}"


def _section_name(*, draw: MarkerDraw, started: List[str]) -> str:
    """The section ``draw`` names: a start's is its label and the count of the starts before it, added to ``started``;
    an end's is one of ``started``, counting back from the latest, or ``NEVER_STARTED``, as its target picks."""
    if draw.starts:
        name = f"{draw.label}{UNIQUE_NAME_SEPARATOR}{len(started)}"
        started.append(name)
        return name
    candidates = [*reversed(started), NEVER_STARTED]
    return candidates[draw.target % len(candidates)]


def _build(*, log: Sequence[Sequence[Piece]]) -> BuiltLog:
    """The drawn ``log`` written as a job log: each line its pieces joined and an LF; its text with every marker GitLab
    reads removed, and with the ``\\e[0K`` of a marker it does not read removed; and the markers GitLab reads."""
    started: List[str] = []
    raw_lines: List[str] = []
    texts: List[str] = []
    markers: List[Tuple[Marker, ...]] = []
    for pieces in log:
        raw: List[str] = []
        text: List[str] = []
        line_markers: List[Marker] = []
        for piece in pieces:
            if isinstance(piece, str):
                raw.append(piece)
                text.append(piece)
                continue
            name = _section_name(draw=piece, started=started)
            written = _marker_text(draw=piece, name=name)
            raw.append(written)
            if piece.readable:
                line_markers.append(Marker(starts=piece.starts, name=name))
            else:
                text.append(written.replace(ERASE_IN_LINE, ""))  # positional: str.replace takes no keywords
        raw_lines.append("".join(raw))
        texts.append("".join(text))
        markers.append(tuple(line_markers))
    return BuiltLog(text="".join(f"{line}{LF}" for line in raw_lines), texts=tuple(texts), markers=tuple(markers))


def _reference_steps(*, markers: Sequence[Sequence[Marker]]) -> List[Tuple[Optional[str], ...]]:
    """D7's section attribution as this module states it: per line, the sections the line may belong to.

    A stack of open sections, outermost first, to which each line's markers are applied in order: a start pushes its
    name; an end pops back to and including the open section it names; an end naming none is ignored. The line belongs
    to the outermost section open after its markers. When none is open, it belongs to the outermost section its
    markers closed, the one an end closed while it was outermost; else to none. A line whose markers empty the stack
    twice closed two sections that were never open together; D7 does not say which of them is the outermost, so the
    reference allows either.
    """
    open_sections: List[str] = []
    allowed: List[Tuple[Optional[str], ...]] = []
    for line_markers in markers:
        closed_outermost: List[str] = []
        for marker in line_markers:
            if marker.starts:
                open_sections.append(marker.name)
            elif marker.name in open_sections:
                depth = open_sections.index(marker.name)  # positional: list.index takes no keywords
                if depth == 0:
                    closed_outermost.append(open_sections[0])
                del open_sections[depth:]
        if open_sections:
            allowed.append((open_sections[0],))
        elif closed_outermost:
            allowed.append(tuple(closed_outermost))
        else:
            allowed.append((None,))
    return allowed


@pytest.mark.usefixtures("scripts_on_path")
# The first example imports ``commands/ci.py`` and the modules it imports; a deadline would time that one-time cost
# against the later examples and report it as unreliable timing, which is not what the property states.
@settings(deadline=None)
@given(log=LOGS)
@example(log=EXAMPLE_LOG)
def test_each_line_belongs_to_the_section_the_reference_stack_gives(log: List[List[Piece]]) -> None:
    """AC-3.4 property (D7): for any drawn log of nested section markers and the lines between them,
    ``gitlab_log_lines`` gives one line per LF-terminated line, numbered from one, whose text is the line with its
    markers removed, and whose step is a section the reference stack gives the line (``_reference_steps``)."""
    ci = _import_module(name=CI_MODULE, path=CI_FILE)
    contract = _import_module(name=CONTRACT_MODULE, path=CONTRACT_FILE)
    gitlab_log_lines = _named(module=ci, name=GITLAB_LOG_LINES)
    built = _build(log=log)

    lines = list(gitlab_log_lines(text=built.text, job=_job(contract=contract)))

    numbers = [line.number for line in lines]
    assert numbers == [index + 1 for index in range(len(built.texts))], f"the lines are numbered {numbers}"
    assert [line.text for line in lines] == list(built.texts), f"the log {built.text!r}"
    allowed = _reference_steps(markers=built.markers)
    misattributed = [(line.number, line.step, steps) for line, steps in zip(lines, allowed) if line.step not in steps]
    assert misattributed == [], f"(line, step, the reference's sections) of the log {built.text!r}: {misattributed}"
