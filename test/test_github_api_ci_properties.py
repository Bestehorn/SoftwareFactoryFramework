"""The Hypothesis properties of the forge-neutral half of the ``ci`` group, ``commands/_ci_contract.py``, on both of
its copies, ``github_api/commands/_ci_contract.py`` and ``gitlab_api/commands/_ci_contract.py`` (issue #85, design.md
D7, D8 and § Correctness Properties; AC-3.1, AC-3.4, AC-3.5).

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

Every name and expected value is this module's own literal or oracle, never read from the module under test. The
examples of the same functions are ``src/payload/test/test_github_api_ci_contract.py``'s.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the shipped suite under ``src/payload/test/`` stays pytest-only. Each test takes the ``scripts_on_path``
fixture, which puts ``src/payload/scripts/`` first on ``sys.path`` as ``test_github_api_call_properties.py`` does,
through ``usefixtures``, not as an argument, because Hypothesis's ``function_scoped_fixture`` health check refuses a
function-scoped fixture in the signature of a ``@given`` test. Each test loads its contract copy by path inside its body
(``_load_by_path``), registered in ``sys.modules`` under its own key before it runs, as
``test/test_forge_gitlab_layout.py`` loads its layout module, so while a copy is not written every test fails on the
assertion that names it, never the collection.

Run: ``python scripts/run_tests.py test/test_github_api_ci_properties.py`` (no network).
"""

from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import pytest
from hypothesis import assume, given, settings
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
