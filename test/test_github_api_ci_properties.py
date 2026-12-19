"""The Hypothesis properties of the forge-neutral half of the ``ci`` group, ``commands/_ci_contract.py``, on both of
its copies, ``github_api/commands/_ci_contract.py`` and ``gitlab_api/commands/_ci_contract.py``, and of GitHub's step
attribution, ``github_log_lines`` in ``github_api/commands/ci_group.py`` (issue #85, design.md D2, D7, D8 and
§ Correctness Properties; AC-3.1, AC-3.4, AC-3.5).

Each property holds on each copy:

- ``split_log(text=...)`` (AC-3.4): for any lines joined with LF, with or without a final LF and a byte-order mark
  before the first, it gives line ``n`` of the log at position ``n - 1``, a final LF opening no line, one trailing CR
  removed from each line and then the byte-order mark from the start of the first (``_normalised_lines``);
- ``strip_ansi(text=...)`` (AC-3.4): for any text holding no escape, with any ECMA-48 control sequences (``ESC [``,
  parameter bytes, intermediate bytes, a final byte) put between its pieces, it gives that text back unchanged;
- the matcher ``search_lines(lines=..., pattern=..., step=..., context=...)``, over ``LogLine(number=..., text=...,
  step=...)`` values numbered from one, a compiled ``pattern``, a compiled ``step`` scope or ``None``, and a context
  count (``_expected_hits``): for any lines and any literal pattern (``re.escape``), the hits are exactly the lines
  whose normalised text contains it, each a mapping of D8's ``step``, ``line``, ``text``, ``before`` and ``after``, in
  that order (AC-3.1); for any lines and any pattern, the hits come in line order, one per line the pattern searches
  (AC-3.5); and for any step names, step scope and context count, with a scope only the lines of a step whose name it
  searches are hits (a line of no step never), and each hit's ``before`` and ``after`` are the texts of its neighbours
  in the whole log, as many as the context count and the log's ends allow, whatever the scope (AC-3.4).

GitHub's step attribution holds on ``github_log_lines(text=..., job=...)``, the GitHub half of ``CiForge.log_lines(text,
job)`` (D2), which reads the job's ``steps`` (AC-3.4, D7): for any job whose steps (``number``, ``name``,
``started_at``, ``completed_at``) are listed in any order, some with no ``started_at`` ``_parse_timestamp`` reads and
some still running (``completed_at`` null), the times of the others written in the forms GitHub writes and not
decreasing in ``number`` order (``_job_steps``); and for any log of lines, each with or without GitHub's prefix
``YYYY-MM-DDTHH:MM:SS(.fraction)Z `` and the line seconds not decreasing, a byte-order mark before the first and LF or
CRLF line ends (``_github_log``); it gives one ``LogLine`` per line, numbered from one, whose text is the line without
its prefix and its colour codes, ``##[group]`` and ``##[error]`` kept, and whose step is the one the reference
(``_reference_steps``) gives: a timestamped line of second ``t`` belongs to the first step in ``number`` order whose
``completed_at`` is null or at least ``t`` when that step's ``started_at`` is at most ``t``, else to none, the times
cut to the second; a line without a timestamp belongs to the previous line's step, none for the first line.

Every name and expected value is this module's own literal or oracle, never read from the module under test. The
examples of the same functions are ``src/payload/test/test_github_api_ci_contract.py``'s.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the shipped suite under ``src/payload/test/`` stays pytest-only. Each test takes the ``scripts_on_path``
fixture, which puts ``src/payload/scripts/`` first on ``sys.path`` as ``test_github_api_call_properties.py`` does,
through ``usefixtures``, not as an argument, because Hypothesis's ``function_scoped_fixture`` health check refuses a
function-scoped fixture in the signature of a ``@given`` test. Each test of the contract loads its contract copy by
path inside its body (``_load_by_path``), registered in ``sys.modules`` under its own key before it runs, as
``test/test_forge_gitlab_layout.py`` loads its layout module, so while a copy is not written every test fails on the
assertion that names it, never the collection. The attribution test imports ``github_api.commands.ci_group``, and the
``Job`` of the ``github_api.commands._ci_contract`` it imports, inside its body (``_import_from_scripts``), after an
assertion that the file exists, as ``test_github_api_call_properties.py`` imports ``commands/call.py``, so while
``ci_group.py`` is not written it fails on that assertion.

Run: ``python scripts/run_tests.py test/test_github_api_ci_properties.py`` (no network).
"""

from __future__ import annotations

import importlib
import importlib.util
import re
import string
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import pytest
from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
COMMANDS = "commands"
CONTRACT_FILE = "_ci_contract.py"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
CONTRACT_DESCRIPTION = "the contract copy"


@dataclass(frozen=True)
class ContractCopy:
    """One copy of the contract: its file and the fixed ``sys.modules`` key it is loaded under by path."""

    path: Path
    module: str


GITHUB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / COMMANDS / CONTRACT_FILE, module="github_ci_contract_properties"
)
GITLAB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / COMMANDS / CONTRACT_FILE, module="gitlab_ci_contract_properties"
)
CONTRACT_COPIES = (GITHUB_COPY, GITLAB_COPY)
ON_EACH_COPY = pytest.mark.parametrize(argnames="contract_copy", argvalues=CONTRACT_COPIES, ids=PACKAGES)

# The names D2 and D7 give the contract's members.
SPLIT_LOG = "split_log"
STRIP_ANSI = "strip_ansi"
SEARCH_LINES = "search_lines"
LOG_LINE = "LogLine"

# D8's keys of a hit that one log gives, in D8's order.
KEY_STEP = "step"
KEY_LINE = "line"
KEY_TEXT = "text"
KEY_BEFORE = "before"
KEY_AFTER = "after"
HIT_KEYS = [KEY_STEP, KEY_LINE, KEY_TEXT, KEY_BEFORE, KEY_AFTER]

# The characters of D7's normalisation.
LF = "\n"
CR = "\r"
BYTE_ORDER_MARK = "\ufeff"
CSI_INTRODUCER = "\x1b["

# A normalised line is drawn from letters a pattern finds, the metacharacters `re.escape` must neutralise, a space, and
# a CR, a byte-order mark and an escape, which the matcher reads as any other character.
LINE_CHARACTERS = ("a", "b", ".", "*", "(", "[", "\\", "^", "$", " ", CR, BYTE_ORDER_MARK, "\x1b")
LINE_TEXTS = st.text(alphabet=LINE_CHARACTERS, max_size=10)
LITERALS = st.text(alphabet=LINE_CHARACTERS, max_size=3)
STEP_NAMES = st.sampled_from(elements=(None, "Set up job", "run_tests", "build"))
#: Step scopes as ``--step`` takes them, each searched in a step name, so a part of a name matches.
STEP_SCOPES = st.sampled_from(elements=(None, "run", "^build$", "tests$", "job"))
CONTEXTS = st.integers(min_value=0, max_value=3)
LOGS = st.lists(elements=st.tuples(LINE_TEXTS, STEP_NAMES), max_size=10)  # positional: st.tuples takes *args
PATTERNS = st.sampled_from(elements=("a", "b+", "^a", "a$", ".", "a|b", "(ab)+", r"\$", "^$", r"\("))
#: A raw log line, before D7's normalisation: text, a CR, a byte-order mark, and the pieces of a colour code.
RAW_CHARACTERS = ("a", " ", CR, BYTE_ORDER_MARK, "\x1b", "[", "m", "0")
RAW_LINES = st.lists(elements=st.text(alphabet=RAW_CHARACTERS, max_size=6), min_size=1, max_size=8)
# ECMA-48's control sequence: ESC [, parameter bytes 0x30-0x3F, intermediate bytes 0x20-0x2F, a final byte 0x40-0x7E.
CSI_PARAMETERS = st.text(alphabet=[chr(code) for code in range(0x30, 0x40)], max_size=4)
CSI_INTERMEDIATES = st.text(alphabet=[chr(code) for code in range(0x20, 0x30)], max_size=2)
CSI_FINALS = st.sampled_from(elements=[chr(code) for code in range(0x40, 0x7F)])
CSI_SEQUENCES = st.tuples(CSI_PARAMETERS, CSI_INTERMEDIATES, CSI_FINALS).map(  # positional: st.tuples takes *args
    pack=lambda parts: CSI_INTRODUCER + "".join(parts)
)
#: Text with no escape, which no control sequence can start: brackets, digits, `;` and `m` included.
PLAIN_CHARACTERS = ("a", " ", "[", "m", "0", ";", CR, BYTE_ORDER_MARK)
ANSI_PIECES = st.lists(
    elements=st.tuples(  # positional: st.tuples takes *args
        st.text(alphabet=PLAIN_CHARACTERS, max_size=5), st.lists(elements=CSI_SEQUENCES, max_size=2)
    ),
    max_size=6,
)

#: A drawn log: each line's normalised text and its step name, or ``None`` for a line of no step.
DrawnLog = Sequence[Tuple[str, Optional[str]]]


@pytest.fixture
def scripts_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """The product scripts directory first on ``sys.path``, so the wrapper packages import as the entry scripts import
    them."""
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))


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


def _contract(*, contract_copy: ContractCopy) -> ModuleType:
    """The contract copy ``contract_copy``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=contract_copy.path, name=contract_copy.module, description=CONTRACT_DESCRIPTION)


def _named(*, contract: ModuleType, name: str) -> Any:
    """The member ``name`` of ``contract``; one it does not define fails the calling test on this assertion."""
    member = getattr(contract, name, None)
    assert member is not None, f"{Path(str(contract.__file__)).relative_to(ROOT).as_posix()} defines no {name}"
    return member


def _without_one_trailing_cr(*, line: str) -> str:
    """``line`` with one trailing CR removed, when it ends in one."""
    return line[: -len(CR)] if line.endswith(CR) else line


def _normalised_lines(*, raw_lines: Sequence[str]) -> List[str]:
    """D7's shared normalisation of a log's LF-split ``raw_lines``, as this module states it: one trailing CR removed
    from each line, then one byte-order mark from the start of the first."""
    lines = [_without_one_trailing_cr(line=line) for line in raw_lines]
    if lines and lines[0].startswith(BYTE_ORDER_MARK):
        lines[0] = lines[0][len(BYTE_ORDER_MARK) :]
    return lines


def _expected_hits(
    *, log: DrawnLog, matches: Callable[[str], bool], step: Optional[re.Pattern[str]], context: int
) -> List[Dict[str, Any]]:
    """The hits of ``log`` as AC-3.1, AC-3.4 and AC-3.5 state them: in line order, one per line whose text ``matches``
    and, with a ``step`` scope, whose step name the scope searches (a line of no step never); its ``before`` and
    ``after`` the texts of its neighbours in the whole log, up to ``context`` on each side."""
    hits = []
    for index, (text, step_name) in enumerate(log):
        if not matches(text):
            continue
        if step is not None and (step_name is None or step.search(string=step_name) is None):
            continue
        hits.append(
            {
                KEY_STEP: step_name,
                KEY_LINE: index + 1,
                KEY_TEXT: text,
                KEY_BEFORE: [before for before, _ in log[max(0, index - context) : index]],
                KEY_AFTER: [after for after, _ in log[index + 1 : index + 1 + context]],
            }
        )
    return hits


def _search(
    *, contract: ModuleType, log: DrawnLog, pattern: re.Pattern[str], step: Optional[re.Pattern[str]], context: int
) -> List[Any]:
    """The hits ``search_lines`` gives of ``log``, its lines ``LogLine`` values numbered from one."""
    log_line = _named(contract=contract, name=LOG_LINE)
    search_lines = _named(contract=contract, name=SEARCH_LINES)
    lines = [log_line(number=index + 1, text=text, step=step_name) for index, (text, step_name) in enumerate(log)]
    return list(search_lines(lines=lines, pattern=pattern, step=step, context=context))


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# The first example loads the contract copy; a deadline would time that one-time cost against the later examples and
# report it as unreliable timing, which is not what the property states.
@settings(deadline=None)
@given(raw_lines=RAW_LINES, final_line_end=st.booleans(), byte_order_mark=st.booleans())
def test_split_log_numbers_the_lf_lines_from_one(
    contract_copy: ContractCopy, raw_lines: List[str], final_line_end: bool, byte_order_mark: bool
) -> None:
    """AC-3.4 property (D7): for any lines joined with LF, with or without a final LF and a leading byte-order mark,
    ``split_log`` gives line ``n`` of the log at position ``n - 1``, normalised (``_normalised_lines``), and no line
    after the final LF."""
    split_log = _named(contract=_contract(contract_copy=contract_copy), name=SPLIT_LOG)
    lines = [f"{BYTE_ORDER_MARK if byte_order_mark else ''}{raw_lines[0]}", *raw_lines[1:]]
    # Without a final LF, an empty last line is no line at all: the text is that of the lines before it with one.
    assume(final_line_end or lines[-1] != "")
    text = LF.join(lines) + (LF if final_line_end else "")
    assert list(split_log(text=text)) == _normalised_lines(raw_lines=lines)


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(pieces=ANSI_PIECES)
def test_strip_ansi_leaves_exactly_the_text_between_the_sequences(
    contract_copy: ContractCopy, pieces: List[Tuple[str, List[str]]]
) -> None:
    """AC-3.4 property (D7): for any text without an escape, with any ECMA-48 control sequences put between its
    pieces, ``strip_ansi`` gives the text back unchanged, its brackets, digits, CRs and byte-order marks kept."""
    strip_ansi = _named(contract=_contract(contract_copy=contract_copy), name=STRIP_ANSI)
    text = "".join(plain + "".join(sequences) for plain, sequences in pieces)
    assert strip_ansi(text=text) == "".join(plain for plain, _ in pieces)


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(log=LOGS, literal=LITERALS)
def test_a_literal_pattern_hits_exactly_the_lines_holding_it(
    contract_copy: ContractCopy, log: List[Tuple[str, Optional[str]]], literal: str
) -> None:
    """AC-3.1 property: for any lines and any literal pattern (``re.escape``), the hits of ``search_lines`` are exactly
    the lines whose normalised text contains it, each with its step, number and text, its keys D8's in D8's order."""
    contract = _contract(contract_copy=contract_copy)
    pattern = re.compile(pattern=re.escape(pattern=literal))
    hits = _search(contract=contract, log=log, pattern=pattern, step=None, context=0)
    assert hits == _expected_hits(log=log, matches=lambda text: literal in text, step=None, context=0)
    assert [list(hit) for hit in hits] == [HIT_KEYS for _ in hits]


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(log=LOGS, source=PATTERNS)
def test_the_hits_of_a_log_come_in_line_order(
    contract_copy: ContractCopy, log: List[Tuple[str, Optional[str]]], source: str
) -> None:
    """AC-3.5 property: for any lines and any pattern, the hits within one log come in line order, one per line the
    pattern searches."""
    contract = _contract(contract_copy=contract_copy)
    pattern = re.compile(pattern=source)
    hits = _search(contract=contract, log=log, pattern=pattern, step=None, context=0)
    numbers = [hit[KEY_LINE] for hit in hits]
    expected = [index + 1 for index, (text, _) in enumerate(log) if pattern.search(string=text) is not None]
    assert numbers == expected, f"the hits of /{source}/ are on lines {numbers}, not {expected}"
    assert all(earlier < later for earlier, later in zip(numbers, numbers[1:])), numbers


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(log=LOGS, literal=LITERALS, scope=STEP_SCOPES, context=CONTEXTS)
def test_the_context_lines_are_the_neighbours_in_the_whole_log(
    contract_copy: ContractCopy,
    log: List[Tuple[str, Optional[str]]],
    literal: str,
    scope: Optional[str],
    context: int,
) -> None:
    """AC-3.4 property: for any lines, step names, step scope and context count, each hit carries its line's step and
    number, counted from one, and its ``before`` and ``after`` are the texts of its neighbours in the whole log, as
    many as the context count and the log's ends allow, whatever the step scope; with a scope, only lines of a step
    whose name it searches are hits."""
    contract = _contract(contract_copy=contract_copy)
    pattern = re.compile(pattern=re.escape(pattern=literal))
    step = None if scope is None else re.compile(pattern=scope)
    hits = _search(contract=contract, log=log, pattern=pattern, step=step, context=context)
    assert hits == _expected_hits(log=log, matches=lambda text: literal in text, step=step, context=context)


# --- AC-3.4: GitHub's step attribution, ``github_log_lines`` (D7) ---------------------------------------------------

CI_GROUP = "ci_group"
GITHUB_CI_GROUP_MODULE = f"{GITHUB_PACKAGE}.{COMMANDS}.{CI_GROUP}"
GITHUB_CI_GROUP_FILE = SCRIPTS_DIR / GITHUB_PACKAGE / COMMANDS / f"{CI_GROUP}.py"
GITHUB_CONTRACT_MODULE = f"{GITHUB_PACKAGE}.{COMMANDS}.{Path(CONTRACT_FILE).stem}"
# The names D2 gives the function under test and the contract's job.
GITHUB_LOG_LINES = "github_log_lines"
JOB = "Job"

# A job as `actions/list-jobs-for-workflow-run` lists it, and its steps' fields (docs.github.com "List jobs for a
# workflow run"): attribution reads `number`, `name`, `started_at` and `completed_at`, not `status` or `conclusion`.
FIELD_ID = "id"
FIELD_NAME = "name"
FIELD_STEPS = "steps"
FIELD_NUMBER = "number"
FIELD_STATUS = "status"
FIELD_CONCLUSION = "conclusion"
FIELD_STARTED_AT = "started_at"
FIELD_COMPLETED_AT = "completed_at"
JOB_ID = 58771823401
JOB_NAME = "tests"
#: A step's `status` and `conclusion`: not started, running, completed.
STEP_QUEUED = ("queued", None)
STEP_IN_PROGRESS = ("in_progress", None)
STEP_COMPLETED = ("completed", "success")
#: The steps' names by their position in the job, each made unique by the step's number.
STEP_LABELS = (
    "Set up job",
    "Run actions/checkout@v4",
    "Run python scripts/run_tests.py",
    "Post Run actions/checkout@v4",
    "Complete job",
)
#: What a step's `started_at` holds when `_parse_timestamp` reads no time in it: null, as for a step not started, or
#: a blank.
UNREADABLE_STARTS = (None, "")

#: The second every drawn time counts from: the second of the first line of design.md D7's evidence log.
BASE_TIME = datetime(year=2026, month=11, day=24, hour=9, minute=8, second=15, tzinfo=timezone.utc)
MILLISECONDS_PER_SECOND = 1000
UTC_DESIGNATOR = "Z"
#: The offset of docs.github.com's own example step times (`2020-01-20T09:42:40.000-08:00`).
PACIFIC = timezone(offset=timedelta(hours=-8))
SECONDS_SPEC = "seconds"
MILLISECONDS_SPEC = "milliseconds"
MICROSECONDS_SPEC = "microseconds"
#: GitHub's line prefix after the time to the second: a point and a fraction of any length, or none; `Z`; one space.
FRACTION_POINT = "."
PREFIX_END = "Z "
#: The colour codes GitHub's runner writes, which D7's `strip_ansi` removes, and the text between them: a space, a
#: colon, a dash and words with no digit, so no line without a prefix starts with one, and the workflow commands D7
#: keeps in the text.
COLOUR_CODES = ("\x1b[36;1m", "\x1b[0m", "\x1b[K")
PLAIN_PIECES = ("a", " ", ":", "-", "Run tests", "##[group]", "##[endgroup]", "##[error]")


def _utc_to_the_second(*, instant: datetime) -> str:
    """``instant`` as GitHub's API writes a step's time: UTC, to the second, then ``Z``."""
    return f"{instant.replace(tzinfo=None).isoformat(timespec=SECONDS_SPEC)}{UTC_DESIGNATOR}"


def _utc_to_the_millisecond(*, instant: datetime) -> str:
    """``instant`` in UTC to the millisecond, then ``Z``."""
    return f"{instant.replace(tzinfo=None).isoformat(timespec=MILLISECONDS_SPEC)}{UTC_DESIGNATOR}"


def _utc_offset_to_the_microsecond(*, instant: datetime) -> str:
    """``instant`` in UTC to the microsecond, with the offset ``+00:00``."""
    return instant.isoformat(timespec=MICROSECONDS_SPEC)


def _pacific_to_the_millisecond(*, instant: datetime) -> str:
    """``instant`` at the offset ``-08:00``, to the millisecond, as docs.github.com's example writes a step's time."""
    return instant.astimezone(tz=PACIFIC).isoformat(timespec=MILLISECONDS_SPEC)


#: The forms a step's time is written in, each one ``ci.py`` ``_parse_timestamp`` reads. ``isoformat`` cuts what its
#: ``timespec`` leaves out, never rounds it, so each form names the drawn time's second.
STEP_TIME_FORMS: Tuple[Callable[..., str], ...] = (
    _utc_to_the_second,
    _utc_to_the_millisecond,
    _utc_offset_to_the_microsecond,
    _pacific_to_the_millisecond,
)


@dataclass(frozen=True)
class StepDraw:
    """One step of the job as drawn: its number, ``number_gap`` after the previous step's (from zero for the first);
    whether its ``started_at`` is a time, and what it holds when it is not (``UNREADABLE_STARTS``); its start,
    ``start_gap`` milliseconds after the previous timed step's last time (``BASE_TIME`` for the first), and its
    ``duration`` in milliseconds unless it is still ``running``; the form its times are written in
    (``STEP_TIME_FORMS``); and ``listed_at``, the job listing its steps by it and then by number."""

    number_gap: int
    timed: bool
    unreadable_as: Optional[str]
    start_gap: int
    duration: int
    running: bool
    form: int
    listed_at: int


@dataclass(frozen=True)
class LineDraw:
    """One log line as drawn: ``gap``, its second's distance from the previous timestamped line's (from the drawn
    ``log_start`` for the first), ``None`` for a line without a timestamp; the digits of its timestamp's fraction, none
    written when empty; and the pieces of its text, colour codes among them."""

    gap: Optional[int]
    fraction: str
    pieces: Tuple[str, ...]


@dataclass(frozen=True)
class TimedStep:
    """A step with a readable ``started_at`` as the reference reads it: its number, its name, and its start and
    completion as seconds after ``BASE_TIME``, cut to the second, the completion ``None`` while it runs."""

    number: int
    name: str
    started: int
    completed: Optional[int]


@dataclass(frozen=True)
class GitHubLog:
    """A drawn log as written: its text, and each line's second after ``BASE_TIME``, ``None`` for a line without a
    timestamp."""

    text: str
    seconds: Tuple[Optional[int], ...]


STEP_DRAWS = st.builds(
    StepDraw,  # positional: st.builds takes its target positional-only
    number_gap=st.integers(min_value=1, max_value=2),
    # Three steps in four have a readable start, and one timed step in four is still running.
    timed=st.sampled_from(elements=(True, True, True, False)),
    unreadable_as=st.sampled_from(elements=UNREADABLE_STARTS),
    start_gap=st.integers(min_value=0, max_value=2500),
    duration=st.integers(min_value=0, max_value=3000),
    running=st.sampled_from(elements=(False, False, False, True)),
    form=st.integers(min_value=0, max_value=len(STEP_TIME_FORMS) - 1),
    listed_at=st.integers(min_value=0, max_value=3),
)
LINE_DRAWS = st.builds(
    LineDraw,  # positional: st.builds takes its target positional-only
    gap=st.none() | st.integers(min_value=0, max_value=2),
    fraction=st.text(alphabet=string.digits, max_size=9),
    pieces=st.lists(elements=st.sampled_from(elements=PLAIN_PIECES + COLOUR_CODES), max_size=4).map(pack=tuple),
)
JOB_STEPS = st.lists(elements=STEP_DRAWS, max_size=6)
LOG_LINES = st.lists(elements=LINE_DRAWS, min_size=1, max_size=12)
LOG_STARTS = st.integers(min_value=0, max_value=3)
LINE_ENDS = st.sampled_from(elements=(LF, CR + LF))


def _example_step(
    *,
    start_gap: int = 0,
    duration: int = 0,
    running: bool = False,
    timed: bool = True,
    number_gap: int = 1,
    form: int = 0,
    listed_at: int = 0,
) -> StepDraw:
    """A step of ``EXAMPLE_STEPS``; one that is not timed holds null in ``started_at``."""
    return StepDraw(
        number_gap=number_gap,
        timed=timed,
        unreadable_as=None,
        start_gap=start_gap,
        duration=duration,
        running=running,
        form=form,
        listed_at=listed_at,
    )


#: docs.github.com's case (design.md D7; the design review's C5) in a log as GitHub writes one, run on every test run:
#: step 1 from second 1 to 2, step 2 from 2 to 5, step 3 starting and completing in second 5, step 4 running from 5,
#: step 6 not started, the job listing step 1 last; each written in another form.
EXAMPLE_STEPS = [
    _example_step(start_gap=1000, duration=1200, listed_at=1),
    _example_step(duration=2900, form=1),
    _example_step(start_gap=100, duration=300, form=3),
    _example_step(start_gap=200, running=True, form=2),
    _example_step(number_gap=2, timed=False),
]
#: A line before step 1 starts (none); step 1's, and a line without a timestamp after it; a coloured line in the second
#: step 1 completes and step 2 starts (step 1's); step 2's; two in the second in which step 2 completes and step 3
#: starts and completes (step 2's); a line of the running step 4 with a nine-digit fraction, and an empty line without
#: a timestamp after it.
EXAMPLE_LINES = [
    LineDraw(gap=0, fraction="1697433", pieces=("Current runner version",)),
    LineDraw(gap=1, fraction="0000000", pieces=("##[group]", "Run actions/checkout@v4")),
    LineDraw(gap=None, fraction="", pieces=("with:",)),
    LineDraw(gap=1, fraction="5", pieces=(COLOUR_CODES[0], "Syncing repository", COLOUR_CODES[1])),
    LineDraw(gap=1, fraction="123", pieces=("##[endgroup]",)),
    LineDraw(gap=2, fraction="1234567", pieces=("##[error]", "Process completed with exit code one.")),
    LineDraw(gap=0, fraction="", pieces=("cleanup",)),
    LineDraw(gap=1, fraction="999999999", pieces=("tail",)),
    LineDraw(gap=None, fraction="", pieces=()),
]


def _instant(*, milliseconds: int) -> datetime:
    """The instant ``milliseconds`` after ``BASE_TIME``."""
    return BASE_TIME + timedelta(milliseconds=milliseconds)


def _second(*, milliseconds: int) -> int:
    """The second after ``BASE_TIME`` that holds the instant ``milliseconds`` after it: its time cut to the second."""
    return milliseconds // MILLISECONDS_PER_SECOND


def _job_steps(*, draws: Sequence[StepDraw]) -> Tuple[List[Dict[str, Any]], List[TimedStep]]:
    """The job's ``steps`` for ``draws`` as GitHub lists them, by ``listed_at`` and then by number, and its timed steps
    as the reference reads them, in number order. Each timed step starts at or after the previous timed step's last
    time, its completion, or its start while it runs, so the steps' times do not decrease in number order."""
    listed: List[Tuple[int, int, Dict[str, Any]]] = []
    timed_steps: List[TimedStep] = []
    number = 0
    last_time = 0
    for index, draw in enumerate(draws):
        number += draw.number_gap
        name = f"{STEP_LABELS[index % len(STEP_LABELS)]} ({number})"
        started_at: Optional[str] = draw.unreadable_as
        completed_at: Optional[str] = None
        status, conclusion = STEP_QUEUED
        if draw.timed:
            started = last_time + draw.start_gap
            completed = None if draw.running else started + draw.duration
            last_time = started if completed is None else completed
            write = STEP_TIME_FORMS[draw.form]
            started_at = write(instant=_instant(milliseconds=started))
            completed_at = None if completed is None else write(instant=_instant(milliseconds=completed))
            status, conclusion = STEP_IN_PROGRESS if completed is None else STEP_COMPLETED
            timed_steps.append(
                TimedStep(
                    number=number,
                    name=name,
                    started=_second(milliseconds=started),
                    completed=None if completed is None else _second(milliseconds=completed),
                )
            )
        item = {
            FIELD_NAME: name,
            FIELD_STATUS: status,
            FIELD_CONCLUSION: conclusion,
            FIELD_NUMBER: number,
            FIELD_STARTED_AT: started_at,
            FIELD_COMPLETED_AT: completed_at,
        }
        listed.append((draw.listed_at, number, item))
    listed.sort(key=lambda entry: entry[:2])
    return [item for _, _, item in listed], timed_steps


def _prefix(*, second: int, fraction: str) -> str:
    """GitHub's prefix of a line of ``second`` after ``BASE_TIME``: the UTC time to the second, ``fraction`` after a
    point when it is not empty, ``Z`` and one space."""
    time = _instant(milliseconds=second * MILLISECONDS_PER_SECOND).replace(tzinfo=None).isoformat(timespec=SECONDS_SPEC)
    return f"{time}{FRACTION_POINT}{fraction}{PREFIX_END}" if fraction else f"{time}{PREFIX_END}"


def _github_log(*, lines: Sequence[LineDraw], log_start: int, byte_order_mark: bool, line_end: str) -> GitHubLog:
    """The drawn ``lines`` written as a GitHub job log: each line its prefix when it has a timestamp, its pieces and
    ``line_end``, a byte-order mark before the first when ``byte_order_mark``. Each timestamped line's second is its
    ``gap`` after the previous one's, the first's after ``log_start``, so the line seconds do not decrease."""
    second = log_start
    written: List[str] = []
    seconds: List[Optional[int]] = []
    for line in lines:
        text = "".join(line.pieces)
        if line.gap is None:
            seconds.append(None)
            written.append(text)
            continue
        second += line.gap
        seconds.append(second)
        written.append(f"{_prefix(second=second, fraction=line.fraction)}{text}")
    first_mark = BYTE_ORDER_MARK if byte_order_mark else ""
    return GitHubLog(text=first_mark + "".join(f"{line}{line_end}" for line in written), seconds=tuple(seconds))


def _plain_text(*, pieces: Sequence[str]) -> str:
    """A drawn line's text as D7 gives it: its pieces without the colour codes, after its prefix."""
    return "".join(piece for piece in pieces if piece not in COLOUR_CODES)


def _reference_steps(*, steps: Sequence[TimedStep], seconds: Sequence[Optional[int]]) -> List[Optional[str]]:
    """D7's GitHub attribution as this module states it, per line of ``seconds``: a timestamped line of second ``t``
    belongs to the first of the timed ``steps`` in number order whose completion is null or at least ``t``, when that
    step's start is at most ``t``, else to none; a line without a timestamp belongs to the previous line's step, none
    for the first line."""
    in_number_order = sorted(steps, key=lambda step: step.number)
    attributed: List[Optional[str]] = []
    for second in seconds:
        if second is None:
            attributed.append(attributed[-1] if attributed else None)
            continue
        first = next((step for step in in_number_order if step.completed is None or step.completed >= second), None)
        attributed.append(first.name if first is not None and first.started <= second else None)
    return attributed


def _import_from_scripts(*, name: str, path: Path) -> ModuleType:
    """The module ``name`` from the product scripts directory; while its file ``path`` is not written, the calling test
    fails on this assertion, and one imported from any other directory fails it too."""
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} is not written: {path} does not exist"
    module = importlib.import_module(name=name)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == path.resolve(), f"{module.__name__} was imported from {loaded_from}, not {path}"
    return module


@pytest.mark.usefixtures("scripts_on_path")
# The first example imports ``commands/ci_group.py`` and the modules it imports; a deadline would time that one-time
# cost against the later examples and report it as unreliable timing, which is not what the property states.
@settings(deadline=None)
@given(steps=JOB_STEPS, lines=LOG_LINES, log_start=LOG_STARTS, byte_order_mark=st.booleans(), line_end=LINE_ENDS)
@example(steps=EXAMPLE_STEPS, lines=EXAMPLE_LINES, log_start=0, byte_order_mark=True, line_end=LF)
def test_each_github_log_line_belongs_to_the_step_the_reference_gives(
    steps: List[StepDraw], lines: List[LineDraw], log_start: int, byte_order_mark: bool, line_end: str
) -> None:
    """AC-3.4 property (D7): for any job whose timed steps' times do not decrease in number order and any log whose
    line seconds do not decrease, ``github_log_lines`` gives one line per log line, numbered from one, whose text is
    the line without GitHub's prefix and its colour codes, and whose step is the one the reference gives
    (``_reference_steps``)."""
    ci_group = _import_from_scripts(name=GITHUB_CI_GROUP_MODULE, path=GITHUB_CI_GROUP_FILE)
    contract = _import_from_scripts(name=GITHUB_CONTRACT_MODULE, path=GITHUB_COPY.path)
    github_log_lines = _named(contract=ci_group, name=GITHUB_LOG_LINES)
    job_type = _named(contract=contract, name=JOB)
    step_items, timed_steps = _job_steps(draws=steps)
    job = job_type(id=JOB_ID, name=JOB_NAME, item={FIELD_ID: JOB_ID, FIELD_NAME: JOB_NAME, FIELD_STEPS: step_items})
    log = _github_log(lines=lines, log_start=log_start, byte_order_mark=byte_order_mark, line_end=line_end)

    attributed = [(line.number, line.text, line.step) for line in github_log_lines(text=log.text, job=job)]

    reference = _reference_steps(steps=timed_steps, seconds=log.seconds)
    expected = [
        (index + 1, _plain_text(pieces=line.pieces), step) for index, (line, step) in enumerate(zip(lines, reference))
    ]
    assert attributed == expected, f"the log {log.text!r} of the job's steps {step_items!r}"
